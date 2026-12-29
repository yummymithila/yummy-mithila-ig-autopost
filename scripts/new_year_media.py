"""
Yummy Mithila New Year 2027 Campaign — Cinematic Edition.
5 scheduled slots across Dec 31, 2026 (NYE) and Jan 1, 2027 (New Year's Day):
  - story_nye_morning     (2026-12-31 11:00 IST, Puck)  — "2026 Ka Shukriya"
  - story_nye_evening     (2026-12-31 20:30 IST, Puck)  — "Countdown Vibes"
  - reel_newyear_morning  (2027-01-01 09:00 IST, Aoede) — "Happy New Year 2027 from Mithila"
  - story_newyear_morning (2027-01-01 11:00 IST, Puck)  — "First Morning of 2027"
  - reel_newyear_swap     (2027-01-01 18:00 IST, Aoede) — "2027 Ka Sabse Easy Habit Swap"

Design rules:
  - Warm, celebration-first human storytelling (zero Flipkart links / ad-copy spam)
  - Real humans & real-world B-roll in every scene
  - Full-bleed bright unobstructed New Year model portraits on every cover
  - Strict IG safe zones (left>=76, right<=895, top>=285, bottom<=1465)
  - Locked Gemini TTS voices (Puck for Stories, Aoede for Reels) with STRICT_GEMINI_TTS=1
  - Synthesized royalty-free New Year chime & celebration tracks (zero copyright claims)
  - One-time Dec 31, 2026 / Jan 1, 2027 guard so scheduled runs never repeat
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
META_PATH = os.path.join(PUBLISHED_DIR, "pending_newyear_meta.json")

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

# Champagne Gold & Midnight Palette
MIDNIGHT = (12, 16, 30)
NAVY_DEEP = (16, 22, 44)
GOLD = (244, 200, 92)
GOLD_BRIGHT = (255, 236, 168)
CHAMPAGNE = (255, 248, 232)
CRIMSON_ACCENT = (178, 52, 64)
CREAM = (255, 250, 242)

SLOTS = {
    "story_nye_morning": {
        "mode": "story",
        "target_date": "2026-12-31",
        "target_ist": "11:00",
        "title": "2026 Ka Shukriya",
        "badge": "GOODBYE 2026",
        "melody": "auld_chime",
        "gemini_voice": "Puck",
        "edge_voice": "hi-IN-MadhurNeural",
        "style_note": "warm, grateful, genuine Indian male host reflecting on the year like a close friend, calm natural rhythm, never salesy",
        "hero_img": "newyear_morning_02.jpg",
        "out_mp4": "newyear_story_nye_morning.mp4",
        "out_cover": "newyear_story_nye_morning.jpg",
        "stock_queries": [
            "friends laughing drinking morning tea",
            "warm fairy lights cozy living room",
        ],
        "beats": [
            {"title": "2026 Ka\nShukriya!", "sub": "For every smile, order & kind word"},
            {"title": "You Made This\nYear Bright", "sub": "Grateful for every home we reached"},
            {"title": "See You In 2027", "sub": "With love, Team Yummy Mithila"},
        ],
        "vo_lines": [
            "दो हज़ार छब्बीस का आखिरी दिन है आज! बस एक मिनट रुककर दिल से शुक्रिया कहना था।",
            "आपकी हर मुस्कान, हर छोटे सपोर्ट और भरोसे ने इस पूरे साल को बेहद खास बना दिया।",
            "मिलते हैं दो हज़ार सत्ताईस में — ढेर सारे प्यार के साथ, यमी मिथिला परिवार!",
        ],
        "caption": "2026 ka dil se shukriya! 💛✨\n2026 ki ek favourite memory reply karke batao?\n— Team Yummy Mithila\n\n#Goodbye2026 #ThankYou #NewYearEve #YummyMithila",
    },
    "story_nye_evening": {
        "mode": "story",
        "target_date": "2026-12-31",
        "target_ist": "20:30",
        "title": "Countdown Vibes 2027",
        "badge": "NEW YEAR EVE",
        "melody": "celebrate_pulse",
        "gemini_voice": "Puck",
        "edge_voice": "hi-IN-MadhurNeural",
        "style_note": "upbeat, cheerful, warm Indian male friend celebrating New Year Eve night, lively natural energy, not an advertisement",
        "hero_img": "newyear_evening_01.jpg",
        "out_mp4": "newyear_story_nye_evening.mp4",
        "out_cover": "newyear_story_nye_evening.jpg",
        "stock_queries": [
            "friends celebrating sparklers night party",
            "new year fireworks glowing night sky",
        ],
        "beats": [
            {"title": "3... 2... 1...\nAlmost 2027!", "sub": "Turn up the music & hug your people"},
            {"title": "Tonight Is For\nPure Joy", "sub": "Loud laughs, fairy lights & great vibes"},
            {"title": "Happy New Year\nIn Advance!", "sub": "From Team Yummy Mithila"},
        ],
        "vo_lines": [
            "बस कुछ ही घंटे बाकी हैं! लाइट्स ऑन कर लो, यारों को बुला लो और काउंटडाउन शुरू करो।",
            "आज की रात हो बस हँसी, मस्ती, फुलझड़ियां और ढेर सारी प्यारी यादें।",
            "हमारी तरफ़ से एडवांस में हैप्पी न्यू ईयर दो हज़ार सत्ताईस — यमी मिथिला परिवार!",
        ],
        "caption": "3... 2... 1... almost 2027! 🎆✨\nCelebrating tonight with loud laughs, fairy lights & your favorite people.\n— Team Yummy Mithila 🥂\n\n#NewYearsEve #Hello2027 #Countdown #YummyMithila",
    },
    "reel_newyear_morning": {
        "mode": "post",
        "target_date": "2027-01-01",
        "target_ist": "09:00",
        "title": "Happy New Year 2027",
        "badge": "HELLO 2027",
        "cover_title": "HELLO 2027!",
        "cover_sub": "Warm wishes from Mithila",
        "melody": "auld_chime",
        "gemini_voice": "Aoede",
        "edge_voice": "hi-IN-SwaraNeural",
        "style_note": "warm, sparkling, heartfelt Indian female host wishing Happy New Year 2027 like a close friend, graceful joyful energy, never salesy",
        "hero_img": "newyear_morning_02.jpg",
        "hero_img_2": "newyear_evening_01.jpg",
        "hero_jar": "ym_jar_09.jpg",
        "out_mp4": "newyear_reel_morning.mp4",
        "out_cover": "newyear_reel_morning_cover.jpg",
        "first_comment": "2027 ka ek realistic resolution kya hai? Drop it below 👇✨",
        "scenes": [
            {
                "query": "woman smiling morning sunlight coffee",
                "badge": "HELLO 2027",
                "title": "Naye Saal Ki\nNayi Shuruaat",
                "sub": "Fresh mornings, big dreams & warm smiles",
                "vo": "हैप्पी न्यू ईयर दो हज़ार सत्ताईस! नई सुबह है, नई उम्मीदें हैं, और एक बिल्कुल नई शुरुआत है।",
                "mode": "full_broll",
            },
            {
                "query": "indian family laughing celebrating home",
                "badge": "FROM MITHILA",
                "title": "Apno Ka Saath,\nSimple Khushiyan",
                "sub": "Because the best moments are shared",
                "vo": "मिथिला के हर घर की तरह, हम भी बस यही दुआ करते हैं कि आपका आंगन हँसी और अपनों से भरा रहे।",
                "mode": "morning_portrait",
            },
            {
                "query": "friends toasting celebration warm lights",
                "badge": "WITH LOVE",
                "title": "Health, Warmth\n& Big Laughs",
                "sub": "May 2027 be your brightest year yet",
                "vo": "ये नया साल आपके लिए अच्छी सेहत, सुकून और ढेर सारी प्यारी यादें लेकर आए।",
                "mode": "dual_showcase",
            },
            {
                "query": "golden sparklers celebration night",
                "badge": "HAPPY 2027",
                "title": "Happy New Year\n2027!",
                "sub": "With love, Team Yummy Mithila",
                "vo": "यमी मिथिला परिवार की तरफ़ से आपको और आपके परिवार को नव वर्ष की हार्दिक शुभकामनाएं!",
                "mode": "crest_finale",
            },
        ],
        "caption": (
            "Happy New Year 2027 from our family to yours! ✨🌅\n\n"
            "May this year bring fresh mornings, loud laughter, good health, and small moments that mean everything.\n\n"
            "With love from Mithila — Team Yummy Mithila 💛\n\n"
            "#HappyNewYear2027 #Hello2027 #NewBeginnings #MithilaLove #YummyMithila"
        ),
    },
    "story_newyear_morning": {
        "mode": "story",
        "target_date": "2027-01-01",
        "target_ist": "11:00",
        "title": "First Morning of 2027",
        "badge": "JAN 1, 2027",
        "melody": "auld_chime",
        "gemini_voice": "Puck",
        "edge_voice": "hi-IN-MadhurNeural",
        "style_note": "calm, bright, warm Indian male host greeting listeners on the sunny first morning of 2027, friendly conversational pace",
        "hero_img": "newyear_morning_02.jpg",
        "out_mp4": "newyear_story_day.mp4",
        "out_cover": "newyear_story_day.jpg",
        "stock_queries": [
            "person pouring warm morning tea sunlight",
            "woman writing journal cozy morning",
        ],
        "beats": [
            {"title": "Good Morning,\n2027!", "sub": "Sunlight, warm chai & a fresh page"},
            {"title": "Take It Easy,\nStart Light", "sub": "Small happy habits beat heavy rules"},
            {"title": "Here's To A\nBright Year!", "sub": "With love, Team Yummy Mithila"},
        ],
        "vo_lines": [
            "गुड मॉर्निंग दो हज़ार सत्ताईस! धूप खिली है, चाय गर्म है, और साल का पहला पन्ना बिल्कुल नया है।",
            "कोई जल्दबाज़ी नहीं — बस छोटे-छोटे अच्छे फैसले और हर दिन की हल्की खुशी।",
            "ये पूरा साल आपके लिए शुभ और खुशनुमा हो — हैप्पी न्यू ईयर, यमी मिथिला की तरफ़ से!",
        ],
        "caption": "First morning of 2027 — slow chai, bright sunlight & a fresh start ☀️☕\nWishing you a light, joyful year ahead!\n— Team Yummy Mithila\n\n#NewYearMorning #Happy2027 #FreshStart #YummyMithila",
    },
    "reel_newyear_swap": {
        "mode": "post",
        "target_date": "2027-01-01",
        "target_ist": "18:00",
        "title": "2027 Easy Habit Swap",
        "badge": "2027 HABIT",
        "cover_title": "1 EASY\n2027 SWAP",
        "cover_sub": "Skip heavy resolutions, start here",
        "melody": "celebrate_pulse",
        "gemini_voice": "Aoede",
        "edge_voice": "hi-IN-SwaraNeural",
        "style_note": "relatable, crisp, smiling Indian female creator sharing a practical New Year habit tip like a smart friend, energetic natural pace",
        "hero_img": "newyear_evening_01.jpg",
        "hero_img_2": "newyear_morning_02.jpg",
        "hero_jar": "ym_jar_09.jpg",
        "out_mp4": "newyear_reel_swap.mp4",
        "out_cover": "newyear_reel_swap_cover.jpg",
        "first_comment": "Team Gym Resolution 💪 ya Team Simple Habits 🌿? Comment below!",
        "scenes": [
            {
                "query": "person stretching morning home workout",
                "badge": "2027 HABIT",
                "title": "Gym? Diet?\nSab Chhodo!",
                "sub": "Start with one swap you'll actually keep",
                "vo": "दो हज़ार सत्ताईस में भारी-भरकम जिम या डाइट रेजोल्यूशन मत लो। बस एक आसान बदलाव आज से शुरू करो।",
                "mode": "full_broll",
            },
            {
                "query": "indian office worker evening tea break",
                "badge": "THE 5 PM TRAP",
                "title": "5 PM Chai &\nOily Chips?",
                "sub": "That's where most energy crashes start",
                "vo": "शाम पांच बजे की चाय के साथ तले हुए चिप्स और बिस्किट ही सारा मूड और एनर्जी भारी करते हैं।",
                "mode": "morning_portrait",
            },
            {
                "query": "friends sharing healthy snack bowl smiling",
                "badge": "SIMPLE SWAP",
                "title": "Keep Roasted\nMakhana Handy",
                "sub": "Light crunch, olive-oil roasted, real taste",
                "vo": "अपनी डेस्क पर बस रोस्टेड मखाना रखो — क्रंच वही, लेकिन महसूस बिल्कुल हल्का और फ्रेश।",
                "mode": "dual_showcase",
            },
            {
                "query": "woman smiling cozy living room evening",
                "badge": "SAVE FOR 2027",
                "title": "Small Swap,\nBig 2027 Win",
                "sub": "Follow @yummymithila for daily tips",
                "vo": "एक छोटा बदलाव पूरे साल का साथ देगा। इसे सेव कर लो और दो हज़ार सत्ताईस में स्मार्ट स्नैकिंग चुनो!",
                "mode": "crest_finale",
            },
        ],
        "caption": (
            "Skip strict diets this January — start with ONE 5 PM swap you'll actually keep! 🌿✨\n\n"
            "Heavy fried chips and biscuits steal your evening energy. Keep olive-oil roasted makhana on your desk instead — same satisfying crunch, zero heaviness.\n\n"
            "Save this for your 2027 reset! 💛\n\n"
            "#NewYear2027 #HealthyHabits #5PMSnack #RoastedMakhana #YummyMithila"
        ),
    },
}


# ---------------------------------------------------------------------------
# 1. Pure-Python Royalty-Free New Year Chime & Celebration Synthesizer
# ---------------------------------------------------------------------------

NOTE_HZ = {
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    "C6": 1046.50,
}

AULD_CHIME = [
    ("C5", 0.75), ("F5", 1.125), ("F5", 0.375), ("F5", 0.75), ("A5", 0.75),
    ("G5", 1.125), ("F5", 0.375), ("G5", 0.75), ("A5", 0.75),
    ("F5", 1.125), ("F5", 0.375), ("A5", 0.75), ("C6", 0.75),
    ("A5", 2.0), ("G5", 0.75), ("F5", 1.5),
]

CELEBRATE_PULSE = [
    ("G5", 0.5), ("E5", 0.5), ("C5", 0.5), ("G5", 0.5),
    ("A5", 0.5), ("F5", 0.5), ("D5", 0.5), ("A5", 0.5),
    ("B5", 0.5), ("G5", 0.5), ("E5", 0.5), ("B5", 0.5),
    ("C6", 1.0), ("G5", 0.5), ("E5", 0.5),
]


def synthesize_newyear_music(out_wav: str, melody: str, duration_sec: float, sr: int = 44100) -> str:
    seq = AULD_CHIME if melody == "auld_chime" else CELEBRATE_PULSE
    beat_sec = 0.44 if melody == "auld_chime" else 0.36
    n_samples = int(duration_sec * sr)
    buf = [0.0] * n_samples
    rng = random.Random(20270101 if melody == "auld_chime" else 20261231)

    t_cursor = 0.0
    while t_cursor < duration_sec:
        for note, beats in seq:
            dur = beats * beat_sec
            hz = NOTE_HZ.get(note, 0.0)
            if hz > 0 and t_cursor < duration_sec:
                start_i = int(t_cursor * sr)
                end_i = min(n_samples, int((t_cursor + dur * 1.8) * sr))
                for i in range(start_i, end_i):
                    lt = (i - start_i) / sr
                    env = math.exp(-2.8 * lt) * min(1.0, lt / 0.008)
                    val = (
                        0.56 * math.sin(2 * math.pi * hz * lt)
                        + 0.20 * math.sin(2 * math.pi * hz * 2.0 * lt) * math.exp(-2.5 * lt)
                        + 0.16 * math.sin(2 * math.pi * (hz * 0.5) * lt) * math.exp(-1.7 * lt)
                        + 0.08 * math.sin(2 * math.pi * hz * 3.0 * lt) * math.exp(-4.5 * lt)
                    )
                    buf[i] += 0.34 * env * val
            t_cursor += dur
            if t_cursor >= duration_sec:
                break

    # Subtle rhythmic shaker pulse for celebratory warmth
    step = beat_sec * 0.5
    tb = 0.0
    while tb < duration_sec:
        start_i = int(tb * sr)
        sh_len = int(0.065 * sr)
        for j in range(sh_len):
            idx = start_i + j
            if idx >= n_samples:
                break
            lt = j / sr
            env = math.exp(-42.0 * lt) * min(1.0, lt / 0.002)
            shimmer = 0.5 * math.sin(2 * math.pi * 6800 * lt) + 0.5 * (rng.random() * 2 - 1)
            buf[idx] += (0.045 if melody == "auld_chime" else 0.068) * env * shimmer
        tb += step

    pad_notes = (174.61, 220.00, 261.63, 329.63) if melody == "auld_chime" else (130.81, 164.81, 196.00, 246.94)
    for i in range(n_samples):
        t = i / sr
        fade_in = min(1.0, t / 0.5)
        fade_out = min(1.0, max(0.0, (duration_sec - t) / 1.1))
        pad = sum(math.sin(2 * math.pi * f * t) for f in pad_notes) / len(pad_notes)
        buf[i] = (buf[i] + 0.09 * pad) * fade_in * fade_out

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
        _FONT_CACHE[key] = ImageFont.truetype(p, size=size) if os.path.exists(p) else ImageFont.load_default()
    return _FONT_CACHE[key]


def _is_deva(ch: str) -> bool:
    return 0x0900 <= ord(ch) <= 0x097F


def _split_runs(text: str) -> list[tuple[str, str]]:
    runs, cur_kind, cur_buf = [], None, []
    for ch in text:
        if ch in ("•", "·"):
            if cur_buf:
                runs.append((cur_kind, "".join(cur_buf)))
                cur_buf, cur_kind = [], None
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
        _draw_mixed(draw, x + 2, y + 3, text, size, (0, 0, 0, 178), latin_font=latin_font, shadow=False)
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


def _fit_size(draw: ImageDraw.ImageDraw, text: str, max_w: int, start_size: int, min_size: int = 20, latin_font: str = "Nunito-Bold.ttf") -> int:
    sz = start_size
    while sz > min_size and _measure_mixed(draw, text, sz, latin_font=latin_font) > max_w:
        sz -= 2
    return sz


# ---------------------------------------------------------------------------
# 3. Video B-roll Extractor & Cinematic Overlays
# ---------------------------------------------------------------------------

def _extract_broll_frames(media_info: dict, target_count: int, out_dir: str) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    m_path = media_info.get("path")
    m_type = media_info.get("type", "image")

    if m_path and os.path.exists(m_path) and m_type == "video":
        pattern = os.path.join(out_dir, "br_%04d.jpg")
        vf = (
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
            "eq=contrast=1.06:saturation=1.15:brightness=0.01"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-stream_loop", "-1", "-i", m_path, "-vf", vf, "-frames:v", str(target_count), "-q:v", "3", pattern],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        frames = sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("br_") and f.endswith(".jpg"))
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
                int(MIDNIGHT[0] * (1 - r) + NAVY_DEEP[0] * r),
                int(MIDNIGHT[1] * (1 - r) + NAVY_DEEP[1] * r),
                int(MIDNIGHT[2] * (1 - r) + NAVY_DEEP[2] * r),
            )
        bg_img = grad.resize((W + 120, H + 210), Image.Resampling.BILINEAR)

    out_paths = []
    for i in range(target_count):
        prog = i / max(1, target_count - 1)
        ox, oy = int(60 * prog), int(105 * prog)
        fp = os.path.join(out_dir, f"fb_{i:04d}.jpg")
        bg_img.crop((ox, oy, ox + W, oy + H)).save(fp, "JPEG", quality=88)
        out_paths.append(fp)
    return out_paths


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _make_bokeh(count: int = 18, seed: int = 2027) -> list[dict]:
    rng = random.Random(seed)
    palette = [(255, 218, 118), (255, 240, 196), (255, 196, 130), (190, 224, 255)]
    return [
        {
            "x": rng.uniform(40, W - 40),
            "y": rng.uniform(120, H - 120),
            "r": rng.uniform(24, 72),
            "vy": rng.uniform(-24, -8),
            "col": palette[i % len(palette)],
            "alpha": rng.randint(22, 48),
            "phase": rng.uniform(0, 2 * math.pi),
        }
        for i in range(count)
    ]


def _make_sparkles(count: int = 28, seed: int = 777) -> list[dict]:
    rng = random.Random(seed)
    return [
        {
            "x": rng.uniform(SAFE_LEFT + 8, SAFE_RIGHT - 8),
            "y": rng.uniform(SAFE_TOP + 16, SAFE_BOTTOM - 16),
            "size": rng.uniform(10, 26),
            "speed": rng.uniform(2.2, 4.4),
            "phase": rng.uniform(0, 2 * math.pi),
        }
        for _ in range(count)
    ]


def _make_confetti(count: int = 44, seed: int = 31) -> list[dict]:
    rng = random.Random(seed)
    cols = [GOLD_BRIGHT, GOLD, CHAMPAGNE, (255, 178, 132)]
    return [
        {
            "x": rng.uniform(0, W),
            "y": rng.uniform(0, H),
            "r": rng.uniform(3.5, 8.5),
            "vy": rng.uniform(65, 165),
            "sway_a": rng.uniform(16, 46),
            "sway_f": rng.uniform(0.8, 2.0),
            "phase": rng.uniform(0, 2 * math.pi),
            "col": cols[i % len(cols)],
            "alpha": rng.randint(120, 225),
        }
        for i in range(count)
    ]


def _draw_bokeh(ov: Image.Image, orbs: list[dict], t: float) -> None:
    d = ImageDraw.Draw(ov)
    for b in orbs:
        y = (b["y"] + b["vy"] * t) % (H + 140) - 70
        x = b["x"] + math.sin(t * 0.6 + b["phase"]) * 22
        r = b["r"] * (0.9 + 0.14 * math.sin(t * 1.4 + b["phase"]))
        a = int(b["alpha"] * (0.65 + 0.35 * math.sin(t * 1.8 + b["phase"])))
        d.ellipse((x - r, y - r, x + r, y + r), fill=b["col"] + (a,))


def _draw_confetti(ov: Image.Image, parts: list[dict], t: float) -> None:
    d = ImageDraw.Draw(ov)
    for p in parts:
        y = (p["y"] + p["vy"] * t) % (H + 30) - 15
        x = (p["x"] + math.sin(t * p["sway_f"] + p["phase"]) * p["sway_a"]) % W
        r = p["r"]
        d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=p["col"] + (p["alpha"],))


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
    top = max(0, min(ih - zh, int((ih - zh) * 0.14)))
    crop = src.crop((left, top, left + zw, top + zh)).resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w, h), radius=36, fill=255)
    canvas.paste(crop, (pad, pad), mask)
    ImageDraw.Draw(canvas).rounded_rectangle((pad, pad, pad + w, pad + h), radius=36, outline=GOLD + (242,), width=5)
    return canvas


def _draw_subtle_brand_bar(ov: Image.Image, logo: Image.Image | None, badge: str) -> None:
    d = ImageDraw.Draw(ov)
    y = SAFE_TOP
    d.rounded_rectangle((SAFE_LEFT, y, SAFE_LEFT + 306, y + 74), radius=37, fill=(14, 18, 28, 165), outline=GOLD + (185,), width=2)
    if logo:
        ov.alpha_composite(logo, (SAFE_LEFT + 12, y + (74 - logo.height) // 2))
    _draw_mixed(d, SAFE_LEFT + 82, y + 20, "Yummy Mithila", 26, CREAM, latin_font="FredokaOne-Regular.ttf", shadow=True)

    bsz = _fit_size(d, badge, 260, 20, 15)
    bw = int(_measure_mixed(d, badge, bsz)) + 40
    bx = SAFE_RIGHT - bw
    d.rounded_rectangle((bx, y + 11, SAFE_RIGHT, y + 63), radius=26, fill=NAVY_DEEP + (225,), outline=GOLD_BRIGHT + (220,), width=2)
    _draw_mixed(d, bx + bw / 2, y + 23, badge, bsz, GOLD_BRIGHT, anchor_center=True)


def _draw_scrim(base: Image.Image, top_a: int = 100, bottom_a: int = 165) -> Image.Image:
    grad = Image.new("RGBA", (1, H), (0, 0, 0, 0))
    gp = grad.load()
    for y in range(H):
        if y < 480:
            a = int(top_a * (1.0 - y / 480))
        elif y > 1020:
            a = int(bottom_a * min(1.0, (y - 1020) / 560))
        else:
            a = 18
        gp[0, y] = (10, 12, 22, a)
    return Image.alpha_composite(base, grad.resize((W, H), Image.Resampling.BILINEAR))


def _draw_glass_lower_third(ov: Image.Image, title: str, sub: str, p_in: float, y_base: int = 1135) -> None:
    d = ImageDraw.Draw(ov)
    dy = int((1 - p_in) * 38)
    lines = title.split("\n")
    ty = y_base + dy
    h_box = 100 + len(lines) * 68
    d.rounded_rectangle(
        (SAFE_LEFT + 12, ty - 22, SAFE_RIGHT - 12, ty + h_box),
        radius=34,
        fill=(12, 16, 28, int(148 * p_in)),
        outline=GOLD + (int(125 * p_in),),
        width=2,
    )
    for line in lines:
        tsz = _fit_size(d, line, SAFE_W - 76, 62, 36, latin_font="FredokaOne-Regular.ttf")
        _draw_mixed(d, SAFE_CX, ty, line, tsz, GOLD_BRIGHT + (int(255 * p_in),), latin_font="FredokaOne-Regular.ttf", anchor_center=True, shadow=True)
        ty += int(tsz * 1.18)
    lw = int(112 * p_in)
    if lw > 8:
        d.line([(SAFE_CX - lw, ty + 10), (SAFE_CX + lw, ty + 10)], fill=GOLD + (int(205 * p_in),), width=3)
    ssz = _fit_size(d, sub, SAFE_W - 76, 28, 20)
    _draw_mixed(d, SAFE_CX, ty + 28, sub, ssz, CREAM + (int(245 * p_in),), anchor_center=True, shadow=True)


def _draw_crest_finale(ov: Image.Image, logo: Image.Image | None, t: float, p_in: float) -> None:
    d = ImageDraw.Draw(ov)
    cy = int(760 + (1 - p_in) * 44)
    r_outer = 232 + int(8 * math.sin(t * 2.4))
    d.ellipse((SAFE_CX - r_outer - 28, cy - r_outer - 28, SAFE_CX + r_outer + 28, cy + r_outer + 28), fill=GOLD + (40,))
    d.ellipse((SAFE_CX - r_outer, cy - r_outer, SAFE_CX + r_outer, cy + r_outer), fill=(12, 18, 36, int(222 * p_in)), outline=GOLD_BRIGHT + (int(242 * p_in),), width=5)
    d.ellipse((SAFE_CX - r_outer + 18, cy - r_outer + 18, SAFE_CX + r_outer - 18, cy + r_outer - 18), outline=GOLD + (int(120 * p_in),), width=2)
    for k in range(16):
        ang = t * 0.45 + k * (2 * math.pi / 16)
        px = SAFE_CX + math.cos(ang) * (r_outer + 1)
        py = cy + math.sin(ang) * (r_outer + 1)
        col = GOLD_BRIGHT if k % 2 == 0 else CHAMPAGNE
        d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=col + (int(235 * p_in),))

    if logo:
        ov.alpha_composite(logo, (SAFE_CX - logo.width // 2, cy - 135))
    _draw_mixed(d, SAFE_CX, cy + 4, "Yummy Mithila", 48, GOLD_BRIGHT, latin_font="FredokaOne-Regular.ttf", anchor_center=True, shadow=True)
    _draw_mixed(d, SAFE_CX, cy + 72, "Cheers to 2027", 25, CREAM, anchor_center=True)
    _draw_mixed(d, SAFE_CX, cy + 114, "Happy New Year!", 28, GOLD, latin_font="FredokaOne-Regular.ttf", anchor_center=True)


def _render_newyear_cover(hero_path: str, badge: str, title: str, sub: str, out_path: str, logo_sm: Image.Image | None) -> None:
    """High-CTR full-bleed cover with the New Year model portrait BIG, bright, and unobstructed."""
    src = ImageOps.exif_transpose(Image.open(hero_path)).convert("RGB")
    iw, ih = src.size
    tr, ir = W / H, iw / ih
    nw, nh = (int(ih * tr), ih) if ir > tr else (iw, int(iw / tr))
    zoom = 1.06
    zw, zh = max(10, int(nw / zoom)), max(10, int(nh / zoom))
    left = (iw - zw) // 2
    top = max(0, min(ih - zh, int((ih - zh) * 0.14)))
    base = src.crop((left, top, left + zw, top + zh)).resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")

    grad = Image.new("RGBA", (1, H), (0, 0, 0, 0))
    gp = grad.load()
    stops = [(0.0, 24), (0.40, 10), (0.52, 86), (0.66, 202), (0.84, 234), (1.0, 246)]
    for y in range(H):
        yf = y / max(1, H - 1)
        alpha = stops[-1][1]
        for i in range(len(stops) - 1):
            y0, a0 = stops[i]
            y1, a1 = stops[i + 1]
            if y0 <= yf <= y1:
                alpha = int(a0 + (a1 - a0) * ((yf - y0) / max(1e-6, y1 - y0)))
                break
        gp[0, y] = (10, 14, 24, alpha)
    canvas = Image.alpha_composite(base, grad.resize((W, H), Image.Resampling.BILINEAR))
    d = ImageDraw.Draw(canvas)

    bsz = _fit_size(d, badge, 420, 24, 18)
    bw = int(_measure_mixed(d, badge, bsz)) + 44
    bx = (W - bw) // 2
    by = 924
    d.rounded_rectangle((bx, by, bx + bw, by + 50), radius=25, fill=NAVY_DEEP + (235,), outline=GOLD_BRIGHT + (225,), width=2)
    _draw_mixed(d, W / 2, by + 11, badge, bsz, GOLD_BRIGHT, anchor_center=True)

    ty = 1002
    for line in title.split("\n"):
        tsz = _fit_size(d, line, 900, 84, 48, latin_font="FredokaOne-Regular.ttf")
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


def _mix_audio_and_encode(frames_dir: str, music_wav: str, vo_wav: str | None, duration_sec: float, out_mp4: str) -> None:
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
            "-stream_loop", "-1", "-i", music_wav,
            "-i", vo_wav,
            "-filter_complex", fc,
            "-map", "0:v", "-map", "[aout]",
            "-t", f"{duration_sec:.2f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            out_mp4,
        ]
    else:
        raise RuntimeError("Refusing to encode New Year video without verified Gemini voiceover.")
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


# ---------------------------------------------------------------------------
# 4. Story & Reel Renderers
# ---------------------------------------------------------------------------

def render_newyear_story(slot_key: str) -> dict:
    cfg = SLOTS[slot_key]
    os.makedirs(PUBLISHED_DIR, exist_ok=True)
    out_mp4 = os.path.join(PUBLISHED_DIR, cfg["out_mp4"])
    out_cover = os.path.join(PUBLISHED_DIR, cfg["out_cover"])
    logo_sm = _prepare_logo(54)
    logo_lg = _prepare_logo(122)
    hero_path = os.path.join(PACKAGING_DIR, cfg["hero_img"])
    bokeh = _make_bokeh(18, seed=hash(slot_key) % 9999)
    confetti = _make_confetti(42, seed=hash(slot_key) % 7777)
    sparkles = _make_sparkles(26, seed=hash(slot_key) % 5555)
    beats = cfg["beats"]

    with tempfile.TemporaryDirectory() as tmp:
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
        duration_sec = max(14.0, min(26.0, vo_data["total_duration"]))
        vo_provider = vo_data.get("provider", "unknown")

        music_wav = synthesize_newyear_music(os.path.join(tmp, "music.wav"), melody=cfg["melody"], duration_sec=duration_sec + 1.0)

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
            mid = total_frames // 2
            im0 = Image.open(broll_clips[0][fi]).convert("RGBA")
            if fi < mid - fade_f // 2:
                base = im0
            elif fi > mid + fade_f // 2:
                base = Image.open(broll_clips[1][fi]).convert("RGBA")
            else:
                alpha = (fi - (mid - fade_f // 2)) / max(1, fade_f)
                base = Image.blend(im0, Image.open(broll_clips[1][fi]).convert("RGBA"), alpha)

            base = _draw_scrim(base, top_a=100, bottom_a=165)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            _draw_bokeh(ov, bokeh, t)
            _draw_confetti(ov, confetti, t)
            _draw_sparkles(ov, sparkles, t)
            _draw_subtle_brand_bar(ov, logo_sm, cfg["badge"])

            if fi < b1_end:
                p = _ease_out(fi / max(1, int(FPS * 0.85)))
                _draw_glass_lower_third(ov, beats[0]["title"], beats[0]["sub"], p, y_base=690)
            elif fi < b2_end:
                lf = fi - b1_end
                span = max(1, b2_end - b1_end)
                p = _ease_out(lf / max(1, int(FPS * 0.70)))
                zoom = 1.0 + 0.10 * (lf / span)
                bob = math.sin(t * 2.1) * 9
                card = _prepare_portrait_frame(hero_path, 520, 590, zoom=zoom)
                cy_pos = int(410 + (1 - p) * 52 + bob)
                hd = ImageDraw.Draw(ov)
                hr = 268 + int(14 * math.sin(t * 2.8))
                hd.ellipse((SAFE_CX - hr, cy_pos + card.height // 2 - hr, SAFE_CX + hr, cy_pos + card.height // 2 + hr), fill=GOLD + (32,), outline=GOLD_BRIGHT + (115,), width=3)
                ov.alpha_composite(card, (SAFE_CX - card.width // 2, cy_pos))
                _draw_glass_lower_third(ov, beats[1]["title"], beats[1]["sub"], p, y_base=1105)
            else:
                lf = fi - b2_end
                p = _ease_out(lf / max(1, int(FPS * 0.75)))
                _draw_crest_finale(ov, logo_lg, t, p)
                _draw_glass_lower_third(ov, beats[2]["title"], beats[2]["sub"], p, y_base=1145)

            Image.alpha_composite(base, ov).convert("RGB").save(os.path.join(frames_dir, f"frame_{fi:04d}.jpg"), "JPEG", quality=90)

        _render_newyear_cover(hero_path, cfg["badge"], beats[0]["title"], beats[2]["sub"], out_cover, logo_sm)
        _mix_audio_and_encode(frames_dir, music_wav, vo_wav, duration_sec, out_mp4)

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


def render_newyear_reel(slot_key: str) -> dict:
    cfg = SLOTS[slot_key]
    os.makedirs(PUBLISHED_DIR, exist_ok=True)
    out_mp4 = os.path.join(PUBLISHED_DIR, cfg["out_mp4"])
    out_cover = os.path.join(PUBLISHED_DIR, cfg["out_cover"])
    logo_sm = _prepare_logo(54)
    logo_lg = _prepare_logo(122)
    bokeh = _make_bokeh(20, seed=hash(slot_key) % 9999)
    confetti = _make_confetti(46, seed=hash(slot_key) % 7777)
    sparkles = _make_sparkles(28, seed=hash(slot_key) % 5555)
    scenes = cfg["scenes"]

    with tempfile.TemporaryDirectory() as tmp:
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

        music_wav = synthesize_newyear_music(os.path.join(tmp, "music.wav"), melody=cfg["melody"], duration_sec=duration_sec + 1.0)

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
                base = _draw_scrim(Image.open(sc_frames[lf]).convert("RGBA"), top_a=100, bottom_a=165)

                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                _draw_bokeh(ov, bokeh, gt)
                _draw_confetti(ov, confetti, gt)
                _draw_sparkles(ov, sparkles, gt)
                _draw_subtle_brand_bar(ov, logo_sm, sc["badge"])

                mode = sc["mode"]
                if mode == "full_broll":
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, y_base=690)
                elif mode == "morning_portrait":
                    zoom = 1.0 + 0.10 * (lf / max(1, n_frames))
                    card_p = _prepare_portrait_frame(os.path.join(PACKAGING_DIR, cfg["hero_img"]), 505, 575, zoom=zoom)
                    sy_pos = int(405 + (1 - p) * 52 + math.sin(gt * 2.1) * 9)
                    hd = ImageDraw.Draw(ov)
                    hr = 262 + int(12 * math.sin(gt * 2.8))
                    hd.ellipse((SAFE_CX - hr, sy_pos + card_p.height // 2 - hr, SAFE_CX + hr, sy_pos + card_p.height // 2 + hr), fill=GOLD + (32,), outline=GOLD_BRIGHT + (110,), width=3)
                    ov.alpha_composite(card_p, (SAFE_CX - card_p.width // 2, sy_pos))
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, y_base=1105)
                elif mode == "dual_showcase":
                    zoom = 1.0 + 0.08 * (lf / max(1, n_frames))
                    c1 = _prepare_portrait_frame(os.path.join(PACKAGING_DIR, cfg["hero_img_2"]), 375, 445, zoom=zoom)
                    c2 = _prepare_portrait_frame(os.path.join(PACKAGING_DIR, cfg["hero_jar"]), 355, 445, zoom=zoom)
                    y_off = int((1 - p) * 52)
                    ov.alpha_composite(c1, (SAFE_LEFT - 8, int(430 + math.sin(gt * 2.2) * 8 + y_off)))
                    ov.alpha_composite(c2, (SAFE_RIGHT - c2.width + 8, int(475 + math.sin(gt * 2.2 + 1.1) * 8 + y_off)))
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, y_base=1105)
                else:
                    _draw_crest_finale(ov, logo_lg, gt, p)
                    _draw_glass_lower_third(ov, sc["title"], sc["sub"], p, y_base=1145)

                Image.alpha_composite(base, ov).convert("RGB").save(os.path.join(frames_dir, f"frame_{global_fi:04d}.jpg"), "JPEG", quality=90)
                global_fi += 1

        _render_newyear_cover(
            os.path.join(PACKAGING_DIR, cfg["hero_img"]),
            cfg["badge"],
            cfg["cover_title"],
            cfg["cover_sub"],
            out_cover,
            logo_sm,
        )
        total_dur = global_fi / FPS
        _mix_audio_and_encode(frames_dir, music_wav, vo_wav, total_dur, out_mp4)

    caption = cfg["caption"]
    if any(str(s).startswith("coverr-vid:") for s in stock_ids):
        caption = f"{caption}\n\nVideos by Coverr (coverr.co)"
    return {
        "slot": slot_key,
        "mode": "post",
        "headline": cfg["title"],
        "media_rel_path": os.path.relpath(out_mp4, ROOT).replace("\\", "/"),
        "cover_rel_path": os.path.relpath(out_cover, ROOT).replace("\\", "/"),
        "caption": caption,
        "first_comment": cfg.get("first_comment"),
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
    marker = f"New Year Special ({slot_key})"
    for bucket in ("posts", "stories"):
        for item in hist.get(bucket, []):
            if item.get("theme") == marker and item.get("date") in ("2026-12-31", "2027-01-01"):
                return True
    return False


def resolve_slot(arg: str) -> str:
    if arg and arg != "auto":
        return arg
    now = datetime.datetime.now(IST)
    d = now.strftime("%Y-%m-%d")
    if d == "2026-12-31":
        return "story_nye_morning" if now.hour < 15 else "story_nye_evening"
    if d == "2027-01-01":
        if now.hour < 10:
            return "reel_newyear_morning"
        if now.hour < 14:
            return "story_newyear_morning"
        return "reel_newyear_swap"
    raise RuntimeError(f"Auto slot is only scheduled for 2026-12-31 and 2027-01-01 (got {d}). Pass --slot explicitly.")


def wait_until_slot(slot_key: str, lead_seconds: int = 45) -> None:
    cfg = SLOTS[slot_key]
    now = datetime.datetime.now(IST)
    hh, mm = [int(x) for x in cfg["target_ist"].split(":")]
    target_dt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if now.strftime("%Y-%m-%d") != cfg["target_date"]:
        print(f"[newyear] Current date {now.strftime('%Y-%m-%d')} != {cfg['target_date']}; publishing immediately.")
        return
    release_dt = target_dt - datetime.timedelta(seconds=lead_seconds)
    wait_s = (release_dt - now).total_seconds()
    if wait_s <= 0 or wait_s > 5400:
        print(f"[newyear] Publishing right away (wait_s={wait_s:.0f}).")
        return
    m, s = divmod(int(wait_s), 60)
    print(f"[newyear] Holding {m}m {s}s until {release_dt.strftime('%H:%M:%S IST')} (target {cfg['target_ist']} IST)...")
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
    if meta["mode"] == "post" and ig_media_id and meta.get("first_comment"):
        post_first_comment(ig_media_id, meta["first_comment"])

    os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
    hist = {"posts": [], "stories": [], "used_stock_urls": []}
    if os.path.exists(HISTORY_PATH):
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            hist = json.load(f)
    bucket = "posts" if meta["mode"] == "post" else "stories"
    hist.setdefault(bucket, []).append({
        "date": meta["date"],
        "theme": f"New Year Special ({slot_key})",
        "headline": meta["headline"],
        "ig_media_id": ig_media_id,
        "vo_provider": meta.get("vo_provider"),
    })
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2, ensure_ascii=False)
    print(f"[newyear] Published {slot_key} -> IG Media ID: {ig_media_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Yummy Mithila New Year 2027 Campaign")
    parser.add_argument(
        "--slot",
        choices=["auto", *SLOTS.keys()],
        default="auto",
    )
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
            print(f"[newyear] {e}")
            raise SystemExit(1)
        raise

    if args.check_only:
        if not args.force and is_slot_already_published(slot_key):
            print(f"[newyear] Slot {slot_key} already published; skipping.")
            raise SystemExit(1)
        print(f"[newyear] Slot {slot_key} ready to run.")
        return

    if args.wait_only:
        if not args.no_wait:
            wait_until_slot(slot_key)
        return
    if args.publish_only:
        publish_slot(slot_key)
        return

    meta = render_newyear_reel(slot_key) if SLOTS[slot_key]["mode"] == "post" else render_newyear_story(slot_key)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(f"[newyear] Prepared {slot_key}: {meta['media_rel_path']} ({meta['duration']}s | VO: {meta['vo_provider']} | stock: {len(meta['stock_ids'])})")


if __name__ == "__main__":
    main()
