#!/usr/bin/env python3
"""Check generated calls against a real Home Assistant (pip install homeassistant + the conversation requirements).

Every call: arguments must pass the tool's own schema. First N examples: the house is rebuilt from the prompt and
Home Assistant's matcher must return exactly the intended entities.   python validate_in_ha.py out/pl_train.jsonl 1500
"""
import asyncio, collections, json, re, sys, tempfile
from homeassistant import core, loader, config_entries, bootstrap
from homeassistant.setup import async_setup_component
from homeassistant.helpers import llm, intent, area_registry as ar, entity_registry as er, device_registry as dr
from homeassistant.auth import auth_manager_from_config
DOM = "light switch cover lock fan climate media_player vacuum todo sensor binary_sensor scene".split()

async def main(path, n_match):
    hass = core.HomeAssistant(tempfile.mkdtemp()); hass.config.skip_pip = True; loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {}); await bootstrap.async_load_base_functionality(hass)
    hass.auth = await auth_manager_from_config(hass, [], [])
    for c in ["homeassistant", "llm", "conversation", "intent"] + DOM: assert await async_setup_component(hass, c, {}), c
    await hass.async_block_till_done()
    from homeassistant.components.homeassistant.exposed_entities import async_expose_entity
    from homeassistant.components.intent import async_register_timer_handler
    async_register_timer_handler(hass, "dev", lambda *a: None)
    for d in DOM: hass.states.async_set(f"{d}.x", "on"); async_expose_entity(hass, "conversation", f"{d}.x", True)
    api = await llm.async_get_api(hass, "assist", llm.LLMContext(platform="t", context=core.Context(), language="pl", assistant="conversation", device_id="dev", agent_id="conversation.x"))
    tools = {t.name.split("__")[-1]: t for t in api.tools}
    for s in hass.states.async_all(): hass.states.async_remove(s.entity_id)
    areas, ents = ar.async_get(hass), er.async_get(hass)
    calls = bad = matched = wrong = 0; errs = collections.Counter()
    metas = open(path.replace(".jsonl", ".meta.jsonl"), encoding="utf8")
    for i, (line, ml) in enumerate(zip(open(path, encoding="utf8"), metas)):
        x = json.loads(line); tc = [t for m in x["messages"] for t in m.get("tool_calls") or []]; names = {t["function"]["name"] for t in json.loads(x["tools"])}
        if i < n_match:
            ids = {}; area = None; alias = {}
            for l in x["messages"][0]["content"].splitlines():
                if l.startswith("## "): area = l.split(": ", 1)[1]; continue
                m = re.match(r"^(\w+\.\w+) '(.*)' = ([^;]*)", l)
                if m:
                    eid, nm, st = m.groups()
                    if eid in ids:          # further rows are aliases
                        alias.setdefault(eid, [er.COMPUTED_NAME]).append(nm); ents.async_update_entity(eid, aliases=alias[eid]); continue
                    en = ents.async_get_or_create(eid.split(".")[0], "t", eid, suggested_object_id=eid.split(".")[1], original_name=nm)
                    assert en.entity_id == eid
                    ents.async_update_entity(eid, aliases=[er.COMPUTED_NAME], original_name=nm, name=None)   # HA restores removed entities
                    if area: ents.async_update_entity(eid, area_id=areas.async_get_or_create(area).id)
                    hass.states.async_set(eid, st, {"friendly_name": nm}); ids[eid] = 1
        got = set()
        for t in tc:
            f = t["function"]; a = json.loads(f["arguments"]); calls += 1; short = f["name"].split("__")[-1]
            try:
                if f["name"] not in names: raise ValueError("tool not declared in this example")
                tools[short].parameters(dict(a))
            except Exception as e: bad += 1; errs[f"{short}: {e}"[:140]] += 1; continue
            if i < n_match and "Timer" not in short and short not in ("HassVacuumCleanArea", "schedule_command"):
                r = intent.async_match_targets(hass, intent.MatchTargetsConstraints(name=a.get("name"), area_name=a.get("area"), domains=a.get("domain")))
                if not r.is_match: errs[f"no match {short} {a}"[:140]] += 1
                got |= {s.entity_id for s in r.states}
        if i < n_match:
            exp = set(json.loads(ml)["expected"])
            if tc:
                matched += 1
                if got != exp: wrong += 1; errs[f"wrong target {sorted(got ^ exp)[:3]}"] += 1
            for eid in ids: hass.states.async_remove(eid); ents.async_remove(eid)
    print(f"{path}: {calls} calls, {bad} schema failures; {matched} examples matched in HA, {wrong} wrong targets")
    for k, v in errs.most_common(12): print("  ", v, k)
asyncio.run(main(sys.argv[1], int(sys.argv[2])))
