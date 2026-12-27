---
name: link-audit
description: "Make every link on a site work, and keep it that way: click every link in a real browser, fix what fails, then put a deterministic check in the repo's CI and deploy. Use for `/link-audit`, \"check all the links\", \"broken links\", \"make sure every link works\", \"a link opens JSON\", or adding a link check to a repo."
argument-hint: "<repo path, name or live URL> [-- audit only]"
user-invocable: true
---

# Link audit

Audit a site for bad links, fix them, then leave a check in the repo so they cannot come back. The check is a plain script. No agent clicks anything after this skill ends.

**The standard:** each click takes a visitor to a useful HTML page. These fail: JSON, raw text, a bare picture, a blank page, an error, a missing section, a "not found" page, and a click that shows something else than the address does. A ZIP or a link with `download` may hand over a file, and a PDF may open in the browser.

## Why ordinary checks miss these

draftably.dev had a dead Status link and a dead "Get an API key" button while its browser tests passed.

- **The router took the click.** A client router handles every same-origin link. A link to a path that another service answers never left the page. `curl` on the address worked, so a checker that only fetches addresses passes.
- **The tests ran under another base path.** Under `/draftably/` the router left those links alone. Test at the base path the live site uses.
- **The fallback route was the home page.** A dead link looked like a working one. An unknown address must say "Page not found".

`scripts/check-links.mjs` clicks each link, opens the same address directly, and compares the headlines. It also asks for an address that does not exist and learns how the site says "not found".

## 1. Audit

Run from a project that has Playwright installed (`playwright`, `playwright-core` or `@playwright/test`). `~/Projects/diagram-studio` has it.

```sh
caffeinate -i node ~/.agents/skills/link-audit/scripts/check-links.mjs https://example.com --external
```

- The options are at the top of the script. A large site needs `--max-pages` and `--sample`; the NOTE lines say how much a run left out. Report those numbers.
- Without `caffeinate`, a Mac that sleeps in the middle gives false network failures.
- It does not open menus or dialogs, sign in, or follow log out and delete links. Read the code for links that only show after a click.
- Confirm each kind of failure by hand once before you fix it.

If Byron asked for an audit only, report the failures and stop here.

## 2. Fix

Read the repo's own rules and tests about links first. Then fix the cause, not each link.

| Failure | Fix |
| --- | --- |
| A click shows another page than the address | Tell the router which paths it does not own, in one place that the server's routing also uses. |
| An unknown address shows the home page | Add a "Page not found" route, and list the real home paths. |
| It opens JSON | Make a small page that says what the data means, such as `/status`. |
| It opens raw text or a picture | Show it on the page or in the site's viewer. If people want the file, add `download`. |
| No such section | Give the heading its id, or correct the link. |
| Another site answers 404 | Point to its new address, or remove the link. |

Run the audit again until it reports 0 failed.

## 3. Keep it

1. Copy `check-links.mjs` to the repo's `scripts/` and add a package script, `check:links`. Add `playwright-core` as a dev dependency if the repo has no Playwright.
2. **In CI, on each pull request:** build at the live base path, serve the build, and run `check:links http://localhost:<port> --as https://<live site>`. Leave out `--external`, so that another site cannot fail a pull request. Put it in a job that the branch rule requires; a new job is not required by default.
3. **In the deploy:** run it on the build before the deploy, then on the live site with `--external` after it. Cloudflare's servers take a new build one after another, so first wait until ten answers in a row name the new build's script (`deployed()` in draftably's `scripts/prove-links.mjs`). Without the wait, the check reads old pages and fails a good deploy.
4. If the local server does not run a service that the live site has (accounts, an API), serve a stand-in page for its pages. Use `--skip` only when you cannot, and say what it leaves out.
5. Install the browser with `playwright-core install chromium-headless-shell`.
6. Put the bug back, run the check, and see it fail. Then restore the fix. A check that has not failed once is not proven.
7. Aim for about a minute. If it is slower, lower `--sample` before you lower `--max-pages`.

draftably has a version of its own, made before this skill: `scripts/prove-links.mjs`, with its CI step in `.github/workflows/ci.yml` and its deploy steps in `deploy.yml`. Use its workflow steps as the example.

## Report

Give the pages opened, the links seen, the destinations clicked, what a run left out, each failure with its fix, and where the check now runs.

## Change the script

Run `node scripts/self-test.mjs` from a project that has Playwright. It serves a small site with each kind of bad link and fails if the script misses one. Add a case there for each new kind.
