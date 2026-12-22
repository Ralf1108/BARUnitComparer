// The browser of the scripts (tests/website_smoke.mjs, docs/screenshots.mjs, render_unit/renderer/render.mjs): the first one that really STARTS, not the first one
// that is installed. Playwright's own Chromium, if there is one, is the last choice.
// The environment variable BROWSER names the only one to use: if it does not start, that is an error.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const INSTALLED = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'];

// the Chromium that `npx playwright install` downloaded, the newest first
function playwrightChromium() {
  const home = os.homedir(), out = [];
  for (const dir of [process.env.LOCALAPPDATA && path.join(process.env.LOCALAPPDATA, 'ms-playwright'), path.join(home, '.cache/ms-playwright'), path.join(home, 'Library/Caches/ms-playwright')]) {
    if (!dir || !fs.existsSync(dir)) continue;
    const builds = fs.readdirSync(dir).filter(n => /^chromium-\d+$/.test(n)).sort((a, b) => b.slice(9) - a.slice(9));
    for (const b of builds) for (const exe of ['chrome-win64/chrome.exe', 'chrome-win/chrome.exe', 'chrome-linux64/chrome', 'chrome-linux/chrome', 'chrome-mac/Chromium.app/Contents/MacOS/Chromium']) out.push(path.join(dir, b, exe));
  }
  return out;
}

// Edge can hand over to a new process and end the one that was started (Edge 159: after 30 ms, code 0): Playwright, which talks to the started one, takes that for a
// crash. So: a port of its own (0: Edge picks a free one and writes it into the profile) and a new profile, then connect. Other Edge windows, also ones that another
// program steers, have another profile and another port and are not touched.
const DETACHED_ARGS = ['--headless=new', '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync', '--disable-background-networking',
  '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding', '--hide-scrollbars', '--mute-audio', '--force-color-profile=srgb',
  '--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4'];
async function launchDetached(chromium, exe, args) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'barunit-edge-')), portFile = path.join(profile, 'DevToolsActivePort');
  const removeProfile = () => { try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 }); } catch { /* still in use: a folder in TEMP stays */ } };
  spawn(exe, [...DETACHED_ARGS, ...args, `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' }).on('error', () => {});
  let port = '';
  for (let i = 0; i < 150 && !port; i++) {
    await new Promise(r => setTimeout(r, 100));
    try { const lines = fs.readFileSync(portFile, 'utf8').split('\n'); if (lines.length > 1) port = lines[0]; } catch { /* not yet */ }
  }
  if (!port) { removeProfile(); throw new Error('it opened no port'); }
  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
  // close() of a connected browser only disconnects: end this Edge (its process number comes from the connection), also when the script ends without close()
  const session = await browser.newBrowserCDPSession();
  const { processInfo } = await session.send('SystemInfo.getProcessInfo'), pid = processInfo.find(p => p.type === 'browser').id;
  const kill = () => { try { process.kill(pid); } catch { /* has ended */ } };
  process.once('exit', kill);
  browser.close = async () => {
    await session.send('Browser.close').catch(() => {});
    const runs = () => { try { process.kill(pid, 0); return true; } catch { return false; } };
    for (let i = 0; i < 50 && runs(); i++) await new Promise(r => setTimeout(r, 100));   // it writes into its profile until it has ended
    process.removeListener('exit', kill);
    if (runs()) kill();
    removeProfile();
  };
  return browser;
}

// a program of the PATH (Linux, macOS)
const onPath = name => (process.env.PATH || '').split(path.delimiter).map(d => path.join(d, name)).find(p => fs.existsSync(p));

// exe: the only program to use (else the environment variable BROWSER, else the first one that starts); args: more arguments for it
export async function launchBrowser({ exe = process.env.BROWSER, args = [] } = {}) {
  const { chromium } = createRequire(path.join(root, 'render_unit', 'package.json'))('playwright-core');
  const candidates = exe ? [exe] : [...new Set([...INSTALLED, ...['microsoft-edge', 'google-chrome', 'chromium', 'chrome'].map(onPath), ...playwrightChromium()])].filter(p => p && fs.existsSync(p));
  for (const file of candidates) {
    const ways = [() => chromium.launch({ executablePath: file, headless: true, timeout: 30000, args })];
    if (/edge/i.test(path.basename(file))) ways.push(() => launchDetached(chromium, file, args));
    let why = '';
    for (const start of ways) {
      try {
        const browser = await start();
        console.log(`browser: ${file} (${browser.version()})`);
        return browser;
      } catch (e) { why = e.message.split('\n')[0]; }
    }
    console.log(`note: ${file} does not start (${why})`);
  }
  throw new Error(candidates.length ? 'no browser starts (give the program with BROWSER)' : 'no Edge, Chrome or Chromium found (give the program with BROWSER)');
}
