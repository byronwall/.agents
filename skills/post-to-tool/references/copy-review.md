# A second reader for a copy

Use this when the tool must match a source image one to one: a traced paper, a fitted shape, a redrawn plate. The agent that builds the copy gets used to its own method. A different model looks at the source again, and at the method.

**Who:** a model that did not build it. Claude builds: ask Astra (`gpt-6.3-astra`, High). Codex builds: ask Opus. If neither is available, use a fresh subagent and say so in the report.

## When to ask

| Moment | Ask |
| --- | --- |
| **Before the first trace.** You have the sources and a guess at the method | "Which approach gives a one to one match for this image, and what will go wrong first?" |
| **After the first pair,** and for each item that still looks off | "Which one change would do the most?" |
| **Before you drop or hold an item** | The same question. Do not report "it cannot pass" until the second reader has looked and you have tried its answer |

Ask once for each group of sources that are alike, not once for each item. An item that already reads as its source needs no review.

## What to give

- The source at full size. After the first trace, also the pair at one scale, source on the left.
- The path of the code that makes the copy, and permission to read it and run it in memory. The best answer comes from a test, not from an opinion.
- How the copy is made, in three sentences: how the repeat is found, what is averaged or picked, how ink is told from paper.
- The faults that you see, as facts: "the long stroke breaks away from the crossing". Do not say what you think the cause is.
- The size of the source: how many copies of the motif show, and how many pixels wide one is.

## What to ask for

Before the trace, these choices decide the match. Ask for an answer to each one that applies:

- **Average or one copy?** An average removes wear and noise, and it also removes brush grain and thin lines. One copy keeps them, and it also keeps its own damage.
- **If one copy, which one?** Compare all the whole copies. Do not take the nearest or the first.
- **Which repeat?** The smallest block that is truly the same, with its slant.
- **Trace, fit or redraw?** Trace irregular ink. Fit geometry to the image when the source is geometry.
- **Color:** the profile of the photo, its light, and the flat ink under both.

After the pair, ask for ONE change: the parameter or line, the value, and why. Then at most one fallback. Under 150 words, and no edits.

```bash
codex exec -m gpt-6.3-astra -c model_reasoning_effort=high -s read-only \
  -i <pair.png> -o <answer.md> "$(cat <ask.md>)" < /dev/null > <log> 2>&1
```

Run it in the tool's folder, in the background if you have other work. Keep the question and the answer in the task folder.

## Then

1. Try the one change by itself, and make the pair again at the same scale.
2. Look at the pair. The numbers (match, color distance) help, but they do not decide. If it is not better, try the fallback, then ask once more with the new pair. Stop after two rounds and show Byron the pairs.
3. Run the sweep for that item again. A new trace can change its parts.
4. Report what the second reader changed, and the differences that stay.

## Why this is here

Crossed strokes, a dry-brush cover paper, was held out of Pattern studies on 2026-12-31 as "looks off". The builder had kept one copy of the motif, and had already changed the blur, the threshold and the ink weight. Byron said that it was one small tweak away. Astra compared the four whole copies on the cover and found that the chosen one had a broken stroke. One changed coordinate fixed it, and the paper shipped.
