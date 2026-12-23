/**
 * MOCK: a quiet icon in the bottom left corner that lists every mockup, says what each one is, and opens it.
 * No framework and no dependencies: copy it into the mock folder and call `mountMockSwitcher` once, on every page,
 * with or without a mock open. It takes its colors and font from the page, so it follows light and dark themes.
 * Add `shot` to the URL (`#mock=r1-a&shot`) to leave it out of a screenshot.
 */
export type MockEntry = {
  /** The label in the URL, the shot's file name and the reviewer's notes, such as `map-c`. */
  label: string;
  /** What it is, in a few plain words. */
  name: string;
  /** One sentence: what it does and what to try. */
  summary: string;
  recommended?: boolean;
  /** Every other state it has. `state` is the URL value; the plain label opens the first state. */
  states?: { state: string; name: string }[];
};
export type MockGroup = { topic: string; mocks: MockEntry[] };
export type MockSwitcherOptions = {
  groups: MockGroup[];
  /** What is on screen now. Leave `label` out when no mock is open. */
  current: { label?: string; state?: string };
  /** The URL that opens a mock, or the plain app when `label` is undefined. */
  href: (label?: string, state?: string) => string;
};

const CSS = `
:host { all: initial; position: fixed; left: 8px; bottom: 8px; z-index: 2147483647; font: 13px/18px var(--font); color: var(--ink); }
* { box-sizing: border-box; }
button, a { font: inherit; color: inherit; text-decoration: none; cursor: pointer; }
.open { display: grid; place-items: center; width: 24px; height: 24px; padding: 0; border: 0; border-radius: 6px; background: transparent; opacity: .45; outline: none; }
.open:hover, .open:focus-visible, .open[aria-expanded=true] { opacity: 1; background: color-mix(in srgb, var(--ink) 10%, var(--page)); }
.open:active { background: color-mix(in srgb, var(--ink) 18%, var(--page)); }
.panel { position: absolute; left: 0; bottom: 32px; width: min(640px, calc(100vw - 16px)); max-height: calc(100vh - 56px); overflow: hidden auto; scrollbar-gutter: stable; padding: 8px; border-radius: 8px; background: var(--page); box-shadow: 0 0 0 1px color-mix(in srgb, var(--ink) 14%, transparent), 0 8px 28px rgb(0 0 0 / .18); }
.panel[hidden] { display: none; }
h2 { margin: 8px 8px 1px; font-size: 12px; line-height: 16px; font-weight: 400; color: var(--muted); }
.mock { padding: 3px 8px 4px; border-radius: 6px; }
.mock.on { background: color-mix(in srgb, var(--ink) 8%, var(--page)); }
.main { display: block; margin: -3px -8px 0; padding: 3px 8px 0; border-radius: 6px; outline: none; }
.main:hover .name, .main:focus-visible .name, .state:hover, .state:focus-visible { text-decoration: underline; text-underline-offset: 3px; }
.head { display: flex; gap: 8px; }
.name { font-weight: 600; }
.pick { color: var(--muted); }
.label { margin-left: auto; color: var(--muted); }
.summary { display: block; color: var(--muted); }
.states { display: flex; flex-wrap: wrap; gap: 0 14px; }
.state { outline: none; white-space: nowrap; }
.state.on { font-weight: 600; }
`;

const ICON = `<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" aria-hidden="true"><path d="M8 1.8 14.2 5 8 8.2 1.8 5 8 1.8Z"/><path d="m1.8 8 6.2 3.2L14.2 8M1.8 11l6.2 3.2 6.2-3.2"/></svg>`;

export function mountMockSwitcher(options: MockSwitcherOptions): void {
  document.querySelector("mock-switcher")?.remove();
  if(/[#&?]shot\b/.test(location.href)) return;
  const { current, groups, href } = options;
  const make = <K extends keyof HTMLElementTagNameMap>(tag: K, className = "", text = "") => {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    return element;
  };
  // A mock is read once, when the page loads, so opening one is a reload even where only the hash changes.
  const link = (className: string, label?: string, state?: string) => {
    const element = make("a", className);
    element.href = href(label, state);
    element.addEventListener("click", event => {
      if(event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      history.pushState(null, "", element.href);
      location.reload();
    });
    return element;
  };

  const host = document.createElement("mock-switcher");
  const root = host.attachShadow({ mode: "open" });
  root.append(make("style", "", CSS));

  const panel = make("div", "panel");
  panel.id = "panel";
  panel.hidden = true;
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", "Mockups");

  const row = (mock: Omit<MockEntry, "label"> & { label?: string }) => {
    const open = mock.label === current.label;
    const item = make("div", open ? "mock on" : "mock");
    const main = link("main", mock.label);
    if(open) main.setAttribute("aria-current", "page");
    const head = make("span", "head");
    head.append(make("span", "name", mock.name));
    if(mock.recommended) head.append(make("span", "pick", "Recommended"));
    if(mock.label) head.append(make("span", "label", mock.label));
    main.append(head, make("span", "summary", mock.summary));
    item.append(main);
    if(mock.states?.length) {
      const states = make("div", "states");
      for(const each of mock.states) {
        const state = link(open && each.state === current.state ? "state on" : "state", mock.label, each.state);
        state.textContent = each.name;
        states.append(state);
      }
      item.append(states);
    }
    return item;
  };

  panel.append(row({ name: "The app, no mock", summary: "The working prototype as it is now, with no mockup open." }));
  for(const group of groups) panel.append(make("h2", "", group.topic), ...group.mocks.map(row));

  const button = make("button", "open");
  button.type = "button";
  button.innerHTML = ICON;
  const shown = groups.flatMap(group => group.mocks).find(mock => mock.label === current.label);
  button.title = shown ? `Mockup: ${shown.name}` : "Mockups";
  button.setAttribute("aria-label", button.title);
  button.setAttribute("aria-controls", "panel");

  const paint = () => {
    // The page's own colors and font, read when needed because a theme can change while the page is open.
    const page = getComputedStyle(document.body);
    const pixel = document.createElement("canvas").getContext("2d")!;
    pixel.fillStyle = page.color;
    pixel.fillRect(0, 0, 1, 1);
    const [red, green, blue] = pixel.getImageData(0, 0, 1, 1).data;
    const surface = red! + green! + blue! < 384 ? "#fff" : "#1d1d1f";
    host.style.setProperty("--page", surface);
    host.style.setProperty("--ink", page.color);
    host.style.setProperty("--muted", `color-mix(in srgb, ${page.color} 68%, ${surface})`);
    host.style.setProperty("--font", page.fontFamily);
  };
  const show = (open: boolean) => {
    paint();
    panel.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
    if(open) panel.querySelector(".on")?.scrollIntoView({ block: "nearest" });
  };
  button.addEventListener("click", () => show(panel.hidden));
  root.append(panel, button);

  // The app must not see these: a press here isn't a press on its map, or outside its dialog.
  for(const type of ["pointerdown", "mousedown", "click", "keydown", "wheel", "contextmenu"]) {
    host.addEventListener(type, event => event.stopPropagation());
  }
  host.addEventListener("keydown", event => {
    if(event.key !== "Escape" || panel.hidden) return;
    show(false);
    button.focus();
  });
  window.addEventListener("pointerdown", event => {
    if(!panel.hidden && !event.composedPath().includes(host)) show(false);
  }, true);

  document.body.append(host);
  show(false);
}
