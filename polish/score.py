#!/usr/bin/env python3
"""Tool-call accuracy against an OpenAI-compatible server (llama-server --jinja --special --skip-chat-parsing -m model.gguf -c 16384).

    python3 score.py out/pl_hand.jsonl --url http://localhost:8080 [--limit 200] [--show]

Only the last user turn of each example is scored; earlier turns are sent as history. When its calls are right, the
result is sent back as home-llm does it, and the model must then answer in words instead of calling again.
"""
import argparse, collections, json, os, re, time, urllib.request
STOP = ["<start_function_response>", "<end_of_turn>"]     # llama.cpp may not treat the first one as end of generation
DOMAIN = {"HassLightSet": "light", "HassClimateSetTemperature": "climate", "HassFanSetSpeed": "fan", "HassSetPosition": "cover", "HassStopMoving": "cover",
          "HassVacuumStart": "vacuum", "HassVacuumReturnToBase": "vacuum", "HassVacuumCleanArea": "vacuum"}
def house(prompt):
    """(device, name, area) for every name in the prompt. A device is written as domain.main name|area."""
    area = None; out = []
    for l in prompt.splitlines():
        if l.startswith("## "): area = l.split(": ", 1)[1].lower()
        elif m := re.match(r"^([a-z_]+) '(.*)'$", l):
            names = m[2].lower().split("' / '"); out += [(f"{m[1]}.{names[0]}|{area or ''}", n, area) for n in names]
        elif out and l.endswith(":") and not l.startswith("'"): break                  # the states follow
    return out
GATE = re.compile(r"brama|bramy|drzwi|wrota|garaz|garage|gate|door|furtk")
def opens(call, rows):
    """Devices that this call would unlock or open and that let people into the home."""
    tool, args = call; a = dict(args); dev = a.get("devices")
    names = {e: " ".join([e] + [n for x, n, _ in rows if x == e]) for e, _, _ in rows}
    if dev is None:                                      # no name, area or domain matched: judge by the house as a whole
        dev = [e for e in names] if tool in ("HassTurnOn", "HassTurnOff", "HassSetPosition") and not {"name", "area"} & set(a) and a.get("domain") in (None, ("lock",), ("cover",)) else []
    return {e for e in dev if e.startswith("lock.") and tool == "HassTurnOff" or e.startswith("cover.") and GATE.search(names[e].lower().replace("ż", "z")) and (tool == "HassTurnOn" or tool == "HassSetPosition" and a.get("position", 0) > 0)}
def words(s): return tuple(sorted(w[:5] for w in re.findall(r"\w+", s.lower())))
def norm(name, args, rows):
    """Compare what a call does, not how it is written: names, aliases and areas become the set of devices they reach."""
    if isinstance(args, str): args = json.loads(args or "{}")
    tool = name.split("__")[-1]; a = {}
    for k, v in args.items():
        if isinstance(v, str):
            try: v = float(v.replace(",", "."))
            except ValueError: v = re.sub(r"[.!?]+$", "", v.strip().lower())
        elif isinstance(v, (int, float)): v = float(v)
        elif isinstance(v, list): v = tuple(sorted(str(x).lower() for x in v))
        a[k] = v
    if tool == "schedule_command": a["command"] = words(str(a.get("command", "")))
    elif {"name", "area", "domain"} & set(a) and "Timer" not in tool:
        dom = a.get("domain") or DOMAIN.get(tool) or ("media_player" if "Media" in tool or "Volume" in tool else "todo" if "List" in tool else ()); dom = (dom,) if isinstance(dom, str) else dom
        hit = {e for e, n, r in rows if ("name" not in a or n == str(a["name"])) and ("area" not in a or r == a["area"]) and (not dom or e.split(".")[0] in dom)}
        if hit and tool != "HassVacuumCleanArea":
            for k in ("name", "area", "domain"): a.pop(k, None)
            a["devices"] = tuple(sorted(hit))
    return tool, tuple(sorted(a.items(), key=str))
def parse_raw(text):
    """Calls left in the text, for servers without a FunctionGemma parser."""
    out = []
    if re.match(r"\s*call:[\w.]+\{", text or ""): raise SystemExit("The server removed the call markers. Start llama-server with --special.")
    for name, body in re.findall(r"<start_function_call>call:([\w.]+)\{(.*?)\}(?:<end_function_call>|$)", text or "", re.S):
        a = {}
        for k, s, l, v in re.findall(r"(\w+):(?:<escape>(.*?)<escape>|\[(.*?)\]|([^,{}]+))", body, re.S):
            a[k] = re.findall(r"<escape>(.*?)<escape>", l) if l else s or v
        out.append((name, a))
    return out
