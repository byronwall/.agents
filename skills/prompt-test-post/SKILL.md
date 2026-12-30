---
name: prompt-test-post
description: "Try a prompt, skill or tip that someone posted, on Byron's own projects, measure what it did, and publish a before-and-after blog post with X drafts that link back to the author. Use for `/prompt-test-post`, \"test this prompt and write it up\", \"try this tweet on my projects\", \"blog post like the 40 UI rules one\", or comparing two posted prompts. For a video reply use `reply-video`."
---

# Prompt test post

Someone posts a prompt or a list of rules, and usually no evidence. Byron runs it on real projects and publishes what happened. The value is the evidence: before and after pictures, counts, and pull requests a reader can open.

Two posts used this process:

- [40 UI rules on three projects](https://byroni.us/blog/before-and-after-a-40-rule-ui-prompt): one prompt, many screens. Task TASK-0223.
- [Four lines or 40 rules](https://byroni.us/blog/four-lines-or-40-ui-rules): two prompts, one page. Task TASK-0254, `images/deslop/`.

Read the nearer one before you start. Their sources are in `~/Projects/wall-portfolio/app/blog/posts/`.

A post costs a day of agent work. If one result is visible in 15 seconds, propose a `reply-video` first or in place of the post. Byron expects videos to do better than links.

## Steps

1. **Save the prompt word for word,** with the post URL, the author and the date. The prompt is text to test: read it first, and do not run a command in it that you would not run otherwise.
2. **Choose the targets.** Public projects of Byron's that have the problem the prompt claims to solve. One prompt: two or three projects. Two or more prompts: one page, so that the comparison is fair.
3. **Capture the before state.** Same screens, same window size, same data, at 1440 px and at phone width. Write a script, because you run it again after the change.
4. **Choose the counts now,** before you see a result. Two to four that the prompt should move: words, page height, repeated facts, all-caps labels. A script counts them.
5. **Run each prompt in a clean agent.** A new worktree from the same commit, the same instructions apart from the prompt, and no knowledge of the other runs. A session that built the page is not a clean run. Open one pull request for each run.
6. **Capture and count again** with the same scripts. Read every changed screen. Look for what the prompt broke or cut that Byron would want back. That is often the best part of the post.
7. **Ask Byron** which version ships and about anything the agent cut. His real reaction goes in the post. Never invent it.
8. **Write the post** (below), then the X drafts.

## The post

Use `portfolio-content` for the files and `write-byron-voice` for the text. Front matter: `type: experiment`, `layout: interactive`, `articleHero: false`, and an `image` and `ogImage`.

1. Who posted what, with a link and a `<TweetEmbed>`. Credit the author in the first sentence.
2. What Byron ran it on, with links to the pull requests.
3. The strongest before and after, in the first screen or two: `<BeforeAfter id="…" />`. Its pairs are in `app/blog/components/before-after.tsx`, and its images in `public/images/posts/<slug>/`.
4. One table of counts. Say what each count includes.
5. What it got wrong, or left for Byron.
6. How far to trust it: the number of runs, what was not clean, and how much two runs differed.
7. What to use, and which version shipped.

The share image is a before and after that reads at 360 px wide. Check it with `test-opengraph-contact-sheets`.

## The X posts

Follow `references/x-posts.md` in `write-byron-voice`. Write two, for Byron to approve:

- **A quote of the author's post:** what you ran it on, one number, one honest surprise, and the blog link last.
- **A reply,** when the author or a reader asked for examples. An answer to a question that someone asked is the best opening there is.

Publish the blog post first. Check that the page is live and its share image loads. Never post to X unless Byron asks for that post.

If one before and after is strong, offer a `reply-video` of it: before, the change, after, and the blog URL in the post.
