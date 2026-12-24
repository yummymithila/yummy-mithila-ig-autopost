"""
Yummy Mithila Christmas Campaign Generator & Publisher (2026-12-24 & 2026-12-25).
Creates 3 distinct 1080x1920 30fps animated festive videos using:
  - Royalty-free video B-roll (Coverr -> Pexels -> Pixabay -> Unsplash -> Wikimedia)
  - Synthesized 100% royalty-free Christmas jingle chimes (Jingle Bells & We Wish You a Merry Christmas)
  - Multi-layer festive animations: parallax snow, twinkling fairy garland, golden sparkles,
    floating product showcase, crimson-gold shimmer ribbons
  - Mixed-script Hindi/Latin typography (zero tofu boxes) strictly inside IG safe zones
  - Locked Gemini TTS voices (Puck 1.0x for Stories, Aoede 1.0x for Reel)
  - Zero '100% homemade' claims (uses Small-Batch, Olive-Oil Roasted, Zero Preservatives)

Slots:
  - story_eve      : Thu 2026-12-24 13:00 IST (Christmas Eve Story, Puck VO)
  - reel_christmas : Fri 2026-12-25 09:00 IST (Christmas Wishes Brand Reel, Aoede VO)
  - story_day      : Fri 2026-12-25 11:00 IST (Merry Christmas Story, Puck VO; replaces regular 11 AM story)
"""
import argparse
import datetime
import json
import math
import os
import random
import re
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

# Festive Luxury Palette (Crimson, Emerald, Champagne Gold, Warm Cream)
CRIMSON = (158, 24, 34)
CRIMSON_DARK = (92, 12, 20)
EMERALD = (18, 68, 44)
EMERALD_DARK = (10, 40, 26)
GOLD = (242, 194, 78)
GOLD_BRIGHT = (255, 228, 138)
CREAM = (255, 249, 236)
WHITE = (255, 255, 255)
INK = (26, 18, 14)

