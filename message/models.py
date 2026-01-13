from django.db import models
from user.models import CustomUser
from conversation.models import Conversation

class Message(models.Model):
    STATUS_CHOICES = (
        ("sent", "Sent"),
        ("delivered", "Delivered"),
        ("read", "Read"),
        ("failed", "Failed"),
    )

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    whatsapp_message_id = models.CharField(max_length=255, unique=True)
    direction = models.CharField(
        max_length=10,
        choices=(("IN", "Inbound"), ("OUT", "Outbound"))
    )
    body = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="sent")
    conversation = models.ForeignKey(
        Conversation, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.phone_number} [{self.status}]"
