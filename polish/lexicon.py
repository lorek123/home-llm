"""Polish lexicon with the inflected forms the generator needs.

Nouns: (nominative, genitive, accusative, locative, gender)   gender: m f n p(lural)
Areas: (name, locative phrase, genitive, accusative)
Edit freely: add your own rooms and devices here first, it is the cheapest quality win.
"""
AREAS = [
    ("Salon", "w salonie", "salonu", "salon"),
    ("Duży pokój", "w dużym pokoju", "dużego pokoju", "duży pokój"),
    ("Mały pokój", "w małym pokoju", "małego pokoju", "mały pokój"),
    ("Kuchnia", "w kuchni", "kuchni", "kuchnię"),
    ("Sypialnia", "w sypialni", "sypialni", "sypialnię"),
    ("Łazienka", "w łazience", "łazienki", "łazienkę"),
    ("Przedpokój", "w przedpokoju", "przedpokoju", "przedpokój"),
    ("Korytarz", "na korytarzu", "korytarza", "korytarz"),
    ("Biuro", "w biurze", "biura", "biuro"),
    ("Gabinet", "w gabinecie", "gabinetu", "gabinet"),
    ("Garaż", "w garażu", "garażu", "garaż"),
    ("Piwnica", "w piwnicy", "piwnicy", "piwnicę"),
    ("Strych", "na strychu", "strychu", "strych"),
    ("Poddasze", "na poddaszu", "poddasza", "poddasze"),
    ("Taras", "na tarasie", "tarasu", "taras"),
    ("Balkon", "na balkonie", "balkonu", "balkon"),
    ("Ogród", "w ogrodzie", "ogrodu", "ogród"),
    ("Podjazd", "na podjeździe", "podjazdu", "podjazd"),
    ("Jadalnia", "w jadalni", "jadalni", "jadalnię"),
    ("Pokój dzieci", "w pokoju dzieci", "pokoju dzieci", "pokój dzieci"),
    ("Pokój Zosi", "w pokoju Zosi", "pokoju Zosi", "pokój Zosi"),
    ("Pokój Antka", "w pokoju Antka", "pokoju Antka", "pokój Antka"),
    ("Pokój gościnny", "w pokoju gościnnym", "pokoju gościnnego", "pokój gościnny"),
    ("Pokój dzienny", "w pokoju dziennym", "pokoju dziennego", "pokój dzienny"),
    ("Pralnia", "w pralni", "pralni", "pralnię"),
    ("Spiżarnia", "w spiżarni", "spiżarni", "spiżarnię"),
    ("Garderoba", "w garderobie", "garderoby", "garderobę"),
    ("Toaleta", "w toalecie", "toalety", "toaletę"),
    ("Warsztat", "w warsztacie", "warsztatu", "warsztat"),
    ("Wiatrołap", "w wiatrołapie", "wiatrołapu", "wiatrołap"),
    ("Siłownia", "w siłowni", "siłowni", "siłownię"),
    ("Kotłownia", "w kotłowni", "kotłowni", "kotłownię"),
    ("Klatka schodowa", "na klatce schodowej", "klatki schodowej", "klatkę schodową"),
    ("Duża łazienka", "w dużej łazience", "dużej łazienki", "dużą łazienkę"),
    ("Mała łazienka", "w małej łazience", "małej łazienki", "małą łazienkę"),
    ("Sypialnia rodziców", "w sypialni rodziców", "sypialni rodziców", "sypialnię rodziców"),
]
OUTDOOR = {"Taras", "Balkon", "Ogród", "Podjazd"}
# rooms that must not share a house, because one name is a loose form of the other
CONFLICTS = [{"Łazienka", "Duża łazienka"}, {"Łazienka", "Mała łazienka"}, {"Sypialnia", "Sypialnia rodziców"},
             {"Salon", "Pokój dzienny"}, {"Salon", "Duży pokój"}, {"Pokój dzienny", "Duży pokój"}, {"Strych", "Poddasze"}, {"Przedpokój", "Korytarz", "Wiatrołap"},
             {"Biuro", "Gabinet"}, {"Pokój dzieci", "Pokój Zosi"}, {"Pokój dzieci", "Pokój Antka"}]

