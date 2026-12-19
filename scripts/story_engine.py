"""
Multi-Layout 20-Second Instagram Story Engine (v2) for Yummy Mithila.
- 4 completely distinct rotating layouts & color palettes so every consecutive Story
  (11 AM morning vs 8:30 PM evening, and day to day) looks fresh and designed:
    0) Botanical Journal  — Sunlit ivory paper, sage green, serif editorial + Polaroid cards
    1) Cinema Gold        — Dark espresso full-bleed video/photo + warm gold glass cards
    2) Terracotta Split   — Warm clay top media frame + curved cream editorial bottom sheet
    3) Royal Indigo Pop   — High-contrast indigo poster + saffron accent stripe & crisp cards
- Supports real royalty-free Coverr HD MP4 B-roll videos AND Unsplash HD photos
- Honest engaging Beat 1 prompt cards (no fake pre-filled 80%/85% poll bars)
- Clean Beat 4 Flipkart card with NO raw unclickable dl.flipkart.com/s/... URL strings
- Strict Instagram Stories Safe-Zone compliance (y=260..1560, x=72..1008)
- Strictly ZERO AI watermarks
"""
import math
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from ensure_fonts import ensure_fonts

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")
FLIPKART_PATH = os.path.join(ROOT, "assets", "brand", "flipkart_logo.png")

W, H = 1080, 1920

# Instagram Stories Safe Zone
SAFE_TOP = 260
SAFE_BOTTOM = 1560
SAFE_LEFT = 72
SAFE_RIGHT = W - 72
SAFE_W = SAFE_RIGHT - SAFE_LEFT  # 936px

WHITE = (255, 255, 255)

STORY_LAYOUTS = [
    {
        "id": "botanical",
        "name": "Botanical Journal",
        "bg": (247, 243, 234),
        "accent": (34, 82, 58),
        "secondary": (206, 98, 48),
        "soft": (224, 237, 229),
        "warm": (246, 232, 206),
        "ink": (32, 30, 27),
        "muted": (104, 98, 90),
        "card_bg": (255, 255, 255),
        "pill_text": (255, 255, 255),
        "beat1_badge": "DAILY THOUGHT",
        "beat2_badge": "WHY MAKHANA",
        "beat3_badge": "REAL INGREDIENTS",
        "beat4_badge": "SHOP FLIPKART",
        "pills": ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"],
        "benefit_chips": ["Light & Airy", "Plant Protein", "Zero Palm Oil"],
    },
    {
        "id": "cinema",
        "name": "Cinema Gold",
        "bg": (20, 18, 15),
        "accent": (242, 194, 78),
        "secondary": (232, 122, 68),
        "soft": (44, 38, 30),
        "warm": (58, 48, 34),
        "ink": (250, 246, 238),
        "muted": (205, 198, 184),
        "card_bg": (34, 29, 24),
        "pill_text": (22, 18, 14),
        "beat1_badge": "HONEST QUESTION",
        "beat2_badge": "THE BETTER SWAP",
        "beat3_badge": "MITHILA CRUNCH",
        "beat4_badge": "ORDER DIRECT",
        "pills": ["Zero Palm Oil", "Small-Batch Roasted", "Bold Indian Spices"],
        "benefit_chips": ["Roasted Not Fried", "Low Calorie", "Easy Digestion"],
    },
    {
        "id": "split",
        "name": "Terracotta Split",
        "bg": (252, 246, 238),
        "accent": (184, 79, 42),
        "secondary": (36, 78, 56),
        "soft": (247, 229, 218),
        "warm": (236, 224, 210),
        "ink": (34, 28, 25),
        "muted": (110, 96, 88),
        "card_bg": (255, 255, 255),
        "pill_text": (255, 255, 255),
        "beat1_badge": "SNACK CHECK",
        "beat2_badge": "WHY IT WINS",
        "beat3_badge": "STRAIGHT FROM HOME",
        "beat4_badge": "GET THE LINK",
        "pills": ["Light & Crispy", "Roasted, Never Fried", "Fresh Packed Jars"],
        "benefit_chips": ["High Fiber", "Gluten Free", "No Sugar Crash"],
    },
    {
        "id": "indigo",
        "name": "Royal Indigo Pop",
        "bg": (25, 34, 62),
        "accent": (244, 176, 60),
        "secondary": (112, 212, 168),
        "soft": (40, 52, 92),
        "warm": (52, 66, 114),
        "ink": (248, 249, 252),
        "muted": (196, 206, 228),
        "card_bg": (34, 46, 82),
        "pill_text": (20, 24, 38),
        "beat1_badge": "REAL TALK",
        "beat2_badge": "SMART NUTRITION",
        "beat3_badge": "ZERO COMPROMISE",
        "beat4_badge": "DM FOR LINKS",
        "pills": ["High-Fiber Fox Nuts", "Clean Spice Blend", "Family Approved"],
        "benefit_chips": ["Low GI Energy", "Rich In Calcium", "Zero Junk"],
    },
]


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _prog(t: float, start: float, dur: float) -> float:
    return _ease_out((t - start) / max(0.01, dur))


