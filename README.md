# Far Side

A programming game about building a settlement on the Moon and sending a fleet to another star. Your machines keep working while you write code.

![A yellow probe flying past a geyser on an ice moon](exhibit/A3.webp)

## Try the launch yard

Clone or download the repository and open [launch-yard.html](launch-yard.html) in a browser. No build or server required.

Three rovers chase the same chunk of ice. Only one can drill there. Edit the JavaScript in `pick(ice)` and run it to change their routes without resetting the yard. Six deliveries fuel a flight.

Try getting the rovers to launch four flights in a minute. What happens if each rover picks the closest chunk nobody else has claimed?

## Project status

The launch yard is a working browser prototype. The full game would run beside your own editor, accept programs in multiple languages and keep earlier settlements running as you explore. The native engine and campaign haven't been built yet.

- [Game and art direction](far-side-direction.html) records the current design and four visual references. The final style is still open.
- [Chapter studies](far-side-chapters.html) show seven scripted missions. Unlike the launch yard, they don't run player code.
- [Art gallery](far-side-ten.html) collects ten early studies and their sources.

## Source files

The launch yard lives in `yard/live.html`. Run `python3 yard/build.py` to embed the artwork and rebuild `launch-yard.html`. The artwork is included. You only need `yard/print.py` if you want to redraw it.

`chapters/` contains the replay player, sample programs, dialogue and artwork. `studio-a/`, `studio-o/` and `exhibit/` hold the original visual studies. Other HTML files record earlier design experiments.
