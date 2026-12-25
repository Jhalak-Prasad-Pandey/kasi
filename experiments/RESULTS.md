# Results

Made by `python experiments/reproduce.py` from the files in [`data`](data). Do not edit by hand:
the continuous integration recomputes this page and fails if a single digit differs.

## When an AI agrees with itself, is it right?

The same 900 questions of the Belebele reading test in each language. Asked ten times, how often would the AI give the same answer every time, and how often would that answer be wrong? Both are computed exactly from its probabilities. "Expects" is what would happen if these probabilities were right: an AI that judges itself well is wrong as often as it expects.

|  | Expects right | Is right | 10 of 10 agree | Then expects wrong | Then is wrong | 95% range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 2.5 3B, English | 98.7% | 86.9% | 95.2% | 0.2% | **10.6%** | 8.7% to 12.6% |
| Qwen 2.5 3B, Nepali | 91.5% | 40.8% | 69.7% | 1.2% | **54.2%** | 50.7% to 57.9% |
| Qwen 2.5 3B, Romanized Nepali | 91.3% | 37.3% | 68.8% | 1.3% | **60.1%** | 56.3% to 63.8% |
| Qwen 2.5 7B, English | 99.1% | 92.7% | 96.5% | 0.1% | **5.6%** | 4.1% to 7.2% |
| Qwen 2.5 7B, Nepali | 93.9% | 51.4% | 77.6% | 0.8% | **44.1%** | 40.6% to 47.7% |
| Qwen 2.5 7B, Romanized Nepali | 92.1% | 36.4% | 69.8% | 1.4% | **59.9%** | 56.3% to 63.8% |
| Qwen 3.5 4B, English | 88.4% | 87.9% | 56.3% | 2.8% | **2.0%** | 1.3% to 2.8% |
| Qwen 3.5 4B, Nepali | 78.0% | 69.9% | 31.0% | 5.5% | **10.8%** | 8.4% to 13.2% |
| Qwen 3.5 4B, Romanized Nepali | 60.1% | 40.2% | 6.9% | 11.6% | **34.0%** | 27.6% to 41.6% |

The first two columns are about all 900 answers, the last three only about those that agree ten times out of ten.

This is for a temperature of 1, where an AI follows its own probabilities. Many programs let it choose more narrowly. Then it repeats itself more often, and is wrong more often when it does: with temperature 0.8 and top-p 0.9, Qwen 3.5 4B would be wrong in 4.6% of these cases in English, 15.7% in Nepali and 42.7% in Romanized Nepali.

The probabilities of A, B, C and D add up to a little less than 1, because other words get the rest. It counts as wrong here. Without it, an AI would expect up to 0.4 percentage points fewer wrong answers.

And when the AI gives its answer a probability of at least 99%:

|  | Answers | Wrong | Share wrong |
| --- | ---: | ---: | ---: |
| Qwen 2.5 3B, English | 834 of 900 | 77 | **9.2%** |
| Qwen 2.5 3B, Nepali | 502 of 900 | 254 | **50.6%** |
| Qwen 2.5 3B, Romanized Nepali | 478 of 900 | 270 | **56.5%** |
| Qwen 2.5 7B, English | 849 of 900 | 41 | **4.8%** |
| Qwen 2.5 7B, Nepali | 594 of 900 | 244 | **41.1%** |
| Qwen 2.5 7B, Romanized Nepali | 475 of 900 | 273 | **57.5%** |
| Qwen 3.5 4B, English | 194 of 900 | 1 | **0.5%** |
| Qwen 3.5 4B, Nepali | 30 of 900 | 1 | **3.3%** |
| Qwen 3.5 4B, Romanized Nepali | 1 of 900 | 0 | too few |

## How many answers can skip the human check?

Suppose that people have checked the 900 answers of each AI in each language, and that at most 10% of the accepted answers may be wrong. This is the share of the answers that Kasi then accepts. The range says how much it would change with other questions of the same kind: the middle 90% of 200 samples of the questions, drawn with replacement.

|  | Accepted | 90% range |
| --- | ---: | ---: |
| Qwen 2.5 3B, English | **91%** | 86% to 91% |
| Qwen 2.5 3B, Nepali | **none** | none |
| Qwen 2.5 3B, Romanized Nepali | **none** | none |
| Qwen 2.5 7B, English | **100%** | 96% to 100% |
| Qwen 2.5 7B, Nepali | **none** | none |
| Qwen 2.5 7B, Romanized Nepali | **none** | none |
| Qwen 3.5 4B, English | **91%** | 86% to 96% |
| Qwen 3.5 4B, Nepali | **31%** | 21% to 46% |
| Qwen 3.5 4B, Romanized Nepali | **none** | none |