def _load_font(path: str | None, size: int) -> ImageFont.FreeTypeFont:
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def _fit_font(font_path: str | None, text: str, max_w: int, start_size: int, min_size: int = 22) -> ImageFont.FreeTypeFont:
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for sz in range(start_size, min_size - 1, -2):
        f = _load_font(font_path, sz)
        bb = dummy.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
    return _load_font(font_path, min_size)


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_w: int, draw: ImageDraw.ImageDraw) -> list[str]:
    words = text.split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        bb = draw.textbbox((0, 0), test, font=font)
        if (bb[2] - bb[0]) <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def _trim(img: Image.Image) -> Image.Image:
    b = img.getbbox()
    return img.crop(b) if b else img


def _crop_cover(img: Image.Image, tw: int, th: int, zoom: float = 1.0, y_bias: float = 0.45) -> Image.Image:
    iw, ih = img.size
    tr = tw / th
    ir = iw / ih
    if ir > tr:
        nh, nw = ih, int(ih * tr)
    else:
        nw, nh = iw, int(iw / tr)
    zw, zh = max(10, int(nw / zoom)), max(10, int(nh / zoom))
    left = (iw - zw) // 2
    top = max(0, min(ih - zh, int((ih - zh) * y_bias)))
    return img.crop((left, top, left + zw, top + zh)).resize((tw, th), Image.Resampling.LANCZOS)


def _rounded_mask(w: int, h: int, r: int) -> Image.Image:
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), radius=r, fill=255)
    return m


def _make_vertical_scrim(w: int, h: int, color: tuple, stops: list[tuple[float, int]]) -> Image.Image:
    strip = Image.new("RGBA", (1, h), (0, 0, 0, 0))
    px = strip.load()
    for y in range(h):
        yf = y / max(1, h - 1)
        alpha = stops[-1][1]
        for i in range(len(stops) - 1):
            y0, a0 = stops[i]
            y1, a1 = stops[i + 1]
            if y0 <= yf <= y1:
                frac = (yf - y0) / max(1e-6, y1 - y0)
                alpha = int(a0 + (a1 - a0) * frac)
                break
        px[0, y] = (color[0], color[1], color[2], max(0, min(255, alpha)))
    return strip.resize((w, h), Image.Resampling.BILINEAR)


def _extract_video_frames(video_path: str, out_dir: str, fps: int, max_sec: float, tw: int = W, th: int = H) -> list[str]:
    """Decode a royalty-free Coverr MP4 clip into center-cropped vertical JPEG frames."""
    os.makedirs(out_dir, exist_ok=True)
    vf = (
        f"fps={fps},"
        f"scale={tw}:{th}:force_original_aspect_ratio=increase,"
        f"crop={tw}:{th}"
    )
    pattern = os.path.join(out_dir, "sbroll_%04d.jpg")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", video_path,
            "-t", f"{max_sec:.2f}",
            "-vf", vf,
            "-q:v", "4",
            pattern,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    return sorted(
        os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("sbroll_") and f.endswith(".jpg")
    )


def _prepare_flipkart(max_w: int, max_h: int) -> Image.Image | None:
    if not os.path.exists(FLIPKART_PATH):
        return None
    fk = Image.open(FLIPKART_PATH).convert("RGBA")
    cleaned = [
        (255, 255, 255, 0) if (r > 240 and g > 240 and b > 240) else (r, g, b, a)
        for r, g, b, a in fk.getdata()
    ]
    fk.putdata(cleaned)
    fk = _trim(fk)
    fk.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    return fk


def _prepare_logo(size: int) -> Image.Image | None:
    if not os.path.exists(LOGO_PATH):
        return None
    lg = _trim(Image.open(LOGO_PATH).convert("RGBA"))
    lg.thumbnail((size, size), Image.Resampling.LANCZOS)
    return lg


def _make_base_canvas(layout: dict) -> Image.Image:
    lid = layout["id"]
    bg = Image.new("RGBA", (W, H), layout["bg"] + (255,))
    d = ImageDraw.Draw(bg)
    if lid == "botanical":
        d.ellipse((-180, -140, 520, 520), fill=layout["soft"] + (165,))
        d.ellipse((640, 1280, 1280, 1980), fill=layout["warm"] + (180,))
        d.ellipse((740, 130, 1180, 570), fill=(246, 232, 206, 130))
    elif lid == "cinema":
        # Subtle warm radial halo behind top/bottom
        d.ellipse((-220, -120, 620, 620), fill=(72, 54, 28, 70))
        d.ellipse((520, 1180, 1320, 1980), fill=(62, 34, 22, 75))
    elif lid == "split":
        d.rectangle((0, 0, W, 940), fill=layout["accent"] + (255,))
        d.rounded_rectangle((-40, 880, W + 40, H + 40), radius=64, fill=layout["bg"] + (255,))
    elif lid == "indigo":
        # Bold left vertical saffron stripe + crisp diagonal polygon accent
        d.rectangle((0, 0, 26, H), fill=layout["accent"] + (255,))
        d.polygon([(W, 0), (W - 340, 0), (W, 420)], fill=layout["warm"] + (255,))
        d.ellipse((660, 1320, 1240, 1920), fill=layout["soft"] + (185,))
    return bg


