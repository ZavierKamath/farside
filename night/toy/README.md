# The paper stages

From the repository root, run `npm ci --prefix film` once, then `python night/build.py`. Run `python Far-Side.pyz` for the observatory or `python Far-Side.pyz --chapter 2` for the flight. Use `--chapter 3` for the fleet and `--chapter 4` for the lake. All four use the regular projects under `~/FarSide/Observatory`. To test the controls without touching your projects, run `python night/toy/check.py /tmp/paper-proof` with Playwright and Chromium.

The art started with the wirework and different faces in [Miroslav Šašek’s Cape Canaveral drawings](https://www.sasekfoundation.eu/mesto/cape-canaveral) and [Blexbolex’s account of cutting stencils](https://enchantedlion.com/blog/2023/11/07/a-conversation-with-blexbolex-author-and-illustrator-of-the-magicians). All the drawings here are original. No reference images or network calls are needed to build or play.

`observatory.svg` contains the moving parts, registered to one drawing. `cuts.json` specifies the crop of each part in drawing coordinates. `horizon.svg` supplies the town and Earth. After changing the drawings or the crops, run `python night/toy/print.py` with NumPy, SciPy, Pillow and `rsvg-convert` available, then rebuild. The ordinary game build does not need these tools. The grain belongs to each piece of paper, so it moves with the piece.

`stage.js` poses the cutouts. `scope.js` maps the current call to sky positions. `workshop.js` handles aiming, the bird’s paper register and the editor layout. When changing the telescope, keep the aim axis through the drive at (480, 330) and the lens at (652, 242). Test both ends of the sweep with the longest reading on the ticket.

## The fleet and the lava tube

`night/relay/art` holds the atlas, the folds in the sail and the projection room. `night/lake/art` holds the survey bird, mirrors, gates, water channels and the shore. Run `python night/relay/art/print.py` before `python night/lake/art/print.py` when changing the characters. The lake printer borrows their profiles from the projection room. Each chapter’s `theatre.js` poses the cutouts on a clock measured in seconds. The tap on the photograph falls at 3.42 seconds. The three skips fall at 3.78, 5.21 and 6.34 seconds. Change the cues in `night/score.py` if you change the timing.

`night/field.js` draws the instruments from the call being played. Its hit targets share the drawing coordinates. `night/fieldnotes.js` draws the worked examples from the first call of each job. Check `night/check_fields.py` and `night/check_text.py` after changing either set of drawings.

## Above the Lake

The flight drawings live in `night/flight/art`. To reprint a set of pieces, run its Python script, then rebuild the game.

- `airship.py` draws `airship.svg` and prints the envelope, camera and wing. `airship.js` hangs the camera from the cords and turns its iris during a shot.
- `passage.py` prints the giant, stone arches, storm and cloud banks in `passage.svg`. The wide stage puts the instruments on transparent film over the sky. The narrow stage draws the same sky behind the plot in one canvas.
- `terrain.py` prints the ground scan twice, in daylight and at dusk. Keep the same coastline for both. The flight path and the scan share a nine-column grid.
- `return.py` prints the lake, cloud cover, recorder and sail from the three `return` drawings. `return.js` uses elapsed time so a backward seek brings the clouds back over the water.

The first job lets you preview the command before the wind acts. Once you run your code, the flight uses your returned value instead. `scene.js` keeps the hit regions in the same coordinates as the instruments, including in the enlarged view. `navigation.js` supplies the timed positions for each command, gust and recovery.
