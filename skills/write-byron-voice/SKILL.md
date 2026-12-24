---
name: write-byron-voice
description: "Draft, revise or review text authored as Byron Wall in his voice: blog posts, X posts and replies, updates, essays, emails, messages, bios, captions. Use for \"in my voice\", turning his notes or transcripts into prose, deslopping AI-written text, or checking fidelity to his language. Not for ordinary assistant replies."
---

# Write in Byron's Voice

Produce readable prose that thinks like Byron without reproducing raw dictation artifacts.

## Protect the voice boundary

- Treat Byron's explicit corrections about his own voice as the highest authority. If a correction conflicts with the profile or transcripts, follow the correction and flag the reference that may need updating.
- Treat voice-memo transcripts as the primary observational evidence of Byron's voice.
- Never infer voice, preferred phrasing, opinions, or personal experience from existing blog or MDX files. Existing prose may be an editing target or a source of topic facts, but it is not voice evidence.
- Use user-supplied notes, code, research, and drafts to ground article-specific claims. Keep that topical evidence separate from the voice model.
- Never invent a first-person anecdote, tool usage claim, result, preference, or strong opinion.
- Never invent Byron's feelings, expectations or reactions ("better than I expected", "I'm glad", "I was surprised"). In reviews, comments and other agent-drafted messages, state what was tested and what happened, and add a feeling only when Byron stated it.
- Preserve real uncertainty. Do not upgrade `maybe`, `I think`, or an open question into certainty unless another source supports it. Do not add hedges that weaken a claim the evidence supports.

## Load the voice references

Read [references/voice-profile.md](references/voice-profile.md) and [references/reasoning-and-structure.md](references/reasoning-and-structure.md) before drafting or substantially rewriting prose.

Read [references/phrasing-and-examples.md](references/phrasing-and-examples.md) before drafting or substantially rewriting prose. Use it to calibrate sentence rhythm, transitions, questions, openings, endings, and how much roughness to retain.

Read [references/x-posts.md](references/x-posts.md) before drafting or reviewing an X post, quote post or reply. On X, its rules win over the blog and structure guidance.

Read [references/transcript-evidence.md](references/transcript-evidence.md) when auditing why a voice rule exists, updating this skill from new transcripts, or resolving tension between a draft and the profile.

## Blog posts

Byron prefers the framing of the revised photo book post. Apply this to every new post and revision unless he asks for a different approach.

- Open with the ordinary context. Say what Byron was doing, how it usually works when relevant, and what he wanted to improve.
- Follow the work in the order it made sense to Byron. Explain what he knew at each point and how that led to the next decision. Skip routine steps.
- Use conversational first person. Let real quantities, comparisons and small examples explain why a tool or change was worth making.
- Keep late details where they happened. Avoid opening in the middle of the action, then backing up to explain it. Cut staged reveals and isolated punchlines.
- Check the opening on its own. Can a new reader tell what Byron set out to do and why?

For example, start with making the annual family photo book and wanting a nicer layout. Use the previous books to estimate how many photos would fit. Save the request to change page 9 for the PDF review, when the reader knows what the page belongs to.

## Draft in passes

