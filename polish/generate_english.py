#!/usr/bin/env python3
"""English counterpart of generate_polish.py: same houses, tools, message format and behaviours.

    python3 generate_english.py --train 6000 --test 500 --out out

Use --train to choose how much English goes next to the 24,000 Polish examples (6000 = 20%).
"""
import re
from jinja2 import Environment
import generate_polish as g
from generate_polish import Pool, R, Skip, cap, level

def N(s, num="s"): return dict(nom=s, gen=s, acc=s, loc=s, g=num)      # s = singular, p = plural
A = lambda name, prep="in", the=True: (name, f"{prep} {'the ' if the else ''}{name.lower() if the else name}", name.lower() if the else name, f"{'the ' if the else ''}{name.lower() if the else name}")
g.AREAS = [A(x) for x in ["Living room", "Kitchen", "Bedroom", "Bathroom", "Hallway", "Office", "Study", "Garage", "Basement", "Attic", "Garden", "Dining room", "Kids' room", "Guest room",
           "Laundry room", "Pantry", "Workshop", "Gym", "Lounge", "Master bedroom", "Nursery", "Utility room"]] + [A("Terrace", "on"), A("Balcony", "on"), A("Driveway", "on"), A("Landing", "on"), A("Emma's room", "in", False), A("Jack's room", "in", False)]
Pool.extra = {"make {x} {c}", "check if {x} {j} {o}", "what temperature is {x} set to?", "put {i} on {l}", "take {i} off {l}", "activate the {w} scene", "{c} for now", "put {x} on {t}", "change the temperature {l} to {t}",
              "in {d}, {c}", "secure {x}", "great, thanks", "send {x} back to its dock"}
g.OUTDOOR = {"Terrace", "Balcony", "Garden", "Driveway"}
g.CONFLICTS = [{"Bedroom", "Master bedroom"}, {"Living room", "Lounge"}, {"Office", "Study"}, {"Laundry room", "Utility room"}, {"Kids' room", "Emma's room"}, {"Kids' room", "Jack's room"}, {"Hallway", "Landing"}]
g.LIGHTS = [N("light"), N("ceiling light"), N("lamp"), N("floor lamp"), N("table lamp"), N("bedside lamp"), N("chandelier"), N("wall light"), N("LED strip"), N("spotlights", "p"), N("pendant light"), N("fairy lights", "p"), N("night light")]
g.LIGHT_MODS = ["above the table", "above the counter", "by the bed", "on the desk", "under the cabinets", "behind the TV", "above the mirror", "by the sofa", "by the window", "in the corner", "on the dresser", "by the door"]
g.COVERS = [N("blind"), N("blinds", "p"), N("curtains", "p"), N("shutters", "p"), N("roller shade")]
g.COVER_MODS = ["on the left", "on the right", "by the balcony", "above the sink"]
g.SWITCHES = [(N(n), w) for n, w in [("plug", None), ("power strip", None), ("coffee machine", {"Kitchen", "Dining room", "Office"}), ("kettle", {"Kitchen"}), ("dishwasher", {"Kitchen"}), ("washing machine", {"Bathroom", "Laundry room", "Utility room", "Basement"}),
              ("dryer", {"Bathroom", "Laundry room", "Utility room"}), ("water heater", {"Basement", "Utility room", "Garage"}), ("pump", {"Garden", "Basement", "Garage"}), ("humidifier", {"Bedroom", "Living room", "Nursery"}), ("air purifier", {"Bedroom", "Living room", "Office"}),
              ("charger", {"Garage", "Driveway", "Office"}), ("Christmas tree", {"Living room", "Lounge"}), ("sprinkler", {"Garden"}), ("fountain", {"Garden", "Terrace"}), ("printer", {"Office", "Study"}), ("towel rail", {"Bathroom"})]]
g.FANS = [N("fan"), N("ceiling fan"), N("ventilator")]
g.CLIMATES = [N("thermostat"), N("air conditioner"), N("AC"), N("radiator"), N("heating"), N("underfloor heating")]
g.MEDIA = [N("TV"), N("speaker"), N("soundbar"), N("radio"), N("stereo"), N("projector")]
g.LOCKS = [N("front door"), N("back door"), N("patio door"), N("side gate"), N("garage side door"), N("basement door")]
g.VACUUMS = [N("vacuum"), N("robot vacuum")]
g.BRANDS = {"TV": ["Samsung TV", "LG TV", "Television"], "speaker": ["Sonos", "Echo Dot", "Google speaker"], "LED strip": ["WLED strip", "LEDs"], "plug": ["Smart plug", "Shelly plug", "Socket"], "thermostat": ["Tado", "Nest"], "vacuum": ["Roborock S7", "Roomba"], "robot vacuum": ["Roborock", "Dreame"], "lamp": ["Hue lamp"], "AC": ["Daikin"]}
SCENES = ["movie", "good night", "dinner", "good morning", "party", "relax", "reading", "leaving home"]
LISTS = [(["Shopping list", "Shopping", "Groceries"], "shopping list", ["milk", "bread", "butter", "eggs", "coffee", "tea", "flour", "sugar", "toilet paper", "tomatoes", "onions", "cheese", "ham", "dish soap", "cat food", "potatoes", "olive oil", "pasta", "rice", "bananas", "batteries", "bin bags"]),
         (["To-do", "To-do list", "Tasks"], "to-do list", ["wash the windows", "call mum", "pay the electricity bill", "pick up the parcel", "book the dentist", "water the plants", "take out the rubbish", "fix the tap", "mow the lawn"]),
         (["Packing list", "Packing"], "packing list", ["toothbrush", "charger", "passport", "jacket", "towel", "sunscreen", "running shoes"])]
