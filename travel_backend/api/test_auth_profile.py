import re
from io import BytesIO
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta
from PIL import Image
from rest_framework.test import APIClient

from .models import EmailChallenge
from .auth_flow import _send


@override_settings(
    EMAIL_PROVIDER="django",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class EmailAuthenticationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.email = "traveler@example.com"
        self.password = "StrongExamplePass123!"

    def code_from_last_email(self):
        return re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()

    def test_registration_requires_code_before_creating_account(self):
        start = self.client.post(
            "/api/auth/register",
            {"name": "Amina Test", "email": self.email, "password": self.password, "language": "en"},
            format="json",
        )
        self.assertEqual(start.status_code, 202)
        self.assertFalse(get_user_model().objects.filter(email=self.email).exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.email])

        verified = self.client.post(
            "/api/auth/verify-code",
            {"challengeId": start.data["challengeId"], "code": self.code_from_last_email()},
            format="json",
        )
        self.assertEqual(verified.status_code, 201)
        self.assertTrue(get_user_model().objects.filter(email=self.email).exists())
        self.assertEqual(verified.data["user"]["name"], "Amina Test")
        self.assertIn("refresh", verified.data)
        replay = self.client.post(
            "/api/auth/verify-code",
            {"challengeId": start.data["challengeId"], "code": self.code_from_last_email()},
            format="json",
        )
        self.assertEqual(replay.status_code, 400)

    def test_login_requires_password_then_email_code(self):
        get_user_model().objects.create_user(username="amina", email=self.email, password=self.password)
        denied = self.client.post("/api/auth/login", {"email": self.email, "password": "wrong"}, format="json")
        self.assertEqual(denied.status_code, 400)
        self.assertEqual(len(mail.outbox), 0)

        start = self.client.post(
            "/api/auth/login", {"email": self.email, "password": self.password, "language": "ru"}, format="json"
        )
        self.assertEqual(start.status_code, 202)
        self.assertIn("Код подтверждения", mail.outbox[0].subject)
        verified = self.client.post(
            "/api/auth/verify-code",
            {"challengeId": start.data["challengeId"], "code": self.code_from_last_email()},
            format="json",
        )
        self.assertEqual(verified.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {verified.data['access']}")
        self.assertEqual(self.client.get("/api/auth/me").status_code, 200)

        refreshed = self.client.post("/api/auth/refresh", {"refresh": verified.data["refresh"]}, format="json")
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn("access", refreshed.data)
        self.assertIn("refresh", refreshed.data)

    def test_wrong_codes_are_limited_and_resend_replaces_old_code(self):
        get_user_model().objects.create_user(username="amina", email=self.email, password=self.password)
        start = self.client.post("/api/auth/login", {"email": self.email, "password": self.password}, format="json")
        challenge_id = start.data["challengeId"]
        old_code = self.code_from_last_email()
        wrong_code = "000000" if old_code != "000000" else "111111"
        for attempt in range(4):
            response = self.client.post(
                "/api/auth/verify-code", {"challengeId": challenge_id, "code": wrong_code}, format="json"
            )
            self.assertEqual(response.status_code, 400)
        fifth = self.client.post(
            "/api/auth/verify-code", {"challengeId": challenge_id, "code": wrong_code}, format="json"
        )
        self.assertEqual(fifth.status_code, 429)
        self.assertEqual(
            self.client.post("/api/auth/verify-code", {"challengeId": challenge_id, "code": old_code}, format="json").status_code,
            429,
        )

        EmailChallenge.objects.filter(pk=challenge_id).update(sent_at=timezone.now() - timedelta(seconds=61))
        resent = self.client.post("/api/auth/resend-code", {"challengeId": challenge_id}, format="json")
        self.assertEqual(resent.status_code, 200)
        new_code = self.code_from_last_email()
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(
            self.client.post("/api/auth/verify-code", {"challengeId": challenge_id, "code": new_code}, format="json").status_code,
            200,
        )

    @patch("api.auth_flow.send_mail", side_effect=RuntimeError("SMTP unavailable"))
    def test_email_failure_does_not_leave_a_usable_challenge(self, _send):
        response = self.client.post(
            "/api/auth/register", {"name": "Amina Test", "email": self.email, "password": self.password}, format="json"
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["messageKey"], "auth.deliveryFailed")
        self.assertFalse(EmailChallenge.objects.exists())

    @override_settings(
        EMAIL_PROVIDER="brevo",
        BREVO_API_KEY="xkeysib-test",
        BREVO_SENDER_EMAIL="sender@example.com",
        BREVO_SENDER_NAME="NomadTrips",
    )
    @patch("api.auth_flow.urlopen")
    def test_brevo_provider_sends_json_payload(self, urlopen_mock):
        urlopen_mock.return_value.__enter__.return_value.status = 201
        _send(
            SimpleNamespace(purpose="login", email="recipient@example.com"),
            "248731",
            "en",
        )
        request = urlopen_mock.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(request.get_header("Api-key"), "xkeysib-test")
        self.assertIn(b"recipient@example.com", request.data)

    @override_settings(
        EMAIL_PROVIDER="emailjs",
        EMAILJS_SERVICE_ID="service_test",
        EMAILJS_TEMPLATE_ID="template_test",
        EMAILJS_PUBLIC_KEY="public_test",
        EMAILJS_PRIVATE_KEY="private_test",
        EMAILJS_REPLY_TO="",
        EMAIL_HOST_USER="",
        BREVO_SENDER_EMAIL="",
        BREVO_SENDER_NAME="NomadTrips",
    )
    @patch("api.auth_flow.urlopen")
    def test_emailjs_provider_sends_template_params(self, urlopen_mock):
        urlopen_mock.return_value.__enter__.return_value.status = 200
        _send(
            SimpleNamespace(purpose="register", email="recipient@example.com"),
            "248731",
            "en",
        )
        request = urlopen_mock.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.emailjs.com/api/v1.0/email/send")
        self.assertIn(b"service_test", request.data)
        self.assertIn(b"template_test", request.data)
        self.assertIn(b"private_test", request.data)
        self.assertIn(b"248731", request.data)
        self.assertIn(b"NomadTrips", request.data)
        self.assertIn(b"no-reply@nomadtrips.kz", request.data)


class AccountProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="profile-user", email="profile@example.com")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_profile_details_and_avatar_upload(self):
        updated = self.client.patch(
            "/api/auth/me",
            {"name": "Amina Traveler", "phone": "+7 700 123 45 67", "city": "Almaty", "bio": "I love mountains."},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["city"], "Almaty")
        self.assertEqual(updated.data["name"], "Amina Traveler")

        image = Image.new("RGB", (10, 10), "teal")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        upload = SimpleUploadedFile("avatar.png", buffer.getvalue(), content_type="image/png")
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post("/api/auth/avatar", {"avatar": upload}, format="multipart")
            self.assertEqual(response.status_code, 200)
            self.assertIn("/media/avatars/", response.data["avatarUrl"])
            self.assertTrue(self.user.account_profile.avatar.storage.exists(self.user.account_profile.avatar.name))
            removed = self.client.delete("/api/auth/avatar")
            self.assertEqual(removed.status_code, 200)
            self.assertEqual(removed.data["avatarUrl"], "")

    def test_rejects_non_image_avatar(self):
        bad_file = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
        response = self.client.post("/api/auth/avatar", {"avatar": bad_file}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["messageKey"], "profile.invalidAvatar")
