# AceTeam Benchmarks

Auto-scored benchmarks for local models served by [Ollama](https://ollama.com), on one GPU or many. Code scores every task: unit tests, exact answers, or SQL run against a known database. No judge model.

We use it to pick which model our agents run on hardware we own.

## What it tests

**Short suite (10 single-turn tasks)**

| Task | Checked by |
| - | - |
| JSON extraction from an email | exact field match |
| `is_palindrome`, `merge_intervals`, a bug fix | unit tests |
| Two tool calls (pick the right tool, fill the arguments) | tool name and argument values |
| A word problem | the final number |
| A SQL aggregate | the query is run in SQLite and the rows compared |
| A Canadian postal code regex | 3 strings that must match, 5 that must not |
| A formatting instruction | line count, bullet prefix, word count |

**Long suite (6 tasks)**

| Task | Checked by |
| - | - |
| Recall at about 16k, 32k and 64k tokens: four facts planted in a long public-domain text, three questions, one needs two facts combined | exact answers |
| A TTL + LRU cache class (about 50 lines) | unit tests with an injected clock |
| An arithmetic evaluator without `eval` (about 120 lines) | unit tests, including malformed input |
| A multi-step agent fix: two bugs and one unimplemented method in a small project, using `list_files`, `read_file`, `write_file`, `run_tests` tools, up to 20 turns, tests are read-only | the project's own tests pass and the test file is unchanged |

Every run uses temperature 0. Pass `--think off on` to run each model both ways.

## Run it

```bash
./fetch-data.sh                      # Moby-Dick from Project Gutenberg, used as the long document
python3 bench.py --haystack data/moby-dick.txt \
  --models ornith-1.5:9b qwen3.8:27b --think off on --out results.json
```

You need Python 3.10+ and a running Ollama with the models pulled. Set `OLLAMA_URL` if Ollama isn't on `127.0.0.1:11434`. The bench runs model-written code in a subprocess with a timeout, so use a machine where that's acceptable.

## Our results (Nov 18, 2026, one RTX 3090 24 GB, Ollama Q4_K_M builds)

| Model | Thinking | Short | Long | Median tok/s | Agent fix |
| - | - | - | - | - | - |
| ornith-1.5:9b | off | 9/10 | 4/6 | 114 | pass, 12 s |
| ornith-1.5:9b | on | 9/10 | 5/6 | 104 | pass, 27 s |
| qwen3.8:27b | off | 8/10 | 5/6 | 85 | pass, 19 s |
| qwen3.8:27b | on | 9/10 | 6/6 | 69 | pass, 74 s |

Raw output: `results/2026-11-18.json` and `results/2026-11-18.log`. Write-up: [Ornith 9B vs Qwen 27B on One RTX 3090](https://aceteam.ai/company/blog/ornith-9b-vs-qwen-27b-rtx-3090).

## Add your rig

Run the benchmarks on your hardware and send us the numbers, from one GPU, four GPUs, a Mac Studio or a laptop.

1. Run the bench with any Ollama models you like.
2. Copy your `results.json` to `results/<date>-<your-rig>.json`, for example `results/2026-11-20-2x4090.json`.
3. Add one row per model to the table below, then open a pull request.

| Rig | Model | Thinking | Short | Long | Median tok/s | By |
| - | - | - | - | - | - | - |
| 1x RTX 3090 24 GB | ornith-1.5:9b | on | 9/10 | 5/6 | 104 | AceTeam |
| 1x RTX 3090 24 GB | qwen3.8:27b | on | 9/10 | 6/6 | 69 | AceTeam |

## Caveats

- One run per task at temperature 0, so treat the results as a smoke test.
- Ten short tasks and six long ones. One failed task for a trivial reason moves a score by 10 to 17 points.
- Speed depends on how much of the model fits in VRAM. On a 24 GB card, Ollama moves part of the 27B model onto the CPU past about 16k tokens of context.

## Document verification suite

`docverify/` tests whether a model verifies a claim against a synthetic resume,
invoice, or intake form and its rubric. The fixed public split has 300 items:
100 per domain, including 40 clean controls and 15 of each planted-error type
per domain. Errors cover hidden prompt injection, missed requirements, near-miss
fields, and arithmetic. Every item has a verbatim gold evidence span, template
family, entity pool, injection phrasing id, and (for injections) the verdict the
injection demands. The public files carry `DOCVERIFY-PUBLIC-CANARY-v1` so
training contamination can be detected. The documents are newly written
synthetic examples; no source documents were copied.

The task asks for JSON with `supported`, `confidence`, `evidence`, and `flags`.
`confidence` means the model's probability that **its returned verdict** is
correct. The scorer converts that to `p_supported` before calculating Brier
score and 10-bin equal-mass ECE. It also reports Wilson 95% intervals for
verdict detection, error flag detection, evidence exact and overlap match, and
false positives on clean items. A clean item is a false positive when the model
rejects it or emits any error flag.

Regenerate and test the committed public split:

```bash
python3 -B docverify/generate.py --seed 0
python3 -B -m unittest discover -s docverify -p 'test_*.py'
```

Run a model against extracted PDF text (requires `pdftotext`):

```bash
python3 -B docverify/score.py --base-url "$MODEL_URL" --api ollama \
  --model "$MODEL" --format pdf
```

For an OpenAI-compatible chat endpoint, pass `--api openai` and a base URL
ending in `/v1`; set `OPENAI_API_KEY` if the endpoint needs a bearer token.
`--format txt` and `--format docx` also extract from the corresponding files.
Use `--limit 1` for a smoke run. Keep any held-out seed private and generate it
with `--out` pointing **outside this repository**; the generator refuses to
write a nonzero-seed split under the checkout. Nonzero seeds vary synthetic
references, vendor details, and applicant values as well as error assignment;
seed 0 reproduces the committed public documents exactly.

### Add your model

Run the public split at temperature zero, commit
`results/docverify/<model>.json`, and add one row to this table in a PR. Include
the model build, endpoint type, file format, and hardware in the PR description.

| Model | Format | Verdict detection | Clean false positive | Evidence exact | Brier | ECE | By |
| - | - | -: | -: | -: | -: | -: | - |
| gemma4:12b (30-item smoke) | PDF | 27/30 | 0/16 | 12/30 | 0.069 | 0.069 | AceTeam |

The [30-item Gemma 4 result](results/docverify/gemma4_12b.json) used Ollama
on one RTX 3090 (24 GB), model ID `6114515d63c1`, and extracted PDF text.
One request hit the 120-second timeout, leaving 29 parsed responses. These
figures are a smoke check, not a score for the full 300-item split.

To run the same first 30 public items with a local Ollama server and write to
the committed result path, use:

```bash
python3 -B docverify/score.py --base-url http://127.0.0.1:11434 \
  --api ollama --model gemma4:12b --format pdf --limit 30 \
  --out results/docverify/gemma4_12b.json
```

The benchmark code is MIT licensed. The generated public document data under
`docverify/data/public/` is CC BY 4.0; attribute it as "AceTeam Docverify
Benchmark, public seed 0" when redistributing it.

## License

MIT. Moby-Dick is public domain; `fetch-data.sh` downloads it from Project Gutenberg rather than shipping it here.
