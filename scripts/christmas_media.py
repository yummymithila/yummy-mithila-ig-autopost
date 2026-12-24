"""
Yummy Mithila Christmas Campaign 2026 — Cinematic Edition.
Designed to feel like a warm, joyful holiday greeting first — with natural,
understated Yummy Mithila brand presence (zero salesy ad banners, zero tofu boxes,
strict IG safe zones, zero watermarks).

Visual upgrades:
  - 3-beat dynamic visual choreography per Story (no frozen static box!)
    * Beat 1: Full-screen twinkling Christmas B-roll + glowing title crest (no heavy card)
    * Beat 2: Animated golden-halo reveal of the Santa-dressed Yummy Mithila model
              with smooth Ken Burns zoom, drifting bokeh orbs & glass lower-third
    * Beat 3: Warm festive wreath sign-off ("With love, Team Yummy Mithila")
  - Smooth 0.55s cross-dissolve transitions between every beat & B-roll clip
  - Multi-depth falling snow + drifting warm golden bokeh + twinkling fairy garland
  - Lush synthesized royalty-free Christmas jingles (glockenspiel + harmony + sleigh bells)
  - Locked Gemini TTS voices (Puck for Stories, Aoede for Reel)
  - Strict one-time 2026-only guard for scheduled runs
"""
import argparse
import datetime
import json
import math
import os
import random
import struct
import subprocess
import tempfile
import time
import wave

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from publish_ig import post_first_comment, publish_to_instagram
from stock_media import fetch_scene_media
from voiceover import generate_scene_voiceovers

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT, "assets")
BRAND_LOGO = os.path.join(ASSETS_DIR, "brand", "logo.png")
PACKAGING_DIR = os.path.join(ASSETS_DIR, "packaging")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
PUBLISHED_DIR = os.path.join(ROOT, "published")
HISTORY_PATH = os.path.join(ROOT, "data", "history.json")
META_PATH = os.path.join(PUBLISHED_DIR, "pending_christmas_meta.json")

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
W, H = 1080, 1920
FPS = 30

# Strict Instagram Reels & Stories safe zone
SAFE_LEFT = 76
SAFE_RIGHT = 895
SAFE_TOP = 285
SAFE_BOTTOM = 1465
SAFE_W = SAFE_RIGHT - SAFE_LEFT
SAFE_CX = (SAFE_LEFT + SAFE_RIGHT) // 2

# Warm Holiday Palette
CRIMSON = (164, 28, 38)
CRIMSON_DEEP = (72, 10, 16)
EMERALD_DEEP = (10, 38, 24)
GOLD = (242, 196, 86)
GOLD_BRIGHT = (255, 234, 158)
CREAM = (255, 250, 240)
WHITE = (255, 255, 255)

SLOTS = {
    "story_eve": {
        "mode": "story",
        "target_date": "2026-12-24",
        "target_ist": "13:00",
        "title": "Christmas Eve Magic",
        "badge": "CHRISTMAS EVE",
        "melody": "jingle_bells",
        "gemini_voice": "Puck",
        "edge_voice": "hi-IN-MadhurNeural",
        "style_note": "warm, joyful, smiling friend wishing Merry Christmas Eve on a cozy winter night, natural conversational rhythm, never salesy",
        "hero_img": "christmas_santa_01.jpg",
        "out_mp4": "christmas_story_eve.mp4",
        "out_cover": "christmas_story_eve.jpg",
        "stock_queries": [
            "christmas tree lights glowing night",
            "christmas ornaments bells decoration",
        ],
        "beats": [
            {"title": "Christmas Eve\nis Here!", "sub": "Twinkling lights & cozy winter vibes"},
            {"title": "Gather Close,\nLaugh Loud", "sub": "Warm hugs & festive cheer tonight"},
            {"title": "Merry Christmas Eve", "sub": "With love, Team Yummy Mithila"},
        ],
        "vo_lines": [
            "क्रिसमस ईव की ढेर सारी खुशियां! ट्री चमक रहा है, लाइट्स जगमगा रहीं, और जिंगल्स बज रहे हैं।",
            "आज की शाम हो बस हँसी, प्यारी बातें और अपने खास लोगों के साथ।",
            "हमारी तरफ़ से आपको मैरी क्रिसमस ईव — प्यार के साथ, यमी मिथिला परिवार!",
        ],
        "caption": "Twinkling lights, warm hugs & Christmas Eve magic ✨🎄\n\nWishing you the coziest evening!\n— Team Yummy Mithila ❤️\n\n#ChristmasEve #MerryChristmas #HolidayMagic #YummyMithila",
    },
    "story_day": {
        "mode": "story",
        "target_date": "2026-12-25",
        "target_ist": "11:00",
        "title": "Merry Christmas Wishes",
        "badge": "MERRY CHRISTMAS",
        "melody": "we_wish",
        "gemini_voice": "Puck",
        "edge_voice": "hi-IN-MadhurNeural",
        "style_note": "warm, cheerful, genuine friend wishing Merry Christmas with a big smile, upbeat natural rhythm, not an advertisement",
        "hero_img": "christmas_santa_02.jpg",
        "out_mp4": "christmas_story_day.mp4",
        "out_cover": "christmas_story_day.jpg",
        "stock_queries": [
            "santa claus christmas gifts",
            "christmas morning celebration family",
        ],
        "beats": [
            {"title": "Merry\nChristmas!", "sub": "Warm lights, big smiles & cozy mornings"},
            {"title": "Spread The\nFestive Joy", "sub": "Hug tight, laugh loud & make memories"},
            {"title": "With Love & Joy", "sub": "From the Yummy Mithila Family"},
        ],
        "vo_lines": [
            "मैरी क्रिसमस यारों! आज की सुबह हो प्यारी मुस्कान, चमकती लाइट्स और अपनों के साथ।",
            "सांता चुपके से आए या न आए, आपके घर में ढेर सारी हँसी और मीठी यादें ज़रूर हों।",
            "हैप्पी क्रिसमस और हैप्पी हॉलिडेज़! यमी मिथिला परिवार की तरफ़ से ढेर सारा प्यार।",
        ],
        "caption": "Merry Christmas from our family to yours! 🎄✨\nWishing you warmth, laughter, and cozy moments all season long.\n\n#MerryChristmas #SeasonGreetings #YummyMithila",
    },
    "reel_christmas": {
        "mode": "post",
        "target_date": "2026-12-25",
        "target_ist": "09:00",
        "title": "Merry Christmas from Yummy Mithila",
        "badge": "SEASON'S GREETINGS",
        "melody": "we_wish",
        "gemini_voice": "Aoede",
        "edge_voice": "hi-IN-SwaraNeural",
        "style_note": "warm, sparkling, heartfelt Indian female host wishing Merry Christmas like a close friend, graceful festive energy, not an advertisement",
        "hero_img": "christmas_santa_01.jpg",
        "hero_img_2": "ym_jar_09.jpg",
        "hero_img_santa_2": "christmas_santa_02.jpg",
        "out_mp4": "christmas_reel.mp4",
        "out_cover": "christmas_reel_cover.jpg",
        "scenes": [
            {
                "query": "christmas tree lights bokeh night",
                "badge": "MERRY CHRISTMAS",
                "title": "Lights, Laughter\n& Warm Hugs",
                "sub": "To everyone who makes every day bright",
                "vo": "मैरी क्रिसमस! आज का दिन है रोशनी, हँसी और उन लोगों के नाम, जो हर दिन को खास बनाते हैं।",
                "mode": "full_broll",
            },
            {
                "query": "santa claus christmas gift box",
                "badge": "SEASON OF JOY",
                "title": "Unwrap Smiles\nWith Loved Ones",
                "sub": "Peace, happiness & cozy winter cheer",
                "vo": "सांता की तरह हम भी बस यही दुआ करते हैं कि आपके घर में हमेशा खुशियां और मुस्कुराहटें भरी रहें।",
                "mode": "santa_2",
            },
            {
                "query": "christmas dinner table celebration lights",
                "badge": "FESTIVE MOMENTS",
                "title": "Magic In Every\nLaugh & Moment",
                "sub": "Warm holiday cheer from Yummy Mithila",
                "vo": "हर छोटी खुशी, हर गपशप और हर क्रिसमस शाम और भी प्यारी बने, बस यही है हमारी दुआ।",
                "mode": "dual_showcase",
            },
            {
                "query": "christmas sparklers celebration",
                "badge": "MERRY CHRISTMAS",
                "title": "Merry Christmas\n& Happy Holidays!",
                "sub": "With love, Team Yummy Mithila",
                "vo": "यमी मिथिला परिवार की तरफ़ से आपको और आपके परिवार को मैरी क्रिसमस! आज का दिन जी भर के मनाएं।",
                "mode": "wreath_finale",
            },
        ],
        "caption": (
            "Merry Christmas from our family to yours! 🎄✨\n\n"
            "Wishing you twinkling lights, loud laughter, warm hugs, and memories that stay long after the tree comes down.\n\n"
            "With love, Team Yummy Mithila ❤️\n\n"
            "#MerryChristmas #Christmas2026 #SeasonGreetings #HolidayCheer #YummyMithila"
        ),
    },
}


