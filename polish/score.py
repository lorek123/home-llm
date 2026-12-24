#!/usr/bin/env python3
"""Tool-call accuracy against an OpenAI-compatible server (llama-server --jinja --special -m model.gguf -c 16384).

    python3 score.py out/pl_hand.jsonl --url http://localhost:8080 [--limit 200] [--show]

Only the last user turn of each example is scored; earlier turns are sent as history.
"""
import argparse, collections, json, os, re, urllib.request
STOP = ["<start_function_response>", "<end_of_turn>"]     # llama.cpp may not treat the first one as end of generation
DOMAIN = {"HassLightSet": "light", "HassClimateSetTemperature": "climate", "HassFanSetSpeed": "fan", "HassSetPosition": "cover", "HassStopMoving": "cover",
          "HassVacuumStart": "vacuum", "HassVacuumReturnToBase": "vacuum", "HassVacuumCleanArea": "vacuum"}
def house(prompt):
    """[(entity_id, name, area)] from the system prompt. An alias is another row with the same entity_id."""
    out, area = [], None
    for l in prompt.splitlines():
        if l.startswith("## "): area = l.split(": ", 1)[1].lower()
        elif m := re.match(r"^(\w+\.\w+) '(.*)' = ", l): out.append((m[1], m[2].lower(), area))
    return out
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
def main():
    p = argparse.ArgumentParser(); p.add_argument("file"); p.add_argument("--url", default="http://localhost:8080"); p.add_argument("--model", default="local"); p.add_argument("--limit", type=int); p.add_argument("--show", action="store_true")
    a = p.parse_args(); meta = a.file.replace(".jsonl", ".meta.jsonl")
    kinds = [json.loads(l)["kind"] for l in open(meta, encoding="utf8")] if os.path.exists(meta) else None
    c = collections.defaultdict(collections.Counter); extra = missed = false = quiet = 0
    for i, l in enumerate(open(a.file, encoding="utf8")):
        if a.limit and i >= a.limit: break
        x = json.loads(l); M = x["messages"]; u = max(k for k, m in enumerate(M) if m["role"] == "user")
        rows = house(M[0]["content"]); want = sorted((norm(*t, rows) for t in calls(M[u + 1])), key=str); m = ask(a.url, a.model, M[:u + 1], json.loads(x["tools"]))
        try: got = sorted((norm(*t, rows) for t in calls(m) or parse_raw(m.get("content"))), key=str)
        except Exception as e: got = [("unparsable", str(e))]
        k = kinds[i] if kinds else ("call" if want else "no call")
        for key in (k, "TOTAL"): c[key]["n"] += 1; c[key]["exact"] += got == want; c[key]["tool"] += [g[0] for g in got] == [w[0] for w in want]
        if want: extra += len(got) > len(want); missed += len(got) < len(want)
        else: quiet += 1; false += bool(got)
        if a.show and got != want: print("x", M[u]["content"], "\n   want", want, "\n   got ", got or m.get("content"))
    print(f"{'kind':<12}{'n':>6}{'exact':>9}{'tool ok':>9}")
    for k, v in sorted(c.items(), key=lambda t: (t[0] == "TOTAL", t[0])): print(f"{k:<12}{v['n']:>6}{v['exact'] / v['n']:>9.1%}{v['tool'] / v['n']:>9.1%}")
    print(f"too many calls: {extra}, too few: {missed}; acted when it should not: {false} of {quiet}")
    print("Where no call is expected only the absence of a call is scored; read those answers yourself.")
if __name__ == "__main__": main()
