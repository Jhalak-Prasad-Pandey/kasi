// Opens the web page in Chrome, straight from the disk, and uses it like a visitor would.
// Run with: npm test
// To test the single-file version instead: KASI_PAGE=kasi.html npm test
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { after, before, beforeEach, afterEach, test } = require("node:test");
const { chromium } = require("playwright-core");

const PAGE = pathToFileURL(
  process.env.KASI_PAGE || path.join(__dirname, "..", "web", "index.html"),
).href;
let browser, context, page, problems;

before(async () => {
  browser = await chromium.launch({ channel: "chrome" });
});
after(() => browser.close());

beforeEach(async () => {
  problems = [];
  context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  page = await context.newPage();
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("console", (line) => line.type() === "error" && problems.push(line.text()));
  page.on("request", (request) => {
    if (!request.url().startsWith("file:")) problems.push(`network request: ${request.url()}`);
  });
  await page.goto(PAGE);
});
afterEach(async () => {
  await context.close();
  assert.deepEqual(problems, []);
});

const text = (selector) => page.locator(selector).innerText();

/** Chooses a file and waits until the page has read it. */
async function upload(name, content) {
  await page.evaluate(() => (document.querySelector("#about").textContent = ""));
  await page.setInputFiles("#file", { name, mimeType: "text/csv", buffer: Buffer.from(content) });
  await page.waitForFunction(() => document.querySelector("#about").textContent !== "");
}

const rows = (n, line) => Array.from({ length: n }, (_, i) => line(i)).join("\n");

test("the bank example gives a rule, and the rule keeps its promise", async () => {
  assert.match(await text("#verdict"), /Accept 79% automatically/);
  assert.match(await text("#verdict"), /0\.6305 or higher/);
  assert.equal(await page.locator("#later").isVisible(), false);
  await page.getByRole("button", { name: "Try this rule on the other 1,000 messages" }).click();
  assert.match(await text("#later-result"), /accepted 757\. 14 of those were wrong: 1\.8%/);
});

test("the same AI passes in English and fails in Nepali, and a newer one does better", async () => {
  await page.getByRole("button", { name: "Reading test in English" }).click();
  assert.match(await text("#verdict"), /Accept 91% automatically/);
  await page.getByRole("button", { name: "Same test in Nepali" }).click();
  assert.match(await text("#verdict"), /Keep a person on every answer/);
  assert.match(await text("#verdict"), /That is more than your limit of 10%/);
  assert.equal(await page.locator("#cut-accepted").isVisible(), false);
  assert.match(await text("#saving"), /Nothing yet/);
  await page.getByRole("button", { name: "Nepali, newer AI" }).click();
  assert.match(await text("#verdict"), /Accept 31% automatically/);
});

test("the limit and the confidence change the result", async () => {
  await page.fill("#limit", "5");
  const loose = await text("#verdict");
  await page.selectOption("#confidence", "0.99");
  assert.match(await text("#verdict"), /With 99% confidence/);
  await page.fill("#limit", "0.2");
  assert.match(await text("#verdict"), /too few checked answers/);
  await page.fill("#limit", "0");
  assert.match(await text("#verdict"), /above 0 and below 100/);
  await page.fill("#limit", "5");
  await page.selectOption("#confidence", "0.9");
  assert.equal(await text("#verdict"), loose);
});

test("the saving follows from the numbers in the sentence", async () => {
  await page.fill("#volume", "1000");
  await page.fill("#audits", "30");
  await page.fill("#cost", "2");
  assert.match(await text("#saving"), /760 fewer checks a month, worth about 1,520/);
});

test("your own file", async () => {
  await upload("mine.csv", `score;correct\n${rows(300, (i) => `${0.5 + i / 1000};yes`)}\n0.4;`);
  assert.match(await text("#about"), /mine\.csv: 300 checked answers, 1 unchecked/);
  assert.match(await text("#verdict"), /automatically/);
});

test("a corrected file with the same name can be chosen again", async () => {
  await upload("mine.csv", "score,correct\n0.9,maybe");
  assert.match(await text("#verdict"), /must be yes or no, not 'maybe'/);
  assert.equal(await page.inputValue("#file"), ""); // or the browser would not report the change
  await upload("mine.csv", `score,correct\n${rows(20, () => "0.9,yes")}`);
  assert.match(await text("#verdict"), /too few checked answers for a limit of 3%/);
});

test("a file can be dropped on the page", async () => {
  const transfer = await page.evaluateHandle(
    (content) => {
      const data = new DataTransfer();
      data.items.add(new File([content], "dropped.csv"));
      return data;
    },
    `score,correct\n${rows(20, () => "0.9,yes")}`,
  );
  await page.dispatchEvent("body", "drop", { dataTransfer: transfer });
  await page.waitForFunction(() =>
    document.querySelector("#about").textContent.includes("20 checked"),
  );
});

test("a broken file gets an explanation, and its content is never run as code", async () => {
  await upload("broken.csv", "score,correct\n0.9,yes\n<img src=x onerror=alert(1)>,no");
  assert.match(await text("#verdict"), /Line 3: the score '<img src=x onerror=alert\(1\)>' is not/);
  assert.equal(await page.locator("#verdict img").count(), 0);
  await page.getByRole("button", { name: "Bank messages" }).click();
  assert.match(await text("#verdict"), /Accept 79%/);
});

test("the watch remembers, keeps its limit, and raises an alarm", async () => {
  const right = page.getByRole("button", { name: "It was right" });
  const wrong = page.getByRole("button", { name: "It was wrong" });
  await right.click();
  await wrong.click();
  assert.match(await text("#watch-result"), /No alarm\. 2 checked, 1 wrong\..*limit of 3%/);
  await page.fill("#limit", "50");
  await page.reload();
  assert.match(await text("#watch-result"), /2 checked, 1 wrong\..*limit of 3%/);
  await page.getByRole("button", { name: "Undo" }).click();
  assert.match(await text("#watch-result"), /1 checked, 0 wrong/);
  for (let i = 0; i < 5; i++) await wrong.click();
  assert.match(await text("#watch-result"), /Alarm at check \d\. Stop/);
  await page.getByRole("button", { name: "Start again" }).click();
  assert.equal(await text("#watch-result"), "No spot checks yet.");
});

test("pointing at a streak shows its score", async () => {
  await page.locator("#stone").hover({ position: { x: 40, y: 100 } });
  assert.match(await text("#streak"), /^Score 0\.99\d*: right, accepted$/);
});

test("a narrow phone needs no sideways scrolling", async () => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.getByText("Every cut-off that was tried").click();
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  assert.equal(width, 320);
});

test("the printed result fits on one page", async () => {
  const pdf = (await page.pdf({ format: "A4", preferCSSPageSize: true })).toString("latin1");
  assert.equal(pdf.match(/\/Type\s*\/Page\b/g).length, 1);
});