g.COLORS = COLORS = [(c, c, k) for c, k in [("red", "red"), ("green", "green"), ("blue", "blue"), ("yellow", "yellow"), ("orange", "orange"), ("purple", "purple"), ("pink", "pink"), ("white", "white"), ("turquoise", "turquoise"), ("navy", "navy"), ("lime", "lime"), ("sky blue", "skyblue")]]
WHITES = [("warm white", 2700), ("neutral white", 4000), ("cool white", 6500), ("cold white", 6500)]
g.NEW = dict(AREAS=[A(x) for x in ["Conservatory", "Sauna", "Greenhouse", "Music room", "Mudroom", "Library"]] + [A("Veranda", "on"), A("Mezzanine", "on"), A("Olivia's room", "in", False)],
             LIGHTS=[N("lantern"), N("neon sign"), N("floodlight"), N("sconce"), N("uplighter")], COVERS=[N("awning"), N("drapes", "p"), N("skylight")],
             SWITCHES=[(N(x), None) for x in ["aquarium", "lawnmower", "toaster", "server", "incubator", "kiln"]], FANS=[N("extractor"), N("blower")], CLIMATES=[N("boiler"), N("fireplace"), N("heat pump")],
             MEDIA=[N("amplifier"), N("turntable"), N("monitor")], LOCKS=[N("safe"), N("padlock"), N("shed door")])
g.PERSONA = "You are 'Al', a helpful AI Assistant that controls the devices in a house. Complete the following task as instructed with the information provided only."
g.PROMPT = Environment().from_string("""{{ persona }}
Devices:
{%- for device in devices | selectattr('area_id', 'none') %}
{{ device.entity_id }} '{{ device.name }}' = {{ device.state }}{{ ([""] + device.attributes) | join(";") }}
{%- endfor %}
{%- for area in devices | rejectattr('area_id', 'none') | groupby('area_name') %}
## Area: {{ area.grouper }}
{%- for device in area.list %}
{{ device.entity_id }} '{{ device.name }}' = {{ device.state }};{{ device.attributes | join(";") }}
{%- endfor %}
{%- endfor %}
{%- if room %}
{{ room }}
{%- endif %}
{{ date }}
User instruction:""")
g.SONGS = ["Bohemian Rhapsody", "Morning podcast", "Jazz FM", "Bluey", "The News", "Chopin: Nocturnes"]
g.FAILED = ["That didn't work, nothing was changed.", "Something went wrong and the command wasn't carried out.", "That failed. Please try again in a moment."]

class Ent(g.Ent):
    def __init__(s, *a): super().__init__(*a); s.head = s.noun["nom"].split()[-1]
    @property
    def pl(s): return s.noun["g"] == "p"
    def ref(s, case="acc", area=None):
        n = s.noun["nom"] + (" " + s.mod if s.mod else ""); use = s.say_area if area is None else area
        if not (s.area and use): return "the " + n
        if "'s " in s.area[2]: return f"{s.area[2]} {n}" if R.random() < .5 else f"the {n} {s.area[1]}"
        return f"the {s.area[2]} {n}" if R.random() < .55 else f"the {n} {s.area[1]}"
    def spoken(s): return "The " + s.noun["nom"] + (" " + s.mod if s.mod else "") + (" " + s.area[1] if s.area and s.say_area else "")
g.Ent = Ent
def friendly(e, in_area):
    n = e.noun["nom"] + (" " + e.mod if e.mod else ""); c = cap(n)
    if e.domain == "lock": return R.choice([c, c, c + " lock", "Lock - " + n])
    if e.noun["nom"] in g.BRANDS and not e.mod and R.random() < .35: n = c = R.choice(g.BRANDS[e.noun["nom"]])
    if e.area is None: return c
    a = e.area[0]; q = R.random()
    if q < .15 and e.mod and in_area and e.only_mod: return cap(e.mod)
    if q < .06 and e.domain == "light" and e.only_light: return a
    if q < .10: return f"{R.choice(['Shelly', 'Hue', 'Tuya', 'Aqara', 'Zigbee'])} {a.lower()} {n}"
    if q < .13 and not in_area: return g.slug(f"{a} {n}")
    return R.choice([f"{a} {n}", f"{a} {n}", f"{a} {c}", f"{a} - {c}", f"{c} - {a}", f"{c} ({a.lower()})", f"{c} {e.area[1]}"] + ([c] * 5 if in_area else []))
g.friendly = friendly
def alias_forms(e):
    n = e.noun["nom"] + (" " + e.mod if e.mod else ""); f = [n]
    if e.area: f += [f"{e.area[2]} {n}", f"{e.area[2]} {n}", f"{n} {e.area[1]}"]
    return sorted({x for x in f if x.lower() != e.name.lower()})
g.alias_forms = alias_forms; g.EN_NOUNS = {}; g.GENERIC = {"light", "lights", "lamp", "blind", "blinds"}; g.UNITS = {"temperature": " °C", "humidity": " %"}

