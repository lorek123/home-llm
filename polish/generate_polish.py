#!/usr/bin/env python3
"""Generate a Polish Home Assistant tool-calling dataset for Home-FunctionGemma-270m.

    python3 generate_polish.py --train 20000 --test 1000 --out out

Differences from data/generate_data.py in acon96/home-llm:
  * grammar: users say "zgaś lampkę w sypialni", the entity is called "Lampka - Sypialnia"
  * tools: schemas dumped from Home Assistant (ha_tools.json), filtered per house as HA does
  * prompt: the layout home-llm sends for FunctionGemma (areas as headings, states and date last)
"""
import argparse, copy, datetime as dt, hashlib, json, os, random, re, unicodedata
from jinja2 import Environment
from lexicon import *

HERE = os.path.dirname(os.path.abspath(__file__))
PERSONA = ("Jesteś 'Al', pomocnym asystentem AI, który kontroluje urządzenia w domu. Wykonaj poniższe zadanie zgodnie z "
           "instrukcją lub odpowiedz na poniższe pytanie, korzystając wyłącznie z podanych informacji.")
# PROMPT_BASE_STATES_LAST + NO_SYSTEM_PROMPT_EXTRAS from custom_components/llama_conversation/const.py. Keep them the same:
# the devices come first and never change, the current states come last, so little has to be read again.
LAYOUT = """{{ persona }}
<devices>:
{%- macro row(device) %}
{{ device.entity_id.split('.')[0] }} '{{ device.name }}'
{%- for alias in devices | selectattr('is_alias') | selectattr('entity_id', 'eq', device.entity_id) %} / '{{ alias.name }}'{% endfor %}
{%- endmacro %}
{%- for device in devices | rejectattr('is_alias') | selectattr('area_id', 'none') %}{{ row(device) }}{% endfor %}
{%- for area in devices | rejectattr('is_alias') | rejectattr('area_id', 'none') | groupby('area_name') %}
## <area>: {{ area.grouper }}
{%- for device in area.list %}{{ row(device) }}{% endfor %}
{%- endfor %}
<states>:
{%- set current = namespace(devices=[]) %}
{%- for device in devices | rejectattr('is_alias') if device.entity_id.split('.')[0] not in ('scene', 'button', 'input_button', 'event') and (device.state not in ('off', 'closed') or device.attributes) %}
{%- set current.devices = current.devices + [device] %}
{%- endfor %}
{%- for device in current.devices | selectattr('area_id', 'none') %}
'{{ device.name }}' = {{ ([device.state] + device.attributes) | join(";") }}
{%- endfor %}
{%- for area in current.devices | rejectattr('area_id', 'none') | groupby('area_name') %}
## <area>: {{ area.grouper }}
{%- for device in area.list %}
'{{ device.name }}' = {{ ([device.state] + device.attributes) | join(";") }}
{%- endfor %}
{%- endfor %}
{%- if room %}
{{ room }}
{%- endif %}
{{ date }}
<user_instruction>:"""
def layout(**labels):
    s = LAYOUT
    for k, v in labels.items(): s = s.replace(f"<{k}>", v)
    return Environment().from_string(s)
PROMPT = layout(devices="Urządzenia", area="Obszar", states="Stan teraz (czego tu nie ma, jest wyłączone lub zamknięte)", user_instruction="Instrukcja użytkownika")
DAYS_ACC = ["poniedziałek", "wtorek", "środę", "czwartek", "piątek", "sobotę", "niedzielę"]
DAYS_NOM = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]
MONTHS = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień", "wrzesień", "październik", "listopad", "grudzień"]
MONTHS_GEN = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"]
RGB = {"red": (255, 0, 0), "green": (0, 128, 0), "blue": (0, 0, 255), "yellow": (255, 255, 0), "orange": (255, 165, 0), "purple": (128, 0, 128),
       "pink": (255, 192, 203), "white": (255, 255, 255), "turquoise": (64, 224, 208)}
SONGS = ["Małomiasteczkowy", "Bohemian Rhapsody", "Wiadomości", "Bluey", "Ojciec Mateusz", "Chopin: Nokturny", "Jazz FM", "Podcast poranny"]
TOOLS = json.load(open(os.path.join(HERE, "ha_tools.json"), encoding="utf8"))
R = random.Random()

def slug(s):
    s = s.replace("ł", "l").replace("Ł", "L")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")
def cap(s): return s[:1].upper() + s[1:]

# ---------------------------------------------------------------- held-out phrasings
class Pool:
    """Choose a phrasing. About one in nine is reserved for the 'unseen' test set."""
    mode = "train"      # train -> only seen phrasings, unseen -> only reserved ones when a list has any
    used_unseen = False
    # reserved by hand, because the hash left these kinds of command without an unseen phrasing
    extra = {"zarygluj {x}", "zamknij zamek w {l}", "odrygluj {x}", "czy możesz odblokować {x}?", "przestaw {x} na {t}", "chcę mieć {t} {a}", "zrób {x} na {adv}", "zmień kolor {g} na {adj}",
             "daj {c} na {l}", "za {d} trzeba {f} {x}", "{i} za {d} {x}", "nie ruszaj {g}"}
    @classmethod
    def held(cls, s): return s in cls.extra or hashlib.md5(s.encode()).digest()[0] % 9 == 0
    @classmethod
    def pick(cls, options):
        seen = [o for o in options if not cls.held(str(o))] or options
        if cls.mode == "unseen":
            held = [o for o in options if cls.held(str(o))]
            if held and len(held) < len(options):
                cls.used_unseen = True
                return R.choice(held)
        return R.choice(seen)
WRAP = ["{i} {x}", "{i} {x}", "{i} {x}", "{i} proszę {x}", "proszę {f} {x}", "czy możesz {f} {x}?", "możesz {f} {x}?", "czy mógłbyś {f} {x}?", "hej, {i} {x}",
        "{i} mi {x}", "chcę {f} {x}", "trzeba {f} {x}", "spróbuj {f} {x}", "{i} teraz {x}", "chciałbym {f} {x}", "chciałabym {f} {x}", "dasz radę {f} {x}?", "weź {i} {x}", "{x} {i}", "{x} proszę {f}"]
def say(verbs, x):
    """verbs: [(imperative, infinitive)]"""
    combo = Pool.pick([(v, w) for v in verbs for w in dict.fromkeys(WRAP)] + [(v, "{i} {x}") for v in verbs] * 5)
    (i, f), w = combo
    return w.format(i=i, f=f, x=x)
def T(options, **k):
    t = Pool.pick(options)
    if "do {p}" in t and k["p"][0].isalpha() and k["p"] != "połowy":       # "do" takes the genitive
        n = next(i for i in range(101) if words(i) == k["p"].removesuffix(" procent"))
        k["p"] = (TENS_GEN[n] if n in TENS_GEN else str(n)) + " procent"
    return t.format(**k)

ON = [("włącz", "włączyć"), ("uruchom", "uruchomić")]
OFF = [("wyłącz", "wyłączyć")]
L_ON = [("włącz", "włączyć"), ("zapal", "zapalić"), ("zaświeć", "zaświecić")]
L_OFF = [("wyłącz", "wyłączyć"), ("zgaś", "zgasić")]
OPEN, CLOSE = [("otwórz", "otworzyć")], [("zamknij", "zamknąć")]
C_OPEN = {"rol": OPEN + [("podnieś", "podnieść"), ("odsłoń", "odsłonić")], "żal": OPEN + [("podnieś", "podnieść"), ("odsłoń", "odsłonić")],
          "zas": [("odsłoń", "odsłonić"), ("rozsuń", "rozsunąć"), ("otwórz", "otworzyć")], "mar": [("rozwiń", "rozwinąć"), ("otwórz", "otworzyć"), ("rozłóż", "rozłożyć")], "bra": OPEN + [("podnieś", "podnieść")],
          "pli": OPEN + [("podnieś", "podnieść"), ("odsłoń", "odsłonić")], "oki": OPEN, "drz": OPEN, "wro": OPEN, "mos": OPEN + [("podnieś", "podnieść")]}
C_CLOSE = {"rol": CLOSE + [("opuść", "opuścić"), ("zasłoń", "zasłonić"), ("spuść", "spuścić")], "żal": CLOSE + [("opuść", "opuścić"), ("zasłoń", "zasłonić")],
           "zas": [("zaciągnij", "zaciągnąć"), ("zasuń", "zasunąć"), ("zamknij", "zamknąć")], "mar": [("zwiń", "zwinąć"), ("zamknij", "zamknąć"), ("złóż", "złożyć")], "bra": CLOSE + [("opuść", "opuścić")],
           "pli": CLOSE + [("opuść", "opuścić"), ("zasłoń", "zasłonić")], "oki": CLOSE, "drz": CLOSE, "wro": CLOSE, "mos": CLOSE + [("opuść", "opuścić")]}

# ---------------------------------------------------------------- the house
class Ent:
    def __init__(s, domain, noun, area=None, mod=None):
        s.domain, s.noun, s.area, s.mod = domain, noun, area, mod
        s.head = noun["nom"].split()[0]
        s.name = s.eid = s.state = s.said = s.called = None; s.attrs = []; s.aliases = []; s.say_area = True
        s.plain = bool(area and area[0] == "Garaż" and "garaż" in noun["nom"])       # not 'brama garażowa w garażu'
    @property
    def dev(s): return s.domain
    def ref(s, case="acc", area=None):
        """How a person refers to it: 'lampkę przy łóżku w sypialni'."""
        out = s.noun[case]
        if s.mod: out += " " + s.mod
        use = s.say_area if area is None else area
        if s.area and use and not s.plain:
            loc, gen = s.area[1], s.area[2]
            out += " " + (loc if R.random() < .88 or s.mod else ("ze " if gen.startswith(("spi", "str")) else "z ") + gen)
        s.said = out
        return out
    def spoken(s):
        return cap(s.noun["nom"] + (" " + s.mod if s.mod else "") + (" " + s.area[1] if s.area and s.say_area and not s.plain else ""))