N = lambda *a: dict(zip(("nom", "gen", "acc", "loc", "g"), a))
LIGHTS = [
    N("światło", "światła", "światło", "świetle", "n"),
    N("oświetlenie", "oświetlenia", "oświetlenie", "oświetleniu", "n"),
    N("światło główne", "światła głównego", "światło główne", "świetle głównym", "n"),
    N("światło sufitowe", "światła sufitowego", "światło sufitowe", "świetle sufitowym", "n"),
    N("lampa", "lampy", "lampę", "lampie", "f"),
    N("lampa stojąca", "lampy stojącej", "lampę stojącą", "lampie stojącej", "f"),
    N("lampa wisząca", "lampy wiszącej", "lampę wiszącą", "lampie wiszącej", "f"),
    N("lampka", "lampki", "lampkę", "lampce", "f"),
    N("lampka nocna", "lampki nocnej", "lampkę nocną", "lampce nocnej", "f"),
    N("żyrandol", "żyrandola", "żyrandol", "żyrandolu", "m"),
    N("kinkiet", "kinkietu", "kinkiet", "kinkiecie", "m"),
    N("kinkiety", "kinkietów", "kinkiety", "kinkietach", "p"),
    N("plafon", "plafonu", "plafon", "plafonie", "m"),
    N("halogeny", "halogenów", "halogeny", "halogenach", "p"),
    N("taśma LED", "taśmy LED", "taśmę LED", "taśmie LED", "f"),
    N("ledy", "ledów", "ledy", "ledach", "p"),
    N("girlanda", "girlandy", "girlandę", "girlandzie", "f"),
]
LIGHT_MODS = ["nad stołem", "nad blatem", "przy łóżku", "na biurku", "pod szafkami", "za telewizorem",
              "nad lustrem", "przy kanapie", "przy oknie", "w rogu", "na komodzie", "przy drzwiach"]
COVERS = [
    N("roleta", "rolety", "roletę", "rolecie", "f"), N("rolety", "rolet", "rolety", "roletach", "p"),
    N("żaluzje", "żaluzji", "żaluzje", "żaluzjach", "p"), N("żaluzja", "żaluzji", "żaluzję", "żaluzji", "f"),
    N("zasłony", "zasłon", "zasłony", "zasłonach", "p"),
]
COVER_MODS = ["po lewej", "po prawej", "przy balkonie", "nad zlewem", "od strony ulicy", "od strony ogrodu"]
MARKIZA = N("markiza", "markizy", "markizę", "markizie", "f")
# Covers, not locks: "zamknij" is HassTurnOff here and HassTurnOn on a lock
GATES = {"Garaż": [N("brama garażowa", "bramy garażowej", "bramę garażową", "bramie garażowej", "f"), N("drzwi garażowe", "drzwi garażowych", "drzwi garażowe", "drzwiach garażowych", "p"),
                   N("drzwi do garażu", "drzwi do garażu", "drzwi do garażu", "drzwiach do garażu", "p"), N("wrota garażowe", "wrót garażowych", "wrota garażowe", "wrotach garażowych", "p")],
         "Podjazd": [N("brama wjazdowa", "bramy wjazdowej", "bramę wjazdową", "bramie wjazdowej", "f"), N("brama przesuwna", "bramy przesuwnej", "bramę przesuwną", "bramie przesuwnej", "f")]}
