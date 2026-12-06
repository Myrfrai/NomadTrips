"""Email code challenges used before issuing login or registration tokens."""

import secrets
import json
from urllib.request import Request, urlopen
from datetime import timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import EmailChallenge


CODE_LIFETIME = timedelta(minutes=10)
RESEND_COOLDOWN = timedelta(seconds=60)
MAX_ATTEMPTS = 5
MAX_RESENDS = 3


class ChallengeError(Exception):
    def __init__(self, key, status_code=400):
        self.key = key
        self.status_code = status_code
        super().__init__(key)


def _email_text(code, purpose, language):
    messages = {
        "ru": (
            "Код подтверждения NomadTrips",
            f"Ваш код для {'входа' if purpose == 'login' else 'регистрации'}: {code}\n"
            "Он действует 10 минут. Если вы не запрашивали код, проигнорируйте письмо.",
        ),
        "kz": (
            "NomadTrips растау коды",
            f"{'Кіру' if purpose == 'login' else 'Тіркелу'} коды: {code}\n"
            "Код 10 минут жарамды. Оны сұрамаған болсаңыз, бұл хатты елемеңіз.",
        ),
        "en": (
            "Your NomadTrips verification code",
            f"Your {'sign-in' if purpose == 'login' else 'registration'} code: {code}\n"
            "It expires in 10 minutes. If you did not request it, ignore this email.",
        ),
    }
    return messages.get(language, messages["en"])


def _send_resend(*, subject, body, recipient):
    from django.conf import settings

    if not settings.RESEND_API_KEY:
        raise RuntimeError("RESEND_API_KEY is not configured")
    payload = json.dumps({
        "from": settings.RESEND_FROM_EMAIL,
        "to": [recipient],
        "subject": subject,
        "text": body,
    }).encode("utf-8")
    request = Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {settings.RESEND_API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=10) as response:
        if response.status < 200 or response.status >= 300:
            raise RuntimeError(f"Resend returned HTTP {response.status}")


def _send_brevo(*, subject, body, recipient):
    from django.conf import settings

    if not settings.BREVO_API_KEY or not settings.BREVO_SENDER_EMAIL:
        raise RuntimeError("BREVO_API_KEY and BREVO_SENDER_EMAIL are required")
    payload = json.dumps({
        "sender": {"name": settings.BREVO_SENDER_NAME, "email": settings.BREVO_SENDER_EMAIL},
        "to": [{"email": recipient}],
        "subject": subject,
        "textContent": body,
    }).encode("utf-8")
    request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=payload,
        headers={
            "api-key": settings.BREVO_API_KEY,
            "accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=10) as response:
        if response.status < 200 or response.status >= 300:
            raise RuntimeError(f"Brevo returned HTTP {response.status}")


def _send_emailjs(*, subject, body, recipient, code, purpose):
    from django.conf import settings

    if not all((
        settings.EMAILJS_SERVICE_ID,
        settings.EMAILJS_TEMPLATE_ID,
        settings.EMAILJS_PUBLIC_KEY,
        settings.EMAILJS_PRIVATE_KEY,
    )):
        raise RuntimeError("EmailJS service, template, public key, and private key are required")
    reply_to = (
        getattr(settings, "EMAILJS_REPLY_TO", "")
        or settings.EMAIL_HOST_USER
        or settings.BREVO_SENDER_EMAIL
        or "no-reply@nomadtrips.kz"
    )
    template_params = {
        "to_email": recipient,
        "subject": subject,
        "message": body,
        "verification_code": code,
        "purpose": purpose,
        # These names match the current EmailJS template fields. Supplying
        # them keeps From Name and Reply To populated for Gmail templates.
        "name": settings.BREVO_SENDER_NAME or "NomadTrips",
        "email": reply_to,
        "from_name": settings.BREVO_SENDER_NAME or "NomadTrips",
        "reply_to": reply_to,
    }
    payload = json.dumps({
        "service_id": settings.EMAILJS_SERVICE_ID,
        "template_id": settings.EMAILJS_TEMPLATE_ID,
        "user_id": settings.EMAILJS_PUBLIC_KEY,
        "accessToken": settings.EMAILJS_PRIVATE_KEY,
        "template_params": template_params,
    }).encode("utf-8")
    request = Request(
        "https://api.emailjs.com/api/v1.0/email/send",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=10) as response:
        if response.status < 200 or response.status >= 300:
            raise RuntimeError(f"EmailJS returned HTTP {response.status}")


def _send(challenge, code, language):
    from django.conf import settings

    subject, body = _email_text(code, challenge.purpose, language)
    try:
        if settings.EMAIL_PROVIDER == "resend":
            _send_resend(subject=subject, body=body, recipient=challenge.email)
        elif settings.EMAIL_PROVIDER == "brevo":
            _send_brevo(subject=subject, body=body, recipient=challenge.email)
        elif settings.EMAIL_PROVIDER == "emailjs":
            _send_emailjs(
                subject=subject,
                body=body,
                recipient=challenge.email,
                code=code,
                purpose=challenge.purpose,
            )
        else:
            sent = send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [challenge.email])
            if sent != 1:
                raise RuntimeError("Email backend did not accept the message")
        if settings.DEBUG and settings.EMAIL_PROVIDER == "django" and settings.EMAIL_BACKEND.endswith("console.EmailBackend"):
            print(f"NomadTrips development code for {challenge.email}: {code}")
    except Exception as exc:
        raise ChallengeError("auth.deliveryFailed", 503) from exc


