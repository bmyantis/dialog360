from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
import logging
from .tasks import handle_incoming_task, handle_status_update_task

logger = logging.getLogger(__name__)

class WhatsAppWebhookView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            value = request.data["entry"][0]["changes"][0]["value"]
            logger.info("Received WhatsApp webhook", extra={"value": value})
            if "statuses" in value:
                handle_status_update_task.delay(value["statuses"])

            if "messages" in value:
                handle_incoming_task.delay(value)

        except Exception as e:
            logger.warning("Invalid webhook payload", extra={"error": str(e)})

        return Response(status=200)
