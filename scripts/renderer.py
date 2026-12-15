"""Premium editorial graphic & animated MP4 renderer for Yummy Mithila (zero watermarks)."""
import math
import os
import subprocess
import tempfile
import textwrap
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from ensure_fonts import ensure_fonts

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGO_PATH = os.path.join(ROOT, "assets", "brand", "logo.png")
FLIPKART_PATH = os.path.join(ROOT, "assets", "brand", "flipkart_logo.png")

THEMES = [
    {
        "name": "Saffron Parchment",
        "bg_top": (252, 245, 232),
        "bg_bottom": (244, 229, 202),
        "card_bg": (255, 251, 244),
        "primary": (36, 22, 14),
        "secondary": (105, 74, 52),
        "accent": (166, 75, 34),
        "gold": (235, 166, 20),
        "pill_bg": (243, 226, 202),
        "pill_text": (132, 54, 20),
        "cta_bg": (36, 22, 14),
        "cta_text": (255, 248, 236),
        "cta_sub": (245, 196, 86),
        "border": (228, 198, 152),
    },
    {
        "name": "Royal Mithila Forest",
        "bg_top": (22, 58, 41),
        "bg_bottom": (14, 38, 27),
        "card_bg": (30, 74, 52),
        "primary": (255, 249, 236),
        "secondary": (212, 227, 214),
        "accent": (245, 176, 20),
        "gold": (245, 176, 20),
        "pill_bg": (37, 88, 63),
        "pill_text": (255, 222, 130),
        "cta_bg": (255, 248, 234),
        "cta_text": (22, 58, 41),
        "cta_sub": (166, 75, 34),
        "border": (62, 118, 86),
    },
    {
        "name": "Spiced Terracotta",
        "bg_top": (122, 46, 20),
        "bg_bottom": (78, 26, 10),
        "card_bg": (142, 56, 26),
        "primary": (255, 248, 236),
        "secondary": (244, 216, 192),
        "accent": (248, 186, 48),
        "gold": (248, 186, 48),
        "pill_bg": (158, 66, 32),
        "pill_text": (255, 232, 170),
        "cta_bg": (255, 248, 236),
        "cta_text": (92, 32, 12),
        "cta_sub": (166, 75, 34),
        "border": (196, 104, 62),
    },
    {
        "name": "Midnight Gold",
        "bg_top": (28, 22, 18),
        "bg_bottom": (15, 12, 10),
        "card_bg": (40, 32, 26),
        "primary": (255, 249, 238),
        "secondary": (216, 200, 182),
        "accent": (245, 176, 20),
        "gold": (245, 176, 20),
        "pill_bg": (56, 44, 34),
        "pill_text": (252, 205, 86),
        "cta_bg": (255, 248, 236),
        "cta_text": (28, 22, 18),
        "cta_sub": (166, 75, 34),
        "border": (92, 72, 52),
    },
]


def _ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _progress(t: float, start: float, duration: float) -> float:
    if duration <= 0:
        return 1.0 if t >= start else 0.0
    return _ease_out_cubic((t - start) / duration)


