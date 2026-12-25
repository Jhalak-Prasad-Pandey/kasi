# Data

Small tables with the answers of AIs, made from public benchmarks. The questions themselves are not
copied here, except for the bank messages.

| File | Rows | Made from | Licence |
| --- | ---: | --- | --- |
| `reading_test.csv` | 8,100 | [Belebele](https://huggingface.co/datasets/facebook/belebele) (Bandarkar et al., 2023), answered on a laptop with [Ollama](https://ollama.com) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `bank_messages.csv` | 1,500 | [Banking77](https://huggingface.co/datasets/PolyAI/banking77) (Casanueva et al., 2020), test part, with the answers of a simple classifier | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `exam_questions.csv` | 11,352 | [MMLU-Pro](https://github.com/TIGER-AI-Lab/MMLU-Pro) (Wang et al., 2024), the published answers of five AIs | [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) |

**`reading_test.csv`** The same 900 questions in three languages. `right` is the right option. `A` to
`D` are the probabilities of the four options as the first word of the answer. They add up to a little
less than 1, because other words get the rest. `question` counts the questions sorted by link and
question number. "Romanized Nepali" is Nepali in Latin letters, as many
people type it. In Belebele it was made by transliterating the Nepali text.

The models are `qwen2.5:3b`, `qwen2.5:7b` and `qwen3.5:4b` from the Ollama library, all with Q4_K_M
quantisation. For Qwen 3.5 the thinking step was switched off, so that all three answer directly.
The passage, the question and the options were in the language of the row. The instruction, "Reply
with one letter only", was in English each time.

**`bank_messages.csv`** `score` is the probability that the classifier gives to its answer. The
classifier is a linear model on words and letter groups, trained on the training part of Banking77.
Training messages that also appear in the test part were removed.

**`exam_questions.csv`** The answer comes from Gemini 3.1 Pro. `agreeing` counts how many of four
older AIs chose the same option: Claude 3.5 Sonnet (October 2024), GPT-4o (August 2024), Gemini 1.5
Pro (002) and DeepSeek V2.5. Questions whose text, options or answer key differ between the published
files were left out.
