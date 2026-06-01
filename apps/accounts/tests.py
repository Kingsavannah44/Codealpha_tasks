"""Account view and model tests."""
from django.test import TestCase, Client
from django.urls import reverse
from .models import User


class UserModelTest(TestCase):
    def test_create_user(self):
        user = User.objects.create_user(
            username="testuser", email="test@test.com", password="pass1234"
        )
        self.assertEqual(user.email, "test@test.com")
        self.assertTrue(user.check_password("pass1234"))

    def test_get_full_name(self):
        user = User(first_name="Jane", last_name="Doe")
        self.assertEqual(user.get_full_name(), "Jane Doe")

    def test_get_full_name_fallback_to_email(self):
        user = User(email="jane@test.com")
        self.assertEqual(user.get_full_name(), "jane@test.com")


class RegisterViewTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_register_get(self):
        resp = self.client.get(reverse("accounts:register"))
        self.assertEqual(resp.status_code, 200)

    def test_register_post_success(self):
        resp = self.client.post(reverse("accounts:register"), {
            "email": "new@test.com",
            "username": "newuser",
            "first_name": "New",
            "last_name": "User",
            "password1": "securepass123",
            "password2": "securepass123",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(email="new@test.com").exists())

    def test_register_duplicate_email(self):
        User.objects.create_user(username="existing", email="dup@test.com", password="pass1234")
        resp = self.client.post(reverse("accounts:register"), {
            "email": "dup@test.com", "username": "newuser2",
            "first_name": "A", "last_name": "B",
            "password1": "securepass123", "password2": "securepass123",
        })
        self.assertEqual(resp.status_code, 200)  # re-renders form with errors


class LoginViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="loginuser", email="login@test.com", password="pass1234"
        )

    def test_login_success(self):
        resp = self.client.post(reverse("accounts:login"), {
            "username": "login@test.com", "password": "pass1234"
        })
        self.assertEqual(resp.status_code, 302)

    def test_login_wrong_password(self):
        resp = self.client.post(reverse("accounts:login"), {
            "username": "login@test.com", "password": "wrongpass"
        })
        self.assertEqual(resp.status_code, 200)

    def test_profile_requires_login(self):
        resp = self.client.get(reverse("accounts:profile"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp["Location"])
