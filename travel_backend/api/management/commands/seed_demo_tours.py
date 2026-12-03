from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from api.models import Destination, Tour
from api.tour_content import DEMO_TOUR_TRANSLATIONS_V1


TOURS = [
    {
        "slug": "charyn-canyon-classic",
        "title": "Charyn Canyon Classic",
        "summary": "Weekend route through the Valley of Castles and canyon viewpoints near Almaty.",
        "destination": "Charyn Canyon",
        "region_key": "almaty",
        "season_key": "mid",
        "duration_text": "2 days / 1 night",
        "departure_city": "Almaty",
        "price": Decimal("42000.00"),
        "rating": 4.9,
        "popular": True,
        "hero_label": "Canyon Escape",
        "image_url": "/images/tours/charyn-canyon.jpg",
    },
    {
        "slug": "burabay-lakes-weekend",
        "title": "Burabay Lakes Weekend",
        "summary": "A relaxed day trip from Astana with forest walks and lake views.",
        "destination": "Burabay National Park",
        "region_key": "akmola",
        "season_key": "all",
        "duration_text": "1 day",
        "departure_city": "Astana",
        "price": Decimal("28000.00"),
        "rating": 4.7,
        "popular": True,
        "hero_label": "Lake Weekend",
        "image_url": "/images/tours/burabay-lake.png",
    },
    {
        "slug": "bozzhyra-expedition",
        "title": "Bozzhyra Expedition",
        "summary": "Jeep route across Mangystau with cliff panoramas and an overnight camp.",
        "destination": "Bozzhyra Valley",
        "region_key": "mangystau",
        "season_key": "mid",
        "duration_text": "3 days / 2 nights",
        "departure_city": "Aktau",
        "price": Decimal("88000.00"),
        "rating": 5.0,
        "popular": True,
        "hero_label": "Desert Drive",
        "image_url": "/images/tours/bozzhyra-valley.jpg",
    },
    {
        "slug": "turkestan-heritage-route",
        "title": "Turkestan Heritage Route",
        "summary": "Cultural itinerary around the Yasawi mausoleum and the old city.",
        "destination": "Turkestan",
        "region_key": "turkestan",
        "season_key": "mid",
        "duration_text": "2 days / 1 night",
        "departure_city": "Shymkent",
        "price": Decimal("51000.00"),
        "rating": 4.8,
        "popular": False,
        "hero_label": "Heritage Route",
        "image_url": "/images/tours/turkestan-yasawi.jpg",
    },
    {
        "slug": "kolsai-kaindy-lakes",
        "title": "Kolsai and Kaindy Lakes",
        "summary": "A mountain escape to Kolsai's alpine lakes and the sunken spruce forest of Kaindy.",
        "destination": "Kolsai and Kaindy Lakes",
        "region_key": "almaty",
        "season_key": "mid",
        "duration_text": "2 days / 1 night",
        "departure_city": "Almaty",
        "price": Decimal("68000.00"),
        "rating": 4.9,
        "popular": True,
        "hero_label": "Alpine Lakes",
        "image_url": "/images/tours/kolsai-lakes.png",
    },
    {
        "slug": "altyn-emel-singing-dunes",
        "title": "Altyn-Emel Singing Dunes",
        "summary": "Explore the Singing Dune, the chalk-colored Aktau Mountains, and the wide steppe of Altyn-Emel.",
        "destination": "Altyn-Emel National Park",
        "region_key": "zhetysu",
        "season_key": "mid",
        "duration_text": "2 days / 1 night",
        "departure_city": "Almaty",
        "price": Decimal("74000.00"),
        "rating": 4.8,
        "popular": True,
        "hero_label": "Singing Dunes",
        "image_url": "/images/tours/altyn-emel-singing-dunes.png",
    },
    {
        "slug": "aksu-zhabagly-wildlife",
        "title": "Aksu-Zhabagly Nature Trails",
        "summary": "Walk flower-rich mountain trails and explore the landscapes of Kazakhstan's oldest nature reserve.",
        "destination": "Aksu-Zhabagly Nature Reserve",
        "region_key": "turkestan",
        "season_key": "mid",
        "duration_text": "2 days / 1 night",
        "departure_city": "Shymkent",
        "price": Decimal("59000.00"),
        "rating": 4.8,
        "popular": False,
        "hero_label": "Wild Mountain Trails",
        "image_url": "/images/tours/aksu-zhabagly-wildlife.png",
    },
    {
        "slug": "katon-karagay-altai",
        "title": "Katon-Karagay and the Altai",
        "summary": "A remote Altai journey through cedar forests, high valleys, and the scenic Rakhmanov Springs area.",
        "destination": "Katon-Karagay National Park",
        "region_key": "east-kazakhstan",
        "season_key": "mid",
        "duration_text": "4 days / 3 nights",
        "departure_city": "Oskemen",
        "price": Decimal("128000.00"),
        "rating": 5.0,
        "popular": True,
        "hero_label": "Altai Escape",
        "image_url": "/images/tours/katon-karagay-altai.png",
    },
    {
        "slug": "bayanaul-lakes-and-rocks",
        "title": "Bayanaul Lakes and Rock Formations",
        "summary": "Discover Zhasybay Lake, pine-covered hills, and the unusual granite formations of Bayanaul.",
        "destination": "Bayanaul National Park",
        "region_key": "pavlodar",
        "season_key": "mid",
        "duration_text": "2 days / 1 night",
        "departure_city": "Pavlodar",
        "price": Decimal("52000.00"),
        "rating": 4.7,
        "popular": False,
        "hero_label": "Granite Highlands",
        "image_url": "/images/tours/bayanaul-lakes-and-rocks.png",
    },
    {
        "slug": "alakol-lakeside-retreat",
        "title": "Alakol Lakeside Retreat",
        "summary": "Slow down on the shores of Alakol with open-water views, quiet beaches, and sunset walks.",
        "destination": "Lake Alakol",
        "region_key": "zhetysu",
        "season_key": "mid",
        "duration_text": "3 days / 2 nights",
        "departure_city": "Taldykorgan",
        "price": Decimal("65000.00"),
        "rating": 4.7,
        "popular": False,
        "hero_label": "Blue Horizon",
        "image_url": "/images/tours/alakol-lakeside-retreat.png",
    },
    {
        "slug": "aral-sea-heritage",
        "title": "Aral Sea and Barsakelmes",
        "summary": "Explore Aralsk and the changing Aral Sea, with a guided visit to the Barsakelmes area.",
        "destination": "Aral Sea and Barsakelmes",
        "region_key": "kyzylorda",
        "season_key": "mid",
        "duration_text": "3 days / 2 nights",
        "departure_city": "Kyzylorda",
        "price": Decimal("105000.00"),
        "rating": 4.8,
        "popular": False,
        "hero_label": "Stories of the Aral",
        "image_url": "/images/tours/aral-sea-heritage.png",
    },
    {
        "slug": "korgalzhyn-flamingo-wetlands",
        "title": "Korgalzhyn Flamingo Wetlands",
        "summary": "A birdwatching trip to the lakes and reed beds of the Korgalzhyn wetlands, especially lively in migration season.",
        "destination": "Korgalzhyn State Nature Reserve",
        "region_key": "akmola",
        "season_key": "mid",
        "duration_text": "1 day",
        "departure_city": "Astana",
        "price": Decimal("38000.00"),
        "rating": 4.8,
        "popular": True,
        "hero_label": "Flamingo Country",
        "image_url": "/images/tours/korgalzhyn-flamingo-wetlands.png",
    },
]

