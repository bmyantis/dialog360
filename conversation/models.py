from django.db import models
from user.models import CustomUser


class Conversation(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, db_index=True)
    
    start_time = models.DateTimeField(auto_now_add=True)
    last_message_time = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Conversation with {self.user.phone_number} ({self.is_active and 'Active' or 'Inactive'})"

    def get_messages(self):
        return self.message_set.all()