# ---------------------------------------------------------------------------
# 1. Lush Pure-Python Christmas Jingle Synthesizer (100% Royalty-Free)
# ---------------------------------------------------------------------------

NOTE_HZ = {
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    "C6": 1046.50, "F#5": 739.99, "F#4": 369.99, "R": 0.0,
}

JINGLE_BELLS = [
    ("E5", 0.5), ("E5", 0.5), ("E5", 1.0),
    ("E5", 0.5), ("E5", 0.5), ("E5", 1.0),
    ("E5", 0.5), ("G5", 0.5), ("C5", 0.75), ("D5", 0.25), ("E5", 2.0),
    ("F5", 0.5), ("F5", 0.5), ("F5", 0.75), ("F5", 0.25),
    ("F5", 0.5), ("E5", 0.5), ("E5", 0.5), ("E5", 0.25), ("E5", 0.25),
    ("E5", 0.5), ("D5", 0.5), ("D5", 0.5), ("E5", 0.5), ("D5", 1.0), ("G5", 1.0),
]

WE_WISH_MERRY = [
    ("D5", 0.75),
    ("G5", 0.75), ("G5", 0.375), ("A5", 0.375), ("G5", 0.375), ("F#5", 0.375),
    ("E5", 0.75), ("E5", 0.75), ("E5", 0.75),
    ("A5", 0.75), ("A5", 0.375), ("B5", 0.375), ("A5", 0.375), ("G5", 0.375),
    ("F#5", 0.75), ("D5", 0.75), ("D5", 0.75),
    ("B5", 0.75), ("B5", 0.375), ("C6", 0.375), ("B5", 0.375), ("A5", 0.375),
    ("G5", 0.75), ("E5", 0.75), ("D5", 0.375), ("D5", 0.375),
    ("E5", 0.75), ("A5", 0.75), ("F#5", 0.75), ("G5", 1.5),
]


def synthesize_christmas_jingle(out_wav: str, melody: str, duration_sec: float, sr: int = 44100) -> str:
    """Warm glockenspiel + gentle octave harmony + crisp sleigh bells + lush chord pad."""
    seq = JINGLE_BELLS if melody == "jingle_bells" else WE_WISH_MERRY
    beat_sec = 0.42 if melody == "jingle_bells" else 0.46
    n_samples = int(duration_sec * sr)
    buf = [0.0] * n_samples
    rng = random.Random(20261225 if melody == "we_wish" else 20261224)

    t_cursor = 0.0
    while t_cursor < duration_sec:
        for note, beats in seq:
            dur = beats * beat_sec
            hz = NOTE_HZ.get(note, 0.0)
            if hz > 0 and t_cursor < duration_sec:
                start_i = int(t_cursor * sr)
                end_i = min(n_samples, int((t_cursor + dur * 1.65) * sr))
                for i in range(start_i, end_i):
                    lt = (i - start_i) / sr
                    env = math.exp(-3.1 * lt) * min(1.0, lt / 0.006)
                    # Lead celesta bell + soft lower-octave warmth
                    val = (
                        0.55 * math.sin(2 * math.pi * hz * lt)
                        + 0.22 * math.sin(2 * math.pi * hz * 2.0 * lt) * math.exp(-2.4 * lt)
                        + 0.16 * math.sin(2 * math.pi * (hz * 0.5) * lt) * math.exp(-1.8 * lt)
                        + 0.07 * math.sin(2 * math.pi * hz * 3.0 * lt) * math.exp(-4.8 * lt)
                    )
                    buf[i] += 0.36 * env * val
            t_cursor += dur
            if t_cursor >= duration_sec:
                break

    # Crisp sleigh-bell shaker pulse
    step = beat_sec * 0.5
    tb = 0.0
    while tb < duration_sec:
        start_i = int(tb * sr)
        bell_len = int(0.085 * sr)
        for j in range(bell_len):
            idx = start_i + j
            if idx >= n_samples:
                break
            lt = j / sr
            env = math.exp(-36.0 * lt) * min(1.0, lt / 0.003)
            shimmer = (
                0.42 * math.sin(2 * math.pi * 6400 * lt)
                + 0.34 * math.sin(2 * math.pi * 8700 * lt)
                + 0.24 * (rng.random() * 2 - 1)
            )
            buf[idx] += 0.068 * env * shimmer
        tb += step

    # Lush warm major-7 holiday pad
    pad_notes = (130.81, 164.81, 196.00, 246.94) if melody == "jingle_bells" else (196.00, 246.94, 293.66, 369.99)
    for i in range(n_samples):
        t = i / sr
        fade_in = min(1.0, t / 0.5)
        fade_out = min(1.0, max(0.0, (duration_sec - t) / 1.1))
        pad = sum(math.sin(2 * math.pi * f * t) for f in pad_notes) / len(pad_notes)
        buf[i] = (buf[i] + 0.095 * pad) * fade_in * fade_out

    peak = max((abs(x) for x in buf), default=1.0) or 1.0
    scale = min(1.0, 0.78 / peak)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for x in buf:
            s = max(-32767, min(32767, int(x * scale * 32767)))
            frames.extend(struct.pack("<h", s))
        wf.writeframes(bytes(frames))
    return out_wav


