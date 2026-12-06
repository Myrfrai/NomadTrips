from django.contrib import admin

from .models import Booking, ContactRequest, Destination, Favorite, Review, SupportConversation, SupportMessage, Tour


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
	list_display = ("id", "name", "country")
	search_fields = ("name", "country")


@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
	list_display = ("id", "title", "slug", "owner", "price", "is_published")
	list_filter = ("is_published", "region_key", "season_key")
	search_fields = ("title", "slug", "owner__email", "owner__username")


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "tour", "created_at")
	list_filter = ("created_at",)
	search_fields = ("user__email", "user__username", "tour__title")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "tour", "travel_date", "travelers", "status", "total_price")
	list_filter = ("status", "travel_date")
	search_fields = ("user__email", "user__username", "tour__title", "full_name")


@admin.register(ContactRequest)
class ContactRequestAdmin(admin.ModelAdmin):
	list_display = ("id", "name", "email", "topic", "created_at")
	list_filter = ("topic",)
	search_fields = ("name", "email", "message")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
	list_display = ("id", "tour", "user", "rating", "created_at")
	list_filter = ("rating",)
	search_fields = ("tour__title", "user__email", "user__username")


@admin.register(SupportConversation)
class SupportConversationAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "assigned_manager", "created_at", "updated_at")
	search_fields = ("user__email", "user__username", "assigned_manager__email")


@admin.register(SupportMessage)
class SupportMessageAdmin(admin.ModelAdmin):
	list_display = ("id", "conversation", "sender", "created_at")
	search_fields = ("text", "sender__email", "sender__username")