IMAGE_SLUGS_TO_SYNC = {
    "burabay-lakes-weekend",
    "kolsai-kaindy-lakes",
    "kolsai-kaindy-lakes",
    "altyn-emel-singing-dunes",
    "aksu-zhabagly-wildlife",
    "katon-karagay-altai",
    "bayanaul-lakes-and-rocks",
    "alakol-lakeside-retreat",
    "aral-sea-heritage",
    "korgalzhyn-flamingo-wetlands",
}


class Command(BaseCommand):
    help = "Add sample tours to a fresh NomadTrips database. Run after creating a staff user."

    def handle(self, *args, **options):
        owner = get_user_model().objects.filter(is_staff=True).order_by("id").first()
        if owner is None:
            raise CommandError("Create a staff user with createsuperuser before seeding tours.")

        created_count = 0
        updated_image_count = 0
        for item in TOURS:
            destination, _ = Destination.objects.get_or_create(
                name=item["destination"],
                country="Kazakhstan",
            )
            tour, created = Tour.objects.get_or_create(
                slug=item["slug"],
                defaults={
                    **{key: value for key, value in item.items() if key != "destination"},
                    "destination": destination,
                    "owner": owner,
                    "is_published": True,
                    "translations": DEMO_TOUR_TRANSLATIONS_V1[item["slug"]],
                },
            )
            created_count += int(created)
            if not created and item["slug"] in IMAGE_SLUGS_TO_SYNC and tour.image_url != item["image_url"]:
                tour.image_url = item["image_url"]
                tour.save(update_fields=["image_url"])
                updated_image_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {created_count} sample tours; updated {updated_image_count} generated tour images."
            )
        )
