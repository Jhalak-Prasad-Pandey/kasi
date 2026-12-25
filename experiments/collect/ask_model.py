"""Ask a local model every reading question once and store its exact answer probabilities.

A model that answers with one letter has a probability for each letter. Reading those
probabilities takes one call per question and says exactly how often the model would repeat
itself: it gives the same letter 10 times out of 10 with probability A^10 + B^10 + C^10 + D^10.
Sampling ten answers would cost ten calls and only give an estimate.

Needs Ollama (https://ollama.com) with the model already pulled. Safe to stop and restart:
questions that are already in the output file are skipped.

    python ask_model.py qwen2.5:3b questions_nepali.jsonl qwen2.5-3b_nepali.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import time
import urllib.error
import urllib.request
from pathlib import Path

LETTERS = "ABCD"
SYSTEM = "Read the passage and answer the question. Reply with one letter only: A, B, C or D."


def ask(host: str, model: str, prompt: str, thinking_model: bool, context: int) -> dict:
    """One call to Ollama that returns the most likely first tokens with their probabilities."""
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
        "stream": False,
        "keep_alive": "15m",
        "logprobs": True,
        "top_logprobs": 20,
        "options": {"temperature": 0, "num_predict": 1, "num_ctx": context},
    }
    if thinking_model:
        body["think"] = False
    request = urllib.request.Request(
        f"{host}/api/chat",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.loads(response.read())
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2)
    raise AssertionError("unreachable")


def letter_probabilities(reply: dict) -> dict[str, float]:
    """Probability of each option letter as the first token (' A' and 'A' count as the same)."""
    probs = dict.fromkeys(LETTERS, 0.0)
    for token in reply["logprobs"][0]["top_logprobs"]:
        letter = token["token"].strip()
        if letter in probs:
            probs[letter] += math.exp(token["logprob"])
    return {letter: round(p, 6) for letter, p in probs.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", help="name in Ollama, for example qwen2.5:3b")
    parser.add_argument("questions", type=Path, help="file made by belebele_questions.py")
    parser.add_argument("output", type=Path)
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument(
        "--thinking-model", action="store_true", help="switch off the thinking step (Qwen 3.5)"
    )
    parser.add_argument("--context", type=int, default=4096, help="longest prompt in tokens")
    parser.add_argument(
        "--rest", type=float, default=0.0, help="pause after each call, as a share of its time"
    )
    args = parser.parse_args()

    questions = [json.loads(line) for line in args.questions.read_text("utf-8").splitlines()]
    done = set()
    if args.output.exists():
        done = {json.loads(line)["id"] for line in args.output.read_text("utf-8").splitlines()}

    started = time.time()
    with args.output.open("a", encoding="utf-8") as out:
        for number, question in enumerate(questions, 1):
            if question["id"] in done:
                continue
            call_started = time.time()
            reply = ask(
                args.host, args.model, question["prompt"], args.thinking_model, args.context
            )
            row = {"id": question["id"], "probs": letter_probabilities(reply)}
            out.write(json.dumps(row) + "\n")
            out.flush()
            time.sleep(min(5.0, args.rest * (time.time() - call_started)))
            if number % 100 == 0:
                print(f"{number}/{len(questions)} after {time.time() - started:.0f} s", flush=True)
    print(f"done: {args.output}")


if __name__ == "__main__":
    main()