GATE_HEADS = ("brama", "drzwi", "wrota")
_any = None
_kit = {"Duży pokój", "Kuchnia", "Jadalnia", "Salon", "Biuro", "Pokój dzienny"}
_util = {"Łazienka", "Pralnia", "Kotłownia", "Piwnica", "Garaż", "Duża łazienka", "Mała łazienka"}
SWITCHES = [
    (N("gniazdko", "gniazdka", "gniazdko", "gniazdku", "n"), _any),
    (N("listwa zasilająca", "listwy zasilającej", "listwę zasilającą", "listwie zasilającej", "f"), _any),
    (N("ekspres do kawy", "ekspresu do kawy", "ekspres do kawy", "ekspresie do kawy", "m"), _kit),
    (N("czajnik", "czajnika", "czajnik", "czajniku", "m"), _kit),
    (N("zmywarka", "zmywarki", "zmywarkę", "zmywarce", "f"), {"Kuchnia"}),
    (N("pralka", "pralki", "pralkę", "pralce", "f"), _util),
    (N("suszarka", "suszarki", "suszarkę", "suszarce", "f"), _util),
    (N("bojler", "bojlera", "bojler", "bojlerze", "m"), _util),
    (N("pompa", "pompy", "pompę", "pompie", "f"), {"Kotłownia", "Piwnica", "Ogród", "Garaż"}),
    (N("nawilżacz", "nawilżacza", "nawilżacz", "nawilżaczu", "m"), {"Sypialnia", "Salon", "Pokój dzieci", "Biuro", "Pokój Zosi", "Gabinet"}),
    (N("oczyszczacz powietrza", "oczyszczacza powietrza", "oczyszczacz powietrza", "oczyszczaczu powietrza", "m"), {"Sypialnia", "Salon", "Pokój dzieci", "Biuro", "Pokój Antka"}),
    (N("ładowarka", "ładowarki", "ładowarkę", "ładowarce", "f"), {"Garaż", "Podjazd", "Biuro", "Warsztat"}),
    (N("choinka", "choinki", "choinkę", "choince", "f"), {"Salon", "Pokój dzienny", "Ogród", "Taras"}),
    (N("podlewanie", "podlewania", "podlewanie", "podlewaniu", "n"), {"Ogród", "Taras", "Balkon"}),
    (N("fontanna", "fontanny", "fontannę", "fontannie", "f"), {"Ogród", "Taras"}),
    (N("drukarka", "drukarki", "drukarkę", "drukarce", "f"), {"Biuro", "Gabinet"}),
    (N("mata grzewcza", "maty grzewczej", "matę grzewczą", "macie grzewczej", "f"), _util),
]
FANS = [
    N("wentylator", "wentylatora", "wentylator", "wentylatorze", "m"),
    N("wiatrak", "wiatraka", "wiatrak", "wiatraku", "m"),
    N("wentylator sufitowy", "wentylatora sufitowego", "wentylator sufitowy", "wentylatorze sufitowym", "m"),
]
HOOD = N("okap", "okapu", "okap", "okapie", "m")
CLIMATES = [
    N("termostat", "termostatu", "termostat", "termostacie", "m"),
    N("klimatyzacja", "klimatyzacji", "klimatyzację", "klimatyzacji", "f"),
    N("klimatyzator", "klimatyzatora", "klimatyzator", "klimatyzatorze", "m"),
    N("grzejnik", "grzejnika", "grzejnik", "grzejniku", "m"),
    N("ogrzewanie", "ogrzewania", "ogrzewanie", "ogrzewaniu", "n"),
    N("ogrzewanie podłogowe", "ogrzewania podłogowego", "ogrzewanie podłogowe", "ogrzewaniu podłogowym", "n"),
]
LOCKS = [
    N("drzwi wejściowe", "drzwi wejściowych", "drzwi wejściowe", "drzwiach wejściowych", "p"),
    N("drzwi tarasowe", "drzwi tarasowych", "drzwi tarasowe", "drzwiach tarasowych", "p"),
    N("drzwi balkonowe", "drzwi balkonowych", "drzwi balkonowe", "drzwiach balkonowych", "p"),
    N("drzwi garażowe", "drzwi garażowych", "drzwi garażowe", "drzwiach garażowych", "p"),
    N("tylne drzwi", "tylnych drzwi", "tylne drzwi", "tylnych drzwiach", "p"),
    N("drzwi do piwnicy", "drzwi do piwnicy", "drzwi do piwnicy", "drzwiach do piwnicy", "p"),
    N("furtka", "furtki", "furtkę", "furtce", "f"),
]
MEDIA = [
    N("telewizor", "telewizora", "telewizor", "telewizorze", "m"),
    N("głośnik", "głośnika", "głośnik", "głośniku", "m"),
    N("soundbar", "soundbara", "soundbar", "soundbarze", "m"),
    N("radio", "radia", "radio", "radiu", "n"),
    N("wieża", "wieży", "wieżę", "wieży", "f"),
    N("projektor", "projektora", "projektor", "projektorze", "m"),
]
VACUUMS = [N("odkurzacz", "odkurzacza", "odkurzacz", "odkurzaczu", "m"),
           N("robot sprzątający", "robota sprzątającego", "robota sprzątającego", "robocie sprzątającym", "m")]
