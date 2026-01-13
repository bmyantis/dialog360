import json
from unittest import mock
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

TASKS_MODULE = 'whatsapp.tasks'

class WebhookViewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('whatsapp-webhook')

    INCOMING_MESSAGE_PAYLOAD = {
        "entry": [{"changes": [{"value": {"messages": [{"from": "123", "text": {"body": "Hi"}}]}}]}]
    }

    STATUS_UPDATE_PAYLOAD = {
        "entry": [{"changes": [{"value": {"statuses": [{"id": "wamid", "status": "delivered"}]}}]}]
    }
    
    MALFORMED_PAYLOAD = {
        "entry": []
    }

    @mock.patch(f'{TASKS_MODULE}.handle_incoming_task.delay')
    def test_webhook_receives_message_calls_incoming_task(self, mock_delay):
        """Test that a message payload triggers the handle_incoming_task."""
        response = self.client.post(self.url, self.INCOMING_MESSAGE_PAYLOAD, format='json')
        
        self.assertEqual(response.status_code, 200)
        
        mock_delay.assert_called_once()
        self.assertEqual(mock_delay.call_args[0][0], self.INCOMING_MESSAGE_PAYLOAD["entry"][0]["changes"][0]["value"])

    @mock.patch(f'{TASKS_MODULE}.handle_status_update_task.delay')
    def test_webhook_receives_status_calls_status_task(self, mock_delay):
        """Test that a status update payload triggers the handle_status_update_task."""
        response = self.client.post(self.url, self.STATUS_UPDATE_PAYLOAD, format='json')
        
        self.assertEqual(response.status_code, 200)
        
        mock_delay.assert_called_once()
        self.assertEqual(mock_delay.call_args[0][0], self.STATUS_UPDATE_PAYLOAD["entry"][0]["changes"][0]["value"]["statuses"])
        
    @mock.patch(f'{TASKS_MODULE}.handle_incoming_task.delay')
    def test_webhook_malformed_payload_returns_200_and_logs_warning(self, mock_delay):
        """Test that a malformed payload is handled gracefully (returns 200, logs, and does not crash)."""
        with self.assertLogs('whatsapp.views', level='WARNING') as cm:
            response = self.client.post(self.url, self.MALFORMED_PAYLOAD, format='json')
            
            self.assertEqual(response.status_code, 200)
            mock_delay.assert_not_called()
            self.assertIn("Invalid webhook payload", cm.output[0])