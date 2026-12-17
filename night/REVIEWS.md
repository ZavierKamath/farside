# Playtesting The Long Night

The reference was The Far Lake, specifically its opening telescope observation. Each round used a fresh pair of model reviewers, GPT-6.3 Astra and Claude Opus 5.5. They saw the playable build's captured states and motion, the earlier prototype and the source. They did not see previous scores. The target was at least 9 from each reviewer in each category on one revision. These are design reviews, not a study with human players.

Scores are player experience / art direction / level design.

| Build | Astra | Opus | What the review caught |
| --- | --- | --- | --- |
| `750a469` | 8.3 / 9.3 / 8.5 | 8 / 8 / 7.5 | A wrong answer hid the expected value. Rechecking an earlier function didn't mean the instrument used it. |
| `465e607` | 9 / 9.5 / 9.3 | 8 / 8 / 7.5 | The sensor chain worked and the flare changed the best plan. New constraints still arrived in bunches, counters kept moving after a solve and dawn needed its own scene. |
| `e704c51` | 9.1 / 9.5 / 9.3 | 8.5 / 8.5 / 8.5 | Warm-ups and the two closing scenes helped. The first full observation still started on a tie, and the plot couldn't explain which readings belonged together. |
| `df116fe` | 9.1 / 9.4 / 9.3 | 9 / 9 / 9 | Both approved. The plot shows the winning cluster, rounding and ties get their own feedback, and tracking starts with five aligned frames. Noor's stone stays on the console. |

The release keeps that structure. The final pass raised the cluster brackets above the ridge, matched the chart labels to the player's stars, and separated measured dips from predicted crossings. The transit at 17 now appears even though only a false dip at 16 was recorded. The Python file prompt includes a real import. The tracking and scheduling briefs spell out what gets harder.

The two steepest steps remain tracking noisy photos and planning up to 64 shots. I'd watch new players attempt those without hints before adding another warm-up. The full playthrough used Python. Each other language was checked with runner tests and the opening call, not a full campaign solution. Testing took place on Linux.

To repeat the capture, install the tools in the [build notes](../README.md#source-files), run `python3 night/build.py`, then `python3 night/proof.py /tmp/night-proof`. The script uses a temporary project, so the trust dialog shows a temporary path. The normal launcher uses `~/FarSide/Observatory/`.