# product names that people give devices but do not say out loud
BRANDS = {"telewizor": ["TV", "Telewizor Samsung", "LG TV", "TV Sony", "Telewizor LG"], "głośnik": ["Sonos", "Głośnik Google", "Echo Dot", "Głośnik JBL"],
          "soundbar": ["Soundbar Sonos", "Soundbar Samsung"], "taśma LED": ["LED", "Pasek LED", "Taśma WLED"],
          "wentylator": ["Fan", "Wentylator Dyson"], "gniazdko": ["Gniazdko Shelly", "Smart Plug", "Gniazdo"],
          "klimatyzator": ["Klima", "Daikin", "AC"], "termostat": ["Termostat Tado", "Głowica"],
          "odkurzacz": ["Roborock S7", "Roomba", "Dreame", "Xiaomi Vacuum"], "robot sprzątający": ["Roborock", "Robot Dreame", "Robot"],
          "lampka nocna": ["Lampka Hue"], "lampa": ["Lampa Hue", "Hue lampa"], "żyrandol": ["Żyrandol Shelly"]}
LISTS = [  # friendly names, genitive as spoken
    (["Lista zakupów", "Zakupy"], "listy zakupów"),
    (["Zadania", "Lista zadań", "Do zrobienia"], "listy zadań"),
    (["Lista rzeczy do spakowania", "Pakowanie"], "listy rzeczy do spakowania"),
]
SHOP = [("mleko", "mleko"), ("chleb", "chleb"), ("masło", "masło"), ("jajka", "jajka"), ("kawę", "kawa"), ("herbatę", "herbata"),
        ("mąkę", "mąka"), ("cukier", "cukier"), ("papier toaletowy", "papier toaletowy"), ("bułki", "bułki"), ("wodę mineralną", "woda mineralna"),
        ("pomidory", "pomidory"), ("cebulę", "cebula"), ("ser żółty", "ser żółty"), ("szynkę", "szynka"), ("płyn do naczyń", "płyn do naczyń"),
        ("kapsułki do prania", "kapsułki do prania"), ("karmę dla kota", "karma dla kota"), ("ziemniaki", "ziemniaki"), ("śmietanę", "śmietana"),
        ("jogurt naturalny", "jogurt naturalny"), ("oliwę", "oliwa"), ("makaron", "makaron"), ("ryż", "ryż"), ("kiełbasę", "kiełbasa"),
        ("banany", "banany"), ("jabłka", "jabłka"), ("twaróg", "twaróg"), ("baterie", "baterie"), ("worki na śmieci", "worki na śmieci")]
TASKS = [(x, x) for x in ["umyć okna", "zadzwonić do mamy", "opłacić rachunek za prąd", "odebrać paczkę", "umówić dentystę", "wymienić filtr w odkurzaczu",
         "podlać kwiaty", "zawieźć auto na przegląd", "wynieść śmieci", "kupić prezent", "naprawić kran", "wysłać dokumenty", "skosić trawnik", "wyczyścić piekarnik"]]
