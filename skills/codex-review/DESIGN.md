# Design note: break-it as the basis of review

December 2026. Byron's ask: start every review from `break-it`, block only on real breaks, and end the "and one more" findings loop.

## Evidence

`~/.agents/review-findings.jsonl` held 1,833 findings from 111 Codex reviews (the old verdict loop) when this changed. Recompute with the snippet at the end.

- Findings did not converge. The mean number of findings per round was 6.0 in round 1, 5.6 in round 2 and 5.8 in round 3. The mean P0/P1 count was 2.7, 2.4 and 2.5.
- 68 of 111 reviews ran into the 3-round cap. Only 40 ever had a round with no P0/P1. A few older loops ran 6 to 11 rounds.
- Late-round P1s were mostly new valid-but-unlikely inputs, not regressions from fixes. Examples from srcly rounds 5 to 8: `Object.assign(get(), {...})` through a returned reference, and a default re-export through a barrel. Each is a real defect in the analysis. No round asked whether real code contains that shape.
- Codex set its own severity, and "P1: inputs real use will hit" had no frequency argument behind it. 96% of findings were marked reproduced, but at the unit level, not at an entry point a user reaches.

Mechanism: each round was a fresh, open-ended read of the whole change. For code with a large input space, a fresh read always samples new defects, so every round finds about six, and the cap ends the loop, not convergence.

## Decision

Decision: how to structure the review so that only real breaks block and the loop ends because its scope shrinks.

Options:

- **A. Keep the verdict loop, tighten severity.** Require reproduction and a "who hits it" line for P1.
- **B. Break-it as the gate, Codex as the second finder.** Codex reads the change once and returns ledger candidates (holes with frequency bands, harm, who). Break-it's fixed rule buckets them. Claude reproduces test-bucket candidates at the entry point. Only the fix list blocks. Later rounds read only the fix commits.
- **C. Break-it alone.** Drop Codex.

Dimensions, each from the request or the evidence:

- **Blocks only real breaks:** a merge waits only on something a real person hits, reproduced. (Byron's main ask.)
- **Scope shrinks each round:** a later round can only look at less than the round before. (The "one more" loop.)
- **Finds what the author's model misses:** an independent read. Codex found the drifting-copy class in srcly that Claude's own tests had passed.
- **Catches the plain-path regression:** the December break-it retro found that the one regression a person hit live was a plain action, missed while edge cases were logged.

| Approach | Blocks only real breaks | Scope shrinks each round | Finds what the author's model misses | Catches the plain-path regression | Main tradeoff |
| --- | ---: | ---: | ---: | ---: | --- |
| A. Tightened verdict loop | 4 | 2 | 8 | 4 | Codex still judges its own findings; every round rereads the whole change |
| B. Break-it gate, Codex finds | 9 | 9 | 8 | 8 | Codex's bands need a read; the review has more steps than "run the script" |
| C. Break-it alone | 9 | 9 | 4 | 8 | Loses the independent finder |

- **Choice:** B.
- **Why:** it is the only option where the end of the loop comes from scope, not from the cap, and it keeps Codex's independent read. Severity comes from one fixed rule (`cheese.py`) instead of the finder's own label.
- **Watch:** band deflation. A Claude session can mark a real candidate `contrived` to skip work. Two defenses: a `rare` or `contrived` band needs a written `why` naming the person, and for analyzers an input shape is banded by an `rg` count over real code.

## What changed

- `codex_review.py`: Codex returns candidates in the ledger shape. The script buckets them with `cheese.bucket` (imported, not copied) and merges them into the run ledger as `X` rows. Round 1 reads the change. Rounds 2 and 3 take `--since` and drop candidates outside the fix diff. Codex no longer sets a P-level; the history file records one that the bucket and harm give, for older readers.
- `codex-review/SKILL.md`: the review order, and "only the fix list blocks".
- `break-it/SKILL.md`: banding input shapes by a corpus count, and Codex as the second finder.
- `~/.agents/AGENTS.md`: "Reviewing a change" replaces the round-until-pass rule.

## Recompute

```bash
python3 - <<'EOF'
import json, collections
rows = [json.loads(l) for l in open('/Users/byronwall/.agents/review-findings.jsonl') if l.strip()]
rows = [r for r in rows if 'bucket' not in r]  # the old verdict loop only
by = collections.defaultdict(list)
for r in rows: by[(r['repo'], r['slug'], r['round'])].append(r)
per = collections.defaultdict(list)
for (_, _, rd), fs in by.items(): per[rd].append((len(fs), sum(f['severity'] in ('P0', 'P1') for f in fs)))
for rd in sorted(per): print(rd, len(per[rd]), round(sum(a for a, _ in per[rd]) / len(per[rd]), 1), round(sum(b for _, b in per[rd]) / len(per[rd]), 1))
EOF
```
