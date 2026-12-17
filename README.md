# Far Side

A programming game about building a settlement on the Moon and sending a fleet to another star. Your machines keep working while you write code.

![A yellow probe flying past a geyser on an ice moon](exhibit/A3.webp)

## Play The Far Lake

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

The Far Lake, expedition and launch yard run JavaScript in the browser. A native engine, external editor support and other programming languages are still design goals.

- [Direction for the game](DIRECTION.md) records what to keep from The Far Lake. [The original studies](far-side-direction.html) collect the visual references.
- [Chapter studies](far-side-chapters.html) show seven scripted missions. Unlike the launch yard, they don't run player code.
- [Art gallery](far-side-ten.html) collects ten early studies and their sources.

## Source files

To rebuild The Far Lake, run `npm ci --prefix film` then `python3 film/build.py`. The artwork is included. The build bundles CodeMirror 5, its Vim keymap, Source Sans 3 and IBM Plex Mono with their licenses. `node film/cases.cjs --test` checks the starting drafts and solutions. `python3 film/check.py` plays offline through all three chapters and checks saving, Vim, timeouts and error recovery. The browser scripts need Python Playwright and `chromium` on the path.

The MP4 is a local render, excluded from Git. To make it again, run `python3 film/record.py`, `python3 film/score.py`, then `python3 film/finish.py`. These need FFmpeg with libx264, NumPy and SciPy. The recorder drives the editor in Chromium, captures 1920×1080 frames at 24 fps and writes the audio cues to `film/reels/`. Use `python3 film/record.py --proof` to check the edits and save stills without encoding. The game includes the starter programs but not the walkthrough solutions.

Run `python3 expedition/build.py` to rebuild `expedition.html` from `expedition/`. The artwork is included. `plates.py` and `machines.py` redraw it with Pillow, NumPy and SciPy. The game also uses the rover and probe from `chapters/`. Run `python3 expedition/check.py` with Python Playwright and Chromium to play through both chapters and check error recovery.

The launch yard lives in `yard/live.html`. Run `python3 yard/build.py` to embed the artwork and rebuild `launch-yard.html`. The artwork is included. You only need `yard/print.py` if you want to redraw it.

`chapters/` contains the replay player, sample programs, dialogue and artwork. `studio-a/`, `studio-o/` and `exhibit/` hold the original visual studies. Other HTML files record earlier design experiments.