# ---------------------------------------------------------------------------
# 2. Fonts & Mixed-Script Zero-Tofu Text Renderer
# ---------------------------------------------------------------------------

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def _font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    key = (filename, size)
    if key not in _FONT_CACHE:
        p = os.path.join(FONTS_DIR, filename)
        if os.path.exists(p):
            _FONT_CACHE[key] = ImageFont.truetype(p, size=size)
        else:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def _is_deva(ch: str) -> bool:
    return 0x0900 <= ord(ch) <= 0x097F


def _split_runs(text: str) -> list[tuple[str, str]]:
    runs = []
    cur_kind, cur_buf = None, []
    for ch in text:
        if ch in ("•", "·"):
            if cur_buf:
                runs.append((cur_kind, "".join(cur_buf)))
                cur_buf = []
                cur_kind = None
            runs.append(("dot", ch))
            continue
        k = "deva" if _is_deva(ch) else "latin"
        if cur_kind is None or k == cur_kind:
            cur_kind = k
            cur_buf.append(ch)
        else:
            runs.append((cur_kind, "".join(cur_buf)))
            cur_kind = k
            cur_buf = [ch]
    if cur_buf:
        runs.append((cur_kind, "".join(cur_buf)))
    return runs


def _measure_mixed(draw: ImageDraw.ImageDraw, text: str, size: int, latin_font: str = "Nunito-Bold.ttf") -> float:
    total = 0.0
    for kind, seg in _split_runs(text):
        if kind == "dot":
            total += size * 0.45
        else:
            f = _font("NotoSansDevanagari-Bold.ttf" if kind == "deva" else latin_font, size)
            bb = draw.textbbox((0, 0), seg, font=f)
            total += bb[2] - bb[0]
    return total


def _draw_mixed(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    size: int,
    fill: tuple,
    latin_font: str = "Nunito-Bold.ttf",
    anchor_center: bool = False,
    shadow: bool = False,
) -> float:
    if anchor_center:
        x = x - _measure_mixed(draw, text, size, latin_font=latin_font) / 2.0
    if shadow:
        _draw_mixed(draw, x + 2, y + 3, text, size, (0, 0, 0, 175), latin_font=latin_font, shadow=False)
    cx = x
    for kind, seg in _split_runs(text):
        if kind == "dot":
            r = max(3, int(size * 0.11))
            dy = int(size * 0.48)
            draw.ellipse((cx + size * 0.12, y + dy - r, cx + size * 0.12 + 2 * r, y + dy + r), fill=fill)
            cx += size * 0.45
        else:
            f = _font("NotoSansDevanagari-Bold.ttf" if kind == "deva" else latin_font, size)
            draw.text((cx, y), seg, font=f, fill=fill)
            bb = draw.textbbox((0, 0), seg, font=f)
            cx += bb[2] - bb[0]
    return cx


def _fit_size(draw: ImageDraw.ImageDraw, text: str, max_w: int, start_size: int, min_size: int = 22, latin_font: str = "Nunito-Bold.ttf") -> int:
    sz = start_size
    while sz > min_size and _measure_mixed(draw, text, sz, latin_font=latin_font) > max_w:
        sz -= 2
    return sz


# ---------------------------------------------------------------------------
# 3. Video B-roll Extractor (with warm festive grading)
# ---------------------------------------------------------------------------

def _extract_broll_frames(media_info: dict, target_count: int, out_dir: str) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    m_path = media_info.get("path")
    m_type = media_info.get("type", "image")

    if m_path and os.path.exists(m_path) and m_type == "video":
        pattern = os.path.join(out_dir, "br_%04d.jpg")
        # Gentle festive warmth + contrast pop via ffmpeg eq/colorbalance
        vf = (
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
            "eq=contrast=1.06:saturation=1.18:brightness=0.01"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-stream_loop", "-1", "-i", m_path, "-vf", vf, "-frames:v", str(target_count), "-q:v", "3", pattern],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        frames = sorted(
            os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("br_") and f.endswith(".jpg")
        )
        if frames:
            return frames

    bg_img = None
    if m_path and os.path.exists(m_path):
        try:
            src = ImageOps.exif_transpose(Image.open(m_path)).convert("RGB")
            iw, ih = src.size
            tr, ir = W / H, iw / ih
            nw, nh = (int(ih * tr), ih) if ir > tr else (iw, int(iw / tr))
            left, top = (iw - nw) // 2, (ih - nh) // 2
            bg_img = src.crop((left, top, left + nw, top + nh)).resize((W + 120, H + 210), Image.Resampling.LANCZOS)
        except Exception:
            bg_img = None

    if bg_img is None:
        grad = Image.new("RGB", (1, H + 210))
        gp = grad.load()
        for y in range(H + 210):
            r = y / (H + 210)
            gp[0, y] = (
                int(EMERALD_DEEP[0] * (1 - r) + CRIMSON_DEEP[0] * r),
                int(EMERALD_DEEP[1] * (1 - r) + CRIMSON_DEEP[1] * r),
                int(EMERALD_DEEP[2] * (1 - r) + CRIMSON_DEEP[2] * r),
            )
        bg_img = grad.resize((W + 120, H + 210), Image.Resampling.BILINEAR)

    out_paths = []
    for i in range(target_count):
        prog = i / max(1, target_count - 1)
        ox = int(60 * prog)
        oy = int(105 * prog)
        fp = os.path.join(out_dir, f"fb_{i:04d}.jpg")
        bg_img.crop((ox, oy, ox + W, oy + H)).save(fp, "JPEG", quality=88)
        out_paths.append(fp)
    return out_paths


# ---------------------------------------------------------------------------
# 4. Cinematic Holiday Overlays (Bokeh, Snow, Garland, Sparkles, Wreath)
# ---------------------------------------------------------------------------

def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _make_snow(count: int = 64, seed: int = 2026) -> list[dict]:
    rng = random.Random(seed)
    return [
        {
            "x": rng.uniform(0, W),
            "y": rng.uniform(0, H),
            "r": rng.uniform(2.5, 10.5),
            "vy": rng.uniform(62, 180),
            "sway_a": rng.uniform(14, 48),
            "sway_f": rng.uniform(0.7, 1.9),
            "phase": rng.uniform(0, 2 * math.pi),
            "alpha": rng.randint(115, 240),
        }
        for _ in range(count)
    ]


