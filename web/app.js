/* The page: connects the controls to Kasi (kasi.js) and to the drawings (stone.js). */
(() => {
  "use strict";

  const SAMPLES = {
    "bank_messages.csv": {
      limit: 3,
      about: () =>
        "Messages to a bank, sorted into 77 topics by a simple classifier. " +
        "The right answer is known for 500 of them.",
    },
    "reading_english.csv": {
      limit: 10,
      about: (cases) =>
        `900 reading questions, answered by Qwen 2.5 (3B), a small AI from 2024. ${sure(cases)}`,
    },
    "reading_nepali.csv": {
      limit: 10,
      about: (cases) => `The same questions in Nepali, answered by the same AI. ${sure(cases)}`,
    },
    "reading_nepali_new_ai.csv": {
      limit: 10,
      about: (cases) =>
        `The same Nepali questions, answered by Qwen 3.5 (4B), a small AI from 2026. ${sure(cases)}`,
    },
  };
  const WATCH_CONFIDENCE = 0.95;

  const $ = (id) => document.getElementById(id);
  const percent = (share, digits = 1) => `${(100 * share).toFixed(digits)}%`;
  const short = (share) => `${Number((100 * share).toFixed(2))}%`; // 3% and not 3.0%
  const whole = (n) => Math.round(n).toLocaleString("en");

  let data = null; // { name, labelled, unlabelled, later? }
  let result = null; // the outcome of Kasi.certify, or null if there is none
  let ranked = []; // the checked answers, surest first
  let watch = { limit: null, name: "", results: [] };

  /** How often the AI is wrong when it is very sure. */
  function sure(cases) {
    const confident = cases.filter(([score]) => score >= 0.99);
    const wrong = confident.filter(([, right]) => !right).length;
    return (
      `It was at least 99% sure of ${whole(confident.length)} answers, ` +
      `${percent(wrong / confident.length, 0)} of them wrong.`
    );
  }

  /** make("p", ["text ", node], { className: "x" }) */
  function make(tag, content, properties = {}) {
    const node = Object.assign(document.createElement(tag), properties);
    node.append(...[content].flat());
    return node;
  }

  function wishes() {
    const limit = Number($("limit").value) / 100;
    return {
      limit: limit > 0 && limit < 1 ? limit : null,
      confidence: Number($("confidence").value),
    };
  }

  // ------------------------------------------------------------------ The test

  function test(rub = false) {
    const { limit, confidence } = wishes();
    result = null;
    $("later").hidden = true;
    if (!data) return;
    if (limit === null) {
      explain("The limit must be a number above 0 and below 100.");
    } else {
      try {
        result = Kasi.certify(data.labelled, limit, confidence);
        $("verdict").replaceChildren(
          ...(result.cutoff === null ? refusal() : permission()),
          table(),
        );
      } catch (error) {
        explain(error.message);
      }
    }
    drawStone(rub);
    showSaving();
    showStamp();
  }

  function explain(message) {
    $("verdict").replaceChildren(make("p", message, { className: "error" }));
  }

  function permission() {
    const { limit, confidence } = wishes();
    const { cutoff, tested, accepted, wrong } = result;
    const parts = [
      make("strong", `Accept ${percent(accepted / tested, 0)} automatically`),
      make("p", [
        "Accept an answer when its score is ",
        make("b", `${cutoff} or higher`),
        ". Send the rest to a person.",
      ]),
      make(
        "p",
        `In the test, ${wrong} of ${whole(accepted)} accepted answers were wrong ` +
          `(${percent(wrong / accepted)}). With ${percent(confidence, 0)} confidence, fewer than ` +
          `${short(limit)} of all accepted answers will be wrong in the long run.`,
      ),
    ];
    if (data.later) {
      const label = `Try this rule on the other ${whole(data.later.length)} messages`;
      parts.push(
        make("button", label, { type: "button", className: "strong", onclick: showLater }),
      );
    }
    return parts;
  }

  function refusal() {
    const { limit, confidence } = wishes();
    const strictest = result.steps[0];
    const needed = Kasi.fewestCases(limit, Kasi.errorBudget(confidence));
    const parts = [make("strong", "Keep a person on every answer")];
    if (needed > strictest.accepted) {
      parts.push(
        make(
          "p",
          `There are too few checked answers for a limit of ${short(limit)}. At least ` +
            `${whole(needed)} accepted ones are needed, even if every one of them is right.`,
        ),
      );
    } else {
      const share = strictest.wrong / strictest.accepted;
      parts.push(
        make(
          "p",
          `Even of the ${whole(strictest.accepted)} answers it was most sure of, ` +
            `${strictest.wrong} were wrong: ${percent(share)}. ` +
            (share >= limit
              ? `That is more than your limit of ${short(limit)}.`
              : `That is too close to your limit of ${short(limit)} to be sure.`),
        ),
      );
    }
    parts.push(
      make(
        "p",
        "If you check more answers, put them in a new file. Adding to this one and trying again " +
          "until it passes would break the promise.",
        { className: "quiet" },
      ),
    );
    return parts;
  }

  function table() {
    const failed = result.steps.findIndex((step) => !step.passed);
    const rows = result.steps.map((step, i) => {
      const outcome = step.passed ? "passed" : i === failed ? "failed" : "not used";
      const share = step.accepted ? percent(step.wrong / step.accepted) : "";
      const cells = [step.cutoff, step.accepted, step.wrong, share, outcome];
      return make(
        "tr",
        cells.map((cell) => make("td", String(cell))),
      );
    });
    const names = ["Score at least", "Accepted", "Wrong", "Share wrong", "Test"];
    const head = make(
      "tr",
      names.map((name) => make("th", name, { scope: "col" })),
    );
    return make("details", [
      make("summary", "Every cut-off that was tried"),
      make("div", make("table", [make("thead", head), make("tbody", rows)]), {
        className: "scroll",
      }),
    ]);
  }

  function drawStone(rub) {
    const canvas = $("stone");
    const cutoff = result && result.cutoff;
    const cut = cutoff === null ? null : ranked.filter(([score]) => score >= cutoff).length;
    Stone.show(canvas, { streaks: ranked.map(([, right]) => Boolean(right)), cut, dim: true }, rub);

    const wrong = (cases) => cases.filter(([, right]) => !right).length;
    canvas.setAttribute(
      "aria-label",
      cut === null
        ? `${ranked.length} answers sorted by score, ${wrong(ranked)} of them wrong. No cut-off.`
        : `${ranked.length} answers sorted by score. The rule accepts the first ${cut}, ` +
            `${wrong(ranked.slice(0, cut))} of them wrong. Of the other ${ranked.length - cut}, ` +
            `${wrong(ranked.slice(cut))} are wrong.`,
    );
    for (const id of ["cut-accepted", "cut-person"]) $(id).hidden = cut === null;
    placeWords();
  }

  function placeWords() {
    if (!result || result.cutoff === null) return;
    const canvas = $("stone");
    const line = Stone.linePosition(canvas);
    for (const id of ["cut-accepted", "cut-person"]) $(id).style.left = `${line}px`;
    $("cut-accepted").hidden = line < 90;
    $("cut-person").hidden = canvas.clientWidth - line < 140;
  }

  function showLater() {
    const { limit } = wishes();
    const cases = data.unlabelled.map((score, i) => [score, Boolean(data.later[i])]);
    cases.sort((a, b) => b[0] - a[0]);
    const accepted = cases.filter(([score]) => score >= result.cutoff);
    const wrong = accepted.filter(([, right]) => !right).length;
    $("later").hidden = false;
    const canvas = $("later-stone");
    const streaks = cases.map(([, right]) => right);
    Stone.show(canvas, { streaks, cut: accepted.length, dim: true }, true);
    const text =
      `Of ${whole(cases.length)} new messages, the rule accepted ${whole(accepted.length)}. ` +
      `${wrong} of those were wrong: ${percent(wrong / accepted.length)}. ` +
      `The promise was fewer than ${short(limit)}.`;
    canvas.setAttribute("aria-label", text);
    $("later-result").textContent = text;
  }

  function showStreak(event) {
    const i = Stone.streakAt($("stone"), event.clientX);
    const tip = $("streak");
    tip.hidden = i === null || !ranked.length;
    if (tip.hidden) return;
    const [score, right] = ranked[i];
    const accepted = result && result.cutoff !== null && score >= result.cutoff;
    tip.textContent = `Score ${score}: ${right ? "right" : "wrong"}${accepted ? ", accepted" : ""}`;
    const box = $("stone").getBoundingClientRect();
    const half = tip.offsetWidth / 2;
    const x = Math.min(box.width - half, Math.max(half, event.clientX - box.left));
    tip.style.left = `${x}px`;
  }

  // ---------------------------------------------------------------- The saving

  function showSaving() {
    const amount = (id) => Math.max(0, Number($(id).value) || 0);
    if (!result || result.cutoff === null) {
      $("saving").textContent = "Nothing yet. Without a safe cut-off, a person checks every case.";
      $("saving-note").textContent = "";
      return;
    }
    const accepted = (amount("volume") * result.accepted) / result.tested;
    const fewer = accepted - Math.min(amount("audits"), accepted);
    $("saving").replaceChildren(
      make("b", `${whole(fewer)} fewer checks a month`),
      `, worth about ${whole(fewer * amount("cost"))}.`,
    );
    $("saving-note").textContent =
      "This is an estimate. It leaves out the first round of checking and the cost of the AI. " +
      `Up to about ${whole(accepted * wishes().limit)} wrong answers a month could be accepted.`;
  }

  // ----------------------------------------------------------------- The watch

  function loadWatch() {
    try {
      const saved = JSON.parse(localStorage.getItem("kasi-watch"));
      if (saved.limit > 0 && saved.limit < 1 && Array.isArray(saved.results)) watch = saved;
    } catch {
      // Nothing saved, or this browser does not allow saving: start with an empty watch.
    }
  }

  function showWatch() {
    try {
      localStorage.setItem("kasi-watch", JSON.stringify(watch));
    } catch {
      // The watch still works, but only until the page is closed.
    }
    const { limit, name, results } = watch;
    const outcome = limit === null ? null : Kasi.monitor(results, limit, WATCH_CONFIDENCE);
    const alarm = outcome && outcome.alarmAt;
    const picture = {
      streaks: results.map((wrong) => !wrong),
      slots: Math.max(80, results.length),
    };
    Stone.show($("watch-stone"), { ...picture, cut: alarm });
    let text = "No spot checks yet.";
    if (results.length) {
      const counted = `${outcome.checked} checked, ${outcome.wrong} wrong. Watching ${name} with a limit of ${short(limit)}.`;
      text = alarm
        ? [
            make("span", `Alarm at check ${alarm}. Stop accepting automatically. `, {
              className: "error",
            }),
            counted,
          ]
        : `No alarm. ${counted}`;
    }
    $("watch-result").replaceChildren(...[text].flat());
    $("watch-stone").setAttribute("aria-label", $("watch-result").textContent);
  }

  function record(wrong) {
    if (!watch.results.length) {
      const { limit } = wishes(); // fixed from the first check on
      if (limit === null || !data) return;
      watch = { limit, name: data.name, results: [] };
    }
    watch.results.push(wrong);
    showWatch();
  }

  // ------------------------------------------------------------------ The data

  function use(newData, about) {
    data = newData;
    ranked = data ? data.labelled.slice().sort((a, b) => b[0] - a[0]) : [];
    $("about").textContent = about;
    test(true);
  }

  function mark(chosen) {
    for (const button of document.querySelectorAll("[data-example]")) {
      button.setAttribute("aria-pressed", String(button === chosen));
    }
    $("file").parentElement.classList.toggle("chosen", chosen === null);
  }

  function useExample(button) {
    const name = button.dataset.example;
    mark(button);
    $("limit").value = SAMPLES[name].limit;
    const example = EXAMPLES[name];
    use({ name: button.textContent.trim(), ...example }, SAMPLES[name].about(example.labelled));
  }

  async function useFile(file) {
    if (!file) return;
    $("file").value = ""; // so that the same file can be chosen again after a correction
    mark(null);
    try {
      const cases = Kasi.readCases(Kasi.decodeText(await file.arrayBuffer()));
      const { labelled, unlabelled } = cases;
      const about = `${file.name}: ${whole(labelled.length)} checked answers, ${whole(unlabelled.length)} unchecked.`;
      use({ name: file.name, ...cases }, about);
    } catch (error) {
      use(null, file.name);
      explain(error.message);
    }
  }

  function showStamp() {
    const { limit, confidence } = wishes();
    const today = new Date().toLocaleDateString("en-GB", { dateStyle: "long" });
    $("stamp").textContent =
      `Result of ${today}. ${$("about").textContent} ` +
      (limit === null ? "" : `Limit ${short(limit)}, confidence ${percent(confidence, 0)}.`);
  }

  // -------------------------------------------------------------- The controls

  for (const button of document.querySelectorAll("[data-example]")) {
    button.addEventListener("click", () => useExample(button));
  }
  $("file").addEventListener("change", () => useFile($("file").files[0]));
  $("wish").addEventListener("input", () => test());
  $("wish").addEventListener("submit", (event) => event.preventDefault());
  for (const id of ["volume", "audits", "cost"]) $(id).addEventListener("input", showSaving);

  $("stone").addEventListener("pointermove", showStreak);
  $("stone").addEventListener("pointerdown", showStreak);
  $("stone").addEventListener("pointerleave", () => ($("streak").hidden = true));
  window.addEventListener("resize", placeWords);

  $("was-right").addEventListener("click", () => record(false));
  $("was-wrong").addEventListener("click", () => record(true));
  $("undo").addEventListener("click", () => {
    watch.results.pop();
    showWatch();
  });
  $("restart").addEventListener("click", () => {
    watch.results = [];
    showWatch();
  });
  $("print").addEventListener("click", () => window.print());

  const slab = $("stone").parentElement;
  document.addEventListener("dragover", (event) => {
    event.preventDefault();
    slab.classList.add("dropping");
  });
  document.addEventListener("dragleave", () => slab.classList.remove("dropping"));
  document.addEventListener("drop", (event) => {
    event.preventDefault();
    slab.classList.remove("dropping");
    useFile(event.dataTransfer.files[0]);
  });

  loadWatch();
  useExample(document.querySelector("[data-example]"));
  showWatch();
})();
