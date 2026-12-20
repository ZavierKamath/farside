# Far Side

Zavier is nine. He lives on the Moon and has never seen a lake. In **The Long Night**, you write the software for his town's telescope. In **Above the Lake**, your code flies a balloon on the planet he found. In **The Way Home**, you bring its photograph back to the Moon. In **The First Skip**, you help the town make a lake.

![Zavier at the telescope during the lunar night](night/observatory.jpg)

## Play The Long Night

Copy [Far-Side.pyz](Far-Side.pyz) to a Linux or macOS laptop with Python 3.11 or newer. From the folder containing the file, run:

```sh
python3 Far-Side.pyz
```

The game opens in your browser and works offline. Leave the terminal open while playing. Ctrl+C stops the launcher. **Only run code you trust.** Your programs run locally with your account's permissions. The launcher makes a temporary copy for each run, but it isn't a sandbox.

Pick Python if you want to start without installing anything else. JavaScript, TypeScript, Rust, C, C++, Go, Lua, Ruby and Java use local tools. Run `python3 Far-Side.pyz --languages` to check yours. [Language notes](night/LANGUAGES.md) cover imports, compiler versions and the custom runner.

Drag the telescope toward a star or tap the star. The bird lifts its wing and prints the reading. Use Left and Right to compare readings. Click Zavier to get his attention.

Press **Run** before you edit anything. The starter code averages all seven readings and gets 56. Two of those readings are much too bright because radiation hit the camera. In the warm-up, edit `clean` to leave out readings of 90 or more. In the full observation you'll have to spot smaller errors too.

Open **Rules & example** in any chapter to see what each argument means and what to return. Each job and warm-up has a diagram that walks through a specific input. **Example ↓** jumps to a worked call. **Rules ↑** takes you back. If you get stuck after a run, open **Hint** for help choosing an approach.

There are seven observations and five optional warm-ups. Each observation adds a function to your project and checks the earlier ones. By dawn you'll be deciding which photos to take with a few minutes of telescope time to spare, knowing that a flare could ruin any one of them.

