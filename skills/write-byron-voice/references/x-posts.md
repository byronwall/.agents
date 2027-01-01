# X posts, quote posts and replies

Byron calibrated these preferences in A/B rounds with Grok Bot on his own projects and posts (December 2026). They are his explicit choices, so they outrank the general profile for text on X. The evidence rules in `SKILL.md` still apply: never invent an anecdote, result, preference, opinion or feeling.

Give Byron drafts to review. Never post to X unless he asks for that post.

The blog rule "open with the ordinary context" does not apply here. An X post opens on the tension or the result.

## Assume a stranger

- Open at a level anyone who builds software recognizes: a concrete tension or an everyday builder problem.
  - "Mermaid is great until you want to move one box. Canvas tools are great until an agent needs to edit the diagram."
  - "A 600 ms UI feels like running a command. A 20 ms UI feels like moving something with your hand."
- Frame the whole relatable job (rebuilding Home Assistant on a Raspberry Pi), not one narrow step that assumes the reader knows the project.
- Give setup or backstory half a sentence at most.
- Do not lead with implementation syntax, coordinate systems or product jargon. Give a stranger a reason to care first.
- Do not open with an abstract thesis ("Most tools we use with coding agents weren't built for...").
- Name the builder pattern in plain words. "A throwaway tool" built with an agent turns a personal project into something peers recognize.

## Structure and length

- Write two or three short beats of short to medium declarative sentences.
- Lead with the point. Stop once it is made. Draft short: "a bit verbose" is Byron's most common edit.
- Use one plain verb, not a doubled pair: "filter", not "slice and filter".
- Name the exact payoff for the user: "paste it back into the editor to make changes", not "opens the real diagram".
- Keep a post over 90 characters, so it carries substance.
- When a post has no blog link, pair it with a clear visual (a screenshot or a before/after) if one exists.

## Proof

- Spend numbers on how good the built thing is: performance, tuning, quality, a concrete before/after. Do not spend them to prove that an obvious problem exists. Everyone knows that CSS cuts off the end of a file name.
- Make the before/after plain enough that a reader can judge the result at once.

## Sharing a blog post

- Write a post that stands on its own, with the tension and the result. Never open with "I wrote a post about...".
- Lead with the result or number, not the activity.
- End the post with the blog link, and let the blog's share image be the visual. Do not attach other images, and do not put the link in a reply. Byron chose this on 2026-12-25.
- Before you post, check that the blog page is live, its share image loads, and its card type is `summary_large_image`.
- A quote post shows the quoted post and not the image card. Keep the blog link there too.

## The reply that goes with a quote post

The reply goes under the original post that Byron quoted, never under his own post. It carries something that gets noticed there: a picture that fits their subject, and a link to the blog article, or to the exact page when there is no article. Byron chose this on 2026-12-31.

## Three modes

1. **Deadpan and minimal (default).** Say what you ran or built, give the exact numbers or outcome, land one plain takeaway, and stop.
2. **Dry and self-aware.** Open with a candid builder observation and include a real unexpected detail, such as an agent that cut half a slogan and kept the change.
3. **Reply hook (offer it, do not default to it).** Pair the takeaway with one casual question to a peer, in everyday words. Byron does not normally add questions, so show this as an extra option.
   - Write "When has an agent lied to you about something important?", not "What's the dumbest thing an agent has confidently verified for you?"
   - Assume the reader already has an answer: "How do you burn your extra tokens?"
   - Go straight from the result to the question, with no bridge sentence.

## Last check

Run [polish-pass.md](polish-pass.md). Then check the rules that are stricter on X: no em dashes, no bold, no emoji, no hashtags, and no post that is only a link.

## Calibrating further

Run A/B/C rounds on Byron's real projects and posts. Change one dimension at a time: hook, dryness, length, reply style or question. Add a preference here when he settles on it.
