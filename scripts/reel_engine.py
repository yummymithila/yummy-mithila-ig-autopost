"""
Multi-Scene Kinetic Motion-Graphic Reel Engine for Yummy Mithila.
Inspired by high-retention editorial reels:
- Top progress bar + persistent brand header (01/05 .. 05/05)
- Alternating high-contrast editorial scenes (Dark, Grid Paper, Royal Emerald)
- Real Yummy Mithila logo, jar photos, model photos, and official Flipkart CTA badge
- Animated strikethroughs, count-up stat bars, rotating stamp badges, and karaoke subtitles
- Hindi female voiceover (Swara) + ducked topic-matched background music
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

# High-contrast BITE-inspired Yummy Mithila Editorial Palette
DARK_BG = (15, 14, 13)
GRID_BG = (244, 240, 228)
GRID_LINE = (226, 221, 206)
EMERALD_BG = (16, 62, 42)
YELLOW = (248, 212, 62)
RED_ACCENT = (232, 66, 46)
CREAM = (252, 248, 238)
CHARCOAL = (22, 20, 18)
MUTED_DARK = (120, 114, 104)
MUTED_LIGHT = (195, 204, 196)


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


def _trim(img: Image.Image) -> Image.Image:
    b = img.getbbox()
    return img.crop(b) if b else img


def _crop_cover(img: Image.Image, tw: int, th: int, zoom: float = 1.0, y_bias: float = 0.42) -> Image.Image:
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


def _make_grid_bg() -> Image.Image:
    img = Image.new("RGBA", (W, H), GRID_BG + (255,))
    d = ImageDraw.Draw(img)
    step = 54
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=GRID_LINE + (255,), width=2)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=GRID_LINE + (255,), width=2)
    return img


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


def _draw_header(canvas: Image.Image, scene_num: int, total_scenes: int, is_dark: bool, fonts: dict, global_prog: float, logo_sm: Image.Image | None):
    d = ImageDraw.Draw(canvas)
    # Top red/gold editorial progress bar
    bar_w = int(W * max(0.02, min(1.0, global_prog)))
    d.rectangle((0, 0, bar_w, 12), fill=RED_ACCENT if not is_dark else YELLOW)

    fg = CREAM if is_dark else CHARCOAL
    badge_bg = CREAM if is_dark else CHARCOAL
    badge_fg = CHARCOAL if is_dark else CREAM

    f_badge = _load_font(fonts["sans_bold"], 28)
    f_meta = _load_font(fonts["sans_semibold"], 24)

    x = 58
    y = 54
    if logo_sm:
        if is_dark:
            d.ellipse((x - 6, y - 6, x + logo_sm.width + 6, y + logo_sm.height + 6), fill=CREAM + (245,))
        canvas.alpha_composite(logo_sm, (x, y))
        x += logo_sm.width + 20

    b_txt = "YUMMY MITHILA"
    bb_b = d.textbbox((0, 0), b_txt, font=f_badge)
    badge_w = (bb_b[2] - bb_b[0]) + 32
    d.rounded_rectangle((x, y + 6, x + badge_w, y + 58), radius=8, fill=badge_bg)
    d.text((x + 16, y + 15), b_txt, font=f_badge, fill=badge_fg)

    step_txt = f"•  0{scene_num}/0{total_scenes}"
    d.text((x + badge_w + 18, y + 18), step_txt, font=f_meta, fill=fg)

    right_txt = "@YUMMYMITHILA"
    rb = d.textbbox((0, 0), right_txt, font=f_meta)
    d.text((W - 58 - (rb[2] - rb[0]), y + 18), right_txt, font=f_meta, fill=fg)


def _draw_karaoke_subtitles(canvas: Image.Image, t: float, words: list[dict], is_dark: bool, fonts: dict):
    """Render live word-by-word yellow-highlighted karaoke subtitles at the bottom (BITE style)."""
    if not words:
        return
    # Group words into chunks of 4 words
    chunk_size = 4
    chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
    active_chunk = None
    for ch in chunks:
        if ch[0]["start"] - 0.15 <= t <= ch[-1]["end"] + 0.30:
            active_chunk = ch
            break
    if not active_chunk:
        return

    d = ImageDraw.Draw(canvas)
    f_sub = _load_font(fonts["sans_bold"], 46)
    space_w = 18

    word_widths = []
    for item in active_chunk:
        bb = d.textbbox((0, 0), item["word"], font=f_sub)
        word_widths.append((item, bb[2] - bb[0], bb[3] - bb[1]))

    total_w = sum(w for _, w, _ in word_widths) + space_w * max(0, len(word_widths) - 1)
    x = (W - total_w) // 2
    y = 1610

    for item, ww, wh in word_widths:
        is_spoken = item["start"] <= t <= item["end"] + 0.08
        already_spoken = t > item["end"] + 0.08
        if is_spoken:
            d.rounded_rectangle((x - 12, y - 8, x + ww + 12, y + wh + 18), radius=12, fill=YELLOW)
            d.text((x, y), item["word"], font=f_sub, fill=CHARCOAL)
        elif already_spoken:
            d.text((x, y), item["word"], font=f_sub, fill=CREAM if is_dark else CHARCOAL)
        else:
            dim = (130, 128, 122) if is_dark else (155, 150, 140)
            d.text((x, y), item["word"], font=f_sub, fill=dim)
        x += ww + space_w


def _fit_font(font_path: str | None, text: str, max_w: int, start_size: int, min_size: int = 34) -> ImageFont.FreeTypeFont:
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for sz in range(start_size, min_size - 1, -2):
        f = _load_font(font_path, sz)
        bb = dummy.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
    return _load_font(font_path, min_size)


def _draw_stamp(canvas: Image.Image, text: str, cx: int, cy: int, angle: float, bg: tuple, fg: tuple, border: tuple, font: ImageFont.FreeTypeFont, scale: float = 1.0):
    if scale <= 0.05:
        return
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = dummy.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    bw, bh = tw + 64, th + 38
    cw, ch = bw + 40, bh + 40
    tmp = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bx, by = (cw - bw) // 2, (ch - bh) // 2
    td.rounded_rectangle((bx, by, bx + bw, by + bh), radius=14, fill=bg, outline=border, width=5)
    td.text((bx + 32, by + 15), text, font=font, fill=fg)
    rot = tmp.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    if abs(scale - 1.0) > 0.01:
        rot = rot.resize((max(1, int(rot.width * scale)), max(1, int(rot.height * scale))), Image.Resampling.LANCZOS)
    canvas.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))


def render_kinetic_reel(
    script: dict,
    jar_image_path: str,
    model_image_path: str,
    voiceover_path: str,
    scene_windows: list[dict],
    word_timings: list[dict],
    total_duration: float,
    output_dir: str,
    music_path: str | None = None,
    fps: int = 30,
) -> dict:
    """Render a full 5-scene kinetic Reel MP4 + static cover JPG."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()

    jar_img = ImageOps.exif_transpose(Image.open(jar_image_path)).convert("RGB")
    model_img = ImageOps.exif_transpose(Image.open(model_image_path)).convert("RGB")
    logo_sm = _prepare_logo(64)
    logo_lg = _prepare_logo(180)
    fk_badge = _prepare_flipkart(240, 92)
    grid_bg = _make_grid_bg()
    dark_bg = Image.new("RGBA", (W, H), DARK_BG + (255,))
    emerald_bg = Image.new("RGBA", (W, H), EMERALD_BG + (255,))

    f_eyebrow = _load_font(fonts["sans_bold"], 28)
    f_big = _load_font(fonts["sans_bold"], 78)
    f_huge = _load_font(fonts["sans_bold"], 94)
    f_serif_lg = _load_font(fonts["serif_bold"], 72)
    f_mid = _load_font(fonts["sans_bold"], 44)
    f_label = _load_font(fonts["sans_semibold"], 30)
    f_small = _load_font(fonts["sans_medium"], 24)

    scenes_data = script["scenes"]

    def render_frame(t: float) -> Image.Image:
        # Determine active scene index
        sc_idx = len(scene_windows) - 1
        for i, win in enumerate(scene_windows):
            if t < win["end"]:
                sc_idx = i
                break
        win = scene_windows[sc_idx]
        lt = max(0.0, t - win["start"])  # local scene time
        sc_dur = max(0.1, win["duration"])
        g_prog = t / max(0.1, total_duration)
        sc = scenes_data[sc_idx]

        # ── SCENE 1: HOOK (Dark Editorial + Tilted Hero Card + Jar Photo) ──
        if sc_idx == 0:
            canvas = dark_bg.copy()
            _draw_header(canvas, 1, 5, True, fonts, g_prog, logo_sm)
            d = ImageDraw.Draw(canvas)

            # Eyebrow yellow tag
            p1 = _prog(lt, 0.0, 0.35)
            ey = sc.get("tag", "5 PM CRAVING FIX").upper()
            eb = d.textbbox((0, 0), ey, font=f_eyebrow)
            ew = (eb[2] - eb[0]) + 44
            d.rectangle((58, 178 + int(24 * (1 - p1)), 58 + ew, 232 + int(24 * (1 - p1))), fill=YELLOW)
            d.text((80, 189 + int(24 * (1 - p1))), ey, font=f_eyebrow, fill=CHARCOAL)

            # Hero product jar card with slow Ken Burns zoom
            p2 = _prog(lt, 0.12, 0.50)
            pw, ph = 964, 720
            zoom = 1.0 + 0.08 * (lt / sc_dur)
            crop = _crop_cover(jar_img, pw, ph, zoom=zoom).convert("RGBA")
            card = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            card.paste(crop, (0, 0), _rounded_mask(pw, ph, 32))
            ImageDraw.Draw(card).rounded_rectangle((2, 2, pw - 3, ph - 3), radius=31, outline=YELLOW + (235,), width=5)
            canvas.alpha_composite(card, (58, 278 + int(40 * (1 - p2))))

            # Punchy 2-line Hook Headline with yellow highlight block
            p3 = _prog(lt, 0.45, 0.45)
            hl1 = sc.get("line1", "SHAAM KI BHOOKH?").upper()
            hl2 = sc.get("line2", "ZERO GUILT CRUNCH.").upper()
            y_hl = 1068 + int(36 * (1 - p3))
            d.text((58, y_hl), hl1, font=f_big, fill=CREAM)
            b2 = d.textbbox((0, 0), hl2, font=f_big)
            d.rectangle((52, y_hl + 98, 76 + (b2[2] - b2[0]), y_hl + 196), fill=YELLOW)
            d.text((64, y_hl + 104), hl2, font=f_big, fill=CHARCOAL)

            # Animated tilted stamp
            p4 = _prog(lt, 0.95, 0.35)
            _draw_stamp(canvas, sc.get("stamp", "100% ROASTED • NOT FRIED"), 540, 1415, -3.5, DARK_BG, YELLOW, YELLOW, f_mid, scale=p4)

            _draw_karaoke_subtitles(canvas, t, word_timings, True, fonts)
            return canvas.convert("RGB")

        # ── SCENE 2: PROBLEM VS SWAP (Editorial Grid Paper + Animated Red Strikethrough) ──
        if sc_idx == 1:
            canvas = grid_bg.copy()
            _draw_header(canvas, 2, 5, False, fonts, g_prog, logo_sm)
            d = ImageDraw.Draw(canvas)

            tag = sc.get("tag", "THE 5 PM MISTAKE").upper()
            tb = d.textbbox((0, 0), tag, font=f_eyebrow)
            d.rectangle((58, 184, 98 + (tb[2] - tb[0]), 240), fill=CHARCOAL)
            d.text((78, 196), tag, font=f_eyebrow, fill=CREAM)

            # Old Habit (crossed out dramatically with red bar!)
            old_lbl = sc.get("bad_label", "FRIED CHIPS & NAMKEEN").upper()
            f_old = _fit_font(fonts["sans_bold"], old_lbl, W - 124, 74, 44)
            d.text((58, 310), "STOP REACHING FOR", font=f_label, fill=MUTED_DARK)
            d.text((58, 366), old_lbl, font=f_old, fill=(108, 102, 94))
            ob = d.textbbox((58, 366), old_lbl, font=f_old)
            strike_y = (ob[1] + ob[3]) // 2
            strike_p = _prog(lt, 0.45, 0.45)
            if strike_p > 0.02:
                sx2 = 52 + int(((ob[2] - ob[0]) + 16) * strike_p)
                d.rectangle((52, strike_y - 7, sx2, strike_y + 7), fill=RED_ACCENT)

            # Bad stats row
            d.text((58, 468), sc.get("bad_sub", "EXCESS PALM OIL  •  EMPTY CALORIES  •  HEAVY SLUMP"), font=f_small, fill=RED_ACCENT)

            # Divider card
            p_swap = _prog(lt, 0.85, 0.45)
            if p_swap > 0.05:
                y_card = 576 + int(45 * (1 - p_swap))
                d.rounded_rectangle((58, y_card, W - 58, y_card + 310), radius=24, fill=YELLOW, outline=CHARCOAL, width=5)
                d.text((94, y_card + 36), "SWITCH TO", font=f_label, fill=CHARCOAL)
                good_lbl = sc.get("good_label", "ROASTED MAKHANA").upper()
                f_good = _fit_font(fonts["sans_bold"], good_lbl, W - 200, 74, 46)
                d.text((94, y_card + 88), good_lbl, font=f_good, fill=CHARCOAL)
                d.text((94, y_card + 198), sc.get("good_sub", "OLIVE OIL ROASTED  •  LIGHT & CRUNCHY"), font=f_label, fill=(84, 40, 14))

            # Formula boxes at bottom (BITE style: OLIVE OIL + HIGH PROTEIN = ZERO GUILT)
            p_f = _prog(lt, 1.35, 0.45)
            if p_f > 0.05:
                fy = 1004 + int(30 * (1 - p_f))
                boxes = [
                    (sc.get("box1", "OLIVE OIL"), False),
                    (sc.get("box2", "HIGH PROTEIN"), False),
                    (sc.get("box3", "ZERO GUILT"), True),
                ]
                bw = 278
                gap = 65
                bx = 58
                for idx_b, (btxt, is_hi) in enumerate(boxes):
                    d.rectangle((bx, fy, bx + bw, fy + 104), fill=YELLOW if is_hi else CREAM, outline=CHARCOAL, width=4)
                    fb_box = _fit_font(fonts["sans_semibold"], btxt, bw - 24, 28, 20)
                    bb = d.textbbox((0, 0), btxt, font=fb_box)
                    d.text((bx + (bw - (bb[2] - bb[0])) // 2, fy + (104 - (bb[3] - bb[1])) // 2 - 4), btxt, font=fb_box, fill=CHARCOAL)
                    if idx_b < 2:
                        sym = "+" if idx_b == 0 else "="
                        sb = d.textbbox((0, 0), sym, font=f_mid)
                        d.text((bx + bw + (gap - (sb[2] - sb[0])) // 2, fy + 26), sym, font=f_mid, fill=CHARCOAL)
                    bx += bw + gap

            _draw_karaoke_subtitles(canvas, t, word_timings, False, fonts)
            return canvas.convert("RGB")

        # ── SCENE 3: ANIMATED STAT COMPARISON BARS (Royal Emerald Contrast) ──
        if sc_idx == 2:
            canvas = emerald_bg.copy()
            _draw_header(canvas, 3, 5, True, fonts, g_prog, logo_sm)
            d = ImageDraw.Draw(canvas)

            tag = sc.get("tag", "WHY MAKHANA WINS").upper()
            tb = d.textbbox((0, 0), tag, font=f_eyebrow)
            d.rectangle((58, 184, 98 + (tb[2] - tb[0]), 240), fill=YELLOW)
            d.text((78, 196), tag, font=f_eyebrow, fill=CHARCOAL)

            d.text((58, 290), sc.get("headline", "NUTRITION • SAME SERVING").upper(), font=f_mid, fill=CREAM)

            bars = sc.get("bars", [
                {"label": "PLANT PROTEIN & FIBER", "value_text": "HIGH", "pct": 0.92, "color": YELLOW},
                {"label": "CALORIES VS FRIED CHIPS", "value_text": "65% LESS", "pct": 0.35, "color": CREAM},
                {"label": "PRESERVATIVES & CHEMICALS", "value_text": "0%", "pct": 0.08, "color": RED_ACCENT},
            ])

            by = 415
            for idx_bar, b in enumerate(bars[:3]):
                bp = _prog(lt, 0.25 + idx_bar * 0.45, 0.65)
                d.text((58, by), b["label"].upper(), font=f_label, fill=MUTED_LIGHT)
                # Track background
                d.rounded_rectangle((58, by + 48, W - 58, by + 152), radius=16, fill=(28, 86, 60), outline=(58, 124, 92), width=2)
                fill_w = max(140, int((W - 116) * float(b["pct"]) * bp))
                col = b.get("color", YELLOW)
                if isinstance(col, str):
                    col = YELLOW if col == "yellow" else (RED_ACCENT if col == "red" else CREAM)
                d.rounded_rectangle((58, by + 48, 58 + fill_w, by + 152), radius=16, fill=col)
                txt_col = CHARCOAL if col in (YELLOW, CREAM) else CREAM
                d.text((86, by + 74), b["value_text"].upper(), font=f_mid, fill=txt_col)
                by += 225

            # Bottom big takeaway stamp
            p_end = _prog(lt, 1.65, 0.40)
            _draw_stamp(canvas, sc.get("stamp", "SMART EVENING SUPERFOOD"), 540, 1290, -2.0, EMERALD_BG, YELLOW, YELLOW, f_mid, scale=p_end)

            _draw_karaoke_subtitles(canvas, t, word_timings, True, fonts)
            return canvas.convert("RGB")

        # ── SCENE 4: REAL MODEL & PACKAGING SPOTLIGHT (Grid Paper + Model + Jar + Stamps) ──
        if sc_idx == 3:
            canvas = grid_bg.copy()
            _draw_header(canvas, 4, 5, False, fonts, g_prog, logo_sm)
            d = ImageDraw.Draw(canvas)

            tag = sc.get("tag", "MITHILA KE RASOI SE").upper()
            tb = d.textbbox((0, 0), tag, font=f_eyebrow)
            d.rectangle((58, 178, 98 + (tb[2] - tb[0]), 232), fill=CHARCOAL)
            d.text((78, 190), tag, font=f_eyebrow, fill=CREAM)

            # Real Model photo (tall hero card) with gentle Ken Burns zoom
            p_m = _prog(lt, 0.08, 0.45)
            mw, mh = 964, 780
            m_crop = _crop_cover(model_img, mw, mh, zoom=1.0 + 0.07 * (lt / sc_dur), y_bias=0.28).convert("RGBA")
            m_card = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
            m_card.paste(m_crop, (0, 0), _rounded_mask(mw, mh, 34))
            ImageDraw.Draw(m_card).rounded_rectangle((2, 2, mw - 3, mh - 3), radius=33, outline=CHARCOAL + (255,), width=5)
            canvas.alpha_composite(m_card, (58, 272 + int(32 * (1 - p_m))))

            # Floating inset Jar thumbnail card in bottom-right corner of model card
            p_j = _prog(lt, 0.45, 0.45)
            if p_j > 0.05:
                jw, jh = 250, 300
                j_crop = _crop_cover(jar_img, jw, jh, zoom=1.06).convert("RGBA")
                j_card = Image.new("RGBA", (jw, jh), (0, 0, 0, 0))
                j_card.paste(j_crop, (0, 0), _rounded_mask(jw, jh, 24))
                ImageDraw.Draw(j_card).rounded_rectangle((2, 2, jw - 3, jh - 3), radius=23, outline=YELLOW + (255,), width=6)
                canvas.alpha_composite(j_card, (W - 58 - jw - 18, 272 + mh - jh - 18 + int(30 * (1 - p_j))))

            # 3 Crisp Trust Badges popping in
            badges = sc.get("badges", ["100% HOMEMADE", "OLIVE OIL ROASTED", "NO PRESERVATIVES"])[:3]
            by = 1106
            for idx_b, btxt in enumerate(badges):
                bp = _prog(lt, 0.55 + idx_b * 0.30, 0.35)
                if bp > 0.05:
                    bg_c = YELLOW if idx_b == 0 else CREAM
                    d.rounded_rectangle((58, by + int(24 * (1 - bp)), W - 58, by + 92 + int(24 * (1 - bp))), radius=16, fill=bg_c, outline=CHARCOAL, width=4)
                    d.text((92, by + 24 + int(24 * (1 - bp))), f"✓  {btxt.upper()}", font=f_mid, fill=CHARCOAL)
                by += 116

            _draw_karaoke_subtitles(canvas, t, word_timings, False, fonts)
            return canvas.convert("RGB")

        # ── SCENE 5: PUNCHY FLIPKART CTA FINALE (Dark Editorial + Flipkart Logo + Yummy Mithila Logo) ──
        canvas = dark_bg.copy()
        _draw_header(canvas, 5, 5, True, fonts, g_prog, logo_sm)
        d = ImageDraw.Draw(canvas)

        # Big Yummy Mithila Logo centered
        p_lg = _prog(lt, 0.0, 0.40)
        if logo_lg:
            cx = W // 2
            cy = 340 + int(24 * (1 - p_lg))
            d.ellipse((cx - 108, cy - 108, cx + 108, cy + 108), fill=CREAM + (250,))
            canvas.alpha_composite(logo_lg, (cx - logo_lg.width // 2, cy - logo_lg.height // 2))

        # 3-line bold color-pop headline (BITE finale style)
        p_hl = _prog(lt, 0.25, 0.45)
        y_h = 520 + int(30 * (1 - p_hl))
        lines = [
            (sc.get("line1", "ORDER YUMMY MITHILA").upper(), CREAM),
            (sc.get("line2", "ROASTED MAKHANA").upper(), YELLOW),
            (sc.get("line3", "ON FLIPKART TODAY!").upper(), RED_ACCENT),
        ]
        for ltxt, lcol in lines:
            lb = d.textbbox((0, 0), ltxt, font=f_big)
            d.text(((W - (lb[2] - lb[0])) // 2, y_h), ltxt, font=f_big, fill=lcol)
            y_h += 102

        # Official Flipkart CTA Card with subtle shimmer
        p_fk = _prog(lt, 0.65, 0.45)
        if p_fk > 0.05:
            cy = 910 + int(36 * (1 - p_fk))
            cw, ch = W - 116, 210
            cta = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            cd = ImageDraw.Draw(cta)
            cd.rounded_rectangle((0, 0, cw, ch), radius=34, fill=YELLOW, outline=CREAM, width=4)
            if fk_badge:
                bx = cw - fk_badge.width - 72
                cd.rounded_rectangle((bx - 24, 34, cw - 30, ch - 34), radius=24, fill=(255, 255, 255, 255))
                cta.alpha_composite(fk_badge, (bx, (ch - fk_badge.height) // 2))
            cd.text((44, 48), "BUY ON FLIPKART", font=f_mid, fill=CHARCOAL)
            cd.text((44, 114), "Search 'Yummy Mithila'", font=f_label, fill=(72, 38, 12))
            canvas.alpha_composite(cta, (58, cy))

        # Engagement hook
        p_cm = _prog(lt, 1.05, 0.40)
        if p_cm > 0.05:
            q_txt = sc.get("comment_cta", "WHICH FLAVOUR FIRST? TELL US IN COMMENTS").upper()
            qb = d.textbbox((0, 0), q_txt, font=f_label)
            d.text(((W - (qb[2] - qb[0])) // 2, 1210), q_txt, font=f_label, fill=CREAM)
            f_txt = "FOLLOW @YUMMYMITHILA  •  YUMMYMITHILA.COM"
            fb = d.textbbox((0, 0), f_txt, font=f_eyebrow)
            d.text(((W - (fb[2] - fb[0])) // 2, 1272), f_txt, font=f_eyebrow, fill=YELLOW)

        _draw_karaoke_subtitles(canvas, t, word_timings, True, fonts)
        return canvas.convert("RGB")

    # Save crisp cover frame (Scene 1 fully revealed)
    cover_path = os.path.join(output_dir, "latest_post.jpg")
    render_frame(min(1.4, scene_windows[0]["end"] - 0.1)).save(cover_path, "JPEG", quality=93)

    mp4_path = os.path.join(output_dir, "latest_post.mp4")
    total_frames = int(math.ceil(total_duration * fps))

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx in range(total_frames):
            t = idx / fps
            render_frame(t).save(os.path.join(tmpdir, f"frame_{idx:04d}.jpg"), "JPEG", quality=88)

        # Mix Hindi voiceover (100%) + ducked topic-matched background music (18%)
        if music_path and os.path.exists(music_path):
            fade_out = max(0.5, total_duration - 1.2)
            filter_audio = (
                f"[1:a]volume=1.15[vo];"
                f"[2:a]volume=0.18,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.2f}:d=1.2[bg];"
                f"[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                "-i", voiceover_path,
                "-stream_loop", "-1", "-i", music_path,
                "-t", f"{total_duration:.2f}",
                "-filter_complex", filter_audio,
                "-map", "0:v", "-map", "[aout]",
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
                "-i", voiceover_path,
                "-t", f"{total_duration:.2f}",
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart",
                mp4_path,
            ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    return {"jpg_path": cover_path, "mp4_path": mp4_path, "duration": total_duration}
