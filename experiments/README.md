# Experiments

Seven questions, one small script for each. All results are in **[RESULTS.md](RESULTS.md)**.

| Script | Question |
| --- | --- |
| [`reading_test.py`](reading_test.py) | When an AI agrees with itself, is it right? |
| [`skipping_the_check.py`](skipping_the_check.py) | How many answers can skip the human check? |
| [`switching_language.py`](switching_language.py) | What if the customers switch language? |
| [`bank_messages.py`](bank_messages.py) | Does the promise hold on new messages? |
| [`trying_again.py`](trying_again.py) | What if you add answers and try again until it passes? |
| [`alarm_speed.py`](alarm_speed.py) | How quickly does the alarm come? |
| [`exam_questions.py`](exam_questions.py) | Do strong AIs need this too? |

## Repeat them

You need Python and nothing else. This recomputes every table and every chart in less than a
minute:

```bash
python experiments/reproduce.py
```

Each script also runs on its own, for example `python experiments/reading_test.py`. All random
numbers are seeded, so you get the same digits as we do.

## Try your own language or model

You need [Ollama](https://ollama.com) and the questions of
[Belebele](https://huggingface.co/datasets/facebook/belebele), which exist in 122 languages. Put the
files for English and for your language into a folder, then:

```bash
cd experiments/collect
python belebele_questions.py english=eng_Latn.jsonl hindi=hin_Deva.jsonl --output questions
python ask_model.py qwen3.5:4b questions/hindi.jsonl hindi.jsonl --thinking-model
python add_answers.py "Qwen 3.5 4B" Hindi questions/hindi.jsonl hindi.jsonl
python ../reading_test.py
```

One language takes about 5 to 15 minutes on a laptop with a small graphics card. If you find
something interesting, please [share it](https://github.com/Jhalak-Prasad-Pandey/kasi/issues/new/choose).

`collect/` also holds the scripts for the other two data files.
