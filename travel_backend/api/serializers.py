import re
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Avg, Count
from django.utils import timezone
from rest_framework import serializers

from .models import AccountProfile, Booking, ContactRequest, Destination, Review, SupportConversation, SupportMessage, Tour
from .tour_content import LANGUAGES, TRANSLATED_TOUR_FIELDS, photo_credit, translated_field


User = get_user_model()


def localize(value: str):
    return {"ru": value, "kz": value, "en": value}


# The tour table currently stores one source-language value per field. Keep
# translations for the bundled tours here so the API can return the localized
# shape expected by the Angular client without changing the database schema.
TOUR_TRANSLATIONS = {
    "bozzhyra-expedition": {
        "title": ("Экспедиция в Бозжыру", "Бозжыраға экспедиция", "Bozzhyra Expedition"),
        "summary": (
            "Джип-маршрут по Мангистау со скальными панорамами и ночёвкой в лагере.",
            "Жартас панорамалары мен түнгі лагері бар Маңғыстау джип-маршруты.",
            "Jeep route across Mangystau with cliff panoramas and an overnight camp.",
        ),
        "duration": ("3 дня / 2 ночи", "3 күн / 2 түн", "3 days / 2 nights"),
        "departure": ("Актау", "Ақтау", "Aktau"),
        "hero": ("Пустынный маршрут", "Шөл бағыты", "Desert Drive"),
    },
    "burabay-lakes-weekend": {
        "title": ("Выходные на озёрах Бурабая", "Бурабай көлдеріндегі демалыс", "Burabay Lakes Weekend"),
        "summary": (
            "Спокойная однодневная поездка из Астаны: прогулки по лесу и виды на озёра.",
            "Астанадан бір күндік жайлы сапар: орман ішінде серуен және көл көріністері.",
            "A relaxed day trip from Astana with forest walks and lake views.",
        ),
        "duration": ("1 день", "1 күн", "1 day"),
        "departure": ("Астана", "Астана", "Astana"),
        "hero": ("Выходные у озера", "Көлдегі демалыс", "Lake Weekend"),
    },
    "charyn-canyon-classic": {
        "title": ("Классический Чарынский каньон", "Шарын шатқалының классикалық бағыты", "Charyn Canyon Classic"),
        "summary": (
            "Маршрут выходного дня по Долине замков и смотровым площадкам каньона рядом с Алматы.",
            "Алматы маңындағы қамалдар аңғары мен шатқалдың шолу алаңдарын қамтитын демалыс күнгі сапар.",
            "Weekend route through the Valley of Castles and canyon viewpoints near Almaty.",
        ),
        "duration": ("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": ("Алматы", "Алматы", "Almaty"),
        "hero": ("Каньон приключений", "Шатқалға саяхат", "Canyon Escape"),
    },
    "turkestan-heritage-route": {
        "title": ("Исторический маршрут по Туркестану", "Түркістанның тарихи бағыты", "Turkestan Heritage Route"),
        "summary": (
            "Культурный маршрут вокруг мавзолея Яссауи и старого города.",
            "Ясауи кесенесі мен ескі қаланы қамтитын мәдени бағыт.",
            "Cultural itinerary around the Yasawi mausoleum and the old city.",
        ),
        "duration": ("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": ("Шымкент", "Шымкент", "Shymkent"),
        "hero": ("Маршрут наследия", "Мұра бағыты", "Heritage Route"),
    },
    "kolsai-kaindy-lakes": {
        "title": ("Озёра Кольсай и Каинды", "Көлсай және Қайыңды көлдері", "Kolsai and Kaindy Lakes"),
        "summary": (
            "Поездка в горы к озёрам Кольсай и затопленному еловому лесу на озере Каинды.",
            "Көлсай көлдеріне және Қайыңды көліндегі су астындағы шыршалы орманға таулы сапар.",
            "A mountain escape to Kolsai's alpine lakes and the sunken spruce forest of Kaindy.",
        ),
        "duration": ("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": ("Алматы", "Алматы", "Almaty"),
        "hero": ("Горные озёра", "Тау көлдері", "Alpine Lakes"),
    },
    "altyn-emel-singing-dunes": {
        "title": ("Поющие барханы Алтын-Эмеля", "Алтын-Емелдің Әнші құмы", "Altyn-Emel Singing Dunes"),
        "summary": (
            "Поющие барханы, меловые горы Актау и бескрайние степи национального парка Алтын-Эмель.",
            "Әнші құм, Ақтау борлы таулары және Алтын-Емел ұлттық паркінің кең даласы.",
            "Explore the Singing Dune, the chalk-colored Aktau Mountains, and the wide steppe of Altyn-Emel.",
        ),
        "duration": ("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": ("Алматы", "Алматы", "Almaty"),
        "hero": ("Поющие барханы", "Әнші құм", "Singing Dunes"),
    },
    "aksu-zhabagly-wildlife": {
        "title": ("Тропы заповедника Аксу-Жабаглы", "Ақсу-Жабағылы қорығының соқпақтары", "Aksu-Zhabagly Nature Trails"),
        "summary": (
            "Прогулки по цветущим горным тропам старейшего природного заповедника Казахстана.",
            "Қазақстандағы ең көне табиғи қорықтың гүлге толы тау соқпақтарымен серуен.",
            "Walk flower-rich mountain trails and explore the landscapes of Kazakhstan's oldest nature reserve.",
        ),
        "duration": ("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": ("Шымкент", "Шымкент", "Shymkent"),
        "hero": ("Горные тропы", "Тау соқпақтары", "Wild Mountain Trails"),
    },
    "katon-karagay-altai": {
        "title": ("Катон-Карагай и Алтай", "Қатонқарағай мен Алтай", "Katon-Karagay and the Altai"),
        "summary": (
            "Путешествие по Алтаю через кедровые леса и высокогорные долины к району Рахмановских ключей.",
            "Самырсын ормандары мен биік тау аңғарлары арқылы Рахман қайнары маңына дейінгі Алтай сапары.",
            "A remote Altai journey through cedar forests, high valleys, and the scenic Rakhmanov Springs area.",
        ),
        "duration": ("4 дня / 3 ночи", "4 күн / 3 түн", "4 days / 3 nights"),
        "departure": ("Өскемен", "Өскемен", "Oskemen"),
        "hero": ("Алтайское путешествие", "Алтайға саяхат", "Altai Escape"),
    },
    "bayanaul-lakes-and-rocks": {
        "title": ("Озёра и скалы Баянаула", "Баянауыл көлдері мен жартастары", "Bayanaul Lakes and Rock Formations"),
        "summary": (
            "Озеро Жасыбай, сосновые холмы и необычные гранитные скалы национального парка Баянаул.",
            "Жасыбай көлі, қарағайлы төбелер және Баянауыл ұлттық паркінің ерекше гранит жартастары.",
            "Discover Zhasybay Lake, pine-covered hills, and the unusual granite formations of Bayanaul.",
        ),
        "duration": ("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": ("Павлодар", "Павлодар", "Pavlodar"),
        "hero": ("Гранитные горы", "Гранитті таулар", "Granite Highlands"),
    },
    "alakol-lakeside-retreat": {
        "title": ("Отдых на озере Алаколь", "Алакөл жағасындағы демалыс", "Alakol Lakeside Retreat"),
        "summary": (
            "Отдых на берегу Алаколя: просторные виды на воду, тихие пляжи и прогулки на закате.",
            "Алакөл жағасындағы демалыс: кең су көрінісі, тыныш жағажайлар және күн батардағы серуен.",
            "Slow down on the shores of Alakol with open-water views, quiet beaches, and sunset walks.",
        ),
        "duration": ("3 дня / 2 ночи", "3 күн / 2 түн", "3 days / 2 nights"),
        "departure": ("Талдыкорган", "Талдықорған", "Taldykorgan"),
        "hero": ("Голубой горизонт", "Көкжиек көлі", "Blue Horizon"),
    },
    "aral-sea-heritage": {
        "title": ("Аральское море и Барсакельмес", "Арал теңізі мен Барсакелмес", "Aral Sea and Barsakelmes"),
        "summary": (
            "Знакомство с Аральском и меняющимся Аральским морем, а также поездка с гидом в район Барсакельмес.",
            "Арал қаласы мен өзгеріп жатқан Арал теңізімен танысып, гидпен Барсакелмес өңіріне бару.",
            "Explore Aralsk and the changing Aral Sea, with a guided visit to the Barsakelmes area.",
        ),
        "duration": ("3 дня / 2 ночи", "3 күн / 2 түн", "3 days / 2 nights"),
        "departure": ("Кызылорда", "Қызылорда", "Kyzylorda"),
        "hero": ("Истории Арала", "Арал тарихы", "Stories of the Aral"),
    },
    "korgalzhyn-flamingo-wetlands": {
        "title": ("Фламинго и водно-болотные угодья Коргалжына", "Қорғалжын көлдері мен қоқиқаздар", "Korgalzhyn Flamingo Wetlands"),
        "summary": (
            "Наблюдение за птицами у озёр и камышовых зарослей Коргалжына, особенно во время сезонных перелётов.",
            "Қорғалжын көлдері мен қамысты алқаптарында, әсіресе құстардың маусымдық көші кезінде бақылау сапары.",
            "A birdwatching trip to the lakes and reed beds of the Korgalzhyn wetlands, especially lively in migration season.",
        ),
        "duration": ("1 день", "1 күн", "1 day"),
        "departure": ("Астана", "Астана", "Astana"),
        "hero": ("Край фламинго", "Қоқиқаздар мекені", "Flamingo Country"),
    },
}


def localized_tour_value(tour, field: str, fallback: str):
    translations = tour.translations or {}
    values = translations.get(field, {}) if isinstance(translations, dict) else {}
    if not isinstance(values, dict):
        values = {}
    static_field = "hero" if field == "heroLabel" else field
    static_translations = TOUR_TRANSLATIONS.get(tour.slug, {}).get(static_field)
    return {
        language: values.get(language)
        or (static_translations[LANGUAGES.index(language)] if static_translations else None)
        or fallback
        for language in LANGUAGES
    }


REGION_NAMES = {
    "almaty": {"ru": "Алматинская область", "kz": "Алматы облысы", "en": "Almaty region"},
    "akmola": {"ru": "Акмолинская область", "kz": "Ақмола облысы", "en": "Akmola region"},
    "mangystau": {"ru": "Мангистауская область", "kz": "Маңғыстау облысы", "en": "Mangystau region"},
    "turkestan": {"ru": "Туркестанская область", "kz": "Түркістан облысы", "en": "Turkestan region"},
    "zhetysu": {"ru": "Область Жетісу", "kz": "Жетісу облысы", "en": "Jetisu region"},
    "east-kazakhstan": {"ru": "Восточно-Казахстанская область", "kz": "Шығыс Қазақстан облысы", "en": "East Kazakhstan region"},
    "pavlodar": {"ru": "Павлодарская область", "kz": "Павлодар облысы", "en": "Pavlodar region"},
    "kyzylorda": {"ru": "Кызылординская область", "kz": "Қызылорда облысы", "en": "Kyzylorda region"},
}

SEASON_NAMES = {
    "all": {"ru": "Круглый год", "kz": "Жыл бойы", "en": "All year"},
    "mid": {"ru": "Весна — осень", "kz": "Көктем — күз", "en": "Spring — autumn"},
}


def user_to_profile(user, request=None):
    full_name = (user.get_full_name() or user.username).strip()
    profile, _ = AccountProfile.objects.get_or_create(user=user)
    role = "admin" if user.is_superuser else profile.role
    avatar_url = profile.avatar.url if profile.avatar else ""
    if avatar_url and request:
        avatar_url = request.build_absolute_uri(avatar_url)
    return {
        "id": user.id,
        "name": full_name,
        "email": user.email,
        "role": role,
        "phone": profile.phone,
        "city": profile.city,
        "bio": profile.bio,
        "avatarUrl": avatar_url,
        "joinedAt": user.date_joined.isoformat(),
    }


class AccountProfileUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=150, required=False)
    phone = serializers.CharField(max_length=30, allow_blank=True, required=False)
    city = serializers.CharField(max_length=100, allow_blank=True, required=False)
    bio = serializers.CharField(max_length=500, allow_blank=True, required=False)

    def validate_name(self, value):
        return value.strip()

    def validate_phone(self, value):
        value = value.strip()
        if value and not all(char.isdigit() or char in "+-() " for char in value):
            raise serializers.ValidationError("Invalid phone number")
        return value

    def update_user(self, user):
        data = self.validated_data
        if "name" in data:
            user.first_name, _, user.last_name = data["name"].partition(" ")
            user.save(update_fields=["first_name", "last_name"])
        profile, _ = AccountProfile.objects.get_or_create(user=user)
        for field in ("phone", "city", "bio"):
            if field in data:
                setattr(profile, field, data[field].strip())
        profile.save()
        return user


class AdminManagerCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("A user with this email already exists")
        return email

    def validate_password(self, value):
        email = self.initial_data.get("email", "").strip().lower()
        password_user = User(username=email[:150], email=email)
        try:
            validate_password(value, password_user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages) from error
        return value

    def create(self, validated_data):
        email = validated_data["email"]
        username_base = re.sub(r"[^a-zA-Z0-9_.@+-]", "-", email.split("@", 1)[0])[:120] or "manager"
        username = username_base
        suffix = 1
        while User.objects.filter(username__iexact=username).exists():
            suffix += 1
            username = f"{username_base[:110]}-{suffix}"

        user = User.objects.create_user(
            username=username,
            email=email,
            password=validated_data["password"],
            is_staff=False,
            is_superuser=False,
        )
        profile, _ = AccountProfile.objects.get_or_create(user=user)
        profile.role = AccountProfile.ROLE_MANAGER
        profile.save(update_fields=["role"])
        return user


class AvatarUploadSerializer(serializers.Serializer):
    avatar = serializers.ImageField()

    def validate_avatar(self, value):
        if (
            value.size > 2 * 1024 * 1024
            or value.image.format not in {"JPEG", "PNG", "WEBP"}
            or max(value.image.size) > 4000
        ):
            raise serializers.ValidationError("Use a JPEG, PNG, or WebP image up to 2 MB")
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user_obj = User.objects.filter(email__iexact=attrs["email"].strip()).first()
        if not user_obj:
            raise serializers.ValidationError("Invalid email or password")

        user = authenticate(username=user_obj.username, password=attrs["password"])
        if user is None:
            raise serializers.ValidationError("Invalid email or password")
        attrs["user"] = user
        return attrs


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("A user with this email already exists")
        return email

    def create(self, validated_data):
        name = validated_data["name"].strip()
        base_username = (
            validated_data["email"].split("@", 1)[0].strip().replace(" ", "-").replace("_", "-") or "traveler"
        )
        username = base_username
        suffix = 1

        while User.objects.filter(username__iexact=username).exists():
            suffix += 1
            username = f"{base_username}-{suffix}"

        first_name, _, last_name = name.partition(" ")
        user = User.objects.create_user(
            username=username,
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=first_name.strip(),
            last_name=last_name.strip(),
        )
        return user


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=False, allow_blank=True)


class TourSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    summaryLocalized = serializers.SerializerMethodField()
    region = serializers.SerializerMethodField()
    season = serializers.SerializerMethodField()
    duration = serializers.SerializerMethodField()
    departure = serializers.SerializerMethodField()
    imageAlt = serializers.SerializerMethodField()
    photoAttribution = serializers.SerializerMethodField()
    highlights = serializers.SerializerMethodField()
    includes = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()
    popular = serializers.SerializerMethodField()
    reviewCount = serializers.SerializerMethodField()

    class Meta:
        model = Tour
        fields = [
            "id",
            "slug",
            "name",
            "summaryLocalized",
            "region",
            "region_key",
            "season",
            "season_key",
            "duration",
            "departure",
            "rating",
            "popular",
            "reviewCount",
            "hero_label",
            "image_url",
            "imageAlt",
            "photoAttribution",
            "highlights",
            "includes",
            "destination",
            "price",
            "is_published",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        return {
            "id": data["id"],
            "slug": data["slug"],
            "name": data["name"],
            "summary": data["summaryLocalized"],
            "region": data["region"],
            "regionKey": data["region_key"],
            "season": data["season"],
            "seasonKey": data["season_key"],
            "duration": data["duration"],
            "departure": data["departure"],
            "price": float(data["price"]),
            "rating": data["rating"],
            "popular": data["popular"],
            "reviewCount": data["reviewCount"],
            "heroLabel": self.get_heroLabel(instance),
            "imageUrl": data["image_url"],
            "imageAlt": data["imageAlt"],
            "photoAttribution": data["photoAttribution"],
            "highlights": data["highlights"],
            "includes": data["includes"],
        }

    def get_name(self, obj):
        return localized_tour_value(obj, "title", obj.title)

    def get_summaryLocalized(self, obj):
        return localized_tour_value(obj, "summary", obj.summary or obj.title)

    def get_region(self, obj):
        return REGION_NAMES.get(obj.region_key, localize(obj.destination.name))

    def get_season(self, obj):
        return SEASON_NAMES.get(obj.season_key, localize(obj.season_key))

    def get_duration(self, obj):
        return localized_tour_value(obj, "duration", obj.duration_text)

    def get_departure(self, obj):
        return localized_tour_value(obj, "departure", obj.departure_city)

    def _review_stats(self, obj):
        stats = getattr(obj, "_review_stats_cache", None)
        if stats is None:
            if hasattr(obj, "review_average") and hasattr(obj, "review_count"):
                stats = (obj.review_average, obj.review_count)
            else:
                aggregate = obj.reviews.aggregate(average=Avg("rating"), count=Count("id"))
                stats = (aggregate["average"], aggregate["count"])
            obj._review_stats_cache = stats
        return stats

    def get_rating(self, obj):
        average, _ = self._review_stats(obj)
        return float(Decimal(average).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)) if average is not None else None

    def get_popular(self, obj):
        average, _ = self._review_stats(obj)
        return average is not None and Decimal(average) >= Decimal("4.5")

    def get_reviewCount(self, obj):
        _, count = self._review_stats(obj)
        return count

    def get_imageAlt(self, obj):
        return self.get_name(obj)

    def get_heroLabel(self, obj):
        return localized_tour_value(obj, "heroLabel", obj.hero_label)

    def get_photoAttribution(self, obj):
        return photo_credit(obj.slug)

    def get_highlights(self, obj):
        return [self.get_summaryLocalized(obj)]

    def get_includes(self, obj):
        return []


class TourWriteSerializer(serializers.ModelSerializer):
    destination = serializers.PrimaryKeyRelatedField(
        queryset=Destination.objects.all(),
        required=False,
        allow_null=True,
    )
    destination_name = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=120)
    destination_description = serializers.CharField(write_only=True, required=False, allow_blank=True)
    slug = serializers.SlugField(min_length=3, max_length=180)
    title = serializers.CharField(min_length=3, max_length=180)
    summary = serializers.CharField(required=False, allow_blank=True, max_length=1200)
    region_key = serializers.CharField(min_length=2, max_length=60)
    season_key = serializers.CharField(min_length=2, max_length=60)
    duration_text = serializers.CharField(min_length=2, max_length=120)
    departure_city = serializers.CharField(min_length=2, max_length=120)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    hero_label = serializers.CharField(min_length=2, max_length=120)
    image_url = serializers.CharField(required=False, allow_blank=True, max_length=255)
    translations = serializers.JSONField(required=False)

    class Meta:
        model = Tour
        fields = [
            "destination",
            "destination_name",
            "destination_description",
            "slug",
            "title",
            "summary",
            "translations",
            "region_key",
            "season_key",
            "duration_text",
            "departure_city",
            "price",
            "hero_label",
            "image_url",
            "is_published",
        ]

    def validate(self, attrs):
        destination = attrs.get("destination")
        destination_name = attrs.get("destination_name", "").strip()

        if destination is None and not destination_name:
            raise serializers.ValidationError(
                {
                    "destination": "Provide destination id or fill destination name."
                }
            )

        translations = attrs.get("translations", self.instance.translations if self.instance else {})
        if not isinstance(translations, dict):
            raise serializers.ValidationError({"messageKey": "errors.invalidTranslations"})

        published = attrs.get("is_published", self.instance.is_published if self.instance else True)
        if published:
            limits = {"title": 180, "summary": 1200, "duration": 120, "departure": 120, "heroLabel": 120}
            for field in TRANSLATED_TOUR_FIELDS:
                values = translations.get(field)
                if not isinstance(values, dict) or any(
                    not isinstance(values.get(language), str)
                    or not 1 <= len(values[language].strip()) <= limits[field]
                    for language in LANGUAGES
                ):
                    raise serializers.ValidationError({"messageKey": "errors.invalidTranslations"})
            attrs["title"] = translations["title"]["en"].strip()
            attrs["summary"] = translations["summary"]["en"].strip()
            attrs["duration_text"] = translations["duration"]["en"].strip()
            attrs["departure_city"] = translations["departure"]["en"].strip()
            attrs["hero_label"] = translations["heroLabel"]["en"].strip()

        return attrs

    def _resolve_destination(self, validated_data):
        destination = validated_data.pop("destination", None)
        destination_name = validated_data.pop("destination_name", "").strip()
        destination_description = validated_data.pop("destination_description", "").strip()

        if destination is not None:
            return destination

        destination, created = Destination.objects.get_or_create(
            name=destination_name,
            country="Kazakhstan",
            defaults={"description": destination_description},
        )

        if destination_description and not destination.description:
            destination.description = destination_description
            destination.save(update_fields=["description"])

        return destination

    def create(self, validated_data):
        validated_data["destination"] = self._resolve_destination(validated_data)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if (
            "destination" in validated_data
            or "destination_name" in validated_data
            or "destination_description" in validated_data
        ):
            validated_data["destination"] = self._resolve_destination(validated_data)
        return super().update(instance, validated_data)


class BookingSerializer(serializers.ModelSerializer):
    tourId = serializers.IntegerField(source="tour.id", read_only=True)
    userId = serializers.IntegerField(source="user.id", read_only=True)
    tourName = serializers.SerializerMethodField()
    travelDate = serializers.DateField(source="travel_date")
    totalPrice = serializers.DecimalField(source="total_price", max_digits=12, decimal_places=2, read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "userId",
            "tourId",
            "tourName",
            "travelers",
            "travelDate",
            "totalPrice",
            "status",
            "createdAt",
        ]

    def get_tourName(self, obj):
        return localized_tour_value(obj.tour, "title", obj.tour.title)


class BookingApprovalSerializer(serializers.ModelSerializer):
    userId = serializers.IntegerField(source="user.id", read_only=True)
    tourId = serializers.IntegerField(source="tour.id", read_only=True)
    tourName = serializers.SerializerMethodField()
    customerName = serializers.CharField(source="full_name", read_only=True)
    customerEmail = serializers.EmailField(source="user.email", read_only=True)
    travelDate = serializers.DateField(source="travel_date", read_only=True)
    totalPrice = serializers.DecimalField(source="total_price", max_digits=12, decimal_places=2, read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id", "userId", "tourId", "tourName", "customerName", "customerEmail", "phone",
            "travelers", "travelDate", "totalPrice", "status", "createdAt", "comment",
        ]

    def get_tourName(self, obj):
        return localized_tour_value(obj.tour, "title", obj.tour.title)


class BookingCreateSerializer(serializers.Serializer):
    tourId = serializers.IntegerField()
    fullName = serializers.CharField(min_length=2, max_length=120)
    phone = serializers.CharField(min_length=6, max_length=30)
    travelers = serializers.IntegerField(min_value=1, max_value=50)
    travelDate = serializers.DateField()
    comment = serializers.CharField(required=False, allow_blank=True, max_length=300)

    def validate(self, attrs):
        today = timezone.localdate()
        travel_date = attrs["travelDate"]

        if travel_date < today + timedelta(days=1):
            raise serializers.ValidationError({"messageKey": "booking.errors.dateFuture"})
        return attrs

    def validate_phone(self, value):
        phone = value.strip()
        if not phone.startswith("+") and not phone.isdigit():
            raise serializers.ValidationError("Phone must contain digits and may start with +")
        if phone.startswith("+") and not phone[1:].isdigit():
            raise serializers.ValidationError("Phone must contain only digits after +")
        return phone


class ReviewSerializer(serializers.ModelSerializer):
    rating = serializers.DecimalField(
        max_digits=2,
        decimal_places=1,
        min_value=Decimal("1.0"),
        max_value=Decimal("5.0"),
        coerce_to_string=False,
    )
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    authorName = serializers.SerializerMethodField()
    isOwn = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ["id", "rating", "comment", "createdAt", "authorName", "isOwn"]
        read_only_fields = ["id", "createdAt"]

    def get_authorName(self, obj):
        if obj.user_id is None:
            return None
        return (obj.user.get_full_name() or obj.user.username).strip()

    def get_isOwn(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and obj.user_id == request.user.id)


class ReviewCreateSerializer(serializers.Serializer):
    rating = serializers.DecimalField(
        max_digits=2,
        decimal_places=1,
        min_value=Decimal("1.0"),
        max_value=Decimal("5.0"),
        coerce_to_string=False,
    )
    comment = serializers.CharField(min_length=2, max_length=100, trim_whitespace=True)


class ContactRequestSerializer(serializers.ModelSerializer):
    name = serializers.CharField(min_length=2, max_length=60)
    topic = serializers.ChoiceField(choices=["general", "booking", "partnership"])
    message = serializers.CharField(min_length=10, max_length=300)

    class Meta:
        model = ContactRequest
        fields = ["name", "email", "topic", "message"]


class ContactResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    message = serializers.CharField()


class SupportConversationCreateSerializer(serializers.Serializer):
    question = serializers.CharField(min_length=1, max_length=200, trim_whitespace=True)


class SupportMessageCreateSerializer(serializers.Serializer):
    text = serializers.CharField(min_length=1, max_length=1000, trim_whitespace=True)


class SupportMessageSerializer(serializers.ModelSerializer):
    senderId = serializers.IntegerField(source="sender_id", read_only=True)
    senderName = serializers.SerializerMethodField()
    senderRole = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    isOwn = serializers.SerializerMethodField()

    class Meta:
        model = SupportMessage
        fields = ["id", "senderId", "senderName", "senderRole", "text", "createdAt", "isOwn"]

    def get_senderName(self, obj):
        return (obj.sender.get_full_name() or obj.sender.username).strip()

    def get_senderRole(self, obj):
        if obj.sender.is_superuser:
            return "admin"
        return getattr(getattr(obj.sender, "account_profile", None), "role", "traveler")

    def get_isOwn(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and obj.sender_id == request.user.id)


class SupportConversationSerializer(serializers.ModelSerializer):
    userId = serializers.IntegerField(source="user_id", read_only=True)
    userName = serializers.SerializerMethodField()
    userEmail = serializers.EmailField(source="user.email", read_only=True)
    assignedManagerId = serializers.IntegerField(source="assigned_manager_id", read_only=True, allow_null=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)
    lastMessage = serializers.SerializerMethodField()

    class Meta:
        model = SupportConversation
        fields = ["id", "userId", "userName", "userEmail", "assignedManagerId", "createdAt", "updatedAt", "lastMessage"]

    def get_userName(self, obj):
        return (obj.user.get_full_name() or obj.user.username).strip()

    def get_lastMessage(self, obj):
        message = obj.messages.order_by("-created_at", "-id").first()
        return SupportMessageSerializer(message, context=self.context).data if message else None


class DestinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = ["id", "name", "country", "description"]


class AdminUserOverviewSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    email = serializers.EmailField(allow_blank=True)
    username = serializers.CharField()
    role = serializers.CharField()
    ownedTours = serializers.ListField(child=serializers.DictField())
    bookedTours = serializers.ListField(child=serializers.DictField())


class AdminTourOverviewSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()
    slug = serializers.CharField()
    summary = serializers.CharField(allow_blank=True)
    translations = serializers.DictField()
    owner = serializers.DictField()
    destination = serializers.DictField()
    destinationId = serializers.IntegerField()
    bookingsCount = serializers.IntegerField()
    price = serializers.FloatField()
    regionKey = serializers.CharField()
    seasonKey = serializers.CharField()
    durationText = serializers.CharField()
    departureCity = serializers.CharField()
    rating = serializers.FloatField(allow_null=True)
    reviewCount = serializers.IntegerField()
    popular = serializers.BooleanField()
    heroLabel = serializers.CharField()
    imageUrl = serializers.CharField(allow_blank=True)
    isPublished = serializers.BooleanField()
