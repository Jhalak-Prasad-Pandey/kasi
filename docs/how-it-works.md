# How it works

Kasi answers one question: above which score can the answers of an AI be accepted without a person?
This page explains the method. It assumes that you know what a percentage is, and little more.

## The problem with looking at your data

Suppose 500 answers have been checked. You sort them by score and find that of the 360 surest ones
only 3 are wrong, less than 1%. Can you now accept such answers automatically and expect 1% errors?

Not quite, for two reasons.

- **Luck.** With another 500 answers it might have been only 1 wrong, or 6.
- **Choice.** You picked the cut-off because it looked good on these answers. The best-looking one of
  many is partly the luckiest one.

Kasi handles both, and then says something you can rely on: *with 90% confidence, fewer than 3% of
the accepted answers are wrong*.

## Step 1: plan the steps before looking at the results

Kasi sorts the checked answers by score, the surest first, and plans its steps. With 500 answers and
a limit of 3%, the first step accepts the surest 195, the next one 25 more, then 25 more, until all
are accepted. The lowest score that a step accepts is its cut-off. How many answers each step accepts
depends only on the number of answers, the limit and the confidence. Whether the answers are right
plays no part in the plan.

Why 195? At 90% confidence, a step needs at least 76 answers to pass, even if every one of them is
right. With exactly 76, a single error would end the search at once. With all 500, the uncertain
answers would be in it too. Kasi starts halfway between the two, at their geometric mean. So the more
answers you check, the more errors the first step can bear. `kasi size` uses the same rules to work
out how many answers people should check.

## Step 2: an exact test for each step

Take the first step. It accepts `n` of the checked answers, and `k` of those are wrong. If the true
error rate were at the limit or above it, how likely would `k` or fewer wrong answers be? That
probability is a sum over the binomial distribution. Kasi computes it exactly, because the usual
approximations are poor when errors are rare.

If the probability is at most 10%, the step passes: seeing so few errors would be a surprise if the
answers were really as bad as the limit.

## Step 3: from strict to loose, and stop at the first failure

Then comes the next step, and so on. **The first failure ends the search**, and the cut-off of the
last step that passed becomes the rule.

This order is the reason why trying many cut-offs is allowed. Somewhere there is a border: the score
above which the AI is wrong exactly as often as the limit. Suppose that 230 of the checked answers
lie above it. They are a random sample of all the AI's answers up there. The first step that goes
past the border accepts these 230 and some more from below, and those are wrong at least as often. So
this step sees at least as many errors as the test in step 2 reckons with, and passes at most 10% of
the time. What comes later does not matter, because a failure ends the search.

The argument needs one condition: surer answers must not be wrong more often than less sure ones.
That is what a score is for. The [tests](../tests/test_certify.py) also try scores that are upside
down in places, and the promise held there too.

The order of the rows in your file plays no part. Otherwise people could sort it again and again
until it passes.

None of this is our invention. The method is a special case of
[Learn then Test](https://arxiv.org/abs/2110.01052) (Angelopoulos, Bates, Candès, Jordan and Lei).
Taking the cut-offs from the tested answers themselves is known from
[Geifman and El-Yaniv](https://arxiv.org/abs/1705.08500), and the argument with the border from
[Bates and others](https://arxiv.org/abs/2101.02703).

## Step 4: keep watching

The promise holds for answers of the same kind as the checked ones. In real life the questions
change, and so does the AI. So a person should check a few accepted answers, picked at random, for as
long as the system runs.

Looking at such a list every day and worrying when it looks bad has the same problem as before: look
often enough, and chance will show you something alarming. Kasi uses a test that stays valid **no
matter how often you look**. It works like a bet. An imaginary player starts with 1 coin and bets
against the claim "the error rate is within the limit", at fair odds. If the claim is true, the
player will hardly ever get rich: the chance of ever reaching 20 coins is at most 1 in 20. So when
the player does reach 20 coins, the claim is not believable any more, and the alarm goes off.

A new bet starts every 50 checks. Otherwise a long good period would use up the player's money and
hide a later problem. The mathematics is explained in
[this survey](https://arxiv.org/abs/2210.01948) (Ramdas, Grünwald, Vovk and Shafer).

## What about AIs without a score?

Ask several times, or ask several AIs, and use the **share of votes** that agree as the score. The
module `kasi.votes` does that. But remember what the [experiments](../experiments/RESULTS.md) show:
agreement says how sure an AI is, not that it is right. It needs a certificate like any other score.

If many ways of voting are compared, `kasi.plan` splits the checked answers in two. One half chooses
the cheapest design, the other half certifies it. Using the same answers for both would bring the
second problem from the top of this page back in.

## What can go wrong

| What happens | What it does to the promise |
| --- | --- |
| New answers are of a different kind (language, product, AI version) | It no longer holds. Check again. |
| The checked answers were not picked at random | It holds only for answers like the ones you picked. |
| The people who checked made mistakes | "Wrong" then means "different from what they said". |
| You add answers and try again until it passes | [It breaks](../experiments/RESULTS.md#what-if-you-add-answers-and-try-again-until-it-passes). Use fresh answers instead. |
| You try many limits and keep the best result | It breaks in the same way. Decide the limit first. |
| Someone asks again until a wrong answer slips through | See [how much risk retries add](retry-bound.md). |

## Same numbers in the browser and in Python

The web page and the Python package must never disagree, not even about the last digit, because a
test that passes by a hair in one of them could fail in the other. Logarithms and powers can differ
slightly from one computer to another. So Kasi computes its probabilities with addition,
subtraction, multiplication and division only, starting from the most likely count and working
outwards. Those four operations give the same result everywhere.
[`tests/test_web.py`](../tests/test_web.py) compares both versions on thousands of random inputs.