def _make_framed_media(
    img: Image.Image,
    mw: int,
    mh: int,
    caption: str,
    font: ImageFont.FreeTypeFont,
    style: str = "polaroid",
    angle: float = 0.0,
    accent: tuple = (34, 82, 58),
    zoom: float = 1.0,
    y_bias: float = 0.45,
) -> Image.Image:
    crop = _crop_cover(img, mw, mh, zoom=zoom, y_bias=y_bias).convert("RGBA")
    if style == "polaroid":
        pad, bot = 22, 72
        fw, fh = mw + pad * 2, mh + pad + bot
        card = Image.new("RGBA", (fw + 44, fh + 44), (0, 0, 0, 0))
        shadow = Image.new("RGBA", (fw + 44, fh + 44), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((26, 30, 26 + fw, 30 + fh), radius=16, fill=(38, 32, 26, 62))
        card.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((22, 22, 22 + fw, 22 + fh), radius=16, fill=WHITE + (255,), outline=(228, 222, 210, 255), width=2)
        card.paste(crop, (22 + pad, 22 + pad), _rounded_mask(mw, mh, 10))
        if caption:
            bb = cd.textbbox((0, 0), caption, font=font)
            cd.text((22 + (fw - (bb[2] - bb[0])) // 2, 22 + pad + mh + 20), caption, font=font, fill=(100, 94, 86))
        if abs(angle) > 0.1:
            card = card.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        return card

    # Poster / Indigo crisp offset frame
    pad = 12
    fw, fh = mw + pad * 2, mh + pad * 2
    card = Image.new("RGBA", (fw + 28, fh + 28), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((18, 18, 18 + fw, 18 + fh), radius=24, fill=accent + (255,))
    cd.rounded_rectangle((6, 6, 6 + fw, 6 + fh), radius=24, fill=WHITE + (255,))
    card.paste(crop, (6 + pad, 6 + pad), _rounded_mask(mw, mh, 16))
    return card


def _draw_header(canvas: Image.Image, layout: dict, pill_text: str, beat_idx: int, fonts: dict, logo_sm: Image.Image | None):
    d = ImageDraw.Draw(canvas)
    f_pill = _load_font(fonts["sans_bold"], 23)
    y = SAFE_TOP + 8
    x = SAFE_LEFT

    if logo_sm:
        d.ellipse((x - 4, y - 6, x + logo_sm.width + 4, y + logo_sm.height + 2), fill=WHITE + (248,))
        canvas.alpha_composite(logo_sm, (x, y - 2))
        x += logo_sm.width + 16

    txt = pill_text.upper()
    tb = d.textbbox((0, 0), txt, font=f_pill)
    pw = (tb[2] - tb[0]) + 34
    pill_fill = WHITE if layout["id"] == "split" and beat_idx in (0, 1, 2) else layout["accent"]
    pill_fg = layout["accent"] if (layout["id"] == "split" and beat_idx in (0, 1, 2)) else layout["pill_text"]
    d.rounded_rectangle((x, y, x + pw, y + 46), radius=23, fill=pill_fill)
    d.text((x + 17, y + 11), txt, font=f_pill, fill=pill_fg)

    # Progress bars (dash style for dark/indigo, dot style for light/split)
    if layout["id"] in ("cinema", "indigo"):
        bw, gap = 28, 10
        sx = SAFE_RIGHT - (4 * bw + 3 * gap)
        for i in range(4):
            col = layout["accent"] if i == beat_idx else ((96, 90, 82) if layout["id"] == "cinema" else (96, 110, 148))
            d.rounded_rectangle((sx + i * (bw + gap), y + 19, sx + i * (bw + gap) + bw, y + 27), radius=4, fill=col)
    else:
        gap = 22
        sx = SAFE_RIGHT - (4 * gap)
        for i in range(4):
            cx, cy = sx + i * gap, y + 23
            r = 8 if i == beat_idx else 6
            col = (WHITE if (layout["id"] == "split" and beat_idx in (0, 1, 2)) else layout["accent"]) if i == beat_idx else (200, 192, 180)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)


def render_morning_story(
    story_data: dict,
    jar_image_path: str,
    stock_image_path: str | None,
    output_dir: str,
    story_media: dict | None = None,
    story_index: int = 0,
    music_path: str | None = None,
    voiceover_path: str | None = None,
    beat_windows: list[dict] | None = None,
    duration_sec: float = 20.0,
    fps: int = 30,
) -> dict:
    """Render a 20-second Story MP4 using one of 4 distinct rotating layouts + live B-roll video support."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()

    layout = STORY_LAYOUTS[story_index % len(STORY_LAYOUTS)]
    lid = layout["id"]
    is_dark = lid in ("cinema", "indigo")

    jar_img = ImageOps.exif_transpose(Image.open(jar_image_path)).convert("RGB")
    fallback_stock = stock_image_path
    if story_media and story_media.get("type") == "image" and story_media.get("path"):
        fallback_stock = story_media["path"]
    stock_img = (
        ImageOps.exif_transpose(Image.open(fallback_stock)).convert("RGB")
        if fallback_stock and os.path.exists(fallback_stock)
        else jar_img
    )
    logo_sm = _prepare_logo(52)
    logo_lg = _prepare_logo(150)
    fk_logo = _prepare_flipkart(180, 60)
    base_bg = _make_base_canvas(layout)

    scrim_cinema = _make_vertical_scrim(
        W, H, (14, 12, 10),
        [(0.0, 175), (0.28, 125), (0.55, 195), (0.82, 238), (1.0, 250)],
    )
    scrim_top_dark = _make_vertical_scrim(
        W, H, (14, 12, 10),
        [(0.0, 130), (0.25, 35), (0.50, 55), (0.55, 0), (1.0, 0)],
    )

    f_serif_xl = _load_font(fonts["serif_bold"], 64)
    f_serif_lg = _load_font(fonts["serif_bold"], 54)
    f_sans_xl = _load_font(fonts["sans_bold"], 60)
    f_sans_bold = _load_font(fonts["sans_bold"], 33)
    f_sans_semi = _load_font(fonts["sans_semibold"], 27)
    f_sans_med = _load_font(fonts["sans_medium"], 25)
    f_cap = _load_font(fonts["sans_semibold"], 23)

    beat_dur = duration_sec / 4.0
    is_model_shot = os.path.basename(jar_image_path) in ("ym_pack_01.png", "ym_model_02.jpg", "ym_pack_24.jpg")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Pre-extract Coverr B-roll MP4 frames if provided
        broll_frames: list[str] = []
        if story_media and story_media.get("type") == "video" and story_media.get("path") and os.path.exists(story_media["path"]):
            try:
                broll_frames = _extract_video_frames(
                    story_media["path"],
                    os.path.join(tmpdir, "broll"),
                    fps=fps,
                    max_sec=min(12.0, duration_sec),
                    tw=W,
                    th=H,
                )
            except Exception as e:
                print(f"[story_engine] Story video B-roll extract fallback to still image: {e}")

        def _get_media_frame(t: float, tw: int, th: int, zoom: float = 1.0, y_bias: float = 0.45) -> Image.Image:
            if broll_frames:
                fidx = int(t * fps) % len(broll_frames)
                im = Image.open(broll_frames[fidx]).convert("RGB")
                return _crop_cover(im, tw, th, zoom=1.0, y_bias=y_bias) if (tw != W or th != H) else im
            return _crop_cover(stock_img, tw, th, zoom=zoom, y_bias=y_bias)

        def _draw_cta_card(canvas: Image.Image, d: ImageDraw.ImageDraw, lt: float, y_card: int):
            pulse = 1.0 + 0.018 * math.sin(lt * 6.0)
            cw = int(800 * pulse)
            ch = 160
            cx = (W - cw) // 2
            cy = y_card
            card_bg = WHITE if not is_dark else (255, 255, 255)
            d.rounded_rectangle((cx + 6, cy + 9, cx + cw + 6, cy + ch + 9), radius=30, fill=(0, 0, 0, 58 if is_dark else 32))
            d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=30, fill=card_bg, outline=layout["accent"], width=3)
            if fk_logo:
                canvas.alpha_composite(fk_logo, (cx + cw - fk_logo.width - 34, cy + (ch - fk_logo.height) // 2))
            d.text((cx + 38, cy + 34), "Buy on Flipkart", font=_load_font(fonts["sans_bold"], 40), fill=(26, 46, 36) if lid == "botanical" else (24, 24, 28))
            d.text((cx + 38, cy + 90), "Search 'Yummy Mithila'", font=f_sans_semi, fill=(196, 86, 42))

        def _draw_reply_box(d: ImageDraw.ImageDraw, y_box: int):
            box_fill = layout["soft"] if not is_dark else layout["card_bg"]
            outline_col = layout["accent"] if is_dark else None
            d.rounded_rectangle(
                (SAFE_LEFT + 28, y_box, SAFE_RIGHT - 28, y_box + 148),
                radius=28,
                fill=box_fill,
                outline=outline_col,
                width=2 if outline_col else 0,
            )
            r1 = "Reply anything below"
            r2 = "and we'll DM all 4 Flipkart links instantly"
            b1 = d.textbbox((0, 0), r1, font=f_sans_bold)
            b2 = d.textbbox((0, 0), r2, font=f_sans_med)
            d.text(((W - (b1[2] - b1[0])) // 2, y_box + 26), r1, font=f_sans_bold, fill=layout["accent"])
            d.text(((W - (b2[2] - b2[0])) // 2, y_box + 78), r2, font=f_sans_med, fill=layout["ink"])

            # Clean featured flavour name — NO ugly unclickable dl.flipkart.com/s/... URL!
            feat = story_data.get("featured_product") or {}
            feat_lbl = feat.get("label", "").strip()
            if feat_lbl:
                line = f"Today's Pick: {feat_lbl}"
                f_ft = _fit_font(fonts["sans_bold"], line, SAFE_W - 20, 28, 21)
                fb = d.textbbox((0, 0), line, font=f_ft)
                col_pick = layout["secondary"] if not is_dark else layout["accent"]
                d.text(((W - (fb[2] - fb[0])) // 2, y_box + 178), line, font=f_ft, fill=col_pick)
            else:
                handle = "@yummymithila  •  yummymithila.com"
                hb = d.textbbox((0, 0), handle, font=f_cap)
                d.text(((W - (hb[2] - hb[0])) // 2, y_box + 180), handle, font=f_cap, fill=layout["muted"])

        def render_frame(t: float) -> Image.Image:
            if beat_windows and len(beat_windows) >= 4:
                beat = 3
                for i_w, w in enumerate(beat_windows[:4]):
                    if t < w["end"]:
                        beat = i_w
                        break
                lt = max(0.0, t - beat_windows[beat]["start"])
                cur_beat_dur = max(0.1, beat_windows[beat]["duration"])
            else:
                beat = min(3, int(t // beat_dur))
                lt = t - beat * beat_dur
                cur_beat_dur = beat_dur

            canvas = base_bg.copy()

            # Cinema Gold uses full-bleed animated Coverr video / Unsplash photo behind Beats 1 & 2
            if lid == "cinema" and beat in (0, 1):
                bg_vid = _get_media_frame(t, W, H, zoom=1.02 + 0.06 * (lt / cur_beat_dur), y_bias=0.45).convert("RGBA")
                canvas.paste(bg_vid, (0, 0))
                canvas.alpha_composite(scrim_cinema, (0, 0))

            # Terracotta Split puts live video / photo cleanly in the top half of Beats 1 & 2
            if lid == "split" and beat in (0, 1):
                top_media = _get_media_frame(t, W, 930, zoom=1.02 + 0.06 * (lt / cur_beat_dur), y_bias=0.42).convert("RGBA")
                canvas.paste(top_media, (0, 0))
                canvas.alpha_composite(scrim_top_dark, (0, 0))
                ImageDraw.Draw(canvas).rounded_rectangle((-40, 880, W + 40, H + 40), radius=64, fill=layout["bg"] + (255,))

            d = ImageDraw.Draw(canvas)

            # ── BEAT 1: PURE CURIOSITY HOOK (NO fake A/B polls, NO pre-selected B, NO hard sell!) ──
            if beat == 0:
                _draw_header(canvas, layout, story_data.get("eyebrow", layout["beat1_badge"]), 0, fonts, logo_sm)
                p1 = _prog(lt, 0.05, 0.42)
                p2 = _prog(lt, 0.38, 0.42)
                p3 = _prog(lt, 0.85, 0.40)
                q_head = story_data.get("poll_question", "What's really inside your everyday snack?")
                subnote = story_data.get("hook_subnote") or story_data.get("poll_subnote", "Most homes still grab something deep-fried.")
                cue_txt = story_data.get("hook_cue", "Why roasted fox nuts change everything  >>").replace("→", ">>")

                if lid == "split":
                    f_q = _fit_font(fonts["serif_bold"], q_head, SAFE_W - 24, 62, 42)
                    y = 970 + int(24 * (1 - p1))
                    for ln in _wrap_text(q_head, f_q, SAFE_W - 24, d)[:3]:
                        lb = d.textbbox((0, 0), ln, font=f_q)
                        d.text(((W - (lb[2] - lb[0])) // 2, y), ln, font=f_q, fill=layout["ink"])
                        y += 72
                    d.rounded_rectangle((W // 2 - 64, y + 18, W // 2 + 64, y + 25), radius=4, fill=layout["accent"])
                    if p2 > 0.05:
                        y_s = y + 54 + int(16 * (1 - p2))
                        f_s = _fit_font(fonts["sans_medium"], subnote, SAFE_W - 50, 32, 24)
                        for ln in _wrap_text(subnote, f_s, SAFE_W - 50, d)[:2]:
                            sb = d.textbbox((0, 0), ln, font=f_s)
                            d.text(((W - (sb[2] - sb[0])) // 2, y_s), ln, font=f_s, fill=layout["muted"])
                            y_s += 44
                    if p3 > 0.05:
                        f_c = _fit_font(fonts["sans_bold"], cue_txt, SAFE_W - 40, 26, 20)
                        cb = d.textbbox((0, 0), cue_txt, font=f_c)
                        d.text(((W - (cb[2] - cb[0])) // 2, 1410), cue_txt, font=f_c, fill=layout["accent"])
                elif lid == "cinema":
                    f_q = _fit_font(fonts["serif_bold"], q_head, SAFE_W - 36, 78, 48)
                    y = 650 + int(28 * (1 - p1))
                    for ln in _wrap_text(q_head, f_q, SAFE_W - 36, d)[:3]:
                        d.text((SAFE_LEFT + 10, y), ln, font=f_q, fill=layout["ink"])
                        y += 92
                    d.rounded_rectangle((SAFE_LEFT + 10, y + 18, SAFE_LEFT + 150, y + 26), radius=4, fill=layout["accent"])
                    if p2 > 0.05:
                        y_s = y + 58 + int(16 * (1 - p2))
                        f_s = _fit_font(fonts["sans_medium"], subnote, SAFE_W - 40, 34, 24)
                        for ln in _wrap_text(subnote, f_s, SAFE_W - 40, d)[:2]:
                            d.text((SAFE_LEFT + 10, y_s), ln, font=f_s, fill=layout["muted"])
                            y_s += 46
                    if p3 > 0.05:
                        f_c = _fit_font(fonts["sans_bold"], cue_txt, SAFE_W - 40, 27, 20)
                        d.text((SAFE_LEFT + 10, 1415), cue_txt, font=f_c, fill=layout["accent"])
                else:
                    f_q = _fit_font(fonts["serif_bold"] if lid == "botanical" else fonts["sans_bold"], q_head, SAFE_W - 40, 74, 46)
                    q_lines = _wrap_text(q_head, f_q, SAFE_W - 40, d)[:3]
                    total_qh = len(q_lines) * 88
                    y = 540 + (160 - total_qh) // 2 + int(28 * (1 - p1))
                    d.rounded_rectangle((SAFE_LEFT + 16, y - 54, SAFE_LEFT + 92, y - 46), radius=4, fill=layout["accent"])
                    for ln in q_lines:
                        d.text((SAFE_LEFT + 16, y), ln, font=f_q, fill=layout["ink"])
                        y += 88
                    if p2 > 0.05:
                        cy = max(y + 48, 860) + int(20 * (1 - p2))
                        ch = 210
                        d.rounded_rectangle((SAFE_LEFT + 12, cy, SAFE_RIGHT - 12, cy + ch), radius=28, fill=layout["card_bg"], outline=layout["accent"], width=2)
                        d.rounded_rectangle((SAFE_LEFT + 12, cy, SAFE_LEFT + 28, cy + ch), radius=8, fill=layout["accent"])
                        f_s = _fit_font(fonts["sans_semibold"], subnote, SAFE_W - 110, 32, 24)
                        slines = _wrap_text(subnote, f_s, SAFE_W - 110, d)[:2]
                        sy = cy + (ch - len(slines) * 44) // 2
                        for ln in slines:
                            d.text((SAFE_LEFT + 56, sy), ln, font=f_s, fill=layout["ink"])
                            sy += 44
                    if p3 > 0.05:
                        f_c = _fit_font(fonts["sans_bold"], cue_txt, SAFE_W - 40, 27, 20)
                        cb = d.textbbox((0, 0), cue_txt, font=f_c)
                        d.text(((W - (cb[2] - cb[0])) // 2, 1360), cue_txt, font=f_c, fill=layout["accent"])

                return canvas.convert("RGB")

            # ── BEAT 2: POSITION MAKHANA & BENEFITS (Live Coverr Video or Crisp Unsplash Photo!) ──
            if beat == 1:
                _draw_header(canvas, layout, layout["beat2_badge"], 1, fonts, logo_sm)
                hl = story_data.get("headline", "Upgrade Your Daily Crunch")
                tip = story_data.get(
                    "habit_tip",
                    "Skip refined palm oil and deep-fried namkeen—choose olive-oil roasted fox nuts for steady, light energy.",
                )
                cap_txt = story_data.get("photo_caption", "smart everyday snacking")
                p1 = _prog(lt, 0.05, 0.45)
                p2 = _prog(lt, 0.40, 0.45)

                b_chips = story_data.get("benefit_chips") or layout.get("benefit_chips", ["Roasted Not Fried", "High Fiber", "Zero Palm Oil"])
                f_chip = _load_font(fonts["sans_bold"], 22)

                def _draw_benefit_row(y_row: int, left_aligned: bool = False):
                    pad_x, gap_c, ch_h = 24, 14, 52
                    widths = [d.textbbox((0, 0), c, font=f_chip)[2] + pad_x * 2 for c in b_chips[:3]]
                    total_w = sum(widths) + gap_c * (len(widths) - 1)
                    sx = (SAFE_LEFT + 44) if left_aligned else (W - total_w) // 2
                    for i_c, (c_txt, cw_i) in enumerate(zip(b_chips[:3], widths)):
                        bg_chip = layout["accent"] if i_c == 0 else layout["soft"]
                        fg_chip = layout["pill_text"] if i_c == 0 else (layout["accent"] if not is_dark else layout["ink"])
                        d.rounded_rectangle((sx, y_row, sx + cw_i, y_row + ch_h), radius=26, fill=bg_chip, outline=layout["accent"], width=1)
                        d.text((sx + pad_x, y_row + 13), c_txt, font=f_chip, fill=fg_chip)
                        sx += cw_i + gap_c

                if lid == "cinema":
                    ty = 835 + int(28 * (1 - p2))
                    d.rounded_rectangle((SAFE_LEFT, ty, SAFE_RIGHT, ty + 485), radius=34, fill=layout["card_bg"], outline=layout["accent"], width=2)
                    d.text((SAFE_LEFT + 44, ty + 40), cap_txt.upper(), font=_load_font(fonts["sans_bold"], 22), fill=layout["accent"])
                    f_h = _fit_font(fonts["serif_bold"], hl, SAFE_W - 88, 56, 36)
                    y_l = ty + 84
                    for ln in _wrap_text(hl, f_h, SAFE_W - 88, d)[:2]:
                        d.text((SAFE_LEFT + 44, y_l), ln, font=f_h, fill=layout["ink"])
                        y_l += 68
                    y_l += 14
                    for ln in _wrap_text(tip, f_sans_med, SAFE_W - 88, d)[:3]:
                        d.text((SAFE_LEFT + 44, y_l), ln, font=f_sans_med, fill=layout["muted"])
                        y_l += 40
                    _draw_benefit_row(ty + 390, left_aligned=True)
                elif lid == "split":
                    ty = 955 + int(24 * (1 - p2))
                    f_h = _fit_font(fonts["serif_bold"], hl, SAFE_W - 24, 58, 36)
                    hb = d.textbbox((0, 0), hl, font=f_h)
                    d.text(((W - (hb[2] - hb[0])) // 2, ty), hl, font=f_h, fill=layout["accent"])
                    yy = ty + 84
                    for ln in _wrap_text(tip, f_sans_med, SAFE_W - 44, d)[:3]:
                        lb = d.textbbox((0, 0), ln, font=f_sans_med)
                        d.text(((W - (lb[2] - lb[0])) // 2, yy), ln, font=f_sans_med, fill=layout["ink"])
                        yy += 42
                    _draw_benefit_row(yy + 36, left_aligned=False)
                else:
                    frame_im = _get_media_frame(t, 680, 500, zoom=1.02 + 0.06 * (lt / cur_beat_dur), y_bias=0.50)
                    card = _make_framed_media(
                        frame_im, 680, 500, cap_txt, f_cap,
                        style="polaroid" if lid == "botanical" else "poster",
                        angle=-2.2 if lid == "botanical" else 0.0,
                        accent=layout["accent"],
                    )
                    canvas.alpha_composite(card, ((W - card.width) // 2, 355 + int(32 * (1 - p1))))
                    if p2 > 0.04:
                        ty = 1040 + int(26 * (1 - p2))
                        f_h = _fit_font(fonts["serif_bold"] if lid == "botanical" else fonts["sans_bold"], hl, SAFE_W, 56, 36)
                        hb = d.textbbox((0, 0), hl, font=f_h)
                        d.text(((W - (hb[2] - hb[0])) // 2, ty), hl, font=f_h, fill=layout["accent"])
                        yy = ty + 80
                        for ln in _wrap_text(tip, f_sans_med, SAFE_W - 50, d)[:3]:
                            lb = d.textbbox((0, 0), ln, font=f_sans_med)
                            d.text(((W - (lb[2] - lb[0])) // 2, yy), ln, font=f_sans_med, fill=layout["ink"])
                            yy += 42
                        _draw_benefit_row(yy + 34, left_aligned=False)

                return canvas.convert("RGB")

            # ── BEAT 3: REAL YUMMY MITHILA PRODUCT / FOUNDER SPOTLIGHT ──
            if beat == 2:
                _draw_header(canvas, layout, layout["beat3_badge"], 2, fonts, logo_sm)
                p1 = _prog(lt, 0.05, 0.45)

                if lid == "split":
                    # Top full-bleed product/founder shot on curved split sheet!
                    top_jar = _crop_cover(jar_img, W, 930, zoom=1.02 + 0.05 * (lt / cur_beat_dur), y_bias=0.22 if is_model_shot else 0.48).convert("RGBA")
                    canvas.paste(top_jar, (0, 0))
                    canvas.alpha_composite(scrim_top_dark, (0, 0))
                    ImageDraw.Draw(canvas).rounded_rectangle((-40, 880, W + 40, H + 40), radius=64, fill=layout["bg"] + (255,))
                    _draw_header(canvas, layout, layout["beat3_badge"], 2, fonts, logo_sm)
                    d = ImageDraw.Draw(canvas)
                    py = 965
                else:
                    frame_jar = _make_framed_media(
                        jar_img, 610, 610, "Yummy Mithila • Roasted Makhana", f_cap,
                        style="polaroid" if lid == "botanical" else "poster",
                        angle=2.0 if lid == "botanical" else 0.0,
                        accent=layout["accent"],
                        zoom=1.02 + 0.05 * (lt / cur_beat_dur),
                        y_bias=0.22 if is_model_shot else 0.48,
                    )
                    canvas.alpha_composite(frame_jar, ((W - frame_jar.width) // 2, 355 + int(30 * (1 - p1))))
                    py = 1135

                for idx_p, ptxt in enumerate(layout["pills"]):
                    pp = _prog(lt, 0.45 + idx_p * 0.25, 0.35)
                    if pp > 0.05:
                        oy = int(18 * (1 - pp))
                        pw = 620
                        px = (W - pw) // 2
                        bg_c = layout["accent"] if idx_p == 0 else layout["card_bg"]
                        fg_c = layout["pill_text"] if idx_p == 0 else layout["ink"]
                        d.rounded_rectangle((px, py + oy, px + pw, py + oy + 72), radius=36, fill=bg_c, outline=layout["accent"], width=2)
                        pb = d.textbbox((0, 0), ptxt, font=f_sans_bold)
                        d.text(((W - (pb[2] - pb[0])) // 2, py + oy + 17), ptxt, font=f_sans_bold, fill=fg_c)
                    py += 92

                return canvas.convert("RGB")

            # ── BEAT 4: CLEAN FLIPKART CTA (NO raw unclickable dl.flipkart.com URL!) ──
            if lid == "split":
                # Keep beat 4 cream-clean with accent bar
                d.rectangle((0, 0, W, H), fill=layout["bg"] + (255,))
                d.rectangle((0, 0, W, 18), fill=layout["accent"] + (255,))
            _draw_header(canvas, layout, layout["beat4_badge"], 3, fonts, logo_sm)

            p1 = _prog(lt, 0.0, 0.38)
            if logo_lg:
                cx, cy = W // 2, 468 + int(18 * (1 - p1))
                d.ellipse((cx - 98, cy - 98, cx + 98, cy + 98), fill=WHITE, outline=layout["accent"], width=4 if is_dark else 3)
                canvas.alpha_composite(logo_lg, (cx - logo_lg.width // 2, cy - logo_lg.height // 2))

            p2 = _prog(lt, 0.22, 0.40)
            y_h = 620 + int(22 * (1 - p2))
            cta_l1 = story_data.get("cta_headline_1", "Upgrade Your")
            cta_l2 = story_data.get("cta_headline_2", "Daily Snack Shelf")
            for ln, col in [(cta_l1, layout["ink"]), (cta_l2, layout["accent"])]:
                f_cl = _fit_font(fonts["serif_bold"] if lid in ("botanical", "split") else fonts["sans_bold"], ln, SAFE_W, 64, 42)
                lb = d.textbbox((0, 0), ln, font=f_cl)
                d.text(((W - (lb[2] - lb[0])) // 2, y_h), ln, font=f_cl, fill=col)
                y_h += 78

            p3 = _prog(lt, 0.50, 0.40)
            if p3 > 0.05:
                _draw_cta_card(canvas, d, lt, 865 + int(24 * (1 - p3)))

            p4 = _prog(lt, 0.95, 0.40)
            if p4 > 0.05:
                _draw_reply_box(d, 1135)

            return canvas.convert("RGB")

        cover_path = os.path.join(output_dir, "latest_story.jpg")
        render_frame(1.4).save(cover_path, "JPEG", quality=93)

        mp4_path = os.path.join(output_dir, "latest_story.mp4")
        total_frames = int(math.ceil(duration_sec * fps))

        for idx in range(total_frames):
            t = idx / fps
            render_frame(t).save(os.path.join(tmpdir, f"frame_{idx:04d}.jpg"), "JPEG", quality=88)

        fade_out = max(0.5, duration_sec - 1.4)
        has_vo = bool(voiceover_path and os.path.exists(voiceover_path))
        has_bg = bool(music_path and os.path.exists(music_path))
        if has_vo and has_bg:
            filter_audio = (
                f"[1:a]volume=1.15[vo];"
                f"[2:a]volume=0.16,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.2f}:d=1.4[bg];"
                f"[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-i", voiceover_path,
                "-stream_loop", "-1", "-i", music_path,
                "-t", f"{duration_sec:.2f}",
                "-filter_complex", filter_audio,
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        elif has_vo:
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-i", voiceover_path,
                "-t", f"{duration_sec:.2f}",
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        elif has_bg:
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-stream_loop", "-1", "-i", music_path,
                "-t", f"{duration_sec:.2f}",
                "-filter:a", f"volume=0.55,afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out:.2f}:d=1.4",
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-t", f"{duration_sec:.2f}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-movflags", "+faststart",
                mp4_path,
            ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    return {"jpg_path": cover_path, "mp4_path": mp4_path, "duration": duration_sec, "theme": layout["name"]}
