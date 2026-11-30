# Local additions and corrections

These win over SKILL.md. `byron-ui-taste` wins over both.

## Order of fixes
Delete the motion, then reduce it, then fix easing, origin, interruption,
GPU cost, timing, polish and access. Name each animation's purpose or remove it.

## Dense desktop apps
- No motion on keyboard actions, arrow-key highlight, tab or sidebar switches,
  or query changes. Keep byron-ui-taste's page View Transition.
- No transition on a row or menu-item hover fill that the pointer sweeps across.
- No mount or refresh motion on charts, numbers or table rows.
- No spinner or shimmer for work that ends in under 300 ms.
- One entrance per container. No stagger on menus, palettes, tabs or lists.
- Default spring bounce is 0. Add bounce only after a drag release.
- A dialog and its overlay share one duration.
- Reuse the app's duration and easing tokens.

## Removing motion
- Remove the hidden start state first (`opacity: 0`, reveal class).
- Remove `transitionend` and `animationend` waits, exit callbacks and
  duration-sized timeouts. Move focus at once.
- Grep each removed keyframe and token name.

## Dragging (splitters, sheets, handles)
- While the pointer is down: 1:1, no transition or spring.
- Set `touch-action` so the other axis still scrolls.
- Lock direction after about 10 px.
- Write the element's style, not app state, on each move.

## Performance
- Name the cause before the fix: property, busy main thread, per-frame state,
  content size, CSS variables, blur, `will-change`.
- Do not animate `box-shadow` or `margin-left`.
- After a fade-out, set `visibility: hidden`.

## Corrections to the samples in SKILL.md
- Reduced motion: adding a fade does not stop an existing transform transition.
  Also set `transition-property` to opacity and color, or reset the moved state.
- Stagger: items 5 and later get no delay, so they enter early. Give every item
  a delay (cap it). `forwards` also blocks later hover and active transforms;
  use `backwards` and put the end state in the base rule.
- Swipe dismiss: check the drag direction and a minimum distance before the
  velocity test. A 2 px, 10 ms jitter passes `velocity > 0.11`.
- Spring `stiffness: 100, damping: 10` has damping ratio 0.5. That is a visible
  overshoot, not a subtle one.
- Hold to delete: the CSS only paints. Gate the action on a timer, cancel on
  pointer leave, and handle the keyboard.
- A scale animation on a modal centered with `translate(-50%, -50%)` overwrites
  the centering. Use the `scale` property, or center with grid.

## SolidJS
- `<Show>` removes a node at once. An exit animation needs a presence wrapper
  or a headless library that waits for it.
- Use the library's transform-origin variable on popovers. Check its docs for
  the name and for whether exit waits on transitions or only on animations.

## Dialogs, drawers and toasts
From Emil's fixes and replies on Sonner and Vaul. Sources: planning TASK-0104.

- Keep a select or menu popup inside its modal drawer or dialog. A popup
  portaled to `body` is blocked by the modal.
- Report success only after you check the response status. `fetch()` resolves
  on a 404 or 500.
- Show a page-level toast after the modal closes, not over it.
- In a draggable surface, skip the swipe while text is selected.
- After an overlay closes, restore the scroll position only if the page did not
  change.
- When an overlay changes a host style, restore the earlier value, not a fixed
  one.
- Share one form body between the desktop dialog and the mobile sheet. Switch
  only the container.
- Test dismiss then immediate reuse of one toast id, and a fast flick in a
  direction that must not dismiss.
- A loading state ends when the operation ends. Do not add a generic timeout in
  the toast.
- Keep app-specific behavior in a wrapper, not in the shared primitive.

## Mobile web
- `100dvh` for app shells; not `100vh`.
- Inputs at 16 px or more under `(pointer: coarse)`. Never disable zoom.
- `viewport-fit=cover` plus `env(safe-area-inset-*)` on fixed bars and sheets.
- `overscroll-behavior: none` on the app root, `contain` on inner scrollers.
- `touch-action: manipulation` on controls. An `:active` state before you clear
  the tap highlight.
- `user-select: none` on controls only, never on rows that hold readable text.
- 44 px touch targets under `(pointer: coarse)`; 24 px stays the desktop floor.
