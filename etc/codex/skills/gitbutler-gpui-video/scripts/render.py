# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "imageio-ffmpeg==0.8.2"]
# ///
"""Render a pair of timestamped GPUI runs or an editorial still sequence."""
import argparse
import csv
import json
from functools import lru_cache
from math import ceil
from pathlib import Path
from statistics import median
from subprocess import PIPE, Popen

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageOps
from timing import Take

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("plan", type=Path)
parser.add_argument("--repo", type=Path, default=Path.cwd())
parser.add_argument("--preview", action="store_true")
args = parser.parse_args()
root = args.plan.resolve().parent
plan = json.loads(args.plan.read_text())
out = root.parent
stem = plan["name"]
fps = plan.get("fps", 60)
sides = ["before", "after"]
timed = "rounds" in plan
scenes = plan["scenes"]
fonts = args.repo/"crates/but-ui-gpui/assets/fonts"
paper, ink, muted = "#10151D", "#F6F8FB", "#AABCD1"
colors = ["#F9BD80", "#68E1C0"]
scale = plan.get("scale", 2)
if type(scale) is not int or scale not in (1, 2):
    raise ValueError("Use scale 1 for HD or 2 for 4K")
W, H = 1920*scale, 1080*scale
w, h = plan.get("panel", [902, 600])
if not (type(w) is int and type(h) is int and 0 < w <= 940 and 0 < h <= 600):
    raise ValueError("Choose a panel no larger than 940 × 600 logical pixels")
