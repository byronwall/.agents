// The draftably checkout already has playwright-core and its browser.
import { createRequire } from 'node:module'; import { homedir } from 'node:os';
export const { chromium } = createRequire(homedir() + '/Projects/diagram-studio/package.json')('playwright-core');