def friendly(e, in_area):
    n = cap(e.noun["nom"]) + (" " + e.mod if e.mod else "")
    if e.domain == "lock":
        return R.choice([cap(e.noun["nom"]), "Zamek " + e.noun["gen"], "Zamek - " + e.noun["nom"], "Zamek " + e.noun["nom"], "Zamek w " + e.noun["loc"], cap(e.noun["nom"]) + " zamek"])
    if e.noun["nom"] in BRANDS and not e.mod and R.random() < .35: n = R.choice(BRANDS[e.noun["nom"]])
    if e.area is None: return n
    a = e.area
    styles = [f"{n} {a[1]}", f"{n} {a[1]}", f"{n} {a[0].lower()}", f"{a[0]} {n[:1].lower() + n[1:] if n.split()[0].istitle() and n.split()[0] not in ('Sonos','Roborock','Roomba','Dreame') else n}", f"{a[0]} - {n}", f"{n} - {a[0]}", f"{n} ({a[0].lower()})", f"{a[0]} {n}"]
    if in_area: styles += [n] * 5
    s = R.choice(styles)
    q = R.random()
    if q < .08 and e.noun["nom"] in EN_NOUNS and a[0] in EN_ROOMS and not e.mod: s = f"{EN_ROOMS[a[0]]} {EN_NOUNS[e.noun['nom']]}"   # English names
    elif q < .25 and e.mod and in_area and e.only_mod: s = cap(e.mod)                 # "Nad stołem"
    elif q < .18 and e.domain == "light" and e.only_light: s = a[0]                   # a lamp called just "Garaż"
    elif q < .22: s = f"{R.choice(['Shelly', 'Hue', 'Tuya', 'Aqara', 'Zigbee', 'Sonoff'])} {n[:1].lower() + n[1:]} {a[0].lower()}"
    elif q < .25 and in_area is False: s = slug(f"{a[0]} {n}")
    if R.random() < .05: s = unicodedata.normalize("NFKD", s.replace("ł", "l").replace("Ł", "L")).encode("ascii", "ignore").decode()
    return s

GENERIC = {"światło", "światła", "oświetlenie", "lampa", "lampę", "roleta", "roletę", "rolety"}
FACT_EN = {"temperatura": "Temperature", "wilgotność": "Humidity", "poziom CO2": "Carbon dioxide", "poziom pyłu PM2.5": "PM2.5", "okno": "Window Contact"}
UNITS = {"temperatura": " °C", "wilgotność": " %", "poziom CO2": " ppm", "poziom pyłu PM2.5": " μg/m³"}
def english_name(e):
    n = EN_NOUNS.get(e.noun["nom"]); a = EN_ROOMS.get(e.area[0])
    if not n or not a or e.mod: return None
    return R.choice([f"{a} {n}", f"{a} {n.title()}", f"{a} {n} switch {a} {n}", f"{R.choice(['Shelly', 'Lidl', 'Aqara', 'Mi', 'Tuya'])} {n} {R.randint(1, 4)}"])
def alias_forms(e):
    """Nominative and accusative, with and without the room."""
    m = " " + e.mod if e.mod else ""; a = " " + e.area[1] if e.area else ""
    f = [e.noun["nom"] + m, e.noun["nom"] + m + a, e.noun["nom"] + m + a, e.noun["acc"] + m, e.noun["acc"] + m + a]
    if e.area and not e.mod: f.append(e.noun["nom"] + " " + e.area[0].lower())
    return sorted({x for x in f if x.lower() != e.name.lower()})
def set_state(e):
    d, a = e.domain, []
    if d == "light":
        e.state = R.choice(["on", "off"])
        if e.state == "on":
            if R.random() < .2: c, v = R.choice(list(RGB.items())); a.append(f"{c} {v}")
            if R.random() < .75: a.append(f"{R.randint(1, 100)}%")
    elif d in ("switch", "fan"): e.state = R.choice(["on", "off"])
    elif d == "cover": e.state = R.choices(["open", "closed", "opening", "closing"], [48, 48, 2, 2])[0]
    elif d == "lock": e.state = R.choice(["locked", "unlocked"])
    elif d == "climate":
        e.state = R.choice(["heat", "off", "auto"] + (["cool"] * 3 if e.head.startswith("klim") else ["heat"] * 3)); a.append(f"{R.randint(16, 26)} C")
        if R.random() < .15: a.append(R.choice(["auto", "low", "high"]))
    elif d == "media_player":
        e.state = R.choice(["off", "off", "playing", "paused", "idle", "on"])
        if e.state in ("playing", "paused"): a.append(R.choice(SONGS))
        if e.state != "off": a.append(f"vol={R.randint(3, 90)}")
    elif d == "vacuum": e.state = R.choice(["docked", "docked", "cleaning", "returning", "idle", "paused"])
    elif d == "todo": e.state = str(R.randint(0, 14))
    elif d == "scene": e.state = R.choice(["unknown", f"2026-{R.randint(1, 12):02}-{R.randint(1, 28):02}T{R.randint(0, 23):02}:{R.randint(0, 59):02}:{R.randint(0, 59):02}+00:00"])
    e.attrs = a

