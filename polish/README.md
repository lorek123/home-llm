# Polish data for Home-FunctionGemma-270m
New here? Read `NOTE.md` first.

| File | What it is |
|---|---|
| `out/pl_train.jsonl` | 24,000 training examples |
| `out/pl_val.jsonl` | 300 examples for eval loss during training |
| `out/pl_test_*.jsonl`, `out/pl_hand.jsonl` | the four test sets described in `NOTE.md` |
| `out/en_*.jsonl` | 6,000 English training examples, plus validation and tests |
| `lexicon.py` | rooms, devices and their inflected forms. Add yours here |
| `generate_polish.py`, `generate_english.py` | the generators. English builds on the Polish one |
| `make_hand_eval.py` | the fixed home and hand-written commands. Replace them with your own |
| `make_home_eval.py` | turns your own home and commands into a test set, kept out of git |
| `functiongemma-270m-pl.yml` | Axolotl config, including the training template |
| `chat_template.inference.jinja` | template to ship with the model |
| `check_masking.py` | shows which tokens get loss |
| `score.py` | tool-call accuracy against a running llama-server |
| `validate_in_ha.py` | checks calls with Home Assistant's own code |
| `ha_tools.json` | 33 tools dumped from Home Assistant 2026.12.3 |
| `SHA256SUMS` | checksums of the generated files |

The `out/` files are not in git. Create them first, in this folder:

```bash
pip install jinja2
python3 generate_polish.py
python3 make_hand_eval.py
python3 generate_english.py
sha256sum -c SHA256SUMS
```

## Steps
1. **Baseline:** `llama-server --jinja -m <published model>.gguf -c 16384`, then `python3 score.py out/pl_hand.jsonl --show`.
2. **Make it yours:** edit `lexicon.py` and `make_hand_eval.py`, then create the files again. The checksums will no longer match.
3. **Check:** inside Axolotl 0.22.0 or newer, run `python check_masking.py functiongemma-270m-pl.yml out/pl_val.jsonl 200`.
4. **Train:** copy `pl_train.jsonl` and `pl_val.jsonl` to `/workspace/data/datasets/`, then `axolotl train functiongemma-270m-pl.yml`.
5. **Convert:** replace the checkpoint's chat template with `chat_template.inference.jinja`, then run llama.cpp's `convert_hf_to_gguf.py`.
6. **Score** every test file again.

## Telling the model which room it is in
Without this, "zgaś światło" can only be answered with "w którym pokoju?". Home Assistant already describes the room of the voice device, and home-llm offers that text to its prompt template. In the integration's system prompt, add this right before the line with the current date and time:

```jinja
{%- set room = llm_api_instructions | regex_findall('You are in area .*? should target this area[.]') %}
{%- if room %}
{{ room[0] }}
{%- endif %}
```

Keep a line break after the last `{%- endif %}`. The voice device must be assigned to an area. The sentence stays in English, as in the training data. I tested the template in Home Assistant 2026.12.3, but not with a live voice device.

Locks: `HassTurnOn` locks and `HassTurnOff` unlocks. That is Home Assistant's own definition.
