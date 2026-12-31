"""
Full-Bleed, Unobstructed Editorial Reel Engine (v4) for Yummy Mithila.
- Every image & B-roll video fills the ENTIRE 1080x1920 frame edge-to-edge (ZERO Polaroids, ZERO inset frames, ZERO chopped split sheets).
- Upper & middle visual zone (y=330..1180) stays 100% BRIGHT, CLEAR & UNOBSTRUCTED — NEVER writes text over faces, product jars, or packing hands.
- All headlines, stats, pills & karaoke subtitles live strictly inside a compact bottom safe-zone dock (y=1180..1465).
- Slim translucent top badge stays inside IG top safe margin (y=262..314).
- Dedicated high-CTR full-bleed Explore Cover JPG with unobstructed real model portrait.
- Strictly ZERO AI watermarks.
"""
import math
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps
from ensure_fonts import ensure_fonts

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")
FLIPKART_PATH = os.path.join(ROOT, "assets", "brand", "flipkart_logo.png")

W, H = 1080, 1920

# Instagram Reels Safe Zone Constants
SAFE_LEFT = 68
SAFE_RIGHT = 895    # Clears IG right-side action buttons
SAFE_W = SAFE_RIGHT - SAFE_LEFT  # 827px
SAFE_TOP = 262      # Clears IG top header
SAFE_BOTTOM = 1465  # Clears IG caption & audio bar

WARM_CREAM = (250, 247, 240)
CORAL_RED = (232, 72, 58)
CHARCOAL = (22, 22, 22)
MUTED_LIGHT = (224, 226, 222)