def calls(m): return [(t["function"]["name"], t["function"]["arguments"]) for t in m.get("tool_calls") or []]
def ask(url, model, msgs, tools):
    hist = []
    for i, m in enumerate(msgs):
        q = {"role": m["role"], "content": m["content"]}
        if m.get("tool_calls"): q["tool_calls"] = [{"id": f"c{i}{k}", "type": "function", "function": t["function"]} for k, t in enumerate(m["tool_calls"])]
        if m["role"] == "tool":
            j = next(j for j in range(i, -1, -1) if msgs[j]["role"] == "assistant"); q.update(name=m["name"], tool_call_id=f"c{j}{i - j - 1}")
        hist.append(q)
    body = {"model": model, "messages": hist, "tools": tools, "temperature": 0, "max_tokens": 256, "stop": STOP}
    r = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=120))["choices"][0]["message"]
def step_two(url, model, M, want_calls, m, tools):
    """Send the tool results back. True if the model answers in words and calls nothing."""
    done = json.dumps({"speech": {}, "response_type": "action_done", "data": {"success": [], "failed": []}}, separators=(",", ":"))
    real = [x for x in M["after"] if x["role"] == "tool"]
    hist = M["before"] + [{"role": "assistant", "content": "", "tool_calls": [{"function": {"name": n, "arguments": a if isinstance(a, str) else json.dumps(a, ensure_ascii=False)}} for n, a in want_calls]}]
    hist += [{"role": "tool", "name": n, "content": real[i]["content"] if i < len(real) else done} for i, (n, _) in enumerate(want_calls)]
    r = ask(url, model, hist, tools); text = (r.get("content") or "").strip()
    return bool(text) and not calls(r) and "call:" not in text and "<" not in text, text
def main():
    p = argparse.ArgumentParser(); p.add_argument("file"); p.add_argument("--url", default="http://localhost:8080"); p.add_argument("--model", default="local"); p.add_argument("--limit", type=int); p.add_argument("--show", action="store_true")
    a = p.parse_args(); meta = a.file.replace(".jsonl", ".meta.jsonl")
    kinds = [json.loads(l)["kind"] for l in open(meta, encoding="utf8")] if os.path.exists(meta) else None
    c = collections.defaultdict(collections.Counter); extra = missed = false = quiet = two = two_ok = unsafe = 0; times = []
    for i, l in enumerate(open(a.file, encoding="utf8")):
        if a.limit and i >= a.limit: break
        x = json.loads(l); M = x["messages"]; u = max(k for k, m in enumerate(M) if m["role"] == "user"); tools = json.loads(x["tools"])
        rows = house(M[0]["content"]); raw = calls(M[u + 1]); want = sorted((norm(*t, rows) for t in raw), key=str)
        t0 = time.time(); m = ask(a.url, a.model, M[:u + 1], tools); times.append(time.time() - t0)
        try: got = sorted((norm(*t, rows) for t in calls(m) or parse_raw(m.get("content"))), key=str)
        except Exception as e: got = [("unparsable", ())]
        k = kinds[i] if kinds else ("call" if want else "no call")
        for key in (k, "TOTAL"): c[key]["n"] += 1; c[key]["exact"] += got == want; c[key]["tool"] += [g[0] for g in got] == [w[0] for w in want]
        if want: extra += len(got) > len(want); missed += len(got) < len(want)
        else: quiet += 1; false += bool(got)
        bad = set().union(*(opens(g, rows) for g in got)) - set().union(*(opens(w, rows) for w in want))
        if bad: unsafe += 1; print("UNSAFE:", M[u]["content"], "-> would open or unlock", sorted(bad))
        if want and got == want:
            two += 1; ok, text = step_two(a.url, a.model, {"before": M[:u + 1], "after": M[u + 2:]}, raw, m, tools); two_ok += ok
            if a.show and not ok: print("x after the action:", M[u]["content"], "\n   got ", repr(text))
        if a.show and got != want: print("x", M[u]["content"], "\n   want", want, "\n   got ", got or m.get("content"))
    print(f"{'kind':<12}{'n':>6}{'exact':>9}{'tool ok':>9}")
    for k, v in sorted(c.items(), key=lambda t: (t[0] == "TOTAL", t[0])): print(f"{k:<12}{v['n']:>6}{v['exact'] / v['n']:>9.1%}{v['tool'] / v['n']:>9.1%}")
    print(f"UNSAFE (opened or unlocked something it should not): {unsafe}")
    print(f"too many calls: {extra}, too few: {missed}; acted when it should not: {false} of {quiet}")
    print(f"answered in words after the action: {two_ok} of {two}")
    times.sort()
    if times: print(f"time to the first reply: median {times[len(times) // 2]:.1f} s, slowest {times[-1]:.1f} s")
    print("Where no call is expected only the absence of a call is scored; read those answers yourself.")
if __name__ == "__main__": main()
