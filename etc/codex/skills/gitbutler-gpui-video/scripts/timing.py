"""Read timestamped offscreen GPUI frames and measure an independently checked target."""
from bisect import bisect_right
from dataclasses import dataclass
import csv
from pathlib import Path

from PIL import Image


@dataclass
class Take:
    path: Path

    def __post_init__(self):
        with (self.path / "frames.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.times = [int(r["draw_us"]) for r in rows]
        self.indices = [int(r["image"]) for r in rows]
        self.input_us = int((self.path / "input_us").read_text())
        if not rows or self.times[0] < self.input_us or any(
            a >= b for a, b in zip(self.times, self.times[1:])
        ):
            raise ValueError(f"Invalid frame times in {self.path}")
        self.max_gap = max(b-a for a,b in zip([0]+self.times, self.times))

    def index(self, us):
        n = bisect_right(self.times, us)
        return self.indices[n-1] if n else 0

    def file(self, i):
        return self.path / f"{i}.png"

    def matches(self, roi, expected):
        """Compare RGB bytes in an absolute pixel box. Return first observation and prior sample."""
        def region(path):
            with Image.open(path) as im:
                x0,y0,x1,y1 = roi
                if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
                    raise ValueError(f"Invalid crop for {path}")
                return im.crop(roi).convert("RGB").tobytes()
        wanted = region(expected)
        hits = {i:region(self.file(i)) == wanted for i in {0, *self.indices}}
        if hits[0] or not hits[self.indices[-1]]:
            raise ValueError(f"Invalid initial or final state in {self.path}")
        n = next(n for n, i in enumerate(self.indices) if hits[i])
        if any(not hits[i] for i in self.indices[n:]):
            raise ValueError(f"Transient target in {self.path}. Check for flicker.")
        return self.times[n], self.times[n-1] if n else 0
