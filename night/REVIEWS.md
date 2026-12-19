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

## Above the Lake

The chapter and the surrounding interface got separate reviews. Both used the same threshold as The Long Night. Each pair saw the same build and evidence. A high score in one column couldn't cancel a low score in another. The reviewers judged recordings, screenshots and code, not a roomful of players.

The chapter scores are player experience / art direction including motion / level design.

| Build | Astra | Opus | What the review caught |
| --- | --- | --- | --- |
| `5214bcc` | 8 / 8 / 8.5 | 7 / 7 / 7 | A failed maneuver could freeze the balloon. The camera and weather jobs did too little to drive the flight. |
| `2654a63` | 8.5 / 8.5 / 9 | 8 / 7 / 8 | The trail skipped the path through the wind. An unstable exposure looked sharp. The result gave away the best plan. |
| `83fad0e` | 8.6 / 8.7 / 8.3 | 7.5 / 7 / 8 | A broken recovery at column 1 could pass. The final instrument covered the sunset. A clipped cloud had a square edge. |
| `78567ae` | 8.6 / 9.2 / 9.5 | 8.5 / 9 / 9 | Fixing the first job could leave the successful balloon labeled Lost. Mapping the scan to lanes took a paragraph. |
| `48f4a1b` | 9.1 / 9.2 / 9.3 | 9 / 9 / 9 | Both approved. The scan shows how a pixel becomes a bonus. A normal Run returns to the story, while an explicit rerun stays on the selected case. |

Run `(cd night && python3 -m flight.proof /tmp/flight-proof)` to capture the packaged game. The run includes a bad initial answer, a real Vim save, later edits from disk, a fatal gust, a calm replay, a working pilot, and the photograph. `flight.test_game` also checks the five separate gust endings. In `test_every_recovery` a deliberately broken pilot loses only one branch. Checking the lowest score alone wouldn't catch it.

## Shared interface

These scores are visual craft and spacing / interaction and feedback / responsive workflow with the editor open and closed.

| Build | Astra | Opus | What the review caught |
| --- | --- | --- | --- |
| `2654a63` | 7.5 / 6 / 4 | 7 / 5 / 4 | Scaling the whole screen made the editor unreadable in a narrow window. Output covered the maneuver log. |
| `83fad0e` | 9.1 / 8.7 / 8.4 | 7 / 7 / 6 | The diagnostic cut off the expected value. The sticky footer hid the cursor. |
| `78567ae` | 9.3 / 8.6 / 8.5 | 7.5 / 8.5 / 7 | A traceback could start below the footer after Ctrl+Enter. The 1024 layout left large black bands around the instrument. |
| `48f4a1b` | 9.3 / 9.1 / 8.6 | 9 / 8 / 8 | The external editor could still lose a diagnostic behind the footer at 760 pixels. Enlarge opened on the left edge of the phone view, away from the crash. |
| `de40766` | 9.4 / 9 / 9.2 | 8 / 8.5 / 8 | One reviewer approved. The other caught a missing colon off the edge of a 1024-pixel editor and unhelpful breaks in the wind and light tables. Editing cleared the last run's prints. |
| `376dcb6` | 9.3 / 8.6 / 9.2 | 8 / 8 / 8 | F6 bypassed Continue and sent players back through the editor. Changing chapters decoded the art a second time. On ultrawide screens the buttons sat too far from the code. |
| `7ff7f74` | 9.4 / 9 / 9.2 | 9 / 9 / 9 | Both approved. F6 focuses Continue after a pass. The chapter switch reuses decoded artwork and the widest layouts keep the controls closer to the code. |

`python3 night/check_ui.py /tmp/ui-proof` captures both chapters with a temporary project. The script records each panel's position, computed type size and scroll extent alongside the screenshots. The viewports are 1920×1080, 1366×768, 1280×800, 1024×768, 880×1000, 680×900, 390×844 and 3440×1440. The narrow cases check the cursor and error panel against the top of the fixed Run bar. These are Chromium viewport tests, not hardware tests on eight devices.

The `7ff7f74` run captured 69 UI states. No measured workbench overflowed horizontally. Both chapters passed the F6 → Enter progression check without changing the program. The UI proof enters a comment in Vim, keeps the previous prints visible, saves with `:w`, and switches from the telescope to the balloon and back. It checks that the first draft survived and the second project didn't replace it. Both projects require separate consent to run code.

Two limits to the evidence: we haven't tested a phone's software keyboard on a physical device, and an external save to another file can return the built-in Vim editor to Normal mode while you're typing. Output stays open. The camera plot shows only the first 28 readings of long traces. The call inspector has the full input.

The 8:28 walkthrough shows the whole Python flight. It was recorded before the final UI pass on line wrapping, F6 and chapter switching. It includes the actual Neovim session and the five-branch flight computer. The portable package contains no example solutions.

## Why the motion changed

