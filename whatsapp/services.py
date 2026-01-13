import requests
import logging
import redis
from contextlib import contextmanager
from typing import Optional
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.db import transaction

from user.models import CustomUser
from message.models import Message
from message.services import route_message
from .tasks import send_text_message_task
from conversation.models import Conversation

logger = logging.getLogger(__name__)

HEADERS = {
    "D360-Api-Key": settings.D360_API_KEY,
    "Content-Type": "application/json",
}

RECONCILE_TEXT = ("Are you still there? If you need further assistance, feel free to message us again. ")
redis_client = redis.StrictRedis.from_url(settings.CELERY_BROKER_URL)

def attempt_reconciliation(conversation_id: int):
    try:
        conversation = Conversation.objects.get(id=conversation_id, is_active=True)
    except Conversation.DoesNotExist:
        logger.info(f"Reconciliation skipped for ID {conversation_id}: Conversation not active.")
        return

    idle_threshold = timezone.now() - timedelta(seconds=20) 
    
    if conversation.last_message_time < idle_threshold: 
        
        phone_number = conversation.user.phone_number
        send_text_message_task.delay(phone_number, RECONCILE_TEXT)

        conversation.is_active = False
        conversation.save()
        
        logger.info(f"Conversation ID {conversation_id} reconciled and closed.")
    else:
        logger.info(f"Reconciliation skipped for ID {conversation_id}: User replied recently.")

def is_rate_limited(key_identifier: str, limit_seconds: int = 5) -> bool:
    lock_key = f"rate_limit:{key_identifier}"
    
    try:
        is_set = redis_client.set(lock_key, "locked", ex=limit_seconds, nx=True)

        if is_set:
            return False
        else:
            return True
            
    except redis.RedisError as e:
        logger.error(f"Redis check failed for {key_identifier}: {e}. Processing message without rate limit.")
        return False
    
def save_incoming_message(value):
    try:
        messages = value.get("messages", [])
        if not messages:
            return None, None, None
            
        message_data = messages[0]
        phone = message_data.get("from")
        text = message_data.get("text", {}).get("body", "").strip()
        
        if not phone:
            return None, None, None

        if is_rate_limited(phone):
            logger.warning(f"Spam blocked for {phone} (TTL active)")
            return None, None, None
        
        with transaction.atomic():
            user, _ = CustomUser.objects.get_or_create(
                phone_number=phone,
                defaults={"username": phone}
            )

            conversation = Conversation.objects.filter(
                user=user, is_active=True,
            ).order_by('-last_message_time').first()

            if not conversation:
                conversation = Conversation.objects.create(
                    user=user,
                    is_active=True,
                )
            conversation.last_message_time = timezone.now()
            conversation.save()

            Message.objects.create(
                user=user,
                whatsapp_message_id=message_data.get("id"),
                direction="IN",
                body=text,
                status="received",
                conversation=conversation,
            )
    
            return phone, text, conversation.id
    except Exception as e:
        logger.error(f"Error processing message from {phone if 'phone' in locals() else 'unknown'}: {e}")
        return None, None, None


def send_text_message(phone_number: str, text: str):
    payload = {
        "to": phone_number,
        "type": "text",
        "messaging_product": "whatsapp",
        "text": {"body": text},
    }

    logger.info("Sending WhatsApp message", extra={"payload": payload})

    try:
        response = requests.post(
            settings.WHATSAPP_API_URL,
            headers=HEADERS,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        logger.error("WhatsApp send failed", extra={"error": str(e)})
        raise e

    message_id = data.get("messages", [{}])[0].get("id")
    user = CustomUser.objects.filter(phone_number=phone_number).first()

    if message_id and user:
        Message.objects.create(
            user=user,
            whatsapp_message_id=message_id,
            direction="OUT",
            body=text,
            status="sent",
        )
        logger.info("WhatsApp message sent", extra={"message_id": message_id, "to": phone_number})

    return data


def handle_status_update(statuses):
    for status in statuses:
        message_id = status.get("id")
        status_value = status.get("status")
        if not message_id or not status_value:
            continue
        updated = Message.objects.filter(
            whatsapp_message_id=message_id
        ).update(status=status_value)
        logger.info(
            "WhatsApp status update",
            extra={"message_id": message_id, "status": status_value, "updated": updated}
        )
