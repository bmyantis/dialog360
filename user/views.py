from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from .serializers import CustomUserCreateSerializer
from whatsapp.tasks import send_text_message_task
from message.services import WELCOME_MESSAGE

import logging
logger = logging.getLogger(__name__)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        logger.info(
            "Registration attempt",
            extra={"username": request.data.get("username")}
        )

        serializer = CustomUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_text_message_task.delay(
                user.phone_number, 
                WELCOME_MESSAGE
            )
        return Response(
            {"message": "User registered successfully"},
            status=status.HTTP_201_CREATED
        )