The telescope used to jump when a scan restarted. Smoothing the turn fixed the seam but left Zavier and the machinery moving together, even when he had no reason to move. Now his eyes pick something out, his hand finds the wheel and the telescope takes up the movement. There are stretches when he just watches. [Shawn Kelly on moving holds](https://www.animationmentor.com/blog/why-all-animators-need-to-master-the-moving-hold/) and [AnimSchool's examples](https://blog.animschool.edu/2024/11/27/create-moving-holds-animating-nothing/) informed the changes.

The [FAA Balloon Flying Handbook, chapter 7](https://www.faa.gov/regulations_policies/handbooks_manuals/aviation/Balloon_Flying_Handbook_FAA-H-8083-11B/bfh_chapter_7.pdf) describes the delay between a burn and a climb. The game compresses that delay. The burner lights before the envelope rises. Wind acts on the entered lane, and the hanging camera continues to move after the gust. The trail samples the same path as the balloon. Scrubbing backwards reconstructs the motion rather than restarting a sway loop.

The original telescope check compared the shaft angle and pixels on both sides of 56 turns. In the paper edition, `python3 night/check_motion.py` checks lens alignment and compares frames across 47 transitions, including the bird's glance, the recoil and the passing train. `(cd night && python3 -m flight.check_motion)` checks the balloon's position at each maneuver and compares frames after seeking away and back. These checks catch jumps, not bad acting. That's why the reviews also used video.

## Reading the instructions without the source code

A player who tried the released game couldn't follow the prose. The opening balloon task asked them to add the wind in the lane they entered before it explained what a lane was. The new version starts with the balloon's height, shows how to number the lanes, and walks through a single move. The starter reaches lane 1. The wind there pushes the balloon down another lane, so the function should return 2.

The rewrite follows [Julia Evans on confusing explanations](https://jvns.ca/blog/confusing-explanations/) and [Prisma's documentation guide](https://github.com/prisma/web/blob/main/.claude/skills/docs-writer/SKILL.md). Each brief gives the player a task. The rules explain the inputs and show how to work out an answer. The hint offers an approach to writing the code. Both recordings predate this rewrite.

Following [Anthropic's reader test](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md), fresh model readers got just the chapter text and questions about the story and unfamiliar inputs. One worked out the telescope math but couldn't explain how a dot moving in a straight line could keep crossing the same star. Now the star itself moves against the background. A planet orbiting it causes the dips. The flight reader caught a hint that forgot the option to coast. A third reader explained the revised story and the forced coast after a gust, and caught one remaining mix-up between the star's position and the planet's. These were model checks. The player hasn't reviewed the revision yet.

`night/test_voice.py` checks the answers in the 51 worked examples across the first two chapters and 73 more in the next two. `night/check_text.py` checks the packaged game at six window sizes, including the example shortcut in every rules dialog. It uses display fixtures. The separate chapter playthroughs test progression with actual code.

## The Way Home and The First Skip

Four pairs of independent model reviewers read the lessons, checked the code and examined captures from the packaged game. Each triple is player experience / art / level design. The identifiers are the first eight characters of the package SHA-256. These are not human playtests.

| Build | The Way Home, Astra | The Way Home, Opus | The First Skip, Astra | The First Skip, Opus |
| --- | --- | --- | --- | --- |
| `c59f8f37` | 7 / 8 / 8 | 8 / 8 / 7 | 7 / 9 / 9 | 8 / 7 / 8 |
| `9fbd1723` | 8.6 / 9.3 / 9 | 8 / 8 / 7 | 8.9 / 9.5 / 9.4 | 8 / 9 / 8 |
| `d052ffda` | 9 / 9.5 / 9 | 8.5 / 8.5 / 8 | 9 / 9.5 / 9.5 | 8.5 / 8 / 7.5 |
| `c5e2de0c` | 9.1 / 9.5 / 9.3 | 8.5 / 9 / 9 | 9.3 / 9.6 / 9.5 | 8.5 / 8 / 8 |

The first review found two misleading animations. A sail flashed before receiving a strip. A square with no rim appeared to hold water. The fleet now follows the schedule in time order and marks the first broken contact on each route. The sandpiper checks the sills of the selected plot. The final jobs now send all 35 floor heights and the actual supply to the player's gauge. The old test trough happened to give the same mark.

The next pair caught two alignment errors. The same shades sat in different columns on the loom. The fleet clock sailed past the actual delivery time. The loom now fits both pieces on one grid. The clock stops on the last arrival and the player can still inspect a later tick. The three strips carry the shades the player's functions recovered. A selected water mark stays put while the player inspects a square. Large schedules and gate trees have a paged list instead of a cropped drawing.

The third pair flagged a conflict between a new two-strip call and a test requiring at least three. We fixed the tie-break example with four routes for three strips. The last review also pointed out that the rules allow one to eight strips. The full suite now exercises every count. Another change replaced the circular gate markers with little cutaway basalt pools. Turning a gate by hand changes the pool and counters, not the submitted program or its result.

The last pair did not both clear 9 in every category. The steepest step is still going from earliest arrival to finding two routes that share no contact. The hint walks through canceling part of a bad first choice. The reviewers disagreed on whether the lake should start harder. We kept the single depth measurement so a player can see one column fill before working with a whole grid. The projection room and lakeshore use the same three profile cutouts, printed at different scales.

After review we added another 50,000-pixel overlap with a break in a repeating pattern. The straightforward Python slice search had sometimes passed just inside the time limit. The extra call exposes repeated copying. A time limit cannot enforce a particular algorithm across languages and machines.

`night/check_fields.py` plays both chapters with files saved to a temporary project. It tries a broken program, a tempting but inferior plan, a corrected solution and a restored win. It checks both endings, backward seeks, the mark selector, a dry square, duplicate contacts and the gate controls. The two Python walkthroughs cover 137 fleet calls and 140 lake calls plus 14 warm-ups. We also ran both full sets and every warm-up with separate Rust solutions using only the standard library in a network namespace with loopback only. No walkthrough code ships in the portable game.
