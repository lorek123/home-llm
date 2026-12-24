# Polish data for Home-FunctionGemma-270m
New here? Read `NOTE.md` first.

| File | What it is |
|---|---|
| `out/pl_train.jsonl` | 24,000 training examples |
| `out/pl_val.jsonl` | 300 examples for eval loss during training |
| `out/pl_test_*.jsonl`, `out/pl_hand.jsonl`, `out/pl_doors.jsonl` | the test sets described in `NOTE.md` |
| `out/en_*.jsonl` | 6,000 English training examples, plus validation and tests |
| `lexicon.py` | rooms, devices and their inflected forms. Add yours here |
| `generate_polish.py`, `generate_english.py` | the generators. English builds on the Polish one |
| `make_hand_eval.py` | two fixed homes with hand-written commands: everyday use, and doors and gates |
| `make_home_eval.py` | turns your own home and commands into a test set, kept out of git |
| `functiongemma-270m-pl.yml` | Axolotl config, including the training template |
| `chat_template.inference.jinja` | template to ship with the model |
| `check_masking.py` | shows which tokens get loss |
| `score.py` | accuracy, unsafe actions, replies after an action and speed, against a running llama-server |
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
1. **Baseline, on the machine that will run it at home:** `llama-server --jinja --special --skip-chat-parsing --swa-full -np 1 -m <published model>.gguf -c 16384`, then `python3 score.py out/pl_hand.jsonl --show`. It also prints reply times. If they are too long, expose fewer entities or tools and decide that before training.
2. **Make it yours:** edit `lexicon.py` and `make_hand_eval.py`, then create the files again. The checksums will no longer match.
3. **Check:** inside Axolotl 0.22.0 or newer, run `python check_masking.py functiongemma-270m-pl.yml out/pl_val.jsonl 200`.
4. **Train:** copy `pl_train.jsonl` and `pl_val.jsonl` to `/workspace/data/datasets/`, then `axolotl train functiongemma-270m-pl.yml`.
5. **Convert** with a current checkout of llama.cpp, in its root folder:

```bash
cp chat_template.inference.jinja CHECKPOINT/chat_template.jinja   # from this folder
cp BASE_MODEL/tokenizer.model CHECKPOINT/                         # transformers 5 doesn't save it, the converter wants it
python convert_hf_to_gguf.py CHECKPOINT --outfile raw.gguf --outtype f16
python gguf-py/gguf/scripts/gguf_new_metadata.py --special-token eot "<start_function_response>" raw.gguf home-functiongemma-270m-pl.gguf
llama-quantize home-functiongemma-270m-pl.gguf home-functiongemma-270m-pl-q8.gguf Q8_0      # optional, smaller; score it too
```

6. **Serve:** `llama-server --jinja --special --skip-chat-parsing --swa-full -np 1 --alias home-functiongemma-270m-pl -m home-functiongemma-270m-pl.gguf -c 16384`. When it loads, `<start_function_response>` must appear under "EOG tokens".
7. **Score** every test file again.

## Connecting it to home-llm
1. **Install the integration from this branch.** The upstream version drops numbers and lists from FunctionGemma calls, lists every device twice in current Home Assistant, and sends llama-server tool results that it rejects.
2. **Add it as a "llama.cpp server" backend** and keep `home-functiongemma` in the model name (the `--alias` above does that). home-llm uses the name to pick the right settings when you add the model.
3. **Check those settings:** tool call prefix `<start_function_call>`, suffix `<end_function_call>`, in-context examples off, tool response as string on. An entry made before this branch keeps its old settings, so add the model again.
4. **In "Extra request parameters",** add `stop` with the value `["<start_function_response>", "<end_of_turn>"]`. Otherwise these markers end up in the spoken reply.

Why the server options matter:
- `--special` keeps the call markers in the text. Current llama.cpp doesn't turn FunctionGemma calls into structured tool calls, so home-llm looks for the markers.
- `--swa-full` keeps the whole prompt cached. Without it, one changed device state made llama-server read all 5,400 tokens again.
- `-np 1` keeps a single conversation slot, so the cache isn't split.
- `--skip-chat-parsing` goes with our chat template. Without it, llama-server refuses replies that contain a call.

## Running on a small CPU (Intel N100)
Measured with a random-weight model of the 270M's size and a real home's prompt (5,388 tokens), on two 2.3 GHz Xeon cores limited to the N100's instruction set. The N100 itself has not been timed.

| Q8_0, with `--swa-full` | Time to a finished reply of 30 tokens |
|---|---|
| First command after a restart | 21 s |
| Another command, nothing changed | 1.1 s |
| After the first sensor in the list changed | 10 s (22 s without `--swa-full`) |
| The same, if sensors come last in the prompt | 3.8 s |

- Everything after the first changed row is read again, so hide sensors nobody asks about. Fewer tools only help the first command.
- Q8_0 is half the size of f16. Q4_0 read the prompt about 25% faster than Q8_0, but score it before using it.
- The 1B fallback has about seven times more to compute per token, so it is not realistic on this CPU.

## Versions
Checked on 24 December 2026. Install `axolotl==0.22.0` and let it choose the rest (transformers 5.27.0, trl 1.19.0, torch below 2.16). Upgrading those separately breaks its pins. For llama.cpp I used commit `47bde17`.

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
