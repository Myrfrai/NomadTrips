from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Q
from decimal import Decimal
from uuid import UUID
from google.genai.errors import APIError
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AccountProfile, Booking, ContactRequest, Destination, Favorite, Review, SupportConversation, SupportMessage, Tour
from .assistant import answer_travel_question
from .auth_flow import ChallengeError, challenge_payload, issue_challenge, resend_challenge, verify_challenge
from .tour_content import LANGUAGES, TRANSLATED_TOUR_FIELDS, translated_field
from .serializers import (
    AdminTourOverviewSerializer,
    AdminUserOverviewSerializer,
    AccountProfileUpdateSerializer,
    AdminManagerCreateSerializer,
    AvatarUploadSerializer,
    BookingCreateSerializer,
    BookingApprovalSerializer,
    BookingSerializer,
    ContactRequestSerializer,
    DestinationSerializer,
    LoginSerializer,
    LogoutSerializer,
    RegisterSerializer,
    REGION_NAMES,
    SEASON_NAMES,
    TOUR_TRANSLATIONS,
    ReviewCreateSerializer,
    ReviewSerializer,
    SupportConversationCreateSerializer,
    SupportConversationSerializer,
    SupportMessageCreateSerializer,
    SupportMessageSerializer,
    TourSerializer,
    TourWriteSerializer,
    user_to_profile,
)


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({"messageKey": "errors.invalidCredentials"}, status=status.HTTP_400_BAD_REQUEST)
    user = serializer.validated_data["user"]

    try:
        challenge = issue_challenge(
            email=user.email,
            purpose="login",
            user=user,
            language=request.data.get("language", "en"),
        )
    except ChallengeError as exc:
        return Response({"messageKey": exc.key}, status=exc.status_code)
    return Response(challenge_payload(challenge), status=status.HTTP_202_ACCEPTED)