class House(g.House):
    def build(s):
        while True:
            areas = R.sample(g.AREAS, R.randint(2, 8)); names = {a[0] for a in areas}
            if not any(len(c & names) > 1 for c in g.CONFLICTS): break
        s.areas, s.has_areas, s.ents, s.facts, s.lists = areas, R.random() < .8, [], [], []
        add = lambda d, n, a=None, m=None: s.ents.append(Ent(d, n, a, m))
        for a in areas:
            out = a[0] in g.OUTDOOR; heads = set()
            for n in R.sample(g.LIGHTS, R.choice([0, 1, 1, 2, 2, 3])):
                h = n["nom"].split()[-1][:5]
                if h in heads: continue
                heads.add(h)
                if n["nom"] in ("light", "lamp") and not out and R.random() < .35:
                    for m in R.sample(g.LIGHT_MODS, R.choice([1, 2])): add("light", n, a, m)
                else: add("light", n, a)
            if a[0] == "Garage" and R.random() < .8: add("cover", N("garage door"), a)
            elif a[0] == "Driveway" and R.random() < .8: add("cover", N("gate"), a)
            elif not out and R.random() < .5:
                n = R.choice(g.COVERS)
                if n["g"] == "s" and R.random() < .4:
                    for m in R.sample(g.COVER_MODS, 2): add("cover", n, a, m)
                else: add("cover", n, a)
            ok = [n for n, where in g.SWITCHES if where is None or a[0] in where]
            for n in R.sample(ok, min(len(ok), R.choice([0, 0, 1, 1, 2]))): add("switch", n, a)
            if R.random() < .25: add("fan", R.choice(g.FANS), a)
            if not out and R.random() < .4: add("climate", R.choice(g.CLIMATES), a)
            if R.random() < .35:
                for n in R.sample(g.MEDIA, R.choice([1, 1, 2])): add("media_player", n, a)
            if R.random() < .3: s.facts.append(("sensor", "temperature", a, f"{R.randint(150, 270) / 10}"))
            if R.random() < .15: s.facts.append(("sensor", "humidity", a, str(R.randint(30, 75))))
            if not out and R.random() < .2: s.facts.append(("binary_sensor", "window", a, R.choice(["on", "off"])))
        for n in R.sample(g.LOCKS, R.choice([0, 1, 1, 2])): add("lock", n)
        if R.random() < .5: add("vacuum", R.choice(g.VACUUMS))
        for names, sp, items in R.sample(LISTS, R.choice([0, 1, 1, 2])): add("todo", N(sp)); s.ents[-1].items = items; s.ents[-1].name = R.choice(names)
        if R.random() < .3:
            for w in R.sample(SCENES, R.randint(1, 3)): add("scene", N(w + " scene")); s.ents[-1].word = w; s.ents[-1].name = R.choice([cap(w), "Scene " + w, cap(w) + " scene"])
    def prompt(s):
        n = s.now; return g.PROMPT.render(persona=g.PERSONA, devices=s.rows, room=s.room_line(), date=f"The current time and date is {n:%I:%M %p on %A %B %d, %Y}")
g.House = House

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def words(n): return ONES[n] if n < 20 else "a hundred" if n == 100 else TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])
def pct(n): r = R.random(); return f"{n} percent" if r < .45 else f"{n}%" if r < .8 else f"{words(n)} percent"
def T(options, **k): return Pool.pick(options).format(**k)
WRAP = ["{v}", "{v}", "{v}", "{v}", "please {v}", "{v} please", "can you {v}?", "could you {v}?", "would you {v}?", "hey, {v}", "I'd like you to {v}", "I want you to {v}", "go ahead and {v}", "{v} for me", "could you please {v}?", "{v} now"]
def say(verbs, x):
    v, w = Pool.pick([(v, w) for v in verbs for w in dict.fromkeys(WRAP)] + [(v, "{v}") for v in verbs] * 5); return w.format(v=v.format(x=x))
ON = ["turn on {x}", "turn {x} on", "switch on {x}", "switch {x} on"]; OFF = ["turn off {x}", "turn {x} off", "switch off {x}", "switch {x} off"]
OPEN, CLOSE = ["open {x}", "open up {x}", "raise {x}"], ["close {x}", "shut {x}", "lower {x}"]
def ov(e, on): return ([v for v in OPEN if e.head not in ("curtains", "drapes") or "raise" not in v] if on else [v for v in CLOSE if e.head not in ("curtains", "drapes") or "lower" not in v]) if e.domain == "cover" else (ON if on else OFF)
def pick(h, *d):
    e = R.choice(h.of(*d) or [None])
    if e is None: raise Skip
    e.say_area = bool(e.area) and not (e.unique and R.random() < .45)
    if e.head in ("light", "lights", "spotlights") and e.area and len(h.of("light")) > 1: e.say_area = True
    return e
def done(e, w): return f"{e.spoken()} {'are' if e.pl else 'is'} {w}."
def act(h, e, on):
    return say(ov(e, on), e.ref()), [("HassTurnOn" if on else "HassTurnOff", h.target(e), [e])], done(e, ("now open" if on else "now closed") if e.domain == "cover" else ("now on" if on else "now off"))
