from django.contrib import admin
from .models import Message

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "direction",
        "body",
        "status",
        "created_at",
    )
    list_filter = ("direction", "status", "created_at")
    search_fields = (
        "user__phone_number",
        "body",
        "whatsapp_message_id",
    )
    readonly_fields = (
        "whatsapp_message_id",
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)