- **Run** or Ctrl/Cmd + Enter saves and runs. Turn on **Vim** to use `:w`. Click the call beneath the editor to see the inputs and your result. Click the telescope to replay a run.
- **Output** (F8) shows what your code printed. **Expand** gives it more space. On a wide screen, drag the divider or focus it and use the arrow keys. Double-click it to reset the height.
- **Pop out** (↗) moves the current file into a window. Open another file and do the same to work on both. Drag the title bar to move a window and its lower right corner to resize it. Double-click the title bar to maximize or restore. Click a minimized file’s tab to bring it back. **Dock all** returns the files to the editor.
- Long lines wrap by default. Use the wrap button beside **Pop out** if you’d rather scroll sideways.
- Use **+** for another file, or open the folder under **Project** in your own editor. **Hide editor** runs your project whenever you save externally. **Show editor** brings it back. Ctrl + Shift + E toggles between the two. Leave Output open to see new prints and errors on each save. To check the full observation in a terminal, use `python3 Far-Side.pyz --check py`.
- When a language server is installed, the editor shows types, errors and completions. The **LSP** button beside **Vim** shows its status. Point at a name for its type, press Ctrl + Space for completions or F12 to jump to a definition. The same files the game adds make Neovim’s language server work too. See [Language servers](night/LANGUAGES.md#language-servers).
- Each language has its own project. To move your work, copy `~/FarSide/Observatory/` including the hidden `.night` folders. Click the chapter title to revisit any unlocked observation. **Project** can restore a file from a working snapshot.

The first two local recordings show the earlier artwork. `the-long-night.mp4` runs 5:58 and shows the Python solutions. Jump to 1:09 for the first module, 3:00 for Neovim beside the telescope or 4:21 for the last observation. [Playtest notes](night/REVIEWS.md) record what changed over four rounds.

## Play Above the Lake

Pick **Chapters → Above the Lake** on the title screen, or start the same file with:

```sh
python3 Far-Side.pyz --chapter 2
```

Zavier wants a photograph of the ground beneath Puddle's clouds. Nobody can steer a balloon from the Moon because a message would take years to get there. You and Zavier rehearse the flight before launch. First teach the balloon to account for wind after it changes height. Then build a weather map, guide it between storms, find a steady moment for the camera and search a ground scan. The last two flights ask you to plan for sunset with little fuel and a gust that might never come.

![The camera bird and balloon above Puddle](night/flight/arrival.jpg)

Before the first run, tap the balloon to try the command without the wind. Later you can tap a column to check which fronts cross it, tilt the camera by choosing a reading, or pick a cell to see how its row and column give you its index.

Each of the seven jobs starts with a skippable warm-up. In the flight log, click a column to pause there. The arrow keys step through the flight. Space resumes it. Click the result to inspect a call or replay a different gust.

You can start here. If you finished the Moon in the same language, the new flight project starts from a copy of your winning files. The camera uses your calibration. Your Moon project stays where it is. For Python, open `~/FarSide/Observatory/flight/py/main.py` or run `python3 Far-Side.pyz --chapter 2 --check py`.

F6 moves focus between the code and the controls. After a pass, F6 goes straight to **Continue**, **Next** or **Look**. Press Enter to advance without editing your code. In a narrow window, **Code** jumps to the editor and **Flight** jumps back. **Enlarge** centers the view on the balloon. Drag the view or use the arrows to pan.

The local recording `above-the-lake.mp4` runs 8:28. It shows solutions and the ending. Jump to 1:11 for the first module, 3:47 for the ground scan and external Neovim session, or 5:55 for the final flight. The photograph starts at 8:05.

## Play The Way Home

![The flight recorder beneath a folded light sail](night/relay/sail.jpg)

The recorder is still years away. Its lamp can send the picture ahead. Start with one function, `unroll`, to turn flashes into pixels. Repair the damaged strips of a test picture, then work out which sails can pass the real photograph from one to the next. A fast route for the first strip might leave the last one stranded.

```sh
python3 Far-Side.pyz --chapter 3
```

Tap a slip to see its position, version and shade. On the fleet map, tap a numbered contact to see when and where its flash leaves and arrives. Tap a tick to see what has reached the Moon by then. **Replay** starts the crossing over. When all three strips arrive, tap each one to see the shades your code recovered and the route you booked for it.

## Play The First Skip

![The wind-up sandpiper in the sealed lava tube](night/lake/sandpiper.jpg)

Zavier still has the stone Noor gave him. Now there’s room for a lake in a sealed lava tube under the Moon. How much water will stay in it? Write a depth gauge for a wind-up sandpiper, survey the stone floor, find a stretch of water for skipping stones and choose which terraces to flood.

```sh
python3 Far-Side.pyz --chapter 4
```

Tap a square to read its coordinates. Tap a water mark to see where the water settles. Try opening a gate by hand, or use the arrow keys to choose a gate and **G** to turn it. Watch the cost and crew counters. **Replay** restores your program’s plan. Hand experiments never edit your code or change your score.

Both chapters have seven jobs, each with an optional warm-up. You can start in either chapter. Each gets a separate project. For example, in Rust, edit `~/FarSide/Observatory/relay/rust/main.rs` or `~/FarSide/Observatory/lake/rust/main.rs`. To check your current full job in the terminal, add `--check rust` to the command for that chapter.

## Play The Far Lake prototype

Open [the-far-lake.html](the-far-lake.html) in a browser. It works offline. Zavier is nine, lives on the Moon and has never seen a lake. Your telescope just picked up a faint dot beside a star.

Each chapter has three JavaScript problems. Find the planet in noisy telescope readings, fly a balloon through its storms, then send a photograph back through a fleet of solar sails. The last two problems ask you to recover missing bytes from overlapping XOR checks and find two independent routes through a network whose links open and close.

Press **Run** or Ctrl/Cmd + Enter. Turn on **Vim** to use normal, visual and insert modes. `:w` runs the code. The animation shows the first case. **Test cases** opens the first failure and lets you inspect every input and your output. Pass all cases to advance. Click the chapter name below the scene to replay an unlocked problem. The game saves progress and drafts in this browser when local storage is available.

The recorded playthrough, `the-far-lake.mp4`, has chapter markers for all nine problems. The Moon starts at 0:00, Above the Lake at 2:00, and The Way Home at 3:50. The film shows the solutions and ending.

## Play the earlier expedition

Open [expedition.html](expedition.html) in a browser. The game, artwork and editor are in that one file. No build, server or network connection needed.

1. **First ice.** Program a rover to bring ice back to a lunar base. Three loads fuel the rocket.
2. **Taking turns.** Send three probes to sample the geysers on Enceladus. Deliver nine samples in any 30 seconds. Your rover keeps working back on the Moon.

Edit `pick` and press **Run code** or Ctrl/Cmd + Enter. Click the result below the editor to inspect the inputs and choices. **Hint** leads to a working example. **Chapters** switches locations and shows each base's progress. The game saves drafts, running programs and progress in this browser when local storage is available.

## Try the launch yard

Clone or download the repository and open [launch-yard.html](launch-yard.html) in a browser. No build or server required.

Three rovers chase the same chunk of ice. Only one can drill there. Edit the JavaScript in `pick(ice)` and run it to change their routes without resetting the yard. Six deliveries fuel a flight.

Try getting the rovers to launch four flights in a minute. What happens if each rover picks the closest chunk nobody else has claimed?

## Project status

The portable game has four full chapters, 28 jobs and 26 optional warm-ups. The Far Lake is the earlier three-chapter sketch of the story. It, the expedition and the launch yard run JavaScript in the browser.

- [Direction for the game](DIRECTION.md) records what to keep from The Far Lake. [The original studies](far-side-direction.html) collect the visual references.
- [Chapter studies](far-side-chapters.html) show seven scripted missions. Unlike the launch yard, they don't run player code.
- [Art gallery](far-side-ten.html) collects ten early studies and their sources.

## Source files

Build and test all four chapters from the repository root:

```sh
npm ci --prefix film
python3 night/build.py
python3 -m unittest discover -s night -v
python3 Far-Side.pyz --languages
```

The build uses the checked-in artwork and bundles the editor, fonts and licenses. See [the art notes](night/toy/README.md) for how to change the drawings and print the pieces. Run `python3 night/toy/check.py /tmp/paper-proof` to test the moving parts and switch between chapters.

Language tests skip missing toolchains. `night/test_voice.py` checks the worked calls in all four chapters against the game’s scoring rules. After editing the text, rebuild and run `python3 night/check_text.py /tmp/reading-proof` to check the opening, every task, the example shortcuts, the hints and all four endings in Chromium. Run `python3 night/check_workspace.py /tmp/workspace-proof` for caret tracking, floating files, save conflicts, Vim and Output in the first two chapters. The portable file contains no walkthrough solutions. `python3 night/proof.py /tmp/night-proof` tests the package in Chromium and saves screenshots and a video. It needs Playwright with its FFmpeg binary and `chromium` on the path.

To record the film, run `python3 night/record.py`, `python3 night/music.py`, then `python3 night/finish.py`. Besides Chromium, install FFmpeg with libx264, tmux, Neovim, fontconfig and the Python packages playwright, Pillow, pyte, NumPy and SciPy. `python3 night/record.py --proof` tests the edits without encoding. Each reel uses a temporary project with the preceding observations solved. The recorder drives the real editors, renders at 24 fps and writes timing cues for the score. Reels and final renders stay out of Git.

For the flight, run `(cd night && python3 -m flight.proof /tmp/flight-proof)` and `python3 night/check_ui.py /tmp/ui-proof`. `python3 night/check_motion.py` checks the telescope's animation joins. `(cd night && python3 -m flight.check_motion)` checks the flight path and backward seeks. These checks use temporary projects. Record Chapter 2 with `(cd night && python3 -m flight.record --jobs 3)`, `python3 night/flight/music.py`, then `python3 night/finish.py --flight`. The output is `above-the-lake.mp4`.

For the fleet and lake, run `python3 night/check_fields.py /tmp/field-proof`. It tests the packaged game with external saves, alternate plans, focused calls and both endings. To record both playthroughs, choose an output directory on a drive with several gigabytes free. Use `--proof` on the first command for a rehearsal with stills instead of video.

```sh
python3 night/field_record.py ~/far-reels/record --jobs 3
python3 night/score.py 3 ~/far-reels/record/3
python3 night/score.py 4 ~/far-reels/record/4
python3 night/finish.py --relay ~/far-reels/record/3
python3 night/finish.py --lake ~/far-reels/record/4
```

Both films show the Python solutions and the endings. They stay out of Git. Each has nine chapter markers.

- `the-way-home.mp4` (8:43): the Neovim job at 2:51, extracting `image.py` in the job at 3:47, the last delivery at 6:28 and the photograph at 8:16.
- `the-first-skip.mp4` (8:53): the first module in the job at 1:58, the Neovim job at 2:58, the crew shortage at 6:14 and the gates opening at 8:26.

To rebuild The Far Lake, run `npm ci --prefix film` then `python3 film/build.py`. The artwork is included. The build bundles CodeMirror 5, its Vim keymap, Source Sans 3 and IBM Plex Mono with their licenses. `node film/cases.cjs --test` checks the starting drafts and solutions. `python3 film/check.py` plays offline through all three chapters and checks saving, Vim, timeouts and error recovery. The browser scripts need Python Playwright and `chromium` on the path.

The MP4 is a local render, excluded from Git. To make it again, run `python3 film/record.py`, `python3 film/score.py`, then `python3 film/finish.py`. These need FFmpeg with libx264, NumPy and SciPy. The recorder drives the editor in Chromium, captures 1920×1080 frames at 24 fps and writes the audio cues to `film/reels/`. Use `python3 film/record.py --proof` to check the edits and save stills without encoding. The game includes the starter programs but not the walkthrough solutions.

Run `python3 expedition/build.py` to rebuild `expedition.html` from `expedition/`. The artwork is included. `plates.py` and `machines.py` redraw it with Pillow, NumPy and SciPy. The game also uses the rover and probe from `chapters/`. Run `python3 expedition/check.py` with Python Playwright and Chromium to play through both chapters and check error recovery.

The launch yard lives in `yard/live.html`. Run `python3 yard/build.py` to embed the artwork and rebuild `launch-yard.html`. The artwork is included. You only need `yard/print.py` if you want to redraw it.

`chapters/` contains the replay player, sample programs, dialogue and artwork. `studio-a/`, `studio-o/` and `exhibit/` hold the original visual studies. Other HTML files record earlier design experiments.