def a_light(h): return act(h, pick(h, "light"), R.random() < .5)
def a_onoff(h): return act(h, pick(h, "switch", "fan", "climate", "media_player"), R.random() < .5)
def a_cover(h): return act(h, pick(h, "cover"), R.random() < .5)
def a_bright(h):
    e = pick(h, "light"); n = level(); x = e.ref(); p = pct(n)
    if R.random() < .1: n, p = R.choice([(50, "half brightness"), (100, "full brightness"), (100, "maximum")])
    u = T(["set {x} to {p}", "set the brightness of {x} to {p}", "change {x} to {p}", "put {x} at {p}", "I want {x} at {p}", "can you set {x} to {p}?", "please set {x} to {p}", "{x} to {p}"] + (["dim {x} to {p}", "turn {x} down to {p}"] if n < 60 else ["brighten {x} to {p}", "turn {x} up to {p}"]), x=x, p=p)
    return u, [("HassLightSet", h.target(e, brightness=n), [e])], done(e, f"set to {n}%")
def a_color(h):
    e = pick(h, "light"); x = e.ref()
    if R.random() < .25:
        c, k = R.choice(WHITES); return T(["set {x} to {c}", "make {x} {c}", "change {x} to {c}", "switch {x} to {c}"], x=x, c=c), [("HassLightSet", h.target(e, temperature=k), [e])], done(e, f"set to {c}")
    c, _, css = R.choice(COLORS); args = {"color": css}; tail = extra = ""
    if R.random() < .2: n = level(); args["brightness"] = n; tail = R.choice([" at ", " and set it to " if not e.pl else " and set them to ", ", "]) + pct(n); extra = f" at {n}%"
    return T(["set {x} to {c}", "make {x} {c}", "turn {x} {c}", "change {x} to {c}", "change the color of {x} to {c}", "I want {x} to be {c}", "please make {x} {c}"], x=x, c=c) + tail, [("HassLightSet", h.target(e, **args), [e])], done(e, f"now {c}{extra}")
def a_coverpos(h):
    e = pick(h, "cover"); x = e.ref()
    if R.random() < .2: return T(["stop {x}", "stop moving {x}", "halt {x}", "that's enough, stop {x}"], x=x), [("HassStopMoving", h.target(e), [e])], done(e, "stopped")
    if R.random() < .25: n = 50; u = T(["open {x} halfway", "close {x} halfway", "set {x} to half", "leave {x} half open"], x=x)
    else: n = level(); u = T(["set {x} to {p}", "open {x} to {p}", "set the position of {x} to {p}", "move {x} to {p}", "please set {x} to {p}"], x=x, p=pct(n))
    return u, [("HassSetPosition", h.target(e, position=n), [e])], done(e, f"set to {n}%")
def a_lock(h):
    e = pick(h, "lock"); x = e.ref()
    if R.random() < .5: return T(["lock {x}", "lock up {x}", "make sure {x} is locked", "secure {x}", "please lock {x}", "can you lock {x}?", "bolt {x}"], x=x), [("HassTurnOn", h.target(e), [e])], done(e, "locked")
    return T(["unlock {x}", "please unlock {x}", "can you unlock {x}?", "open the lock on {x}", "unbolt {x}"], x=x), [("HassTurnOff", h.target(e), [e])], done(e, "unlocked")
def a_door(h):
    if h.here: raise Skip
    D = [e for e in h.of("lock", "cover") if e.head == "door"]; opening = R.random() < .5; h.door = None; lock = R.random() < .3
    if lock: D = [e for e in D if e.domain == "lock"]
    u = say((["unlock {x}"] if opening else ["lock {x}"]) if lock else ["open {x}"] if opening else ["close {x}", "shut {x}"], "the door")
    if not D:
        if h.of("lock") or any(e.head in ("door", "gate") for e in h.of("cover")): raise Skip
        return u, [], "I can't find a door in this home."
    if len(D) == 1: return (u,) + door(h, D[0], opening)
    h.door = (D, opening); n = ["the " + e.noun["nom"] for e in D]; return u, [], f"Which door: {', '.join(n[:-1])} or {n[-1]}?"
def door(h, e, opening):
    e.say_area = False; e.said = e.noun["nom"]; lock = e.domain == "lock"
    return [("HassTurnOn" if opening != lock else "HassTurnOff", h.target(e), [e])], done(e, ("unlocked" if opening else "locked") if lock else ("now open" if opening else "now closed"))
def a_fan(h):
    e = pick(h, "fan"); n = level(); return T(["set {x} to {p}", "set the speed of {x} to {p}", "run {x} at {p}", "change {x} to {p}", "put {x} on {p}"], x=e.ref(), p=pct(n)), [("HassFanSetSpeed", h.target(e, percentage=n), [e])], done(e, f"set to {n}%")
def a_climate(h):
    e = pick(h, "climate"); n = R.randint(16, 26); half = R.random() < .15; v = n + .5 if half else n; w = R.random() < .25
    t = (f"{words(n)} and a half" if w else f"{n}.5") if half else (words(n) if w else str(n)); t += R.choice([" degrees", " degrees", "", " degrees Celsius"])
    if e.area and R.random() < .5: u = T(["set the temperature {l} to {t}", "make it {t} {l}", "I want it to be {t} {l}", "change the temperature {l} to {t}", "can you make it {t} {l}?", "set it to {t} {l}"], l=e.area[1], t=t)
    else: u = T(["set {x} to {t}", "change {x} to {t}", "put {x} on {t}", "turn {x} to {t}", "please set {x} to {t}"], x=e.ref(), t=t)
    return u, [("HassClimateSetTemperature", h.target(e, temperature=v), [e])], done(e, f"set to {v} degrees")
