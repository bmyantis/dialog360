from celery import shared_task
import logging

from message.services import get_reply_content, END_CHAT_SIGNAL


logger = logging.getLogger(__name__)
@shared_task(bind=True, max_retries=3)
def reconcile_conversation_task(self, conversation_id):
    from .services import attempt_reconciliation
    try:
        attempt_reconciliation(conversation_id)
    except Exception as e:
        logger.error(
            "Celery reconcile_conversation_task failed", 
            extra={"error": str(e), "conversation_id": conversation_id}
        )
        raise self.retry(exc=e, countdown=10)
    
@shared_task(bind=True, max_retries=3)
def send_text_message_task(self, phone_number, text):
    from .services import send_text_message
    try:
        send_text_message(phone_number, text)
    except Exception as e:
        logger.error("Celery send_text_message_task failed", extra={"error": str(e)})
        raise self.retry(exc=e, countdown=10)

@shared_task(bind=True, max_retries=3)
def handle_incoming_task(self, value):
    from .services import save_incoming_message
    from message.services import route_message
    from .tasks import send_text_message_task, reconcile_conversation_task
    from conversation.models import Conversation
    
    try:
        phone, text, conversation_id = save_incoming_message(value)
        
        if not phone and not text:
            logger.warning(f"Message processing failed for {phone} inside service.")
            return

        content_id_or_signal = route_message(text)
        if content_id_or_signal == END_CHAT_SIGNAL:
            
            try:
                conversation = Conversation.objects.get(id=conversation_id)
                conversation.is_active = False
                conversation.save()
            except Conversation.DoesNotExist:
                logger.error(f"Conversation {conversation_id} not found during End Chat signal.")
                
            final_reply = "End Chat ✅ Thank you for chatting with us!" 
            
            send_text_message_task.apply(args=[phone, final_reply], throw=True)
            return
        final_reply = get_reply_content(content_id_or_signal)
        try:
            send_text_message_task.apply(
                args=[phone, final_reply], 
                throw=True
            )
            reconcile_conversation_task.apply_async(
                args=[conversation_id], 
                countdown=30
            )
        except Exception as api_e:
            logger.error(
                f"WhatsApp API call failed during synchronous reply for {phone}. Reconciliation skipped {str(api_e)}.", 
                extra={"error": str(api_e)}
            )
            
    except Exception as e:
        logger.error("Celery handle_incoming_task failed", extra={"error": str(e)})
        raise self.retry(exc=e, countdown=10)

@shared_task(bind=True, max_retries=3)
def handle_status_update_task(self, statuses):
    from .services import handle_status_update
    try:
        handle_status_update(statuses)
    except Exception as e:
        logger.error("Celery handle_status_update_task failed", extra={"error": str(e)})
        raise self.retry(exc=e, countdown=10)
