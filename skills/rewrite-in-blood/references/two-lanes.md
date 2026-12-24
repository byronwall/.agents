# Two lanes for a large scope

One subagent per lane, both at once, each in its own folder. Use the model rules in the global instructions: this is judgment-heavy work, and a frontier model only when the user asks for one. In the first run each lane took just under an hour and 200,000-330,000 tokens.

Before you start them, `judge.py self` passes on the full inputs, `check` passes with a copy of `base` as each lane, and you know which input is kept aside.

## The brief

Give both lanes the same text, except the lane rule. Fill in every part:

1. **Goal:** make `<action>` as fast as it can be in `<language>`. Another agent does the same in `<other>`. Think about the design before you code, then implement, measure and repeat.
2. **What it does today:** two or three sentences, with sizes.
3. **The judged result:** `run(input) -> bytes` from a fresh process. Everything between is yours to redesign. Score: elapsed, then CPU, then peak memory, on these inputs.
4. **Hard rules:** the same bytes. No caching between runs. No fitting to these inputs. No feature dropped. A crash or a hang in one item does not take down the job. At most N threads or processes. If you weaken anything, name it.
5. **Lane rule.** Original: this language only, no new dependency in the judged version (measure one apart if it looks good). Blood: Blood, plus C only for code that is already C and a thin shim.
6. **Folders:** the only one to edit, the ones to read, where evidence goes. Commit checkpoints there. Do not read the other lane.
7. **Tools:** the exact `judge.py` and `gate.py` commands, `blood-notes.md`, `blood guide`, `blood profile`.
8. **What is known:** the stage times, what was tried, and the ideas you have, as "ideas to weigh, not a list to follow. Find the ones nobody listed".
9. **How to work:** write the lower bound you believe in and why. Rank ideas by expected gain. Do the best first. Check and commit after each. Stop when three ideas in a row each give under 3%, or the bound is close.
10. **Snapshot:** at the first full run that matches, commit, time 3 rounds, write `snapshot-1.md` (numbers, where the time goes, each change with its gain, next 3 ideas), send it, and go on without waiting.
11. **Final report:** the table; each idea with its measured gain, including failures; where the time goes now; the bound; anything weakened or risky; what shipping needs; what was not checked.

Do not tell either lane which input is kept aside.

## The exchange

When both snapshots are in, send each lane the other's numbers, what drove them (largest first), and what may carry over. Add one direct question, such as "can you reach 0.3 s? Say what stops it". In the first run the Blood lane then went from 0.43 s to 0.28 s, partly on its own ideas. The Python lane was already near its floor and gained about 1%.

## Your part

- Run `check` and `time` on both lanes yourself, at the snapshot and at the end. Do not report an agent's number as your own.
- When the referee is wrong, fix it once, tell both lanes, and say which saved numbers are now void.
- Give the user the snapshot table when it exists. Do not wait to be asked.
- At the end, run the input kept aside.
