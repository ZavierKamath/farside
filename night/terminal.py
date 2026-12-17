"""Capture the actual cells of a private Neovim session for the side-by-side shot."""

import os
import subprocess
import time

import pyte
from PIL import Image, ImageColor, ImageDraw, ImageFont


class Terminal:
    def __init__(self, folder):
        self.sock = "farside-film-" + str(os.getpid())
        self.cached = None
        self.font = ImageFont.truetype(
            subprocess.check_output(["fc-match", "monospace", "-f", "%{file}"]).decode(), 23
        )
        self.shell(
            "new-session",
            "-d",
            "-x",
            "70",
            "-y",
            "35",
            "-c",
            str(folder),
            "nvim -u NONE -i NONE -n +'set nu noswapfile nowrap laststatus=2 tabstop=4 noautoindent nosmartindent paste' +'syntax on' +'colorscheme default' main.py",
        )
        self.shell("set-option", "status", "off")
        time.sleep(0.18)

    def shell(self, *args):
        return subprocess.check_output(["tmux", "-L", self.sock, "-f", "/dev/null", *args]).decode()

    def close(self):
        self.shell("kill-server")

    def send(self, text, literal=False):
        self.shell("send-keys", *(["-l", "--", text] if literal else [text]))
        self.cached = None

    def capture(self):
        if self.cached is not None:
            return self.cached
        pane = self.shell("capture-pane", "-p", "-e", "-N")
        screen = pyte.Screen(70, 35)
        pyte.Stream(screen).feed(pane.rstrip("\n").replace("\n", "\r\n"))
        cx, cy = map(int, self.shell("display-message", "-p", "#{cursor_x} #{cursor_y}").split())
        img = Image.new("RGB", (1028, 1080), "#14161b")
        d = ImageDraw.Draw(img)

        def color(name, default):
            if len(name) == 6 and all(c in "0123456789abcdef" for c in name):
                return "#" + name
            return name if name in ImageColor.colormap else default

        for row, line in screen.buffer.items():
            for col, cell in line.items():
                fg = color(cell.fg, "#e0e2ea")
                bg = color(cell.bg, "#14161b")
                if cell.reverse:
                    fg, bg = bg, fg
                if (col, row) == (cx, cy):
                    fg, bg = "#14161b", "#f6cc88"
                x = 24 + 14 * col
                y = 15 + 30 * row
                d.rectangle((x, y, x + 13, y + 29), fill=bg)
                if cell.data.strip():
                    d.text((x, y + 1), cell.data, font=self.font, fill=fg)
        self.cached = img
        return img
