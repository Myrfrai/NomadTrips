from django.conf import settings
from django.db import models
from uuid import uuid4
from pathlib import Path


def avatar_upload_path(instance, filename):
	extension = Path(filename).suffix.lower()
	return f"avatars/{uuid4().hex}{extension}"


class AccountProfile(models.Model):
	ROLE_TRAVELER = "traveler"
	ROLE_MANAGER = "manager"
	ROLE_CHOICES = [(ROLE_TRAVELER, "Traveler"), (ROLE_MANAGER, "Manager")]

	user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="account_profile")
	role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_TRAVELER)
	phone = models.CharField(max_length=30, blank=True)
	city = models.CharField(max_length=100, blank=True)
	bio = models.TextField(blank=True)
	avatar = models.ImageField(upload_to=avatar_upload_path, blank=True)

	def __str__(self):
		return f"Profile for {self.user_id}"


class EmailChallenge(models.Model):
	PURPOSE_LOGIN = "login"
	PURPOSE_REGISTER = "register"
	PURPOSE_CHOICES = [(PURPOSE_LOGIN, "Login"), (PURPOSE_REGISTER, "Register")]

	id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
	email = models.EmailField(db_index=True)
	purpose = models.CharField(max_length=8, choices=PURPOSE_CHOICES)
	user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
	pending_name = models.CharField(max_length=150, blank=True)
	pending_password_hash = models.CharField(max_length=128, blank=True)
	code_hash = models.CharField(max_length=128)
	expires_at = models.DateTimeField()
	sent_at = models.DateTimeField()
	attempts = models.PositiveSmallIntegerField(default=0)
	resend_count = models.PositiveSmallIntegerField(default=0)
	used_at = models.DateTimeField(null=True, blank=True)

	def __str__(self):
		return f"{self.purpose} code for {self.email}"


class TourManager(models.Manager):
	def published(self):
		return self.filter(is_published=True)


class Destination(models.Model):
	name = models.CharField(max_length=120)
	country = models.CharField(max_length=120)
	description = models.TextField(blank=True)

	def __str__(self):
		return f"{self.name}, {self.country}"


class Tour(models.Model):
	destination = models.ForeignKey(
		Destination,
		on_delete=models.CASCADE,
		related_name="tours",
	)
	owner = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="owned_tours",
	)
	slug = models.SlugField(max_length=180, unique=True)
	title = models.CharField(max_length=180)
	summary = models.TextField(blank=True)
	translations = models.JSONField(default=dict, blank=True)
	region_key = models.CharField(max_length=60, default="almaty")
	season_key = models.CharField(max_length=60, default="all")
	duration_text = models.CharField(max_length=120, default="1 day")
	departure_city = models.CharField(max_length=120, default="Almaty")
	price = models.DecimalField(max_digits=10, decimal_places=2)
	hero_label = models.CharField(max_length=120, default="Nomad Route")
	image_url = models.CharField(max_length=255, blank=True)
	is_published = models.BooleanField(default=True)
	created_at = models.DateTimeField(auto_now_add=True)

	objects = TourManager()

	def __str__(self):
		return self.title


class Favorite(models.Model):
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="favorite_tours",
	)
	tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="favorites")
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["-created_at", "-id"]
		constraints = [
			models.UniqueConstraint(
				fields=["user", "tour"],
				name="unique_user_tour_favorite",
			)
		]

	def __str__(self):
		return f"Favorite #{self.pk} - user {self.user_id}, tour {self.tour_id}"


class Booking(models.Model):
	STATUS_PENDING = "pending"
	STATUS_CONFIRMED = "confirmed"
	STATUS_CANCELLED = "cancelled"
	STATUS_REJECTED = "rejected"
	STATUS_CHOICES = [
		(STATUS_PENDING, "Pending"),
		(STATUS_CONFIRMED, "Confirmed"),
		(STATUS_CANCELLED, "Cancelled"),
		(STATUS_REJECTED, "Rejected"),
	]

	tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="bookings")
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="bookings",
	)
	full_name = models.CharField(max_length=120)
	phone = models.CharField(max_length=30)
	travelers = models.PositiveIntegerField(default=1)
	travel_date = models.DateField()
	comment = models.TextField(blank=True)
	total_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
	status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_PENDING)
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"Booking #{self.pk} - {self.tour.title}"


class Review(models.Model):
	tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="reviews")
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		related_name="reviews",
		null=True,
		blank=True,
	)
	rating = models.DecimalField(max_digits=2, decimal_places=1)
	comment = models.TextField(blank=True)
	source_key = models.CharField(max_length=120, unique=True, null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		constraints = [
			models.UniqueConstraint(
				fields=["tour", "user"],
				condition=models.Q(user__isnull=False),
				name="unique_user_tour_review",
			),
			models.CheckConstraint(
				condition=models.Q(rating__gte=1) & models.Q(rating__lte=5),
				name="review_rating_between_1_and_5",
			),
		]

	def __str__(self):
		return f"Review #{self.pk} ({self.rating}/5)"


class ContactRequest(models.Model):
	name = models.CharField(max_length=120)
	email = models.EmailField()
	topic = models.CharField(max_length=60)
	message = models.TextField()
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"Contact #{self.pk} - {self.email}"


class SupportConversation(models.Model):
	user = models.OneToOneField(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="support_conversations",
	)
	assigned_manager = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		null=True,
		blank=True,
		on_delete=models.SET_NULL,
		related_name="assigned_support_conversations",
	)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ["-updated_at", "-id"]

	def __str__(self):
		return f"Support chat #{self.pk} - user {self.user_id}"


class SupportMessage(models.Model):
	conversation = models.ForeignKey(
		SupportConversation,
		on_delete=models.CASCADE,
		related_name="messages",
	)
	sender = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name="support_messages",
	)
	text = models.CharField(max_length=1000)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["created_at", "id"]

	def __str__(self):
		return f"Support message #{self.pk} in chat {self.conversation_id}"
