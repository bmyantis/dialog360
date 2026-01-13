from django.test import TestCase
from djoser.serializers import UserCreateSerializer
from user.serializers import CustomUserCreateSerializer
from user.models import CustomUser

class CustomUserCreateSerializerTests(TestCase):

    def test_serializer_inherits_correctly(self):
        """
        Test that CustomUserCreateSerializer inherits from Djoser's UserCreateSerializer.
        """
        self.assertTrue(issubclass(CustomUserCreateSerializer, UserCreateSerializer))

    def test_serializer_uses_custom_user_model(self):
        """
        Test that the serializer is configured to use the CustomUser model.
        """
        meta = CustomUserCreateSerializer.Meta
        
        self.assertEqual(meta.model, CustomUser)

    def test_serializer_exposes_correct_fields(self):
        """
        Test that the serializer exposes the required fields:
        id, username, email, phone_number, and password.
        """
        expected_fields = ("id", "username", "email", "phone_number", "password")
        
        actual_fields = CustomUserCreateSerializer.Meta.fields
        
        self.assertSetEqual(set(actual_fields), set(expected_fields))

    def test_serializer_validation_and_save(self):
        """
        Test the serializer's create functionality (which includes validation 
        and password hashing inherited from Djoser).
        """
        valid_data = {
            "username": "testuser",
            "email": "test@example.com",
            "phone_number": "5551234567",
            "password": "securepassword123",
        }
        
        serializer = CustomUserCreateSerializer(data=valid_data)
        self.assertTrue(serializer.is_valid(), f"Serializer should be valid. Errors: {serializer.errors}")
        
        user = serializer.save()
        
        self.assertIsInstance(user, CustomUser)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.phone_number, "5551234567")
        
        self.assertTrue(user.check_password("securepassword123"))

    def test_serializer_required_fields(self):
        """
        Test that required fields (like password) cause validation to fail if missing.
        """
        invalid_data = {
            "username": "incomplete",
            "email": "incomplete@example.com",
            "phone_number": "5551234567",
        }
        
        serializer = CustomUserCreateSerializer(data=invalid_data)
        
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)