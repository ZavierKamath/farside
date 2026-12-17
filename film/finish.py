"""Join the nine 24 fps takes. Make the chapter markers from the same frame clock."""

from pathlib import Path
import json
import subprocess

src = Path(__file__).resolve().parent
reels = src / "reels"
voice = json.loads((src / "voice.json").read_text())
problems = json.loads((src / "problems.json").read_text())
markers = []
frames = 0
for i, p in enumerate(problems):
    cues = json.loads((reels / f"{i}.json").read_text())
    chapter = voice["chapters"][i // 3]["name"]
    markers.append((frames, chapter + " / " + p["title"]))
    if i == 8:
        markers.append((frames + next(t for t, k in cues["events"] if k == "photo"), voice["title"]))
    frames += cues["frames"]
meta = ";FFMETADATA1\ntitle=Far Side: " + voice["title"] + "\n"
for (start, title), (end, _) in zip(markers, markers[1:] + [(frames, None)]):
    meta += f"[CHAPTER]\nTIMEBASE=1/24\nSTART={start}\nEND={end}\ntitle={title}\n"
(reels / "cuts.txt").write_text(meta)
(reels / "film.txt").write_text("".join(f"file {i}.mp4\n" for i in range(9)))
subprocess.run(
    [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "concat",
        "-i",
        "film.txt",
        "-i",
        "sound.wav",
        "-f",
        "ffmetadata",
        "-i",
        "cuts.txt",
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-map_metadata",
        "2",
        "-map_chapters",
        "2",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-af",
        "volume=3dB",
        "-movflags",
        "+faststart",
        str(src.parent / "the-far-lake.mp4"),
    ],
    cwd=reels,
    check=True,
)
