# Who arrives, and what they do

One file for the tool and for the video. Correct it when new numbers come (`site-metrics`, X analytics). Sources: TASK-0317 `video/feedback.md` and TASK-0321 in `~/Projects/planning`. All from December 2026, a few days of data, and Byron's own visits are not removed.

## The person

Someone on a phone who has never heard of Byron and likes the subject: old papers, snow, color. They followed a post because of a picture. They are not a programmer. They decide in seconds.

The second person is the one that the tool is kept for: **a designer or print person** on a desktop, who wants to take something away.

| Fact | Number |
| --- | --- |
| People who like the posts and do not follow him | 98% |
| Devices of those people | iOS 47%, web 28%, Android 25% |
| Video starts that reach 4.8 s (19 s patterns video) | About 45%. Half: 27%. The end: 11% |
| Largest group on Pattern studies | The browser inside an app, on an iPhone |
| Visitors who changed something | 49%: desktop 69%, phone 42% |
| Changes by a visitor who started | Median 7 |

## What they did in Pattern studies (295 visitors)

Colors 69, another pattern 69, pull the sheet 67, turn 62, scale 58, pattern book 43, palettes 39, editor 36, layers 24, export 18, the original 13.

So the order of the controls is: **how it looks, another one, the hand on the work, then all of them.** The editor, layers and export are for the few who stay, and they can be one step away. No number shows yet whether anybody saved a file.

## What that means

- **Phone first for the first screen.** With the page just opened, the work has at least 60% of a 390 × 660 screen, and the controls are a strip at the bottom. Faults that shipped or nearly shipped: a label that covered 66% of an iPhone 15, and a crystal 115 px wide.
- The one gesture works with a thumb. A tap that closes something does not also change the work. Two fingers zoom. Targets are 44 px.
- Use `100dvh`, not `100vh`: Safari's bars stretch the picture. Check 390 × 664, 375 × 548 and landscape in Playwright WebKit. Say that it is not a real iPhone.
- A browser inside an app cannot download a file. Use the share sheet.
- **The first visit opens on the item and the look of the video,** and one tap on it does what the video showed.
- A plain address shows one thing that comes alive, then the rest. A shared address shows exactly what the sender saw, and offers others like it after that.
