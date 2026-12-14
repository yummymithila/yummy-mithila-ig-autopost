"""Ensure premium editorial Google Fonts are available locally for rendering."""
import os
import requests

FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "fonts")

FONT_URLS = {
    "PlayfairDisplay-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",
    "PlusJakartaSans-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf",
    "Poppins-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Bold.ttf",
    "Poppins-SemiBold.ttf": "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-SemiBold.ttf",
    "Poppins-Medium.ttf": "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Medium.ttf",
    "Lora-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/lora/Lora%5Bwght%5D.ttf",
}

SYSTEM_SERIF_FALLBACKS = [
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Baskerville.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]

SYSTEM_SANS_FALLBACKS = [
    "/System/Library/Fonts/Supplemental/Avenir Next.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def ensure_fonts() -> dict:
    os.makedirs(FONTS_DIR, exist_ok=True)
    for filename, url in FONT_URLS.items():
        path = os.path.join(FONTS_DIR, filename)
        if not os.path.exists(path) or os.path.getsize(path) < 10_000:
            try:
                resp = requests.get(url, timeout=20)
                if resp.status_code == 200 and len(resp.content) > 10_000:
                    with open(path, "wb") as f:
                        f.write(resp.content)
            except Exception:
                pass

    def pick(preferred_names, fallbacks):
        for name in preferred_names:
            p = os.path.join(FONTS_DIR, name)
            if os.path.exists(p) and os.path.getsize(p) > 10_000:
                return p
        for p in fallbacks:
            if os.path.exists(p):
                return p
        return None

    return {
        "serif_bold": pick(["PlayfairDisplay-Bold.ttf", "Lora-Bold.ttf"], SYSTEM_SERIF_FALLBACKS),
        "sans_bold": pick(["Poppins-Bold.ttf", "PlusJakartaSans-Bold.ttf"], SYSTEM_SANS_FALLBACKS),
        "sans_semibold": pick(["Poppins-SemiBold.ttf", "Poppins-Bold.ttf"], SYSTEM_SANS_FALLBACKS),
        "sans_medium": pick(["Poppins-Medium.ttf", "Poppins-SemiBold.ttf"], SYSTEM_SANS_FALLBACKS),
    }


if __name__ == "__main__":
    print(ensure_fonts())
