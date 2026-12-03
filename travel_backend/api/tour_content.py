LANGUAGES = ("ru", "kz", "en")
TRANSLATED_TOUR_FIELDS = ("title", "summary", "duration", "departure", "heroLabel")


def text(ru, kz, en):
    return {"ru": ru, "kz": kz, "en": en}


# Keep this mapping stable: migration 0004 uses it to translate existing demo tours.
DEMO_TOUR_TRANSLATIONS_V1 = {
    "charyn-canyon-classic": {
        "title": text("Классический тур на Чарын", "Шарынға классикалық тур", "Charyn Canyon Classic"),
        "summary": text(
            "Поездка выходного дня по Долине замков и смотровым площадкам Чарынского каньона недалеко от Алматы.",
            "Алматы маңындағы Шарын шатқалының Қамалдар аңғары мен шолу алаңдарына демалыс күнгі сапар.",
            "Weekend route through the Valley of Castles and canyon viewpoints near Almaty.",
        ),
        "duration": text("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": text("Алматы", "Алматы", "Almaty"),
        "heroLabel": text("Чарынский каньон", "Шарын шатқалы", "Canyon Escape"),
    },
    "burabay-lakes-weekend": {
        "title": text("Выходные в Бурабае", "Бурабайдағы демалыс", "Burabay Lakes Weekend"),
        "summary": text(
            "Спокойная однодневная поездка из Астаны с прогулками по лесу и видами на озеро.",
            "Астанадан орман ішінде серуендеп, көл көрінісін тамашалауға арналған жайлы бір күндік сапар.",
            "A relaxed day trip from Astana with forest walks and lake views.",
        ),
        "duration": text("1 день", "1 күн", "1 day"),
        "departure": text("Астана", "Астана", "Astana"),
        "heroLabel": text("Озёра Бурабая", "Бурабай көлдері", "Lake Weekend"),
    },
    "bozzhyra-expedition": {
        "title": text("Экспедиция в Бозжыру", "Бозжыраға экспедиция", "Bozzhyra Expedition"),
        "summary": text(
            "Джип-тур по Мангистау с панорамами скал и ночёвкой в лагере.",
            "Маңғыстау жартастарының көріністерін тамашалап, лагерьде түнеуге арналған джип-тур.",
            "Jeep route across Mangystau with cliff panoramas and an overnight camp.",
        ),
        "duration": text("3 дня / 2 ночи", "3 күн / 2 түн", "3 days / 2 nights"),
        "departure": text("Актау", "Ақтау", "Aktau"),
        "heroLabel": text("Бозжыра", "Бозжыра", "Desert Drive"),
    },
    "turkestan-heritage-route": {
        "title": text("Исторический Туркестан", "Тарихи Түркістан", "Turkestan Heritage Route"),
        "summary": text(
            "Культурный маршрут к мавзолею Ясауи и по старому городу Туркестана.",
            "Ясауи кесенесі мен Түркістанның ескі қаласын аралайтын мәдени бағыт.",
            "Cultural itinerary around the Yasawi mausoleum and the old city.",
        ),
        "duration": text("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": text("Шымкент", "Шымкент", "Shymkent"),
        "heroLabel": text("Туркестан", "Түркістан", "Heritage Route"),
    },
}

PHOTO_CREDITS = {
    "charyn-canyon-classic": ("kalpaktravel", "Kazakhstan,_Charyn_Canyon.jpg", "CC BY 2.0", "by/2.0/"),
    "burabay-lakes-weekend": ("alexandrorodrigez", "Burabay_020000,_Kazakhstan_-_panoramio_(1).jpg", "CC BY-SA 3.0", "by-sa/3.0/"),
    "bozzhyra-expedition": ("Berik Aday", "Bozzhyra_valley,_Mangistau,_Kazakhstan.jpg", "CC BY-SA 4.0", "by-sa/4.0/"),
    "turkestan-heritage-route": ("Petar Milošević", "Mausoleum_of_Khoja_Ahmed_Yasawi_in_Hazrat-e_Turkestan,_Kazakhstan.jpg", "CC BY-SA 4.0", "by-sa/4.0/"),
}


def photo_credit(slug):
    credit = PHOTO_CREDITS.get(slug)
    if not credit:
        return {"author": "", "sourceLabel": "", "sourceUrl": "", "licenseLabel": "", "licenseUrl": ""}
    author, file_name, license_label, license_path = credit
    return {
        "author": author,
        "sourceLabel": "Wikimedia Commons",
        "sourceUrl": f"https://commons.wikimedia.org/wiki/File:{file_name}",
        "licenseLabel": license_label,
        "licenseUrl": f"https://creativecommons.org/licenses/{license_path}",
    }


def translated_field(tour, field, fallback):
    translations = tour.translations or {}
    values = translations.get(field, {})
    if not isinstance(values, dict):
        values = {}
    return {language: values.get(language) or fallback for language in LANGUAGES}
