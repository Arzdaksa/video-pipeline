// bang-motion page -> stills or MP4, frame by frame (same method as bang-motion's snap.mjs / export-frames.mjs,
// adapted to a 9:16 stage and piped straight into ffmpeg).
//   node render.mjs <index.html> "<query>" snap <outdir> <t> [<t> ...]
//   node render.mjs <index.html> "<query>" export <out.mp4> [fps=30]
// The page must expose window.OPENER = {ready, seek(t), DURATION, W, H}.
import puppeteer from 'puppeteer';
import { pathToFileURL } from 'node:url';
import { mkdir } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import path from 'node:path';

const [page_, query, mode, out, ...rest] = process.argv.slice(2);
if (!mode) { console.log('usage: node render.mjs <index.html> "<query>" snap <dir> <t...> | export <out.mp4> [fps]'); process.exit(1); }
const url = pathToFileURL(path.resolve(page_)).href + '?clean=1&' + (query || '');
const browser = await puppeteer.launch({ headless: true, args: ['--allow-file-access-from-files'] });
const page = await browser.newPage();
page.on('pageerror', e => { console.error('PAGEERROR', e.message); process.exitCode = 2; });
page.on('console', m => m.type() === 'error' && console.error('CONSOLE', m.text()));
await page.goto(url, { waitUntil: 'load' });
await page.waitForFunction('window.OPENER && window.OPENER.ready', { timeout: 60000 });
const { W, H, D } = await page.evaluate(() => ({ W: OPENER.W, H: OPENER.H, D: OPENER.DURATION }));
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });

const at = t => page.evaluate(async time => {
  OPENER.seek(time);
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  OPENER.seek(time);   // twice: GSAP writes styles, then the render loop draws
}, t);

if (mode === 'snap') {
  await mkdir(out, { recursive: true });
  for (const ts of rest) { await at(+ts); await page.screenshot({ path: `${out}/t${(+ts).toFixed(2)}.png` }); }
} else {
  const fps = +(rest[0] || 30), n = Math.round(D * fps);
  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < n; i++) {
    await at(i / fps);
    const buf = await page.screenshot({ type: 'png', optimizeForSpeed: true });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % fps === 0) process.stdout.write(`\r${out}: ${i}/${n}`);
  }
  ff.stdin.end();
  const code = await new Promise(r => ff.on('close', r));
  if (code) { console.error('ffmpeg failed'); process.exitCode = 1; }
  console.log(`\r${out}: ${n} frames, ${D}s`);
}
await browser.close();