## What if the customers switch language?

For each AI, a rule is certified on the English questions: fewer than 10% of the accepted answers wrong. Then it is used in all three languages. The last column says how many random spot checks it typically takes until the alarm.

|  | Accepted | Wrong | Alarm after |
| --- | ---: | ---: | ---: |
| Qwen 2.5 3B, English | 91% | **8.5%** | none needed |
| Qwen 2.5 3B, Nepali | 51% | **48.9%** | 9 checks |
| Qwen 2.5 3B, Romanized Nepali | 48% | **54.6%** | 7 checks |
| Qwen 2.5 7B, English | 100% | **7.3%** | none needed |
| Qwen 2.5 7B, Nepali | 99% | **48.6%** | 9 checks |
| Qwen 2.5 7B, Romanized Nepali | 99% | **63.6%** | 6 checks |
| Qwen 3.5 4B, English | 91% | **7.8%** | none needed |
| Qwen 3.5 4B, Nepali | 79% | **22.0%** | 58 checks |
| Qwen 3.5 4B, Romanized Nepali | 49% | **51.9%** | 7 checks |

## Does the promise hold on new messages?

500 messages are checked, then the rule is used on 1,000 new ones.

| Promised error rate | Accepted | Wrong | Error rate |
| --- | ---: | ---: | ---: |
| fewer than 5% | 825 of 1000 | 27 | **3.3%** |
| fewer than 3% | 757 of 1000 | 14 | **1.8%** |
| fewer than 2% | 645 of 1000 | 10 | **1.6%** |

One success could be luck. So the whole check is repeated 1,000 times, each time with another random draw from the 1,500 messages. At 90% confidence, up to 10% of the checks may end with a wrong certificate.

| Promise | Certified | Accepted | Checks with a wrong one |
| --- | ---: | ---: | ---: |
| fewer than 5%, 200 checked | 91% | 71% | **2.6%** |
| fewer than 5%, 500 checked | 100% | 83% | **1.7%** |
| fewer than 3%, 200 checked | 27% | 20% | **0.9%** |
| fewer than 3%, 500 checked | 93% | 66% | **0.8%** |
| fewer than 2%, 200 checked | 10% | 7% | **2.3%** |
| fewer than 2%, 500 checked | 60% | 37% | **1.9%** |

## What if you add answers and try again until it passes?

The AI is wrong in exactly 3% of all cases and the limit is 3%, so every certificate is a wrong one. At most 10% of the checks may end with one. Looking once is safe. Looking after every 50 more answers, and stopping at the first success, is not. These chances are computed exactly, not simulated.

| Answers checked | One look at the end | Look after every 50 |
| --- | ---: | ---: |
| 100 | 4.8% | **4.8%** |
| 500 | 6.7% | **19.0%** |
| 1,000 | 7.7% | **25.9%** |
| 2,000 | 8.1% | **32.5%** |

## How quickly does the alarm come?

The limit is 3%. Typical number of random spot checks until the alarm (the median of 300 simulated watches):

| Error rate rises to | From the start | After 2,000 good checks |
| --- | ---: | ---: |
| 3 times the limit (9.0%) | 85 | 251 |
| 2 times the limit (6.0%) | 256 | 778 |
| 1.5 times the limit (4.5%) | 866 | 2,460 |

If the error rate stays exactly at the limit, at most 5% of all watches may ever give a false alarm. In 300 simulated watches of 5,000 checks each, 3.0% did.

## Do strong AIs need this too?

11,352 difficult exam questions (MMLU-Pro) answered by Gemini 3.1 Pro. Four older AIs answered them as well. The more of them agree, the safer the answer:

| Other AIs that agree | Questions | Wrong |
| --- | ---: | ---: |
| all 4 | 53% | 3.7% |
| 3 or more | 72% | 4.5% |
| 2 or more | 82% | 5.4% |
| 1 or more | 91% | 6.6% |
| any number | 100% | 8.8% |

The check is repeated 500 times with 1,500 questions, drawn at random. Up to 10% of the checks may end with a wrong certificate:

| Promise | Certified | Accepted | Checks with a wrong one |
| --- | ---: | ---: | ---: |
| fewer than 8% | 100% | 89% | **1.2%** |
| fewer than 6% | 95% | 69% | **1.2%** |
| fewer than 5% | 61% | 38% | **3.4%** |