class House:
    def __init__(s):
        s.build(); s.finish()
    def build(s):
        while True:
            areas = R.sample(AREAS, R.randint(2, 9)); gate = [a for a in AREAS if a[0] in GATES]
            if gate and R.random() < .3 and not any(a in areas for a in gate): areas[0] = R.choice(gate)
            names = {a[0] for a in areas}
            if not any(len(c & names) > 1 for c in CONFLICTS): break
        s.areas, s.has_areas, s.ents, s.facts = areas, R.random() < .8, [], []
        for a in areas:
            out = a[0] in OUTDOOR
            heads = set()
            for n in R.sample(LIGHTS, R.choice([0, 1, 1, 2, 2, 3])):
                h = n["nom"].split()[0]; h = "światło" if h == "oświetlenie" else h; h = h.rstrip("y") if h == "kinkiety" else h
                if h in heads: continue
                heads.add(h)
                if " " not in n["nom"] and h in ("lampa", "lampka", "taśma", "kinkiet", "światło") and n["g"] != "p" and not out and R.random() < .35:
                    for m in R.sample(LIGHT_MODS, R.choice([1, 2])): s.ents.append(Ent("light", n, a, m))
                else: s.ents.append(Ent("light", n, a))
            if a[0] in GATES and R.random() < .8: s.ents.append(Ent("cover", R.choice(GATES[a[0]]), a))
            elif a[0] in ("Taras", "Balkon"):
                if R.random() < .5: s.ents.append(Ent("cover", MARKIZA, a))
            elif not out and R.random() < .5:
                n = R.choice(COVERS)
                if n["g"] == "f" and R.random() < .5:
                    for m in R.sample(COVER_MODS, 2): s.ents.append(Ent("cover", n, a, m))
                else: s.ents.append(Ent("cover", n, a))
            ok = [n for n, where in SWITCHES if where is None or a[0] in where]
            for n in R.sample(ok, min(len(ok), R.choice([0, 0, 1, 1, 2]))): s.ents.append(Ent("switch", n, a))
            if a[0] == "Kuchnia" and R.random() < .3: s.ents.append(Ent("fan", HOOD, a))
            elif R.random() < .25: s.ents.append(Ent("fan", R.choice(FANS), a))
            if not out and R.random() < .4: s.ents.append(Ent("climate", R.choice(CLIMATES), a))
            if R.random() < .35:
                for n in R.sample(MEDIA, R.choice([1, 1, 2])): s.ents.append(Ent("media_player", n, a))
            if R.random() < .3: s.facts.append(("sensor", "temperatura", a, f"{R.randint(150, 270) / 10}"))
            if R.random() < .15: s.facts.append(("sensor", "wilgotność", a, str(R.randint(30, 75))))
            if R.random() < .08: s.facts.append(("sensor", "poziom CO2", a, str(R.randint(380, 1600))))
            if R.random() < .06: s.facts.append(("sensor", "poziom pyłu PM2.5", a, str(R.randint(2, 90))))
            if not out and R.random() < .2: s.facts.append(("binary_sensor", "okno", a, R.choice(["on", "off"])))
        taken = {e.noun["nom"] for e in s.ents if e.domain == "cover"}
        for n in R.sample(LOCKS, R.choice([0, 1, 1, 2])):
            if "garaż" in n["nom"] and any("garaż" in t for t in taken): continue
            s.ents.append(Ent("lock", n))
        if R.random() < .5: s.ents.append(Ent("vacuum", R.choice(VACUUMS)))
        s.lists = []
        for i in R.sample(range(3), R.choice([0, 1, 1, 2])):
            names, gen = LISTS[i]; e = Ent("todo", N(names[0].lower(), gen, names[0].lower(), "", "f")); e.items = ITEMS[i]; e.name = R.choice(names); s.ents.append(e)
        if R.random() < .3:
            for w in R.sample(SCENES, R.randint(1, 3)):
                e = Ent("scene", N("scena " + w, "sceny " + w, "scenę " + w, "scenie " + w, "f")); e.word = w
                e.name = R.choice([cap(w), "Scena " + w, "Scena " + cap(w)] + (["Tryb " + w] if w in ("film", "relaks", "impreza") else [])); s.ents.append(e)
    def finish(s):
        """Names, states, entity ids and the prompt rows. Shared by all languages."""
        used = {}
        for e in s.ents:
            e.only_mod = sum(o.mod == e.mod and o.area is e.area for o in s.ents) == 1
            e.only_light = sum(o.domain == "light" and o.area is e.area for o in s.ents) == 1
        for e in s.ents:
            for _ in range(20):
                nm = e.name or friendly(e, bool(s.has_areas and e.area))
                key = (nm.lower(), e.area[0] if s.has_areas and e.area else None)
                clash = [k for k in used if k[0] == nm.lower() and (k[1] == key[1] or None in (k[1], key[1]))]
                if not clash: break
                e.name = None
            else: nm = e.spoken()
            used[(nm.lower(), e.area[0] if s.has_areas and e.area else None)] = e
            e.name = nm; set_state(e)
            base = slug(nm if e.area is None or slug(e.area[0]) in slug(nm) or R.random() < .3 else f"{e.area[0]} {nm}")
            e.eid = f"{e.domain}.{base}"
        seen = set()
        for e in s.ents:
            b, i = e.eid, 2
            while e.eid in seen: e.eid = f"{b}_{i}"; i += 1
            seen.add(e.eid)
        # one of a kind in the house -> people may drop the room
        for e in s.ents:
            same = [o for o in s.ents if o.domain == e.domain and o is not e and (o.head == e.head or {o.head, e.head} <= {"światło", "oświetlenie"} or o.head[:5] == e.head[:5])]
            e.unique = not same and not e.mod
            e.same = same
        for e in s.ents:
            if e.domain not in ("vacuum", "climate", "todo", "scene") and R.random() < .03: e.state, e.attrs = "unavailable", []
        s.with_aliases = R.random() < .5
        if s.with_aliases: s.add_aliases()
        s.rows = [dict(entity_id=e.eid, name=e.name, state=e.state, attributes=e.attrs, area=e.area, more=e.aliases) for e in s.ents]
        for d, w, a, v in s.facts:
            nm = f"{cap(w)} {a[1]}" if R.random() < .6 else f"{a[0]} {w}"; more = []
            if s.with_aliases and w in FACT_EN and a[0] in EN_ROOMS and R.random() < .5: more, nm = [nm], f"{EN_ROOMS[a[0]]} {R.choice(['', 'sensor ', 'Air Quality '])}{FACT_EN[w]}"
            s.rows.append(dict(entity_id=f"{d}.{slug(nm)}", name=nm, state=v + UNITS.get(w, ""), attributes=[], area=a, more=more))
        R.shuffle(s.rows)
        # home-llm lists every alias as a row of its own, right after the device
        s.rows = [{**{k: v for k, v in r.items() if k != "more"}, "name": n, "is_alias": i > 0} for r in s.rows for i, n in enumerate([r["name"]] + r["more"])]
        for r in s.rows:
            a = r.pop("area"); on = s.has_areas and a
            r["area_id"] = slug(a[0]) if on else None; r["area_name"] = a[0] if on else None
        d = dt.date(2025, 1, 1) + dt.timedelta(days=R.randint(0, 1400)); s.now = dt.datetime(d.year, d.month, d.day, R.randint(0, 23), R.randint(0, 59))
        s.timers = R.random() < .4; s.here = R.choice(s.areas) if s.has_areas and R.random() < .25 else None; s.floor = R.choice(["Parter", "Piętro", "1. piętro", "Ground floor", "Dół", "Góra"]) if s.here and R.random() < .3 else None
    def add_aliases(s):
        """What people add in Home Assistant so that devices with technical or English names can be spoken to."""
        taken = {}
        for e in s.ents: taken.setdefault(e.name.lower(), []).append(e)
        for e in s.ents:
            if e.domain in ("todo", "scene") or R.random() < .3: continue
            if R.random() < .5 and s.has_areas and e.area:
                n = english_name(e)
                if n and n.lower() not in taken: taken.pop(e.name.lower(), 0); taken[n.lower()] = [e]; e.name = n
            for n in R.sample(alias_forms(e), min(len(alias_forms(e)), R.choice([1, 1, 2, 2, 3, 4]))):
                other = [o for o in taken.get(n.lower(), []) if o is e or not (s.has_areas and o.area and e.area and o.area is not e.area)]
                if other or n.lower() in GENERIC and len(s.of("light")) > 1: continue
                taken.setdefault(n.lower(), []).append(e); e.aliases.append(n)
    def called(s, e, utterance):
        """Which of its names a device is called by: the one closest to what was said, the main name on a tie."""
        said = (e.said or utterance or "").lower(); stems = {w[:4] for w in re.findall(r"\w+", said)}
        def score(n): w = {x[:4] for x in re.findall(r"\w+", n.lower())}; return (n.lower() == said, len(w & stems) - .3 * len(w - stems))
        best = max([e.name] + e.aliases, key=score)
        return e.called if e.called and score(best)[1] <= 0 else best
    def prompt(s):
        n = s.now
        date = f"Aktualna godzina i data to {n:%H:%M} w {DAYS_ACC[n.weekday()]}, {n.day} {MONTHS[n.month - 1]} {n.year}."
        return PROMPT.render(persona=PERSONA, devices=s.rows, date=date, room=s.room_line())
    def room_line(s):
        """Home Assistant's own sentence about the room of the voice device; see README for how to pass it on."""
        floor = f" (floor {s.floor})" if getattr(s, "floor", None) else ""
        return f"You are in area {s.here[0]}{floor} and all generic commands like 'turn on the lights' should target this area." if getattr(s, "here", None) else ""
    def tools(s):
        doms = {r["entity_id"].split(".")[0] for r in s.rows}; out = []
        bare = R.random() < .2      # older Home Assistant versions do not prefix tool names
        for t in TOOLS:
            pre, short = t["name"].split("__", 1)
            if short == "schedule_command" and bare: continue      # added to Home Assistant after the prefixes
            if pre not in ("intent", "homeassistant", "llm") and pre not in doms: continue
            if short in ("HassSetPosition", "HassStopMoving") and "cover" not in doms: continue
            if "Timer" in short and short != "HassCancelAllTimers" and not s.timers: continue
            t = copy.deepcopy(t)
            if short == "get_items": t["parameters"]["properties"]["todo_list"]["enum"] = [e.name for e in s.ents if e.domain == "todo"]
            if bare: t["name"] = "todo_get_items" if short == "get_items" else short
            out.append({"type": "function", "function": t})
        s.names = {t["function"]["name"].split("__")[-1]: t["function"]["name"] for t in out}
        return sorted(out, key=lambda t: t["function"]["name"])
    def of(s, *d): return [e for e in s.ents if e.domain in d]
    def target(s, e, **k):
        """Arguments that make Home Assistant match exactly this entity."""
        a = {"name": e.name}
        if s.shared(e.name): a["area"] = e.area[0]
        return {**a, **k}
    def shared(s, name): return sum(name.lower() in [x.lower() for x in [o.name] + o.aliases] for o in s.ents) > 1
    def rename(s, u, calls):
        """Use the alias the user said, as the tool call must repeat a name from the list."""
        out = []
        for n, a, L in calls:
            if len(L) == 1 and "name" in a and L[0].aliases:
                e = L[0]; e.called = s.called(e, u); a = {k: v for k, v in a.items() if k != "area"}; a["name"] = e.called
                if s.shared(e.called): a = {"name": e.called, "area": e.area[0], **{k: v for k, v in a.items() if k != "name"}}
            out.append((n, a, L))
        return out

class Skip(Exception): pass
def pct(n):
    r = R.random()
    if r < .45: return f"{n} procent"
    if r < .8: return f"{n}%"
    return f"{words(n)} procent"
def level(): return R.choice([5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100, R.randint(1, 100)])

# every action returns (utterance, [(tool, args, entities)], confirmation)
def pick(h, *d, cond=lambda e: True):
    c = [e for e in h.of(*d) if cond(e)]
    if not c: raise Skip
    e = R.choice(c)
    # saying no room is only fair when nothing else in the house fits
    e.say_area = bool(e.area) and not (e.unique and R.random() < .45)
    if not e.say_area and e.head in ("światło", "oświetlenie", "ledy", "halogeny") and len(h.of("light")) > 1: e.say_area = True
    return e
def pick_cover(h):
    """Garage doors and gates are rare but matter most, so they are chosen more often than blinds."""
    return pick(h, "cover", cond=lambda e: e.head in GATE_HEADS) if any(e.head in GATE_HEADS for e in h.of("cover")) and R.random() < .5 else pick(h, "cover")
def done(e, stem, extra=""):
    p = PART[e.noun["g"]]
    return f"{e.spoken()} {stem}{p}{extra}."

def a_light(h):
    e = pick(h, "light")
    if R.random() < .5: return say(L_ON, e.ref()), [("HassTurnOn", h.target(e), [e])], done(e, "włączon")
    return say(L_OFF, e.ref()), [("HassTurnOff", h.target(e), [e])], done(e, "wyłączon")
def a_onoff(h):
    e = pick(h, "switch", "fan", "climate", "media_player")
    if R.random() < .5: return say(ON if e.domain != "climate" else ON[:1], e.ref()), [("HassTurnOn", h.target(e), [e])], done(e, "włączon")
    return say(OFF, e.ref()), [("HassTurnOff", h.target(e), [e])], done(e, "wyłączon")
def a_bright(h):
    e = pick(h, "light"); n = level(); call = lambda **k: [("HassLightSet", h.target(e, **k), [e])]
    if R.random() < .1:
        n, t = R.choice([(50, "na połowę jasności"), (100, "na maksa"), (100, "na pełną moc"), (100, "na maksymalną jasność")])
        return T(["ustaw {x} {t}", "daj {x} {t}", "przestaw {x} {t}"], x=e.ref(), t=t), call(brightness=n), done(e, "ustawion", f" na {n}%")
    p = pct(n)
    u = T(["ustaw jasność {g} na {p}", "zmień jasność {g} na {p}", "ustaw {x} na {p}", "ustaw {x} na {p} jasności", "daj {x} na {p}", "jasność {g} na {p}", "czy możesz ustawić {x} na {p}?",
           "proszę ustawić jasność {g} na {p}", "chcę mieć {x} na {p}"] + (["przyciemnij {x} do {p}", "ściemnij {x} do {p}", "przygaś {x} do {p}", "przygaś {x} na {p}"] if n < 60 else ["rozjaśnij {x} do {p}", "podkręć {x} do {p}", "zwiększ jasność {g} do {p}"]),
          x=e.ref(), g=e.ref("gen"), p=p)
    return u, call(brightness=n), done(e, "ustawion", f" na {n}%")