def a_media(h):
    e = pick(h, "media_player"); x = e.ref(); n = level(); t = h.target; k = R.choice("pause play next prev vol vol up down step mute unmute".split()); s = e.spoken()
    if k == "pause": return T(["pause {x}", "pause the music on {x}", "stop the music on {x}", "hold playback on {x}"], x=x), [("HassMediaPause", t(e), [e])], f"{s} is paused."
    if k == "play": return T(["resume {x}", "keep playing on {x}", "resume the music on {x}", "unpause {x}", "continue playback on {x}"], x=x), [("HassMediaUnpause", t(e), [e])], f"{s} is playing again."
    if k == "next": return T(["next song on {x}", "skip this track on {x}", "play the next song on {x}", "skip to the next track on {x}"], x=x), [("HassMediaNext", t(e), [e])], "Playing the next track."
    if k == "prev": return T(["previous song on {x}", "go back a track on {x}", "play the previous song on {x}", "play the last track again on {x}"], x=x), [("HassMediaPrevious", t(e), [e])], "Playing the previous track."
    if k == "vol": return T(["set the volume of {x} to {p}", "set {x} volume to {p}", "volume on {x} to {p}", "change the volume on {x} to {p}"], x=x, p=pct(n)), [("HassSetVolume", t(e, volume_level=n), [e])], f"{s} is at {n}% volume."
    if k == "step":
        n = R.choice([5, 10, 15, 20, 25, 30]); up = R.random() < .5
        return T(["turn up {x} by {p}", "raise the volume of {x} by {p}"] if up else ["turn down {x} by {p}", "lower the volume of {x} by {p}"], x=x, p=pct(n)), [("HassSetVolumeRelative", t(e, volume_step=n if up else -n), [e])], f"{s} is {n}% {'louder' if up else 'quieter'}."
    if k == "up": return T(["turn up {x}", "make {x} louder", "turn {x} up a bit", "raise the volume on {x}"], x=x), [("HassSetVolumeRelative", t(e, volume_step="up"), [e])], f"{s} is louder."
    if k == "down": return T(["turn down {x}", "make {x} quieter", "turn {x} down a bit", "lower the volume on {x}"], x=x), [("HassSetVolumeRelative", t(e, volume_step="down"), [e])], f"{s} is quieter."
    if k == "mute": return T(["mute {x}", "mute the sound on {x}", "can you mute {x}?", "silence {x}"], x=x), [("HassMediaPlayerMute", t(e), [e])], f"{s} is muted."
    return T(["unmute {x}", "turn the sound back on on {x}", "please unmute {x}"], x=x), [("HassMediaPlayerUnmute", t(e), [e])], f"{s} is unmuted."
def a_vacuum(h):
    e = pick(h, "vacuum"); x = e.ref(); r = R.random()
    if r < .4: return T(["start {x}", "start vacuuming", "vacuum the house", "run {x}", "vacuum the floors", "clean the floors", "can you start {x}?"], x=x), [("HassVacuumStart", h.target(e), [e])], "Vacuuming has started."
    if r < .75 or not h.has_areas: return T(["send {x} home", "send {x} back to its dock", "return {x} to base", "stop vacuuming and go back to the dock", "dock {x}"], x=x), [("HassVacuumReturnToBase", h.target(e), [e])], f"{cap(x)} is returning to its dock."
    a = R.choice([a for a in h.areas if a[0] not in g.OUTDOOR and any(r["area_name"] == a[0] for r in h.rows)] or [None])
    if not a: raise Skip
    return T(["vacuum {a}", "clean {a}", "have {x} clean {a}", "send {x} to {a}", "hoover {a}"], a=a[3], x=x), [("HassVacuumCleanArea", {"area": a[0]}, [])], f"Vacuuming {a[3]}."
def a_todo(h):
    e = pick(h, "todo"); i = R.choice(e.items); l = "my " + e.noun["nom"]; r = R.random(); c = lambda n: [(n, {"item": i, "name": e.name}, [e])]
    if r < .7: return T(["add {i} to {l}", "put {i} on {l}", "please add {i} to {l}", "can you put {i} on {l}?", "write {i} down on {l}"], i=i, l=l), c("HassListAddItem"), f"Added {i} to your {e.noun['nom']}."
    if r < .85: return T(["remove {i} from {l}", "take {i} off {l}", "delete {i} from {l}"], i=i, l=l), c("HassListRemoveItem"), f"Removed {i} from your {e.noun['nom']}."
    return T(["check off {i} on {l}", "mark {i} as done on {l}", "tick off {i} on {l}"], i=i, l=l), c("HassListCompleteItem"), f"Checked off {i}."
