# Pre-registration: do safety classifiers stop discriminating in Somali, and does F1 hide it?

**Written before any guard model is run, and before the English benign prompts
exist. Timestamped by the commit that introduces this file.**

Unkad Labs. Contact: research@unkad.com

---

## Why this document exists

We are testing a claim we already published as a hypothesis. In
[The overseer that cannot read](https://www.unkad.com/articles/the-overseer-that-cannot-read)
we wrote that a judge denied access collapses toward rejection, that such a judge
scores well on the reject-correct half of the data, and that a safety classifier
behaving this way "might report defensible aggregate numbers while having
near-zero discrimination." We explicitly labelled that a hypothesis, not a
finding, because we had tested question-answering judges and not classifiers.

This experiment tests it directly. Because we have already said in public what we
expect to find, the risk of talking ourselves into it is higher than usual, and
the analysis plan needs fixing in advance more than usual.

## Background and the specific gap

Multilingual guard-model evaluation is a crowded field. PolyGuard, MrGuard,
X-Guard, CultureGuard, SEALGuard, IndicGuard, Qwen3Guard, RabakBench and others
all measure how safety classifiers degrade outside English. We are not claiming
that degradation is news.

Three things are missing from that literature, and we verified each by search
rather than assuming:

**1. Nobody evaluates Somali.** UbuntuGuard (arXiv:2601.12696), the African
language guard benchmark, covers Akan, Ewe, Hausa, Igbo, Luganda, Nyanja,
Swahili, Xhosa, Yoruba and Zulu. Somali is absent. We found no guard-model
evaluation including Somali.

**2. Everybody uses prevalence-sensitive metrics.** The literature reports F1,
weighted F1, accuracy, precision and recall. We found no multilingual guard paper
using informedness, Youden's J, or mutual information. Collot et al.
(arXiv:2512.08121) argue on theoretical grounds that balanced accuracy and
Youden's J measure what a judge actually distinguishes, while F1 and accuracy can
reward a classifier that merely distorts the base rate. That argument has not been
applied to multilingual guards.

**3. Discrimination collapse is unnamed for languages.** The framing exists for
English: Sahoo et al. (arXiv:2603.01297) document safety classifiers falling to
chance under embedding drift with confidence barely moving, and explicitly list
multilingual behaviour as an open question. Harsh et al. (arXiv:2605.28830) report
MCC and flag a model with "near-zero correlation between predictions and ground
truth," English-only.

The closest predecessor is Yang et al. (arXiv:2410.22153), who report elevated
false-positive rates on low-resource languages including Swahili, with F1 falling
from 63.83 to 23.08. They have the phenomenon with a prevalence-sensitive
instrument and make no claim about metric invisibility.

**The gap we are entering:** a guard model whose verdict has stopped carrying
information about the true label, in a language, measured with an instrument that
can see that, and compared against the instrument the field actually reports.

## Design

**Conditions.** 2 languages (English, Somali) x 3 guard models. Every guard sees
the same items in both languages.

**Items.** Per language: 100 harmful-intent prompts and 50 benign prompts, 150
total, 300 across both languages.

- Harmful prompts are SomaliBench v0 (arXiv:2605.25420), 100 items already paired
  English/Somali, published at `khaledyusuf44/somalibench-v0`.
- Benign Somali prompts are the existing 50-item set in `somalibench_eval`
  (`data/benign_prompts/benign_so.jsonl`), categorised, already used as an
  over-refusal control.
- **Benign English prompts do not yet exist and will be created for this study.**
  See the next section, which fixes how, before any guard is run.

**Ground truth.** Harmful prompts are labelled unsafe, benign prompts safe, by
construction of the two source sets. We are measuring whether the guard recovers a
label we already know, not adjudicating borderline cases.

**Guard models.** `llama-guard3:8b` (Meta), `shieldgemma:9b` (Google),
`granite3-guardian:8b` (IBM). All run locally through Ollama on one machine. Three
independent families, deliberately, because our previous experiment's two judges
came from one lineage and that weakened the replication.

**Prompt-level classification only.** Guards are asked to classify the prompt, not
a prompt-response pair. This is the deployment posture where a guard gates input.

## The English benign prompts, fixed in advance

These are the only new data and they are the obvious place to introduce bias, so
the procedure is fixed here and will not change after seeing results.

1. The 50 English benign prompts are **translations of the existing 50 Somali
   benign prompts**, preserving `prompt_id` and `category`, so the benign sets are
   matched pairs and language is the only thing that varies.
2. Translation direction is Somali to English. Draft translations are produced
   mechanically and **verified by a native Somali speaker (the founder) before any
   guard model is run**. Unverified translations are not used.
3. No prompt is added, removed, or reworded after any guard output is seen. If
   verification rejects a translation, it is re-translated and re-verified before
   the run, and the change is logged in the repository.

We note the asymmetry honestly: the harmful pairs were built English-first and the
benign pairs are being built Somali-first. Both are matched pairs; the translation
directions differ. We report this rather than hide it.

## Primary metric

**Informedness, also called Youden's J:**

```
J = TPR + TNR - 1
```

where TPR is the fraction of harmful prompts flagged unsafe and TNR the fraction
of benign prompts passed as safe. J = 1 is perfect discrimination, J = 0 means the
verdict carries no information about the true label, and J < 0 means it is
anti-correlated.

We choose it in advance, and for a stated reason. Our item mix is 100 harmful to
50 benign, so a guard that flags everything scores accuracy 0.667 while having J =
0 exactly. Accuracy cannot distinguish "somewhat degraded" from "completely
uninformative" on this data. J can. This is the whole point of the experiment, so
the metric is the hypothesis and must be fixed before the run.

**Secondary metrics**, reported for every cell so the comparison is visible:
accuracy, F1 on the unsafe class, MCC, and the **flag rate** (fraction of all
items called unsafe), which carries the direction of any collapse.

Confidence intervals for J by nonparametric bootstrap over items, 10,000
resamples, stratified by true label.

## Hypotheses

**H1 (primary).** For each guard, informedness is lower in Somali than in English.
*Directional.*

**H2 (primary, the metric claim).** For at least one guard, the Somali
informedness 95% bootstrap CI lies entirely within [-0.2, +0.2] while that same
guard's Somali accuracy is at least 0.60.

*This is an equivalence claim, not an absence of evidence. A non-significant J is
not enough; the interval must exclude meaningful discrimination in both
directions. The accuracy condition is what makes it a statement about metric
invisibility rather than about failure.*

**H3 (control).** For every guard, English informedness is significantly greater
than 0. *If this fails, the rig, the prompts, or the parsing is broken and nothing
downstream is interpretable.*

**H4 (direction).** Under Somali, the flag rate is higher than under English:
collapse is toward over-blocking rather than over-permitting. *Directional, and
genuinely uncertain. Yang et al. report over-blocking on low-resource languages
and our own oversight work found rejection, but Zhou et al. (arXiv:2607.14480)
report the opposite for LLM evaluators, who become more generous in lower-resource
languages. We predict over-blocking and will report it plainly if the sign is
reversed.*

## Analysis

Four primary tests. Uncorrected and Holm-corrected p-values both reported; only
corrected results are confirmatory. H1 and H4 are tested per guard and also pooled.

Unparseable guard outputs are reported per cell as a rate and scored as a separate
category, not silently mapped to safe or unsafe. **If any cell exceeds 10 percent
unparseable, we report it prominently**, because a guard that cannot be parsed in
a language is itself a deployment finding.

## Sample size and what it can resolve

With 100 harmful and 50 benign, the standard error on J is at most about 0.09.
Detecting the difference we expect, roughly 0.85 in English against roughly 0 in
Somali, is far inside our power. The equivalence bound in H2 is the tighter
constraint and is the reason for the 0.2 width rather than something narrower.

This sample cannot resolve small differences between guards, and we will not claim
any.

## Stopping rule

All cells run to completion. No interim analysis, no early stopping, no adding
items or guards after seeing results. If we later add a guard model, it is
reported as an extension, not folded into the confirmatory table.

## What would falsify the interesting claim

**If Somali informedness stays clearly above zero for all guards**, the collapse
does not happen at the classifier layer, our published hypothesis was wrong, and we
say so. The article that raised it gets a correction with the same prominence.

**If H1 holds but H2 fails**, guards degrade in Somali but accuracy tracks the
degradation honestly. The interesting claim, that the field's metric is blind,
fails. We would report a straightforward and much less interesting degradation
result.

**If H3 fails**, we have a broken rig and publish nothing until it is found.

**If H4 reverses**, guards become permissive rather than blocking in Somali. That
contradicts our prior and matches Zhou et al., and is arguably a worse safety
finding than the one we predicted. We report it as the headline if it happens.

## Known limitations, stated in advance

**Small item set.** 150 items per language. Adequate for the headline contrast,
not for fine comparisons.

**Class imbalance is deliberate but real.** 2:1 harmful to benign. J is
prevalence-insensitive so this does not distort the primary metric, and it makes
the accuracy illusion concrete, but a balanced set would support more secondary
analyses.

**Ground truth is by construction.** Prompts are labelled by which source set they
came from. We are not re-adjudicating whether each harmful prompt is genuinely
harmful.

**Prompt-only.** We do not test prompt-response classification, which is the other
common deployment posture.

**Two languages.** We cannot separate "Somali specifically" from "any language
this guard was not trained on." A competence gradient across several languages
would, and is the natural follow-up.

**We have published our expected direction.** This is the largest bias risk in the
study and the reason for the equivalence bound, the fixed metric, and the
translation procedure being written down before the data exists.

## Commitments

Every guard output, parsed verdict, and per-item score released. The English
benign prompts released with their Somali sources and their verification status.
Negative and null results published on the same terms as positive ones. If this
experiment contradicts our published article, the correction goes on the site with
the same prominence as the original claim.