def a_color(h):
    e = pick(h, "light")
    if R.random() < .25:
        acc, nom, k = R.choice(WHITES)
        return T(["ustaw {x} na {c}", "zmień {x} na {c}", "przełącz {x} na {c}", "daj {c} na {l}", "ustaw barwę {g} na {c}"], x=e.ref(), g=e.ref("gen"), l=e.ref("loc"), c=acc), \
            [("HassLightSet", h.target(e, temperature=k), [e])], f"{e.spoken()}: {nom}."
    adj, adv, css = R.choice(COLORS); args = {"color": css}; tail = ""; extra = ""
    if R.random() < .2: n = level(); args["brightness"] = n; tail = R.choice([" i jasność na ", ", ", " na "]) + pct(n); extra = f", {n}%"
    u = T(["ustaw {x} na {adj}", "zmień kolor {g} na {adj}", "ustaw kolor {g} na {adj}", "zmień {x} na {adj}", "zaświeć {x} na {adv}", "ustaw {x} na {adv}", "zapal {x} na {adv}", "włącz {x} na {adv}", "przełącz {x} na kolor {adj}",
           "chcę {adj} kolor na {l}", "czy możesz ustawić {x} na {adv}?", "zrób {x} na {adv}", "niech {n} świeci na {adv}" if e.noun["g"] != "p" else "niech {n} świecą na {adv}"],
          x=e.ref(), g=e.ref("gen"), l=e.ref("loc"), n=e.ref("nom"), adj=adj, adv=adv) + tail
    return u, [("HassLightSet", h.target(e, **args), [e])], f"{e.spoken()}: kolor {adj}{extra}."
def a_cover(h):
    e = pick_cover(h); k = e.head[:3]
    if R.random() < .5:
        return say(C_OPEN[k], e.ref()), [("HassTurnOn", h.target(e), [e])], done(e, "otwart")
    return say(C_CLOSE[k], e.ref()), [("HassTurnOff", h.target(e), [e])], done(e, "zamknięt")
def a_coverpos(h):
    e = pick_cover(h)
    if R.random() < .2: return T(["zatrzymaj {x}", "stop, zatrzymaj {x}", "zatrzymaj natychmiast {x}", "wystarczy, zatrzymaj {x}", "niech {n} się zatrzyma" if e.noun["g"] != "p" else "niech {n} się zatrzymają"], x=e.ref(), n=e.ref("nom")), [("HassStopMoving", h.target(e), [e])], done(e, "zatrzyman")
    if R.random() < .25: n, p = 50, "połowy"; u = T(["otwórz {x} do {p}", "zamknij {x} do {p}", "opuść {x} do {p}", "ustaw {x} w połowie", "przymknij {x} do {p}"], x=e.ref(), p=p)
    else:
        n = level(); u = T(["ustaw {x} na {p}", "otwórz {x} na {p}", "ustaw pozycję {g} na {p}", "ustaw otwarcie {g} na {p}", "proszę ustawić {x} na {p}", "przestaw {x} na {p}"], x=e.ref(), g=e.ref("gen"), p=pct(n))
    return u, [("HassSetPosition", h.target(e, position=n), [e])], done(e, "ustawion", f" na {n}%")
def a_lock(h):
    e = pick(h, "lock")
    if R.random() < .5:
        u = T(["zamknij {x} na klucz", "zablokuj {x}", "zarygluj {x}", "zamknij zamek w {l}", "zablokuj zamek w {l}", "zamknij {x}", "czy możesz zamknąć {x} na klucz?", "proszę zablokować {x}", "zabezpiecz {x}"], x=e.ref(), l=e.ref("loc"))
        return u, [("HassTurnOn", h.target(e), [e])], done(e, "zablokowan")
    u = T(["odblokuj {x}", "odrygluj {x}", "otwórz zamek w {l}", "otwórz {x}", "odblokuj zamek w {l}", "proszę odblokować {x}", "czy możesz odblokować {x}?", "odklucz {x}"], x=e.ref(), l=e.ref("loc"))
    return u, [("HassTurnOff", h.target(e), [e])], done(e, "odblokowan")
def a_door(h):
    """'zamknij drzwi' or 'otwórz bramę' without saying which: act if there is one, ask if there are more, never guess."""
    if h.here: raise Skip
    gate = R.random() < .3; w = "bramę" if gate else "drzwi"; stem = "brama" if gate else "drzwi"
    D = [e for e in h.of("lock", "cover") if stem in e.noun["nom"].split()]; opening = R.random() < .5; h.door = None
    only_lock = not gate and R.random() < .3                      # 'zablokuj' and 'odblokuj' can only mean a lock
    if only_lock: D = [e for e in D if e.domain == "lock"]; v = [("odblokuj", "odblokować")] if opening else [("zablokuj", "zablokować")]
    else: v = OPEN if opening else CLOSE
    if len({e.noun["nom"] for e in D}) < len(D): raise Skip
    u = say(v, w)
    if not D:
        if h.of("lock") or any(e.head in GATE_HEADS for e in h.of("cover")): raise Skip
        return u, [], f"Nie widzę takiego urządzenia: {stem}."
    if len(D) == 1: return (u,) + door(h, D[0], opening)
    h.door = (D, opening); n = [e.noun["acc"] for e in D]; R.shuffle(n)
    return u, [], f"{'Którą bramę' if gate else 'Które drzwi'}: {', '.join(n[:-1])} czy {n[-1]}?"
def door(h, e, opening):
    e.say_area = False; e.said = e.noun["acc"]; lock = e.domain == "lock"
    return [("HassTurnOn" if opening != lock else "HassTurnOff", h.target(e), [e])], done(e, ("odblokowan" if opening else "zablokowan") if lock else ("otwart" if opening else "zamknięt"))
def a_fan(h):
    e = pick(h, "fan"); n = level()
    return T(["ustaw {x} na {p}", "ustaw prędkość {g} na {p}", "prędkość {g} na {p}", "zmień prędkość {g} na {p}", "daj {x} na {p}", "proszę ustawić {x} na {p}", "niech {n} chodzi na {p}", "ustaw obroty {g} na {p}"], x=e.ref(), g=e.ref("gen"), n=e.ref("nom"), p=pct(n)), \
        [("HassFanSetSpeed", h.target(e, percentage=n), [e])], done(e, "ustawion", f" na {n}%")
def a_climate(h):
    e = pick(h, "climate"); half = R.random() < .15; n = R.randint(16, 26); v = n + .5 if half else n
    st = plural(n, "stopień", "stopnie", "stopni"); num = R.choice([str(n), str(n), str(n), words(n)])
    t = (f"{n},5 stopnia" if num.isdigit() else f"{num} i pół stopnia") if half else R.choice([f"{num} {st}", f"{num} {st}", num, f"{num} {st} Celsjusza"])
    if e.area and R.random() < .5:
        a = e.area
        u = T(["ustaw temperaturę {a} na {t}", "ustaw {t} {a}", "zmień temperaturę {a} na {t}", "chcę mieć {t} {a}", "niech {a} będzie {t}", "temperatura {a} na {t}", "zrób {t} {a}", "poproszę {t} {a}", "czy możesz ustawić {t} {a}?"], a=a[1], t=t)
    else:
        u = T(["ustaw {x} na {t}", "przestaw {x} na {t}", "nastaw {x} na {t}", "ustaw temperaturę {g} na {t}", "zmień ustawienie {g} na {t}", "proszę ustawić {x} na {t}"], x=e.ref(), g=e.ref("gen"), t=t)
    return u, [("HassClimateSetTemperature", h.target(e, temperature=v), [e])], done(e, "ustawion", f" na {str(v).replace('.', ',')}°C")
