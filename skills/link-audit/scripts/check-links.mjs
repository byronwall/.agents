#!/usr/bin/env node
/**
 * Opens every page of a site, clicks through to every destination, and fails when a link does not
 * reach a useful HTML page. No agent and no judgement: the same site gives the same answer.
 *
 *   node check-links.mjs <url> [options]
 *
 *   --as <origin>       the live origin; links to it are checked on <url> (for a local build)
 *   --external          also ask links to other sites (use on the live site, not on a pull request)
 *   --add <path>        a page that nothing links to and the sitemap leaves out; repeatable
 *   --skip <regex>      links to leave alone, matched on the full URL; repeatable
 *   --max-pages <n>     pages to open (default 200)
 *   --sample <n>        destinations to click for each parent path, such as /item/… (default 25)
 *
 * It needs playwright, playwright-core or @playwright/test in the folder it runs from.
 * Copied from Byron's `link-audit` skill, which holds the notes and the self-test.
 */
import { createRequire } from 'node:module';
import path from 'node:path';
import { parseArgs } from 'node:util';

const { values: opt, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    as: { type: 'string' },
    external: { type: 'boolean', default: false },
    add: { type: 'string', multiple: true, default: [] },
    skip: { type: 'string', multiple: true, default: [] },
    'max-pages': { type: 'string', default: '200' },
    sample: { type: 'string', default: '25' },
  },
});
if (!positionals[0]) throw new Error('Usage: check-links.mjs <url> [options]');
const start = new URL(positionals[0]);
const origin = start.origin;
const alias = opt.as && new URL(opt.as).origin;
const maxPages = Number(opt['max-pages']);
const sample = Number(opt.sample);
const TABS = 6;
/** A link that changes something when it is followed is never clicked. */
const skip = [/\/(log-?out|sign-?out|unsubscribe|delete|revoke)\b/i, ...opt.skip.map(s => new RegExp(s))];
/** Files a browser saves without leaving the page. A PDF is fine too: a browser shows it as a document. */
const DOWNLOAD = /^application\/(zip|gzip|x-gzip|octet-stream|x-apple-diskimage)/;

const need = createRequire(path.join(process.cwd(), 'package.json'));
const playwright = ['playwright-core', 'playwright', '@playwright/test']
  .map(name => {
    try {
      return need(name);
    } catch {
      return null;
    }
  })
  .find(Boolean);
if (!playwright) throw new Error('No Playwright here. Run from a project that has it installed.');

const failures = new Map();
const notes = [];
const refused = new Map();
/** One line for each destination and reason, with the first page that has the link. */
const fail = (href, from, why) => {
  const key = `${href}: ${why}`;
  if (!failures.has(key)) failures.set(key, from);
};
const short = error => error.message.split('\n')[0];
const tidy = pathname => pathname.replace(/\/$/, '') || '/';
const address = url => `${tidy(url.pathname)}${url.search}`;

async function each(items, work) {
  const queue = [...items];
  await Promise.all(
    Array.from({ length: TABS }, async () => {
      while (queue.length) await work(queue.shift());
    }),
  );
}

const browser = await playwright.chromium.launch();
// As a browser asks: some addresses answer other clients with plain text.
const request = await playwright.request.newContext({ extraHTTPHeaders: { accept: 'text/html,*/*' } });

/** Each visit is a first visit: a page that remembers the last one can show other links. */
async function visit(work) {
  const context = await browser.newContext();
  try {
    // The check's own visits are not traffic, and it reads words, so pictures only slow it down.
    await context.route(/googletagmanager\.com|google-analytics\.com|plausible\.io/, r => r.abort());
    await context.route(/\.(png|jpe?g|gif|webp|avif|mp4|webm|mov|woff2?)(\?|$)|\/_next\/image/i, r =>
      r.request().isNavigationRequest() ? r.continue() : r.abort(),
    );
    return await work(await context.newPage());
  } finally {
    await context.close();
  }
}

/** Waits until the page has loaded and its text and links stop changing, at most 5 seconds. */
async function settle(page) {
  await page.waitForLoadState('load', { timeout: 30000 });
  let last = '';
  for (let same = 0, i = 0; same < 3 && i < 33; i++) {
    await page.waitForTimeout(150);
    const now = await page
      .evaluate(() => `${document.links.length} ${document.body?.innerText.length} ${location.href}`)
      .catch(() => '');
    same = now && now === last ? same + 1 : 0;
    last = now;
  }
}
const open = async (page, url) => {
  const res = await page.goto(url, { waitUntil: 'load', timeout: 30000 });
  await settle(page);
  return res;
};

/** What a reader would call the page: its headline, or its title when it has none. */
const nameOf = page =>
  page.evaluate(() => {
    const h1 = [...document.querySelectorAll('h1')].find(h => h.checkVisibility());
    return (h1?.innerText || document.title).replace(/\s+/g, ' ').trim();
  });
