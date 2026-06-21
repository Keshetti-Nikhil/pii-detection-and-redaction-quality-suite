---
title: "No Single Detector Is Safe: A 250k-Span PII Redaction Quality Suite"
subtitle: "Why regex misses half your PII, why F1 is the wrong score, and why even layering leaks"
author: "Nikhil Keshetti"
date: "2025-08-13"
---

# 1. The premise

Redacting personal data before it leaves a system is a one-strike problem: a single leaked Social
Security number is a breach, while an over-zealous redactor that blanks out ordinary words quietly
destroys the data's usefulness. Teams reach for a regex, see it catch every email and SSN in the
test set, and ship it. This suite builds 250,000 labelled spans across six PII types and shows what
that regex actually misses, why the F1 score everyone reports is the wrong way to grade a redactor,
and why even a layered detector that reaches 90% recall still leaks thousands of records at scale.

# 2. The data

Each span is a single value labelled with its PII type or as non-PII. Structured PII — email,
phone, SSN, credit card — is emitted in real formats, so a regex genuinely matches it.
Unstructured PII — names and addresses — has no fixed format; some names are common (in a
dictionary), some are rare. Non-PII spans include capitalized decoy words ("Spring", "River",
"Brown") that look like names and are the source of NER false positives. About 40% of the 250,000
spans are PII. `test_generate.py` verifies the structured formats are matchable and the type mix is
present.

# 3. Four detectors

- **regex** runs real patterns for the four structured types.
- **dictionary** flags tokens in a known-names list — common names only.
- **ner** is a simulated entity recognizer for names and addresses, with false positives on the
  decoy words.
- **layered** is the union of all three.

Each is scored on precision, recall, F1, residual leaks (false negatives), over-redaction (false
positives, the utility loss), and a sensitivity-weighted leak risk that weights an SSN or
credit-card leak at 10, an email or phone at 3, and a name or address at 2.

# 4. Results

| Detector | Precision | Recall | F1 | Leaks | Over-redacted | Weighted risk |
|---|---|---|---|---|---|---|
| regex | 1.000 | 0.499 | 0.665 | 50,230 | 0 | 100,460 |
| dictionary | 1.000 | 0.212 | 0.350 | 78,942 | 0 | 348,739 |
| ner | 0.858 | 0.375 | 0.522 | 62,627 | 6,193 | 316,109 |
| layered | 0.936 | 0.905 | 0.920 | 9,477 | 6,193 | 18,954 |

![Recall](../../results/figures/chart_1.png){width=49%}
![Residual leaks](../../results/figures/chart_3.png){width=49%}

![Recall by PII type](../../results/figures/chart_4.png){width=49%}
![Weighted leak risk](../../results/figures/chart_6.png){width=49%}

# 5. Regex misses half your PII

The regex detector posts perfect precision and a recall of 0.499, and the per-type breakdown
explains why those two numbers can coexist. Regex catches essentially all of the structured types —
email, phone, SSN, credit card — and exactly none of the names and addresses, which together are
half the PII in the data. Names and addresses have no regular form a pattern can key on, so the most
common production redactor is structurally blind to them and leaks 50,230 of them. A team that
validated its redactor on a test set of emails and SSNs would see 100% recall and never discover
that every customer name was sailing through. Coverage of PII requires methods that do not depend on
format, and that means a dictionary or a model, which in turn are blind to the structured types — no
single method spans the problem.

# 6. F1 prices a leaked SSN like an over-redacted word

The F1 column is actively misleading for this task. Regex (F1 0.665) outscores NER (0.522), and the
dictionary (0.350) looks the worst of the single methods. But F1 weights every error equally: a
false negative on a Social Security number counts the same as a false positive on the word "Spring."
The costs are nowhere near equal. The sensitivity-weighted risk makes the asymmetry explicit, and it
reorders the table: regex's weighted risk (100,460) is far below the dictionary's (348,739), because
regex never leaks an SSN or a credit card — the catastrophic types — while the dictionary leaks every
one of them. A redactor's job is to minimize the *risk-weighted* leak, not to maximize a symmetric
F1, and the two objectives disagree about which detector is better.

# 7. Recall costs utility, and layering still leaks

Only the layered detector reaches a usable recall, 0.905, and it shows the two costs that recall
always carries. First, utility: the NER component false-positives on the capitalized decoys, so the
layered detector over-redacts 6,193 non-PII spans — real data blanked out for no privacy gain. The
recall-versus-over-redaction frontier (chart 5) is the actual design space; pushing recall higher
means redacting more aggressively and destroying more data. Second, residual risk: even at 0.905
recall the layered detector leaks 9,477 PII spans, because 9.5% of a quarter-million PII spans is
still thousands of exposures. Its weighted risk, 18,954, is the lowest in the table by an order of
magnitude — but it is not zero, and at production scale "not zero" is the number that matters. PII
redaction is not a problem you solve once with a regex; it is a layered system with a residual leak
rate you must measure, weight by sensitivity, and drive down deliberately.

![Recall vs over-redaction](../../results/figures/chart_5.png){width=49%}
![Precision](../../results/figures/chart_2.png){width=49%}

# 8. Threats to validity

The NER detector is simulated with fixed per-type detection probabilities rather than a real model,
so its exact recall and false-positive rate are parameters; a production NER would have its own
error profile but the same structural blindness to structured PII. The span-level framing also
abstracts away document context, which real detectors exploit and which would raise name recall. The
findings that do not depend on those details are the important ones: format-based and
format-free detectors have complementary blind spots, symmetric F1 misranks detectors under
asymmetric leak costs, and layered detection trades utility for recall while leaving a residual leak
rate that must be measured.

# 9. Takeaways

1. **Layer your detectors.** Regex, dictionary, and NER each miss 60-80% of PII alone; together they
   reach 0.905 recall.
2. **Don't grade redaction with F1.** It prices a leaked SSN like an over-redacted word; use a
   sensitivity-weighted leak risk.
3. **Account for the utility tax.** Higher recall over-redacts real data; the recall/over-redaction
   frontier is the design choice.
4. **Measure the residual leak rate.** Even the best detector here leaked 9,477 spans — at scale,
   "high recall" is still thousands of breaches.