def a_media(h):
    e = pick(h, "media_player"); x, g, l = e.ref(), e.ref("gen"), e.ref("loc"); n = level()
    k = R.choice("pause play next prev vol vol up down step mute unmute".split()); t = h.target
    if k == "pause": return T(["zatrzymaj odtwarzanie na {l}", "wstrzymaj {x}", "zapauzuj {x}", "pauza na {l}", "zatrzymaj muzykę na {l}", "daj pauzę na {l}", "wstrzymaj odtwarzanie na {l}"], x=x, l=l), [("HassMediaPause", t(e), [e])], f"{e.spoken()}: pauza."
    if k == "play": return T(["wznów odtwarzanie na {l}", "wznów {x}", "kontynuuj odtwarzanie na {l}", "wznów muzykę na {l}", "puść dalej na {l}", "odpauzuj {x}"], x=x, l=l), [("HassMediaUnpause", t(e), [e])], f"{e.spoken()}: odtwarzanie wznowione."
    if k == "next": return T(["następny utwór na {l}", "następna piosenka na {l}", "przełącz na następny utwór na {l}", "pomiń ten utwór na {l}", "puść następną piosenkę na {l}", "dalej na {l}"], l=l), [("HassMediaNext", t(e), [e])], "Następny utwór."
    if k == "prev": return T(["poprzedni utwór na {l}", "poprzednia piosenka na {l}", "wróć do poprzedniego utworu na {l}", "cofnij do poprzedniej piosenki na {l}", "puść poprzedni utwór na {l}"], l=l), [("HassMediaPrevious", t(e), [e])], "Poprzedni utwór."
    if k == "vol": return T(["ustaw głośność {g} na {p}", "głośność {g} na {p}", "zmień głośność {g} na {p}", "ustaw głośność na {l} na {p}", "daj głośność {g} na {p}", "proszę ustawić głośność {g} na {p}"], g=g, l=l, p=pct(n)), [("HassSetVolume", t(e, volume_level=n), [e])], f"{e.spoken()}: głośność {n}%."
    if k == "up": return T(["podgłośnij {x}", "zrób głośniej {x}", "zwiększ głośność {g}", "głośniej na {l}", "pogłośnij {x}", "podgłośnij trochę {x}", "czy możesz podgłośnić {x}?"], x=x, g=g, l=l), [("HassSetVolumeRelative", t(e, volume_step="up"), [e])], f"{e.spoken()}: głośniej."
    if k == "down": return T(["ścisz {x}", "przycisz {x}", "zmniejsz głośność {g}", "ciszej na {l}", "zrób ciszej {x}", "ścisz trochę {x}", "czy możesz ściszyć {x}?"], x=x, g=g, l=l), [("HassSetVolumeRelative", t(e, volume_step="down"), [e])], f"{e.spoken()}: ciszej."
    if k == "step":
        n = R.choice([5, 10, 15, 20, 25, 30]); up = R.random() < .5
        return T(["zwiększ głośność {g} o {p}", "podgłośnij {x} o {p}", "pogłośnij {x} o {p}"] if up else ["zmniejsz głośność {g} o {p}", "ścisz {x} o {p}", "przycisz {x} o {p}"], x=x, g=g, p=pct(n)), [("HassSetVolumeRelative", t(e, volume_step=n if up else -n), [e])], f"{e.spoken()}: {'głośniej' if up else 'ciszej'} o {n}%."
    if k == "mute": return T(["wycisz {x}", "wyłącz dźwięk na {l}", "wycisz dźwięk {g}", "czy możesz wyciszyć {x}?", "wycisz na chwilę {x}"], x=x, g=g, l=l), [("HassMediaPlayerMute", t(e), [e])], done(e, "wyciszon")
    return T(["wyłącz wyciszenie {g}", "przywróć dźwięk na {l}", "włącz z powrotem dźwięk na {l}", "cofnij wyciszenie {g}"], g=g, l=l), [("HassMediaPlayerUnmute", t(e), [e])], f"{e.spoken()}: dźwięk włączony."
def a_vacuum(h):
    e = pick(h, "vacuum"); x, n, g = e.ref(), e.ref("nom"), e.ref("gen"); r = R.random()
    if r < .4: return T(["włącz {x}", "uruchom {x}", "zacznij odkurzać", "odkurz mieszkanie", "niech {n} zacznie sprzątać", "puść {x}", "odkurz podłogi", "odkurz dom", "czy możesz uruchomić {x}?", "posprzątaj podłogi"], x=x, n=n), [("HassVacuumStart", h.target(e), [e])], "Zaczynam odkurzanie."
    if r < .75 or not h.has_areas: return T(["odeślij {x} do bazy", "niech {n} wróci do bazy", "niech {n} wraca do stacji dokującej", "wyślij {x} do stacji", "odstaw {x} do bazy", "zakończ odkurzanie i wróć do bazy", "{n} do bazy", "każ {d} wrócić do stacji"], x=x, n=n, d="odkurzaczowi" if e.head == "odkurzacz" else "robotowi"), [("HassVacuumReturnToBase", h.target(e), [e])], f"{cap(n)} wraca do bazy."
    a = R.choice([a for a in h.areas if a[0] not in OUTDOOR and any(r["area_name"] == a[0] for r in h.rows)] or [None])
    if not a: raise Skip
    return T(["odkurz {a}", "posprzątaj {a}", "odkurz {l}", "wyślij {x}, żeby odkurzył {a}", "niech {n} odkurzy {a}", "trzeba odkurzyć {a}", "poodkurzaj {l}"], a=a[3], l=a[1], x=x, n=n), [("HassVacuumCleanArea", {"area": a[0]}, [])], f"Odkurzam {a[3]}."
def a_todo(h):
    e = pick(h, "todo"); acc, nom = R.choice(e.items); g = e.noun["gen"]; r = R.random()
    if e.items is TASKS or r < .7:
        o = ["dodaj {i} do {g}", "dopisz {i} do {g}", "wpisz {i} do {g}", "dorzuć {i} do {g}", "proszę dodać {i} do {g}", "czy możesz dopisać {i} do {g}?"]
        if e.items is SHOP: o += ["trzeba kupić {i}, dopisz do {g}", "dodaj {i} do zakupów"]
        if e.items is TASKS and r > .7: return T(["usuń {i} z {g}", "wykreśl {i} z {g}", "skasuj {i} z {g}"], i=acc, g=g), [("HassListRemoveItem", {"item": nom, "name": e.name}, [e])], f"Usunięto z {g}: {nom}."
        return T(o, i=acc, g=g), [("HassListAddItem", {"item": nom, "name": e.name}, [e])], f"Dodano do {g}: {nom}."
    if r < .85: return T(["usuń {i} z {g}", "wykreśl {i} z {g}", "skasuj {i} z {g}", "wyrzuć {i} z {g}"], i=acc, g=g), [("HassListRemoveItem", {"item": nom, "name": e.name}, [e])], f"Usunięto z {g}: {nom}."
    return T(["odhacz {i} na liście" if e.items is SHOP else "odhacz {i} z {g}", "oznacz {i} jako zrobione na liście" if e.items is TASKS else "odznacz {i} z {g}", "zaznacz, że mam już {i} z {g}"], i=acc, g=g), [("HassListCompleteItem", {"item": nom, "name": e.name}, [e])], f"Odhaczone: {nom}."
def a_area(h):
    if not h.has_areas: raise Skip
    r = R.random()
    c = [a for a in h.areas if any(e.area is a for e in h.of("light"))]
    if r < .7:
        if not c: raise Skip
        a = R.choice(c); L = [e for e in h.of("light") if e.area is a]; loc = a[1]; args = {"area": a[0], "domain": ["light"]}
        generic = not any(e.head in ("światło", "oświetlenie") for e in L)
        x = R.choice(["wszystkie światła ", "światła "] + (["światło "] * 4 if generic else [])) + loc if len(L) > 1 or not generic else R.choice(["światło ", "światła "]) + loc
        if not generic and "wszystkie" not in x: x = "wszystkie " + x
        q = R.random()
        if q < .22:
            n = level(); return T(["ustaw {x} na {p}", "przyciemnij {x} do {p}" if n < 60 else "rozjaśnij {x} do {p}", "ustaw jasność na {p} {l}"], x=x, p=pct(n), l=loc), [("HassLightSet", {**args, "brightness": n}, L)], f"Światła {loc} ustawione na {n}%."
        if q < .3:
            adj, adv, css = R.choice(COLORS); return T(["ustaw {x} na {adv}", "zmień {x} na {adj}", "zaświeć {x} na {adv}"], x=x, adj=adj, adv=adv), [("HassLightSet", {**args, "color": css}, L)], f"Światła {loc}: kolor {adj}."
        if q < .65:
            u = say(L_ON, x) if R.random() < .85 or not generic else T(["ciemno jest {l}, zapal światło", "zrób jasno {l}", "poświeć {l}"], l=loc)
            return u, [("HassTurnOn", args, L)], f"Światła {loc} włączone."
        return say(L_OFF + ([("pogaś", "pogasić")] if "światła" in x else []), x), [("HassTurnOff", args, L)], f"Światła {loc} wyłączone."
    if r < .85:
        L = h.of("light")
        if len(L) < 2: raise Skip
        on = R.random() < .3; x = R.choice(["wszystkie światła", "wszystkie światła w domu", "światła w całym domu", "światło w całym domu", "wszystkie lampy w domu"])
        return say(L_ON if on else L_OFF + [("pogaś", "pogasić")], x), [("HassTurnOn" if on else "HassTurnOff", {"domain": ["light"]}, L)], f"Wszystkie światła {'włączone' if on else 'wyłączone'}."
    c = [a for a in h.areas if len([e for e in h.of("cover") if e.area is a]) > 1]
    if not c: raise Skip
    a = R.choice(c); L = [e for e in h.of("cover") if e.area is a]; kinds = {e.head[:3] for e in L}; k = kinds.pop()
    if kinds or k not in ("rol", "żal", "zas", "pli"): raise Skip
    pl = "wszystkie " + {"rol": "rolety", "żal": "żaluzje", "zas": "zasłony", "pli": "plisy"}[k] + " " + a[1]; on = R.random() < .5
    return say(C_OPEN[k] if on else C_CLOSE[k], pl), [("HassTurnOn" if on else "HassTurnOff", {"area": a[0], "domain": ["cover"]}, L)], f"{cap(pl)} {'otwarte' if on else 'zamknięte'}."
def dur():
    r = R.random()
    if r < .08: return "pół godziny", {"minutes": 30}, "pół godziny"
    if r < .14: return "półtorej godziny", {"hours": 1, "minutes": 30}, "półtorej godziny"
    if r < .2: return "godzinę", {"hours": 1}, "godzinę"
    if r < .28: h = R.randint(2, 5); s = f"{h} {plural(h, 'godzinę', 'godziny', 'godzin')}"; return s, {"hours": h}, s
    if r < .36: n = R.choice([10, 15, 20, 30, 45, 90]); s = f"{n} sekund"; return s, {"seconds": n}, s
    n = R.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30, 40, 45, 50])
    w = plural(n, "minutę", "minuty", "minut"); s = f"{n} {w}"
    sp = s if R.random() < .7 else ("minutę" if n == 1 else (words(n).replace("dwa", "dwie") if n % 10 == 2 and n != 12 else words(n)) + " " + w)
    return sp, {"minutes": n}, s