const blank = page =>
  page.evaluate(
    () =>
      !document.body?.innerText.trim() && !document.querySelector('canvas, svg, img, video, iframe'),
  );

// How the site answers an address that does not exist.
const missing = await visit(async page => {
  const res = await open(page, `${origin}/no-such-page-link-audit`);
  return { status: res.status(), name: await nameOf(page) };
});
const home = await visit(async page => {
  const res = await open(page, start.href);
  if (!res.ok()) throw new Error(`${start.href} answers HTTP ${res.status()}`);
  return nameOf(page);
});
if (missing.name === home)
  fail('/no-such-page-link-audit', 'any page', 'an unknown address shows the home page, which hides dead links');
if (missing.status === 200)
  notes.push('An unknown address answers HTTP 200, not 404. Search engines will index it.');

// Open every page the sitemap lists or a link reaches.
const queue = [start.href, ...opt.add.map(p => new URL(p, origin).href)];
const sitemap = await request.get(`${origin}/sitemap.xml`).catch(() => null);
if (sitemap?.ok())
  for (const [, loc] of (await sitemap.text()).matchAll(/<loc>\s*([^<\s]+)\s*<\/loc>/g)) {
    const url = new URL(loc.replaceAll('&amp;', '&'));
    if (!/\.xml$/.test(url.pathname)) queue.push(`${origin}${url.pathname}${url.search}`);
  }

const known = new Set();
const ids = new Map();
const inside = new Map();
const sections = new Map();
const outside = new Map();
const byParent = new Map();
let links = 0;
let unopened = 0;
let unclicked = 0;

const isFile = url => /\.(?!html?$)[a-z][a-z0-9]{1,5}$/i.test(url.pathname);
const enqueue = url => {
  const key = address(url);
  if (known.has(key) || isFile(url)) return false;
  known.add(key);
  return true;
};
/** Keeps the first few of a long list of alike pages, such as /item/1, /item/2 and so on. */
const sampled = (group, url) => {
  const parent = `${group} ${path.posix.dirname(tidy(url.pathname))}${url.search ? ' ?' : ''}`;
  const n = (byParent.get(parent) ?? 0) + 1;
  byParent.set(parent, n);
  return n <= sample;
};

const read = from =>
  visit(async page => {
    const res = await open(page, from);
    if (!res.ok()) throw new Error(`HTTP ${res.status()}`);
    return page.evaluate(() => ({
      ids: [...document.querySelectorAll('[id], a[name]')].map(e => e.id || e.name),
      links: [...document.querySelectorAll('a')]
        .map(a => [a, a.getAttribute('href') ?? a.getAttribute('xlink:href')])
        .filter(([, href]) => href)
        .map(([a, href]) => {
          let url = null;
          try {
            url = new URL(href, document.baseURI).href;
          } catch {}
          return { href, url, download: a.hasAttribute('download') };
        }),
    }));
  });

let opened = 0;
let batch = [...new Set(queue)].map(u => new URL(u)).filter(enqueue);
while (batch.length) {
  const room = Math.max(0, maxPages - opened);
  unopened += Math.max(0, batch.length - room);
  const now = batch.slice(0, room);
  opened += now.length;
  const next = [];
  const found = new Map();
  await each(now, async from => {
    try {
      found.set(from.href, await read(from.href).catch(() => read(from.href)));
    } catch (error) {
      fail(address(from), 'the sitemap or a link', `the page did not load: ${short(error)}`);
    }
  });
  // In page order, so that a sample is the same on each run.
  for (const from of now) {
    const page = found.get(from.href);
    if (!page) continue;
    ids.set(address(from), new Set(page.ids));
    for (const link of page.links) {
      links++;
      if (!link.url) {
        fail(link.href, address(from), 'the address is not valid');
        continue;
      }
      const url = new URL(link.url);
      if (!/^https?:$/.test(url.protocol) || skip.some(s => s.test(url.href))) continue;
      if (url.origin !== origin && url.origin !== alias) {
        outside.set(url.href.split('#')[0], address(from));
        continue;
      }
      const own = new URL(`${url.pathname}${url.search}${url.hash}`, origin);
      const item = { ...link, target: own.href, from: from.href };
      if (own.hash) sections.set(`${address(own)}${own.hash}`, item);
      // Parts of a site can handle clicks on their own, so a link is tried once in each part.
      const part = from.pathname.split('/')[1];
      const key = `${part} ${address(own)}`;
      if (inside.has(key)) continue;
      if (!sampled(part, own)) {
        inside.set(key, null);
        unclicked++;
        continue;
      }
      inside.set(key, item);
      if (enqueue(own)) next.push(own);
    }
  }
  batch = next;
}