def issue_challenge(*, email, purpose, language, user=None, name="", password_hash=""):
    email = email.strip().lower()
    now = timezone.now()
    EmailChallenge.objects.filter(expires_at__lt=now).delete()
    recent = (
        EmailChallenge.objects.filter(email__iexact=email, purpose=purpose, used_at__isnull=True)
        .order_by("-sent_at")
        .first()
    )
    if recent and now - recent.sent_at < RESEND_COOLDOWN:
        raise ChallengeError("auth.codeWait", 429)

    code = f"{secrets.randbelow(1_000_000):06d}"
    challenge = EmailChallenge.objects.create(
        email=email,
        purpose=purpose,
        user=user,
        pending_name=name,
        pending_password_hash=password_hash,
        code_hash=make_password(code),
        expires_at=now + CODE_LIFETIME,
        sent_at=now,
    )
    try:
        _send(challenge, code, language)
    except ChallengeError:
        challenge.delete()
        raise

    EmailChallenge.objects.filter(email__iexact=email, purpose=purpose, used_at__isnull=True).exclude(
        pk=challenge.pk
    ).delete()
    return challenge


def resend_challenge(challenge_id, language):
    challenge = EmailChallenge.objects.filter(pk=challenge_id, used_at__isnull=True).first()
    if not challenge:
        raise ChallengeError("auth.codeExpired")
    now = timezone.now()
    if now - challenge.sent_at < RESEND_COOLDOWN:
        raise ChallengeError("auth.codeWait", 429)
    if challenge.resend_count >= MAX_RESENDS:
        raise ChallengeError("auth.resendLimit", 429)

    old_hash, old_expiry, old_sent, old_attempts = (
        challenge.code_hash,
        challenge.expires_at,
        challenge.sent_at,
        challenge.attempts,
    )
    code = f"{secrets.randbelow(1_000_000):06d}"
    challenge.code_hash = make_password(code)
    challenge.expires_at = now + CODE_LIFETIME
    challenge.sent_at = now
    challenge.attempts = 0
    challenge.resend_count += 1
    try:
        _send(challenge, code, language)
    except ChallengeError:
        challenge.code_hash, challenge.expires_at, challenge.sent_at, challenge.attempts = (
            old_hash,
            old_expiry,
            old_sent,
            old_attempts,
        )
        challenge.resend_count -= 1
        raise
    challenge.save(update_fields=["code_hash", "expires_at", "sent_at", "attempts", "resend_count"])
    return challenge


def verify_challenge(challenge_id, code):
    challenge = EmailChallenge.objects.filter(pk=challenge_id).first()
    if not challenge or challenge.used_at or challenge.expires_at <= timezone.now():
        raise ChallengeError("auth.codeExpired")
    if challenge.attempts >= MAX_ATTEMPTS:
        raise ChallengeError("auth.codeAttempts", 429)
    if not isinstance(code, str) or len(code) != 6 or not code.isascii() or not code.isdigit() or not check_password(code, challenge.code_hash):
        EmailChallenge.objects.filter(pk=challenge.pk).update(attempts=F("attempts") + 1)
        if challenge.attempts + 1 >= MAX_ATTEMPTS:
            raise ChallengeError("auth.codeAttempts", 429)
        raise ChallengeError("auth.codeInvalid")

    with transaction.atomic():
        challenge = EmailChallenge.objects.select_for_update().get(pk=challenge_id)
        if challenge.used_at or challenge.expires_at <= timezone.now():
            raise ChallengeError("auth.codeExpired")
        if challenge.purpose == EmailChallenge.PURPOSE_LOGIN:
            user = challenge.user
            if not user or not user.is_active:
                raise ChallengeError("auth.codeExpired")
        else:
            User = get_user_model()
            if User.objects.filter(email__iexact=challenge.email).exists():
                raise ChallengeError("errors.registrationInvalid")
            first_name, _, last_name = challenge.pending_name.strip().partition(" ")
            user = User.objects.create(
                username=f"nomad-{uuid4().hex[:20]}",
                email=challenge.email,
                first_name=first_name,
                last_name=last_name,
                password=challenge.pending_password_hash,
            )
        challenge.used_at = timezone.now()
        challenge.code_hash = ""
        challenge.pending_password_hash = ""
        challenge.save(update_fields=["used_at", "code_hash", "pending_password_hash"])
        return user, challenge.purpose


def challenge_payload(challenge):
    from django.conf import settings

    local, _, domain = challenge.email.partition("@")
    masked = local[:1] + "***@" + domain
    return {
        "challengeId": str(challenge.pk),
        "maskedEmail": masked,
        "expiresInSeconds": max(0, int((challenge.expires_at - timezone.now()).total_seconds())),
        "resendAfterSeconds": max(0, int((challenge.sent_at + RESEND_COOLDOWN - timezone.now()).total_seconds())),
        "developmentEmail": settings.DEBUG and settings.EMAIL_BACKEND.endswith("console.EmailBackend"),
    }
