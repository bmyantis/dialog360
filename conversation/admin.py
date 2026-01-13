from django.contrib import admin
from .models import Conversation

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """
    Admin configuration for the Conversation model.
    """
    list_display = (
        'id', 
        'user_phone_number', 
        'start_time', 
        'last_message_time', 
        'is_active_status',
    )
    
    list_filter = (
        'is_active', 
        'start_time',
        'last_message_time',
    )
    
    search_fields = (
        'user__phone_number', 
        'id',
    )
    
    readonly_fields = (
        'start_time', 
        'last_message_time',
    )

    @admin.display(description='User Phone Number')
    def user_phone_number(self, obj):
        return obj.user.phone_number

    @admin.display(boolean=True, description='Active')
    def is_active_status(self, obj):
        return obj.is_active