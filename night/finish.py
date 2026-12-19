"""Mux the seven gameplay reels with the score. Verify the clocks before exporting."""

import json
import subprocess
import sys
import wave
from pathlib import Path

root = Path(__file__).resolve().parent
chapters = {"--night": "", "--flight": "flight", "--relay": "relay", "--lake": "lake"}
if len(sys.argv) > 3 or (len(sys.argv) > 1 and sys.argv[1] not in chapters):
    raise SystemExit("Usage: python night/finish.py [--night|--flight|--relay|--lake] [reel-directory]")
src = root / chapters[sys.argv[1] if len(sys.argv) > 1 else "--night"]
reels = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else src / "reels"
voice = json.loads((src / "voice.json").read_text())
markers = []
frames = 0
concat = []
for i, job in enumerate(voice["levels"]):
    cues = json.loads((reels / f"{i}.json").read_text())
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_streams",
                str(reels / f"{i}.mp4"),
            ]
        )
    )["streams"][0]
    assert (info["width"], info["height"], info["r_frame_rate"]) == (1920, 1080, "24/1")
    assert int(info["nb_frames"]) == cues["frames"]
    concat.extend([f"file {i}.mp4", f"duration {cues['frames'] / 24:.9f}"])
    markers.append((frames, job["title"]))
    for n, event in cues["events"]:
        cuts = {
            "planet": "Puddle",
            "dawn": "Dawn",
            "photo": "The photograph",
            "send": "The flight recorder",
            "discovery": "The photograph arrives" if src.name == "relay" else "Open the gates",
            "ending": "The projection room" if src.name == "relay" else "Three skips",
        }
        if event in cuts:
            markers.append((frames + n, cuts[event]))
    frames += cues["frames"]
with wave.open(str(reels / "music.wav"), "r") as score:
    assert (score.getframerate(), score.getnchannels(), score.getnframes()) == (
        48000,
        2,
        frames * 2000,
    )
meta = ";FFMETADATA1\ntitle=Far Side: " + voice["title"] + "\n"
for (start, title), (end, _) in zip(markers, markers[1:] + [(frames, None)]):
    meta += f"[CHAPTER]\nTIMEBASE=1/24\nSTART={start}\nEND={end}\ntitle={title}\n"
(reels / "cuts.txt").write_text(meta)
(reels / "film.txt").write_text("\n".join(concat) + "\n")
output = root.parent / (voice["title"].lower().replace(" ", "-") + ".mp4")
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
        "music.wav",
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
        "-movflags",
        "+faststart",
        str(output),
    ],
    cwd=reels,
    check=True,
)
print(output, frames, "frames", frames / 24, "seconds")
