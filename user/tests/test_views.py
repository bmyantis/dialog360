import json
from unittest import mock

from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from user.models import CustomUser 
from rest_framework.permissions import AllowAny
from user.views import RegisterView
from message.services import WELCOME_MESSAGE


@mock.patch('message.services.WELCOME_MESSAGE', WELCOME_MESSAGE)
class RegisterViewTests(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.register_url = reverse('user-register')

        self.valid_payload = {
            'username': 'newuser',
            'phone_number': '5551234567',
            'password': 'strongpassword123',
        }
        
        self.invalid_payload = {
            'username': '',
            'phone_number': '123',
            'password': 'p',
        }

    @mock.patch('whatsapp.tasks.send_text_message_task.delay')
    def test_successful_registration_creates_user_and_sends_welcome(self, mock_send_task):
        """
        Test that a valid POST request creates a new user, returns 201, 
        and triggers the welcome message task correctly.
        """
        initial_user_count = CustomUser.objects.count()

        response = self.client.post(self.register_url, self.valid_payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['message'], 'User registered successfully')

        self.assertEqual(CustomUser.objects.count(), initial_user_count + 1)
        created_user = CustomUser.objects.get(username='newuser')
        self.assertEqual(created_user.phone_number, '5551234567')

        mock_send_task.assert_called_once()
        
        mock_send_task.assert_called_with(
            '5551234567', 
            WELCOME_MESSAGE
        )

    @mock.patch('whatsapp.tasks.send_text_message_task.delay')
    def test_invalid_registration_aborts_and_returns_400(self, mock_send_task):
        """
        Test that an invalid payload fails serializer validation, 
        returns 400, and does not create a user or send a task.
        """
        initial_user_count = CustomUser.objects.count()
        
        response = self.client.post(self.register_url, self.invalid_payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)

        self.assertEqual(CustomUser.objects.count(), initial_user_count, "No new user should be created.")

        mock_send_task.assert_not_called()

    def test_permissions_are_set_to_allowany(self):
        """Test that the view allows unauthenticated access (AllowAny)."""
        self.assertTrue(RegisterView.permission_classes[0] is AllowAny)