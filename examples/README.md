# Example files

| File | What it holds |
| --- | --- |
| `bank_messages.csv` | 1,500 messages to a bank and the topic that a simple classifier chose. The first 500 come with the right topic (`gold`). |
| `bank_messages_later.csv` | The other 1,000 messages again, now with the right topic, to see whether the promise was kept. |
| `reading_english.csv` | 900 reading questions in English, answered by Qwen 2.5 (3B): how sure it was, and whether it was right. |
| `reading_nepali.csv` | The same questions in Nepali, answered by the same AI. |
| `reading_nepali_new_ai.csv` | The same questions in Nepali, answered by a newer AI, Qwen 3.5 (4B). |
| `spot_checks.txt` | 40 spot checks for `kasi audit`. |

`python experiments/make_examples.py` makes the CSV files. Sources and licences are listed in
[`experiments/data`](../experiments/data/README.md): the bank messages are CC BY 4.0, the reading
results CC BY-SA 4.0.
