<div align="center">

<img src="web/icon.svg" width="76" alt="" />

# Kasi कसी

**Which AI answers can skip the human check?**

Give Kasi some AI answers that people have already checked. It finds the score above which
new ones can be accepted without a person, with a statistical guarantee.

[**Try it in your browser**](https://jhalak-prasad-pandey.github.io/kasi/) &nbsp;|&nbsp;
[Results](experiments/RESULTS.md) &nbsp;|&nbsp;
[How it works](docs/how-it-works.md)

[![CI](https://github.com/Jhalak-Prasad-Pandey/kasi/actions/workflows/ci.yml/badge.svg)](https://github.com/Jhalak-Prasad-Pandey/kasi/actions/workflows/ci.yml)
[![Python 3.10 or newer](https://img.shields.io/badge/python-3.10%2B-3776ab)](pyproject.toml)
[![No dependencies](https://img.shields.io/badge/dependencies-none-2ea44f)](pyproject.toml)
[![MIT licence](https://img.shields.io/badge/licence-MIT-8a6d1b)](LICENSE)

</div>

![The web page tests the same AI in English and in Nepali. In English it accepts 91% of the answers, in Nepali none. A newer AI gets 31% in Nepali.](docs/images/demo.gif)

## The finding

**When a small AI gives the same answer ten times out of ten, that answer is wrong five to eight times
as often in Nepali as in English.**

Many people test an AI by asking again. If it says the same thing ten times out of ten, it must know
it. Here are three small, free AIs with the same 900 reading questions in each language:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/agreement-dark.svg" />
  <img src="docs/images/agreement-light.svg" alt="How often three AIs are wrong when they give the same answer 10 times out of 10, and how often they expect it. Qwen 3.5 4B from 2026 expects 2.8% in English and is wrong in 2.0%, in Nepali 5.5% and 10.8%, in Nepali with Latin letters 11.6% and 34.0%. Qwen 2.5 7B from 2024: 0.1% and 5.6%, 0.8% and 44.1%, 1.4% and 59.9%. Qwen 2.5 3B from 2024: 0.2% and 10.6%, 1.2% and 54.2%, 1.3% and 60.1%." />
</picture>

In these cases, all three are much too sure of themselves in Nepali. The AI from 2026 is wrong twice as
often as it expects, and three times as often if the Nepali is written with Latin letters. The two
from 2024 expected about 1% wrong answers and gave 44% and 54%. In English, only the newest one judges
itself well.

This decides how many answers can skip the human check. If at most 10% of the accepted ones may be
wrong, 91% to 100% of the English answers can be accepted. In Nepali it is 31% for the AI from 2026,
and none for the other two. With Latin letters it is none for all three.

So it is not enough that an AI sounds sure. That has to be tested, on the kind of questions you have.

_How it was measured:_ nobody asked ten times. The chance of ten equal answers follows exactly from
the probabilities that an AI gives to the options A, B, C and D. In English it is 95% and 97% for the
older AIs and 56% for the newest, in Nepali 70%, 78% and 31%. Over all 900 answers the newest AI is
less far off: it expects 22% wrong answers in Nepali and gives 30%. The questions are also harder for
these AIs in Nepali, so this does not show that the language itself is the cause.
[All numbers](experiments/RESULTS.md)

## What Kasi does

_Kasi_ is the Nepali word for touchstone, the dark stone on which a goldsmith rubs gold to see if it
is real. This one is for AI answers.

1. People check a few hundred answers of your AI, and you decide how many mistakes you can accept.
2. Kasi sorts the answers by how sure the AI was and finds the lowest score that is still safe. New
   answers above it are accepted, the others go to a person. If no score is safe, it says so.
3. While the system runs, people keep checking a few accepted answers. If the AI gets worse, an alarm
   goes off.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/stones-dark.svg" />
  <img src="docs/images/stones-light.svg" alt="The answers of two AIs to 900 questions, sorted by how sure the AI was. If at most 10% of the accepted answers may be wrong, Kasi accepts 91% of the answers of a small AI from 2024 in English, none in Nepali, and 31% of the Nepali answers of a small AI from 2026." />
</picture>

The score can be any number that says how sure the AI is: its own probability, the share of equal
answers when you ask it several times, or the number of AIs that agree.

## Quick start

**In the browser.** Open the [web page](https://jhalak-prasad-pandey.github.io/kasi/) and choose your
file. It stays on your computer: the page has no server and sends nothing.

**In Python** 3.10 or newer, without any dependencies:

```bash
git clone https://github.com/Jhalak-Prasad-Pandey/kasi
cd kasi
pip install .
```

(`pip install kasi` gives you something else, a package for Korean astronomy data.)

Your file needs one row for each answer: how sure the AI was, and whether a person found it correct.

```csv
score,correct
0.97,yes
0.41,no
0.88,yes
```

```console
$ kasi check examples/bank_messages.csv --limit 3%
500 checked answers, 91.6% right overall.
Certified. Accept an answer when its score is 0.6305 or higher.
With 90% confidence, fewer than 3.0% of the accepted answers are wrong.
In the test, 395 of 500 answers were accepted (79.0%), and 7 of those were wrong (1.77%).
```

The same from Python:

```python
>>> import kasi
>>> rule = kasi.check_file("examples/bank_messages.csv", limit=0.03)
>>> rule.accepts(0.91)  # accept this answer
True
>>> rule.accepts(0.35)  # send this one to a person
False

>>> monitor = kasi.AuditMonitor(limit=0.03)
>>> monitor.update(wrong=False)  # one spot check: no alarm
False
```

How many answers do people have to check? That depends on your limit, and on how good the AI is when
it is sure:

```console
$ kasi size --limit 5% --expected 1%
About 390 checked answers.
In 9 of 10 cases that is enough for a certificate for 5.0%, if only 1.0% of the
AI's surest answers are wrong. Surest means the top 34%.
```

The closer the two numbers are, the more it takes: for a limit of 3% it would be about 1,600.

If your AI gives no score, ask it several times, or ask several AIs.
[`kasi.votes`](src/kasi/votes.py) turns their agreement into a score, and
[`kasi.plan`](src/kasi/planning.py) finds the cheapest combination that is safe. Then fewer checks are
often enough than `kasi size` says, because many answers share the highest score.

## Does it keep its promise?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/promise-dark.svg" />
  <img src="docs/images/promise-light.svg" alt="1,000 checks with 500 bank messages each gave 929 certificates that promise an error rate below 3%. 8 of them were wrong; up to 100 are allowed." />
</picture>

Yes, if you use it as intended. The other experiments look for the point where it breaks:

| What if … | What happens |
| --- | --- |
| the customers switch language? | With a limit of 10%, a rule that is fine in English (8% wrong) lets 22% wrong answers through in Nepali with the AI from 2026, and 49% with a similar one from 2024. Spot checks typically notice after 58 and 9 answers. |
| you add answers and try again until it passes? | The promise breaks. With a new try after every 50 answers, a third of the checks have ended with a wrong certificate by the time there are 2,000 answers, instead of at most 10%. |
| the AI gets worse? | With a limit of 3%, the alarm typically comes after 85 spot checks if 9% are wrong, and after 256 if 6% are. After a long good time it takes three times as many. |
| the AI is much stronger? | It still helps. Gemini 3.1 Pro gets 8.8% of hard exam questions wrong, but only 3.7% of those where four older AIs agree with it. |

All tables are in **[RESULTS.md](experiments/RESULTS.md)**. You can recompute every number and every
chart in less than a minute, with nothing but Python:

```bash
python experiments/reproduce.py
```

## What it promises, and what it does not

- The promise holds for new answers **of the same kind** as the checked ones. A new language, product
  or AI version needs a new check.
- It is about the long run. On a single day the share of wrong answers can be higher or lower.
- The answers to check must be picked **at random**.
- Surer answers must not be wrong more often than less sure ones. That is what a score is for;
  [here is why it matters](docs/how-it-works.md#step-3-from-strict-to-loose-and-stop-at-the-first-failure).
- 90% confidence means that up to 1 in 10 checks may end with a wrong certificate. You can ask for
  99%.
- **Decide the limit before you look.** Trying many limits, or adding answers until it passes, breaks
  the promise.
- Kasi limits how often answers are wrong, not how bad a wrong answer is. Where a single mistake can
  hurt someone, keep a person on every answer.

## What is new here, and what is not

The method is not new. The certificate is a case of
[Learn then Test](https://arxiv.org/abs/2110.01052), and the alarm is a
[test martingale](https://arxiv.org/abs/2210.01948).
[MAPIE](https://github.com/scikit-learn-contrib/MAPIE) is a larger and more mature library that can
give such certificates too, and [Trust or Escalate](https://arxiv.org/abs/2407.18370) uses the same
idea for AIs that judge other AIs.

It is also known that AIs judge themselves less well in languages other than English.
[Zhou et al.](https://arxiv.org/abs/2510.03136) measured it for over 100 languages and found the gap in
seven of eight model families. [Gupta and Mitkov](https://aclanthology.org/2026.latell-1.37/) measured
it for 42 languages. Both used the reading test that is used here, with Nepali among the languages, and
both show how a correction for each language makes the gap much smaller.

This project adds:

- what ten equal answers out of ten are worth, what that means for skipping the human check, and the
  numbers for an AI from 2026, with all data and code,
- a version that anyone can use, in the browser, with a file that never leaves the computer,
- a [bound on the risk of retries](docs/retry-bound.md): what happens if someone asks again until a
  wrong answer slips through, read from a few repeated test runs. The inequality is known; we have not
  seen this use of it before.

The findings are about three small AIs from one maker, one reading test and one pair of languages,
with the thinking step switched off. Larger AIs were not tested. The reading test exists in 122
languages: [try yours](experiments/README.md#try-your-own-language-or-model).

## What is in here

| Folder | |
| --- | --- |
| [`src/kasi`](src/kasi) | the Python package and the command line |
| [`web`](web) | the web page: the same method in plain JavaScript |
| [`examples`](examples) | files to try it with |
| [`experiments`](experiments) | seven experiments, their data and their results |
| [`docs`](docs) | how the method works, and the proof about retries |
| [`tests`](tests) | among other things, that both versions agree to the last digit |

[CONTRIBUTING.md](CONTRIBUTING.md) explains how to set it up and what would help most.

## How this was made

By [Jhalak Prasad Pandey](https://github.com/Jhalak-Prasad-Pandey), together with
[Claude Code](https://claude.com/claude-code), an AI agent that wrote most of the code and the text.
Nothing here asks you to take an AI's word for it: every number comes from a script that you can run,
each change repeats all of them automatically, and the Python and the web version check each other.
What is missing is a review by a statistician. If you are one,
[please tell us what is wrong](https://github.com/Jhalak-Prasad-Pandey/kasi/issues/new/choose).

## Licence

The code is under the [MIT licence](LICENSE). The data keep the licences of their sources, which are
listed [here](experiments/data/README.md). The fonts Eczar and Mukta are under the SIL Open Font
License. To cite Kasi, use the button "Cite this repository" on GitHub or
[CITATION.cff](CITATION.cff).

<div align="center">
<br />

अकबरी सुनलाई कसी लगाउनु पर्दैन।<br>
_Pure gold needs no touchstone, says a Nepali proverb. AI answers do._

</div>