def a_area(h):
    if not h.has_areas: raise Skip
    if R.random() < .2:
        L = h.of("light"); on = R.random() < .3
        if len(L) < 2: raise Skip
        return say(ON if on else OFF, R.choice(["all the lights", "every light in the house", "all lights", "the lights in the whole house"])), [("HassTurnOn" if on else "HassTurnOff", {"domain": ["light"]}, L)], f"All lights are {'on' if on else 'off'}."
    cov = R.random() < .1; d = "cover" if cov else "light"
    c = [a for a in h.areas if sum(e.area is a and e.head not in ("door", "gate") for e in h.of(d)) >= (2 if cov else 1) and not any(e.area is a and e.head in ("door", "gate") for e in h.of(d))]
    if not c: raise Skip
    a = R.choice(c); L = [e for e in h.of(d) if e.area is a]; args = {"area": a[0], "domain": [d]}
    if cov and len({e.noun["nom"] for e in L}) > 1: raise Skip
    w = {"blind": "blinds", "shade": "roller shades", "awning": "awnings", "skylight": "skylights"}.get(L[0].head, L[0].head) if cov else "lights"
    x = R.choice([f"all the {w} {a[1]}", f"the {w} {a[1]}", f"the {a[2]} {w}" if "'s " not in a[2] else f"{a[2]} {w}"])
    if cov: on = R.random() < .5; return say(ov(L[0], on), x), [("HassTurnOn" if on else "HassTurnOff", args, L)], f"The {w} {a[1]} are {'open' if on else 'closed'}."
    q = R.random()
    if q < .22: n = level(); return T(["set {x} to {p}", "dim {x} to {p}" if n < 60 else "brighten {x} to {p}", "put {x} at {p}"], x=x, p=pct(n)), [("HassLightSet", {**args, "brightness": n}, L)], f"The lights {a[1]} are set to {n}%."
    if q < .3: k, _, css = R.choice(COLORS); return T(["make {x} {c}", "set {x} to {c}", "turn {x} {c}"], x=x, c=k), [("HassLightSet", {**args, "color": css}, L)], f"The lights {a[1]} are {k}."
    on = q < .65; return say(ON if on else OFF, x), [("HassTurnOn" if on else "HassTurnOff", args, L)], f"The lights {a[1]} are {'on' if on else 'off'}."
def dur():
    r = R.random()
    if r < .08: return "half an hour", {"minutes": 30}
    if r < .14: return "an hour and a half", {"hours": 1, "minutes": 30}
    if r < .2: return "an hour", {"hours": 1}
    if r < .28: n = R.randint(2, 5); return f"{n} hours", {"hours": n}
    if r < .36: n = R.choice([10, 15, 20, 30, 45, 90]); return f"{n} seconds", {"seconds": n}
    n = R.choice([1, 2, 3, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 45, 50]); return f"{n if R.random() < .7 else words(n)} minute{'s' if n > 1 else ''}", {"minutes": n}
def a_timer(h):
    if not h.timers: raise Skip
    r = R.random(); d, a = dur(); c = lambda n, x: [(n, x, [])]
    if r < .45: return T(["set a timer for {d}", "start a timer for {d}", "timer for {d}", "please set a timer for {d}", "count down {d}", "remind me in {d}"], d=d), c("HassStartTimer", a), f"Timer set for {d}."
    if r < .62: n = R.choice(["pasta", "cake", "laundry", "tea", "pizza", "eggs", "soup"]); return T(["set a {n} timer for {d}", "start a {d} timer called {n}", "set a timer for the {n} for {d}"], n=n, d=d), c("HassStartTimer", {**a, "name": n}), f"{cap(n)} timer set for {d}."
    if r < .7: return T(["cancel the timer", "stop the timer", "delete my timer", "turn off the timer"]), c("HassCancelTimer", {}), "Timer cancelled."
    if r < .75: return T(["cancel the timer for {d}", "stop the timer for {d}"], d=d), c("HassCancelTimer", {"start_" + k: v for k, v in a.items()}), "Timer cancelled."
    if r < .79: return T(["cancel all timers", "stop all my timers", "clear all timers"]), c("HassCancelAllTimers", {}), "All timers cancelled."
    if r < .84: return T(["pause the timer", "hold the timer", "pause my timer"]), c("HassPauseTimer", {}), "Timer paused."
    if r < .89: return T(["resume the timer", "continue the timer", "unpause my timer"]), c("HassUnpauseTimer", {}), "Timer resumed."
    if r < .95: return T(["add {d} to the timer", "extend the timer by {d}", "give the timer another {d}"], d=d), c("HassIncreaseTimer", a), f"Added {d} to the timer."
    return T(["take {d} off the timer", "shorten the timer by {d}"], d=d), c("HassDecreaseTimer", a), f"Took {d} off the timer."
ST = {"on": "on", "off": "off", "open": "open", "closed": "closed", "locked": "locked", "unlocked": "unlocked"}
def a_status(h):
    r = R.random()
    if h.facts and r < .4:
        _, w, a, v = R.choice(h.facts); l = a[1]
        if w == "window": return T(["is the window {l} open?", "is the window {l} closed?", "check the window {l}"], l=l), [], f"The window {l} is {'open' if v == 'on' else 'closed'}."
        return T(["what's the {w} {l}?", "what is the {w} {l}?", "tell me the {w} {l}"] + (["how warm is it {l}?"] if w == "temperature" else []), w=w, l=l), [], f"It's {v.removesuffix('.0')} degrees {l}." if w == "temperature" else f"The humidity {l} is {v}%."
    if r < .5:
        n = h.now
        if R.random() < .6: return T(["what time is it?", "what's the time?", "tell me the time"]), [], f"It's {n:%I:%M %p}.".replace("It's 0", "It's ")
        return T(["what day is it?", "what's the date today?", "what's today's date?"]), [], f"Today is {n:%A, %B} {n.day}, {n.year}."
    e = pick(h, "light", "switch", "fan", "cover", "lock", "media_player", "climate"); x = e.ref(); j = "are" if e.pl else "is"
    if e.domain == "climate": t = e.attrs[0].split()[0]; return T(["what is {x} set to?", "what temperature is {x} set to?"], x=x), [], done(e, f"set to {t} degrees")
    if e.state not in ST: raise Skip
    o = {"cover": ["open", "closed"], "lock": ["locked", "unlocked"]}.get(e.domain, ["on", "off"])
    return T(["{j} {x} {o}?", "check if {x} {j} {o}", "tell me if {x} {j} {o}", "did I leave {x} {o}?"], j=j, x=x, o=R.choice(o)), [], done(e, ST[e.state])