PACK = [("szczoteczkę do zębów", "szczoteczka do zębów"), ("ładowarkę", "ładowarka"), ("paszport", "paszport"), ("kurtkę", "kurtka"),
        ("ręcznik", "ręcznik"), ("krem z filtrem", "krem z filtrem"), ("buty do biegania", "buty do biegania"), ("leki", "leki")]
ITEMS = [SHOP, TASKS, PACK]
COLORS = [("czerwony", "czerwono", "red"), ("zielony", "zielono", "green"), ("niebieski", "niebiesko", "blue"), ("żółty", "żółto", "yellow"),
          ("pomarańczowy", "pomarańczowo", "orange"), ("fioletowy", "fioletowo", "purple"), ("różowy", "różowo", "pink"), ("biały", "biało", "white"),
          ("turkusowy", "turkusowo", "turquoise"), ("granatowy", "granatowo", "navy"), ("limonkowy", "limonkowo", "lime"), ("błękitny", "błękitno", "skyblue")]
WHITES = [("ciepłą biel", "ciepła biel", 2700), ("neutralną biel", "neutralna biel", 4000), ("zimną biel", "zimna biel", 6500),
          ("ciepły biały", "ciepła biel", 2700), ("zimny biały", "zimna biel", 6500)]
TIMER_NAMES = ["makaron", "ciasto", "pranie", "herbatę", "pizzę", "jajka", "zupę", "ryż"]
TIMER_NOM = {"herbatę": "herbata", "pizzę": "pizza", "zupę": "zupa"}

ONES = "zero jeden dwa trzy cztery pięć sześć siedem osiem dziewięć dziesięć jedenaście dwanaście trzynaście czternaście piętnaście szesnaście siedemnaście osiemnaście dziewiętnaście".split()
TENS = "_ _ dwadzieścia trzydzieści czterdzieści pięćdziesiąt sześćdziesiąt siedemdziesiąt osiemdziesiąt dziewięćdziesiąt".split()
TENS_GEN = {5: "pięciu", 10: "dziesięciu", 20: "dwudziestu", 30: "trzydziestu", 40: "czterdziestu", 50: "pięćdziesięciu", 60: "sześćdziesięciu",
            70: "siedemdziesięciu", 80: "osiemdziesięciu", 90: "dziewięćdziesięciu", 100: "stu"}
def words(n):
    if n < 20: return ONES[n]
    if n == 100: return "sto"
    return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
def plural(n, one, few, many):
    if n == 1: return one
    return few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many
PART = {"m": "y", "f": "a", "n": "e", "p": "e"}
KTORY = {"m": "który", "f": "którą", "n": "które", "p": "które"}

# ---- added in v2
SCENES = ["film", "dobranoc", "kolacja", "poranek", "impreza", "relaks", "czytanie", "wyjście z domu", "praca", "romantyczna"]
EN_ROOMS = {"Salon": "Living room", "Kuchnia": "Kitchen", "Sypialnia": "Bedroom", "Łazienka": "Bathroom", "Garaż": "Garage", "Biuro": "Office",
            "Ogród": "Garden", "Taras": "Terrace", "Przedpokój": "Hallway", "Piwnica": "Basement", "Jadalnia": "Dining room", "Balkon": "Balcony",
            "Korytarz": "Corridor", "Gabinet": "Study", "Pokój dzieci": "Kids room", "Pokój gościnny": "Guest room", "Pokój dzienny": "Living room", "Strych": "Attic",
            "Pralnia": "Laundry room", "Garderoba": "Wardrobe", "Toaleta": "Toilet", "Mały pokój": "Small room", "Duży pokój": "Big room"}
