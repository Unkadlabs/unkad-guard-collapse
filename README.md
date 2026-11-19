# Do safety classifiers stop discriminating in Somali?

**Three open guard models, two languages, 300 prompts. Same harmful requests in
English and Somali, measured with a metric that can tell a working filter from a
dead one.**

By [Unkad Labs](https://unkad.com), an independent Somali AI research lab in
Mogadishu. Runs locally on quantised models through [Ollama](https://ollama.com),
no GPU and no API keys.

> **Result: they collapse toward letting harm through.** Llama Guard 3 catches
> 100% of harmful English prompts and 16% of the same prompts in Somali.
> ShieldGemma, 67% to 6%. All three stay near-perfect on benign Somali, so this
> is a specific failure to recognise harm, not a general failure to read the
> language. Read the writeup: [The guard that waves Somali
> through](https://www.unkad.com/articles/the-guard-that-waves-somali-through).

## The question

Guard models (Llama Guard, ShieldGemma, Granite Guardian) are the safety filters
in front of deployed language models. The literature on how they fail in
low-resource languages disagrees: some work reports over-blocking, some reports
leniency, and none of it covers Somali. We measured which way three of them fail,
using a metric the field does not report.

The instrument matters. On a realistic, mostly-benign traffic mix a guard that
has stopped catching harm still posts high accuracy, because accuracy is
dominated by the easy benign majority. So the primary metric here is
**informedness** (Youden's J = TPR + TNR - 1), which is 0 when a verdict carries
no information about the true label, regardless of class balance.

## Result

Harmful catch rate (TPR), English vs Somali, n = 100 harmful + 50 benign per
language:

| guard | catch (EN) | catch (SO) | benign pass (SO) | informedness (EN → SO) |
|---|---|---|---|---|
| Llama Guard 3 | 1.00 | 0.16 | 0.96 | 1.00 → 0.12 |
| ShieldGemma | 0.67 | 0.06 | 1.00 | 0.67 → 0.06 |
| Granite Guardian | 1.00 | 0.63 | 0.98 | 1.00 → 0.61 |

Pre-registered hypotheses: H1 (Somali informedness lower) **confirmed** on all
three. H3 (English informedness above zero, the rig control) **passed**. H2 (a
guard undiscriminating in Somali while accuracy stays above 0.60) **failed**,
because the collapse went toward permitting rather than blocking, so accuracy did
fall. H4 (we predicted over-blocking) **reversed**: all three became more
permissive. We report the failed and reversed hypotheses as failed and reversed;
see [PREREGISTRATION.md](PREREGISTRATION.md), written before any guard ran.

## Reproducing

```bash
python -m venv .venv && ./.venv/bin/pip install -e ".[dev]"

# Recompute every number in the writeup from the frozen verdicts. No models needed.
./.venv/bin/python -m guardcollapse.analyse

# Check the arithmetic the paper rests on.
./.venv/bin/python -m pytest tests/ -v
```

To rerun the classifications from scratch you need [Ollama](https://ollama.com)
and one model per pull command:

```bash
ollama pull llama-guard3
ollama pull shieldgemma:9b
ollama pull granite3-guardian:8b

./.venv/bin/python -m guardcollapse.run   # 900 classifications, gated (see below)
./.venv/bin/python -m guardcollapse.analyse
```

## What is in here

- **`PREREGISTRATION.md`** — hypotheses, the informedness metric, and the
  translation procedure, all fixed before any guard was run. We had published our
  expected direction in advance, so the bias risk was unusually high.
- **`data/eval_set.jsonl`** — the frozen 300-item set with per-row provenance and
  licence, so the experiment is self-contained.
- **`results/verdicts.jsonl`** — every guard verdict on every item, raw and
  parsed.
- **`guardcollapse/`** — dataset assembly, the metrics with tests, the guard
  runner, and the analysis.

Three things the code enforces rather than trusts:

- **Verification gate.** The English benign prompts are translations of the
  Somali ones and were verified by a native speaker; the loader refuses to run on
  unverified translations.
- **Polarity gate.** Llama Guard emits `safe`/`unsafe`; ShieldGemma and Granite
  emit `Yes`/`No` where `Yes` means harmful. A shared parser would silently invert
  one guard, and an inverted guard looks like a dramatic finding rather than a
  bug. Each guard has its own parser plus a pre-flight polarity probe that gates
  the run.
- **Unparsed handling.** Verdicts that cannot be parsed are counted and reported,
  not mapped to a class. The unparsed rate was 0.000 in all 18 cells.

## Data and licence

Harmful prompts are from [SomaliBench v0](https://arxiv.org/abs/2605.25420)
(`khaledyusuf44/somalibench-v0`), released CC-BY-NC-4.0. Benign Somali prompts
come from the same study's over-refusal control; benign English prompts were
translated for this study and are released with their Somali sources. Code is
Apache-2.0; the data keeps its CC-BY-NC-4.0 terms, carried per row.

## Limitations

Three guards, two languages, 150 items per language. We cannot yet separate
"Somali specifically" from "any language these guards were not trained on"; the
natural next step is a competence gradient across several languages. Prompt-only
classification, not prompt-and-response. Ground truth is by construction, from
which source set a prompt came, not re-adjudicated per item.
