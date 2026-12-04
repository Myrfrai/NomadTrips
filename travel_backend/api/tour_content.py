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

DEMO_TOUR_TRANSLATIONS = {
    **DEMO_TOUR_TRANSLATIONS_V1,
    "kolsai-kaindy-lakes": {
        "title": text("Озёра Кольсай и Каинды", "Көлсай мен Қайыңды көлдері", "Kolsai and Kaindy Lakes"),
        "summary": text(
            "Горное путешествие к альпийским озёрам Кольсай и затопленному еловому лесу Каинды.",
            "Көлсайдың альпілік көлдері мен Қайыңдының су астындағы шыршалы орманына арналған тау сапары.",
            "A mountain escape to Kolsai's alpine lakes and the sunken spruce forest of Kaindy.",
        ),
        "duration": text("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": text("Алматы", "Алматы", "Almaty"),
        "heroLabel": text("Альпийские озёра", "Альпілік көлдер", "Alpine Lakes"),
    },
    "altyn-emel-singing-dunes": {
        "title": text("Поющие дюны Алтын-Эмеля", "Әншіқұм және Алтын-Емел", "Altyn-Emel Singing Dunes"),
        "summary": text(
            "Посетите Поющий бархан, меловые горы Актау и бескрайние степи Алтын-Эмеля.",
            "Әншіқұмды, борлы Ақтау тауларын және Алтын-Емелдің кең даласын аралаңыз.",
            "Explore the Singing Dune, the chalk-colored Aktau Mountains, and the wide steppe of Altyn-Emel.",
        ),
        "duration": text("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": text("Алматы", "Алматы", "Almaty"),
        "heroLabel": text("Поющие дюны", "Әншіқұм", "Singing Dunes"),
    },
    "aksu-zhabagly-wildlife": {
        "title": text("Тропы Аксу-Жабаглы", "Ақсу-Жабағылы соқпақтары", "Aksu-Zhabagly Nature Trails"),
        "summary": text(
            "Прогуляйтесь по горным тропам среди цветущих лугов и исследуйте старейший заповедник Казахстана.",
            "Гүлге толы тау соқпақтарымен жүріп, Қазақстандағы ең көне қорықтың табиғатын тамашалаңыз.",
            "Walk flower-rich mountain trails and explore the landscapes of Kazakhstan's oldest nature reserve.",
        ),
        "duration": text("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": text("Шымкент", "Шымкент", "Shymkent"),
        "heroLabel": text("Горные тропы", "Тау соқпақтары", "Wild Mountain Trails"),
    },
    "katon-karagay-altai": {
        "title": text("Катон-Карагай и Алтай", "Қатонқарағай мен Алтай", "Katon-Karagay and the Altai"),
        "summary": text(
            "Путешествие по отдалённым уголкам Алтая: кедровым лесам, высокогорным долинам и Рахмановским ключам.",
            "Алтайдың шалғай өлкелеріне: самырсын ормандарына, биік таулы аңғарларға және Рахман қайнарына саяхат.",
            "A remote Altai journey through cedar forests, high valleys, and the scenic Rakhmanov Springs area.",
        ),
        "duration": text("4 дня / 3 ночи", "4 күн / 3 түн", "4 days / 3 nights"),
        "departure": text("Усть-Каменогорск", "Өскемен", "Oskemen"),
        "heroLabel": text("Алтайское приключение", "Алтайға саяхат", "Altai Escape"),
    },
    "bayanaul-lakes-and-rocks": {
        "title": text("Озёра и скалы Баянаула", "Баянауыл көлдері мен жартастары", "Bayanaul Lakes and Rock Formations"),
        "summary": text(
            "Откройте для себя озеро Жасыбай, сосновые холмы и необычные гранитные скалы Баянаула.",
            "Жасыбай көлін, қарағайлы төбелер мен Баянауылдың ерекше гранит жартастарын тамашалаңыз.",
            "Discover Zhasybay Lake, pine-covered hills, and the unusual granite formations of Bayanaul.",
        ),
        "duration": text("2 дня / 1 ночь", "2 күн / 1 түн", "2 days / 1 night"),
        "departure": text("Павлодар", "Павлодар", "Pavlodar"),
        "heroLabel": text("Гранитные горы", "Гранитті таулар", "Granite Highlands"),
    },
    "alakol-lakeside-retreat": {
        "title": text("Отдых на берегу Алаколя", "Алакөл жағасындағы демалыс", "Alakol Lakeside Retreat"),
        "summary": text(
            "Отдохните на берегу Алаколя: любуйтесь просторами озера, тихими пляжами и закатами.",
            "Алакөл жағасында тынығып, көлдің кең көрінісін, тыныш жағажайлар мен күн батуын тамашалаңыз.",
            "Slow down on the shores of Alakol with open-water views, quiet beaches, and sunset walks.",
        ),
        "duration": text("3 дня / 2 ночи", "3 күн / 2 түн", "3 days / 2 nights"),
        "departure": text("Талдыкорган", "Талдықорған", "Taldykorgan"),
        "heroLabel": text("Голубой горизонт", "Көкжиек", "Blue Horizon"),
    },
    "aral-sea-heritage": {
        "title": text("Аральское море и Барсакельмес", "Арал теңізі мен Барсакелмес", "Aral Sea and Barsakelmes"),
        "summary": text(
            "Исследуйте Аральск и меняющееся Аральское море, а также посетите район Барсакельмеса с гидом.",
            "Арал қаласы мен өзгеріп жатқан Арал теңізін зерттеп, Барсакелмес өңіріне гидпен барыңыз.",
            "Explore Aralsk and the changing Aral Sea, with a guided visit to the Barsakelmes area.",
        ),
        "duration": text("3 дня / 2 ночи", "3 күн / 2 түн", "3 days / 2 nights"),
        "departure": text("Кызылорда", "Қызылорда", "Kyzylorda"),
        "heroLabel": text("Истории Арала", "Арал тарихы", "Stories of the Aral"),
    },
    "korgalzhyn-flamingo-wetlands": {
        "title": text("Фламинго Кургальджинских озёр", "Қорғалжын көлдерінің қоқиқаздары", "Korgalzhyn Flamingo Wetlands"),
        "summary": text(
            "Понаблюдайте за птицами у озёр и в камышовых зарослях Кургальджинских водно-болотных угодий, особенно во время миграции.",
            "Қорғалжын сулы-батпақты алқаптарының көлдері мен қамысты жерлерінде, әсіресе құстардың көшу кезеңінде құстарды бақылаңыз.",
            "A birdwatching trip to the lakes and reed beds of the Korgalzhyn wetlands, especially lively in migration season.",
        ),
        "duration": text("1 день", "1 күн", "1 day"),
        "departure": text("Астана", "Астана", "Astana"),
        "heroLabel": text("Фламинго өлкесі", "Қоқиқаздар мекені", "Flamingo Country"),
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