THEMES = [
    {
        "name": "Midnight Forest & Gold",
        "primary": (15, 36, 27),
        "accent": (248, 212, 72),
        "accent_text": (22, 22, 22),
        "scrim": (11, 16, 13),
    },
    {
        "name": "Deep Terracotta & Cream",
        "primary": (48, 22, 16),
        "accent": (255, 198, 92),
        "accent_text": (28, 18, 14),
        "scrim": (22, 12, 10),
    },
    {
        "name": "Royal Indigo & Amber",
        "primary": (18, 24, 48),
        "accent": (255, 206, 84),
        "accent_text": (18, 20, 32),
        "scrim": (12, 15, 26),
    },
    {
        "name": "Espresso Bronze & Mint",
        "primary": (30, 24, 20),
        "accent": (122, 228, 178),
        "accent_text": (18, 28, 22),
        "scrim": (18, 14, 12),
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


def _fit_font(font_path: str | None, text: str, max_w: int, start_size: int, min_size: int = 20) -> ImageFont.FreeTypeFont:
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for sz in range(start_size, min_size - 1, -2):
        f = _load_font(font_path, sz)
        bb = dummy.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
    return _load_font(font_path, min_size)


def _trim(img: Image.Image) -> Image.Image:
    b = img.getbbox()
    return img.crop(b) if b else img


def _crop_cover(img: Image.Image, tw: int, th: int, zoom: float = 1.0, y_bias: float = 0.25) -> Image.Image:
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
    os.makedirs(out_dir, exist_ok=True)
    vf = f"fps={fps},scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}"
    pattern = os.path.join(out_dir, "broll_%04d.jpg")
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-t", f"{max_sec:.2f}", "-vf", vf, "-q:v", "4", pattern],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    return sorted(
        os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("broll_") and f.endswith(".jpg")
    )


def _prepare_logo(size: int) -> Image.Image | None:
    if not os.path.exists(LOGO_PATH):
        return None
    lg = _trim(Image.open(LOGO_PATH).convert("RGBA"))
    lg.thumbnail((size, size), Image.Resampling.LANCZOS)
    return lg


def _is_model_filename(path: str) -> bool:
    name = os.path.basename(path).lower()
    return ("model" in name) or name in ("ym_pack_01.png", "ym_pack_24.jpg", "newyear_evening_01.jpg", "newyear_morning_02.jpg")


def _draw_safe_top_bar(
    canvas: Image.Image,
    tag: str,
    day_number: int,
    global_prog: float,
    fonts: dict,
    theme: dict,
    show_logo: Image.Image | None = None,
):
    """Minimal slim header inside top safe margin (y=262..308). Never intrudes onto faces or jars."""
    d = ImageDraw.Draw(canvas)
    accent = theme["accent"]
    d.rectangle((0, 0, int(W * max(0.02, min(1.0, global_prog))), 6), fill=accent)

    f_tag = _load_font(fonts["sans_bold"], 20)
    f_day = _load_font(fonts["sans_bold"], 19)

    x = SAFE_LEFT
    y = SAFE_TOP
    if show_logo:
        d.ellipse((x - 3, y - 3, x + show_logo.width + 3, y + show_logo.height + 3), fill=WARM_CREAM + (240,))
        canvas.alpha_composite(show_logo, (x, y))
        x += show_logo.width + 12

    tag_up = tag.upper()
    tb = d.textbbox((0, 0), tag_up, font=f_tag)
    pw = (tb[2] - tb[0]) + 26
    ph = 38
    d.rounded_rectangle((x, y + 3, x + pw, y + 3 + ph), radius=19, fill=(14, 16, 15, 165), outline=accent + (180,), width=2)
    d.text((x + 13, y + 10), tag_up, font=f_tag, fill=accent)

    day_txt = f"DAY {day_number:02d}"
    db = d.textbbox((0, 0), day_txt, font=f_day)
    dw = (db[2] - db[0]) + 24
    d.rounded_rectangle((SAFE_RIGHT - dw, y + 4, SAFE_RIGHT, y + 40), radius=18, fill=accent)
    d.text((SAFE_RIGHT - dw + 12, y + 11), day_txt, font=f_day, fill=theme["accent_text"])


def _draw_safe_karaoke(
    canvas: Image.Image,
    t: float,
    words: list[dict],
    fonts: dict,
    theme: dict,
    sc_idx: int | None = None,
    y_pos: int = 1388,
):
    """Crisp single-line Romanised Hinglish karaoke subtitle strictly inside lower safe zone."""
    if not words:
        return
    scoped = [w for w in words if sc_idx is None or w.get("scene_idx", sc_idx) == sc_idx]
    if not scoped:
        return
    chunk_size = 4
    chunks = [scoped[i : i + chunk_size] for i in range(0, len(scoped), chunk_size)]
    active_chunk = None
    for ch in chunks:
        if ch[0]["start"] - 0.12 <= t <= ch[-1]["end"] + 0.25:
            active_chunk = ch
            break
    if not active_chunk:
        return

    d = ImageDraw.Draw(canvas)
    full_line = " ".join(item["word"] for item in active_chunk)
    f_sub = _fit_font(fonts["sans_bold"], full_line, SAFE_W - 36, 36, 26)
    space_w = 12

    word_widths = []
    for item in active_chunk:
        bb = d.textbbox((0, 0), item["word"], font=f_sub)
        word_widths.append((item, bb[2] - bb[0], bb[3] - bb[1]))

    total_w = sum(w for _, w, _ in word_widths) + space_w * max(0, len(word_widths) - 1)
    x = SAFE_LEFT + (SAFE_W - total_w) // 2
    y = y_pos

    pad_x, pad_y = 18, 10
    max_h = max(wh for _, _, wh in word_widths)
    d.rounded_rectangle(
        (x - pad_x, y - pad_y, x + total_w + pad_x, y + max_h + pad_y + 4),
        radius=16,
        fill=(12, 13, 12, 195),
    )

    accent = theme["accent"]
    for item, ww, wh in word_widths:
        is_spoken = item["start"] <= t <= item["end"] + 0.08
        already_spoken = t > item["end"] + 0.08
        if is_spoken:
            d.rounded_rectangle((x - 7, y - 4, x + ww + 7, y + wh + 7), radius=8, fill=accent)
            d.text((x, y), item["word"], font=f_sub, fill=theme["accent_text"])
        elif already_spoken:
            d.text((x, y), item["word"], font=f_sub, fill=WARM_CREAM)
        else:
            d.text((x, y), item["word"], font=f_sub, fill=(185, 188, 182))
        x += ww + space_w


def _draw_lower_headline(
    d: ImageDraw.ImageDraw,
    line1: str,
    line2: str | None,
    sub: str | None,
    theme: dict,
    fonts: dict,
    y_top: int = 1195,
    p_in: float = 1.0,
):
    """Compact high-contrast hook text placed strictly in the lower safe dock (never on faces/jars)."""
    accent = theme["accent"]
    oy = int(16 * (1 - p_in))
    f1 = _fit_font(fonts["sans_bold"], line1, SAFE_W, 52, 34)
    d.text((SAFE_LEFT + 2, y_top + oy + 2), line1, font=f1, fill=(0, 0, 0, 210))
    d.text((SAFE_LEFT, y_top + oy), line1, font=f1, fill=WARM_CREAM)
    y_cur = y_top + oy + 58

    if line2:
        f2 = _fit_font(fonts["sans_bold"], line2, SAFE_W - 24, 46, 30)
        b2 = d.textbbox((0, 0), line2, font=f2)
        w2 = b2[2] - b2[0]
        h2 = b2[3] - b2[1]
        d.rounded_rectangle((SAFE_LEFT - 6, y_cur, SAFE_LEFT + w2 + 18, y_cur + h2 + 14), radius=10, fill=accent)
        d.text((SAFE_LEFT + 6, y_cur + 5), line2, font=f2, fill=theme["accent_text"])
        y_cur += h2 + 24

    if sub:
        fs = _fit_font(fonts["sans_semibold"], sub, SAFE_W, 25, 19)
        d.text((SAFE_LEFT + 1, y_cur + 2), sub, font=fs, fill=(0, 0, 0, 200))
        d.text((SAFE_LEFT, y_cur), sub, font=fs, fill=MUTED_LIGHT)


def _render_explore_cover(
    bg_img: Image.Image,
    script: dict,
    day_number: int,
    theme: dict,
    fonts: dict,
    logo_sm: Image.Image | None,
) -> Image.Image:
    """
    Creator-style, non-promotional 1080x1920 couple thumbnail:
    - ZERO badges, ZERO brand logos, ZERO promo pills (never looks like an ad).
    - Minimal 2-4 word hook ONLY inside bottom edge of IG's 1080x1350 grid crop.
    - Both founders' faces & key props stay 100% bright & unobstructed.
    """
    canvas = _crop_cover(bg_img, W, H, zoom=1.0, y_bias=0.10).convert("RGBA")
    scrim = _make_vertical_scrim(
        W, H, (10, 10, 12),
        [(0.0, 0), (0.62, 0), (0.74, 118), (0.86, 200), (1.0, 232)],
    )
    canvas.alpha_composite(scrim, (0, 0))
    d = ImageDraw.Draw(canvas)

    sc0 = script["scenes"][0]
    raw_hook = (script.get("cover_line1") or sc0.get("line1") or script.get("headline", "WATCH THIS")).strip()
    # Strictly keep thumbnail hook crisp: max 4 short words, no promotional fluff
    hook_words = raw_hook.split()[:4]
    hook_txt = " ".join(hook_words)
    f_hook = _fit_font(fonts["sans_bold"], hook_txt, 860, 74, 46)
    hb = d.textbbox((0, 0), hook_txt, font=f_hook)
    hw = hb[2] - hb[0]
    hx = (W - hw) // 2
    hy = 1208

    # Soft shadow only — clean editorial creator look, no colored banner box
    for ox, oy in ((3, 4), (0, 3)):
        d.text((hx + ox, hy + oy), hook_txt, font=f_hook, fill=(0, 0, 0, 215))
    d.text((hx, hy), hook_txt, font=f_hook, fill=WARM_CREAM)

    return canvas.convert("RGB")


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
    stock_images: dict | None = None,
    stock_media: dict | None = None,
    cover_source_path: str | None = None,
    day_number: int = 1,
    fps: int = 30,
) -> dict:
    """Render a full-bleed 1080x1920 5-scene Reel MP4 with zero frames and unobstructed faces/jars."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()
    theme = THEMES[(max(1, day_number) - 1) % len(THEMES)]
    accent = theme["accent"]

    jar_img = ImageOps.exif_transpose(Image.open(jar_image_path)).convert("RGB")
    model_img = ImageOps.exif_transpose(Image.open(model_image_path)).convert("RGB")

    media_map = {}
    raw_map = stock_media if stock_media else (stock_images or {})
    for k, v in raw_map.items():
        if isinstance(v, dict):
            media_map[k] = v
        elif isinstance(v, str) and v:
            media_map[k] = {"type": "image", "path": v}

    logo_sm = _prepare_logo(44)

    # Bottom-only scrim: 0% opacity from y=0..1040 so faces, jars & B-roll stay 100% bright & untouched!
    scrim_bottom_only = _make_vertical_scrim(
        W, H, theme["scrim"],
        [(0.0, 22), (0.14, 0), (0.56, 0), (0.64, 128), (0.76, 224), (1.0, 248)],
    )

    scenes_data = script["scenes"]
    mp4_path = os.path.join(output_dir, "latest_post.mp4")
    cover_path = os.path.join(output_dir, "latest_post.jpg")
    total_frames = int(math.ceil(total_duration * fps))

    with tempfile.TemporaryDirectory() as tmpdir:
        scene_broll: dict[int, list[str]] = {}
        scene_stills: dict[int, Image.Image] = {}
        for s_idx, key in enumerate(("scene1", "scene2", "scene3")):
            info = media_map.get(key) or {}
            mtype = info.get("type", "image")
            mpath = info.get("path")
            sc_dur = scene_windows[s_idx]["duration"] + 0.5
            if mtype == "video" and mpath and os.path.exists(mpath):
                try:
                    vf_dir = os.path.join(tmpdir, f"broll_s{s_idx}")
                    frames = _extract_video_frames(mpath, vf_dir, fps=fps, max_sec=sc_dur, tw=W, th=H)
                    if frames:
                        scene_broll[s_idx] = frames
                        scene_stills[s_idx] = Image.open(frames[min(len(frames) - 1, fps)]).convert("RGB")
                        continue
                except Exception as e:
                    print(f"[reel_engine] B-roll extract failed for {key} ({e}); falling back to still image.")
            if mpath and os.path.exists(mpath):
                try:
                    scene_stills[s_idx] = ImageOps.exif_transpose(Image.open(mpath)).convert("RGB")
                    continue
                except Exception:
                    pass
            scene_stills[s_idx] = jar_img if s_idx == 2 else model_img

        cover_img_src = model_img
        if cover_source_path and os.path.exists(cover_source_path):
            try:
                if cover_source_path.lower().endswith((".mp4", ".mov")):
                    cf_jpg = os.path.join(tmpdir, "couple_cover_frame.jpg")
                    subprocess.run(
                        ["ffmpeg", "-y", "-ss", "0.45", "-i", cover_source_path, "-frames:v", "1", "-q:v", "2", cf_jpg],
                        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                    )
                    if os.path.exists(cf_jpg):
                        cover_img_src = ImageOps.exif_transpose(Image.open(cf_jpg)).convert("RGB")
                else:
                    cover_img_src = ImageOps.exif_transpose(Image.open(cover_source_path)).convert("RGB")
            except Exception as e:
                print(f"[reel_engine] Couple cover extract fallback: {e}")
        cover_img = _render_explore_cover(cover_img_src, script, day_number, theme, fonts, logo_sm)
        cover_img.save(cover_path, "JPEG", quality=93)

        def _get_bg(s_idx: int, lt: float, sc_dur: float, y_bias: float = 0.25) -> Image.Image:
            frames = scene_broll.get(s_idx)
            if frames:
                fidx = min(len(frames) - 1, int((lt / max(0.1, sc_dur)) * (len(frames) - 1))) if len(frames) < int(sc_dur * fps) else min(len(frames) - 1, int(lt * fps))
                return Image.open(frames[fidx]).convert("RGB")
            zoom = 1.0 + 0.06 * (lt / max(0.1, sc_dur))
            return _crop_cover(scene_stills[s_idx], W, H, zoom=zoom, y_bias=y_bias)

        def render_frame(t: float) -> Image.Image:
            sc_idx = len(scene_windows) - 1
            for i, win in enumerate(scene_windows):
                if t < win["end"]:
                    sc_idx = i
                    break
            win = scene_windows[sc_idx]
            lt = max(0.0, t - win["start"])
            sc_dur = max(0.1, win["duration"])
            g_prog = t / max(0.1, total_duration)
            sc = scenes_data[sc_idx]

            # ── SCENE 1: FULL-BLEED HOOK ──
            if sc_idx == 0:
                bg = _get_bg(0, lt, sc_dur, y_bias=0.22).convert("RGBA")
                bg.alpha_composite(scrim_bottom_only, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "HEALTH FACT"), day_number, g_prog, fonts, theme)
                d = ImageDraw.Draw(bg)
                _draw_lower_headline(
                    d,
                    sc.get("line1", "DAILY FOOD FACT").upper(),
                    sc.get("line2", "KNOW THE TRUTH.").upper(),
                    sc.get("save_cue"),
                    theme, fonts, y_top=1182, p_in=_prog(lt, 0.0, 0.28),
                )
                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx, y_pos=1392)
                return bg.convert("RGB")

            # ── SCENE 2: FULL-BLEED PROBLEM FACT ──
            if sc_idx == 1:
                bg = _get_bg(1, lt, sc_dur, y_bias=0.25).convert("RGBA")
                bg.alpha_composite(scrim_bottom_only, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "THE REALITY"), day_number, g_prog, fonts, theme)
                d = ImageDraw.Draw(bg)
                facts = sc.get("problem_facts") or []
                sub_line = f"{facts[0][0]}  •  {facts[1][0]}" if len(facts) >= 2 else (facts[0][0] if facts else "")
                _draw_lower_headline(
                    d,
                    sc.get("bad_label", "FRIED SNACKS").upper(),
                    sub_line if sub_line else None,
                    None,
                    theme, fonts, y_top=1205, p_in=_prog(lt, 0.0, 0.30),
                )
                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx, y_pos=1392)
                return bg.convert("RGB")

            # ── SCENE 3: FULL-BLEED AUTHENTIC LOCAL B-ROLL (NO chopped top half, NO opaque table!) ──
            if sc_idx == 2:
                bg = _get_bg(2, lt, sc_dur, y_bias=0.32).convert("RGBA")
                bg.alpha_composite(scrim_bottom_only, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "THE SMART SWAP"), day_number, g_prog, fonts, theme)
                d = ImageDraw.Draw(bg)
                rows = sc.get("compare_rows") or [
                    ["Calories", "~530 kcal", "~347 kcal"],
                    ["Oil", "Palm Oil", "Olive Oil"],
                    ["Protein", "Low", "~9.7g"],
                ]
                # Ultra-compact horizontal 3-chip bar inside bottom dock (y=1246..1358) — upper 65% untouched!
                chip_gap = 12
                chip_w = (SAFE_W - chip_gap * 2) // 3
                cy_bar = 1246
                p_bar = _prog(lt, 0.12, 0.32)
                oy = int(14 * (1 - p_bar))
                f_ck = _load_font(fonts["sans_bold"], 17)
                for idx_r, row in enumerate(rows[:3]):
                    cx0 = SAFE_LEFT + idx_r * (chip_w + chip_gap)
                    d.rounded_rectangle(
                        (cx0, cy_bar + oy, cx0 + chip_w, cy_bar + oy + 96),
                        radius=14,
                        fill=(14, 18, 16, 212),
                        outline=accent + (185,),
                        width=2,
                    )
                    lbl = str(row[0]).upper()
                    good_v = str(row[2])
                    lb = d.textbbox((0, 0), lbl, font=f_ck)
                    d.text((cx0 + (chip_w - (lb[2] - lb[0])) // 2, cy_bar + oy + 14), lbl, font=f_ck, fill=accent)
                    fgv = _fit_font(fonts["sans_bold"], good_v, chip_w - 16, 24, 16)
                    vb = d.textbbox((0, 0), good_v, font=fgv)
                    d.text((cx0 + (chip_w - (vb[2] - vb[0])) // 2, cy_bar + oy + 46), good_v, font=fgv, fill=WARM_CREAM)

                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx, y_pos=1392)
                return bg.convert("RGB")

            # ── SCENE 4: FULL-BLEED REAL MODEL PHOTO (100% unobstructed face & jar!) ──
            if sc_idx == 3:
                zoom = 1.0 + 0.05 * (lt / sc_dur)
                bg = _crop_cover(model_img, W, H, zoom=zoom, y_bias=0.09).convert("RGBA")
                bg.alpha_composite(scrim_bottom_only, (0, 0))
                _draw_safe_top_bar(bg, sc.get("tag", "YUMMY MITHILA"), day_number, g_prog, fonts, theme, show_logo=logo_sm)
                d = ImageDraw.Draw(bg)
                badges = sc.get("badges", ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"])[:3]
                _draw_lower_headline(
                    d,
                    sc.get("brand_headline", "Yummy Mithila Roasted Makhana"),
                    None,
                    "  •  ".join(badges),
                    theme, fonts, y_top=1246, p_in=_prog(lt, 0.08, 0.32),
                )
                _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx, y_pos=1392)
                return bg.convert("RGB")

            # ── SCENE 5: FULL-BLEED PRODUCT JAR + CLEAN BOTTOM CTA (NO boxed phone or jar frame!) ──
            zoom = 1.0 + 0.05 * (lt / sc_dur)
            yb = 0.16 if _is_model_filename(jar_image_path) else 0.42
            bg = _crop_cover(jar_img, W, H, zoom=zoom, y_bias=yb).convert("RGBA")
            bg.alpha_composite(scrim_bottom_only, (0, 0))
            _draw_safe_top_bar(bg, "ORDER ON FLIPKART", day_number, g_prog, fonts, theme, show_logo=logo_sm)
            d = ImageDraw.Draw(bg)
            _draw_lower_headline(
                d,
                'COMMENT "MAKHANA"',
                "GET FLIPKART LINKS IN DM",
                sc.get("comment_cta", "Search 'Yummy Mithila' on Flipkart"),
                theme, fonts, y_top=1182, p_in=_prog(lt, 0.0, 0.28),
            )
            _draw_safe_karaoke(bg, t, word_timings, fonts, theme, sc_idx, y_pos=1392)
            return bg.convert("RGB")

        for idx in range(total_frames):
            render_frame(idx / fps).save(os.path.join(tmpdir, f"frame_{idx:04d}.jpg"), "JPEG", quality=88)

        if music_path and os.path.exists(music_path):
            fade_out = max(0.5, total_duration - 1.2)
            filter_audio = (
                f"[1:a]volume=1.15[vo];"
                f"[2:a]volume=0.14,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.2f}:d=1.2[bg];"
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

    return {
        "jpg_path": cover_path,
        "mp4_path": mp4_path,
        "duration": total_duration,
        "theme": theme["name"],
    }
