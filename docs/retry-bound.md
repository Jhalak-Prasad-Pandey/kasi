# How much risk do retries add?

A certificate speaks about **one** use per question. But a person who does not like the outcome can
ask again, and again, until a wrong answer slips through. How exposed is a system to that?

Testing it directly is expensive: to learn what happens in 1,000 tries you would need 1,000 tries for
every question. This page shows that a few recorded test runs already contain most of the answer.
With 10 recorded answers for each of 3 votes, 30 calls per question give a two-sided bound that
covers between 10 and 1,000 tries. `kasi.retry_exposure` computes it.

## Setting

- A question $X$ is drawn at random. The system casts $K$ votes on it.
- Vote $i$ returns an answer $A_i$ from any set. Given the question, all answers are independent:
  each call to an AI starts fresh.
- A fixed rule decides from the question and the $K$ answers whether a **wrong answer is accepted**.
  Write $\varphi(X, A_1, \dots, A_K) = 1$ if so and $0$ if not. The rule can be anything, for example
  "at least 4 of 5 votes agree on the same wrong answer".
- One use fails with probability $q(X) = \mathbb{P}(\varphi = 1 \mid X)$. Let $T$ be the number of the
  first try in which a wrong answer is accepted, for someone who keeps trying.

The test runs hold $n$ recorded answers **for each vote**. A *combination* takes one recorded answer for
each vote, so there are $n^K$ of them. Call a question *exposed* if at least one combination makes
the rule accept a wrong answer. Checking this takes no new calls.

## Result

$$
\mathbb{P}(T \le n) \le \mathbb{P}(\text{exposed}) \le \mathbb{P}(T \le n^K).
$$

In words: the share of exposed questions is at least the risk within $n$ tries and at most the risk
within $n^K$ tries.

## Proof

Fix the question $X$ and write $q = q(X)$. Averaging over $X$ at the end keeps both inequalities.

**Left side.** Take the $j$-th recorded answer of every vote, for $j = 1, \dots, n$. These $n$
combinations share no recorded answer, so they are independent, and each fails with probability $q$.
Hence $\mathbb{P}(\text{not exposed}) \le (1-q)^n = \mathbb{P}(T \gt n)$.

**Right side.** Let $g = 1 - \varphi$, and let $A_i^{j}$ be the $j$-th recorded answer of vote $i$. A
question is not exposed exactly when $g = 1$ for all $n^K$ combinations, so we have to show

$$
\mathbb{E}\Bigl[\prod_{j_1, \dots, j_K \le n} g\bigl(A_1^{j_1}, \dots, A_K^{j_K}\bigr)\Bigr]
\ge \bigl(\mathbb{E}[g(A_1, \dots, A_K)]\bigr)^{n^K} = (1-q)^{n^K}.
$$

We prove this for every function $g$ with values between 0 and 1, by induction on $K$. For $K = 1$ it
is an equality, because the answers are independent.

Let $K \ge 2$ and let $R$ stand for all recorded answers of votes $2, \dots, K$. Put

$$
h_R(a) = \prod_{j_2, \dots, j_K \le n} g\bigl(a, A_2^{j_2}, \dots, A_K^{j_K}\bigr).
$$

The product on the left is $h_R(A_1^1) \cdots h_R(A_1^n)$. Given $R$, these $n$ factors are independent
and equally distributed, so the expected product is $\bigl(\mathbb{E}[h_R(A_1) \mid R]\bigr)^n$. The
function $x \mapsto x^n$ is convex, so by Jensen's inequality its average over $R$ is at least
$\bigl(\mathbb{E}[h_R(A_1)]\bigr)^n$.

It remains to bound $\mathbb{E}[h_R(A_1)]$. For each fixed answer $a$, the induction hypothesis for the
$K-1$ votes $2, \dots, K$ gives

$$
\mathbb{E}[h_R(a)] \ge \bigl(\mathbb{E}[g(a, A_2, \dots, A_K)]\bigr)^{n^{K-1}}.
$$

Average over $a = A_1$ and use Jensen's inequality once more, now for $x \mapsto x^{n^{K-1}}$:

$$
\mathbb{E}[h_R(A_1)] \ge \bigl(\mathbb{E}[g(A_1, \dots, A_K)]\bigr)^{n^{K-1}}.
$$

Raising this to the power $n$ gives the claim. ∎

## Every vote needs its own list

The bound is false if two votes read from the same list of recorded answers. Suppose an AI gives one
of two wrong answers, each half of the time, and the rule accepts when two votes agree. A person
who tries three times fails every time with probability $1/8$. But among three recorded answers two
always agree, so every question would look exposed. This is why `retry_exposure` splits the recorded
answers of an AI into separate lists, one for each of its votes.

## What is new here, and what is not

The inequality is not new. For $K = 2$ it says that complete bipartite graphs satisfy Sidorenko's
inequality, and the general case follows by the same standard proof. We have not seen it used to read
the risk of retries from recorded answers of an AI system, but may have missed it.

No referee has read this page. The inequality itself has been tested by computer:
[`tests/test_retries.py`](../tests/test_retries.py) compares both sides in exact fractions for 180
small random systems.

## Limits

- Real services may cache answers or remember a conversation. Then tries are not independent and the
  bound does not apply.
- It counts a person who keeps trying even after a right answer was accepted. Someone who stops at the
  first accepted answer gets fewer wrong ones.
- It is about persistence, not about attacks. A person who changes the question to fool the AI is
  outside this model.