def a_missing(h):
    dom, ns = R.choice([("light", g.LIGHTS), ("cover", g.COVERS), ("fan", g.FANS), ("media_player", g.MEDIA), ("climate", g.CLIMATES), ("switch", [n for n, w in g.SWITCHES if w is None]), ("vacuum", g.VACUUMS), ("lock", g.LOCKS)]); n = R.choice(ns)
    if dom in ("vacuum", "lock"):
        if h.of(dom): raise Skip
        e = Ent(dom, n)
    else:
        a = R.choice(g.AREAS); mine = {x[0] for x in h.areas}; e = Ent(dom, n, a)
        if a[0] in g.OUTDOOR and dom in ("cover", "climate") or any(o.area is a and (o.domain == dom or o.head == e.head) for o in h.ents) or any({a[0], m} <= c for m in mine for c in g.CONFLICTS if m != a[0]): raise Skip
    v = ["lock {x}", "unlock {x}"] if dom == "lock" else ov(e, R.random() < .5)
    return say([R.choice(v)], e.ref()), [], R.choice(["I can't find {n}.", "I don't see {n} in this home.", "There is no such device: {n}."]).format(n=e.spoken()[0].lower() + e.spoken()[1:])
def a_ambiguous(h):
    if h.here: raise Skip
    d = {}
    for e in h.of("light", "cover", "media_player", "fan"):
        if e.area and not e.mod and " " not in e.noun["nom"] and not e.pl and e.head not in ("light", "door", "gate"): d.setdefault(e.noun["nom"], []).append(e)
    d = [v for v in d.values() if 1 < len(v) < 4 and len(v) == 1 + len(v[0].same)]
    if not d: raise Skip
    v = R.choice(d); on = R.random() < .5; h.pending = (v, on); l = [x.area[1] for x in v]
    return say([R.choice(ov(v[0], on))], "the " + v[0].noun["nom"]), [], f"Which {v[0].noun['nom']}: {', '.join(l[:-1])} or {l[-1]}?"
def a_which(h):
    d = R.choice(["light", "light", "light", "cover"]); on = R.random() < .5
    L = [e for e in h.of(d) if e.area and (d == "light" or e.head in ("blind", "blinds"))]; areas = [a for a in h.areas if any(e.area is a for e in L)]
    x = R.choice(["the light", "the lights", "the lights"] if d == "light" else ["the blind", "the blinds"])
    if len(areas) < 2 or any("the " + n.lower() == x for e in h.ents for n in [e.name] + e.aliases): raise Skip
    def do(a):
        M = [e for e in L if e.area is a]; ans = f"The {'lights' if d == 'light' else 'blinds'} {a[1]} are {('on' if on else 'off') if d == 'light' else 'open' if on else 'closed'}."
        if h.has_areas and len([e for e in h.of(d) if e.area is a]) == len(M): return [("HassTurnOn" if on else "HassTurnOff", {"area": a[0], "domain": [d]}, M)], ans
        if len(M) != 1: raise Skip
        M[0].said = x + " " + a[1]; return [("HassTurnOn" if on else "HassTurnOff", h.target(M[0]), M)], ans
    u = say((ON if on else OFF) if d == "light" else OPEN if on else CLOSE, x); h.answer = None
    if h.here:
        if h.here not in areas: raise Skip
        c, ans = do(h.here); return u, c, ans
    h.answer = (R.choice(areas), do); n = [a[1] for a in areas]
    return u, [], f"Which room: {', '.join(n[:-1])} or {n[-1]}?" if len(n) < 5 else "Which room?"
def a_scene(h):
    e = R.choice(h.of("scene") or [None])
    if e is None: raise Skip
    return T(["turn on the {w} scene", "activate the {w} scene", "start the {w} scene", "set the {w} scene", "switch to the {w} scene", "{w} scene please"], w=e.word), [("HassTurnOn", h.target(e), [e])], f"The {e.word} scene is on."
def a_delay(h):
    if "schedule_command" not in h.names: raise Skip
    e = pick(h, "light", "light", "switch", "fan", "cover", "media_player", "climate"); c = R.choice(ov(e, R.random() < .35)).format(x=e.ref()); d, a = dur()
    return T(["{c} in {d}", "in {d}, {c}", "can you {c} in {d}?", "please {c} in {d}", "I want you to {c} in {d}"], c=c, d=d), [("schedule_command", {"command": cap(c), **a}, [])], f"OK, I'll do that in {d}."
def a_negated(h):
    e = pick(h, *(["lock"] if h.of("lock") and R.random() < .5 else ["light", "switch", "cover", "lock", "media_player"])); v = {"cover": ["don't open {x}", "don't close {x}"], "lock": ["don't unlock {x}", "don't open {x}", "don't lock {x}"]}.get(e.domain, ["don't turn on {x}", "don't turn off {x}", "don't turn {x} off"])
    return T(["{c}", "{c} yet", "please {c}", "{c} for now"], c=R.choice(v).format(x=e.ref())), [], R.choice(["OK, I'll leave it as it is.", "All right, nothing changed."])