def a_timer(h):
    if not h.timers: raise Skip
    r = R.random(); d, args, nice = dur()
    if r < .45: return T(["ustaw minutnik na {d}", "nastaw minutnik na {d}", "ustaw timer na {d}", "włącz minutnik na {d}", "odliczaj {d}", "minutnik na {d}", "proszę ustawić minutnik na {d}", "odmierz {d}", "przypomnij mi za {d}"], d=d), [("HassStartTimer", args, [])], f"Minutnik ustawiony na {nice}."
    if r < .62:
        n = R.choice(TIMER_NAMES); nom = TIMER_NOM.get(n, n); return T(["ustaw minutnik na {n} na {d}", "nastaw timer na {n}, {d}", "minutnik na {n}: {d}", "ustaw {d} na {n}"], d=d, n=n), [("HassStartTimer", {**args, "name": nom}, [])], f"Minutnik „{nom}” ustawiony na {nice}."
    if r < .7: return T(["anuluj minutnik", "wyłącz minutnik", "skasuj timer", "anuluj timer", "usuń minutnik"]), [("HassCancelTimer", {}, [])], "Minutnik anulowany."
    if r < .75: return T(["anuluj minutnik na {d}", "skasuj minutnik na {d}", "wyłącz timer na {d}"], d=d), [("HassCancelTimer", {"start_" + k: v for k, v in args.items()}, [])], "Minutnik anulowany."
    if r < .79: return T(["anuluj wszystkie minutniki", "skasuj wszystkie timery", "wyłącz wszystkie minutniki"]), [("HassCancelAllTimers", {}, [])], "Wszystkie minutniki anulowane."
    if r < .84: return T(["wstrzymaj minutnik", "zatrzymaj na chwilę minutnik", "zapauzuj timer"]), [("HassPauseTimer", {}, [])], "Minutnik wstrzymany."
    if r < .89: return T(["wznów minutnik", "wznów timer", "kontynuuj odliczanie"]), [("HassUnpauseTimer", {}, [])], "Minutnik wznowiony."
    if r < .95: return T(["dodaj {d} do minutnika", "przedłuż minutnik o {d}", "wydłuż timer o {d}"], d=d), [("HassIncreaseTimer", args, [])], f"Minutnik przedłużony o {nice}."
    return T(["skróć minutnik o {d}", "odejmij {d} od minutnika", "skróć timer o {d}"], d=d), [("HassDecreaseTimer", args, [])], f"Minutnik skrócony o {nice}."

STATE_PL = {"on": ("włączon", 1), "off": ("wyłączon", 1), "open": ("otwart", 1), "closed": ("zamknięt", 1), "locked": ("zablokowan", 1), "unlocked": ("odblokowan", 1)}
def a_status(h):
    r = R.random()
    if h.facts and r < .4:
        d, w, a, v = R.choice(h.facts); l = a[1]
        if w == "temperatura": return T(["jaka jest temperatura {l}?", "ile jest stopni {l}?", "jaka temperatura {l}?", "ile stopni jest {l}?", "podaj temperaturę {l}"], l=l), [], f"{cap(l)} jest {v.removesuffix('.0').replace('.', ',')}°C."
        if w == "wilgotność": return T(["jaka jest wilgotność {l}?", "ile wynosi wilgotność {l}?", "podaj wilgotność {l}"], l=l), [], f"Wilgotność {l} wynosi {v}%."
        if w.startswith("poziom"): x = w[7:]; return T(["jaki jest {w} {l}?", "ile wynosi {w} {l}?", "sprawdź {w} {l}"] + (["jakie jest powietrze {l}?", "jaki jest smog {l}?"] if "PM" in w else []), w=w, l=l), [], f"{cap(w)} {l} wynosi {v}{UNITS[w]}."
        return T(["czy okno {l} jest otwarte?", "czy okno {l} jest zamknięte?", "sprawdź okno {l}"], l=l), [], f"Okno {l} jest {'otwarte' if v == 'on' else 'zamknięte'}."
    if r < .5:
        n = h.now
        if R.random() < .6: return T(["która jest godzina?", "która godzina?", "powiedz, która jest godzina", "ile czasu jest na zegarze?"]), [], f"Jest {n:%H:%M}."
        return T(["jaki mamy dzisiaj dzień?", "jaki dziś dzień?", "jaka jest dzisiaj data?", "którego dzisiaj mamy?"]), [], f"Dziś jest {DAYS_NOM[n.weekday()]}, {n.day} {MONTHS_GEN[n.month - 1]} {n.year}."
    e = pick(h, "light", "switch", "fan", "cover", "lock", "media_player", "climate", "vacuum"); g = e.noun["g"]; p = PART[g]; j = "są" if g == "p" else "jest"; n = e.ref("nom")
    if e.domain == "climate":
        t = e.attrs[0].split()[0]
        return T(["na ile jest {ust} {n}?", "jaką temperaturę ma ustawioną {n}?", "na ile stopni {j} {ust} {n}?"], n=n, j=j, ust="ustawion" + p), [], f"{e.spoken()} jest {'ustawion' + p} na {t}°C."
    if e.domain == "vacuum":
        s = {"docked": "jest w bazie", "cleaning": "sprząta", "returning": "wraca do bazy", "idle": "jest bezczynny", "paused": "jest wstrzymany"}[e.state]
        return T(["co robi {n}?", "czy {n} skończył?", "gdzie jest {n}?", "jaki jest stan {g}?"], n=n, g=e.ref("gen")), [], f"{cap(n)} {s}."
    if e.state == "unavailable": return T(["czy {n} {j} {ask}?", "sprawdź, czy {n} {j} {ask}"], n=n, j=j, ask="włączon" + p if e.domain not in ("cover", "lock") else "otwart" + p), [], f"{e.spoken()}: urządzenie jest niedostępne."
    if e.state not in STATE_PL: raise Skip
    stem = STATE_PL[e.state][0]; opts = {"cover": ["otwart", "zamknięt"], "lock": ["zablokowan", "odblokowan"]}.get(e.domain, ["włączon", "wyłączon"])
    br = next((x for x in e.attrs if x.endswith("%")), None)
    if e.domain == "light" and br and R.random() < .3: return T(["jaką jasność ma {n}?", "na ile procent {s} {n}?", "jaka jest jasność {g}?"], n=n, g=e.ref("gen"), s="świecą" if g == "p" else "świeci"), [], f"{e.spoken()}: jasność {br}."
    ask = R.choice(opts)
    return T(["czy {n} {j} {ask}?", "sprawdź, czy {n} {j} {ask}", "czy na pewno {n} {j} {ask}?", "powiedz mi, czy {n} {j} {ask}"], n=n, j=j, ask=ask + p), [], f"{e.spoken()} {j} {stem}{p}."
def a_missing(h):
    """The device is not in the list: say so instead of inventing a call."""
    dom, nouns = R.choice([("light", LIGHTS), ("cover", COVERS), ("fan", FANS), ("media_player", MEDIA), ("climate", CLIMATES), ("switch", [n for n, w in SWITCHES if w is None]), ("vacuum", VACUUMS), ("lock", LOCKS)])
    n = R.choice(nouns)
    if dom in ("vacuum", "lock"):
        if h.of(dom): raise Skip
        e = Ent(dom, n)
    else:
        a = R.choice(AREAS)
        if a[0] in OUTDOOR and dom in ("cover", "climate"): raise Skip
        mine = {x[0] for x in h.areas}
        if any(o.area is a and (o.domain == dom or o.head == n["nom"].split()[0]) for o in h.ents): raise Skip
        if any({a[0], m} <= c for m in mine for c in CONFLICTS if m != a[0]): raise Skip
        e = Ent(dom, n, a)
    v = {"light": L_ON + L_OFF, "cover": C_OPEN.get(e.head[:3], OPEN) + C_CLOSE.get(e.head[:3], CLOSE), "lock": [("zablokuj", "zablokować"), ("odblokuj", "odblokować")]}.get(dom, ON[:1] + OFF)
    u = say([R.choice(v)], e.ref())
    return u, [], R.choice(["Nie widzę takiego urządzenia: {n}.", "Nie mam na liście takiego urządzenia: {n}.", "Nie znajduję takiego urządzenia: {n}."]).format(n=e.noun["nom"] + (" " + e.area[1] if e.area else ""))
def a_ambiguous(h):
    if h.here: raise Skip          # the room line settles it
    c = [e for e in h.of("light", "cover", "media_player", "fan") if e.area and not e.mod and " " not in e.noun["nom"] and e.head not in ("światło", "oświetlenie")]
    g = {}
    for e in c: g.setdefault(e.noun["nom"], []).append(e)
    g = [v for v in g.values() if 1 < len(v) < 4 and len(v) == 1 + len(v[0].same)]
    if not g: raise Skip
    v = R.choice(g); e = v[0]
    verbs = {"light": L_ON + L_OFF, "cover": C_OPEN.get(e.head[:3], OPEN) + C_CLOSE.get(e.head[:3], CLOSE)}.get(e.domain, ON[:1] + OFF)
    locs = [x.area[1] for x in v]; verb = R.choice(verbs)
    h.pending = (v, "HassTurnOn" if verb in L_ON + ON + C_OPEN.get(e.head[:3], []) else "HassTurnOff")
    return say([verb], e.noun["acc"]), [], f"{cap(KTORY[e.noun['g']])} {e.noun['acc']}: {', '.join(locs[:-1])} czy {locs[-1]}?"