def _make_bokeh(count: int = 16, seed: int = 33) -> list[dict]:
    rng = random.Random(seed)
    palette = [(255, 215, 110), (255, 128, 92), (255, 240, 195), (150, 232, 170)]
    return [
        {
            "x": rng.uniform(40, W - 40),
            "y": rng.uniform(120, H - 120),
            "r": rng.uniform(26, 78),
            "vy": rng.uniform(-26, -8),
            "col": palette[i % len(palette)],
            "alpha": rng.randint(24, 52),
            "phase": rng.uniform(0, 2 * math.pi),
        }
        for i in range(count)
    ]


def _make_sparkles(count: int = 22, seed: int = 77) -> list[dict]:
    rng = random.Random(seed)
    return [
        {
            "x": rng.uniform(SAFE_LEFT + 10, SAFE_RIGHT - 10),
            "y": rng.uniform(SAFE_TOP + 20, SAFE_BOTTOM - 20),
            "size": rng.uniform(10, 26),
            "speed": rng.uniform(2.0, 4.2),
            "phase": rng.uniform(0, 2 * math.pi),
        }
        for _ in range(count)
    ]


def _draw_bokeh(ov: Image.Image, orbs: list[dict], t: float) -> None:
    d = ImageDraw.Draw(ov)
    for b in orbs:
        y = (b["y"] + b["vy"] * t) % (H + 140) - 70
        x = b["x"] + math.sin(t * 0.6 + b["phase"]) * 22
        r = b["r"] * (0.9 + 0.14 * math.sin(t * 1.4 + b["phase"]))
        a = int(b["alpha"] * (0.65 + 0.35 * math.sin(t * 1.8 + b["phase"])))
        d.ellipse((x - r, y - r, x + r, y + r), fill=b["col"] + (a,))


def _draw_snow(ov: Image.Image, particles: list[dict], t: float) -> None:
    d = ImageDraw.Draw(ov)
    for p in particles:
        y = (p["y"] + p["vy"] * t) % (H + 30) - 15
        x = (p["x"] + math.sin(t * p["sway_f"] + p["phase"]) * p["sway_a"]) % W
        r = p["r"]
        a = p["alpha"]
        d.ellipse((x - r * 1.7, y - r * 1.7, x + r * 1.7, y + r * 1.7), fill=(255, 252, 245, a // 4))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))


def _draw_fairy_garland(ov: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(ov)
    y_base = 228
    pts = [(int(26 + i * ((W - 52) / 16)), int(y_base + 26 * math.sin((i / 16) * math.pi * 2))) for i in range(17)]
    d.line(pts, fill=(242, 196, 86, 145), width=3)
    cols = [(255, 215, 92), (255, 86, 86), (118, 236, 158), (255, 244, 212)]
    for i, (px, py) in enumerate(pts):
        tw = 0.50 + 0.50 * math.sin(t * 4.5 + i * 0.9)
        gr = int(16 + 12 * tw)
        d.ellipse((px - gr, py - gr, px + gr, py + gr), fill=cols[i % 4] + (int(95 * tw),))
        d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=(255, 255, 255, int(235 * tw)))


def _draw_sparkles(ov: Image.Image, sparkles: list[dict], t: float) -> None:
    d = ImageDraw.Draw(ov)
    for sp in sparkles:
        tw = max(0.0, math.sin(t * sp["speed"] + sp["phase"]))
        if tw < 0.14:
            continue
        x, y, s, a = sp["x"], sp["y"], sp["size"] * tw, int(235 * tw)
        d.polygon(
            [(x, y - s), (x + s * 0.24, y - s * 0.24), (x + s, y), (x + s * 0.24, y + s * 0.24),
             (x, y + s), (x - s * 0.24, y + s * 0.24), (x - s, y), (x - s * 0.24, y - s * 0.24)],
            fill=GOLD_BRIGHT + (a,),
        )


def _prepare_logo(max_size: int = 86) -> Image.Image | None:
    if not os.path.exists(BRAND_LOGO):
        return None
    logo = Image.open(BRAND_LOGO).convert("RGBA")
    bbox = logo.getbbox()
    if bbox:
        logo = logo.crop(bbox)
    logo.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    return logo


def _prepare_portrait_frame(img_path: str, w: int, h: int, zoom: float = 1.0) -> Image.Image:
    """Rounded champagne-gold framed portrait with live Ken Burns zoom & top-biased face/hat framing."""
    pad = 22
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(canvas).rounded_rectangle((pad, pad + 8, pad + w, pad + h + 8), radius=38, fill=(0, 0, 0, 115))
    canvas = canvas.filter(ImageFilter.GaussianBlur(13))

    src = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
    iw, ih = src.size
    tr, ir = w / h, iw / ih
    nw, nh = (int(ih * tr), ih) if ir > tr else (iw, int(iw / tr))
    zw, zh = max(10, int(nw / zoom)), max(10, int(nh / zoom))
    left = (iw - zw) // 2
    top = max(0, min(ih - zh, int((ih - zh) * 0.16)))
    crop = src.crop((left, top, left + zw, top + zh)).resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w, h), radius=36, fill=255)
    canvas.paste(crop, (pad, pad), mask)
    ImageDraw.Draw(canvas).rounded_rectangle((pad, pad, pad + w, pad + h), radius=36, outline=GOLD + (240,), width=5)
    return canvas