centers = (491, 1429) if w <= 902 else (484, 1436)
left = [center - w//2 for center in centers]
top = 509-h//2

def px(*coords):
    return tuple(round(v*scale) for v in coords)


logo = Image.open(args.repo/"crates/gitbutler-tauri/icons/release/icon.png").convert("RGBA")
logo = logo.resize(px(66,66), Image.Resampling.LANCZOS)
mask = Image.new("L", px(w,h))
ImageDraw.Draw(mask).rounded_rectangle((0,0,w*scale-1,h*scale-1), 14*scale, fill=255)


@lru_cache
def font(size, weight="SemiBold"):
    name = "GeistMonoNerdFontMono-Regular.otf" if weight == "mono" else f"Inter-{weight}.ttf"
    return ImageFont.truetype(str(fonts/name), size*scale)


def text(d, x, y, s, size, color=ink, anchor="lm", weight="SemiBold", width=1850):
    if not s.strip() or "\n" in s or "\r" in s:
        raise ValueError(f"Expected one line of text: {s!r}")
    face = font(size, weight)
    if d.textlength(s, font=face) > width*scale:
        raise ValueError(f"Text does not fit: {s}")
    d.text(px(x,y),s,font=face,fill=color,anchor=anchor)


def measure():
    samples = []
    for scene in scenes:
        scene["runs"] = []
        scene["medians"] = []
        for side in sides:
            times = []
            for r in range(1, plan["rounds"]+1):
                run = Take(root/f"{side}{r}"/scene["id"])
                us, previous = run.matches(scene["roi"],root/scene["target"])
                if r == plan["play"]:
                    scene["runs"].append((run,us))
                times.append(us)
                samples.append([scene["id"],side,r,run.input_us,previous,us,run.max_gap,len(run.times)])
            scene["medians"].append(median(times))
    with (out/f"{stem}-samples.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["action","side","round","input_us","previous_draw_us","first_match_us","max_gap_us","samples"])
        writer.writerows(samples)


@lru_cache(maxsize=32)
def panel(path, zoom=None):
    with Image.open(path) as im:
        if im.width < w * scale and im.height < h * scale:
            raise ValueError(
                f"Source {path} is too small. Capture at a higher resolution or reduce panel size."
            )
        box = plan.get("crop", (0, 0, im.width, im.height))
        if zoom:
            progress, dest = zoom
            l, t, r, b = box
            if (r - l) * h != (b - t) * w:
                raise ValueError("Animated zoom requires a starting crop matching the panel aspect ratio")
            target = [
                l + dest[0] * (r - l) / w,
                t + dest[1] * (b - t) / h,
                l + dest[2] * (r - l) / w,
                t + dest[3] * (b - t) / h,
            ]
            box = tuple(round(a + (z - a) * progress) for a, z in zip(box, target))
        if zoom or "crop" in plan:
            x0, y0, x1, y1 = box
            if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
                raise ValueError(f"Crop outside {path}")
            im = im.crop(box)
        crop = im.convert("RGB")
        if crop.size == px(w, h):
            return crop
        if crop.width < w * scale and crop.height < h * scale and plan.get("zoom") is not True:
            raise ValueError(
                f"Rendering would enlarge {path}. Use a wider crop or set zoom to true for an intentional close-up."
            )
        return ImageOps.pad(crop, px(w, h), method=Image.Resampling.LANCZOS, color="#171A20")


def header(title):
    im = Image.new("RGB", (W, H), paper)
    im.paste(logo, px(1559, 19), logo)
    d = ImageDraw.Draw(im)
    if title:
        text(d, 40, 52, title, 46, width=1470)
    text(d, 1636, 52, "GitButler", 32)
    text(d, 1882, 52, "GPUI", 28, muted, "rm", "Regular")
    d.line(px(40, 103, 1880, 103), fill="#354051", width=2 * scale)
    return im


def ms(us):
    return f"{us / 1000:,.0f} ms"


def show(scene, t):
    active = next((a for a in scene.get("actions", []) if a[0] <= t < a[1]), None)
    label = next(
        (a[2] for a in reversed(scene.get("actions", [])) if t >= a[0]), scene.get("setup", scene["title"])
    )
    im = header("" if active else label)
    d = ImageDraw.Draw(im)
    cue = "#93D2FF"
    if active:
        start, end, label, rect = active
        right = 230 + d.textlength(label, font=font(44)) / scale
        d.rounded_rectangle(px(40, 12, right, 89), 14 * scale, fill=cue)
        text(d, 62, 51, "ACTION", 28, paper, weight="mono")
        d.line(px(182, 28, 182, 73), fill="#5384A5", width=2 * scale)
        text(d, 206, 50, label, 44, paper, width=1280)
        progress = min(1, (t - start + 1 / fps) / (end - start))
        d.line(px(42, 102, 42 + (right - 42) * progress, 102), fill=cue, width=4 * scale)
    zoom = None
    if "zoomTo" in scene:
        begin, end, *dest = scene["zoomTo"]
        if not (
            0 <= begin < end <= scene["duration"]
            and 0 <= dest[0] < dest[2] <= w
            and 0 <= dest[1] < dest[3] <= h
        ):
            raise ValueError("Invalid zoom timing or target")
        v = min(1, max(0, (t - begin) / (end - begin)))
        zoom = (v * v * (3 - 2 * v), tuple(dest))
    elapsed = round((t - scene.get("lead", 1.25)) * 1e6)
    for i, x in enumerate(left):
        color = colors[i]
        label_x = [40, 978][i]
        d.rounded_rectangle(px(label_x, 143, label_x + 6, 175), 3 * scale, fill=color)
        text(d, label_x + 22, 158, sides[i].title(), 36, color)
        text(d, label_x + 178, 158, scene["revisions"][i], 24, muted, "lm", "mono")
        if timed:
            run, us = scene["runs"][i]
            path = run.file(run.index(elapsed))
            label = "Ready" if elapsed < 0 else ms(min(us, elapsed))
            text(d, label_x + 902, 157, label, 39, color if elapsed >= us else ink, "rm", "mono")
        else:
            points = scene[sides[i]]
            path = root / next(p for at, p in reversed(points) if t >= at)
        d.rounded_rectangle(px(x - 2, top - 2, x + w + 1, top + h + 1), 16 * scale, fill="#485566")
        im.paste(panel(path, zoom), px(x, top), mask)
        if active and rect and t >= active[0] + 0.5:
            a, b, c, e = rect
            d.rounded_rectangle(px(x + a, top + b, x + c, top + e), 9 * scale, outline=cue, width=4 * scale)
        if timed:
            rect = scene["highlight"]
            # Keep the recorded pixels unobstructed until the target is visible.
            if elapsed >= us:
                a, b, c, e = rect
                d.rounded_rectangle(
                    px(x + a, top + b, x + c, top + e), 10 * scale, outline=color, width=3 * scale
                )
        else:
            for start, end, a, b, c, e in scene.get("highlights", {}).get(sides[i], []):
                if start <= t < end:
                    d.rounded_rectangle(
                        px(x + a, top + b, x + c, top + e), 10 * scale, outline=color, width=3 * scale
                    )
    text(d, 40, 866, scene["title"] if "headline" in scene else plan["context"], 27, muted, width=1000)
    if timed:
        label = "Ready" if elapsed < 0 else "1× capture"
        if elapsed >= min(run.times[-1] for run, _ in scene["runs"]):
            label = "Result"
        text(d, 1880, 866, label, 27, ink, "rm")
        text(d, 1640, 866, f"Run {plan['play']} of {plan['rounds']}", 27, muted, "rm")
    else:
        text(d, 1880, 866, plan.get("mode", "Edited replay"), 27, muted, "rm")
    return im


def summary():
    im = header("Time to visible update")
    d = ImageDraw.Draw(im)
    text(d, 45, 178, plan["context"], 32)
    text(d, 1875, 178, f"Median of {plan['rounds']} runs per build", 30, muted, "rm")
    peak = max(max(s["medians"]) for s in scenes)
    spacing = min(145, 570 / len(scenes))
    for n, s in enumerate(scenes):
        y = 315 + n * spacing
        text(d, 45, y, s["short"], 34, width=510)
        for i, us in enumerate(s["medians"]):
            cy = y + (i - 0.5) * 48
            text(d, 700, cy, sides[i].title(), 26, colors[i], "rm")
            width = max(3, round(us / peak * 894))
            d.rounded_rectangle(px(737, cy - 10, 737 + width, cy + 10), 7 * scale, fill=colors[i])
            text(d, 1870, cy, ms(us), 32, ink, "rm", "mono")
    d.line(px(40, 861, 1880, 861), fill="#354051", width=2 * scale)
    return im


def timecode(t):
    seconds, millis = divmod(round(t * 1000), 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02},{millis:03}"


def encode(suffix):
    return Popen(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-an",
            "-vf",
            "scale=out_color_matrix=bt709",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-crf",
            "10" if scale == 2 else "14",
            "-preset",
            "veryfast" if scale == 2 else "fast",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-movflags",
            "+faststart",
            str(out / f"{stem}{suffix}.mp4"),
        ],
        stdin=PIPE,
    )


def card(n, scene, t):
    im = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(im)
    mint = colors[1]
    warm = colors[0]
    edge = "#42556A"
    slate = "#1B2532"

    def box(coords, r, fill, line=None, stroke=2):
        d.rounded_rectangle(px(*coords), r * scale, fill=fill, outline=line, width=stroke * scale)

    def line(coords, c, width=4):
        d.line(px(*coords), fill=c, width=width * scale, joint="curve")

    def dot(x, y, r, c):
        d.ellipse(px(x - r, y - r, x + r, y + r), fill=c)

    def ease(a, b):
        v = max(0, min(1, (t - a) / (b - a)))
        return v * v * (3 - 2 * v)

    im.paste(logo, px(123, 92), logo)
    text(d, 205, 125, "GitButler", 34)
    text(d, 375, 125, "GPUI", 32, muted, weight="Regular")
    step = min(128, 1100 / len(scenes))
    for j in range(len(scenes)):
        x = 1790 - (len(scenes) - j) * step
        box([x, 121, x + step * 0.85, 129], 4, mint if j == n else edge)
    text(d, 130, 320, f"CHAPTER  {n + 1:02}  /  {len(scenes):02}", 31, mint, weight="mono")
    for i, s in enumerate(scene["headline"]):
        text(d, 123, 465 + 131 * i, s, 105, [ink, mint][i], width=1005)
    text(d, 130, 746, scene["deck"], 37, muted, weight="Regular", width=1020)
    line([130, 910, 1790, 910], edge, 2)
    text(d, 130, 969, scene["revisions"][0], 30, warm, weight="mono")
    line([350, 969, 418, 969], muted, 3)
    line([405, 956, 418, 969, 405, 982], muted, 3)
    text(d, 457, 969, scene["revisions"][1], 30, mint, weight="mono")
    # Draw a different illustration for each chapter.
    for x in range(1170, 1791, 40):
        for y in range(260, 821, 40):
            dot(x, y, 2, "#2A394B")
    p = ease(0.32, 1.12)
    illustration = scene.get("illustration", "comparison")
    if illustration == "toggle":
        box([1225, 350, 1735, 720], 28, slate, edge)
        text(d, 1275, 417, scene["setting"], 31, width=295)
        box([1580, 391, 1685, 443], 26, "#22534F" if p > 0.5 else edge)
        dot(1607 + 51 * p, 417, 19, mint if p > 0.5 else ink)
        line([1226, 482, 1734, 482], edge, 2)
        for i, (color, sz) in enumerate([(warm, 220), (mint, 292)]):
            y = 553 + i * 83
            line([1276, y, 1302, y], color, 5)
            if i:
                line([1289, y - 13, 1289, y + 13], color, 5)
            box([1336, y - 7, 1336 + sz, y + 7], 7, color)
    elif illustration == "split":
        box([1225, 328, 1735, 743], 26, slate, edge)
        box([1244, 348, 1716, 504], 15, paper, mint, 3)
        box([1244, 522, 1716, 723], 15, paper, mint, 3)
        for i, length in enumerate([198, 340, 265]):
            y = 384 + i * 41
            if p < 0.98:
                box([1284, y, 1284 + length * (1 - p), y + 8], 4, edge)
            box([1284, y + 190, 1284 + length, y + 8 + 190], 4, edge)
        if p >= 0.98:
            text(d, 1480, 426, "No uncommitted changes", 26, muted, "mm")
    elif illustration == "comparison":
        for i, color in enumerate(colors):
            x = 1190 + i * 305
            box([x, 360, x + 270, 690], 22, slate, edge)
            text(d, x + 24, 410, sides[i].title(), 30, color)
            for row, length in enumerate([204, 130, 170, 110]):
                y = 480 + row * 44
                box([x + 24, y, x + 24 + length, y + 12], 6, edge)
            if i:
                box([x + 24, 524, x + 154 + 78 * p, 536], 6, mint)
    else:
        raise ValueError(f"Unknown illustration: {illustration}")
    return im


def result_banner(im, scene, frame, hold):
    d = ImageDraw.Draw(im)
    mint = colors[1]
    caption = scene["caption"]
    label = f"[{scene['category']}]:"
    reason = scene["motivation"]
    reason_size = 33
    label_size = 28
    padding = 28
    label_width = d.textlength(label, font=font(label_size, "mono")) / scale
    reason_offset = padding + label_width + 20
    width = max(
        166 + d.textlength(caption, font=font(40)) / scale + padding,
        reason_offset + d.textlength(reason, font=font(reason_size, "Medium")) / scale + padding,
    )
    if width > 1820:
        raise ValueError(f"Result or benefit exceeds one line in {scene['title']}")
    x = 960 - width / 2
    end = x + width
    if frame < hold:
        d.rounded_rectangle(px(x, 925, end, 1005), 14 * scale, fill=mint)
        text(d, x + padding, 965, "RESULT", 28, paper, weight="mono")
        d.line(px(x + 142, 942, x + 142, 988), fill="#377B6F", width=2 * scale)
        text(d, x + 166, 965, caption, 40, paper, width=1630)
        progress = (frame + 1) / hold
        d.line(px(x + 2, 1018, x + 2 + (width - 4) * progress, 1018), fill=mint, width=4 * scale)
    else:
        d.rounded_rectangle(
            px(x, 925, end, 1005),
            14 * scale,
            fill="#25243B",
            outline="#45405F",
            width=scale,
        )
        text(d, x + padding, 965, label, label_size, "#C2B2FF", weight="mono")
        text(d, x + reason_offset, 965, reason, reason_size, "#E6E6F3", weight="Medium")


def render(clean=None, final=None):
    start = 0
    cues = []
    chapters = scenes + ([plan["summary"]] if timed else [])
    for n, scene in enumerate(chapters):
        count = round(fps * scene["duration"])
        caption = scene["caption"]
        editorial = not timed and "headline" in scene
        if n < len(scenes):
            revisions = scene.get("revisions", plan.get("revisions"))
            if not revisions or len(revisions) != 2:
                raise ValueError("Provide paired Before and After labels")
            scene["revisions"] = revisions
        if editorial:
            if not scene.get("actions") or not scene["category"].strip() or not scene["motivation"].strip():
                raise ValueError("Each chapter needs an action, a category and a motivation")
            if len(scene["headline"]) != 2:
                raise ValueError("Give the outcome headline two lines")
            intro = round(fps * scene.get("intro", plan.get("intro", 3)))
            result = round(fps * scene["result"])
            hold = round(fps * scene.get("resultHighlight", plan.get("resultHighlight", 2.5)))
            change = result + hold
            if intro < 1 or result < 0 or hold < 1 or change >= count:
                raise ValueError("Allow time for the chapter card, result and motivation")
            last = 0
            for begin, end, action, rect in scene["actions"]:
                if not (last <= begin < end <= scene["result"] and ceil(begin * fps) < ceil(end * fps)):
                    raise ValueError("Actions must be ordered and finish by the result")
                last = end
            for j in [intro - 1] if args.preview else range(intro):
                frame = card(n, scene, j / fps)
                if j == intro - 1:
                    frame.save(out / f"intro-{n + 1}.png")
                if clean:
                    buf = frame.tobytes()
                    clean.stdin.write(buf)
                    final.stdin.write(buf)
            start += intro
            benefit = f"[{scene['category']}]: {scene['motivation']}"
            phrases = [(result, change, caption), (change, count, benefit)]
        else:
            phrases = [(0, count - 0.08 * fps, caption)]
        for begin, end, phrase in phrases:
            cues.append(
                f"{len(cues) + 1}\n{timecode((start + begin) / fps)} --> {timecode((start + end) / fps)}\n{phrase}\n\n"
            )
        start += count
        preview = min(count - 1, round(scene.get("preview", scene["duration"] * 0.6) * fps))
        previews = {}
        if editorial:
            previews[result] = f"result-{n + 1}.png"
            previews[change] = f"value-{n + 1}.png"
            for index, (begin, end, _, _) in enumerate(scene["actions"], 1):
                previews[ceil(end * fps) - 1] = f"action-{n + 1}-{index}.png"
        if (
            timed
            and n < len(scenes)
            and any(scene.get("lead", 1.25) + us / 1e6 >= scene["duration"] for _, us in scene["runs"])
        ):
            raise ValueError("Take ends before the visible update")
        if timed and n == len(scenes):
            chart = summary()
        for k in sorted({preview, *previews}) if args.preview else range(count):
            im = chart.copy() if n == len(scenes) else show(scene, k / fps)
            if clean:
                clean.stdin.write(im.tobytes())
            if editorial:
                if k >= result:
                    result_banner(im, scene, k - result, hold)
            else:
                text(ImageDraw.Draw(im), 960, 965, caption, 39, ink, "mm", "Medium", 1760)
            if k in previews:
                im.save(out / previews[k])
            if final:
                final.stdin.write(im.tobytes())
            if k == preview:
                im.save(out / f"{stem}-{n + 1}.png")
    (out / f"{stem}-clean.srt").write_text("".join(cues), encoding="utf8")


if timed:
    measure()
if args.preview:
    render()
else:
    with encode("-clean") as a, encode("") as b:
        render(a, b)
    if a.returncode or b.returncode:
        raise RuntimeError("Video encoding failed")
