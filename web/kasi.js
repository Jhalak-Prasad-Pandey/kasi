/*
 * Kasi in the browser. The same steps, in the same order, as the Python package in src/kasi:
 * stats.py, certify.py, tables.py, text.py and monitor.py. The tests in tests/test_web.py
 * compare both, to the last digit.
 *
 * A plain script without dependencies, so that the page also works from a double-click.
 */
const Kasi = (() => {
  "use strict";

  // ---------------------------------------------------------------- stats.py

  const NEGLIGIBLE = 1e-30;

  /** The allowed chance of a wrong claim: 1 - confidence, without floating-point dust. */
  function errorBudget(confidence) {
    return Number((1 - confidence).toFixed(6));
  }

  /**
   * Weights of the counts <= k and of the counts > k for Binomial(n, p), up to a common factor.
   * Starts at the most likely count and works outwards with +, -, * and / only, because those
   * give the same digits on every computer.
   */
  function tails(k, n, p) {
    const odds = p / (1 - p);
    const mode = Math.min(n, Math.floor((n + 1) * p));
    let low = mode <= k ? 1 : 0;
    let high = mode <= k ? 0 : 1;

    let weight = 1;
    for (let count = mode + 1; count <= n; count++) {
      weight = ((weight * (n - count + 1)) / count) * odds;
      if (weight < NEGLIGIBLE) break;
      if (count <= k) low += weight;
      else high += weight;
    }
    weight = 1;
    for (let count = mode - 1; count >= 0; count--) {
      weight = (weight * (count + 1)) / (n - count) / odds;
      if (weight < NEGLIGIBLE) break;
      if (count <= k) low += weight;
      else high += weight;
    }
    return [low, high];
  }

  /** P(X <= k) for X ~ Binomial(n, p). */
  function binomCdf(k, n, p) {
    if (k < 0) return 0;
    if (k >= n || p <= 0) return 1;
    if (p >= 1) return 0;
    const [low, high] = tails(k, n, p);
    return low <= high ? low / (low + high) : 1 - high / (low + high);
  }

  /** x to a whole power by repeated multiplication. */
  function power(x, n) {
    let result = 1;
    while (n > 0) {
      if (n % 2 === 1) result *= x;
      x *= x;
      n = Math.floor(n / 2);
    }
    return result;
  }

  /** How many cases are needed to certify `limit` if not a single one is wrong. */
  function fewestCases(limit, delta) {
    let n = Math.max(1, Math.ceil(Math.log(delta) / Math.log1p(-limit)));
    for (let i = 0; i < 3; i++) if (n > 1 && power(1 - limit, n - 1) <= delta) n--;
    for (let i = 0; i < 3; i++) if (power(1 - limit, n) > delta) n++;
    return n;
  }

  // -------------------------------------------------------------- certify.py

  /** How many of the surest answers each step of a check accepts. Fixed before the check. */
  function positions(checked, limit, confidence) {
    const fewest = fewestCases(limit, errorBudget(confidence));
    const first = Math.min(checked, Math.floor(Math.sqrt(fewest * checked) + 0.5));
    const step = Math.max(1, Math.floor(checked / 20 + 0.5));
    const list = [];
    for (let n = first; n < checked; n += step) list.push(n);
    return [...list, checked];
  }

  /** The scores at these positions, strictest first. Equal scores are accepted together. */
  function cutoffsToTry(scores, limit, confidence) {
    const ranked = scores.slice().sort((a, b) => b - a);
    return [...new Set(positions(ranked.length, limit, confidence).map((n) => ranked[n - 1]))];
  }

  /**
   * Find the lowest cut-off that is certified to keep the error rate below `limit`.
   * `cases` is a list of [score, right], in any order. The surest answers are tested first, then
   * more and more of them, and the first failure ends the search.
   */
  function certify(cases, limit, confidence) {
    if (cases.length === 0) throw new Error("There are no checked answers.");
    const delta = errorBudget(confidence);
    const scores = cases.map(([score]) => score);
    const steps = [];
    let alive = true;
    for (const cutoff of cutoffsToTry(scores, limit, confidence)) {
      const accepted = cases.filter(([score]) => score >= cutoff);
      const wrong = accepted.filter(([, right]) => !right).length;
      alive = alive && binomCdf(wrong, accepted.length, limit) <= delta;
      steps.push({ cutoff, accepted: accepted.length, wrong, passed: alive });
    }
    const best = steps.filter((step) => step.passed).pop() || null;
    return {
      cutoff: best && best.cutoff,
      tested: cases.length,
      accepted: best ? best.accepted : 0,
      wrong: best ? best.wrong : 0,
      steps,
    };
  }

  // -------------------------------------------------------------- monitor.py

  const WORSE = [1.5, 2, 3, 5];
  const BLOCK = 50;

  /** Goes through spot checks (true means wrong), oldest first, and looks for an alarm. */
  function monitor(results, limit, confidence) {
    const delta = errorBudget(confidence);
    const rates = WORSE.map((factor) => Math.min(0.999, limit * factor)).filter((r) => r > limit);
    const winnings = rates.map(() => 0);
    let alarmAt = null;
    results.forEach((wrong, checked) => {
      const block = Math.floor(checked / BLOCK);
      const fresh = checked % BLOCK === 0 ? 1 / ((block + 1) * (block + 2)) : 0;
      const reserve = 1 / (block + 2);
      rates.forEach((rate, i) => {
        winnings[i] = (winnings[i] + fresh) * (wrong ? rate / limit : (1 - rate) / (1 - limit));
      });
      const total = winnings.reduce((sum, amount) => sum + amount, 0);
      const evidence = rates.length ? total / rates.length + reserve : 0;
      if (alarmAt === null && evidence >= 1 / delta) alarmAt = checked + 1;
    });
    return { checked: results.length, wrong: results.filter(Boolean).length, alarmAt };
  }

  // ----------------------------------------------------------------- text.py

  // Every character that counts as blank space. Written out so that both versions agree.
  const BLANK =
    "\\t\\n\\x0b\\x0c\\r \\x1c-\\x1f\\x85\\xa0\\u1680\\u2000-\\u200a" +
    "\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff";
  const BLANKS = new RegExp(`[${BLANK}]+`, "g");
  const ENDS = new RegExp(`^[${BLANK}]+|[${BLANK}]+$`, "g");
  const OPENING = /^(?:[ ,:;!?"'`*()[\]{}]|\.(?!\p{Nd}))+/u;
  const CLOSING = /[ .,:;!?"'`*()[\]{}]+$/;

  const trim = (text) => text.replace(ENDS, "");

  /** Two answers are the same if only case, spaces or outer punctuation differ. */
  function normalise(answer) {
    const text = trim(answer.replace(BLANKS, " ")).toLowerCase();
    return text.replace(OPENING, "").replace(CLOSING, "");
  }

  // --------------------------------------------------------------- tables.py

  const YES = new Set(["1", "1.0", "yes", "y", "true", "right", "correct", "ok"]);
  const NO = new Set(["0", "0.0", "no", "n", "false", "wrong", "incorrect"]);
  const NUMBER = /^[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$/;
  const COLUMNS = ["score", "correct", "answer", "gold"];
  const UNREADABLE = "\ufffd";
  const SAVE_AS = "UTF-8 (in Excel: 'CSV UTF-8')";

  /** The text of a file: UTF-8, or UTF-16 if it starts with the usual mark. */
  function decodeText(buffer) {
    const [first, second] = new Uint8Array(buffer);
    let encoding = "utf-8";
    if (first === 0xff && second === 0xfe) encoding = "utf-16le";
    if (first === 0xfe && second === 0xff) encoding = "utf-16be";
    return new TextDecoder(encoding).decode(buffer);
  }

  /** Comma, semicolon or tab: whichever the first line has most of (the comma wins a tie). */
  function separatorOf(text) {
    const first = text.split(/\r\n|\n|\r/).find((line) => trim(line) !== "") || "";
    const count = (mark) => first.split(mark).length;
    return [";", "\t"].reduce((best, mark) => (count(mark) > count(best) ? mark : best), ",");
  }

  /** The rows of a CSV text as [line number, cells], without empty rows. */
  function parseCsv(text, separator) {
    const rows = [];
    let row = [];
    let cell = "";
    let inQuotes = false;
    let wasQuoted = false;
    let line = 1;
    let rowLine = 1;
    let quoteLine = 1;

    for (let i = 0; i < text.length; i++) {
      const char = text[i];
      const following = text[i + 1];
      if (inQuotes) {
        if (char !== '"') {
          cell += char;
          if (char === "\n" || (char === "\r" && following !== "\n")) line++;
        } else if (following === '"') {
          cell += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else if (char === '"' && !wasQuoted && cell.replace(/ /g, "") === "") {
        inQuotes = wasQuoted = true;
        cell = "";
        quoteLine = line;
      } else if (char === separator) {
        row.push(cell);
        cell = "";
        wasQuoted = false;
      } else if (char === "\r" || char === "\n") {
        if (char === "\r" && following === "\n") i++;
        row.push(cell);
        rows.push([rowLine, row]);
        row = [];
        cell = "";
        wasQuoted = false;
        line++;
        rowLine = line;
      } else {
        cell += char;
      }
    }
    if (inQuotes) {
      throw new Error(`Line ${quoteLine}: a quotation mark is opened but never closed.`);
    }
    if (cell !== "" || row.length) {
      row.push(cell);
      rows.push([rowLine, row]);
    }
    return rows.filter(([, cells]) => cells.some((c) => trim(c) !== ""));
  }

  function findColumns(header, text) {
    const names = header.map((name) => trim(name).toLowerCase());
    const columns = {};
    for (const name of COLUMNS) {
      if (names.indexOf(name) !== names.lastIndexOf(name)) {
        throw new Error(`The column '${name}' appears more than once.`);
      }
      if (names.includes(name)) columns[name] = names.indexOf(name);
    }
    const hasLabels = "correct" in columns || ("answer" in columns && "gold" in columns);
    if ("score" in columns && hasLabels) return columns;
    if (text.includes(UNREADABLE) || text.includes("\0")) {
      throw new Error(`The file could not be read as text. Save it as ${SAVE_AS}.`);
    }
    throw new Error(
      "The file needs a 'score' column, and either a 'correct' column (yes/no) " +
        "or both 'answer' and 'gold'.",
    );
  }

  /** A number such as 0.93, 1e-3 or 93%. Files with semicolons may have a decimal comma: 0,93. */
  function readScore(cell, line, separator) {
    const percent = cell.endsWith("%");
    let number = percent ? trim(cell.slice(0, -1)) : cell;
    if (separator === ";" && !number.includes(".")) number = number.replace(",", ".");
    const score = NUMBER.test(number) ? Number(number) : Infinity;
    if (!Number.isFinite(score)) {
      throw new Error(`Line ${line}: the score '${cell}' is not a number. Write it like 0.93.`);
    }
    return percent ? score / 100 : score;
  }

  function readYesNo(cell, line) {
    const word = cell.toLowerCase();
    if (!YES.has(word) && !NO.has(word)) {
      throw new Error(`Line ${line}: 'correct' must be yes or no, not '${word}'.`);
    }
    return YES.has(word);
  }

  function compare(answer, gold, line) {
    if ((gold + answer).includes(UNREADABLE)) {
      throw new Error(
        `Line ${line}: 'answer' or 'gold' has unreadable letters. Save the file as ${SAVE_AS}.`,
      );
    }
    const right = normalise(gold);
    if (right === "") {
      throw new Error(`Line ${line}: the right answer '${gold}' has no letters or digits.`);
    }
    return normalise(answer) === right;
  }

  /** Read a table with a 'score' column and either 'correct' or both 'answer' and 'gold'. */
  function readCases(text) {
    if (text.startsWith("\ufeff")) text = text.slice(1);
    const separator = separatorOf(text);
    const rows = parseCsv(text, separator);
    if (!rows.length) throw new Error("The file is empty.");
    const columns = findColumns(rows[0][1], text);
    const labelled = [];
    const unlabelled = [];
    const percentSigns = new Set();
    for (const [line, cells] of rows.slice(1)) {
      const value = (name) => trim(cells[columns[name]] || "");
      const score = readScore(value("score"), line, separator);
      percentSigns.add(value("score").endsWith("%"));
      if (percentSigns.size === 2) {
        throw new Error(`Line ${line}: some scores have a % sign and others do not.`);
      }
      const label = "correct" in columns ? value("correct") : value("gold");
      if (label === "") unlabelled.push(score);
      else if ("correct" in columns) labelled.push([score, readYesNo(label, line)]);
      else labelled.push([score, compare(value("answer"), label, line)]);
    }
    return { labelled, unlabelled };
  }

  return {
    binomCdf,
    certify,
    decodeText,
    errorBudget,
    fewestCases,
    monitor,
    readCases,
  };
})();

if (typeof module !== "undefined") module.exports = Kasi;
