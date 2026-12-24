#!/usr/bin/env python3
"""Turn your own home and commands into a test set: home/home.json + home/cases.jsonl -> out/pl_home.jsonl

home.json     {"language": "pl", "timers": false, "voice_area": null, "devices": [
                {"entity_id": "light.salon", "name": "Lampa w salonie", "area": "Salon", "state": "on", "attributes": ["40%"]}]}
              An alias is one more line with the same entity_id. "voice_area" is the room of the voice device, if the
              prompt template passes it on (see README).
cases.jsonl   {"say": "zgas lampe w salonie", "calls": [{"tool": "HassTurnOff", "args": {"name": "Lampa w salonie"}}], "source": "real"}
              "calls": [] means the right answer is no call. "source" is "real" (someone said it) or "draft".

Every case is checked first; nothing is written until all of them are valid. home/ and out/ are ignored by git.
"""
import collections, datetime, json, os, sys

def check_value(k, v, p):
    for q in p.get("allOf", []): yield from check_value(k, v, q)
    if "anyOf" in p and all(list(check_value(k, v, q)) for q in p["anyOf"]): yield f"{k}={v!r} fits none of the allowed types"
    t = p.get("type"); ok = {"string": str, "integer": int, "number": (int, float), "array": list}.get(t)
    if ok and (not isinstance(v, ok) or isinstance(v, bool)): yield f"{k} must be {t}"; return
    if "enum" in p and v not in p["enum"]: yield f"{k}={v!r} is not one of {p['enum']}"
    if isinstance(v, (int, float)) and not p.get("minimum", v) <= v <= p.get("maximum", v): yield f"{k}={v} is out of range"
    if isinstance(v, list):
        for x in v: yield from check_value(k, x, p.get("items", {}))

def check_call(c, tools, devices):
    if c["tool"] not in tools: yield f"tool {c['tool']} is not available in this home; available: {', '.join(sorted(tools))}"; return
    p, a = tools[c["tool"]]["parameters"], c["args"]
    for k in a:
        if k not in p["properties"]: yield f"{c['tool']} has no argument {k!r}"
        else: yield from check_value(k, a[k], p["properties"][k])
    for k in p.get("required", []):
        if k not in a: yield f"{c['tool']} needs {k!r}"
    if "anyOf" in p and not any(all(k in a for k in o["required"]) for o in p["anyOf"]): yield f"{c['tool']} needs one of {[o['required'][0] for o in p['anyOf']]}"
    if "Timer" in c["tool"] or c["tool"] == "schedule_command": return
    hit = [d for d in devices if ("name" not in a or d["name"].lower() == a["name"].lower()) and ("area" not in a or (d.get("area") or "").lower() == a["area"].lower())
           and ("domain" not in a or d["entity_id"].split(".")[0] in a["domain"])]
    if not {"name", "area", "domain"} & set(a): yield f"{c['tool']} needs a name, area or domain"
    elif not hit: yield f"no device matches {a}"
    elif "name" in a and len(hit) > 1: yield f"{a['name']!r} matches {[d['entity_id'] for d in hit]}; add \"area\""

def main():
    home = json.load(open("home/home.json", encoding="utf8")); dev = home["devices"]; lang = home.get("language", "pl")
    if lang == "en": import generate_english
    import generate_polish as g
    h = g.House.__new__(g.House); h.timers = home.get("timers", False); h.here = (home["voice_area"],) if home.get("voice_area") else None; h.now = datetime.datetime(2026, 12, 23, 18, 5)
    h.rows = [dict(entity_id=d["entity_id"], name=d["name"], state=str(d["state"]), attributes=d.get("attributes", []), area_id=g.slug(d["area"]) if d.get("area") else None, area_name=d.get("area") or None, is_alias=any(o["entity_id"] == d["entity_id"] for o in dev[:i])) for i, d in enumerate(dev)]
    h.ents = [type("E", (), {"domain": "todo", "name": d["name"]}) for d in dev if d["entity_id"].startswith("todo.")]
    while True:
        tools = h.tools()
        if "__" in tools[0]["function"]["name"]: break
    by = {t["function"]["name"].split("__")[-1]: t["function"] for t in tools}; errors = 0; rows = []; seen = set()
    for n, l in enumerate(open("home/cases.jsonl", encoding="utf8"), 1):
        if not l.strip(): continue
        try: c = json.loads(l); calls = [{"tool": x["tool"].split("__")[-1], "args": x["args"]} for x in c["calls"]]; say = c["say"].strip()
        except (ValueError, KeyError, TypeError) as e: print(f"line {n}: not a valid case ({e!r})"); errors += 1; continue
        bad = [e for x in calls for e in check_call(x, by, dev)] + (["duplicate command"] if say.lower() in seen else []) + ([] if say else ["empty command"]); seen.add(say.lower())
        for e in bad: print(f"line {n} {say!r}: {e}"); errors += 1
        msgs = [{"role": "system", "content": h.prompt()}, {"role": "user", "content": say}, {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": h.names[x["tool"]], "arguments": json.dumps(x["args"], ensure_ascii=False)}} for x in calls if x["tool"] in h.names]}]
        rows.append(({"messages": msgs, "tools": json.dumps(tools, ensure_ascii=False)}, {"kind": c.get("source", "draft")}))
    if errors: sys.exit(f"{errors} problems, nothing written")
    os.makedirs("out", exist_ok=True)
    for name, i in (("out/pl_home.jsonl", 0), ("out/pl_home.meta.jsonl", 1)):
        with open(name, "w", encoding="utf8") as f: f.writelines(json.dumps(r[i], ensure_ascii=False) + "\n" for r in rows)
    print(f"{len(rows)} cases on {len(dev)} devices -> out/pl_home.jsonl"); print("source:", dict(collections.Counter(r[1]["kind"] for r in rows)))
    print("calls by tool:", dict(collections.Counter(t["function"]["name"].split("__")[-1] for r in rows for t in r[0]["messages"][2]["tool_calls"])), "| no call:", sum(not r[0]["messages"][2]["tool_calls"] for r in rows))
    print("prompt length:", len(h.prompt()), "characters")
if __name__ == "__main__": main()