def _load_font(path: str | None, size: int) -> ImageFont.FreeTypeFont:
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def _make_gradient_bg(w: int, h: int, top: tuple, bottom: tuple) -> Image.Image:
    grad = Image.new("RGB", (1, h))
    px = grad.load()
    for y in range(h):
        r = y / max(1, h - 1)
        px[0, y] = (
            int(top[0] + (bottom[0] - top[0]) * r),
            int(top[1] + (bottom[1] - top[1]) * r),
            int(top[2] + (bottom[2] - top[2]) * r),
        )
    bg = grad.resize((w, h), Image.Resampling.BILINEAR).convert("RGBA")

    # Subtle decorative Mithila-inspired corner arcs
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    ring_col = (245, 176, 20, 26)
    for r in (260, 320, 380):
        d.ellipse((-r // 2, -r // 2, r, r), outline=ring_col, width=3)
        d.ellipse((w - r, h - r, w + r // 2, h + r // 2), outline=ring_col, width=3)
    return Image.alpha_composite(bg, overlay)


def _crop_cover(img: Image.Image, target_w: int, target_h: int, zoom: float = 1.0) -> Image.Image:
    iw, ih = img.size
    target_ratio = target_w / target_h
    img_ratio = iw / ih
    if img_ratio > target_ratio:
        new_h = ih
        new_w = int(ih * target_ratio)
    else:
        new_w = iw
        new_h = int(iw / target_ratio)

    # Apply subtle Ken Burns zoom inside crop box
    zw = max(10, int(new_w / zoom))
    zh = max(10, int(new_h / zoom))
    left = (iw - zw) // 2
    top = int((ih - zh) * 0.42)  # slightly higher bias keeps product jars & faces framed nicely
    top = max(0, min(ih - zh, top))
    cropped = img.crop((left, top, left + zw, top + zh))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _rounded_mask(w: int, h: int, radius: int) -> Image.Image:
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((0, 0, w, h), radius=radius, fill=255)
    return mask


def _paste_with_alpha(canvas: Image.Image, layer: Image.Image, pos: tuple[int, int], opacity: float):
    if opacity <= 0.01:
        return
    if opacity < 0.99:
        r, g, b, a = layer.split()
        a = a.point(lambda p: int(p * opacity))
        layer = Image.merge("RGBA", (r, g, b, a))
    canvas.alpha_composite(layer, pos)


def _trim_transparent(img: Image.Image) -> Image.Image:
    bbox = img.getbbox()
    return img.crop(bbox) if bbox else img


def _prepare_flipkart_badge(max_w: int, max_h: int) -> Image.Image | None:
    if not os.path.exists(FLIPKART_PATH):
        return None
    fk = Image.open(FLIPKART_PATH).convert("RGBA")
    # Convert near-white background to transparent cleanly
    datas = fk.getdata()
    cleaned = []
    for r, g, b, a in datas:
        if r > 242 and g > 242 and b > 242:
            cleaned.append((255, 255, 255, 0))
        else:
            cleaned.append((r, g, b, a))
    fk.putdata(cleaned)
    fk = _trim_transparent(fk)
    fk.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    return fk


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def _build_static_layers(
    mode: str,
    copy_data: dict,
    theme: dict,
    fonts: dict,
    canvas_w: int,
    canvas_h: int,
) -> dict:
    """Pre-render crisp text, logo, pills, and CTA layers once for fast 30fps compositing."""
    is_vertical = canvas_h >= 1800  # 1080x1920 Story/Reel vs 1080x1350 static post
    pad = 72

    f_eyebrow = _load_font(fonts["sans_bold"], 26 if is_vertical else 24)
    f_headline = _load_font(fonts["serif_bold"], 74 if is_vertical else 60)
    f_sub = _load_font(fonts["sans_medium"], 34 if is_vertical else 28)
    f_pill = _load_font(fonts["sans_semibold"], 25 if is_vertical else 22)
    f_cta = _load_font(fonts["sans_bold"], 34 if is_vertical else 29)
    f_cta_sub = _load_font(fonts["sans_medium"], 23 if is_vertical else 20)

    # 1. Header layer (Logo + Eyebrow pill)
    header = Image.new("RGBA", (canvas_w, 220), (0, 0, 0, 0))
    hd = ImageDraw.Draw(header)
    if os.path.exists(LOGO_PATH):
        logo = _trim_transparent(Image.open(LOGO_PATH).convert("RGBA"))
        logo_size = 132 if is_vertical else 112
        logo.thumbnail((logo_size, logo_size), Image.Resampling.LANCZOS)
        # Soft light medallion behind logo for dark themes
        if sum(theme["bg_top"]) < 380:
            med_r = logo_size // 2 + 12
            cx = pad + logo.width // 2
            cy = 44 + logo.height // 2
            hd.ellipse((cx - med_r, cy - med_r, cx + med_r, cy + med_r), fill=(255, 250, 240, 240))
        header.alpha_composite(logo, (pad, 44))

    eyebrow_txt = copy_data.get("eyebrow", "YUMMY MITHILA").upper()
    eb_box = hd.textbbox((0, 0), eyebrow_txt, font=f_eyebrow)
    eb_w = (eb_box[2] - eb_box[0]) + 46
    eb_h = 52
    eb_x = canvas_w - pad - eb_w
    eb_y = 78
    hd.rounded_rectangle((eb_x, eb_y, eb_x + eb_w, eb_y + eb_h), radius=26, fill=theme["pill_bg"], outline=theme["border"], width=2)
    hd.text((eb_x + 23, eb_y + 11), eyebrow_txt, font=f_eyebrow, fill=theme["pill_text"])

    # 2. Text block layer (Headline + Subheadline/Habit tip)
    text_layer = Image.new("RGBA", (canvas_w, 420), (0, 0, 0, 0))
    td = ImageDraw.Draw(text_layer)
    headline = copy_data.get("headline", "Crunch Smart. Feel Light.")
    h_lines = _wrap_text(td, headline, f_headline, canvas_w - 2 * pad)[:2]
    y = 10
    for line in h_lines:
        lb = td.textbbox((0, 0), line, font=f_headline)
        lw = lb[2] - lb[0]
        td.text(((canvas_w - lw) // 2, y), line, font=f_headline, fill=theme["primary"])
        y += int((lb[3] - lb[1]) * 1.24) + 6

    # Decorative gold divider bar
    bar_w = 120
    td.rounded_rectangle(((canvas_w - bar_w) // 2, y + 18, (canvas_w + bar_w) // 2, y + 24), radius=3, fill=theme["gold"])
    y += 46

    body_txt = copy_data.get("subheadline") if mode == "post" else copy_data.get("habit_tip", "")
    b_lines = _wrap_text(td, body_txt, f_sub, canvas_w - 2 * pad - 20)[:3]
    for line in b_lines:
        lb = td.textbbox((0, 0), line, font=f_sub)
        lw = lb[2] - lb[0]
        td.text(((canvas_w - lw) // 2, y), line, font=f_sub, fill=theme["secondary"])
        y += int((lb[3] - lb[1]) * 1.32) + 4

    # 3. Benefit pills layer (for Post) or Brand Trust strip (for Story)
    pills_layer = Image.new("RGBA", (canvas_w, 90), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pills_layer)
    pills = copy_data.get("pills") if mode == "post" else ["100% Homemade", "Olive Oil Roasted", "Preservative-Free"]
    pills = pills[:3]
    pill_boxes = []
    gap = 18
    total_w = 0
    for txt in pills:
        bb = pd.textbbox((0, 0), txt, font=f_pill)
        pw = (bb[2] - bb[0]) + 40
        pill_boxes.append((txt, pw))
        total_w += pw
    total_w += gap * max(0, len(pill_boxes) - 1)
    px = (canvas_w - total_w) // 2
    for txt, pw in pill_boxes:
        pd.rounded_rectangle((px, 14, px + pw, 68), radius=27, fill=theme["pill_bg"], outline=theme["border"], width=2)
        bb = pd.textbbox((0, 0), txt, font=f_pill)
        tw = bb[2] - bb[0]
        pd.text((px + (pw - tw) // 2, 26), txt, font=f_pill, fill=theme["pill_text"])
        px += pw + gap

    # 4. Bottom Flipkart CTA Card (with official Flipkart logo!)
    cta_h = 176 if is_vertical else 148
    cta_w = canvas_w - 2 * pad
    cta_layer = Image.new("RGBA", (cta_w, cta_h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cta_layer)
    cd.rounded_rectangle((0, 0, cta_w, cta_h), radius=34, fill=theme["cta_bg"], outline=theme["gold"], width=3)

    fk_badge = _prepare_flipkart_badge(210, 84)
    text_x = 38
    if fk_badge:
        # Clean white pill container on the right for the Flipkart logo so it always pops
        box_w = fk_badge.width + 40
        box_h = cta_h - 48
        bx = cta_w - box_w - 26
        by = 24
        cd.rounded_rectangle((bx, by, bx + box_w, by + box_h), radius=24, fill=(255, 255, 255, 255))
        cta_layer.alpha_composite(fk_badge, (bx + 20, by + (box_h - fk_badge.height) // 2))

    cta_title = "Buy on Flipkart" if mode == "post" else "Buy Healthy Makhana"
    cta_sub = "Search 'Yummy Mithila' • Order Today" if mode == "post" else "Yummy Mithila • Available on Flipkart"
    cd.text((text_x, 36 if is_vertical else 28), cta_title, font=f_cta, fill=theme["cta_text"])
    cd.text((text_x, 92 if is_vertical else 78), cta_sub, font=f_cta_sub, fill=theme["cta_sub"])

    return {
        "header": header,
        "text_layer": text_layer,
        "pills_layer": pills_layer,
        "cta_layer": cta_layer,
        "cta_x": pad,
        "is_vertical": is_vertical,
        "pad": pad,
    }


def render_creative(
    mode: str,
    image_path: str,
    copy_data: dict,
    output_dir: str,
    theme_index: int = 0,
    make_video: bool = True,
    duration_sec: float = 6.5,
    fps: int = 30,
    music_path: str | None = None,
) -> dict:
    """Render static JPG + optional smooth animated MP4 (1080x1920 or 1080x1350)."""
    os.makedirs(output_dir, exist_ok=True)
    fonts = ensure_fonts()
    theme = THEMES[theme_index % len(THEMES)]

    canvas_w = 1080
    canvas_h = 1920 if (mode == "story" or make_video) else 1350
    is_vertical = canvas_h == 1920

    base_bg = _make_gradient_bg(canvas_w, canvas_h, theme["bg_top"], theme["bg_bottom"])
    layers = _build_static_layers(mode, copy_data, theme, fonts, canvas_w, canvas_h)

    # Load and EXIF-orient product image
    src_img = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")

    # Layout coordinates
    pad = layers["pad"]
    photo_w = canvas_w - 2 * pad
    photo_h = 790 if is_vertical else 560
    photo_x = pad
    photo_y = 228 if is_vertical else 188
    text_y = photo_y + photo_h + (48 if is_vertical else 32)
    pills_y = text_y + (345 if is_vertical else 255)
    cta_y = canvas_h - layers["cta_layer"].height - (96 if is_vertical else 52)

    mask = _rounded_mask(photo_w, photo_h, 40)

    # Pre-build soft drop shadow for photo card
    shadow_pad = 36
    shadow = Image.new("RGBA", (photo_w + shadow_pad * 2, photo_h + shadow_pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        (shadow_pad, shadow_pad + 12, shadow_pad + photo_w, shadow_pad + photo_h + 12),
        radius=40,
        fill=(0, 0, 0, 75),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))

    def compose_frame(t: float) -> Image.Image:
        frame = base_bg.copy()

        # 1. Header fade & gentle slide down
        p_head = _progress(t, 0.0, 0.55)
        _paste_with_alpha(frame, layers["header"], (0, int(-26 * (1 - p_head))), p_head)

        # 2. Product Photo Card with smooth Ken Burns zoom (1.0 -> 1.075)
        p_photo = _progress(t, 0.18, 0.75)
        zoom = 1.0 + 0.075 * min(1.0, t / max(0.1, duration_sec))
        photo_crop = _crop_cover(src_img, photo_w, photo_h, zoom=zoom).convert("RGBA")
        card = Image.new("RGBA", (photo_w, photo_h), (0, 0, 0, 0))
        card.paste(photo_crop, (0, 0), mask)
        # Subtle golden inner frame
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((2, 2, photo_w - 3, photo_h - 3), radius=39, outline=theme["gold"] + (190,), width=4)

        dy_photo = int(34 * (1 - p_photo))
        _paste_with_alpha(frame, shadow, (photo_x - shadow_pad, photo_y - shadow_pad + dy_photo), p_photo * 0.9)
        _paste_with_alpha(frame, card, (photo_x, photo_y + dy_photo), p_photo)

        # 3. Headline + Subheadline/Tip
        p_text = _progress(t, 0.55, 0.70)
        _paste_with_alpha(frame, layers["text_layer"], (0, text_y + int(36 * (1 - p_text))), p_text)

        # 4. Benefit / Trust Pills
        p_pills = _progress(t, 0.95, 0.60)
        _paste_with_alpha(frame, layers["pills_layer"], (0, pills_y + int(24 * (1 - p_pills))), p_pills)

        # 5. Flipkart CTA Card with subtle shimmer highlight pass
        p_cta = _progress(t, 1.30, 0.65)
        cta_img = layers["cta_layer"].copy()
        if t > 2.2:
            cycle = ((t - 2.2) % 2.4) / 2.4
            if cycle < 0.45:
                sx = int(-180 + (cta_img.width + 360) * (cycle / 0.45))
                shimmer = Image.new("RGBA", cta_img.size, (0, 0, 0, 0))
                shd = ImageDraw.Draw(shimmer)
                shd.polygon(
                    [(sx, 0), (sx + 90, 0), (sx + 30, cta_img.height), (sx - 60, cta_img.height)],
                    fill=(255, 255, 255, 38),
                )
                cta_mask = _rounded_mask(cta_img.width, cta_img.height, 34)
                cta_img.paste(Image.alpha_composite(cta_img, shimmer), (0, 0), cta_mask)
        _paste_with_alpha(frame, cta_img, (layers["cta_x"], cta_y + int(40 * (1 - p_cta))), p_cta)

        # 6. Subtle bottom progress accent line (animated for video)
        if make_video:
            prog_w = int((canvas_w - 2 * pad) * min(1.0, t / max(0.1, duration_sec)))
            fd = ImageDraw.Draw(frame)
            bar_y = canvas_h - 42
            fd.rounded_rectangle((pad, bar_y, canvas_w - pad, bar_y + 6), radius=3, fill=theme["border"] + (100,))
            if prog_w > 6:
                fd.rounded_rectangle((pad, bar_y, pad + prog_w, bar_y + 6), radius=3, fill=theme["gold"] + (255,))

        return frame.convert("RGB")

    # Save crisp static JPG (at fully-revealed state)
    jpg_name = f"latest_{mode}.jpg"
    jpg_path = os.path.join(output_dir, jpg_name)
    final_frame = compose_frame(duration_sec * 0.75)
    final_frame.save(jpg_path, "JPEG", quality=93, optimize=True)

    mp4_path = None
    if make_video:
        mp4_name = f"latest_{mode}.mp4"
        mp4_path = os.path.join(output_dir, mp4_name)
        total_frames = int(duration_sec * fps)
        with tempfile.TemporaryDirectory() as tmpdir:
            for idx in range(total_frames):
                t = idx / fps
                f_img = compose_frame(t)
                f_img.save(os.path.join(tmpdir, f"frame_{idx:04d}.jpg"), "JPEG", quality=90)

            music_dir = os.path.join(ROOT, "assets", "music")
            music_files = sorted(
                os.path.join(music_dir, f)
                for f in os.listdir(music_dir)
                if not f.startswith(".") and f.lower().endswith((".mp3", ".wav", ".m4a", ".aac"))
            ) if os.path.isdir(music_dir) else []

            track = music_path if (music_path and os.path.exists(music_path)) else (music_files[theme_index % len(music_files)] if music_files else None)
            if track:
                start_offset = (theme_index * 12) % 36
                fade_out_start = max(0.5, duration_sec - 1.0)
                cmd = [
                    "ffmpeg", "-y",
                    "-framerate", str(fps),
                    "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                    "-ss", str(start_offset), "-stream_loop", "-1", "-i", track,
                    "-t", f"{duration_sec:.2f}",
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    "-profile:v", "high",
                    "-level", "4.0",
                    "-crf", "20",
                    "-af", f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_start:.2f}:d=1.0,volume=0.85",
                    "-c:a", "aac",
                    "-b:a", "128k",
                    "-shortest",
                    "-movflags", "+faststart",
                    mp4_path,
                ]
            else:
                cmd = [
                    "ffmpeg", "-y",
                    "-framerate", str(fps),
                    "-i", os.path.join(tmpdir, "frame_%04d.jpg"),
                    "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    "-profile:v", "high",
                    "-level", "4.0",
                    "-crf", "20",
                    "-c:a", "aac",
                    "-b:a", "128k",
                    "-shortest",
                    "-movflags", "+faststart",
                    mp4_path,
                ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    return {
        "theme": theme["name"],
        "jpg_path": jpg_path,
        "mp4_path": mp4_path,
    }