EN_NOUNS = {"światło": "light", "oświetlenie": "lights", "lampa": "lamp", "lampka nocna": "bedside lamp", "lampa stojąca": "floor lamp", "żyrandol": "chandelier",
            "taśma LED": "LED strip", "światło sufitowe": "ceiling light", "roleta": "blind", "rolety": "blinds", "zasłony": "curtains", "gniazdko": "plug",
            "telewizor": "TV", "głośnik": "speaker", "wentylator": "fan", "wentylator sufitowy": "ceiling fan", "termostat": "thermostat", "grzejnik": "radiator",
            "klimatyzacja": "AC", "czajnik": "kettle", "ekspres do kawy": "coffee machine", "brama garażowa": "door", "drzwi garażowe": "door", "drzwi do garażu": "door", "światło główne": "ceiling light", "kinkiet": "wall light", "lampka": "small lamp", "lampa wisząca": "pendant light",
            "żaluzje": "shutters", "oczyszczacz powietrza": "air purifier", "nawilżacz": "humidifier", "pralka": "washing machine", "zmywarka": "dishwasher", "soundbar": "soundbar",
            "listwa zasilająca": "power strip", "okap": "hood", "radio": "radio", "klimatyzator": "air conditioner", "wiatrak": "fan"}
# Words that never occur in training. Used only for pl_test_newwords.jsonl
NEW = dict(
    AREAS=[("Altana", "w altanie", "altany", "altanę"), ("Antresola", "na antresoli", "antresoli", "antresolę"), ("Sauna", "w saunie", "sauny", "saunę"),
           ("Pokój Hani", "w pokoju Hani", "pokoju Hani", "pokój Hani"), ("Domek gościnny", "w domku gościnnym", "domku gościnnego", "domek gościnny"),
           ("Szklarnia", "w szklarni", "szklarni", "szklarnię"), ("Pracownia", "w pracowni", "pracowni", "pracownię"), ("Hol", "w holu", "holu", "hol"),
           ("Pokój muzyczny", "w pokoju muzycznym", "pokoju muzycznego", "pokój muzyczny"), ("Weranda", "na werandzie", "werandy", "werandę")],
    LIGHTS=[N("reflektor", "reflektora", "reflektor", "reflektorze", "m"), N("latarnia", "latarni", "latarnię", "latarni", "f"), N("neon", "neonu", "neon", "neonie", "m"),
            N("lampion", "lampionu", "lampion", "lampionie", "m"), N("świetlówka", "świetlówki", "świetlówkę", "świetlówce", "f"), N("jarzeniówki", "jarzeniówek", "jarzeniówki", "jarzeniówkach", "p")],
    COVERS=[N("plisy", "plis", "plisy", "plisach", "p"), N("okiennice", "okiennic", "okiennice", "okiennicach", "p"), N("moskitiera", "moskitiery", "moskitierę", "moskitierze", "f")],
    SWITCHES=[(N(*a), None) for a in [("akwarium", "akwarium", "akwarium", "akwarium", "n"), ("kosiarka", "kosiarki", "kosiarkę", "kosiarce", "f"), ("toster", "tostera", "toster", "tosterze", "m"),
              ("grzałka", "grzałki", "grzałkę", "grzałce", "f"), ("serwer", "serwera", "serwer", "serwerze", "m"), ("inkubator", "inkubatora", "inkubator", "inkubatorze", "m")]],
    FANS=[N("nawiew", "nawiewu", "nawiew", "nawiewie", "m"), N("dmuchawa", "dmuchawy", "dmuchawę", "dmuchawie", "f")],
    CLIMATES=[N("piec", "pieca", "piec", "piecu", "m"), N("kominek", "kominka", "kominek", "kominku", "m"), N("farelka", "farelki", "farelkę", "farelce", "f")],
    MEDIA=[N("amplituner", "amplitunera", "amplituner", "amplitunerze", "m"), N("gramofon", "gramofonu", "gramofon", "gramofonie", "m"), N("monitor", "monitora", "monitor", "monitorze", "m")],
    LOCKS=[N("drzwi na taras", "drzwi na taras", "drzwi na taras", "drzwiach na taras", "p"), N("kłódka", "kłódki", "kłódkę", "kłódce", "f"), N("sejf", "sejfu", "sejf", "sejfie", "m")],
)