@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({"messageKey": "errors.registrationInvalid"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        challenge = issue_challenge(
            email=serializer.validated_data["email"],
            purpose="register",
            name=serializer.validated_data["name"],
            password_hash=make_password(serializer.validated_data["password"]),
            language=request.data.get("language", "en"),
        )
    except ChallengeError as exc:
        return Response({"messageKey": exc.key}, status=exc.status_code)
    return Response(challenge_payload(challenge), status=status.HTTP_202_ACCEPTED)


@api_view(["POST"])
@permission_classes([AllowAny])
def verify_code_view(request):
    try:
        challenge_id = UUID(str(request.data.get("challengeId", "")))
    except (TypeError, ValueError):
        return Response({"messageKey": "auth.codeInvalid"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        user, purpose = verify_challenge(challenge_id, request.data.get("code"))
    except ChallengeError as exc:
        return Response({"messageKey": exc.key}, status=exc.status_code)
    refresh = RefreshToken.for_user(user)
    return Response(
        {"access": str(refresh.access_token), "refresh": str(refresh), "user": user_to_profile(user, request)},
        status=status.HTTP_201_CREATED if purpose == "register" else status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def resend_code_view(request):
    try:
        challenge_id = UUID(str(request.data.get("challengeId", "")))
    except (TypeError, ValueError):
        return Response({"messageKey": "auth.codeInvalid"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        challenge = resend_challenge(challenge_id, request.data.get("language", "en"))
    except ChallengeError as exc:
        return Response({"messageKey": exc.key}, status=exc.status_code)
    return Response(challenge_payload(challenge), status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([AllowAny])
def logout_view(request):
    serializer = LogoutSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    refresh_value = serializer.validated_data.get("refresh")

    if refresh_value:
        try:
            token = RefreshToken(refresh_value)
            token.blacklist()
        except Exception:
            pass

    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me_view(request):
    if request.method == "PATCH":
        serializer = AccountProfileUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"messageKey": "profile.invalidDetails"}, status=status.HTTP_400_BAD_REQUEST)
        serializer.update_user(request.user)
    return Response(user_to_profile(request.user, request), status=status.HTTP_200_OK)


@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def avatar_view(request):
    profile, _ = AccountProfile.objects.get_or_create(user=request.user)
    if request.method == "DELETE":
        if profile.avatar:
            profile.avatar.delete(save=True)
        return Response(user_to_profile(request.user, request), status=status.HTTP_200_OK)

    serializer = AvatarUploadSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({"messageKey": "profile.invalidAvatar"}, status=status.HTTP_400_BAD_REQUEST)
    old_name = profile.avatar.name if profile.avatar else ""
    upload = serializer.validated_data["avatar"]
    upload.name = "avatar." + {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}[upload.image.format]
    profile.avatar = upload
    profile.save(update_fields=["avatar"])
    if old_name:
        profile.avatar.storage.delete(old_name)
    return Response(user_to_profile(request.user, request), status=status.HTTP_200_OK)


class DestinationListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        destinations = Destination.objects.all().order_by("country", "name")
        return Response(DestinationSerializer(destinations, many=True).data, status=status.HTTP_200_OK)


class FavoriteListAPIView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		favorites = (
			Favorite.objects.select_related("tour", "tour__destination", "tour__owner")
			.filter(user=request.user, tour__is_published=True)
			.order_by("-created_at", "-id")
		)
		tours = [favorite.tour for favorite in favorites]
		return Response(
			{
				"tourIds": [tour.id for tour in tours],
				"tours": TourSerializer(tours, many=True).data,
			},
			status=status.HTTP_200_OK,
		)


class FavoriteDetailAPIView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request, tour_id):
		tour = Tour.objects.filter(pk=tour_id, is_published=True).first()
		if not tour:
			return Response({"messageKey": "errors.tourNotFound"}, status=status.HTTP_404_NOT_FOUND)
		_, created = Favorite.objects.get_or_create(user=request.user, tour=tour)
		return Response(
			{"isFavorite": True, "tourId": tour.id},
			status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
		)

	def delete(self, request, tour_id):
		Favorite.objects.filter(user=request.user, tour_id=tour_id).delete()
		return Response(status=status.HTTP_204_NO_CONTENT)


def _published_tours(search="", language="en", region="", season="", max_price=None):
    tours = Tour.objects.select_related("destination", "owner").filter(is_published=True).order_by("-created_at")

    if search:
        for term in search.split():
            folded_term = term.casefold()
            locale_index = {"ru": 0, "kz": 1, "en": 2}[language]
            translated_slugs = [
                slug
                for slug, fields in TOUR_TRANSLATIONS.items()
                if any(folded_term in values[locale_index].casefold() for values in fields.values())
            ]
            translated_regions = [
                key for key, names in REGION_NAMES.items() if folded_term in names[language].casefold()
            ]
            translated_seasons = [
                key for key, names in SEASON_NAMES.items() if folded_term in names[language].casefold()
            ]
            translated_content = Q()
            for field in TRANSLATED_TOUR_FIELDS:
                for translated_language in LANGUAGES:
                    translated_content |= Q(
                        **{f"translations__{field}__{translated_language}__icontains": term}
                    )
            tours = tours.filter(
                Q(title__icontains=term)
                | Q(summary__icontains=term)
                | Q(destination__name__icontains=term)
                | Q(destination__country__icontains=term)
                | Q(departure_city__icontains=term)
                | Q(region_key__icontains=term)
                | Q(hero_label__icontains=term)
                | Q(duration_text__icontains=term)
                | Q(slug__in=translated_slugs)
                | Q(region_key__in=translated_regions)
                | Q(season_key__in=translated_seasons)
                | translated_content
            )
    if region:
        tours = tours.filter(region_key=region)
    if season:
        tours = tours.filter(season_key=season)
    if max_price:
        try:
            tours = tours.filter(price__lte=float(max_price))
        except (TypeError, ValueError):
            pass
    return tours.annotate(
        review_average=Avg("reviews__rating"),
        review_count=Count("reviews__id"),
    )


class SearchAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        search = (request.query_params.get("q") or request.query_params.get("search") or "").strip()
        language = (request.query_params.get("language") or "en").strip().lower()
        if language not in {"ru", "kz", "en"}:
            language = "en"
        if not search:
            return Response({"query": "", "tours": [], "destinations": []}, status=status.HTTP_200_OK)

        tours = _published_tours(
            search,
            language,
            (request.query_params.get("region") or "").strip().lower(),
            (request.query_params.get("season") or "").strip().lower(),
            request.query_params.get("maxPrice"),
        )[:12]
        destination_ids = tours.values_list("destination_id", flat=True)
        destinations = Destination.objects.all().order_by("country", "name")
        for term in search.split():
            destinations = destinations.filter(
                Q(id__in=destination_ids)
                | Q(name__icontains=term)
                | Q(country__icontains=term)
                | Q(description__icontains=term)
            )
        return Response(
            {
                "query": search,
                "tours": TourSerializer(tours, many=True).data,
                "destinations": DestinationSerializer(destinations[:12], many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class TourListCreateAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        search = (request.query_params.get("search") or "").strip()
        language = (request.query_params.get("language") or "en").strip().lower()
        if language not in {"ru", "kz", "en"}:
            language = "en"
        tours = _published_tours(
            search,
            language,
            (request.query_params.get("region") or "").strip().lower(),
            (request.query_params.get("season") or "").strip().lower(),
            request.query_params.get("maxPrice"),
        )
        serializer = TourSerializer(tours, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        if not request.user.is_superuser:
            return Response({"detail": "Only admins can create tours"}, status=status.HTTP_403_FORBIDDEN)
        serializer = TourWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tour = serializer.save(owner=request.user)
        return Response(TourSerializer(tour).data, status=status.HTTP_201_CREATED)


class PopularToursAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        tours = (
            Tour.objects.select_related("destination", "owner")
            .filter(is_published=True)
            .annotate(
                review_average=Avg("reviews__rating"),
                review_count=Count("reviews__id"),
            )
            .filter(review_average__gte=Decimal("4.5"))
            .order_by("-created_at")
        )
        serializer = TourSerializer(tours, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class TourDetailAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_object(self, pk):
        try:
            return Tour.objects.annotate(
                review_average=Avg("reviews__rating"),
                review_count=Count("reviews__id"),
            ).get(pk=pk)
        except Tour.DoesNotExist:
            return None

    def get(self, request, pk):
        tour = self.get_object(pk)
        if tour is None:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = TourSerializer(tour)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        tour = self.get_object(pk)
        if tour is None:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        if not request.user.is_superuser:
            return Response({"detail": "Only admins can update tours"}, status=status.HTTP_403_FORBIDDEN)
        serializer = TourWriteSerializer(tour, data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save(owner=request.user)
        return Response(TourSerializer(updated).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        tour = self.get_object(pk)
        if tour is None:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        if not request.user.is_superuser:
            return Response({"detail": "Only admins can delete tours"}, status=status.HTTP_403_FORBIDDEN)
        tour.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def _may_write_review(user):
    if not user or not user.is_authenticated or user.is_superuser or user.is_staff:
        return False
    role = AccountProfile.objects.filter(user=user).values_list("role", flat=True).first()
    return role != AccountProfile.ROLE_MANAGER


class TourReviewsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        tour = Tour.objects.filter(pk=pk, is_published=True).first()
        if tour is None:
            return Response({"messageKey": "errors.tourNotFound"}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        has_reviewed = bool(
            user.is_authenticated and Review.objects.filter(tour=tour, user=user).exists()
        )
        can_review = bool(
            _may_write_review(user)
            and Booking.objects.filter(tour=tour, user=user, status=Booking.STATUS_CONFIRMED).exists()
            and not has_reviewed
        )
        can_edit_review = bool(
            _may_write_review(user)
            and has_reviewed
            and Booking.objects.filter(tour=tour, user=user, status=Booking.STATUS_CONFIRMED).exists()
        )
        reviews = Review.objects.select_related("user").filter(tour=tour).order_by("-created_at", "-id")
        return Response(
            {
                "reviews": ReviewSerializer(reviews, many=True, context={"request": request}).data,
                "canReview": can_review,
                "canEditReview": can_edit_review,
                "hasReviewed": has_reviewed,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request, pk):
        if not request.user.is_authenticated:
            return Response({"messageKey": "errors.authRequired"}, status=status.HTTP_401_UNAUTHORIZED)
        if not _may_write_review(request.user):
            return Response({"messageKey": "reviews.errors.travelerOnly"}, status=status.HTTP_403_FORBIDDEN)

        tour = Tour.objects.filter(pk=pk, is_published=True).first()
        if tour is None:
            return Response({"messageKey": "errors.tourNotFound"}, status=status.HTTP_404_NOT_FOUND)
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not Booking.objects.filter(
            tour=tour,
            user=request.user,
            status=Booking.STATUS_CONFIRMED,
        ).exists():
            return Response({"messageKey": "reviews.errors.bookingRequired"}, status=status.HTTP_403_FORBIDDEN)

        try:
            with transaction.atomic():
                review = Review.objects.create(
                    tour=tour,
                    user=request.user,
                    rating=serializer.validated_data["rating"],
                    comment=serializer.validated_data["comment"],
                )
        except IntegrityError:
            return Response({"messageKey": "reviews.errors.alreadyReviewed"}, status=status.HTTP_409_CONFLICT)

        return Response(
            ReviewSerializer(review, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class ReviewDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if not _may_write_review(request.user):
            return Response({"messageKey": "reviews.errors.travelerOnly"}, status=status.HTTP_403_FORBIDDEN)

        review = Review.objects.select_related("tour").filter(pk=pk, user=request.user).first()
        if review is None:
            return Response({"messageKey": "errors.bookingNotFound"}, status=status.HTTP_404_NOT_FOUND)
        if not Booking.objects.filter(
            tour=review.tour,
            user=request.user,
            status=Booking.STATUS_CONFIRMED,
        ).exists():
            return Response({"messageKey": "reviews.errors.bookingRequired"}, status=status.HTTP_403_FORBIDDEN)

        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review.rating = serializer.validated_data["rating"]
        review.comment = serializer.validated_data["comment"]
        review.save(update_fields=["rating", "comment"])
        return Response(
            ReviewSerializer(review, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class BookingListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookings = Booking.objects.select_related("tour", "user").filter(user=request.user).order_by("-created_at")
        serializer = BookingSerializer(bookings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tour = Tour.objects.filter(pk=serializer.validated_data["tourId"], is_published=True).first()
        if not tour:
            return Response({"message": "Tour not found", "messageKey": "errors.tourNotFound"}, status=status.HTTP_404_NOT_FOUND)

        travel_date = serializer.validated_data["travelDate"]
        if tour.season_key.lower() != "all" and travel_date.month in (12, 1, 2):
            raise serializers.ValidationError({"messageKey": "booking.errors.winterUnavailable"})

        travelers = serializer.validated_data["travelers"]
        booking = Booking.objects.create(
            tour=tour,
            user=request.user,
            full_name=serializer.validated_data["fullName"],
            phone=serializer.validated_data["phone"],
            travelers=travelers,
            travel_date=serializer.validated_data["travelDate"],
            comment=serializer.validated_data.get("comment", ""),
            total_price=tour.price * travelers,
        )
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class IsBookingApprover(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return AccountProfile.objects.filter(
            user=request.user,
            role=AccountProfile.ROLE_MANAGER,
        ).exists()


class IsSuperuser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


class BookingApprovalAPIView(APIView):
    permission_classes = [IsAuthenticated, IsBookingApprover]

    def get(self, request):
        bookings = Booking.objects.select_related("tour", "user").filter(
            status=Booking.STATUS_PENDING,
        ).order_by("created_at")
        return Response(BookingApprovalSerializer(bookings, many=True).data, status=status.HTTP_200_OK)

    def post(self, request, pk):
        return self._review_booking(request, pk, Booking.STATUS_CONFIRMED)

    def _review_booking(self, request, pk, new_status):
        with transaction.atomic():
            booking = Booking.objects.select_for_update().select_related("tour", "user").filter(pk=pk).first()
            if not booking:
                return Response({"messageKey": "errors.bookingNotFound"}, status=status.HTTP_404_NOT_FOUND)
            if booking.user_id == request.user.id:
                return Response({"messageKey": "errors.bookingSelfApproval"}, status=status.HTTP_403_FORBIDDEN)
            if booking.status != Booking.STATUS_PENDING:
                return Response({"messageKey": "errors.bookingAlreadyReviewed"}, status=status.HTTP_409_CONFLICT)
            booking.status = new_status
            booking.save(update_fields=["status"])
        return Response(BookingApprovalSerializer(booking).data, status=status.HTTP_200_OK)


class BookingRejectionAPIView(BookingApprovalAPIView):
    def post(self, request, pk):
        return self._review_booking(request, pk, Booking.STATUS_REJECTED)


class MyBookingsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookings = Booking.objects.select_related("tour", "user").filter(user=request.user).order_by("-created_at")
        return Response(BookingSerializer(bookings, many=True).data, status=status.HTTP_200_OK)


class CancelBookingAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        booking = Booking.objects.select_related("tour", "user").filter(pk=pk).first()
        if not booking:
            return Response({"message": "Booking not found", "messageKey": "errors.bookingNotFound"}, status=status.HTTP_404_NOT_FOUND)
        if booking.user_id != request.user.id:
            return Response({"message": "Forbidden", "messageKey": "errors.bookingForbidden"}, status=status.HTTP_403_FORBIDDEN)
        booking.status = Booking.STATUS_CANCELLED
        booking.save(update_fields=["status"])
        return Response(BookingSerializer(booking).data, status=status.HTTP_200_OK)


class ContactsCreateAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ContactRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        inquiry = ContactRequest.objects.create(**serializer.validated_data)
        return Response(
            {"id": inquiry.id, "message": ""},
            status=status.HTTP_201_CREATED,
        )


def _is_support_agent(user):
    return bool(
        user.is_authenticated
        and (user.is_superuser or AccountProfile.objects.filter(user=user, role=AccountProfile.ROLE_MANAGER).exists())
    )


class SupportConversationListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        conversations = SupportConversation.objects.select_related("user", "assigned_manager").prefetch_related(
            "messages__sender"
        )
        if request.user.is_superuser:
            pass
        elif _is_support_agent(request.user):
            conversations = conversations.filter(Q(assigned_manager__isnull=True) | Q(assigned_manager=request.user))
        else:
            conversations = conversations.filter(user=request.user)[:1]
        return Response(
            SupportConversationSerializer(conversations, many=True, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        if request.user.is_staff or _is_support_agent(request.user):
            return Response({"messageKey": "support.errors.travelerOnly"}, status=status.HTTP_403_FORBIDDEN)
        serializer = SupportConversationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conversation = SupportConversation.objects.filter(user=request.user).first()
        if conversation is None:
            try:
                with transaction.atomic():
                    conversation = SupportConversation.objects.create(user=request.user)
                    SupportMessage.objects.create(
                        conversation=conversation,
                        sender=request.user,
                        text=serializer.validated_data["question"],
                    )
            except IntegrityError:
                conversation = SupportConversation.objects.filter(user=request.user).first()
                if conversation is None:
                    raise
        conversation = SupportConversation.objects.select_related("user", "assigned_manager").prefetch_related(
            "messages__sender"
        ).get(pk=conversation.pk)
        return Response(
            SupportConversationSerializer(conversation, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class SupportConversationMessagesAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_accessible_conversation(self, request, pk):
        conversation = SupportConversation.objects.select_related("user", "assigned_manager").filter(pk=pk).first()
        if conversation is None:
            return None, Response({"messageKey": "support.errors.notFound"}, status=status.HTTP_404_NOT_FOUND)
        if _is_support_agent(request.user):
            if (
                not request.user.is_superuser
                and conversation.assigned_manager_id is not None
                and conversation.assigned_manager_id != request.user.id
            ):
                return None, Response({"messageKey": "support.errors.forbidden"}, status=status.HTTP_403_FORBIDDEN)
            return conversation, None
        if conversation.user_id != request.user.id:
            return None, Response({"messageKey": "support.errors.forbidden"}, status=status.HTTP_403_FORBIDDEN)
        return conversation, None

    def get(self, request, pk):
        conversation, error = self._get_accessible_conversation(request, pk)
        if error:
            return error
        messages = conversation.messages.select_related("sender").all()
        return Response(
            SupportMessageSerializer(messages, many=True, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request, pk):
        conversation, error = self._get_accessible_conversation(request, pk)
        if error:
            return error
        serializer = SupportMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            if _is_support_agent(request.user) and not request.user.is_superuser and conversation.assigned_manager_id is None:
                conversation.assigned_manager = request.user
                conversation.save(update_fields=["assigned_manager"])
            message = SupportMessage.objects.create(
                conversation=conversation,
                sender=request.user,
                text=serializer.validated_data["text"],
            )
            conversation.save(update_fields=["updated_at"])
        return Response(
            SupportMessageSerializer(message, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class TravelAssistantAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "assistant"

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({"messageKey": "chat.invalidMessage"}, status=status.HTTP_400_BAD_REQUEST)
        message = request.data.get("message")
        history = request.data.get("history", [])
        language = request.data.get("language", "en")

        if not isinstance(message, str) or not 1 <= len(message.strip()) <= 1000:
            return Response({"messageKey": "chat.invalidMessage"}, status=status.HTTP_400_BAD_REQUEST)
        if language not in ("ru", "kz", "en"):
            return Response({"messageKey": "chat.invalidMessage"}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(history, list) or len(history) > 12 or any(
            not isinstance(item, dict)
            or item.get("role") not in ("user", "assistant")
            or not isinstance(item.get("content"), str)
            or not 1 <= len(item["content"].strip()) <= 4000
            for item in history
        ):
            return Response({"messageKey": "chat.invalidMessage"}, status=status.HTTP_400_BAD_REQUEST)
        if not settings.GEMINI_API_KEY:
            return Response({"messageKey": "chat.unavailable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            reply = answer_travel_question(message.strip(), history, language)
        except APIError:
            return Response({"messageKey": "chat.failed"}, status=status.HTTP_502_BAD_GATEWAY)

        if not reply:
            return Response({"messageKey": "chat.failed"}, status=status.HTTP_502_BAD_GATEWAY)
        return Response({"reply": reply}, status=status.HTTP_200_OK)


class AdminUsersOverviewAPIView(APIView):
    permission_classes = [IsSuperuser]

    def get(self, request):
        data = []
        users = request.user.__class__.objects.prefetch_related("owned_tours", "bookings__tour").all().order_by("id")
        for user in users:
            owned_tours = [
                {"id": tour.id, "title": tour.title, "slug": tour.slug}
                for tour in user.owned_tours.all().order_by("id")
            ]
            booked_tours = [
                {
                    "bookingId": booking.id,
                    "tourId": booking.tour_id,
                    "tourTitle": booking.tour.title,
                    "status": booking.status,
                }
                for booking in user.bookings.all().order_by("id")
            ]
            data.append(
                {
                    "id": user.id,
                    "email": user.email,
                    "username": user.username,
                    "role": (
                        "admin" if user.is_superuser
                        else user.account_profile.role if hasattr(user, "account_profile")
                        else "traveler"
                    ),
                    "ownedTours": owned_tours,
                    "bookedTours": booked_tours,
                }
            )
        serializer = AdminUserOverviewSerializer(data, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AdminManagerCreateAPIView(APIView):
    permission_classes = [IsSuperuser]

    def post(self, request):
        serializer = AdminManagerCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(user_to_profile(user, request), status=status.HTTP_201_CREATED)


class AdminToursOverviewAPIView(APIView):
    permission_classes = [IsSuperuser]

    def get(self, request):
        tours = (
            Tour.objects.select_related("owner", "destination")
            .prefetch_related("bookings")
            .annotate(review_average=Avg("reviews__rating"), review_count=Count("reviews__id"))
            .all()
            .order_by("id")
        )
        data = [
            {
                "id": tour.id,
                "title": tour.title,
                "slug": tour.slug,
                "owner": {
                    "id": tour.owner.id,
                    "email": tour.owner.email,
                    "username": tour.owner.username,
                },
                "destination": {
                    "id": tour.destination.id,
                    "name": tour.destination.name,
                    "country": tour.destination.country,
                },
                "destinationId": tour.destination.id,
                "bookingsCount": tour.bookings.count(),
                "summary": tour.summary,
                "translations": {
                    field: translated_field(
                        tour,
                        field,
                        {
                            "title": tour.title,
                            "summary": tour.summary,
                            "duration": tour.duration_text,
                            "departure": tour.departure_city,
                            "heroLabel": tour.hero_label,
                        }[field],
                    )
                    for field in TRANSLATED_TOUR_FIELDS
                },
                "price": float(tour.price),
                "regionKey": tour.region_key,
                "seasonKey": tour.season_key,
                "durationText": tour.duration_text,
                "departureCity": tour.departure_city,
                "rating": round(float(tour.review_average), 1) if tour.review_average is not None else None,
                "reviewCount": tour.review_count,
                "popular": tour.review_average is not None and tour.review_average >= Decimal("4.5"),
                "heroLabel": tour.hero_label,
                "imageUrl": tour.image_url,
                "isPublished": tour.is_published,
            }
            for tour in tours
        ]
        serializer = AdminTourOverviewSerializer(data, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
