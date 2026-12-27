#!/usr/bin/env node
/**
 * Proves that check-links.mjs finds each kind of bad link, on a small site that has them all, and
 * that it passes the same site once they are gone. Run from a project that has Playwright.
 */
import { spawn } from 'node:child_process';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const script = path.join(path.dirname(fileURLToPath(import.meta.url)), 'check-links.mjs');
const html = (h1, body = '') => ['text/html', `<!doctype html><title>${h1}</title><h1>${h1}</h1>${body}`];
/** A router that takes every click and shows the home page for a path it does not know. */
const ROUTER = `<script>addEventListener('click', e => {
  const a = e.target.closest('a'); if (!a || a.rel === 'external') return;
  e.preventDefault(); history.pushState(null, '', a.href); document.querySelector('h1').textContent = 'Home';
})</script>`;

const good = {
  '/': html('Home', `<a href="/about">About</a> <a href="/about#team">Team</a> <a href="/study.zip">ZIP</a> <a href="/resume.pdf">Resume</a>
    <a href="/data.json" download>Save</a> <a href="/logout">Log out</a> <a href="mailto:a@b.test">Mail</a>`),
  '/about': html('About', '<h2 id="team">Team</h2><a href="/">Home</a>'),
  '/study.zip': ['application/zip', 'PK'],
  '/resume.pdf': ['application/pdf', '%PDF'],
  '/data.json': ['application/json', '{}'],
};
const bad = {
  ...good,
  '/': html('Home', `<a href="/data.json">Status</a> <a href="/gone">Gone</a> <a href="/about#nope">Section</a>
    <a href="/notes.txt">Notes</a> <a href="/pic.png">Picture</a> <a href="/empty">Empty</a> <a href="/app">App</a>
    <a href="/soft" rel="external">Soft</a>`),
  '/app': html('App', `<a href="/account">Account</a>${ROUTER}`),
  '/account': html('Sign in'),
  '/notes.txt': ['text/plain', 'notes'],
  '/pic.png': ['image/png', 'png'],
  '/empty': ['text/html', '<!doctype html><title>Empty</title>'],
  '/soft': html('Page not found'),
};
const EXPECT = [
  /^FAIL \/data\.json: it opens application\/json/m,
  /^FAIL \/gone: .*HTTP 404/m,
  /^FAIL \/about#nope: that page has no section "nope"/m,
  /^FAIL \/notes\.txt: it opens text\/plain/m,
  /^FAIL \/pic\.png: it opens image\/png/m,
  /^FAIL \/empty: the page is blank/m,
  /^FAIL \/soft: it shows "Page not found"/m,
  /^FAIL \/account: a click shows "Home", but the address opens "Sign in"/m,
];

async function run(site, fallback = [404, ...html('Page not found')]) {
  const visited = [];
  const server = http.createServer((req, res) => {
    visited.push(req.url);
    const [status, type, body] = site[req.url] ? [200, ...site[req.url]] : fallback;
    res.writeHead(status, { 'content-type': type }).end(body);
  });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  const child = spawn(process.execPath, [script, `http://127.0.0.1:${server.address().port}`]);
  let out = '';
  child.stdout.on('data', d => (out += d));
  child.stderr.on('data', d => (out += d));
  const code = await new Promise(done => child.on('exit', done));
  server.closeAllConnections();
  server.close();
  return { out, code, visited };
}

const [clean, broken, masked] = await Promise.all([run(good), run(bad), run(good, [200, ...html('Home')])]);
const problems = [];
if (clean.code !== 0) problems.push(`the good site failed:\n${clean.out}`);
if (clean.visited.includes('/logout')) problems.push('it followed the log out link');
if (broken.code !== 1) problems.push('the bad site passed');
for (const line of EXPECT) if (!line.test(broken.out)) problems.push(`missed ${line}`);
if (!/unknown address shows the home page/.test(masked.out)) problems.push('missed the home page fallback');
console.log(problems.length ? `${problems.join('\n')}\n\n${broken.out}` : `Found all ${EXPECT.length + 1} kinds of bad link; the good site passes.`);
process.exit(problems.length ? 1 : 0);