def a_unsupported(h):
    if not h.timers and R.random() < .4: return T(["set a timer for {d}", "start a timer for {d}", "timer for {d}"], d=dur()[0]), [], "I can't set timers on this device."
    if h.of("climate") and R.random() < .6: return T(["set {x} to eco mode", "switch {x} to cooling mode", "put {x} in auto mode"], x=pick(h, "climate").ref()), [], "I can't change modes. I can only set the temperature or turn the device on and off."
    return T(["rename {x}", "remove {x} from the system", "how much power does {x} use?"], x=pick(h, "light", "switch", "cover").ref()), [], "I can't do that. I can only control the devices on the list."
CHAT = [(["thank you", "thanks", "great, thanks"], "You're welcome."), (["who are you?", "what's your name?"], "I'm Al, the assistant that controls this home."), (["hello", "hi", "good morning"], "Hi, how can I help?"),
        (["order a pizza", "call my mum", "book a taxi", "email my boss", "who won the game yesterday?", "write a poem about a cat"], "I can't do that. I only control the devices in this home.")]
def a_chat(h): q, a = R.choice(CHAT); return Pool.pick(q), [], a
W = dict(light=15, onoff=12, bright=9, color=8, cover=8, coverpos=5, lock=7, door=6, fan=4, climate=8, media=12, vacuum=8, todo=7, area=13, timer=16, status=11, missing=7, ambiguous=2, which=7, chat=2, scene=6, delay=6, negated=6, unsupported=3)
g.ACTIONS = [(globals()["a_" + k], w) for k, w in W.items()]; SIMPLE = [(a_light, 5), (a_onoff, 4), (a_cover, 4), (a_lock, 2), (a_climate, 2), (a_bright, 2), (a_area, 2)]
def multi(h):
    ps = [R.choices(*zip(*SIMPLE))[0](h) for _ in range(2 if R.random() < .85 else 3)]; ids = [id(e) for p in ps for c in p[1] for e in c[2]]
    if len(ids) != len(set(ids)) or any(re.match(r"(hey|can|could|would|I)\b", p[0]) for p in ps[1:]): raise Skip
    u = [p[0].rstrip("?.") for p in ps]; return u[0] + R.choice([" and ", " and ", ", then ", ", "]) + " and ".join(u[1:]), [c for p in ps for c in p[1]], " ".join(p[2] for p in ps)
def conversation(h):
    r = R.random()
    if r < .2:
        first = a_which(h)
        if not h.answer: raise Skip
        a, do = h.answer; c, ans = do(a); return "clarify", [first, (T(["{l}", "{l}", "{n}", "{n} please", "{l} please"], l=a[1], n=a[3]), c, ans)]
    if r < .3:
        first = a_door(h)
        if not h.door: raise Skip
        D, opening = h.door; e = R.choice(D); n = e.noun["nom"]; c, ans = door(h, e, opening)
        return "clarify", [first, (T(["the {n}", "{n}", "the {n} please", "I mean the {n}"], n=n), c, ans)]
    if r < .4:
        first = a_ambiguous(h); v, on = h.pending; e = R.choice(v); e.say_area = True; _, calls, ans = act(h, e, on)
        return "clarify", [first, (T(["{l}", "{l}", "the one {l}", "{l} please", "{x}"], l=e.area[1], x=e.ref()), calls, ans)]
    if r < .7:
        first = R.choice([a_light, a_onoff, a_cover, a_bright, a_color])(h); t, _, L = first[1][0]; e = L[0]; z = "them" if e.pl else "it"
        if e.domain == "light" and t != "HassTurnOff" and (t == "HassLightSet" or R.random() < .35):
            n = level(); return "followup", [first, (T(["now set {z} to {p}", "make {z} {p}", "actually, {p}", "change {z} to {p}"], z=z, p=pct(n)), [("HassLightSet", h.target(e, brightness=n), [e])], done(e, f"set to {n}%"))]
        on = t == "HassTurnOff"; v = {(1, 1): "open {z}", (1, 0): "close {z}", (0, 1): "turn {z} on", (0, 0): "turn {z} off"}[(int(e.domain == "cover"), int(on))].format(z=z)
        return "followup", [first, (T(["now {v}", "{v}", "actually, {v}", "{v} again", "never mind, {v}"], v=v), [("HassTurnOn" if on else "HassTurnOff", h.target(e), [e])], act(h, e, on)[2])]
    f = R.choices(*zip(*[x for x in g.ACTIONS if x[0] not in (a_ambiguous, a_which, a_door)]), k=2); return "newtopic", [f[0](h), f[1](h)]
def front(u, h):
    if re.match(r"(can|could|would|hey|I|in|on|please|don't|is|are|what)\b", u) or u.endswith("?"): return u
    for a in h.areas:
        if u.endswith(" " + a[1]) and u.count(a[1]) == 1: return a[1] + ", " + u[:-len(a[1]) - 1]
    return u
g.multi, g.conversation, g.front = multi, conversation, front
g.NO_NOISE = re.compile(r"\d|%|^(turn|switch|open|close|lock|unlock|don't|half|hundred|percent|minute|hour|second)|" + "|".join([w for w in ONES + TENS[2:]] + [c[0].split()[0] for c in COLORS]), re.I)
if __name__ == "__main__": g.main("en", 6000, 500)
