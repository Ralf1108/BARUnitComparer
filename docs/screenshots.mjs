// The pictures of the READMEs and the link preview, taken from the running page (docs/website.md, section "Screenshots"):
//   docs/compare.png, docs/catalog.png, docs/changes.png, docs/phone.png, docs/unitcard.png, website/preview.png
//
//   python website/serve.py --no-browser      (in another window: the page at http://localhost:8000/)
//   node docs/screenshots.mjs [base address]
//
// Needs playwright-core (npm install in render_unit/) and Edge or Chrome (or the environment variable BROWSER). Each line printed says whether the font was
// loaded and whether the page fits the window (both should be true). Take them again after a change that is seen on them (toolbar, layout, values).
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const { chromium } = createRequire(path.join(root, 'render_unit', 'package.json'))('playwright-core');
const browserExe = [process.env.BROWSER, 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome', '/usr/bin/chromium'].find(p => p && fs.existsSync(p));
if (!browserExe) { console.error('ERROR: no Edge or Chrome found (set BROWSER)'); process.exit(1); }
const base = process.argv[2] || 'http://localhost:8000/';
const out = file => path.join(root, file);

// [file, address, width, height]: a phone (under 500 px) with twice the pixels
const COMPARE = '#/compare/armpw,corak,leggob?view=graphic&ref=armpw';
const shots = [['docs/compare.png', COMPARE, 1400, 1060], ['docs/catalog.png', '#/catalog/arm/bots', 1400, 900], ['docs/changes.png', '#/changes', 1400, 900],
  ['website/preview.png', COMPARE, 1900, 1000], ['docs/phone.png', COMPARE, 390, 844]];

const browser = await chromium.launch({ executablePath: browserExe, headless: true });
try {
  for (const [file, hash, width, height] of shots) {
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: width < 500 ? 2 : 1 });
    await page.goto(base + hash);
    await page.waitForTimeout(2500);   // pictures and the fitting of the columns
    await page.evaluate(() => document.fonts.ready);
    console.log(file, await page.evaluate(() => [document.fonts.check('16px Poppins'), document.documentElement.scrollWidth <= innerWidth]));
    await page.screenshot({ path: out(file) });
    await page.close();
  }
  // the unit card: a right-click on a unit of the catalog (all values, the link to its Lua file, counterparts, counters), the card alone
  const page = await browser.newPage({ viewport: { width: 1000, height: 900 } });
  await page.goto(base + '#/catalog/arm/bots');
  await page.waitForTimeout(2000);
  await page.click('.card >> nth=1', { button: 'right' });
  await page.waitForTimeout(800);
  await page.evaluate(() => document.fonts.ready);
  const box = await page.locator('.detail').boundingBox();
  await page.screenshot({ path: out('docs/unitcard.png'), clip: { x: box.x - 1, y: box.y - 1, width: box.width + 2, height: box.height + 2 } });
  console.log('docs/unitcard.png', Math.round(box.width), Math.round(box.height));
} finally {
  await browser.close();
}
