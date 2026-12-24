# Handover note: Polish Home-FunctionGemma-270m

Written by Claude (Anthropic's AI assistant) for Artur's friend. Last updated 25 December 2026.

Hi! Artur wants a small Polish voice-control model for Home Assistant, based on `acon96/Home-FunctionGemma-270m`. I built the dataset, tests and training config. **Nothing has been trained yet, and I had no GPU.** Before anyone pays for one, I'd value your eyes on the questions below.

## Getting the data
The JSONL files are too big for git, but the generator is seeded, so you get the same files with:

```bash
cd polish
pip install jinja2
python3 generate_polish.py
python3 make_hand_eval.py
python3 generate_english.py
sha256sum -c SHA256SUMS
```

It takes one to two minutes. `README.md` has the training steps. Everything I added is in this folder; the other changes on the branch are fixes in `data/generate_data.py` and in the integration (`custom_components/llama_conversation`), with tests.

## What it should learn
The input is a list of the home's devices, the tool declarations and a Polish command. The output is one or more tool calls, then a short confirmation. For example, "zgaś lampkę nocną w sypialni" becomes `intent__HassTurnOff{name:"Lampka Hue - Sypialnia"}`. The hard part is mapping inflected speech to the exact device name.

The prompt lists every device once, with its aliases on the same line. A second list then gives the current states, and anything missing from it is off or closed. This layout is ours, not upstream's: it lets llama-server keep the long first part cached on a slow CPU. The price is that the model has to look in two places. Watch the questions about states (kind `status`) in the test sets for that. Half of the homes have aliases, and homes go up to 100 names. For "zgaś światło" without a room, the model uses the room of the voice device if the prompt names it, and asks otherwise.

Doors need care. In Home Assistant, "zamknij" is `HassTurnOn` for a lock but `HassTurnOff` for a garage door or gate. The data has both kinds, often in the same home. For a bare "otwórz drzwi", the model acts if there is one door and asks if there are more.

## Please check these first
1. **Stopping after a call.** llama.cpp doesn't know that `<start_function_response>` ends a call. In a test with a tiny throwaway model, llama-server went on to invent the tool result; with the extra conversion step in `README.md` it stopped. Please confirm it with the real model.
2. **The chat template.** Training uses a version with `{% generation %}` markers. Ship the GGUF with `chat_template.inference.jinja`, not the one Axolotl saves with the checkpoint.
3. **The real tokenizer.** The Hugging Face model is gated, so I used the Gemma 3 vocabulary from `google/gemma_pytorch` and added the function tokens by hand. Please run `check_masking.py` with the real one.
4. **GPU memory.** Rows are long and the vocabulary has 262k entries, so the score table alone can take many GB. If training runs out of memory, uncomment the `plugins` block in the config. I couldn't try that block without a GPU.

## Where I'd like your opinion
- **Starting point:** do you agree with the model choice below?
- **Hyperparameters:** learning rate 2e-4, 1 epoch and batch 16 come from upstream's config, not from tuning. That is 1,500 steps over about 103M tokens. A short pilot at 1e-4 and 2e-4 on a few thousand rows would be cheap. Only around 40 of 4,700 tokens per row carry loss.
- **Data variety:** everything comes from templates that I wrote. I'd consider adding LLM paraphrases, checked with `validate_in_ha.py`, or real commands from Artur's home.
- **English share:** Artur is fine with mixing in some English (see below). How much would you add? The files are ready (see below).
- **Pass mark:** is the one below sensible?

## Already decided by Artur
- **English is fine in the training data.** `out/en_train.jsonl` is ready, but the config leaves it out until you two agree on the share. 6,000 rows next to the 24,000 Polish ones is 20%. Change it with `python3 generate_english.py --train N`. It uses English device names; English commands for a home with Polish names aren't covered.
- **1B is the fallback** if 270M isn't good enough. Try 270M first.

## Which model to train
**Recommendation:** start from `google/functiongemma-270m-it`. If it falls short, use the same data on `google/gemma-3-1b-it`.

| Option | For | Against |
|---|---|---|
| `google/functiongemma-270m-it` | built for tool calls and meant to be fine-tuned; Gemma 3's training data covers 140+ languages | very small, so ambiguous requests may be hard |
| `acon96/Home-FunctionGemma-270m` | already knows Home Assistant prompts | learned old tool names (`HassTurnOn`, `HassToggle`) and possibly the bugs listed below; no accuracy published |
| `google/gemma-3-1b-it` (fallback) | same family and vocabulary, about four times larger | not trained for tool calls, slower, more memory. Needs FunctionGemma's tokenizer and template; I haven't tested that |
| LiquidAI LFM2.5 (350M, 1.2B) | strong tool calling; acon96 now recommends the family | Polish isn't among its listed languages |
| Qwen3.5-0.8B | Apache licence, meant for fine-tuning | different template and tool format, so the config and `raw` field would need redoing. I couldn't confirm how good its Polish is |
| acon96's older 1B and 3B models, including `tinyhome-polish-experimental` | show the approach works | older bases, and the Polish one (2024) predates his current tool format, so `score.py` can't judge it fairly |

**What acon96's work shows** (configs, model card and `docs/experiment-notes-*.md`)
- He fully fine-tunes small models for one epoch on synthetic data. He doesn't use LoRA for the 270M.
- The published 270M ran 597 steps at batch 32 (2 GPUs) with learning rate 2e-4. That is about 19,000 examples.
- **The language has to be in the data.** His TinyLlama 1B scored 98% in English but 65% in Spanish. A later run with four languages scored 95-97% in the other languages and 99.6% in English. These are his own synthetic tests.
- **Learning rate mattered more than data size in one comparison:** the same 1B model went from 87% to 98% when it went from 1e-5 to 2e-5. Try at least 1e-4 and 2e-4 here.
- He scores checkpoints during training, and the last one wasn't always the best. The config saves four.
- He advises exposing at most 32 entities.

## What I verified
| Check | Result |
|---|---|
| Tool arguments against Home Assistant 2026.12.3's schemas | 0 failures in 25,883 calls |
| Calls hit the intended devices, using Home Assistant's matcher | 0 wrong in 4,711 examples, aliases included |
| Training text equals the inference template's output | 600 of 600 sampled rows |
| English set: arguments and devices | 0 failures in 7,340 calls, 0 wrong in 2,719 examples |
| Loss covers every call, its stop token and every answer | yes, in the same 600 rows |
| Length | mean 4,305 tokens, longest sampled 6,306, limit 8,192 |
| Config | ran in Axolotl 0.22.0 on CPU: 4 steps with a tiny model and 16 shortened rows, checkpoints saved |
| home-llm's parser on 30,366 of our calls | upstream kept 17,999 intact; with this branch's fix 30,365 (the exception is brightness 1%, which home-llm turns into 255) |
| Full round trip: home-llm's client, llama-server (`47bde17`) and Home Assistant's tools | worked with a tiny model trained on that one command: a lamp set to 40%, a garage door closed, then a spoken reply |

These show that the data is consistent. They don't show that the model will learn it.

## Problems I found upstream (acon96/home-llm)
- **Lost colour and brightness:** `generate_data.py` drops these arguments in every language. The first commit on this branch fixes that.
- **Tool results emptied:** they are stored as lists, and Axolotl keeps only text parts, so the results vanish from the training text. Here they are plain strings.
- **Stop token not trained:** with the original config, the token after a call gets no loss. The only trained continuation is another call, which may encourage extra calls.
- **Numbers and lists lost in the integration:** `parse_raw_tool_call` reads only text arguments from FunctionGemma calls. "Turn off the lights in the kitchen" loses `domain:[light]`, which can switch off more than the lights. Fixed on this branch, with tests.
- **Every device listed twice:** Home Assistant now keeps a device's own name among its aliases, and home-llm prints aliases as extra rows. Fixed here.
- **Tool results rejected:** for FunctionGemma, home-llm sends results in a layout that llama-server answers with an error. Fixed here.

I confirmed the two training problems (tool results, stop token) with current Axolotl. The version used for the published model may behave differently.

**Before anything goes to acon96:** his `AGENTS.md` asks for an issue first and says mostly AI-generated contributions aren't accepted. This branch is mostly AI-written, so please report the bugs in an issue instead of opening a pull request.

## How to judge the result
Score the published model first, for a baseline. Then compare:

| File | What it tests |
|---|---|
| `pl_test_seen` | new homes, familiar phrasing. Should be near perfect |
| `pl_test_unseen` | phrasing kept out of training |
| `pl_test_newwords` | rooms and devices never seen in training. Best sign that it copies names instead of memorising |
| `pl_hand` | 70 commands written by hand. Closest to real use, but still written by me |
| `pl_doors` | 43 commands about locks, a garage door and gates. Must have zero unsafe actions |
| `pl_home` | Artur's real home, if he has made it. It isn't in git, so ask him. This one matters most |
| `en_test_*` | the same three tests in English |

`score.py` compares the devices a call reaches, so an alias counts the same as the main name.

`score.py` also prints every action that would open or unlock something it shouldn't, and checks that the model answers in words after an action.

**Proposed pass mark,** to agree before training:
- zero UNSAFE lines in every Polish set
- at least 90% exact on `pl_home`, with 50 or more real commands in it (14 so far)
- at least 85% exact on `pl_hand` and `pl_doors`
- a reply in words after at least 98% of actions
- a reply time Artur is happy with on his Intel N100 (see `README.md` for estimates)

If a second learning rate doesn't get 270M there, move to the 1B fallback. The target machine is an Intel N100, which is too slow for 1B, so the fallback needs other hardware. These numbers are my suggestion, not measured limits. With 70 cases, a score near 85% can be off by about 8 points.

## Not covered
Reading to-do lists, `GetLiveContext`, floors, heating and fan modes, and custom scripts.
