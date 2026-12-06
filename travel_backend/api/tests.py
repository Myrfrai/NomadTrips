from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .assistant import answer_travel_question
from .management.commands.seed_demo_tours import TOURS
from .models import Destination, Favorite, Tour
from .tour_content import DEMO_TOUR_TRANSLATIONS, DEMO_TOUR_TRANSLATIONS_V1


class DemoTourSeedTests(TestCase):
    def test_seed_command_creates_all_tours_with_translations(self):
        get_user_model().objects.create_user(username="seed-manager", is_staff=True)

        call_command("seed_demo_tours", stdout=StringIO())

        tours = {tour.slug: tour for tour in Tour.objects.all()}
        self.assertEqual(set(tours), {item["slug"] for item in TOURS})
        for slug, tour in tours.items():
            self.assertEqual(tour.translations, DEMO_TOUR_TRANSLATIONS[slug])


class TravelAssistantAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = "/api/assistant/chat"

    def test_rejects_empty_message(self):
        response = self.client.post(self.url, {"message": "   "}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["messageKey"], "chat.invalidMessage")

    @override_settings(GEMINI_API_KEY="")
    def test_reports_missing_api_key(self):
        response = self.client.post(self.url, {"message": "Which tour is best?"}, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["messageKey"], "chat.unavailable")

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("api.views.answer_travel_question", return_value="Try Charyn Canyon.")
    def test_returns_model_reply_with_recent_history(self, answer):
        payload = {
            "message": "What about weekends?",
            "history": [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}],
            "language": "en",
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["reply"], "Try Charyn Canyon.")
        answer.assert_called_once_with(payload["message"], payload["history"], payload["language"])

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("api.assistant.genai.Client")
    def test_model_receives_current_tour_catalog_and_history(self, gemini_client):
        owner = get_user_model().objects.create_user(username="manager")
        destination = Destination.objects.create(name="Charyn Canyon", country="Kazakhstan")
        Tour.objects.create(
            owner=owner,
            destination=destination,
            slug="charyn",
            title="Charyn Canyon Classic",
            price="42000.00",
        )
        client = gemini_client.return_value.__enter__.return_value
        client.models.generate_content.return_value.text = "Visit Charyn Canyon Classic."

        reply = answer_travel_question("Weekend trip?", [{"role": "assistant", "content": "Hello"}], "en")

        self.assertEqual(reply, "Visit Charyn Canyon Classic.")
        request = client.models.generate_content.call_args.kwargs
        self.assertIn("Charyn Canyon Classic", request["config"].system_instruction)
        self.assertIn("42000.00", request["config"].system_instruction)
        self.assertEqual(request["model"], "gemini-3.5-flash-lite")
        self.assertEqual([item.role for item in request["contents"]], ["model", "user"])
        self.assertEqual([item.parts[0].text for item in request["contents"]], ["Hello", "Weekend trip?"])


class TourLocalizationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user(username="tour-manager", is_staff=True, is_superuser=True)
        cls.destination = Destination.objects.create(name="Charyn Canyon", country="Kazakhstan")
        cls.tour = Tour.objects.create(
            owner=cls.owner,
            destination=cls.destination,
            slug="charyn-canyon-classic",
            title="Charyn Canyon Classic",
            summary="Weekend route through the canyon.",
            duration_text="2 days / 1 night",
            departure_city="Almaty",
            price="42000.00",
            translations=DEMO_TOUR_TRANSLATIONS_V1["charyn-canyon-classic"],
        )

    def test_catalog_translates_tour_content_in_all_three_languages(self):
        response = APIClient().get("/api/tours")

        self.assertEqual(response.status_code, 200)
        tour = response.data[0]
        for field in ("name", "summary", "duration", "departure", "heroLabel"):
            self.assertEqual(set(tour[field]), {"ru", "kz", "en"})
            self.assertNotEqual(tour[field]["ru"], tour[field]["en"])
            self.assertNotEqual(tour[field]["kz"], tour[field]["en"])
        self.assertEqual(tour["includes"], [])

    def test_search_finds_kazakh_tour_name(self):
        response = APIClient().get("/api/tours", {"search": "Шарын"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([tour["slug"] for tour in response.data], [self.tour.slug])

    def test_search_returns_tours_and_destinations(self):
        response = APIClient().get("/api/search", {"search": "Charyn", "language": "en"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["query"], "Charyn")
        self.assertEqual([tour["slug"] for tour in response.data["tours"]], [self.tour.slug])
        self.assertEqual([destination["id"] for destination in response.data["destinations"]], [self.destination.id])

        kazakh = APIClient().get("/api/search", {"search": "Шарын", "language": "kz"})
        self.assertEqual([destination["id"] for destination in kazakh.data["destinations"]], [self.destination.id])

    def test_published_tour_requires_all_translations(self):
        client = APIClient()
        client.force_authenticate(user=self.owner)
        payload = {
            "destination": self.destination.id,
            "slug": "another-tour",
            "title": "Another tour",
            "summary": "Another description",
            "region_key": "almaty",
            "season_key": "mid",
            "duration_text": "1 day",
            "departure_city": "Almaty",
            "price": "10000.00",
            "rating": 4.5,
            "hero_label": "Short route",
            "is_published": True,
        }

        missing = client.post("/api/tours", payload, format="json")
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(str(missing.data["messageKey"][0]), "errors.invalidTranslations")

        payload["translations"] = DEMO_TOUR_TRANSLATIONS_V1["charyn-canyon-classic"]
        created = client.post("/api/tours", payload, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["name"]["kz"], "Шарынға классикалық тур")

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("api.assistant.genai.Client")
    def test_assistant_receives_catalog_in_selected_language(self, gemini_client):
        client = gemini_client.return_value.__enter__.return_value
        client.models.generate_content.return_value.text = "Жақсы сапар!"

        reply = answer_travel_question("Шарынға барғым келеді", [], "kz")

        self.assertEqual(reply, "Жақсы сапар!")
        instructions = client.models.generate_content.call_args.kwargs["config"].system_instruction
        self.assertIn("Шарынға классикалық тур", instructions)
        self.assertNotIn("Charyn Canyon Classic", instructions)


class AdminPanelPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager = get_user_model().objects.create_user(username="panel-manager", is_staff=True, is_superuser=True)
        cls.traveler = get_user_model().objects.create_user(username="panel-traveler")

    def test_admin_overviews_are_manager_only(self):
        client = APIClient()
        client.force_authenticate(user=self.traveler)
        self.assertEqual(client.get("/api/admin/users-overview").status_code, 403)
        self.assertEqual(client.get("/api/admin/tours-overview").status_code, 403)

        client.force_authenticate(user=self.manager)
        self.assertEqual(client.get("/api/admin/users-overview").status_code, 200)
        self.assertEqual(client.get("/api/admin/tours-overview").status_code, 200)

    def test_only_manager_can_create_update_and_delete_tours(self):
        destination = Destination.objects.create(name="Panel destination", country="Kazakhstan")
        payload = {
            "destination": destination.id,
            "slug": "panel-tour",
            "title": "Panel tour",
            "summary": "Admin-managed tour",
            "region_key": "almaty",
            "season_key": "all",
            "duration_text": "1 day",
            "departure_city": "Almaty",
            "price": "10000.00",
            "rating": 4.5,
            "hero_label": "Panel route",
            "is_published": True,
            "translations": DEMO_TOUR_TRANSLATIONS_V1["charyn-canyon-classic"],
        }
        client = APIClient()
        client.force_authenticate(user=self.traveler)
        self.assertEqual(client.post("/api/tours", payload, format="json").status_code, 403)

        client.force_authenticate(user=self.manager)
        created = client.post("/api/tours", payload, format="json")
        self.assertEqual(created.status_code, 201)
        tour_id = created.data["id"]
        payload["title"] = "Updated panel tour"
        payload["translations"] = {
            **payload["translations"],
            "title": {**payload["translations"]["title"], "en": "Updated panel tour"},
        }
        updated = client.put(f"/api/tours/{tour_id}", payload, format="json")
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["name"]["en"], "Updated panel tour")
        self.assertEqual(client.delete(f"/api/tours/{tour_id}").status_code, 204)


class FavoriteAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.owner = user_model.objects.create_user(username="favorite-owner")
        cls.traveler = user_model.objects.create_user(username="favorite-traveler")
        cls.destination = Destination.objects.create(name="Favorite destination", country="Kazakhstan")
        cls.tour = Tour.objects.create(
            owner=cls.owner,
            destination=cls.destination,
            slug="favorite-tour",
            title="Favorite tour",
            summary="A route to save",
            price="25000.00",
            is_published=True,
        )
        cls.draft = Tour.objects.create(
            owner=cls.owner,
            destination=cls.destination,
            slug="favorite-draft",
            title="Draft tour",
            price="25000.00",
            is_published=False,
        )

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.traveler)

    def test_favorites_require_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get("/api/favorites").status_code, 401)

    def test_user_can_add_list_and_remove_favorite(self):
        created = self.client.post(f"/api/favorites/{self.tour.id}", {}, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data, {"isFavorite": True, "tourId": self.tour.id})

        duplicate = self.client.post(f"/api/favorites/{self.tour.id}", {}, format="json")
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(Favorite.objects.filter(user=self.traveler, tour=self.tour).count(), 1)

        listed = self.client.get("/api/favorites")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.data["tourIds"], [self.tour.id])
        self.assertEqual(listed.data["tours"][0]["id"], self.tour.id)

        self.assertEqual(self.client.delete(f"/api/favorites/{self.tour.id}").status_code, 204)
        self.assertEqual(self.client.get("/api/favorites").data["tourIds"], [])

    def test_unpublished_tour_cannot_be_favorited(self):
        response = self.client.post(f"/api/favorites/{self.draft.id}", {}, format="json")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["messageKey"], "errors.tourNotFound")