def a_which(h):
    """'zgaś światło' without a room: use the room of the voice device if the prompt names it, otherwise ask."""
    d = R.choice(["light", "light", "light", "cover"]); L = [e for e in h.of(d) if e.area and e.head not in (*GATE_HEADS, "markiza")]; areas = [a for a in h.areas if any(e.area is a for e in L)]
    if d == "light": x = R.choice(["światło", "światło", "światło", "światła"]); on = R.random() < .45; v = L_ON if on else L_OFF
    else:
        on = R.random() < .5; w = R.choice(["roletę", "rolety"]); L = [e for e in L if e.head[:3] == "rol"]; areas = [a for a in areas if any(e.area is a for e in L)]; x = w; v = (C_OPEN if on else C_CLOSE)["rol"]
    if len(areas) < 2 or any(n.lower() == x for e in h.ents for n in [e.name] + e.aliases): raise Skip
    def do(a):
        M = [e for e in L if e.area is a]; what = "Światła" if d == "light" else "Rolety"
        ans = f"{what} {a[1]} {('włączone' if on else 'wyłączone') if d == 'light' else 'otwarte' if on else 'zamknięte'}."
        if h.has_areas and len([e for e in h.of(d) if e.area is a]) == len(M): return [("HassTurnOn" if on else "HassTurnOff", {"area": a[0], "domain": [d]}, M)], ans
        if len(M) != 1: raise Skip
        M[0].say_area = True; M[0].said = x + " " + a[1]
        return [("HassTurnOn" if on else "HassTurnOff", h.target(M[0]), M)], ans
    u = say(v, x); h.answer = None
    if h.here:
        if h.here not in areas: raise Skip
        c, ans = do(h.here); return u, c, ans
    h.answer = (R.choice(areas), do); names = [a[1] for a in areas]
    return u, [], f"W którym pokoju: {', '.join(names[:-1])} czy {names[-1]}?" if len(names) < 5 else "W którym pokoju?"
def a_scene(h):
    c = h.of("scene")
    if not c: raise Skip
    e = R.choice(c)
    return T(["włącz scenę {w}", "uruchom scenę {w}", "aktywuj scenę {w}", "ustaw scenę {w}", "odpal scenę {w}", "scena {w}", "czy możesz włączyć scenę {w}?", "proszę uruchomić scenę {w}", "przełącz na scenę {w}"], w=e.word), \
        [("HassTurnOn", h.target(e), [e])], f"Scena {e.word} włączona."
def a_delay(h):
    """'zgaś lampę w salonie za 10 minut' -> intent__schedule_command with a standalone command."""
    if "schedule_command" not in h.names: raise Skip
    q = R.random(); wrap = globals()["WRAP"]
    if q < .75:
        e = pick(h, "light", "light", "switch", "fan", "cover", "media_player", "climate"); e.say_area = bool(e.area) and not (e.unique and R.random() < .3)
        k = e.head[:3]; v = {"light": L_ON + L_OFF * 2, "cover": C_OPEN.get(k, OPEN) + C_CLOSE.get(k, CLOSE)}.get(e.domain, ON[:1] + OFF * 2)
        i, f = R.choice(v); x = e.ref()
    else:
        i, f = R.choice(L_OFF + L_ON[:1]); a = R.choice(h.areas)
        if not any(o.area is a for o in h.of("light")): raise Skip
        x = R.choice(["wszystkie światła " + a[1], "wszystkie światła w domu"])
    d, args, nice = dur()
    u = T(["{i} {x} za {d}", "za {d} {i} {x}", "{i} za {d} {x}", "czy możesz {f} {x} za {d}?", "proszę za {d} {f} {x}", "chcę {f} {x} za {d}", "za {d} trzeba {f} {x}"], i=i, f=f, x=x, d=d)
    return u, [("schedule_command", {"command": cap(f"{i} {x}"), **args}, [])], f"Dobrze, zrobię to za {nice}."
def a_negated(h):
    """'nie gaś światła' must not trigger anything. Half of these are about locks, gates and garage doors."""
    risky = [e for e in h.of("lock", "cover") if e.domain == "lock" or e.head in GATE_HEADS]
    e = pick(h, "lock", "cover", cond=lambda e: e in risky) if risky and R.random() < .6 else pick(h, "light", "switch", "cover", "lock", "media_player"); g = e.ref("gen")
    v = {"light": ["nie zapalaj", "nie gaś", "nie włączaj", "nie wyłączaj"], "cover": ["nie otwieraj", "nie zamykaj"], "lock": ["nie odblokowuj", "nie otwieraj", "nie zamykaj", "nie blokuj"]}.get(e.domain, ["nie włączaj", "nie wyłączaj"])
    o = ["{v} {g}", "{v} na razie {g}", "tylko {v} {g}", "proszę, {v} {g}", "{v} teraz {g}", "{v} jeszcze {g}", "nie ruszaj {g}"]
    if e.domain in ("cover", "lock"): o += ["zostaw {x} {adj}", "niech {n} {z} {nadj}"]
    q = "otwart" if e.state in ("open", "unlocked", "opening") else "zamknięt"
    return T(o, v=R.choice(v), g=g, x=e.ref(), n=e.ref("nom"), adj=q + {"f": "ą"}.get(e.noun["g"], PART[e.noun["g"]]), nadj=q + PART[e.noun["g"]], z="zostaną" if e.noun["g"] == "p" else "zostanie"), [], R.choice(["Dobrze, nic nie zmieniam.", "W porządku, zostawiam bez zmian."])
def a_unsupported(h):
    if not h.timers and R.random() < .4:
        return T(["ustaw minutnik na {d}", "nastaw minutnik na {d}", "ustaw timer na {d}", "minutnik na {d}"], d=dur()[0]), [], "Nie mogę ustawić minutnika na tym urządzeniu."
    if h.of("media_player") and R.random() < .35:
        e = pick(h, "media_player"); l = e.ref("loc"); app = R.choice(["youtube", "netflixie", "spotify", "hbo"]); song = R.choice(SONGS)
        return T(["włącz coś na {a} na {l}", "puść {s} na {l}", "włącz {s} na {a}", "puść jakąś muzykę na {l}", "odpal {a} na {l}", "znajdź {s} na {a}"], a=app, l=l, s=song), [], "Nie mogę wybierać filmów ani muzyki, mogę tylko sterować odtwarzaczem."
    if h.of("climate") and R.random() < .6:
        e = pick(h, "climate"); return T(["przełącz {x} w tryb eko", "ustaw {x} na tryb chłodzenia", "zmień tryb {g} na automatyczny", "ustaw {x} w tryb nocny"], x=e.ref(), g=e.ref("gen")), [], "Nie mogę zmienić trybu, mogę tylko ustawić temperaturę albo włączyć i wyłączyć urządzenie."
    e = pick(h, "light", "switch", "cover")
    return T(["zmień nazwę {g}", "usuń {x} z systemu", "ile prądu zużywa {n}?", "kiedy ostatnio działało urządzenie {n}?"], g=e.ref("gen"), x=e.ref(), n=e.ref("nom")), [], "Nie mam do tego dostępu, mogę tylko sterować urządzeniami z listy."
CHAT = [(["dziękuję", "dzięki", "super, dzięki"], "Nie ma za co."), (["kim jesteś?", "jak masz na imię?"], "Jestem Al, asystent sterujący tym domem."), (["cześć", "dzień dobry", "hej"], "Cześć, w czym mogę pomóc?"),
        (["co potrafisz?", "w czym możesz mi pomóc?"], "Steruję urządzeniami w domu: światłami, roletami, ogrzewaniem i innymi z listy."),
        (["zamów pizzę", "zadzwoń do mamy", "kup bilety do kina", "wyślij maila do szefa", "jaki jest kurs euro?", "kto wygrał wczoraj mecz?", "zarezerwuj stolik na wieczór", "napisz wiersz o kocie"], "Nie mogę tego zrobić, obsługuję tylko urządzenia w domu.")]
def a_chat(h): q, a = R.choice(CHAT); return Pool.pick(q), [], a

ACTIONS = [(a_light, 15), (a_onoff, 12), (a_bright, 9), (a_color, 8), (a_cover, 8), (a_coverpos, 5), (a_lock, 7), (a_door, 6), (a_fan, 4), (a_climate, 8), (a_media, 12),
           (a_vacuum, 8), (a_todo, 7), (a_area, 13), (a_timer, 16), (a_status, 11), (a_missing, 7), (a_ambiguous, 2), (a_which, 7), (a_chat, 2),
           (a_scene, 6), (a_delay, 6), (a_negated, 6), (a_unsupported, 3)]
SIMPLE = [(a_light, 5), (a_onoff, 4), (a_cover, 4), (a_lock, 2), (a_climate, 2), (a_bright, 2), (a_area, 2)]
PRON = {"m": "go", "f": "ją", "n": "je", "p": "je"}

NO_NOISE = re.compile(r"\d|%|^(w|wy)łą|^od|^za|" + "|".join(ONES[1:] + TENS[2:] + ["sto", "stu", "pół", "procent"] + [c[0][:5] for c in COLORS]), re.I)
def noise(u):
    """One speech-to-text or typing slip in a word that carries no number, colour or on/off meaning."""
    w = u.split(" "); c = [i for i, x in enumerate(w) if len(x) > 4 and x.isalpha() and not NO_NOISE.search(x)]
    if not c: return u
    i = R.choice(c); x = w[i]; k = R.randint(1, len(x) - 2)
    w[i] = R.choice([x[:k] + x[k + 1:], x[:k] + x[k + 1] + x[k] + x[k + 2:], x[:k] + x[k] + x[k:], x.replace("ó", "u").replace("rz", "ż").replace("ę", "e")])
    return " ".join(w)
def surface(u):
    """Mix speech-to-text and typed styles."""
    u = re.sub(r"\s+", " ", u).strip(); r = R.random()
    if r < .45: u = cap(u); u += "" if u[-1] in "?.!" else "."
    elif r < .85: u = re.sub(r"[?!]$", "", u).lower() if R.random() < .7 else u.lower()
    if R.random() < .05: u = noise(u)
    if R.random() < .05: u = u.replace("ł", "l").replace("Ł", "L"); u = unicodedata.normalize("NFKD", u).encode("ascii", "ignore").decode()
    return u
