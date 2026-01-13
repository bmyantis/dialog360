import time
from unittest import mock
import requests
import redis
from datetime import timedelta

from django.test import TestCase
from django.conf import settings
from django.utils import timezone

from user.models import CustomUser
from conversation.models import Conversation
from message.models import Message

from whatsapp.services import (
    attempt_reconciliation,
    is_rate_limited,
    save_incoming_message,
    send_text_message,
    handle_status_update,
    RECONCILE_TEXT,
    redis_client
)

@mock.patch.multiple(settings, 
    D360_API_KEY="TEST_KEY",
    WHATSAPP_API_URL="http://test-whatsapp-api.com"
)
class WhatsAppServiceTests(TestCase):

    def setUp(self):
        self.user_phone = "1234567890"
        self.user = CustomUser.objects.create(
            phone_number=self.user_phone, 
            username="testuser"
        )
        
        self.conversation = Conversation.objects.create(
            user=self.user, 
            is_active=True, 
            last_message_time=timezone.now()
        )
        self.conversation_id = self.conversation.id
        
        self.valid_payload = {
            "messages": [
                {
                    "id": "wamid.VALID_ID_12345",
                    "from": self.user_phone,
                    "text": {"body": "Hello"},
                }
            ]
        }
    
    @mock.patch('whatsapp.services.redis_client', autospec=True)
    def test_is_rate_limited_first_call_not_limited(self, mock_redis_client):
        """Test the first message (where NX is True) is not rate limited."""
        mock_redis_client.set.return_value = True 
        
        is_limited = is_rate_limited(self.user_phone)
        
        self.assertFalse(is_limited)
        mock_redis_client.set.assert_called_once_with(
            f"rate_limit:{self.user_phone}", "locked", ex=5, nx=True
        )

    @mock.patch('whatsapp.services.redis_client', autospec=True)
    def test_is_rate_limited_second_call_is_limited(self, mock_redis_client):
        """Test the second message (where NX is False) is rate limited."""
        mock_redis_client.set.return_value = False 
        
        is_limited = is_rate_limited(self.user_phone)
        
        self.assertTrue(is_limited)

    @mock.patch('whatsapp.services.redis_client', autospec=True)
    @mock.patch('whatsapp.services.logger', autospec=True)
    def test_is_rate_limited_handles_redis_error(self, mock_logger, mock_redis_client):
        """Test that RedisError is caught, logged, and rate limit check is bypassed (returns False)."""
        mock_redis_client.set.side_effect = redis.RedisError("Connection failed")
        
        is_limited = is_rate_limited(self.user_phone)
        
        self.assertFalse(is_limited)
        mock_logger.error.assert_called_once()
        self.assertIn("Redis check failed", mock_logger.error.call_args[0][0])

    @mock.patch('whatsapp.services.send_text_message_task.delay')
    def test_reconciliation_skips_if_conversation_not_active(self, mock_delay):
        """Test that reconciliation skips if conversation is inactive/non-existent."""
        self.conversation.is_active = False
        self.conversation.save()
        
        attempt_reconciliation(self.conversation_id)
        mock_delay.assert_not_called()
        
        attempt_reconciliation(9999)
        mock_delay.assert_not_called()

    @mock.patch('whatsapp.services.send_text_message_task.delay')
    def test_reconciliation_skips_if_user_replied_recently(self, mock_delay):
        """Test that reconciliation skips if last_message_time is recent (within 20s)."""
        attempt_reconciliation(self.conversation_id)
        
        mock_delay.assert_not_called()
        self.conversation.refresh_from_db()
        self.assertTrue(self.conversation.is_active)

    @mock.patch('whatsapp.services.send_text_message_task.delay')
    def test_reconciliation_sends_message_and_closes_chat(self, mock_delay):
        """Test that reconciliation sends message and closes chat if idle."""
        self.conversation.last_message_time = timezone.now() - timedelta(seconds=30)
        self.conversation.save()
        
        attempt_reconciliation(self.conversation_id)
        
        mock_delay.assert_called_once_with(self.user_phone, RECONCILE_TEXT)
        
        self.conversation.refresh_from_db()
        self.assertFalse(self.conversation.is_active)

    @mock.patch('whatsapp.services.is_rate_limited', return_value=False)
    @mock.patch('whatsapp.services.redis_client', autospec=True)
    def test_save_incoming_message_saves_and_returns_data(self, mock_redis, mock_rate_limit):
        """Test successful message saving and correct data return."""
        
        self.conversation.delete()
        
        phone, text, conv_id = save_incoming_message(self.valid_payload)
        
        self.assertEqual(phone, self.user_phone)
        self.assertEqual(text, "Hello")
        self.assertIsNotNone(conv_id)
        
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(Message.objects.count(), 1)
        self.assertTrue(Conversation.objects.get(id=conv_id).is_active)
        
    @mock.patch('whatsapp.services.is_rate_limited', return_value=True)
    @mock.patch('whatsapp.services.logger', autospec=True)
    def test_save_incoming_message_aborts_on_rate_limit(self, mock_logger, mock_rate_limit):
        """Test message processing aborts and logs warning if rate limited."""
        
        phone, text, conv_id = save_incoming_message(self.valid_payload)
        
        self.assertIsNone(phone)
        self.assertIsNone(text)
        self.assertIsNone(conv_id)

        self.assertEqual(Message.objects.count(), 0)
        
        mock_logger.warning.assert_called_once()
        self.assertIn("Spam blocked", mock_logger.warning.call_args[0][0])
        
    def test_save_incoming_message_handles_empty_payload(self):
        """Test handling of empty or invalid WhatsApp payload structure."""
        
        phone, text, conv_id = save_incoming_message({})
        self.assertIsNone(phone)
        self.assertIsNone(text)
        self.assertIsNone(conv_id)
        
        phone, text, conv_id = save_incoming_message({"messages": []})
        self.assertIsNone(phone)
        self.assertIsNone(text)
        self.assertIsNone(conv_id)

    @mock.patch('whatsapp.services.requests.post')
    def test_send_message_succeeds_and_saves_outgoing_message(self, mock_post):
        """Test successful API call saves the outgoing message to the DB."""
        mock_response = mock.Mock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            "messages": [{"id": "wamid.OUTGOING_ID"}],
            "meta": {"api_status": "OK"},
        }
        mock_post.return_value = mock_response
        
        self.assertEqual(Message.objects.filter(direction="OUT").count(), 0)

        send_text_message(self.user_phone, "Test reply")
        
        mock_post.assert_called_once()
        
        self.assertEqual(Message.objects.filter(direction="OUT").count(), 1)
        outgoing_msg = Message.objects.filter(direction="OUT").first()
        self.assertEqual(outgoing_msg.whatsapp_message_id, "wamid.OUTGOING_ID")
        self.assertEqual(outgoing_msg.body, "Test reply")
        self.assertEqual(outgoing_msg.status, "sent")
        self.assertEqual(outgoing_msg.user, self.user)
        
    @mock.patch('whatsapp.services.requests.post')
    @mock.patch('whatsapp.services.logger', autospec=True)
    def test_send_message_raises_exception_on_api_failure(self, mock_logger, mock_post):
        """Test that API errors raise RequestException."""
        mock_post.side_effect = requests.RequestException("API Timeout")
        
        with self.assertRaisesMessage(requests.RequestException, "API Timeout"):
            send_text_message(self.user_phone, "Test reply")
        
        self.assertEqual(Message.objects.filter(direction="OUT").count(), 0)
        mock_logger.error.assert_called_once()
        
    def test_handle_status_update_updates_message_status(self):
        """Test that the message status is correctly updated based on ID."""
        outgoing_msg = Message.objects.create(
            user=self.user,
            whatsapp_message_id="wamid.MSG_A",
            direction="OUT",
            body="Initial message",
            status="sent",
        )
        
        test_statuses = [
            {"id": "wamid.MSG_A", "status": "delivered"},
            {"id": "wamid.MSG_B", "status": "read"}
        ]
        
        handle_status_update(test_statuses)
        
        outgoing_msg.refresh_from_db()
        self.assertEqual(outgoing_msg.status, "delivered")

    def test_handle_status_update_skips_invalid_data(self):
        """Test that incomplete status dictionaries are skipped without error."""
        
        initial_count = Message.objects.count()
        
        test_statuses = [
            {"id": "wamid.MSG_C"},
            {"status": "delivered"},
            {}
        ]
        
        handle_status_update(test_statuses)
        self.assertEqual(Message.objects.count(), initial_count)