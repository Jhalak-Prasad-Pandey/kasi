# Contributing

Questions, corrections and ideas are welcome. Please open an issue first if you plan a larger
change. Two kinds of contributions would help most:

- **Your language.** Does your favourite AI agree with itself and still get it wrong?
  [`experiments/README.md`](experiments/README.md) explains how to run the reading test in any of
  the 122 languages of Belebele.
- **A mistake in the mathematics.** No referee has read the explanation in
  [`docs/how-it-works.md`](docs/how-it-works.md) or the proof in
  [`docs/retry-bound.md`](docs/retry-bound.md).

## Setting up

You need Python 3.10 or newer, and Node 20 or newer for the web page.

```bash
git clone https://github.com/Jhalak-Prasad-Pandey/kasi
cd kasi
python -m venv .venv && source .venv/bin/activate   # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"
npm install
```

## Before you send a change

```bash
pytest                                    # the package, and that the web page agrees with it
npm test                                  # the web page in Chrome
ruff check . && ruff format --check .
npm run check-format
python experiments/reproduce.py --check   # every published number
```

If the web page looks different after your change, renew its pictures with
`node tools/record_demo.js` (needs ffmpeg) and `node tools/make_card.js`.

## Two rules

1. **The page and the package must agree to the last digit.** `web/kasi.js` repeats the steps of
   `src/kasi` in the same order. If you change one, change the other; `tests/test_web.py` compares
   them on thousands of random inputs.
2. **No number without its script.** Every result in the README comes from
   [`experiments/RESULTS.md`](experiments/RESULTS.md), which `reproduce.py` writes.
