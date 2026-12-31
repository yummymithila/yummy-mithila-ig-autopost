"""
Full-Bleed, Unobstructed 20-Second Instagram Story Engine (v3) for Yummy Mithila.
- Every B-roll video & product/model photo fills the ENTIRE 1080x1920 frame edge-to-edge.
- ZERO Polaroid frames, ZERO inset boxes, ZERO chopped split sheets, ZERO opaque middle cards.
- Upper & middle frame (y=320..1240) stays 100% BRIGHT, CLEAR & UNOBSTRUCTED — NEVER writes over faces, jars, or major display items.
- Compact, readable copy sits strictly inside the bottom safe dock (y=1240..1535) with a gentle bottom-only scrim.
- 4 rotating color accents so consecutive Stories stay fresh without hiding the visuals.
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

# Instagram Stories Safe Zone
SAFE_TOP = 260
SAFE_BOTTOM = 1560
SAFE_LEFT = 72
SAFE_RIGHT = W - 72
SAFE_W = SAFE_RIGHT - SAFE_LEFT  # 936px

WHITE = (255, 255, 255)
WARM_CREAM = (252, 248, 240)

STORY_LAYOUTS = [
    {
        "id": "forest",
        "name": "Full-Bleed Forest Gold",
        "accent": (244, 198, 76),
        "accent_fg": (20, 22, 18),
        "scrim": (12, 18, 14),
        "pills": ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"],
    },
    {
        "id": "cinema",
        "name": "Full-Bleed Warm Amber",
        "accent": (255, 190, 92),
        "accent_fg": (24, 16, 12),
        "scrim": (18, 12, 10),
        "pills": ["Zero Palm Oil", "Small-Batch Roasted", "Bold Indian Spices"],
    },
    {
        "id": "indigo",
        "name": "Full-Bleed Royal Gold",
        "accent": (255, 212, 86),
        "accent_fg": (18, 20, 32),
        "scrim": (12, 16, 28),
        "pills": ["Light & Crispy", "Roasted, Never Fried", "Fresh Packed Jars"],
    },
    {
        "id": "mint",
        "name": "Full-Bleed Fresh Mint",
        "accent": (124, 232, 182),
        "accent_fg": (16, 26, 20),
        "scrim": (14, 18, 16),
        "pills": ["High-Fiber Fox Nuts", "Clean Spice Blend", "Family Approved"],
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
    pattern = os.path.join(out_dir, "sbroll_%04d.jpg")
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-t", f"{max_sec:.2f}", "-vf", vf, "-q:v", "4", pattern],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    return sorted(
        os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("sbroll_") and f.endswith(".jpg")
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


def _draw_header(canvas: Image.Image, layout: dict, pill_text: str, beat_idx: int, fonts: dict, logo_sm: Image.Image | None):
    d = ImageDraw.Draw(canvas)
    f_pill = _load_font(fonts["sans_bold"], 20)
    y = SAFE_TOP
    x = SAFE_LEFT

    if logo_sm:
        d.ellipse((x - 3, y - 3, x + logo_sm.width + 3, y + logo_sm.height + 3), fill=WHITE + (242,))
        canvas.alpha_composite(logo_sm, (x, y))
        x += logo_sm.width + 12

    txt = pill_text.upper()
    tb = d.textbbox((0, 0), txt, font=f_pill)
    pw = (tb[2] - tb[0]) + 28
    d.rounded_rectangle((x, y + 3, x + pw, y + 41), radius=19, fill=(14, 16, 16, 160), outline=layout["accent"] + (185,), width=2)
    d.text((x + 14, y + 11), txt, font=f_pill, fill=layout["accent"])

    # Slim 4-dash progress indicator at top-right safe edge
    bw, gap = 26, 8
    sx = SAFE_RIGHT - (4 * bw + 3 * gap)
    for i in range(4):
        col = layout["accent"] if i == beat_idx else (225, 225, 225, 130)
        d.rounded_rectangle((sx + i * (bw + gap), y + 18, sx + i * (bw + gap) + bw, y + 25), radius=4, fill=col)


def _draw_bottom_dock(
    d: ImageDraw.ImageDraw,
    layout: dict,
    fonts: dict,
    headline: str,
    sub: str | None = None,
    badge: str | None = None,
    y_top: int = 1280,
    p_in: float = 1.0,
):
    """Minimal, punchy caption strictly inside the bottom safe dock (y>=1250)."""
    oy = int(16 * (1 - p_in))
    y = y_top + oy
    if badge:
        fb = _load_font(fonts["sans_bold"], 20)
        bb = d.textbbox((0, 0), badge.upper(), font=fb)
        bw = (bb[2] - bb[0]) + 28
        d.rounded_rectangle((SAFE_LEFT, y, SAFE_LEFT + bw, y + 38), radius=19, fill=layout["accent"])
        d.text((SAFE_LEFT + 14, y + 8), badge.upper(), font=fb, fill=layout["accent_fg"])
        y += 50

    fh = _fit_font(fonts["sans_bold"], headline, SAFE_W, 54, 34)
    d.text((SAFE_LEFT + 2, y + 3), headline, font=fh, fill=(0, 0, 0, 210))
    d.text((SAFE_LEFT, y), headline, font=fh, fill=WARM_CREAM)
    hb = d.textbbox((0, 0), headline, font=fh)
    y += (hb[3] - hb[1]) + 18

    if sub:
        fs = _fit_font(fonts["sans_medium"], sub, SAFE_W, 27, 20)
        d.text((SAFE_LEFT + 1, y + 2), sub, font=fs, fill=(0, 0, 0, 200))
        d.text((SAFE_LEFT, y), sub, font=fs, fill=(232, 234, 230))


def render_morning_story(
    story_data: dict,
    jar_image_path: str,
    stock_image_path: str | None,
    output_dir: str,
    story_media: dict | None = None,
    story_media_b2: dict | None = None,
    product_image_path: str | None = None,
    story_index: int = 0,
    music_path: str | None = None,
    voiceover_path: str | None = None,
    beat_windows: list[dict] | None = None,
    duration_sec: float = 20.0,
    fps: int = 30,
) -> dict:
    """Render a full-bleed 1080x1920 Story MP4 with zero frames and unobstructed faces/jars."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()
    layout = STORY_LAYOUTS[story_index % len(STORY_LAYOUTS)]

    jar_img = ImageOps.exif_transpose(Image.open(jar_image_path)).convert("RGB")
    prod_path = product_image_path if (product_image_path and os.path.exists(product_image_path)) else jar_image_path
    prod_img = ImageOps.exif_transpose(Image.open(prod_path)).convert("RGB")
    fallback_stock = stock_image_path
    if story_media and story_media.get("type") == "image" and story_media.get("path"):
        fallback_stock = story_media["path"]
    stock_img = (
        ImageOps.exif_transpose(Image.open(fallback_stock)).convert("RGB")
        if fallback_stock and os.path.exists(fallback_stock)
        else jar_img
    )
    logo_sm = _prepare_logo(44)
    is_model_shot = _is_model_filename(jar_image_path)

    # Bottom-only scrim: 0% opacity across y=0..1080 so faces, hands & jars stay crystal clear!
    scrim_bottom = _make_vertical_scrim(
        W, H, layout["scrim"],
        [(0.0, 24), (0.14, 0), (0.58, 0), (0.68, 132), (0.82, 224), (1.0, 248)],
    )

    beat_dur = duration_sec / 4.0

    with tempfile.TemporaryDirectory() as tmpdir:
        broll_frames_1: list[str] = []
        broll_frames_2: list[str] = []
        if story_media and story_media.get("type") == "video" and story_media.get("path") and os.path.exists(story_media["path"]):
            try:
                broll_frames_1 = _extract_video_frames(
                    story_media["path"],
                    os.path.join(tmpdir, "broll_b1"),
                    fps=fps,
                    max_sec=min(9.0, duration_sec * 0.45),
                    tw=W,
                    th=H,
                )
            except Exception as e:
                print(f"[story_engine] Beat 1 B-roll extract fallback: {e}")
        if story_media_b2 and story_media_b2.get("type") == "video" and story_media_b2.get("path") and os.path.exists(story_media_b2["path"]):
            try:
                broll_frames_2 = _extract_video_frames(
                    story_media_b2["path"],
                    os.path.join(tmpdir, "broll_b2"),
                    fps=fps,
                    max_sec=min(9.0, duration_sec * 0.45),
                    tw=W,
                    th=H,
                )
            except Exception as e:
                print(f"[story_engine] Beat 2 B-roll extract fallback: {e}")
        b2_still_img = stock_img
        if story_media_b2 and story_media_b2.get("type") == "image" and story_media_b2.get("path") and os.path.exists(story_media_b2["path"]):
            try:
                b2_still_img = ImageOps.exif_transpose(Image.open(story_media_b2["path"])).convert("RGB")
            except Exception:
                pass

        def _get_beat_frame(beat_i: int, lt: float, b_dur: float, zoom: float = 1.0, y_bias: float = 0.20) -> Image.Image:
            frames = broll_frames_1 if beat_i == 0 else broll_frames_2
            if frames:
                # Smooth speed-fit instead of jarring mid-beat loop repeats
                if len(frames) < int(b_dur * fps):
                    fidx = min(len(frames) - 1, int((lt / max(0.1, b_dur)) * (len(frames) - 1)))
                else:
                    fidx = min(len(frames) - 1, int(lt * fps))
                return Image.open(frames[fidx]).convert("RGB")
            fallback_im = stock_img if beat_i == 0 else b2_still_img
            return _crop_cover(fallback_im, W, H, zoom=zoom, y_bias=y_bias)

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

            zoom = 1.0 + 0.05 * (lt / cur_beat_dur)

            # Beats 1 & 2: Full-bleed B-roll video (or fresh stock photo)
            if beat in (0, 1):
                canvas = _get_beat_frame(beat, lt, cur_beat_dur, zoom=zoom, y_bias=0.16).convert("RGBA")
                canvas.alpha_composite(scrim_bottom, (0, 0))
                _draw_header(canvas, layout, story_data.get("eyebrow", "DAILY CHECK"), beat, fonts, logo_sm)
                d = ImageDraw.Draw(canvas)
                if beat == 0:
                    _draw_bottom_dock(
                        d, layout, fonts,
                        headline=story_data.get("poll_question", "What's in your evening snack?"),
                        sub=story_data.get("hook_subnote") or story_data.get("poll_subnote", "Quick honest check before chai time."),
                        badge="SNACK CHECK",
                        y_top=1310,
                        p_in=_prog(lt, 0.0, 0.35),
                    )
                else:
                    chips = story_data.get("benefit_chips") or ["Roasted Not Fried", "High Fiber", "Zero Palm Oil"]
                    _draw_bottom_dock(
                        d, layout, fonts,
                        headline=story_data.get("headline", "Upgrade Your Daily Crunch"),
                        sub="  •  ".join(chips[:3]),
                        badge="WHY MAKHANA",
                        y_top=1310,
                        p_in=_prog(lt, 0.0, 0.35),
                    )
                return canvas.convert("RGB")

            # Beat 3: Full-bleed real Yummy Mithila model / jar photo (zero frames, zero face overlap!)
            if beat == 2:
                canvas = _crop_cover(jar_img, W, H, zoom=zoom, y_bias=0.09 if is_model_shot else 0.40).convert("RGBA")
                canvas.alpha_composite(scrim_bottom, (0, 0))
                _draw_header(canvas, layout, "YUMMY MITHILA", 2, fonts, logo_sm)
                d = ImageDraw.Draw(canvas)
                _draw_bottom_dock(
                    d, layout, fonts,
                    headline="Yummy Mithila Roasted Makhana",
                    sub="  •  ".join(layout["pills"][:3]),
                    badge="REAL INGREDIENTS",
                    y_top=1312,
                    p_in=_prog(lt, 0.0, 0.35),
                )
                return canvas.convert("RGB")

            # Beat 4: Full-bleed product / B-roll finale with clean bottom Flipkart CTA
            canvas = _crop_cover(prod_img, W, H, zoom=1.02 + 0.04 * (lt / cur_beat_dur), y_bias=0.09 if _is_model_filename(prod_path) else 0.40).convert("RGBA")
            canvas.alpha_composite(scrim_bottom, (0, 0))
            _draw_header(canvas, layout, "ORDER DIRECT", 3, fonts, logo_sm)
            d = ImageDraw.Draw(canvas)
            feat = story_data.get("featured_product") or {}
            feat_lbl = feat.get("label", "").strip()
            sub_cta = f"Reply 'MAKHANA' for DM link  •  {feat_lbl}" if feat_lbl else "Reply 'MAKHANA' — we'll DM direct Flipkart links"
            _draw_bottom_dock(
                d, layout, fonts,
                headline="Buy on Flipkart  •  Yummy Mithila",
                sub=sub_cta,
                badge="SHOP NOW",
                y_top=1310,
                p_in=_prog(lt, 0.0, 0.35),
            )
            return canvas.convert("RGB")

        cover_path = os.path.join(output_dir, "latest_story.jpg")
        render_frame(1.4).save(cover_path, "JPEG", quality=93)

        mp4_path = os.path.join(output_dir, "latest_story.mp4")
        total_frames = int(math.ceil(duration_sec * fps))

        for idx in range(total_frames):
            render_frame(idx / fps).save(os.path.join(tmpdir, f"frame_{idx:04d}.jpg"), "JPEG", quality=88)

        fade_out = max(0.5, duration_sec - 1.4)
        has_vo = bool(voiceover_path and os.path.exists(voiceover_path))
        has_bg = bool(music_path and os.path.exists(music_path))
        if has_vo and has_bg:
            filter_audio = (
                f"[1:a]volume=1.15[vo];"
                f"[2:a]volume=0.14,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.2f}:d=1.4[bg];"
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