SLOTS = {
    "story_eve": {
        "mode": "story",
        "target_date": "2026-12-24",
        "target_ist": "13:00",
        "title": "Christmas Eve Glow",
        "badge": "CHRISTMAS EVE",
        "melody": "jingle_bells",
        "gemini_voice": "Puck",
        "edge_voice": "hi-IN-MadhurNeural",
        "style_note": "warm, joyful, festive Indian male host welcoming Christmas Eve, natural conversational pace",
        "hero_img": "christmas_santa_01.jpg",
        "out_mp4": "christmas_story_eve.mp4",
        "out_cover": "christmas_story_eve.jpg",
        "stock_queries": [
            "christmas tree lights glowing night",
            "christmas ornaments bells decoration",
        ],
        "headline": "Christmas Eve Crunch",
        "subline": "Tree lit, jingles on, guilt-free bowl ready",
        "cta_title": "Snack Light Tonight",
        "cta_sub": "Flipkart  •  www.yummymithila.com",
        "vo_lines": [
            "क्रिसमस ईव की ढेर सारी शुभकामनाएं! ट्री सज गया, लाइट्स चमक रहीं, और जिंगल्स बज रहे हैं।",
            "आज की कोज़ी शाम के साथ भारी तले स्नैक्स छोड़िए, और यमी मिथिला का रोस्टेड मखाना ट्राय कीजिए।",
            "छोटा बैच, ऑलिव ऑयल रोस्टेड, और ज़ीरो प्रिजर्वेटिव्स। क्रिसमस की हर महफिल के लिए परफेक्ट क्रंच।",
            "फ्लिपकार्ट या यमी मिथिला डॉट कॉम से आज ही ऑर्डर करें। मैरी क्रिसमस ईव!",
        ],
        "caption": "Christmas Eve glow + guilt-free crunch with Yummy Mithila Roasted Makhana! Order on Flipkart & www.yummymithila.com #MerryChristmas #ChristmasEve #YummyMithila",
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
        "headline": "Merry Christmas!",
        "subline": "May your home glow with warmth, laughter & magic",
        "cta_title": "With Love & Warmth",
        "cta_sub": "From the Yummy Mithila Family",
        "story_beats": [
            ("Merry Christmas!", "Warm lights, big smiles & cozy mornings"),
            ("Spread The Joy", "Laugh loud, hug tight & make memories"),
            ("With Love", "From the Yummy Mithila Family"),
        ],
        "vo_lines": [
            "मैरी क्रिसमस यारों! आज की सुबह हो प्यारी मुस्कान, चमकती लाइट्स और अपनों के साथ।",
            "सांता चुपके से आए या न आए, आपके घर में ढेर सारी हँसी और मीठी यादें ज़रूर हों।",
            "हैप्पी क्रिसमस और हैप्पी हॉलिडेज़! यमी मिथिला परिवार की तरफ़ से ढेर सारा प्यार।",
        ],
        "caption": "Merry Christmas from our family to yours! Wishing you warmth, laughter, and cozy moments all season long. #MerryChristmas #SeasonGreetings #YummyMithila",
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
        "style_note": "warm, joyful, sparkling Indian female brand host wishing Merry Christmas, graceful festive pace",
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
                "sub": "Here's to the people who make every day bright",
                "vo": "मैरी क्रिसमस! आज का दिन है रोशनी, हँसी और उन लोगों के नाम, जो हर दिन को खास बनाते हैं।",
            },
            {
                "query": "santa claus christmas gift box",
                "badge": "SEASON OF JOY",
                "title": "Unwrap Smiles\nWith Your Loved Ones",
                "sub": "Peace, happiness & cozy winter cheer",
                "vo": "सांता की तरह हम भी बस यही दुआ करते हैं कि आपके घर में हमेशा खुशियां और मुस्कुराहटें भरी रहें।",
            },
            {
                "query": "christmas dinner table celebration lights",
                "badge": "FESTIVE MOMENTS",
                "title": "Wishing You Magic\nIn Every Bite & Laugh",
                "sub": "Warm holiday cheer from Yummy Mithila",
                "vo": "हर छोटी खुशी, हर गपशप और हर क्रिसमस शाम और भी प्यारी बने, बस यही है हमारी दुआ।",
            },
            {
                "query": "christmas sparklers celebration",
                "badge": "MERRY CHRISTMAS",
                "title": "Merry Christmas\n& Happy Holidays!",
                "sub": "With love, Team Yummy Mithila",
                "vo": "यमी मिथिला परिवार की तरफ़ से आपको और आपके परिवार को मैरी क्रिसमस! आज का दिन जी भर के मनाएं।",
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
# 1. Pure-Python Royalty-Free Christmas Jingle Synthesizer (zero copyright!)
# ---------------------------------------------------------------------------

NOTE_HZ = {
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    "C6": 1046.50, "D6": 1174.66, "E6": 1318.51, "F#5": 739.99, "Bb4": 466.16, "R": 0.0,
}

# (note, beats)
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
    """Generate a warm glockenspiel + sleigh-bell Christmas jingle bed in pure Python."""
    seq = JINGLE_BELLS if melody == "jingle_bells" else WE_WISH_MERRY
    beat_sec = 0.44 if melody == "jingle_bells" else 0.48
    n_samples = int(duration_sec * sr)
    buf = [0.0] * n_samples
    rng = random.Random(20261225 if melody == "we_wish" else 20261224)

    # 1. Glockenspiel / celesta melody loop
    t_cursor = 0.0
    while t_cursor < duration_sec:
        for note, beats in seq:
            dur = beats * beat_sec
            hz = NOTE_HZ.get(note, 0.0)
            if hz > 0 and t_cursor < duration_sec:
                start_i = int(t_cursor * sr)
                end_i = min(n_samples, int((t_cursor + dur * 1.45) * sr))
                for i in range(start_i, end_i):
                    lt = (i - start_i) / sr
                    env = math.exp(-3.4 * lt) * min(1.0, lt / 0.008)
                    val = (
                        0.62 * math.sin(2 * math.pi * hz * lt)
                        + 0.24 * math.sin(2 * math.pi * hz * 2.0 * lt) * math.exp(-2.5 * lt)
                        + 0.14 * math.sin(2 * math.pi * hz * 3.0 * lt) * math.exp(-5.0 * lt)
                    )
                    buf[i] += 0.34 * env * val
            t_cursor += dur
            if t_cursor >= duration_sec:
                break

    # 2. Gentle sleigh-bell shaker pulse on every half-beat
    step = beat_sec * 0.5
    tb = 0.0
    while tb < duration_sec:
        start_i = int(tb * sr)
        bell_len = int(0.095 * sr)
        for j in range(bell_len):
            idx = start_i + j
            if idx >= n_samples:
                break
            lt = j / sr
            env = math.exp(-32.0 * lt) * min(1.0, lt / 0.003)
            # Filtered metallic shimmer (sum of high inharmonics + subtle noise)
            shimmer = (
                0.45 * math.sin(2 * math.pi * 6200 * lt)
                + 0.35 * math.sin(2 * math.pi * 8450 * lt)
                + 0.20 * (rng.random() * 2 - 1)
            )
            buf[idx] += 0.055 * env * shimmer
        tb += step

    # 3. Soft warm holiday chord pad (C-G-C for Jingle Bells, G-D-G for We Wish)
    pad_notes = (130.81, 196.00, 261.63) if melody == "jingle_bells" else (196.00, 293.66, 392.00)
    for i in range(n_samples):
        t = i / sr
        fade_in = min(1.0, t / 0.6)
        fade_out = min(1.0, max(0.0, (duration_sec - t) / 1.1))
        pad = sum(math.sin(2 * math.pi * f * t) for f in pad_notes) / 3.0
        buf[i] = (buf[i] + 0.075 * pad) * fade_in * fade_out

    # Normalize cleanly to -3 dBFS peak
    peak = max((abs(x) for x in buf), default=1.0) or 1.0
    scale = min(1.0, 0.72 / peak)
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
    cp = ord(ch)
    return 0x0900 <= cp <= 0x097F


def _split_runs(text: str) -> list[tuple[str, str]]:
    """Split text into ('dot'|'deva'|'latin', segment) so zero tofu boxes ever appear."""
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
) -> float:
    if anchor_center:
        x = x - _measure_mixed(draw, text, size, latin_font=latin_font) / 2.0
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
# 3. Video B-roll Frame Extractor (OpenCV-free via ffmpeg!)
# ---------------------------------------------------------------------------

def _extract_broll_frames(media_info: dict, target_count: int, out_dir: str) -> list[str]:
    """Convert a royalty-free video clip or photo into a list of crisp 1080x1920 JPEG frame paths."""
    os.makedirs(out_dir, exist_ok=True)
    m_path = media_info.get("path")
    m_type = media_info.get("type", "image")

    if m_path and os.path.exists(m_path) and m_type == "video":
        pattern = os.path.join(out_dir, "br_%04d.jpg")
        # Crop/scale any orientation cleanly to 1080x1920 portrait with ffmpeg
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
        subprocess.run(
            ["ffmpeg", "-y", "-stream_loop", "-1", "-i", m_path, "-vf", vf, "-frames:v", str(target_count), "-q:v", "3", pattern],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        frames = sorted(
            os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("br_") and f.endswith(".jpg")
        )
        if frames:
            return frames

    # Photo or festive gradient fallback (smooth Ken Burns zoom baked into frames)
    bg_img = None
    if m_path and os.path.exists(m_path):
        try:
            src = ImageOps.exif_transpose(Image.open(m_path)).convert("RGB")
            iw, ih = src.size
            tr = W / H
            ir = iw / ih
            if ir > tr:
                nw, nh = int(ih * tr), ih
            else:
                nw, nh = iw, int(iw / tr)
            left, top = (iw - nw) // 2, (ih - nh) // 2
            bg_img = src.crop((left, top, left + nw, top + nh)).resize((W + 100, H + 180), Image.Resampling.LANCZOS)
        except Exception:
            bg_img = None

    if bg_img is None:
        # Lush crimson-emerald festive gradient fallback
        bg_img = Image.new("RGB", (W + 100, H + 180))
        px = bg_img.load()
        for y in range(H + 180):
            r = y / (H + 180)
            px_col = (
                int(EMERALD_DARK[0] * (1 - r) + CRIMSON_DARK[0] * r),
                int(EMERALD_DARK[1] * (1 - r) + CRIMSON_DARK[1] * r),
                int(EMERALD_DARK[2] * (1 - r) + CRIMSON_DARK[2] * r),
            )
            for x in range(W + 100):
                px[x, y] = px_col

    out_paths = []
    for i in range(target_count):
        prog = i / max(1, target_count - 1)
        ox = int(50 * prog)
        oy = int(90 * prog)
        crop = bg_img.crop((ox, oy, ox + W, oy + H))
        fp = os.path.join(out_dir, f"fb_{i:04d}.jpg")
        crop.save(fp, "JPEG", quality=88)
        out_paths.append(fp)
    return out_paths


# ---------------------------------------------------------------------------
# 4. Festive Animations (Snow, Fairy Garland, Sparkles, Product Cards)
# ---------------------------------------------------------------------------

def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _make_snow_particles(count: int = 58, seed: int = 2026) -> list[dict]:
    rng = random.Random(seed)
    return [
        {
            "x": rng.uniform(0, W),
            "y": rng.uniform(0, H),
            "r": rng.uniform(3, 9.5),
            "vy": rng.uniform(55, 165),
            "sway_a": rng.uniform(14, 42),
            "sway_f": rng.uniform(0.7, 1.9),
            "phase": rng.uniform(0, 2 * math.pi),
            "alpha": rng.randint(120, 235),
        }
        for _ in range(count)
    ]


def _make_sparkles(count: int = 18, seed: int = 77) -> list[dict]:
    rng = random.Random(seed)
    return [
        {
            "x": rng.uniform(SAFE_LEFT + 15, SAFE_RIGHT - 15),
            "y": rng.uniform(SAFE_TOP + 30, SAFE_BOTTOM - 30),
            "size": rng.uniform(8, 22),
            "speed": rng.uniform(1.8, 3.8),
            "phase": rng.uniform(0, 2 * math.pi),
        }
        for _ in range(count)
    ]


def _draw_snow(overlay: Image.Image, particles: list[dict], t: float) -> None:
    d = ImageDraw.Draw(overlay)
    for p in particles:
        y = (p["y"] + p["vy"] * t) % (H + 30) - 15
        x = (p["x"] + math.sin(t * p["sway_f"] + p["phase"]) * p["sway_a"]) % W
        r = p["r"]
        a = p["alpha"]
        # Soft outer glow + crisp core
        d.ellipse((x - r * 1.6, y - r * 1.6, x + r * 1.6, y + r * 1.6), fill=(255, 252, 245, a // 4))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))


def _draw_fairy_garland(overlay: Image.Image, t: float) -> None:
    """Twinkling Christmas fairy lights strung softly along the top safe edge."""
    d = ImageDraw.Draw(overlay)
    y_base = 228
    pts = []
    for i in range(17):
        px = int(30 + i * ((W - 60) / 16))
        py = int(y_base + 28 * math.sin((i / 16) * math.pi * 2))
        pts.append((px, py))
    d.line(pts, fill=(242, 194, 78, 130), width=3)
    bulb_colors = [(255, 215, 92), (255, 86, 86), (110, 232, 152), (255, 244, 210)]
    for i, (px, py) in enumerate(pts):
        tw = 0.55 + 0.45 * math.sin(t * 4.2 + i * 0.9)
        col = bulb_colors[i % len(bulb_colors)]
        gr = int(16 + 10 * tw)
        d.ellipse((px - gr, py - gr, px + gr, py + gr), fill=col + (int(85 * tw),))
        d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=(255, 255, 255, int(230 * tw)))


def _draw_sparkles(overlay: Image.Image, sparkles: list[dict], t: float) -> None:
    d = ImageDraw.Draw(overlay)
    for sp in sparkles:
        tw = max(0.0, math.sin(t * sp["speed"] + sp["phase"]))
        if tw < 0.12:
            continue
        x, y = sp["x"], sp["y"]
        s = sp["size"] * tw
        a = int(230 * tw)
        # 4-point star sparkle
        d.polygon(
            [(x, y - s), (x + s * 0.25, y - s * 0.25), (x + s, y), (x + s * 0.25, y + s * 0.25),
             (x, y + s), (x - s * 0.25, y + s * 0.25), (x - s, y), (x - s * 0.25, y - s * 0.25)],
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


def _prepare_product_card(img_path: str, card_w: int, card_h: int) -> Image.Image:
    """Crisp rounded product card with champagne-gold border and soft shadow."""
    pad = 26
    canvas = Image.new("RGBA", (card_w + pad * 2, card_h + pad * 2), (0, 0, 0, 0))
    # Shadow
    sd = ImageDraw.Draw(canvas)
    sd.rounded_rectangle((pad, pad + 10, pad + card_w, pad + card_h + 10), radius=34, fill=(0, 0, 0, 115))
    canvas = canvas.filter(ImageFilter.GaussianBlur(14))

    src = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
    iw, ih = src.size
    tr, ir = card_w / card_h, iw / ih
    if ir > tr:
        nw, nh = int(ih * tr), ih
    else:
        nw, nh = iw, int(iw / tr)
    left, top = (iw - nw) // 2, int((ih - nh) * 0.18)
    top = max(0, min(ih - nh, top))
    crop = src.crop((left, top, left + nw, top + nh)).resize((card_w, card_h), Image.Resampling.LANCZOS).convert("RGBA")

    mask = Image.new("L", (card_w, card_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, card_w, card_h), radius=32, fill=255)
    canvas.paste(crop, (pad, pad), mask)
    ImageDraw.Draw(canvas).rounded_rectangle((pad, pad, pad + card_w, pad + card_h), radius=32, outline=GOLD + (240,), width=5)
    return canvas


def _draw_brand_header(overlay: Image.Image, logo: Image.Image | None, badge_text: str) -> None:
    """Yummy Mithila logo + festive pill strictly inside safe zone (y = SAFE_TOP)."""
    d = ImageDraw.Draw(overlay)
    y = SAFE_TOP
    # Brand pill on left
    d.rounded_rectangle((SAFE_LEFT, y, SAFE_LEFT + 336, y + 84), radius=42, fill=(14, 24, 18, 225), outline=GOLD + (220,), width=3)
    if logo:
        overlay.alpha_composite(logo, (SAFE_LEFT + 14, y + (84 - logo.height) // 2))
    _draw_mixed(d, SAFE_LEFT + 100, y + 23, "Yummy Mithila", 29, CREAM, latin_font="FredokaOne-Regular.ttf")

    # Festive badge pill on right
    bsz = _fit_size(d, badge_text, 270, 22, 16)
    bw = int(_measure_mixed(d, badge_text, bsz)) + 44
    bx = SAFE_RIGHT - bw
    d.rounded_rectangle((bx, y + 14, SAFE_RIGHT, y + 70), radius=28, fill=CRIMSON + (238,), outline=GOLD_BRIGHT + (230,), width=2)
    _draw_mixed(d, bx + bw / 2, y + 27, badge_text, bsz, GOLD_BRIGHT, anchor_center=True)


def _draw_scrim(base: Image.Image, strength_top: int = 125, strength_bottom: int = 175) -> Image.Image:
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = scrim.load()
    for y in range(H):
        if y < 520:
            a = int(strength_top * (1.0 - y / 520))
        elif y > 1060:
            a = int(strength_bottom * min(1.0, (y - 1060) / 500))
        else:
            a = 38
        row_col = (12, 16, 14, a)
        for x in range(0, W, 4):
            px[x, y] = row_col
    scrim = scrim.resize((W, H), Image.Resampling.NEAREST)
    # Use clean horizontal gradient fill instead of striped pixels
    grad = Image.new("RGBA", (1, H), (0, 0, 0, 0))
    gp = grad.load()
    for y in range(H):
        if y < 540:
            a = int(strength_top * (1.0 - y / 540))
        elif y > 960:
            a = int(strength_bottom * min(1.0, (y - 960) / 560))
        else:
            a = 45
        gp[0, y] = (10, 14, 12, a)
    return Image.alpha_composite(base, grad.resize((W, H), Image.Resampling.BILINEAR))


def _mix_audio_and_encode(
    frames_dir: str,
    jingle_wav: str,
    vo_wav: str | None,
    duration_sec: float,
    out_mp4: str,
) -> None:
    fade_out_st = max(0.5, duration_sec - 1.1)
    if vo_wav and os.path.exists(vo_wav):
        fc = (
            f"[1:a]volume=0.30,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_st:.2f}:d=1.1[mus];"
            f"[2:a]volume=1.12,highpass=f=70[vo];"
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
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            out_mp4,
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(frames_dir, "frame_%04d.jpg"),
            "-stream_loop", "-1", "-i", jingle_wav,
            "-af", f"volume=0.65,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_st:.2f}:d=1.1",
            "-t", f"{duration_sec:.2f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            out_mp4,
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


# ---------------------------------------------------------------------------
# 5. Story Renderer (story_eve & story_day)
# ---------------------------------------------------------------------------

def render_christmas_story(slot_key: str) -> dict:
    cfg = SLOTS[slot_key]
    os.makedirs(PUBLISHED_DIR, exist_ok=True)
    out_mp4 = os.path.join(PUBLISHED_DIR, cfg["out_mp4"])
    out_cover = os.path.join(PUBLISHED_DIR, cfg["out_cover"])
    logo = _prepare_logo(62)
    hero_card = _prepare_product_card(os.path.join(PACKAGING_DIR, cfg["hero_img"]), 490, 555)
    snow = _make_snow_particles(62, seed=24 if slot_key == "story_eve" else 25)
    sparkles = _make_sparkles(20, seed=101 if slot_key == "story_eve" else 202)

    with tempfile.TemporaryDirectory() as tmp:
        # 1. Voiceover (Puck 1.0x locked for Stories)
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
            duration_sec = max(14.0, min(28.0, vo_data["total_duration"]))
            vo_provider = vo_data.get("provider", "unknown")
        except Exception as e:
            print(f"[christmas] Story VO fallback to festive jingle only: {e}")
            duration_sec = 16.0

        # 2. Royalty-free Christmas jingle chimes
        jingle_wav = synthesize_christmas_jingle(
            os.path.join(tmp, "jingle.wav"), melody=cfg["melody"], duration_sec=duration_sec + 1.0
        )

        # 3. Fetch 2 royalty-free Christmas video B-roll clips
        used_ids: set[str] = set()
        stock_ids: list[str] = []
        total_frames = int(duration_sec * FPS)
        half_f = total_frames // 2
        broll_frames = []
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
            count = half_f if idx == 0 else (total_frames - half_f)
            broll_frames.extend(_extract_broll_frames(m, count, os.path.join(tmp, f"bf_{idx}")))

        # 4. Composite 30fps animated frames
        frames_dir = os.path.join(tmp, "frames")
        os.makedirs(frames_dir, exist_ok=True)
        for fi in range(total_frames):
            t = fi / FPS
            base = Image.open(broll_frames[fi]).convert("RGBA")
            base = _draw_scrim(base, strength_top=140, strength_bottom=205)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            _draw_fairy_garland(ov, t)
            _draw_snow(ov, snow, t)
            _draw_sparkles(ov, sparkles, t)
            _draw_brand_header(ov, logo, cfg["badge"])

            # Floating hero product card with entrance ease + gentle festive bob
            p_in = _ease_out(t / 0.85)
            bob = math.sin(t * 2.1) * 10
            card_x = SAFE_CX - hero_card.width // 2
            card_y = int(410 + (1 - p_in) * 55 + bob)
            # Golden glowing halo ring behind product card
            halo_r = 250 + int(12 * math.sin(t * 2.8))
            hd = ImageDraw.Draw(ov)
            hx, hy = SAFE_CX, card_y + hero_card.height // 2
            hd.ellipse((hx - halo_r, hy - halo_r, hx + halo_r, hy + halo_r), fill=GOLD + (32,), outline=GOLD_BRIGHT + (95,), width=3)
            ov.alpha_composite(hero_card, (card_x, card_y))

            # Lower-third festive card (strictly above SAFE_BOTTOM=1465)
            ct_y = 1095
            ct_h = 335
            d = ImageDraw.Draw(ov)
            d.rounded_rectangle(
                (SAFE_LEFT, ct_y, SAFE_RIGHT, ct_y + ct_h),
                radius=36,
                fill=(18, 22, 20, 228),
                outline=GOLD + (235,),
                width=4,
            )
            # Shimmer diagonal sweep across lower card
            cycle = (t % 3.2) / 3.2
            if cycle < 0.35:
                sx = int(SAFE_LEFT - 120 + (SAFE_W + 240) * (cycle / 0.35))
                d.polygon(
                    [(sx, ct_y + 4), (sx + 64, ct_y + 4), (sx + 16, ct_y + ct_h - 4), (sx - 48, ct_y + ct_h - 4)],
                    fill=(255, 232, 160, 26),
                )

            beats = cfg.get("story_beats")
            if beats:
                b_idx = min(len(beats) - 1, int((t / max(0.1, duration_sec)) * len(beats)))
                b_head, b_sub = beats[b_idx]
            else:
                b_head, b_sub = cfg["headline"], cfg["subline"]
            h_sz = _fit_size(d, b_head, SAFE_W - 60, 58, 36, latin_font="FredokaOne-Regular.ttf")
            _draw_mixed(d, SAFE_CX, ct_y + 34, b_head, h_sz, GOLD_BRIGHT, latin_font="FredokaOne-Regular.ttf", anchor_center=True)
            s_sz = _fit_size(d, b_sub, SAFE_W - 64, 29, 20)
            _draw_mixed(d, SAFE_CX, ct_y + 114, b_sub, s_sz, CREAM, anchor_center=True)

            # Crimson pill CTA
            pill_y = ct_y + 178
            d.rounded_rectangle((SAFE_LEFT + 34, pill_y, SAFE_RIGHT - 34, pill_y + 118), radius=28, fill=CRIMSON + (248,), outline=GOLD_BRIGHT + (220,), width=2)
            _draw_mixed(d, SAFE_CX, pill_y + 18, cfg["cta_title"], 32, WHITE, latin_font="FredokaOne-Regular.ttf", anchor_center=True)
            _draw_mixed(d, SAFE_CX, pill_y + 66, cfg["cta_sub"], 23, GOLD_BRIGHT, anchor_center=True)

            frame_rgb = Image.alpha_composite(base, ov).convert("RGB")
            frame_rgb.save(os.path.join(frames_dir, f"frame_{fi:04d}.jpg"), "JPEG", quality=89)
            if fi == min(total_frames - 1, int(FPS * 2.5)):
                frame_rgb.save(out_cover, "JPEG", quality=92)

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
# 6. Christmas Brand-Integrated Reel Renderer (reel_christmas)
# ---------------------------------------------------------------------------

def render_christmas_reel() -> dict:
    cfg = SLOTS["reel_christmas"]
    os.makedirs(PUBLISHED_DIR, exist_ok=True)
    out_mp4 = os.path.join(PUBLISHED_DIR, cfg["out_mp4"])
    out_cover = os.path.join(PUBLISHED_DIR, cfg["out_cover"])
    logo = _prepare_logo(62)
    card_1 = _prepare_product_card(os.path.join(PACKAGING_DIR, cfg["hero_img"]), 365, 425)
    card_2 = _prepare_product_card(os.path.join(PACKAGING_DIR, cfg["hero_img_2"]), 355, 425)
    card_santa_2 = _prepare_product_card(os.path.join(PACKAGING_DIR, cfg["hero_img_santa_2"]), 470, 535)
    snow = _make_snow_particles(68, seed=2026)
    sparkles = _make_sparkles(24, seed=99)

    scenes = cfg["scenes"]
    with tempfile.TemporaryDirectory() as tmp:
        # 1. Single-shot Aoede 1.0x voiceover across all 4 scenes
        vo_wav, vo_provider = None, "jingle-only"
        try:
            vo_data = generate_scene_voiceovers(
                scenes=[{"voiceover_hi": sc["vo"], "subtitle_en": sc["vo"]} for sc in scenes],
                work_dir=os.path.join(tmp, "vo"),
                voice=cfg["edge_voice"],
                gemini_voice=cfg["gemini_voice"],
                style_note=cfg["style_note"],
                speed_factor=1.0,
                tail_sec=0.9,
            )
            vo_wav = vo_data["voiceover_path"]
            scene_wins = vo_data["scenes"]
            duration_sec = vo_data["total_duration"]
            vo_provider = vo_data.get("provider", "unknown")
        except Exception as e:
            print(f"[christmas] Reel VO fallback to festive jingle only: {e}")
            scene_wins = [
                {"start": 0.0, "end": 5.5, "duration": 5.5},
                {"start": 5.5, "end": 11.5, "duration": 6.0},
                {"start": 11.5, "end": 18.5, "duration": 7.0},
                {"start": 18.5, "end": 25.0, "duration": 6.5},
            ]
            duration_sec = 25.0

        jingle_wav = synthesize_christmas_jingle(
            os.path.join(tmp, "jingle.wav"), melody=cfg["melody"], duration_sec=duration_sec + 1.0
        )

        # 2. Fetch 4 distinct royalty-free Christmas video B-roll clips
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
                base = Image.open(sc_frames[lf]).convert("RGBA")
                base = _draw_scrim(base, strength_top=145, strength_bottom=210)

                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                _draw_fairy_garland(ov, gt)
                _draw_snow(ov, snow, gt)
                _draw_sparkles(ov, sparkles, gt)
                _draw_brand_header(ov, logo, sc["badge"])

                p_in = _ease_out(lt / 0.65)
                d = ImageDraw.Draw(ov)

                if si == 1:
                    # Scene 2: Santa-dressed Yummy Mithila model framing the jar with festive halo!
                    bob_s = math.sin(gt * 2.1) * 10
                    sx_pos = SAFE_CX - card_santa_2.width // 2
                    sy_pos = int(410 + (1 - p_in) * 58 + bob_s)
                    hr = 248 + int(12 * math.sin(gt * 2.8))
                    d.ellipse((SAFE_CX - hr, sy_pos + card_santa_2.height // 2 - hr, SAFE_CX + hr, sy_pos + card_santa_2.height // 2 + hr), fill=GOLD + (30,), outline=GOLD_BRIGHT + (100,), width=3)
                    ov.alpha_composite(card_santa_2, (sx_pos, sy_pos))
                elif si == 2:
                    # Scene 3: Hero Brand Integration — dual animated Yummy Mithila product showcase!
                    bob1 = math.sin(gt * 2.2) * 9
                    bob2 = math.sin(gt * 2.2 + 1.1) * 9
                    y_off = int((1 - p_in) * 60)
                    ov.alpha_composite(card_1, (SAFE_LEFT - 12, int(430 + bob1 + y_off)))
                    ov.alpha_composite(card_2, (SAFE_RIGHT - card_2.width + 12, int(480 + bob2 + y_off)))
                elif si == 3:
                    # Scene 4: Warm Brand Wishes & Order CTA crest
                    crest_y = int(460 + (1 - p_in) * 40)
                    d.rounded_rectangle((SAFE_LEFT + 40, crest_y, SAFE_RIGHT - 40, crest_y + 390), radius=42, fill=(14, 48, 32, 232), outline=GOLD_BRIGHT + (240,), width=4)
                    big_logo = _prepare_logo(132)
                    if big_logo:
                        ov.alpha_composite(big_logo, (SAFE_CX - big_logo.width // 2, crest_y + 38))
                    _draw_mixed(d, SAFE_CX, crest_y + 196, "Yummy Mithila", 52, GOLD_BRIGHT, latin_font="FredokaOne-Regular.ttf", anchor_center=True)
                    _draw_mixed(d, SAFE_CX, crest_y + 270, "Merry Christmas & Happy New Year", 26, CREAM, anchor_center=True)
                    _draw_mixed(d, SAFE_CX, crest_y + 322, "With love  •  Always grateful", 23, GOLD, anchor_center=True)

                # Festive Title & Subtitle Card inside safe zone
                card_y = 1045 if si in (1, 2, 3) else 980
                card_h = 375
                d.rounded_rectangle((SAFE_LEFT, card_y, SAFE_RIGHT, card_y + card_h), radius=36, fill=(20, 14, 16, 224), outline=GOLD + (230,), width=4)
                # Shimmer sweep
                cycle = (gt % 3.0) / 3.0
                if cycle < 0.35:
                    sx = int(SAFE_LEFT - 120 + (SAFE_W + 240) * (cycle / 0.35))
                    d.polygon([(sx, card_y + 4), (sx + 68, card_y + 4), (sx + 16, card_y + card_h - 4), (sx - 52, card_y + card_h - 4)], fill=(255, 228, 150, 26))

                title_lines = sc["title"].split("\n")
                ty = card_y + 42
                for line in title_lines:
                    tsz = _fit_size(d, line, SAFE_W - 60, 56, 34, latin_font="FredokaOne-Regular.ttf")
                    _draw_mixed(d, SAFE_CX, ty, line, tsz, GOLD_BRIGHT, latin_font="FredokaOne-Regular.ttf", anchor_center=True)
                    ty += int(tsz * 1.24)

                sub_y = card_y + 225
                ssz = _fit_size(d, sc["sub"], SAFE_W - 64, 28, 20)
                if si == 3:
                    # Highlighted COMMENT "MAKHANA" auto-DM pill
                    d.rounded_rectangle((SAFE_LEFT + 34, sub_y - 8, SAFE_RIGHT - 34, sub_y + 84), radius=46, fill=CRIMSON + (248,), outline=GOLD_BRIGHT + (240,), width=3)
                    _draw_mixed(d, SAFE_CX, sub_y + 22, sc["sub"], ssz, WHITE, anchor_center=True)
                else:
                    d.line([(SAFE_CX - 90, sub_y - 14), (SAFE_CX + 90, sub_y - 14)], fill=GOLD + (180,), width=3)
                    _draw_mixed(d, SAFE_CX, sub_y + 18, sc["sub"], ssz, CREAM, anchor_center=True)

                frame_rgb = Image.alpha_composite(base, ov).convert("RGB")
                frame_rgb.save(os.path.join(frames_dir, f"frame_{global_fi:04d}.jpg"), "JPEG", quality=89)
                # Save Scene 3 showcase frame as high-CTR Reel cover!
                if si == 2 and lf == min(n_frames - 1, 20):
                    frame_rgb.save(out_cover, "JPEG", quality=93)
                global_fi += 1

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
    """Return True if this exact Christmas 2026 slot was already published in history.json."""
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
    if wait_s <= 0:
        print(f"[christmas] Past/at target {cfg['target_ist']} IST — publishing right away!")
        return
    if wait_s > 5400:
        print(f"[christmas] Wait {wait_s/60:.1f}m > 90m cap — publishing right away.")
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

    # Record in history.json so tracking & analytics stay unified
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
    parser = argparse.ArgumentParser(description="Yummy Mithila Christmas Campaign")
    parser.add_argument("--slot", choices=["auto", "story_eve", "reel_christmas", "story_day"], default="auto")
    parser.add_argument("--check-only", action="store_true")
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
        if is_slot_already_published(slot_key):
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
