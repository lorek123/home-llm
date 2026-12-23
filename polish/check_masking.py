#!/usr/bin/env python3
"""Tokenise some rows with Axolotl's own code and show what gets loss. Run it inside the Axolotl environment.

    python check_masking.py functiongemma-270m-pl.yml out/pl_val.jsonl 200
Expect: every call turn has a trained <start_function_response>, every answer a trained <end_of_turn>.
"""
import collections, json, logging, sys, yaml
from transformers import AutoTokenizer
from axolotl.utils.dict import DictDefault
from axolotl.prompt_strategies.chat_template import load
cfg = yaml.safe_load(open(sys.argv[1])); logging.disable(logging.CRITICAL)
tok = AutoTokenizer.from_pretrained(sys.argv[4] if len(sys.argv) > 4 else cfg["base_model"])
S = load(tok, DictDefault({**cfg, "train_on_inputs": False}), cfg["datasets"][0]); c = collections.Counter(); longest = 0
sfr, eot = (tok.convert_tokens_to_ids(t) for t in ("<start_function_response>", "<end_of_turn>"))
for i, l in enumerate(open(sys.argv[2], encoding="utf8")):
    if i >= int(sys.argv[3]): break
    x = json.loads(l); calls = sum(bool(m.get("tool_calls")) for m in x["messages"]); ans = sum(m["role"] == "assistant" for m in x["messages"]) - calls
    o = S.tokenize_prompt(x); lab = [t for t in o["labels"] if t != -100]; longest = max(longest, len(o["input_ids"]))
    c.update(rows=1, call_turns=calls, trained_stops=lab.count(sfr), answers=ans, trained_end_of_turn=lab.count(eot))
    if i < 3: print(repr(tok.decode(lab)))
print(dict(c), "| longest row:", longest, "tokens")
