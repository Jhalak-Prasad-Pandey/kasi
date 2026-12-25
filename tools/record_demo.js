// Records the demo at the top of the README from the real page: docs/images/demo.gif
// Needs Chrome, ffmpeg and `npm install`. Run with: node tools/record_demo.js
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

const ROOT = path.join(__dirname, "..");
const GIF = path.join(ROOT, "docs", "images", "demo.gif");
const FRAME = 50; // milliseconds
const POINTER = `<svg width="26" height="32" viewBox="0 0 26 32"><path d="M2 2v23l6-5 4 9 5-2-4-9h8z"
  fill="#fff" stroke="#1d2326" stroke-width="2" stroke-linejoin="round"/></svg>`;

async function main() {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "kasi-demo-"));
  const browser = await chromium.launch({ channel: "chrome" });
  const page = await browser.newPage({ viewport: { width: 1120, height: 1100 } });
  await page.clock.install({ time: 0 });
  await page.goto(pathToFileURL(path.join(ROOT, "web", "index.html")).href);
  await page.evaluate(() => document.fonts.ready);
  await page.clock.pauseAt(10_000); // from here on, time only moves when we say so

  const top = (await page.locator(".samples").boundingBox()).y - 22;
  const area = { x: 14, y: top, width: 1092, height: 745 };
  const frames = [];
  let mouse = { x: 1010, y: top + 640 };

  await page.evaluate((svg) => {
    const pointer = document.createElement("div");
    pointer.id = "pointer";
    pointer.style.cssText = "position:absolute;z-index:9;pointer-events:none;left:0;top:0";
    pointer.innerHTML = svg;
    document.body.append(pointer);
  }, POINTER);

  async function show(milliseconds) {
    const file = path.join(folder, `${String(frames.length).padStart(4, "0")}.png`);
    await page.screenshot({ path: file, clip: area });
    frames.push({ file, milliseconds });
  }
  async function play(milliseconds) {
    for (let time = 0; time < milliseconds; time += FRAME) {
      await page.clock.runFor(FRAME);
      await show(FRAME);
    }
  }
  async function place({ x, y }) {
    await page.mouse.move(x, y);
    await page.evaluate(([x, y]) => {
      document.getElementById("pointer").style.transform = `translate(${x}px, ${y}px)`;
    }, [x, y]); // prettier-ignore
  }
  async function click(name) {
    const box = await page.getByRole("button", { name }).boundingBox();
    const start = mouse;
    const end = { x: box.x + box.width * 0.55, y: box.y + box.height * 0.6 };
    for (let i = 1; i <= 12; i++) {
      const t = (1 - Math.cos((Math.PI * i) / 12)) / 2;
      await place({ x: start.x + t * (end.x - start.x), y: start.y + t * (end.y - start.y) });
      await show(FRAME);
    }
    mouse = end;
    await page.mouse.down();
    await page.mouse.up();
    await play(750);
  }

  await place(mouse);
  await click("Reading test in English");
  await show(2600);
  await click("Same test in Nepali");
  await show(3000);
  await click("Nepali, newer AI");
  await show(3000);
  await browser.close();

  const list = frames.map((f) => `file '${f.file}'\nduration ${f.milliseconds / 1000}`);
  list.push(`file '${frames.at(-1).file}'`); // ffmpeg ignores the last duration otherwise
  fs.writeFileSync(path.join(folder, "frames.txt"), list.join("\n"));
  const colours =
    "scale=960:-1:flags=lanczos,split[a][b];" +
    "[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle";
  execFileSync("ffmpeg", [
    ...["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", path.join(folder, "frames.txt")],
    ...["-vf", colours, "-fps_mode", "vfr", "-loop", "0", GIF],
  ]);
  fs.rmSync(folder, { recursive: true });
  const size = (fs.statSync(GIF).size / 1e6).toFixed(1);
  console.log(`${frames.length} frames, ${size} MB: ${path.relative(ROOT, GIF)}`);
}

main();