for (const link of sections.values()) {
  const url = new URL(link.target);
  let id = url.hash.slice(1);
  try {
    id = decodeURIComponent(id);
  } catch {}
  const has = ids.get(address(url));
  // `#key=value` and `#/route` hold state, not a section. `#top` always works.
  if (has && id && id !== 'top' && !/[=/]/.test(id) && !has.has(id))
    fail(link.href, address(new URL(link.from)), `that page has no section "${id}"`);
}

/** The page a direct visit to each address shows, opened once. */
const direct = new Map();
const visitDirect = href => {
  if (!direct.has(href))
    direct.set(
      href,
      visit(async page => {
        const res = await open(page, href);
        return { status: res.status(), name: await nameOf(page), blank: await blank(page), at: page.url() };
      }),
    );
  return direct.get(href);
};

/** Click the link as a visitor does. Returns what went wrong, or null. */
async function click(link) {
  const res = await request.get(link.target);
  const type = (res.headers()['content-type'] ?? 'no type').split(';')[0];
  if (!res.ok()) return `HTTP ${res.status()}`;
  if (link.download || DOWNLOAD.test(type) || type === 'application/pdf') return null;
  if (!/^(text\/html|application\/xhtml)/.test(type)) return `it opens ${type}, not a page`;

  const target = link.target.split('#')[0];
  const want = await visitDirect(target).catch(error => {
    direct.delete(target);
    throw error;
  });
  if (want.blank) return 'the page is blank';
  if (missing.name !== home && want.name === missing.name) return `it shows "${want.name}"`;

  return visit(async page => {
    await open(page, link.from);
    const before = new URL(page.url());
    const clicked = await page.evaluate(({ href, target }) => {
      const a = [...document.querySelectorAll('a')].find(
        a => (a.getAttribute('href') ?? a.getAttribute('xlink:href')) === href,
      );
      if (!a) return false;
      // Stay in this tab, and on this build when the link names the live site.
      a.removeAttribute('target');
      if (/^(https?:)?\/\//.test(href)) a.setAttribute('href', target);
      a.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, composed: true }));
      return true;
    }, { href: link.href, target: link.target });
    // A link in changing content (a feed) can be gone; its address was checked above.
    if (!clicked || address(new URL(link.target)) === address(before)) return null;
    const left = await page
      .waitForURL(url => address(url) !== address(before), { timeout: 15000, waitUntil: 'commit' })
      .then(() => true)
      .catch(() => false);
    if (!left) return address(new URL(want.at)) === address(before) ? null : 'the click went nowhere';
    await settle(page);
    const got = await nameOf(page);
    // A client router that takes a link it has no page for shows something else than a full load.
    if (got !== want.name) return `a click shows "${got}", but the address opens "${want.name}"`;
    return null;
  });
}

const targets = [...inside.values()].filter(Boolean);
await each(targets, async link => {
  const attempt = () => click(link).catch(short);
  // A second try, so one dropped request does not fail the run.
  let why = await attempt();
  if (why) {
    direct.delete(link.target.split('#')[0]);
    why = await attempt();
  }
  if (why) fail(link.href, address(new URL(link.from)), why);
});

if (opt.external)
  await each(outside, async ([url, from]) => {
    try {
      const res = await fetch(url, {
        headers: { 'user-agent': 'Mozilla/5.0 (link check)', accept: 'text/html' },
        signal: AbortSignal.timeout(20000),
      });
      await res.body?.cancel();
      const type = (res.headers.get('content-type') ?? 'no type').split(';')[0];
      // Many sites refuse automated visits, so only a page that is gone is a dead link.
      if ([404, 410].includes(res.status)) fail(url, from, `HTTP ${res.status}`);
      else if (!res.ok) {
        const why = `${new URL(url).host} refused the check with HTTP ${res.status}`;
        refused.set(why, (refused.get(why) ?? 0) + 1);
      }
      else if (/json|xml$|text\/plain/.test(type) && !/xhtml/.test(type))
        fail(url, from, `it opens ${type}, not a page`);
    } catch (error) {
      notes.push(`${url} (on ${from}) did not answer: ${error.cause?.code ?? error.message}`);
    }
  });

await browser.close();
if (unopened) notes.push(`${unopened} pages were not opened. Raise --max-pages to open them.`);
if (unclicked) notes.push(`${unclicked} links to alike pages were not clicked. Raise --sample to click them.`);
for (const [why, n] of refused) console.log(`NOTE ${why}: ${n} links not checked`);
for (const line of notes) console.log(`NOTE ${line}`);
for (const [line, from] of failures) console.log(`FAIL ${line} (on ${from})`);
console.log(
  `${opened} pages, ${links} links. Clicked ${targets.length} destinations, checked ${sections.size} sections, ` +
    `${opt.external ? 'asked' : 'did not ask'} ${outside.size} other sites' pages. ${failures.size} failed.`,
);
process.exit(failures.size ? 1 : 0);
