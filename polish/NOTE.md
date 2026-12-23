# Handover note: Polish Home-FunctionGemma-270m

Written by Claude (Anthropic's AI assistant) for Artur's friend, 23 December 2026.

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

It takes one to two minutes. `README.md` has the training steps. Everything I added is in this folder; the only other change on the branch is the fix in `data/generate_data.py`.

## What it should learn
The input is a list of the home's devices, the tool declarations and a Polish command. The output is one or more tool calls, then a short confirmation. For example, "zgaś lampkę nocną w sypialni" becomes `intent__HassTurnOff{name:"Lampka Hue - Sypialnia"}`. The hard part is mapping inflected speech to the exact device name.

## Please check these first
1. **Stopping after a call.** The model should emit `<start_function_response>` once its calls are done. llama.cpp's built-in list of stop tokens (`llama-vocab.cpp`, master on 23 December) doesn't include it. If the GGUF metadata doesn't either, the model may go on to invent a tool result. `score.py` sends it as a stop string; I haven't confirmed that home-llm does.
2. **The chat template.** Training uses a version with `{% generation %}` markers. Ship the GGUF with `chat_template.inference.jinja`, not the one Axolotl saves with the checkpoint.
3. **The real tokenizer.** The Hugging Face model is gated, so I used the Gemma 3 vocabulary from `google/gemma_pytorch` and added the function tokens by hand. Please run `check_masking.py` with the real one.

## Where I'd like your opinion
- **Starting point:** `google/functiongemma-270m-it` (current config) or acon96's fine-tune? His generator uses older tool names, without the prefix Home Assistant uses now.
- **Hyperparameters:** learning rate 2e-4, 1 epoch and batch 16 are upstream's values, not tuned. That is 1,500 steps over about 100M tokens. Only around 40 of 4,200 tokens per row carry loss.
- **Data variety:** everything comes from templates that I wrote. I'd consider adding LLM paraphrases, checked with `validate_in_ha.py`, or real commands from Artur's home.
- **English share:** Artur is fine with mixing in some English (see below). How much would you add? The files are ready (see below).
- **1B fallback:** what `pl_hand` score would make you stop tuning 270M and switch, and which 1B base would you pick?

## Already decided by Artur
- **English is fine in the training data.** `out/en_train.jsonl` is ready, but the config leaves it out until you two agree on the share. 6,000 rows next to the 24,000 Polish ones is 20%. Change it with `python3 generate_english.py --train N`. It uses English device names; English commands for a home with Polish names aren't covered.
- **1B is the fallback** if 270M isn't good enough. Try 270M first. `acon96/tinyhome-polish-experimental` is an existing 1B Polish model, so it's worth scoring as a second baseline. The commands, tool schemas and expected calls carry over to another model. The chat template, the config and the `raw` field in tool messages are specific to FunctionGemma and would need replacing.

## What I verified
| Check | Result |
|---|---|
| Tool arguments against Home Assistant 2026.12.3's schemas | 0 failures in 26,928 calls (train and generated tests) |
| Calls hit the intended devices, using Home Assistant's matcher | 0 wrong in 4,731 examples |
| Training text equals the inference template's output | 3,000 of 3,000 sampled rows |
| English set: arguments and devices | 0 failures in 7,456 calls, 0 wrong in 2,609 examples |
| Loss covers every call, its stop token and every answer | yes, in the same 3,000 rows |
| Length | mean 4,194 tokens, longest sampled 5,741, limit 8,192 |
| Config | accepted by Axolotl 0.22.1.dev0's schema |

These show that the data is consistent. They don't show that the model will learn it.

## Problems I found upstream (acon96/home-llm)
- **Lost colour and brightness:** `generate_data.py` drops these arguments in every language. The first commit on this branch fixes that.
- **Tool results emptied:** they are stored as lists, and Axolotl keeps only text parts, so the results vanish from the training text. Here they are plain strings.
- **Stop token not trained:** with the original config, the token after a call gets no loss. The only trained continuation is another call, which may encourage extra calls.

I confirmed the last two with current Axolotl. The version used for the published model may behave differently.

**Before anything goes to acon96:** his `AGENTS.md` asks for an issue first and says mostly AI-generated contributions aren't accepted. This branch is mostly AI-written, so please report the bugs in an issue instead of opening a pull request.

## How to judge the result
Score the published model first, for a baseline. Then compare:

| File | What it tests |
|---|---|
| `pl_test_seen` | new homes, familiar phrasing. Should be near perfect |
| `pl_test_unseen` | phrasing kept out of training |
| `pl_test_newwords` | rooms and devices never seen in training. Best sign that it copies names instead of memorising |
| `pl_hand` | 70 commands written by hand. Closest to real use, but still written by me |
| `pl_home` | Artur's real home, if he has made it. It isn't in git, so ask him. This one matters most |
| `en_test_*` | the same three tests in English |

Besides accuracy, watch the "acted when it should not" line. The model can unlock doors and open the garage.

## Not covered
Reading to-do lists, `GetLiveContext`, floors, heating and fan modes, and custom scripts.
