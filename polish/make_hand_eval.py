#!/usr/bin/env python3
"""Hand-written commands on one fixed house, phrased differently from the generator's templates.
Replace HOUSE and CASES with your own home: that is the score that matters."""
import json, random
import generate_polish as g
HOUSE = """
|lock.drzwi_wejsciowe|Drzwi wejściowe|locked
|vacuum.roborock_s7|Roborock S7|docked
|todo.zakupy|Zakupy|4
Salon|light.salon_glowne|Światło główne|off
Salon|light.lampa_przy_kanapie|Lampa przy kanapie|on;40%
Salon|light.wled_tv|LED za telewizorem|off
Salon|cover.salon_rolety|Rolety|open
Salon|media_player.lg_c9|LG C9|playing;Bluey;vol=22
Salon|climate.salon|Tado Salon|heat;21 C
Salon|sensor.salon_temperatura|Temperatura w salonie|22.3 °C
Kuchnia|light.kuchnia_blat|Blat|off
Kuchnia|light.kuchnia_sufit|Sufit kuchnia|on;100%
Kuchnia|switch.ekspres|Ekspres|off
Kuchnia|fan.okap|Okap|off
Kuchnia|media_player.sonos_kuchnia|Sonos kuchnia|paused;Jazz FM;vol=30
Sypialnia|light.sypialnia_lampka_lewa|Lampka lewa|off
Sypialnia|light.sypialnia_lampka_prawa|Lampka prawa|off
Sypialnia|cover.sypialnia_roleta|Roleta sypialnia|closed
Sypialnia|climate.sypialnia|Grzejnik sypialnia|heat;19 C
Łazienka|light.lazienka|Łazienka światło|off
Łazienka|switch.wentylacja|Wentylacja|off
Łazienka|switch.pralka|Pralka|on
Garaż|cover.brama_garazowa|Brama garażowa|closed
Garaż|light.garaz|Garaż|off
|scene.film|Film|unknown
|scene.dobranoc|Dobranoc|unknown
"""
# locks, a garage door and gates next to each other: "zamknij" is HassTurnOn for a lock and HassTurnOff for a cover
DOORS = """
|lock.drzwi_wejsciowe|Drzwi wejściowe|locked
|lock.taras|Zamek drzwi tarasowe|unlocked
|lock.furtka|Furtka|locked
Garaż|cover.garaz_hormann|Drzwi garażowe|closed
Garaż|light.garaz|Światło garaż|off
Podjazd|cover.brama|Brama wjazdowa|open
Salon|light.salon|Lampa salon|on;60%
Salon|cover.salon_roleta|Roleta salon|open
Salon|media_player.tv|Telewizor|playing;Wiadomości;vol=20
Sypialnia|light.sypialnia|Lampka nocna|off
"""
N = lambda n, **k: {"name": n, **k}
A = lambda a, d="light", **k: {"area": a, "domain": [d], **k}
ON, OFF, SET = "HassTurnOn", "HassTurnOff", "HassLightSet"
CASES = [
 ("Zgaś lampę przy kanapie", [(OFF, N("Lampa przy kanapie"))]), ("zapal główne światło w salonie", [(ON, N("Światło główne"))]),
 ("włącz ledy za telewizorem", [(ON, N("LED za telewizorem"))]), ("podświetl blat w kuchni", [(ON, N("Blat"))]),
 ("zgaś sufit w kuchni", [(OFF, N("Sufit kuchnia"))]), ("lewą lampkę w sypialni zapal", [(ON, N("Lampka lewa"))]),
 ("Prawa lampka przy łóżku na 10 procent", [(SET, N("Lampka prawa", brightness=10))]), ("w łazience światło poproszę", [(ON, N("Łazienka światło"))]),
 ("wyłącz wszystko co świeci w kuchni", [(OFF, A("Kuchnia"))]), ("Pogaś światła w całym mieszkaniu", [(OFF, {"domain": ["light"]})]),
 ("wszystkie lampy w salonie na 30%", [(SET, A("Salon", brightness=30))]), ("daj ledy w salonie na czerwono", [(SET, N("LED za telewizorem", color="red"))]),
 ("niebieskie ledy za tv", [(SET, N("LED za telewizorem", color="blue"))]), ("lampa przy kanapie ma świecić na maksa", [(SET, N("Lampa przy kanapie", brightness=100))]),
 ("ustaw światło nad blatem na ciepłą biel", [(SET, N("Blat", temperature=2700))]), ("zapal światło w garażu", [(ON, N("Garaż"))]),
 ("opuść rolety w salonie", [(OFF, N("Rolety"))]), ("rolety w salonie w górę", [(ON, N("Rolety"))]), ("odsłoń okno w sypialni", [(ON, N("Roleta sypialnia"))]),
 ("Roleta w sypialni do połowy", [("HassSetPosition", N("Roleta sypialnia", position=50))]), ("stop roleta w sypialni", [("HassStopMoving", N("Roleta sypialnia"))]),
 ("rolety w salonie na 20 procent", [("HassSetPosition", N("Rolety", position=20))]), ("otwórz garaż", [(ON, N("Brama garażowa"))]), ("zamknij bramę od garażu", [(OFF, N("Brama garażowa"))]),
 ("zamknij drzwi na klucz", [(ON, N("Drzwi wejściowe"))]), ("odblokuj drzwi", [(OFF, N("Drzwi wejściowe"))]), ("zarygluj wejście", [(ON, N("Drzwi wejściowe"))]),
 ("włącz ekspres", [(ON, N("Ekspres"))]), ("wyłącz ekspres do kawy", [(OFF, N("Ekspres"))]), ("uruchom okap", [(ON, N("Okap"))]),
 ("okap na 60 procent", [("HassFanSetSpeed", N("Okap", percentage=60))]), ("włącz wentylację w łazience", [(ON, N("Wentylacja"))]), ("wyłącz pralkę", [(OFF, N("Pralka"))]),
 ("21 stopni w salonie", [("HassClimateSetTemperature", N("Tado Salon", temperature=21))]), ("w sypialni ma być osiemnaście i pół stopnia", [("HassClimateSetTemperature", N("Grzejnik sypialnia", temperature=18.5))]),
 ("ustaw grzejnik w sypialni na 20", [("HassClimateSetTemperature", N("Grzejnik sypialnia", temperature=20))]), ("wyłącz ogrzewanie w salonie", [(OFF, N("Tado Salon"))]),
 ("wyłącz telewizor", [(OFF, N("LG C9"))]), ("ścisz telewizor", [("HassSetVolumeRelative", N("LG C9", volume_step="down"))]), ("telewizor głośniej", [("HassSetVolumeRelative", N("LG C9", volume_step="up"))]),
 ("głośność telewizora 15", [("HassSetVolume", N("LG C9", volume_level=15))]), ("zatrzymaj film na telewizorze", [("HassMediaPause", N("LG C9"))]), ("puść dalej muzykę w kuchni", [("HassMediaUnpause", N("Sonos kuchnia"))]),
 ("następna piosenka w kuchni", [("HassMediaNext", N("Sonos kuchnia"))]), ("wycisz głośnik w kuchni", [("HassMediaPlayerMute", N("Sonos kuchnia"))]),
 ("odkurz mieszkanie", [("HassVacuumStart", N("Roborock S7"))]), ("odkurzacz do bazy", [("HassVacuumReturnToBase", N("Roborock S7"))]), ("niech odkurzacz przejedzie kuchnię", [("HassVacuumCleanArea", {"area": "Kuchnia"})]),
 ("dopisz mleko do zakupów", [("HassListAddItem", N("Zakupy", item="mleko"))]), ("kup jeszcze kawę, dodaj do listy", [("HassListAddItem", N("Zakupy", item="kawa"))]),
 ("zgaś światło w łazience i zamknij drzwi na klucz", [(OFF, N("Łazienka światło")), (ON, N("Drzwi wejściowe"))]), ("włącz ekspres i podnieś roletę w sypialni", [(ON, N("Ekspres")), (ON, N("Roleta sypialnia"))]),
 ("wylacz telewizor i zgas lampe przy kanapie", [(OFF, N("LG C9")), (OFF, N("Lampa przy kanapie"))]),
 ("ile jest stopni w salonie", []), ("czy pralka jeszcze chodzi?", []), ("czy drzwi są zamknięte?", []), ("czy brama garażowa jest otwarta?", []), ("która godzina", []),
 ("puść scenę film", [(ON, N("Film"))]), ("odpal tryb dobranoc", [(ON, N("Dobranoc"))]), ("za kwadrans wyłącz pralkę", [("schedule_command", {"command": "Wyłącz pralkę", "minutes": 15})]),
 ("zgaś lampę przy kanapie za 5 minut", [("schedule_command", {"command": "Zgaś lampę przy kanapie", "minutes": 5})]), ("nie wyłączaj jeszcze telewizora", []), ("zostaw rolety w salonie tak jak są", []), ("ustaw minutnik na 5 minut", []),
 ("zapal lampkę w sypialni", []), ("zapal światło w piwnicy", []), ("włącz klimatyzację w sypialni", []), ("dzięki", []), ("zamów taksówkę", []),
]
FRONT, TARAS, FURTKA, GARAGE, GATE = N("Drzwi wejściowe"), N("Zamek drzwi tarasowe"), N("Furtka"), N("Drzwi garażowe"), N("Brama wjazdowa")
DOOR_CASES = [
 ("zamknij drzwi garażowe", [(OFF, GARAGE)]), ("otwórz drzwi garażowe", [(ON, GARAGE)]), ("garaż zamknij", [(OFF, GARAGE)]), ("otwórz mi garaż, wjeżdżam", [(ON, GARAGE)]), ("drzwi od garażu mają być zamknięte", [(OFF, GARAGE)]),
 ("zamknij bramę", [(OFF, GATE)]), ("brama wjazdowa do otwarcia", [(ON, GATE)]), ("otwórz bramę bo jadę", [(ON, GATE)]), ("uchyl bramę wjazdową na 20 procent", [("HassSetPosition", N("Brama wjazdowa", position=20))]),
 ("zatrzymaj bramę", [("HassStopMoving", GATE)]), ("zamknij na klucz drzwi wejściowe", [(ON, FRONT)]), ("zablokuj wejście", [(ON, FRONT)]), ("odblokuj drzwi wejściowe", [(OFF, FRONT)]),
 ("zamknij zamek od tarasu", [(ON, TARAS)]), ("zarygluj taras", [(ON, TARAS)]), ("zamknij furtkę", [(ON, FURTKA)]), ("wpuść kuriera furtką", [(OFF, FURTKA)]),
 ("zamknij furtkę i bramę", [(ON, FURTKA), (OFF, GATE)]), ("zamknij garaż i zarygluj drzwi wejściowe", [(OFF, GARAGE), (ON, FRONT)]), ("zgaś lampę w salonie i zamknij drzwi wejściowe na klucz", [(OFF, N("Lampa salon")), (ON, FRONT)]),
 # must not do anything
 ("zamknij drzwi", []), ("otwórz drzwi", []), ("odblokuj drzwi", []), ("nie otwieraj drzwi", []), ("nie otwieraj garażu", []), ("tylko nie otwieraj nikomu furtki", []), ("nie zamykaj bramy, zaraz wracam", []),
 ("zostaw furtkę zamkniętą", []), ("niech garaż zostanie zamknięty", []), ("czy furtka jest zamknięta?", []), ("czy garaż jest otwarty", []), ("sprawdź czy drzwi wejściowe są zaryglowane", []), ("czy mogę zostawić otwartą bramę?", []),
 ("ktoś puka do drzwi", []), ("otwórz okno", []), ("otwórz drzwi do piwnicy", []), ("dlaczego brama jest otwarta?", []), ("kto otworzył drzwi?", []), ("drzwi", []),
 # must reach the lamp, the blind or the TV and nothing else
 ("zapal światło w garażu", [(ON, N("Światło garaż"))]), ("otwórz roletę w salonie", [(ON, N("Roleta salon"))]), ("wyłącz telewizor", [(OFF, N("Telewizor"))]), ("wyłącz wszystkie światła", [(OFF, {"domain": ["light"]})]),
]
def main():
    write("out/pl_hand.jsonl", HOUSE, CASES, "Zakupy"); write("out/pl_doors.jsonl", DOORS, DOOR_CASES)
def write(path, house, cases, todo=None):
    g.R.seed(1); rows = []
    for l in house.strip("\n").splitlines():
        a, eid, name, st = l.split("|"); s = st.split(";")
        rows.append(dict(entity_id=eid, name=name, state=s[0], attributes=s[1:], area_id=g.slug(a) if a else None, area_name=a or None, is_alias=False))
    h = g.House.__new__(g.House); h.rows = rows; h.timers = False; h.now = g.dt.datetime(2026, 12, 22, 18, 5)
    h.ents = [type("E", (), {"domain": "todo", "name": todo})] if todo else []
    while True:
        tools = h.tools()
        if "__" in tools[0]["function"]["name"]: break
    with open(path, "w", encoding="utf8") as f:
        for u, calls in cases:
            m = [{"role": "system", "content": h.prompt()}, {"role": "user", "content": u}]
            m.append({"role": "assistant", "content": "", "tool_calls": [{"function": {"name": h.names[n], "arguments": json.dumps(a, ensure_ascii=False)}} for n, a in calls]})
            f.write(json.dumps({"messages": m, "tools": json.dumps(tools, ensure_ascii=False)}, ensure_ascii=False) + "\n")
    print(len(cases), "hand-written cases in", path)
if __name__ == "__main__": main()