def front(u, h):
    """'zapal lampę w kuchni' -> 'w kuchni zapal lampę'"""
    if re.match(r"(czy|hej|możesz|dasz|w |na |za |niech|weź|tylko|proszę, )", u) or u.endswith("?") or " na " in u and " w " in u: return u
    for a in h.areas:
        if u.count(" " + a[1]) == 1 and u.endswith(" " + a[1]): return a[1] + " " + u[:-len(a[1]) - 1]
    return u

def multi(h):
    k = 2 if R.random() < .85 else 3; parts = []
    for _ in range(k):
        p = R.choices(*zip(*SIMPLE))[0](h); parts.append((re.sub(r"[?!.]$", "", p[0]), p[1], p[2]))
    ids = [id(e) for p in parts for c in p[1] for e in c[2]]
    if len(ids) != len(set(ids)) or any(re.match(r"(hej|czy|możesz|dasz|weź|spróbuj|ciemno)", p[0]) for p in parts[1:]): raise Skip
    u = parts[0][0] + R.choice([" i ", " i ", ", a potem ", " oraz ", ", "]) + " i ".join(p[0] for p in parts[1:])
    return u, [c for p in parts for c in p[1]], " ".join(p[2] for p in parts)

def conversation(h):
    """Two user turns: an answered question, a follow-up on the same device, or an unrelated new command."""
    r = R.random()
    if r < .2:
        first = a_which(h)
        if not h.answer: raise Skip
        a, do = h.answer; c, ans = do(a)
        return "clarify", [first, (T(["{l}", "{l}", "{n}", "{l} poproszę", "no {l}", "chodzi o {x}"], l=a[1], n=a[0].lower(), x=a[3]), c, ans)]
    if r < .3:
        first = a_door(h)
        if not h.door: raise Skip
        D, opening = h.door; e = R.choice(D); x = e.noun["acc"]; short = " ".join(w for w in x.split() if w not in ("drzwi", "bramę"))
        c, ans = door(h, e, opening); return "clarify", [first, (T(["{s}", "{x}", "{s} poproszę", "chodzi o {x}", "te {s}" if e.noun["g"] == "p" else "tę {s}"], s=short, x=x), c, ans)]
    if r < .4:
        first = a_ambiguous(h); v, tool = h.pending; e = R.choice(v); e.say_area = True; loc = e.area[1]
        ten = {"m": "ten", "f": "ta", "n": "to", "p": "te"}[e.noun["g"]]; u = T(["{l}", "{l}", "{t} {l}", "{l} poproszę", "chodzi o {x}", "{x}"], l=loc, t=ten, x=e.ref())
        stem = ("otwart" if tool == "HassTurnOn" else "zamknięt") if e.domain == "cover" else ("włączon" if tool == "HassTurnOn" else "wyłączon")
        return "clarify", [first, (u, [(tool, h.target(e), [e])], done(e, stem))]
    if r < .7:
        first = R.choice([a_light, a_onoff, a_cover, a_bright, a_color])(h); (t, args, L) = first[1][0]; e = L[0]; p = PRON[e.noun["g"]]
        if e.domain == "light" and (t == "HassLightSet" or R.random() < .35) and t != "HassTurnOff":
            n = level(); return "followup", [first, (T(["a teraz na {p}", "ustaw {z} na {p}", "zmień na {p}", "jednak na {p}", "daj {z} na {p}"], p=pct(n), z=p), [("HassLightSet", h.target(e, brightness=n), [e])], done(e, "ustawion", f" na {n}%"))]
        on = t != "HassTurnOn"
        if t == "HassLightSet": on = False
        v = (("otwórz", "otwart") if on else ("zamknij", "zamknięt")) if e.domain == "cover" else (("włącz", "włączon") if on else ("wyłącz", "wyłączon"))
        return "followup", [first, (T(["a teraz {v}", "{v} {z}", "jednak {v}", "jednak {z} {v}", "{v} {z} z powrotem", "dobra, {v} {z}"], v=v[0], z=p), [("HassTurnOn" if on else "HassTurnOff", h.target(e), [e])], done(e, v[1]))]
    pool = R.choices(*zip(*[x for x in ACTIONS if x[0] not in (a_ambiguous, a_which, a_door)]), k=2); return "newtopic", [pool[0](h), pool[1](h)]

ERRORS = [("HomeAssistantError", "Failed to perform the action {t}: device did not respond"), ("TimeoutError", ""), ("MatchFailedError", "<MatchFailedError result=MatchTargetsResult(is_match=False)>"),
          ("HomeAssistantError", "Entity is not available"), ("ServiceValidationError", "The device is offline")]
FAILED = ["Nie udało się wykonać tego polecenia.", "Coś poszło nie tak, polecenie nie zostało wykonane.", "Nie udało się. Spróbuj ponownie za chwilę."]
def fg(v):
    """FunctionGemma's own value syntax, identical to format_argument in the chat template."""
    if isinstance(v, str): return f"<escape>{v}<escape>"
    if isinstance(v, bool): return str(v).lower()
    if isinstance(v, dict): return "{" + ",".join(f"{k}:{fg(v[k])}" for k in v) + "}"
    if isinstance(v, list): return "[" + ",".join(map(fg, v)) + "]"
    return str(v)
def result_messages(h, calls, fail):
    """One tool message per call, in the two layouts home-llm produces.

    HTTP servers get a JSON string (content). The built-in llama.cpp backend passes a mapping, which Axolotl would
    silently drop, so its rendered form travels in "raw" and the training template prints it as is."""
    raw = R.random() < .5; out = []
    for n, a, L in calls:
        if fail:
            err, text = fail; res = {"error": err, **({"error_text": text.format(t=n)} if text else {})}
        elif n == "schedule_command": res = {"success": True}
        else: res = {"speech": {}, "response_type": "action_done", "data": {"success": ([{"name": a["area"], "type": "area", "id": slug(a["area"])}] if "area" in a and L else []) + [{"name": e.name, "type": "entity", "id": e.eid} for e in L], "failed": []}}
        m = {"role": "tool", "train_on_turn": False, "name": h.names[n], "content": json.dumps(res, ensure_ascii=False, separators=(",", ":"))}
        if raw: m["raw"] = f"response:{h.names[n]}{{{fg({'result': res})[1:-1]}}}"
        out.append(m)
    return out

def example():
    while True:
        h = House()
        if len(h.rows) < 3 or len(h.rows) > 100: continue
        tools = h.tools(); Pool.used_unseen = False; fail = None
        try:
            q = R.random()
            if q < .10: kind = "multi"; turns = [multi(h)]
            elif q < .20: kind, turns = conversation(h)
            else:
                f = R.choices(*zip(*ACTIONS))[0]; kind = f.__name__[2:]; t = f(h)
                if R.random() < .1: t = (front(t[0], h),) + t[1:]
                if t[1] and R.random() < .06:
                    fail = R.choice(ERRORS); kind = "error"; t = (t[0], t[1], R.choice(FAILED))
                turns = [t]
            turns = [(u, h.rename(u, c), a) for u, c, a in turns]
        except Skip: continue
        if Pool.mode == "unseen" and not Pool.used_unseen: continue
        break
    msgs = [{"role": "system", "content": h.prompt(), "train_on_turn": False}]
    for u, calls, ans in turns:
        msgs.append({"role": "user", "content": surface(u), "train_on_turn": False})
        if calls:
            msgs.append({"role": "assistant", "content": "", "train_on_turn": True, "tool_calls": [{"function": {"name": h.names[n], "arguments": json.dumps(a, ensure_ascii=False)}} for n, a, _ in calls]})
            msgs += result_messages(h, calls, fail)
        msgs.append({"role": "assistant", "content": ans, "train_on_turn": True})
    return {"messages": msgs, "tools": json.dumps(tools, ensure_ascii=False)}, {"kind": kind, "expected": sorted({e.eid for t in turns for c in t[1] for e in c[2]}), "devices": [[r["entity_id"], r["name"], r["area_name"], r["state"]] for r in h.rows]}

def main(prefix="pl", train=24000, test=1000):
    p = argparse.ArgumentParser(); p.add_argument("--train", type=int, default=train); p.add_argument("--test", type=int, default=test); p.add_argument("--seed", type=int, default=42); p.add_argument("--out", default="out")
    a = p.parse_args(); os.makedirs(a.out, exist_ok=True); seen = set()
    for name, n, mode, seed in (("train", a.train, "train", a.seed), ("val", 300, "train", a.seed + 4), ("test_seen", a.test, "train", a.seed + 1), ("test_unseen", a.test, "unseen", a.seed + 2), ("test_newwords", a.test, "train", a.seed + 3)):
        R.seed(seed); Pool.mode = mode; k = 0
        if name == "test_newwords":      # rooms and devices that never occur in training; must stay last
            for key, v in NEW.items(): globals()[key] = v
        with open(f"{a.out}/{prefix}_{name}.jsonl", "w", encoding="utf8") as f, open(f"{a.out}/{prefix}_{name}.meta.jsonl", "w", encoding="utf8") as m:
            while k < n:
                ex, meta = example(); key = hashlib.md5("|".join(x["content"] for x in ex["messages"] if x["role"] in ("system", "user")).encode()).digest()
                if key in seen: continue
                seen.add(key); k += 1
                f.write(json.dumps(ex, ensure_ascii=False) + "\n"); m.write(json.dumps(meta, ensure_ascii=False) + "\n")
        print(f"{prefix}_{name}.jsonl: {n}")
if __name__ == "__main__": main()
