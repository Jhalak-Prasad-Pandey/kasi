// Draws the preview card for social media, 1280 x 640, with the stones of the page: web/card.png
// Needs Chrome and `npm install`. Run with: node tools/make_card.js
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

const WEB = path.join(__dirname, "..", "web");
const CARD = `
  <style>
    body { height: 640px; padding: 44px 60px 0; overflow: hidden; }
    header { display: flex; justify-content: space-between; align-items: flex-start; }
    h1 { font-size: 74px; line-height: 1; max-width: 11.5em; }
    .brand { font-size: 36px; gap: 14px; white-space: nowrap; padding-top: 6px; }
    .brand img { width: 46px; }
    .row { display: flex; justify-content: space-between; margin: 25px 0 8px; font-size: 28px; line-height: 1.2; }
    .slab { height: 112px; }
    footer { max-width: none; margin-top: 21px; padding: 0; font-size: 24px; line-height: 1.2; }
  </style>
  <header>
    <h1>Which AI answers can skip the human check?</h1>
    <span class="brand"><img src="icon.svg" alt="" />Kasi <span lang="ne">कसी</span></span>
  </header>
  <div class="row"><span>A small AI, 900 questions in English</span><b></b></div>
  <div class="slab"><canvas data-example="reading_english.csv"></canvas></div>
  <div class="row"><span>The same AI, the same questions in Nepali</span><b></b></div>
  <div class="slab"><canvas data-example="reading_nepali.csv"></canvas></div>
  <footer>Each streak is one answer, the surest first. Gold is right, red is wrong. Limit: at most 10% wrong.</footer>`;

function draw(limit) {
  document.querySelectorAll("canvas").forEach((canvas, i) => {
    const cases = EXAMPLES[canvas.dataset.example].labelled.slice().sort((a, b) => b[0] - a[0]);
    const rule = Kasi.certify(EXAMPLES[canvas.dataset.example].labelled, limit, 0.9);
    const safe = rule.cutoff !== null;
    const cut = safe ? cases.filter(([score]) => score >= rule.cutoff).length : null;
    Stone.show(canvas, { streaks: cases.map(([, right]) => Boolean(right)), cut, dim: true });
    const share = Math.round((100 * rule.accepted) / rule.tested);
    document.querySelectorAll(".row b")[i].textContent = safe ? `${share}% can` : "none can";
  });
}

async function main() {
  const browser = await chromium.launch({ channel: "chrome" });
  const page = await browser.newPage({ viewport: { width: 1280, height: 640 } });
  await page.goto(pathToFileURL(path.join(WEB, "index.html")).href);
  await page.evaluate((card) => (document.body.innerHTML = card), CARD);
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(draw, 0.1);
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(WEB, "card.png") });
  await browser.close();
}

main();