def _draw_subtle_brand_bar(ov: Image.Image, logo: Image.Image | None, badge: str) -> None:
    """Airy, minimal top brand tag + festive badge strictly inside safe zone."""
    d = ImageDraw.Draw(ov)
    y = SAFE_TOP
    d.rounded_rectangle((SAFE_LEFT, y, SAFE_LEFT + 306, y + 74), radius=37, fill=(14, 18, 16, 155), outline=GOLD + (175,), width=2)
    if logo:
        ov.alpha_composite(logo, (SAFE_LEFT + 12, y + (74 - logo.height) // 2))
    _draw_mixed(d, SAFE_LEFT + 82, y + 20, "Yummy Mithila", 26, CREAM, latin_font="FredokaOne-Regular.ttf", shadow=True)

    bsz = _fit_size(d, badge, 260, 20, 15)
    bw = int(_measure_mixed(d, badge, bsz)) + 40
    bx = SAFE_RIGHT - bw
    d.rounded_rectangle((bx, y + 11, SAFE_RIGHT, y + 63), radius=26, fill=CRIMSON + (210,), outline=GOLD_BRIGHT + (200,), width=2)
    _draw_mixed(d, bx + bw / 2, y + 23, badge, bsz, GOLD_BRIGHT, anchor_center=True)


def _draw_scrim(base: Image.Image, top_a: int = 105, bottom_a: int = 155) -> Image.Image:
    grad = Image.new("RGBA", (1, H), (0, 0, 0, 0))
    gp = grad.load()
    for y in range(H):
        if y < 480:
            a = int(top_a * (1.0 - y / 480))
        elif y > 1050:
            a = int(bottom_a * min(1.0, (y - 1050) / 560))
        else:
            a = 20
        gp[0, y] = (12, 10, 12, a)
    return Image.alpha_composite(base, grad.resize((W, H), Image.Resampling.BILINEAR))


def _draw_glass_lower_third(ov: Image.Image, title: str, sub: str, p_in: float, t: float, y_base: int = 1140) -> None:
    """Airy frosted glass caption (NO big opaque black ad rectangle!)."""
    d = ImageDraw.Draw(ov)
    dy = int((1 - p_in) * 38)
    lines = title.split("\n")
    ty = y_base + dy
    # Subtle soft radial/pill glow behind text for crisp legibility over bright video
    h_box = 100 + len(lines) * 68
    d.rounded_rectangle((SAFE_LEFT + 12, ty - 22, SAFE_RIGHT - 12, ty + h_box), radius=34, fill=(14, 12, 14, int(135 * p_in)), outline=GOLD + (int(110 * p_in),), width=2)
    for line in lines:
        tsz = _fit_size(d, line, SAFE_W - 76, 62, 36, latin_font="FredokaOne-Regular.ttf")
        _draw_mixed(d, SAFE_CX, ty, line, tsz, GOLD_BRIGHT + (int(255 * p_in),), latin_font="FredokaOne-Regular.ttf", anchor_center=True, shadow=True)
        ty += int(tsz * 1.18)
    # Delicate gold underline accent
    lw = int(110 * p_in)
    if lw > 8:
        d.line([(SAFE_CX - lw, ty + 10), (SAFE_CX + lw, ty + 10)], fill=GOLD + (int(200 * p_in),), width=3)
    ssz = _fit_size(d, sub, SAFE_W - 76, 28, 20)
    _draw_mixed(d, SAFE_CX, ty + 28, sub, ssz, CREAM + (int(245 * p_in),), anchor_center=True, shadow=True)


def _draw_wreath_finale(ov: Image.Image, logo: Image.Image | None, t: float, p_in: float) -> None:
    """Warm, heartfelt Yummy Mithila holiday wreath sign-off (no sales URL!)."""
    d = ImageDraw.Draw(ov)
    cy = int(760 + (1 - p_in) * 44)
    r_outer = 235 + int(8 * math.sin(t * 2.4))
    # Soft glowing holiday halo + delicate golden rings
    d.ellipse((SAFE_CX - r_outer - 28, cy - r_outer - 28, SAFE_CX + r_outer + 28, cy + r_outer + 28), fill=CRIMSON + (45,))
    d.ellipse((SAFE_CX - r_outer, cy - r_outer, SAFE_CX + r_outer, cy + r_outer), fill=(12, 38, 26, int(218 * p_in)), outline=GOLD_BRIGHT + (int(240 * p_in),), width=5)
    d.ellipse((SAFE_CX - r_outer + 18, cy - r_outer + 18, SAFE_CX + r_outer - 18, cy + r_outer - 18), outline=GOLD + (int(120 * p_in),), width=2)
    # Festive orbiting dots (like tiny holly berries/golden lights)
    for k in range(16):
        ang = t * 0.45 + k * (2 * math.pi / 16)
        px = SAFE_CX + math.cos(ang) * (r_outer + 1)
        py = cy + math.sin(ang) * (r_outer + 1)
        col = CRIMSON if k % 2 == 0 else GOLD_BRIGHT
        d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=col + (int(235 * p_in),))

    if logo:
        ov.alpha_composite(logo, (SAFE_CX - logo.width // 2, cy - 135))
    _draw_mixed(d, SAFE_CX, cy + 4, "Yummy Mithila", 48, GOLD_BRIGHT, latin_font="FredokaOne-Regular.ttf", anchor_center=True, shadow=True)
    _draw_mixed(d, SAFE_CX, cy + 72, "With love & warmth", 25, CREAM, anchor_center=True)
    _draw_mixed(d, SAFE_CX, cy + 114, "Merry Christmas!", 28, GOLD, latin_font="FredokaOne-Regular.ttf", anchor_center=True)


def _mix_audio_and_encode(frames_dir: str, jingle_wav: str, vo_wav: str | None, duration_sec: float, out_mp4: str) -> None:
    fade_out_st = max(0.5, duration_sec - 1.1)
    if vo_wav and os.path.exists(vo_wav):
        fc = (
            f"[1:a]volume=0.34,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_st:.2f}:d=1.1[mus];"
            f"[2:a]volume=1.10,highpass=f=70[vo];"
            f"[mus][vo]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-15:TP=-1.5:LRA=11[aout]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(frames_dir, "frame_%04d.jpg"),
            "-stream_loop", "-1", "-i", jingle_wav,
            "-i", vo_wav,
            "-filter_complex", fc,
            "-map", "0:v", "-map", "[aout]",
            "-t", f"{duration_sec:.2f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            out_mp4,
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(frames_dir, "frame_%04d.jpg"),
            "-stream_loop", "-1", "-i", jingle_wav,
            "-af", f"volume=0.72,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_st:.2f}:d=1.1",
            "-t", f"{duration_sec:.2f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            out_mp4,
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


# ---------------------------------------------------------------------------
# 5. Cinematic 3-Beat Story Renderer
# ---------------------------------------------------------------------------

def _render_christmas_cover(
    hero_path: str,
    badge: str,
    title: str,
    sub: str,
    out_path: str,
    logo_sm: Image.Image | None,
) -> None:
    """High-CTR full-bleed Christmas cover with the Santa-dressed model BIG, bright, and unobstructed."""
    src = ImageOps.exif_transpose(Image.open(hero_path)).convert("RGB")
    iw, ih = src.size
    tr, ir = W / H, iw / ih
    nw, nh = (int(ih * tr), ih) if ir > tr else (iw, int(iw / tr))
    zoom = 1.06
    zw, zh = max(10, int(nw / zoom)), max(10, int(nh / zoom))
    left = (iw - zw) // 2
    top = max(0, min(ih - zh, int((ih - zh) * 0.14)))
    base = src.crop((left, top, left + zw, top + zh)).resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")

    # Keep face, Santa hat, smile & jar bright and completely unobstructed; shade lower third only
    grad = Image.new("RGBA", (1, H), (0, 0, 0, 0))
    gp = grad.load()
    stops = [(0.0, 26), (0.40, 10), (0.52, 85), (0.66, 198), (0.84, 232), (1.0, 244)]
    for y in range(H):
        yf = y / max(1, H - 1)
        alpha = stops[-1][1]
        for i in range(len(stops) - 1):
            y0, a0 = stops[i]
            y1, a1 = stops[i + 1]
            if y0 <= yf <= y1:
                frac = (yf - y0) / max(1e-6, y1 - y0)
                alpha = int(a0 + (a1 - a0) * frac)
                break
        gp[0, y] = (14, 10, 12, alpha)
    canvas = Image.alpha_composite(base, grad.resize((W, H), Image.Resampling.BILINEAR))
    d = ImageDraw.Draw(canvas)

    bsz = _fit_size(d, badge, 420, 24, 18)
    bw = int(_measure_mixed(d, badge, bsz)) + 44
    bx = (W - bw) // 2
    by = 928
    d.rounded_rectangle((bx, by, bx + bw, by + 50), radius=25, fill=CRIMSON + (235,), outline=GOLD_BRIGHT + (220,), width=2)
    _draw_mixed(d, W / 2, by + 11, badge, bsz, GOLD_BRIGHT, anchor_center=True)

    ty = 1004
    for line in title.split("\n"):
        tsz = _fit_size(d, line, 900, 82, 48, latin_font="FredokaOne-Regular.ttf")
        _draw_mixed(d, W / 2, ty, line, tsz, GOLD_BRIGHT, latin_font="FredokaOne-Regular.ttf", anchor_center=True, shadow=True)
        ty += int(tsz * 1.15)

    ssz = _fit_size(d, sub, 820, 30, 22)
    _draw_mixed(d, W / 2, ty + 16, sub, ssz, CREAM, anchor_center=True, shadow=True)

    if logo_sm:
        lx = (W - logo_sm.width) // 2 - 118
        ly = 1300
        d.ellipse((lx - 4, ly - 4, lx + logo_sm.width + 4, ly + logo_sm.height + 4), fill=CREAM + (245,))
        canvas.alpha_composite(logo_sm, (lx, ly))
        _draw_mixed(d, lx + logo_sm.width + 16, ly + 12, "@yummymithila", 28, CREAM, shadow=True)
    else:
        _draw_mixed(d, W / 2, 1308, "@yummymithila", 28, CREAM, anchor_center=True, shadow=True)

    canvas.convert("RGB").save(out_path, "JPEG", quality=93)


def render_christmas_story(slot_key: str) -> dict:
    cfg = SLOTS[slot_key]
    os.makedirs(PUBLISHED_DIR, exist_ok=True)
    out_mp4 = os.path.join(PUBLISHED_DIR, cfg["out_mp4"])
    out_cover = os.path.join(PUBLISHED_DIR, cfg["out_cover"])
    logo_sm = _prepare_logo(54)
    logo_lg = _prepare_logo(122)
    hero_path = os.path.join(PACKAGING_DIR, cfg["hero_img"])
    snow = _make_snow(64, seed=24 if slot_key == "story_eve" else 25)
    bokeh = _make_bokeh(16, seed=42 if slot_key == "story_eve" else 52)
    sparkles = _make_sparkles(24, seed=101 if slot_key == "story_eve" else 202)
    beats = cfg["beats"]

    with tempfile.TemporaryDirectory() as tmp:
        vo_wav, vo_provider = None, "jingle-only"
        try:
            vo_data = generate_scene_voiceovers(
                scenes=[{"voiceover_hi": ln, "subtitle_en": ln} for ln in cfg["vo_lines"]],
                work_dir=os.path.join(tmp, "vo"),
                voice=cfg["edge_voice"],
                gemini_voice=cfg["gemini_voice"],
                style_note=cfg["style_note"],
                speed_factor=1.0,
                tail_sec=0.85,
            )
            vo_wav = vo_data["voiceover_path"]
            duration_sec = max(13.5, min(20.0, vo_data["total_duration"]))
            vo_provider = vo_data.get("provider", "unknown")
        except Exception as e:
            print(f"[christmas] Story VO fallback to festive jingle only: {e}")
            duration_sec = 15.0

        jingle_wav = synthesize_christmas_jingle(
            os.path.join(tmp, "jingle.wav"), melody=cfg["melody"], duration_sec=duration_sec + 1.0
        )

        # Fetch 2 royalty-free Christmas video B-roll clips
        used_ids: set[str] = set()
        stock_ids: list[str] = []
        total_frames = int(duration_sec * FPS)
        broll_clips = []
        for idx, q in enumerate(cfg["stock_queries"]):
            m = fetch_scene_media(
                query=q,
                video_out=os.path.join(tmp, f"broll_{idx}.mp4"),
                photo_out=os.path.join(tmp, f"broll_{idx}.jpg"),
                used_urls=used_ids,
                prefer_video=True,
                allow_wikimedia=True,
            )
            if m.get("source_id"):
                stock_ids.append(m["source_id"])
            broll_clips.append(_extract_broll_frames(m, total_frames, os.path.join(tmp, f"bf_{idx}")))

        frames_dir = os.path.join(tmp, "frames")
        os.makedirs(frames_dir, exist_ok=True)
        b1_end = int(total_frames * 0.34)
        b2_end = int(total_frames * 0.74)
        fade_f = int(FPS * 0.55)

        for fi in range(total_frames):
            t = fi / FPS
            # Smooth cross-dissolve between B-roll clip 0 and clip 1 around midpoint
            mid = total_frames // 2
            im0 = Image.open(broll_clips[0][fi]).convert("RGBA")
            if fi < mid - fade_f // 2:
                base = im0
            elif fi > mid + fade_f // 2:
                base = Image.open(broll_clips[1][fi]).convert("RGBA")
            else:
                alpha = (fi - (mid - fade_f // 2)) / max(1, fade_f)
                im1 = Image.open(broll_clips[1][fi]).convert("RGBA")
                base = Image.blend(im0, im1, alpha)

            base = _draw_scrim(base, top_a=110, bottom_a=165)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            _draw_bokeh(ov, bokeh, t)
            _draw_fairy_garland(ov, t)
            _draw_snow(ov, snow, t)
            _draw_sparkles(ov, sparkles, t)
            _draw_subtle_brand_bar(ov, logo_sm, cfg["badge"])

            if fi < b1_end:
                # BEAT 1: Full-screen Christmas magic — breathing title right in the open sky!
                p = _ease_out(fi / max(1, int(FPS * 0.85)))
                _draw_glass_lower_third(ov, beats[0]["title"], beats[0]["sub"], p, t, y_base=690)
            elif fi < b2_end:
                # BEAT 2: Animated golden-halo reveal of the Santa-dressed Yummy Mithila model!
                lf = fi - b1_end
                span = max(1, b2_end - b1_end)
                p = _ease_out(lf / max(1, int(FPS * 0.70)))
                zoom = 1.0 + 0.11 * (lf / span)
                bob = math.sin(t * 2.2) * 9
                card = _prepare_portrait_frame(hero_path, 520, 590, zoom=zoom)
                cx_pos = SAFE_CX - card.width // 2
                cy_pos = int(410 + (1 - p) * 52 + bob)
                hd = ImageDraw.Draw(ov)
                hr = 268 + int(14 * math.sin(t * 2.8))
                hd.ellipse((SAFE_CX - hr, cy_pos + card.height // 2 - hr, SAFE_CX + hr, cy_pos + card.height // 2 + hr), fill=GOLD + (34,), outline=GOLD_BRIGHT + (115,), width=3)
                ov.alpha_composite(card, (cx_pos, cy_pos))
                _draw_glass_lower_third(ov, beats[1]["title"], beats[1]["sub"], p, t, y_base=1105)
            else:
                # BEAT 3: Warm holiday wreath sign-off
                lf = fi - b2_end
                p = _ease_out(lf / max(1, int(FPS * 0.75)))
                _draw_wreath_finale(ov, logo_lg, t, p)
                _draw_glass_lower_third(ov, beats[2]["title"], beats[2]["sub"], p, t, y_base=1145)

            frame_rgb = Image.alpha_composite(base, ov).convert("RGB")
            frame_rgb.save(os.path.join(frames_dir, f"frame_{fi:04d}.jpg"), "JPEG", quality=90)

        _render_christmas_cover(
            hero_path=hero_path,
            badge=cfg["badge"],
            title=beats[0]["title"],
            sub=beats[2]["sub"],
            out_path=out_cover,
            logo_sm=logo_sm,
        )
        _mix_audio_and_encode(frames_dir, jingle_wav, vo_wav, duration_sec, out_mp4)

    caption = cfg["caption"]
    if any(str(s).startswith("coverr-vid:") for s in stock_ids):
        caption = f"{caption}\n\nVideos by Coverr (coverr.co)"
    return {
        "slot": slot_key,
        "mode": "story",
        "headline": cfg["title"],
        "media_rel_path": os.path.relpath(out_mp4, ROOT).replace("\\", "/"),
        "cover_rel_path": os.path.relpath(out_cover, ROOT).replace("\\", "/"),
        "caption": caption,
        "duration": round(duration_sec, 1),
        "vo_provider": vo_provider,
        "stock_ids": stock_ids,
        "date": cfg["target_date"],
    }


# ---------------------------------------------------------------------------
# 6. Cinematic 4-Scene Christmas Reel Renderer
# ---------------------------------------------------------------------------

def render_christmas_reel() -> dict:
    cfg = SLOTS["reel_christmas"]
    os.makedirs(PUBLISHED_DIR, exist_ok=True)
    out_mp4 = os.path.join(PUBLISHED_DIR, cfg["out_mp4"])
    out_cover = os.path.join(PUBLISHED_DIR, cfg["out_cover"])
    logo_sm = _prepare_logo(54)
    logo_lg = _prepare_logo(122)
    snow = _make_snow(70, seed=2026)
    bokeh = _make_bokeh(18, seed=88)
    sparkles = _make_sparkles(26, seed=99)
    scenes = cfg["scenes"]

    with tempfile.TemporaryDirectory() as tmp:
        vo_wav, vo_provider = None, "jingle-only"
        try:
            vo_data = generate_scene_voiceovers(
                scenes=[{"voiceover_hi": sc["vo"], "subtitle_en": sc["vo"]} for sc in scenes],
                work_dir=os.path.join(tmp, "vo"),
                voice=cfg["edge_voice"],
                gemini_voice=cfg["gemini_voice"],
                style_note=cfg["style_note"],
                speed_factor=1.0,
                tail_sec=0.85,
            )
            vo_wav = vo_data["voiceover_path"]
            scene_wins = vo_data["scenes"]
            duration_sec = vo_data["total_duration"]
            vo_provider = vo_data.get("provider", "unknown")
        except Exception as e:
            print(f"[christmas] Reel VO fallback to festive jingle only: {e}")
            scene_wins = [
                {"duration": 4.8},
                {"duration": 5.2},
                {"duration": 5.4},
                {"duration": 5.6},
            ]
            duration_sec = 21.0

        jingle_wav = synthesize_christmas_jingle(
            os.path.join(tmp, "jingle.wav"), melody=cfg["melody"], duration_sec=duration_sec + 1.0
        )

        used_ids: set[str] = set()
        stock_ids: list[str] = []
        frames_dir = os.path.join(tmp, "frames")
        os.makedirs(frames_dir, exist_ok=True)
        global_fi = 0

        for si, (sc, win) in enumerate(zip(scenes, scene_wins)):
            n_frames = max(30, int(round(win["duration"] * FPS)))
            m = fetch_scene_media(
                query=sc["query"],
                video_out=os.path.join(tmp, f"rb_{si}.mp4"),
                photo_out=os.path.join(tmp, f"rb_{si}.jpg"),
                used_urls=used_ids,
                prefer_video=True,
                allow_wikimedia=True,
            )
            if m.get("source_id"):
                stock_ids.append(m["source_id"])
            sc_frames = _extract_broll_frames(m, n_frames, os.path.join(tmp, f"sf_{si}"))

            for lf in range(n_frames):
                lt = lf / FPS
                gt = global_fi / FPS
                p = _ease_out(lt / 0.65)
                base = _draw_scrim(Image.open(sc_frames[lf]).convert("RGBA"), top_a=110, bottom_a=165)

                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                _draw_bokeh(ov, bokeh, gt)
                _draw_fairy_garland(ov, gt)
                _draw_snow(ov, snow, gt)
                _draw_sparkles(ov, sparkles, gt)
                _draw_subtle_brand_bar(ov, logo_sm, sc["badge"])

                mode = sc["mode"]
                if mode == "full_broll":
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, gt, y_base=690)
                elif mode == "santa_2":
                    zoom = 1.0 + 0.10 * (lf / max(1, n_frames))
                    card_s2 = _prepare_portrait_frame(os.path.join(PACKAGING_DIR, cfg["hero_img_santa_2"]), 505, 575, zoom=zoom)
                    bob_s = math.sin(gt * 2.1) * 9
                    sy_pos = int(405 + (1 - p) * 52 + bob_s)
                    hd = ImageDraw.Draw(ov)
                    hr = 262 + int(12 * math.sin(gt * 2.8))
                    hd.ellipse((SAFE_CX - hr, sy_pos + card_s2.height // 2 - hr, SAFE_CX + hr, sy_pos + card_s2.height // 2 + hr), fill=GOLD + (32,), outline=GOLD_BRIGHT + (110,), width=3)
                    ov.alpha_composite(card_s2, (SAFE_CX - card_s2.width // 2, sy_pos))
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, gt, y_base=1105)
                elif mode == "dual_showcase":
                    zoom = 1.0 + 0.08 * (lf / max(1, n_frames))
                    c1 = _prepare_portrait_frame(os.path.join(PACKAGING_DIR, cfg["hero_img"]), 375, 445, zoom=zoom)
                    c2 = _prepare_portrait_frame(os.path.join(PACKAGING_DIR, cfg["hero_img_2"]), 355, 445, zoom=zoom)
                    y_off = int((1 - p) * 52)
                    ov.alpha_composite(c1, (SAFE_LEFT - 8, int(430 + math.sin(gt * 2.2) * 8 + y_off)))
                    ov.alpha_composite(c2, (SAFE_RIGHT - c2.width + 8, int(475 + math.sin(gt * 2.2 + 1.1) * 8 + y_off)))
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, gt, y_base=1105)
                else:
                    _draw_wreath_finale(ov, logo_lg, gt, p)
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, gt, y_base=1145)

                frame_rgb = Image.alpha_composite(base, ov).convert("RGB")
                frame_rgb.save(os.path.join(frames_dir, f"frame_{global_fi:04d}.jpg"), "JPEG", quality=90)
                global_fi += 1

        _render_christmas_cover(
            hero_path=os.path.join(PACKAGING_DIR, cfg["hero_img"]),
            badge=cfg["badge"],
            title="Merry Christmas!",
            sub="With love, Team Yummy Mithila",
            out_path=out_cover,
            logo_sm=logo_sm,
        )
        total_dur = global_fi / FPS
        _mix_audio_and_encode(frames_dir, jingle_wav, vo_wav, total_dur, out_mp4)

    caption = cfg["caption"]
    if any(str(s).startswith("coverr-vid:") for s in stock_ids):
        caption = f"{caption}\n\nVideos by Coverr (coverr.co)"
    return {
        "slot": "reel_christmas",
        "mode": "post",
        "headline": cfg["title"],
        "media_rel_path": os.path.relpath(out_mp4, ROOT).replace("\\", "/"),
        "cover_rel_path": os.path.relpath(out_cover, ROOT).replace("\\", "/"),
        "caption": caption,
        "duration": round(total_dur, 1),
        "vo_provider": vo_provider,
        "stock_ids": stock_ids,
        "date": cfg["target_date"],
    }


def is_slot_already_published(slot_key: str) -> bool:
    if not os.path.exists(HISTORY_PATH):
        return False
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            hist = json.load(f)
    except Exception:
        return False
    marker = f"Christmas Special ({slot_key})"
    for bucket in ("posts", "stories"):
        for item in hist.get(bucket, []):
            if item.get("theme") == marker and item.get("date") in ("2026-12-24", "2026-12-25"):
                return True
    return False


def resolve_slot(arg: str) -> str:
    if arg and arg != "auto":
        return arg
    now = datetime.datetime.now(IST)
    d = now.strftime("%Y-%m-%d")
    if d == "2026-12-24":
        return "story_eve"
    if d == "2026-12-25":
        return "reel_christmas" if now.hour < 10 else "story_day"
    raise RuntimeError(f"Auto slot is only scheduled for 2026-12-24 and 2026-12-25 (got {d}). Pass --slot explicitly.")


def wait_until_slot(slot_key: str, lead_seconds: int = 45) -> None:
    cfg = SLOTS[slot_key]
    now = datetime.datetime.now(IST)
    hh, mm = [int(x) for x in cfg["target_ist"].split(":")]
    target_dt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if now.strftime("%Y-%m-%d") != cfg["target_date"]:
        print(f"[christmas] Current date {now.strftime('%Y-%m-%d')} != {cfg['target_date']}; publishing immediately.")
        return
    release_dt = target_dt - datetime.timedelta(seconds=lead_seconds)
    wait_s = (release_dt - now).total_seconds()
    if wait_s <= 0 or wait_s > 5400:
        print(f"[christmas] Publishing right away (wait_s={wait_s:.0f}).")
        return
    m, s = divmod(int(wait_s), 60)
    print(f"[christmas] Holding {m}m {s}s until {release_dt.strftime('%H:%M:%S IST')} (target {cfg['target_ist']} IST)...")
    time.sleep(wait_s)


def publish_slot(slot_key: str) -> None:
    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)
    if meta.get("slot") != slot_key:
        raise RuntimeError(f"Pending meta slot mismatch: expected {slot_key}, got {meta.get('slot')}")
    repo = os.environ["GITHUB_REPOSITORY"].strip()
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip()
    ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    media_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{meta['media_rel_path']}?v={ts}"
    cover_url = None
    if meta["mode"] == "post" and meta.get("cover_rel_path"):
        cover_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{meta['cover_rel_path']}?v={ts}"

    ig_media_id = publish_to_instagram(
        media_url=media_url,
        mode=meta["mode"],
        is_video=True,
        caption=meta.get("caption", ""),
        cover_url=cover_url,
    )
    if meta["mode"] == "post" and ig_media_id:
        post_first_comment(ig_media_id, "Merry Christmas to you and your family! 🎄✨ Drop a 🎅 if you're celebrating today!")

    os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
    hist = {"posts": [], "stories": [], "used_stock_urls": []}
    if os.path.exists(HISTORY_PATH):
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            hist = json.load(f)
    bucket = "posts" if meta["mode"] == "post" else "stories"
    hist.setdefault(bucket, []).append({
        "date": meta["date"],
        "theme": f"Christmas Special ({slot_key})",
        "headline": meta["headline"],
        "ig_media_id": ig_media_id,
        "vo_provider": meta.get("vo_provider"),
    })
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2, ensure_ascii=False)
    print(f"[christmas] Published {slot_key} -> IG Media ID: {ig_media_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Yummy Mithila Christmas Campaign (Cinematic Edition)")
    parser.add_argument("--slot", choices=["auto", "story_eve", "reel_christmas", "story_day"], default="auto")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--wait-only", action="store_true")
    parser.add_argument("--publish-only", action="store_true")
    parser.add_argument("--no-wait", action="store_true")
    args = parser.parse_args()

    try:
        slot_key = resolve_slot(args.slot)
    except RuntimeError as e:
        if args.check_only:
            print(f"[christmas] {e}")
            raise SystemExit(1)
        raise

    if args.check_only:
        if not args.force and is_slot_already_published(slot_key):
            print(f"[christmas] Slot {slot_key} already published; skipping so it never repeats.")
            raise SystemExit(1)
        print(f"[christmas] Slot {slot_key} ready to run.")
        return

    if args.wait_only:
        if not args.no_wait:
            wait_until_slot(slot_key)
        return
    if args.publish_only:
        publish_slot(slot_key)
        return

    meta = render_christmas_reel() if slot_key == "reel_christmas" else render_christmas_story(slot_key)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(f"[christmas] Prepared {slot_key}: {meta['media_rel_path']} ({meta['duration']}s | VO: {meta['vo_provider']} | stock: {len(meta['stock_ids'])})")


if __name__ == "__main__":
    main()
