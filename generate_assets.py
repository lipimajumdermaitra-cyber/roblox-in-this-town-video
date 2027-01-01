import asyncio
import json
import os
import random
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.abspath("build")
os.makedirs(OUT, exist_ok=True)

SCRIPT_TEXT = (
    "In this town, it is illegal to smile. "
    "Look at the law right behind me. Signed by Judge Pike. "
    "Every single house on this street locks its doors at six PM. "
    "Nobody waves. Nobody laughs. Everyone wears a serious face. "
    "Even at the town square, the rule never breaks. "
    "Until one day, one noob forgot the law... and smiled. "
    "Now the whole town is following him. "
    "Wait for part two, and comment your town's rule!"
)

def load_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def load_sans_bold(size):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def make_town_law_sign():
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (228, 214, 182))
    dr = ImageDraw.Draw(img)
    rng = random.Random(7)
    # Subtle parchment noise
    for _ in range(18000):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        d = rng.randint(-12, 10)
        dr.point((x, y), fill=(228 + d, 214 + d, 182 + d))

    # Wood border frame (matching vid_1.png!)
    dr.rectangle([0, 0, W, H], outline=(76, 44, 24), width=38)
    dr.rectangle([38, 38, W - 38, 165], fill=(214, 198, 164), outline=(120, 88, 56), width=4)
    dr.rectangle([38, 860, W - 38, H - 38], fill=(214, 198, 164), outline=(120, 88, 56), width=4)
    # Center plank seam
    dr.line([(W // 2, 165), (W // 2, 860)], fill=(158, 138, 106), width=4)

    f_hdr = load_font(68, bold=True)
    f_big = load_font(124, bold=True)
    f_sig = load_font(54, bold=False)

    dr.text((W // 2, 102), "TOWN LAW No. 1", fill=(28, 22, 18), font=f_hdr, anchor="mm")
    lines = ["IT IS", "ILLEGAL", "TO", "SMILE . . ."]
    ys = [285, 435, 585, 740]
    for txt, yy in zip(lines, ys):
        dr.text((W // 2, yy), txt, fill=(186, 22, 22), font=f_big, anchor="mm")
    dr.text((W // 2, 922), "signed: Judge H. Pike", fill=(32, 26, 20), font=f_sig, anchor="mm")

    img.save(os.path.join(OUT, "town_law_sign.png"))
    print("Wrote town_law_sign.png")

def make_stud_texture(name, base_rgb, sz=512, tiles=4):
    img = Image.new("RGB", (sz, sz), base_rgb)
    dr = ImageDraw.Draw(img)
    step = sz // tiles
    hi = tuple(min(255, c + 30) for c in base_rgb)
    sh = tuple(max(0, c - 34) for c in base_rgb)
    for ty in range(tiles):
        for tx in range(tiles):
            x0, y0 = tx * step, ty * step
            dr.rectangle([x0, y0, x0 + step - 1, y0 + step - 1], outline=sh, width=2)
            cx, cy = x0 + step // 2, y0 + step // 2
            r = int(step * 0.28)
            dr.ellipse([cx - r + 3, cy - r + 3, cx + r + 3, cy + r + 3], fill=sh)
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hi, outline=sh, width=2)
    img.save(os.path.join(OUT, name))
    print("Wrote", name)

def make_sky_texture():
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H))
    dr = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        # Bright crisp Roblox daylight sky matching ref1.jpg & vid_1.png
        r = int(34 + 130 * (t ** 1.1))
        g = int(108 + 110 * (t ** 1.0))
        b = int(218 + 30 * t)
        dr.line([(0, y), (W, y)], fill=(min(255, r), min(255, g), min(255, b)))
    # Soft white clouds
    rng = random.Random(12)
    for _ in range(18):
        cx = rng.randint(40, W - 40)
        cy = rng.randint(140, 560)
        for _ in range(5):
            rx = rng.randint(36, 95)
            ry = rng.randint(18, 42)
            ox = rng.randint(-60, 60)
            oy = rng.randint(-14, 14)
            dr.ellipse([cx + ox - rx, cy + oy - ry, cx + ox + rx, cy + oy + ry], fill=(242, 246, 255))
    img.save(os.path.join(OUT, "roblox_sky.png"))
    print("Wrote roblox_sky.png")

async def make_tts_and_captions():
    import edge_tts, subprocess
    voice_path = os.path.join(OUT, "voice.mp3")
    comm = edge_tts.Communicate(SCRIPT_TEXT, voice="en-US-AndrewNeural", rate="+6%", boundary="WordBoundary")
    words = []
    try:
        with open(voice_path, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start = chunk["offset"] / 10_000_000.0
                    dur = chunk["duration"] / 10_000_000.0
                    words.append((start, start + max(dur, 0.14), chunk["text"].upper()))
    except TypeError:
        comm = edge_tts.Communicate(SCRIPT_TEXT, voice="en-US-AndrewNeural", rate="+6%")
        with open(voice_path, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])

    # Probe exact voice duration
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice_path],
        capture_output=True, text=True
    )
    dur = float(res.stdout.strip()) if res.stdout.strip() else 22.0

    # Fallback evenly timed viral word captions if WordBoundary wasn't emitted
    if not words:
        toks = SCRIPT_TEXT.upper().split()
        step = max(dur - 0.3, 1.0) / max(len(toks), 1)
        for idx, w in enumerate(toks):
            words.append((idx * step, (idx + 1) * step, w))

    # Group into punchy 2-3 word yellow viral captions matching vid_1.png!
    ass_path = os.path.join(OUT, "captions.ass")
    def fmt_t(s):
        h = int(s // 3600)
        m = int((s % 3600) // 60)
        sec = s % 60
        return f"{h}:{m:02d}:{sec:05.2f}"

    groups = []
    i = 0
    while i < len(words):
        chunk = words[i:i + 3]
        st = chunk[0][0]
        en = chunk[-1][1]
        txt = " ".join(w[2] for w in chunk)
        groups.append((st, en, txt))
        i += 3

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Viral,DejaVu Sans,84,&H002BE8FF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,2,0,1,8,4,2,60,60,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(header)
        for st, en, txt in groups:
            f.write(f"Dialogue: 0,{fmt_t(st)},{fmt_t(en)},Viral,,0,0,0,,{txt}\n")

    dur_final = max(dur, words[-1][1] + 0.4) if words else dur
    with open(os.path.join(OUT, "meta.json"), "w") as f:
        json.dump({"duration": dur_final, "word_count": len(words)}, f)
    print(f"Wrote voice.mp3 & captions.ass ({len(words)} words, {dur_final:.2f}s)")

if __name__ == "__main__":
    make_town_law_sign()
    make_stud_texture("stud_grass.png", (76, 178, 72), sz=512, tiles=4)
    make_stud_texture("stud_plaza.png", (192, 196, 206), sz=512, tiles=4)
    make_stud_texture("stud_road.png", (84, 88, 96), sz=512, tiles=4)
    make_sky_texture()
    asyncio.run(make_tts_and_captions())