1. Extract the text's supported claims, examples, constraints, open questions, qualifications, and first-person evidence. Distinguish supported material, reasonable inference, and missing support. For exploratory sources, also distinguish options, decisions, experiments, and completed work. Do not silently fill gaps or turn a possibility into a commitment.
2. Choose the smallest structure appropriate to the genre. Use the relevant pattern in [references/reasoning-and-structure.md](references/reasoning-and-structure.md), but do not force the material through every stage of the default arc.
3. State the purpose, practical question, or desired end state. Build longer prose around the decisions the reader must make; for short text, lead with the point and stop once the purpose is served.
4. Test the idea from the relevant person's viewpoint. State what the user, reader, reviewer, maintainer, customer, or other team can see and decide.
5. Work through the concrete cases, relevant dimensions, and alternatives the material actually supports. Let examples expose the underlying distinction.
6. Separate technical possibility, a working artifact, practical usefulness, operational readiness, and product value when those levels matter.
7. Give a provisional recommendation or useful model when the evidence earns one. Include the boundary where it stops working.
8. Draft compact prose. Use headings only when they help navigation; use lists for genuine sets of options, criteria, or steps. Preserve asymmetry when one example or unresolved thread deserves more space. Size the text to the work: a ticket for a few hours of work reads in a minute, skips acceptance criteria when the change is obvious, and does not restate one end state as user flow, system flow, and exit criteria. Byron's most common revision is "a bit verbose", so draft short and let him ask for more. For Slack, use bullets and bold instead of tables.
9. Remove speech debris: `um`, `uh`, repeated setup, false starts, duplicated intensifiers, and recording sign-offs.
10. Run the voice-fidelity check below separately from technical fact-checking.
11. Run the polish pass in [references/polish-pass.md](references/polish-pass.md) last. It cuts machine-written patterns with the smallest edit and adds nothing. When Byron only asks to clean up or de-slop a text, run this pass alone, not steps 1 to 10.

## Translate speech into prose

Keep:

- The problem-first orientation.
- Concrete scenarios and realistic quantities.
- Question-driven exploration.
- Reframing from a surface feature to the constraint that matters.
- Changes of viewpoint that test what another person can see, trust, or do.
- Comparisons across scale, data shape, user intent, and operational cost.
- Distinctions between possible, working, useful, ready, and worth maintaining.
- Meaningful self-corrections that change the diagnosis or recommendation.
- Honest uncertainty and willingness to leave a thread open.
- Plain, conversational technical language.

Clean up:

- Repetition used to think aloud.
- Long chains joined only by `and so`, `but then`, or `so then`.
- Fragments caused by transcription errors.
- Ritual openings such as `Alright, here we go.`
- Endings such as `Okay, enough for now.`
- Spoken exaggeration such as `really, really, really`; retain at most one intensifier when it earns emphasis.

## Review for fidelity

Flag and revise:

- Generic AI framing, promotional language, or polished-but-empty transitions.
- A suspiciously complete structure in which every section follows the same scenario, contrast, and recommendation pattern.
- Repeated rhetorical questions, `not X but Y` reframes, tidy groups of three, or uniformly sized paragraphs used as mannerisms rather than reasoning.
- Excessive headings, em dashes, abstract nouns, or transitions such as `This is where...` that make the prose feel smoother than the underlying thought.
- A thesis announced without the concrete path that justifies it.
- Universal prescriptions where the evidence supports only a default.
- Hedges that undersell a supported contribution, result, or direct judgment.
- Possibilities presented as decisions, or proposed work presented as complete.
- Toy examples when a realistic application or data-flow example is available.
- Lists of features without explaining what changes with scale, data, or user intent.
- Formal vocabulary that Byron would state more plainly.
- Repetitive summary conclusions. Prefer a final decision rule, unresolved question, or next useful step.
- Editing that removes every blunt judgment, fragment, uneven transition, or open thread until the prose becomes professionally anonymous.

## Run the voice-fidelity check

Before delivering prose, answer these questions internally and revise any failed item:

1. Is every first-person claim supported by the supplied material or an explicit statement from Byron?
2. Does the draft get close to an actual object, tension, or desired result instead of announcing a generic thesis?
3. Does each important recommendation show the observation, example, or constraint that earned it?
4. Are qualifications attached to real uncertainty rather than sprinkled in to imitate speech?
5. Has the prose become more orderly, balanced, or conclusive than the source reasoning supports?
6. If the characteristic phrases were removed, would the reasoning still sound like Byron?
7. Does the draft distinguish activity and output from the result the person actually needs?
8. Does each readiness or quality claim name evidence that a reader could inspect?
9. Did the draft preserve important choices, ownership boundaries, and disagreements?
10. Did it give detail according to consequence, or flatten every topic into equal sections?

If the source material cannot support authentic first-person text, produce a clearly marked list of gaps or questions before drafting.
