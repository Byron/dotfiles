# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "imageio-ffmpeg==0.8.2"]
# ///
"""Render a pair of timestamped GPUI runs or an editorial still sequence."""
import argparse
import csv
from functools import lru_cache
import json
from pathlib import Path
from statistics import median
from subprocess import Popen, PIPE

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
left = [40, 978]
w, h, top = 902, 600, 209
logo = Image.open(args.repo/"crates/gitbutler-tauri/icons/release/icon.png").convert("RGBA")
logo = logo.resize((66,66), Image.Resampling.LANCZOS)
mask = Image.new("L", (w,h))
ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1), 14, fill=255)


@lru_cache
def font(size, weight="SemiBold"):
    name = "GeistMonoNerdFontMono-Regular.otf" if weight == "mono" else f"Inter-{weight}.ttf"
    return ImageFont.truetype(str(fonts/name), size)


def text(d, x, y, s, size, color=ink, anchor="lm", weight="SemiBold", width=1850):
    face = font(size, weight)
    if d.textlength(s, font=face) > width:
        raise ValueError(f"Text does not fit: {s}")
    d.text((x,y),s,font=face,fill=color,anchor=anchor)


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
def panel(path):
    with Image.open(path) as im:
        crop = im.convert("RGB").crop(plan["crop"]) if "crop" in plan else im.convert("RGB")
        return ImageOps.pad(crop,(w,h),method=Image.Resampling.LANCZOS,color="#171A20")


def header(title):
    im = Image.new("RGB",(1920,1080),paper)
    im.paste(logo,(1559,19),logo)
    d = ImageDraw.Draw(im)
    text(d,40,52,title,46,width=1470)
    text(d,1636,52,"GitButler",32)
    text(d,1882,52,"GPUI",28,muted,"rm","Regular")
    d.line((40,103,1880,103),fill="#354051",width=2)
    return im


def ms(us):
    return f"{us/1000:,.0f} ms"


def show(scene, t):
    im = header(scene["title"])
    d = ImageDraw.Draw(im)
    elapsed = round((t-scene.get("lead",1.25))*1e6)
    for i,x in enumerate(left):
        color = colors[i]
        d.rounded_rectangle((x,143,x+6,175),3,fill=color)
        text(d,x+22,158,sides[i].title(),36,color)
        text(d,x+178,158,plan["revisions"][i],24,muted,"lm","mono")
        if timed:
            run,us = scene["runs"][i]
            path = run.file(run.index(elapsed))
            label = "Ready" if elapsed<0 else ms(min(us, elapsed))
            text(d,x+w,157,label,39,color if elapsed>=us else ink,"rm","mono")
        else:
            points = scene[sides[i]]
            path = root/next(p for at,p in reversed(points) if t>=at)
        d.rounded_rectangle((x-2,top-2,x+w+1,top+h+1),16,fill="#485566")
        im.paste(panel(path),(x,top),mask)
        if timed:
            rect = scene["highlight"]
            # Keep the recorded pixels unobstructed until the target is visible.
            if elapsed >= us:
                a,b,c,e = rect
                d.rounded_rectangle((x+a,top+b,x+c,top+e),10,outline=color,width=3)
        else:
            for start,end,a,b,c,e in scene.get("highlights",{}).get(sides[i],[]):
                if start<=t<end:
                    d.rounded_rectangle((x+a,top+b,x+c,top+e),10,outline=color,width=3)
    text(d,40,866,plan["context"],27,muted,width=1000)
    if timed:
        label = "Ready" if elapsed<0 else "1× capture"
        if elapsed>=min(run.times[-1] for run,_ in scene["runs"]):
            label = "Result"
        text(d,1880,866,label,27,ink,"rm")
        text(d,1640,866,f"Run {plan['play']} of {plan['rounds']}",27,muted,"rm")
    else:
        text(d,1880,866,plan.get("mode","Edited replay"),27,muted,"rm")
    return im


def summary():
    im = header("Time to visible update")
    d = ImageDraw.Draw(im)
    text(d,45,178,plan["context"],32)
    text(d,1875,178,f"Median of {plan['rounds']} runs per build",30,muted,"rm")
    peak = max(max(s["medians"]) for s in scenes)
    spacing = min(145, 570/len(scenes))
    for n,s in enumerate(scenes):
        y = 315 + n*spacing
        text(d,45,y,s["short"],34,width=510)
        for i,us in enumerate(s["medians"]):
            cy = y+(i-.5)*48
            text(d,700,cy,sides[i].title(),26,colors[i],"rm")
            width = max(3,round(us/peak*894))
            d.rounded_rectangle((737,cy-10,737+width,cy+10),7,fill=colors[i])
            text(d,1870,cy,ms(us),32,ink,"rm","mono")
    d.line((40,861,1880,861),fill="#354051",width=2)
    return im


def timecode(t):
    seconds, millis = divmod(round(t*1000),1000)
    minutes, seconds = divmod(seconds,60)
    return f"{minutes//60:02}:{minutes%60:02}:{seconds:02},{millis:03}"


def encode(suffix):
    return Popen([imageio_ffmpeg.get_ffmpeg_exe(),"-loglevel","error","-y","-f","rawvideo",
        "-pix_fmt","rgb24","-s","1920x1080","-r",str(fps),"-i","-","-an","-vf","scale=out_color_matrix=bt709",
        "-c:v","libx264","-threads","4","-crf","14","-preset","fast","-pix_fmt","yuv420p",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-movflags","+faststart",
        str(out/f"{stem}{suffix}.mp4")], stdin=PIPE)


def render(clean=None, final=None):
    start = 0
    cues = []
    chapters = scenes + ([plan["summary"]] if timed else [])
    for n,scene in enumerate(chapters):
        count = round(fps*scene["duration"])
        caption = scene["caption"]
        cues.append(f"{n+1}\n{timecode(start/fps)} --> {timecode((start+count)/fps-.08)}\n{caption}\n\n")
        start += count
        preview = round(scene.get("preview",scene["duration"]*.6)*fps)
        if timed and n<len(scenes) and any(scene.get("lead",1.25)+us/1e6>=scene["duration"] for _,us in scene["runs"]):
            raise ValueError("Take ends before the visible update")
        for k in ([preview] if args.preview else range(count)):
            im = summary() if n==len(scenes) else show(scene,k/fps)
            if clean:
                clean.stdin.write(im.tobytes())
            text(ImageDraw.Draw(im),960,965,caption,39,ink,"mm","Medium",1760)
            if final:
                final.stdin.write(im.tobytes())
            if k==preview:
                im.save(out/f"{stem}-{n+1}.png")
    (out/f"{stem}-clean.srt").write_text("".join(cues),encoding="utf8")


if timed:
    measure()
if args.preview:
    render()
else:
    with encode("-clean") as a, encode("") as b:
        render(a,b)
    if a.returncode or b.returncode:
        raise RuntimeError("Video encoding failed")
