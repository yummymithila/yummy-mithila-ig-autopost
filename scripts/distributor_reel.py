"""Automated 9:16 (1080x1920) B2B Distributor Recruitment Reel Generator & Publisher for @yummymithila.
- Schedule: Twice weekly (Tuesday 1:00 PM IST Hindi + Thursday 12:30 PM IST English).
- Voiceover: Locked Gemini 'Aoede' (1.0x natural pace) with hardened 3x retry edge-tts fallback.
- Visuals: 4 high-retention, 30 fps editorial scenes powered by content-matched royalty-free
  video B-roll (Coverr) / HD photos (Unsplash/Wikimedia) + real uncropped front-branded jar photo
  on Scene 3. Every scene's image/video connects directly to its distributor pain point or CTA.
- Rules: NEVER quotes exact margin % or exact MOQ numbers. Always highlights '+91 77399 21122'
  and 'ritik@yummymithila.com'. Always calls out 'Roasted Makhana' / 'रोस्टेड मखाना'.
"""
import argparse
import datetime
import json
import math
import os
import random
import subprocess
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from linkedin_card import (
    EMAIL_DISPLAY,
    FONTS_DIR,
    LOGO_PATH,
    WHATSAPP_DISPLAY,
    _fit_full_jar,
)
from linkedin_content import CONTACT_BLOCK_EN, CONTACT_BLOCK_HI, HASHTAGS_EN, HASHTAGS_HI
from publish_ig import publish_to_instagram
from stock_media import fetch_scene_media
from voiceover import DEFAULT_VOICE, generate_scene_voiceovers

W, H = 1080, 1920
SAFE_LEFT = 76
SAFE_RIGHT = 895
SAFE_W = SAFE_RIGHT - SAFE_LEFT

ROOT = os.path.dirname(SCRIPT_DIR)
RULES_PATH = os.path.join(ROOT, "config", "rules.json")
HISTORY_PATH = os.path.join(ROOT, "data", "distributor_history.json")
PACKAGING_DIR = os.path.join(ROOT, "assets", "packaging")
MUSIC_DIR = os.path.join(ROOT, "assets", "music")
PUBLISHED_DIR = os.path.join(ROOT, "published")
OUT_MP4 = os.path.join(PUBLISHED_DIR, "latest_distributor_reel.mp4")
OUT_COVER = os.path.join(PUBLISHED_DIR, "latest_distributor_reel_cover.jpg")
PENDING_META = os.path.join(PUBLISHED_DIR, "pending_distributor_meta.json")
AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".aac")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

PALETTES = [
    {
        "id": "forest_gold",
        "bg": (18, 44, 30),
        "scrim": (12, 24, 17),
        "card": (24, 52, 36, 224),
        "ink": (255, 252, 244),
        "accent": (244, 180, 38),
        "accent_fg": (22, 24, 20),
        "muted": (212, 226, 214),
        "bad": (238, 86, 70),
        "wa_bg": (244, 180, 38),
        "wa_fg": (22, 24, 20),
        "em_bg": (176, 50, 26),
        "em_fg": (255, 252, 244),
    },
    {
        "id": "terracotta_cream",
        "bg": (44, 22, 16),
        "scrim": (24, 13, 10),
        "card": (62, 32, 24, 224),
        "ink": (255, 250, 242),
        "accent": (252, 196, 86),
        "accent_fg": (24, 20, 16),
        "muted": (226, 214, 204),
        "bad": (248, 104, 82),
        "wa_bg": (252, 196, 86),
        "wa_fg": (24, 20, 16),
        "em_bg": (26, 62, 42),
        "em_fg": (255, 252, 244),
    },
    {
        "id": "charcoal_gold",
        "bg": (22, 26, 25),
        "scrim": (12, 14, 14),
        "card": (36, 42, 40, 224),
        "ink": (255, 252, 244),
        "accent": (244, 180, 38),
        "accent_fg": (22, 24, 20),
        "muted": (208, 216, 210),
        "bad": (238, 86, 70),
        "wa_bg": (244, 180, 38),
        "wa_fg": (22, 24, 20),
        "em_bg": (186, 54, 28),
        "em_fg": (255, 252, 244),
    },
]

# All 6 approved rotating scripts (3 weeks: Tue HI + Thu EN) with tightly matched royalty-free media queries
SCRIPTS = [
    {
        "id": "hi_high_moq",
        "lang": "hi",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "hook_title": ["ज़्यादा MOQ से", "पूंजी फँस", "रही है?"],
        "hook_sub": "कम MOQ  •  आकर्षक मार्जिन",
        "prob_title": ["ट्रक भर स्टॉक,", "पैसा महीनों", "अटक जाए।"],
        "prob_cards": [
            ("हाई MOQ की शर्त", "मार्केट टेस्ट करने से पहले बड़ा पैसा फँसता है"),
            ("धीमा कैश फ्लो", "वर्किंग कैपिटल महीनों गोदाम में अटक जाती है"),
        ],
        "pitch_title": "रोस्टेड मखाना",
        "pitch_benefits": [
            ("ऑलिव ऑयल रोस्टेड", "छोटा बैच • ज़ीरो प्रिजर्वेटिव्स"),
            ("कम MOQ से शुरुआत", "आकर्षक डिस्ट्रीब्यूटर मार्जिन"),
            ("4 लोकप्रिय फ्लेवर्स", "दरभंगा, बिहार से सीधी सप्लाई"),
        ],
        "cta_title": ["डिस्ट्रीब्यूटर", "बनने के लिए जुड़ें"],
        "media_queries": {
            "s1": ["warehouse cardboard boxes", "stacked boxes storage"],
            "s2": ["business finance calculator", "accounting money bills"],
            "s3": ["healthy roasted snack", "bowl of nuts snack"],
            "s4": ["business handshake partnership", "small business owner smiling"],
        },
        "scenes": [
            {"voiceover_hi": "क्या बड़े एफएमसीजी ब्रांड्स की हाई एमओक्यू की शर्त से आपकी वर्किंग कैपिटल फँस रही है?"},
            {"voiceover_hi": "ट्रक भरकर स्टॉक उठाओ, और फिर मार्केट टेस्ट किए बिना पैसा महीनों अटक जाए — डिस्ट्रीब्यूटर का असली दर्द यही है।"},
            {"voiceover_hi": "इसलिए यमी मिथिला लाया है दरभंगा से छोटे बैच में बना, ऑलिव ऑयल रोस्टेड मखाना — ज़ीरो प्रिजर्वेटिव्स और चार डिमांडिंग फ्लेवर्स। कम एमओक्यू से सुरक्षित शुरुआत करें और बेहतर मार्जिन कमाएं।"},
            {"voiceover_hi": "एफएसएसएआई, जीएसटी रजिस्टर्ड — फ्लिपकार्ट और अमेज़न पर लाइव। अपने शहर के डिस्ट्रीब्यूटर बनने के लिए अभी व्हाट्सऐप करें सात सात तीन नौ नौ दो एक एक दो दो, या ईमेल करें ritik@yummymithila.com!"},
        ],
        "caption_body": (
            "FMCG डिस्ट्रीब्यूटर्स की तलाश है जो हाई MOQ की शर्त में पूंजी फंसाए बिना एक तेज़ी से बिकने वाले "
            "हेल्दी स्नैक्स ब्रांड के साथ जुड़ना चाहते हैं।\n\n"
            "Yummy Mithila का दरभंगा (बिहार) से छोटे बैच का ऑलिव ऑयल रोस्टेड मखाना — ज़ीरो प्रिजर्वेटिव्स और "
            "4 लोकप्रिय फ्लेवर्स में। कम MOQ के साथ सुरक्षित शुरुआत करें और आकर्षक डिस्ट्रीब्यूटर मार्जिन कमाएं।"
        ),
    },
    {
        "id": "en_thin_margins",
        "lang": "en",
        "kicker": "MAKHANA DISTRIBUTORS",
        "hook_title": ["Big Brands,", "Barely Any", "Margin?"],
        "hook_sub": "Low MOQ  •  Healthy Margins",
        "prob_title": ["More Fuel.", "More Effort.", "Tiny Profit."],
        "prob_cards": [
            ("Heavy Competition", "Everyone sells the same snack on the same slab"),
            ("Shrinking Take-Home", "Higher fuel & delivery costs eat into earnings"),
        ],
        "pitch_title": "Roasted Makhana",
        "pitch_benefits": [
            ("Olive-Oil Roasted", "Small-Batch • Zero Preservatives"),
            ("Low MOQ to Start", "Attractive distributor margins"),
            ("4 Bold Flavours", "Direct supply from Darbhanga, Bihar"),
        ],
        "cta_title": ["Connect to", "Distribute"],
        "media_queries": {
            "s1": ["delivery van logistics", "freight truck highway"],
            "s2": ["calculator finance bills", "busy business owner desk"],
            "s3": ["healthy snack bowl", "roasted nuts close up"],
            "s4": ["business handshake partnership", "business meeting smiling"],
        },
        "scenes": [
            {"voiceover_hi": "बड़े ब्रांड्स के स्नैक्स रोज़ बेचकर भी क्या आपके हाथ में बहुत कम मार्जिन बच रहा है?"},
            {"voiceover_hi": "हाई कॉम्पिटिशन और छोटे स्लैब का मतलब है ज़्यादा मेहनत, ज़्यादा खर्च और कम प्रॉफिट।"},
            {"voiceover_hi": "यमी मिथिला रोस्टेड मखाना के साथ जुड़िए — ऑलिव ऑयल रोस्टेड, ज़ीरो प्रिजर्वेटिव्स, दरभंगा से। कम एमओक्यू और आकर्षक डिस्ट्रीब्यूटर मार्जिन के साथ।"},
            {"voiceover_hi": "एफएसएसएआई और जीएसटी कंप्लायंट, फ्लिपकार्ट और अमेज़न पर लाइव। डिस्ट्रीब्यूटर किट के लिए आज ही संपर्क करें: +91 77399 21122 या ritik@yummymithila.com।"},
        ],
        "caption_body": (
            "Looking for FMCG distributors tired of working hard on big-name snacks for razor-thin margins.\n\n"
            "Switch shelf space to Yummy Mithila Roasted Makhana — small-batch, olive-oil roasted, zero preservatives, "
            "crafted in Darbhanga, Bihar. Built with low MOQ and attractive distributor margins for long-term partners."
        ),
    },
    {
        "id": "hi_dead_stock",
        "lang": "hi",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "hook_title": ["डेड स्टॉक", "प्रॉफिट खा", "रहा है?"],
        "hook_sub": "तेज़ रिपीट डिमांड  •  कम MOQ",
        "prob_title": ["धीमी बिक्री,", "रिटेलर अगली", "बार मना करे।"],
        "prob_cards": [
            ("एक बार की बिक्री", "स्वाद और क्वालिटी कम हो तो रिपीट ऑर्डर नहीं आता"),
            ("गोदाम में पड़ा माल", "रिटेलर अगला ऑर्डर रोक देता है"),
        ],
        "pitch_title": "रोस्टेड मखाना",
        "pitch_benefits": [
            ("तेज़ रिपीट डिमांड", "परिवारों की पहली पसंद क्लीन स्नैक"),
            ("कम MOQ से टेस्ट करें", "आकर्षक डिस्ट्रीब्यूटर मार्जिन"),
            ("ज़ीरो प्रिजर्वेटिव्स", "ऑलिव ऑयल रोस्टेड • 4 फ्लेवर्स"),
        ],
        "cta_title": ["अपने शहर में", "डिस्ट्रीब्यूट करें"],
        "media_queries": {
            "s1": ["warehouse shelves storage", "stacked cardboard boxes"],
            "s2": ["shopkeeper checking inventory", "warehouse worker clipboard"],
            "s3": ["healthy snacking bowl", "nuts healthy food"],
            "s4": ["happy business owner", "business handshake partnership"],
        },
        "scenes": [
            {"voiceover_hi": "गोदाम में पड़ा डेड स्टॉक क्या हर महीने आपका प्रॉफिट खा रहा है?"},
            {"voiceover_hi": "लोग एक बार पैकेट उठाते हैं, फिर दोबारा नहीं पूछते — और रिटेलर अगला ऑर्डर रोक देता है।"},
            {"voiceover_hi": "यमी मिथिला का रोस्टेड मखाना क्लीन लेबल और बेहतरीन क्रंची स्वाद की वजह से परिवारों में तेज़ी से रिपीट ऑर्डर लाता है। कम एमओक्यू से रोटेशन खुद टेस्ट करें।"},
            {"voiceover_hi": "पूरे भारत में बल्क सप्लाई उपलब्ध। डिस्ट्रीब्यूटर बनने के लिए अभी जुड़ें: सात सात तीन नौ नौ दो एक एक दो दो या ritik@yummymithila.com!"},
        ],
        "caption_body": (
            "FMCG डिस्ट्रीब्यूटर्स की तलाश है जो डेड स्टॉक और धीमी बिक्री वाले स्नैक्स से आगे बढ़ना चाहते हैं।\n\n"
            "Yummy Mithila का क्लीन लेबल रोस्टेड मखाना परिवारों के बीच तेज़ी से रिपीट ऑर्डर लाता है — "
            "कम MOQ, आकर्षक मार्जिन और दरभंगा से सीधी बल्क सप्लाई।"
        ),
    },
    {
        "id": "en_copycat_brands",
        "lang": "en",
        "kicker": "MAKHANA DISTRIBUTORS",
        "hook_title": ["Ten Copycat", "Chips on", "Every Shelf?"],
        "hook_sub": "4 Bold Flavours  •  Low MOQ",
        "prob_title": ["Same Taste.", "Price War.", "Zero Loyalty."],
        "prob_cards": [
            ("Price-Only Selling", "Retailers only push whichever bag is cheapest"),
            ("No Standout Story", "Hard to hold shelf space without repeat pull"),
        ],
        "pitch_title": "Roasted Makhana",
        "pitch_benefits": [
            ("4 Unique Flavours", "Minty, Cream & Onion, Tomato, Fiery Peri"),
            ("Clean-Label Appeal", "Olive-Oil Roasted • Zero Preservatives"),
            ("Low MOQ & Margins", "Direct from Darbhanga, Bihar"),
        ],
        "cta_title": ["Stand Out.", "Earn Better."],
        "media_queries": {
            "s1": ["shopping basket store", "retail shop aisle"],
            "s2": ["shopper choosing food", "person shopping store"],
            "s3": ["spiced roasted nuts", "healthy snack bowl"],
            "s4": ["smiling retail owner", "business handshake partnership"],
        },
        "scenes": [
            {"voiceover_hi": "जब हर दुकान पर एक जैसे दस चिप्स रखे हों, तो आपका प्रोडक्ट अलग कैसे दिखेगा?"},
            {"voiceover_hi": "एक जैसे स्नैक्स में रिटेलर सिर्फ सस्ता रेट देखता है — और कोई ब्रांड लॉयल्टी नहीं बनती।"},
            {"voiceover_hi": "यमी मिथिला देता है ऑलिव ऑयल रोस्टेड मखाना चार दमदार फ्लेवर्स में — मिंटी साल्टेड, क्रीम एंड अनियन, टोमेटो ट्विस्ट और फायरी पेरी।"},
            {"voiceover_hi": "कम एमओक्यू, बेहतर मार्जिन और बिहार से सीधा सपोर्ट। अपने शहर की डिस्ट्रीब्यूटरशिप के लिए संपर्क करें: सात सात तीन नौ नौ दो एक एक दो दो या ritik@yummymithila.com।"},
        ],
        "caption_body": (
            "Looking for FMCG distributors ready to offer something genuinely different on every retail shelf.\n\n"
            "Yummy Mithila Roasted Makhana stands out in 4 bold flavours — Minty Salted, Cream & Onion, Tomato Twist, "
            "and Fiery Peri. Olive-oil roasted, zero preservatives, low MOQ, and healthy margins."
        ),
    },
    {
        "id": "hi_late_supply",
        "lang": "hi",
        "kicker": "मखाना डिस्ट्रीब्यूटर्स",
        "hook_title": ["लेट सप्लाई से", "रिटेलर्स छूट", "रहे हैं?"],
        "hook_sub": "ताज़ा बैच  •  समय पर डिलीवरी",
        "prob_title": ["हर बैच अलग,", "नाम खराब", "आपका होता है।"],
        "prob_cards": [
            ("डिस्पैच में देरी", "खाली शेल्फ मतलब पक्का रिटेलर दूसरे ब्रांड पर जाए"),
            ("क्वालिटी में उतार-चढ़ाव", "हर बार अलग स्वाद से भरोसा टूटता है"),
        ],
        "pitch_title": "रोस्टेड मखाना",
        "pitch_benefits": [
            ("ताज़ा छोटा बैच", "हर बार एक जैसा क्रंची और ताज़ा स्वाद"),
            ("सीधी फास्ट सप्लाई", "दरभंगा, बिहार से पैन-इंडिया डिस्पैच"),
            ("कम MOQ • मार्जिन", "लॉन्ग-टर्म पार्टनर सपोर्ट"),
        ],
        "cta_title": ["भरोसेमंद ब्रांड", "के साथ जुड़ें"],
        "media_queries": {
            "s1": ["delivery truck highway", "logistics warehouse loading"],
            "s2": ["checking watch waiting", "shipping cargo boxes"],
            "s3": ["roasted snack bowl", "fresh healthy nuts"],
            "s4": ["packing shipping box", "business handshake partnership"],
        },
        "scenes": [
            {"voiceover_hi": "लेट सप्लाई और खराब बैच की वजह से क्या आपके पक्के रिटेलर्स छूट रहे हैं?"},
            {"voiceover_hi": "जब ब्रांड समय पर माल न भेजे या स्वाद बदल जाए, तो मार्केट में नाम खराब डिस्ट्रीब्यूटर का होता है।"},
            {"voiceover_hi": "यमी मिथिला के साथ मिलती है दरभंगा से सीधी, छोटे बैच की ताज़ा सप्लाई — एक जैसा प्रीमियम स्वाद, कम एमओक्यू और आकर्षक मार्जिन।"},
            {"voiceover_hi": "आइए मिलकर अपने क्षेत्र में हेल्दी स्नैकिंग बढ़ाएं। कॉल या व्हाट्सऐप करें सात सात तीन नौ नौ दो एक एक दो दो, या ईमेल करें ritik@yummymithila.com!"},
        ],
        "caption_body": (
            "FMCG डिस्ट्रीब्यूटर्स की तलाश है जो लेट सप्लाई और हर बार बदलते स्वाद से परेशान हैं।\n\n"
            "Yummy Mithila के साथ पाएं दरभंगा (बिहार) से सीधी, छोटे बैच की ताज़ा रोस्टेड मखाना सप्लाई — "
            "कम MOQ और आकर्षक डिस्ट्रीब्यूटर मार्जिन के साथ।"
        ),
    },
    {
        "id": "en_palm_oil",
        "lang": "en",
        "kicker": "MAKHANA DISTRIBUTORS",
        "hook_title": ["Buyers", "Skipping", "Palm Oil?"],
        "hook_sub": "Olive-Oil Roasted  •  Low MOQ",
        "prob_title": ["Shoppers Flip", "The Pack", "Before Buying."],
        "prob_cards": [
            ("Rising Label Awareness", "Families actively avoid deep-fried palm oil"),
            ("Missed Growth Wave", "Heavy fried snacks lose shelf velocity fast"),
        ],
        "pitch_title": "Roasted Makhana",
        "pitch_benefits": [
            ("Olive-Oil Roasted", "Zero Palm Oil • Zero Preservatives"),
            ("Small-Batch Crafted", "Authentic taste families buy again"),
            ("Low MOQ & Margins", "Pan-India bulk supply ready"),
        ],
        "cta_title": ["Distribute", "In Your City"],
        "media_queries": {
            "s1": ["reading food ingredients", "healthy food bowl"],
            "s2": ["fried chips bowl", "pouring cooking oil"],
            "s3": ["healthy snacking home", "olive oil food"],
            "s4": ["happy family snacking", "business handshake partnership"],
        },
        "scenes": [
            {"voiceover_hi": "आजकल कस्टमर पैकेट खरीदने से पहले पीछे ऑयल चेक करते हैं — और पाम ऑयल वाले स्नैक्स वापस रख देते हैं।"},
            {"voiceover_hi": "अगर आपके पोर्टफोलियो में सिर्फ भारी तले हुए स्नैक्स हैं, तो आप सबसे तेज़ बढ़ने वाला हेल्दी सेगमेंट मिस कर रहे हैं।"},
            {"voiceover_hi": "अपने रूट में जोड़िए यमी मिथिला रोस्टेड मखाना — छोटे बैच का ऑलिव ऑयल रोस्टेड और ज़ीरो प्रिजर्वेटिव्स के साथ।"},
            {"voiceover_hi": "कम एमओक्यू से शुरुआत करें और रिपीट डिमांड के साथ तेज़ी से बढ़ें। आज ही जुड़ें: सात सात तीन नौ नौ दो एक एक दो दो या ritik@yummymithila.com।"},
        ],
        "caption_body": (
            "Looking for FMCG distributors who want to capture India's fast-growing clean-label healthy snacking aisle.\n\n"
            "Yummy Mithila Roasted Makhana is small-batch, olive-oil roasted, and zero preservatives — "
            "low MOQ to start lean, attractive distributor margins, and pan-India bulk supply."
        ),
    },
]


def _load_json(path: str, default: dict) -> dict:
    if not os.path.exists(path):
        return json.loads(json.dumps(default))
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _prog(t: float, start: float, dur: float) -> float:
    return _ease_out((t - start) / max(0.01, dur))


def _load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    path = os.path.join(FONTS_DIR, name)
    if os.path.exists(path):
        try:
            return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
        except Exception:
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fit_font(name: str, text: str, max_w: int, start_size: int, min_size: int = 24) -> ImageFont.FreeTypeFont:
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for sz in range(start_size, min_size - 1, -3):
        f = _load_font(name, sz)
        if dummy.textbbox((0, 0), text, font=f)[2] <= max_w:
            return f
    return _load_font(name, min_size)


def _split_runs(text: str) -> list[tuple[str, str]]:
    """Split text into ('hi', ...), ('lat', ...), or ('dot', '') runs so no missing-glyph tofu box ever renders."""
    runs: list[tuple[str, str]] = []
    cur_kind: str | None = None
    cur_buf: list[str] = []

    def flush():
        nonlocal cur_kind, cur_buf
        if cur_kind and cur_buf:
            runs.append((cur_kind, "".join(cur_buf)))
        cur_kind = None
        cur_buf = []

    for ch in text:
        if ch in ("•", "·"):
            flush()
            runs.append(("dot", ch))
            continue
        code = ord(ch)
        if 0x0900 <= code <= 0x097F or ch in ("\u200c", "\u200d"):
            kind = "hi"
        elif ch == " ":
            kind = cur_kind or "lat"
        else:
            kind = "lat"
        if kind != cur_kind:
            flush()
            cur_kind = kind
        cur_buf.append(ch)
    flush()
    return runs


def _measure_mixed(draw: ImageDraw.ImageDraw, text: str, hi_font_name: str, lat_font_name: str, size: int) -> int:
    f_hi = _load_font(hi_font_name, size)
    f_lat = _load_font(lat_font_name, max(12, int(round(size * 0.94))))
    total = 0
    for kind, seg in _split_runs(text):
        if kind == "dot":
            total += max(14, int(size * 0.42))
        else:
            font = f_hi if kind == "hi" else f_lat
            bb = draw.textbbox((0, 0), seg, font=font)
            total += bb[2] - bb[0]
    return total


def _fit_mixed_size(text: str, hi_font_name: str, lat_font_name: str, max_w: int, start_size: int, min_size: int = 22) -> int:
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for sz in range(start_size, min_size - 1, -3):
        if _measure_mixed(dummy, text, hi_font_name, lat_font_name, sz) <= max_w:
            return sz
    return min_size


def _draw_mixed(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    hi_font_name: str,
    lat_font_name: str,
    size: int,
    fill: tuple,
    dot_fill: tuple | None = None,
    shadow: bool = False,
) -> int:
    """Render mixed Hindi + English/digits + vector bullet dots with zero tofu rectangles."""
    x, y = xy
    f_hi = _load_font(hi_font_name, size)
    f_lat = _load_font(lat_font_name, max(12, int(round(size * 0.94))))
    lat_y_off = int(round(size * 0.08))
    dot_y_off = int(round(size * 0.50))
    dot_r = max(3, int(round(size * 0.095)))
    dfill = dot_fill if dot_fill is not None else fill

    for kind, seg in _split_runs(text):
        if kind == "dot":
            w_slot = max(14, int(size * 0.42))
            cx = x + w_slot // 2
            cy = y + dot_y_off
            draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=dfill)
            x += w_slot
        else:
            font = f_hi if kind == "hi" else f_lat
            yy = y if kind == "hi" else y + lat_y_off
            if shadow:
                draw.text((x + 2, yy + 3), seg, font=font, fill=(0, 0, 0, 165))
            draw.text((x, yy), seg, font=font, fill=fill)
            bb = draw.textbbox((0, 0), seg, font=font)
            x += bb[2] - bb[0]
    return x


def _draw_mixed_centered(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    hi_font_name: str,
    lat_font_name: str,
    size: int,
    fill: tuple,
    dot_fill: tuple | None = None,
    shadow: bool = False,
) -> None:
    tw = _measure_mixed(draw, text, hi_font_name, lat_font_name, size)
    _draw_mixed(draw, ((W - tw) // 2, y), text, hi_font_name, lat_font_name, size, fill, dot_fill=dot_fill, shadow=shadow)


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


def _extract_video_frames(video_path: str, out_dir: str, fps: int, max_sec: float) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    vf = f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    pattern = os.path.join(out_dir, "broll_%04d.jpg")
    subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-t", f"{max_sec:.2f}", "-vf", vf, "-q:v", "4", pattern],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    return sorted(
        os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("broll_") and f.endswith(".jpg")
    )


def _draw_vector_cross(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple, width: int = 5) -> None:
    draw.line([(cx - r, cy - r), (cx + r, cy + r)], fill=color, width=width)
    draw.line([(cx - r, cy + r), (cx + r, cy - r)], fill=color, width=width)


def _draw_vector_check(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple, width: int = 5) -> None:
    pts = [(cx - r, cy + 1), (cx - r // 4, cy + r - 1), (cx + r + 1, cy - r + 2)]
    draw.line(pts, fill=color, width=width, joint="curve")


def _draw_brand_bar(canvas: Image.Image, kicker: str, pal: dict, is_hi: bool, global_prog: float, logo_sm: Image.Image | None) -> None:
    draw = ImageDraw.Draw(canvas)
    # Thin progress bar along very top
    draw.rectangle((0, 0, int(W * max(0.02, min(1.0, global_prog))), 8), fill=pal["accent"])

    f_brand = _load_font("Quicksand-Bold.ttf", 30)
    f_kicker = _load_font("NotoSansDevanagari-Bold.ttf" if is_hi else "Nunito-Bold.ttf", 22)
    tx = SAFE_LEFT
    y = 285
    if logo_sm:
        draw.ellipse([SAFE_LEFT - 6, y - 6, SAFE_LEFT + 74, y + 74], fill=(255, 255, 255, 245))
        canvas.alpha_composite(logo_sm, (SAFE_LEFT + (68 - logo_sm.width) // 2, y + (68 - logo_sm.height) // 2))
        draw = ImageDraw.Draw(canvas)
        tx = SAFE_LEFT + 92

    draw.text((tx, y + 16), "Yummy Mithila", font=f_brand, fill=pal["ink"])

    k_hi = "NotoSansDevanagari-Bold.ttf" if is_hi else "Nunito-Bold.ttf"
    kw = _measure_mixed(draw, kicker, k_hi, "Nunito-Bold.ttf", 22)
    pw = kw + 40
    draw.rounded_rectangle([SAFE_RIGHT - pw, y + 8, SAFE_RIGHT, y + 62], radius=27, fill=pal["accent"])
    _draw_mixed(draw, (SAFE_RIGHT - pw + 20, y + (19 if is_hi else 20)), kicker, k_hi, "Nunito-Bold.ttf", 22, pal["accent_fg"])


DIST_BROLL_DIR = os.path.join(ROOT, "assets", "broll", "distributor")


def _list_local_broll(folder: str) -> list[str]:
    if not os.path.isdir(folder):
        return []
    return sorted(
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if not f.startswith(".") and f.lower().endswith(".mp4")
    )


def _fetch_all_scene_media(script: dict, work_dir: str, used_urls: set[str]) -> tuple[dict, list[str]]:
    """Use real Yummy Mithila bulk/labelling/dispatch B-roll from assets/broll/distributor/ paired with royalty-free stock."""
    media_map = {}
    used_coverr = []
    local_clips = _list_local_broll(DIST_BROLL_DIR)
    random.shuffle(local_clips)
    # Assign real local distributor B-roll to s1 (hook) and s4 (CTA/proof), rotating through all clips in distributor/
    local_slots = {}
    if local_clips:
        local_slots["s1"] = local_clips[0]
        if len(local_clips) > 1:
            local_slots["s4"] = local_clips[1]
        if len(local_clips) > 2:
            local_slots["s3"] = local_clips[2]

    for key in ("s1", "s2", "s3", "s4"):
        if key in local_slots:
            lp = local_slots[key]
            got = {"type": "video", "path": lp, "source_id": f"local-dist:{os.path.basename(lp)}"}
            media_map[key] = got
            print(f"[distributor_reel] Media {key}: local-video -> {os.path.basename(lp)}")
            continue
        queries = script.get("media_queries", {}).get(key, [])
        got = {"type": "image", "path": None, "source_id": None}
        for q in queries:
            vid_out = os.path.join(work_dir, f"{key}.mp4")
            img_out = os.path.join(work_dir, f"{key}.jpg")
            res = fetch_scene_media(
                query=q,
                video_out=vid_out,
                photo_out=img_out,
                used_urls=used_urls,
                prefer_video=True,
                allow_wikimedia=True,
            )
            if res.get("path"):
                got = res
                sid = str(res.get("source_id") or "")
                if sid.startswith("coverr-vid:"):
                    used_coverr.append(sid)
                break
        media_map[key] = got
        print(f"[distributor_reel] Media {key}: {got.get('type')} -> {got.get('source_id') or 'solid-fallback'}")
    return media_map, used_coverr


def _render_cover(script: dict, jar_path: str, pal: dict, logo_sm: Image.Image | None, out_cover: str, model_path: str | None = None) -> None:
    """High-CTR 1080x1920 B2B Reel Cover featuring the real human model LARGE & bright inside the grid crop."""
    is_hi = script["lang"] == "hi"
    hero_path = model_path if (model_path and os.path.exists(model_path)) else jar_path
    hero_img = ImageOps.exif_transpose(Image.open(hero_path)).convert("RGB")
    bg = _crop_cover(hero_img, W, H, zoom=1.08, y_bias=0.14).convert("RGBA")
    # Keep upper portrait bright & unobstructed; darken only the lower third for bold hook copy
    bg.alpha_composite(_make_vertical_scrim(W, H, pal["scrim"], [(0.0, 26), (0.38, 12), (0.50, 96), (0.64, 214), (0.80, 242), (1.0, 250)]), (0, 0))

    draw = ImageDraw.Draw(bg)
    f_kicker = _load_font("NotoSansDevanagari-Bold.ttf" if is_hi else "Nunito-Bold.ttf", 26)
    ktxt = script["kicker"]
    kb = draw.textbbox((0, 0), ktxt, font=f_kicker)
    bw = kb[2] + 48
    draw.rounded_rectangle([(W - bw) // 2, 916, (W + bw) // 2, 972], radius=28, fill=pal["accent"])
    draw.text(((W - kb[2]) // 2, 928 if is_hi else 930), ktxt, font=f_kicker, fill=pal["accent_fg"])

    h_fn = "NotoSansDevanagari-Bold.ttf" if is_hi else "FredokaOne-Regular.ttf"
    b_fn = "NotoSansDevanagari-Bold.ttf" if is_hi else "Nunito-Bold.ttf"
    hl_text = " ".join(script["hook_title"][:2])
    hl_sz = _fit_mixed_size(hl_text, h_fn, "Nunito-Bold.ttf", 900, 76, 44)
    _draw_mixed_centered(draw, 1004, hl_text, h_fn, "Nunito-Bold.ttf", hl_sz, pal["ink"], shadow=True)

    sub_t = script["pitch_title"] + "  •  " + ("कम MOQ" if is_hi else "Low MOQ")
    sub_w = _measure_mixed(draw, sub_t, b_fn, "Nunito-Bold.ttf", 34)
    draw.rounded_rectangle([(W - sub_w) // 2 - 26, 1118, (W + sub_w) // 2 + 26, 1184], radius=22, fill=pal["accent"])
    _draw_mixed_centered(draw, 1130 if is_hi else 1132, sub_t, b_fn, "Nunito-Bold.ttf", 34, pal["accent_fg"], dot_fill=pal["accent_fg"])

    if logo_sm:
        lx = (W - 260) // 2
        ly = 1280
        draw.ellipse([lx - 4, ly - 4, lx + 56, ly + 56], fill=(255, 255, 255, 245))
        ls = logo_sm.copy()
        ls.thumbnail((48, 48), Image.Resampling.LANCZOS)
        bg.alpha_composite(ls, (lx + (52 - ls.width) // 2, ly + (52 - ls.height) // 2))
        draw = ImageDraw.Draw(bg)
        draw.text((lx + 68, ly + 10), "@yummymithila", font=_load_font("Quicksand-Bold.ttf", 28), fill=pal["ink"])

    bg.convert("RGB").save(out_cover, "JPEG", quality=93)


def _render_video(
    script: dict,
    jar_path: str,
    pal: dict,
    vo_data: dict,
    media_map: dict,
    music_path: str | None,
    out_mp4: str,
    fps: int = 30,
    model_path: str | None = None,
) -> float:
    is_hi = script["lang"] == "hi"
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    total_dur = float(vo_data["total_duration"])
    total_frames = int(math.ceil(total_dur * fps))
    scene_windows = vo_data["scenes"]

    # Fonts
    h_font_name = "NotoSansDevanagari-Bold.ttf" if is_hi else "FredokaOne-Regular.ttf"
    b_font_name = "NotoSansDevanagari-Bold.ttf" if is_hi else "Nunito-Bold.ttf"
    f_hook = _load_font(h_font_name, 94)
    f_prob = _load_font(h_font_name, 82)
    f_pitch = _load_font(h_font_name, 74)
    f_cta = _load_font(h_font_name, 82)
    f_card_t = _load_font(b_font_name, 34)
    f_card_s = _load_font(b_font_name, 26)
    f_sub = _load_font(b_font_name, 36)
    f_lbl = _load_font(b_font_name, 22)
    f_phone = _load_font("Nunito-Bold.ttf", 48)
    f_email = _load_font("Quicksand-Bold.ttf", 34)
    f_badge = _load_font("Nunito-Bold.ttf", 26)

    # Pre-load logo & crisp aspect-ratio locked jar
    logo_sm = None
    if os.path.exists(LOGO_PATH):
        lg = Image.open(LOGO_PATH).convert("RGBA")
        bb = lg.getbbox()
        if bb:
            lg = lg.crop(bb)
        logo_sm = ImageOps.contain(lg, (58, 58), Image.LANCZOS)

    jw, jh = 420, 560
    jar_fit = _fit_full_jar(jar_path, jw, jh, pad_y_top=0.05, pad_y_bot=0.97)
    jmask = Image.new("L", (jw, jh), 0)
    ImageDraw.Draw(jmask).rounded_rectangle([0, 0, jw - 1, jh - 1], radius=56, fill=255)

    # Balanced scrims: let royalty-free video B-roll stay vivid while keeping text razor-sharp
    scrim_hook = _make_vertical_scrim(W, H, pal["scrim"], [(0.0, 90), (0.24, 55), (0.44, 125), (0.66, 200), (1.0, 235)])
    scrim_prob = _make_vertical_scrim(W, H, pal["scrim"], [(0.0, 110), (0.26, 85), (0.52, 165), (0.78, 220), (1.0, 240)])
    scrim_sol = _make_vertical_scrim(W, H, pal["scrim"], [(0.0, 115), (0.35, 125), (0.65, 195), (1.0, 238)])
    scrim_cta = _make_vertical_scrim(W, H, pal["scrim"], [(0.0, 110), (0.28, 95), (0.56, 185), (1.0, 238)])

    _render_cover(script, jar_path, pal, logo_sm, OUT_COVER, model_path=model_path)

    with tempfile.TemporaryDirectory() as vtmp:
        # Prepare video frame sequences / still images per scene
        scene_broll: dict[int, list[str]] = {}
        scene_stills: dict[int, Image.Image] = {}
        for s_idx, key in enumerate(("s1", "s2", "s3", "s4")):
            info = media_map.get(key) or {}
            mpath = info.get("path")
            sc_dur = float(scene_windows[s_idx]["duration"]) + 0.6
            if info.get("type") == "video" and mpath and os.path.exists(mpath):
                try:
                    frames = _extract_video_frames(mpath, os.path.join(vtmp, f"broll_{key}"), fps=fps, max_sec=sc_dur)
                    if frames:
                        scene_broll[s_idx] = frames
                        continue
                except Exception as e:
                    print(f"[distributor_reel] B-roll extract failed for {key}: {e}")
            if mpath and os.path.exists(mpath):
                try:
                    scene_stills[s_idx] = ImageOps.exif_transpose(Image.open(mpath)).convert("RGB")
                    continue
                except Exception:
                    pass
            # Clean fallback: blurred jar photo tinted with brand palette
            raw_j = ImageOps.exif_transpose(Image.open(jar_path)).convert("RGB")
            scene_stills[s_idx] = _crop_cover(raw_j, W, H, zoom=1.2).filter(ImageFilter.GaussianBlur(28))

        def _get_bg(s_idx: int, lt: float, sc_dur: float, blur: bool = False) -> Image.Image:
            frames = scene_broll.get(s_idx)
            if frames:
                fidx = min(len(frames) - 1, int(lt * fps) % len(frames))
                im = Image.open(frames[fidx]).convert("RGB")
            else:
                zoom = 1.02 + 0.08 * (lt / max(0.1, sc_dur))
                im = _crop_cover(scene_stills[s_idx], W, H, zoom=zoom, y_bias=0.40)
            if blur:
                im = im.filter(ImageFilter.GaussianBlur(10))
            return im.convert("RGBA")

        def render_frame(t: float) -> Image.Image:
            sc_idx = len(scene_windows) - 1
            for i, win in enumerate(scene_windows):
                if t < win["end"]:
                    sc_idx = i
                    break
            win = scene_windows[sc_idx]
            lt = max(0.0, t - win["start"])
            sc_dur = max(0.1, float(win["duration"]))
            g_prog = t / max(0.1, total_dur)

            # ── SCENE 1: Hook (content-matched moving B-roll + bold 3-line hook) ──
            if sc_idx == 0:
                canvas = _get_bg(0, lt, sc_dur)
                canvas.alpha_composite(scrim_hook, (0, 0))
                _draw_brand_bar(canvas, script["kicker"], pal, is_hi, g_prog, logo_sm)
                d = ImageDraw.Draw(canvas)

                p = _prog(lt, 0.0, 0.35)
                y = 660 + int(34 * (1 - p))
                for i, line in enumerate(script["hook_title"]):
                    lp = _prog(lt, i * 0.14, 0.32)
                    oy = int(20 * (1 - lp))
                    sz = _fit_mixed_size(line, h_font_name, "Nunito-Bold.ttf", SAFE_W, 96, 54)
                    col = pal["accent"] if i == 1 else pal["ink"]
                    _draw_mixed(d, (SAFE_LEFT, y + oy), line, h_font_name, "Nunito-Bold.ttf", sz, col, shadow=True)
                    y += 126

                bar_p = _prog(lt, 0.32, 0.30)
                d.rounded_rectangle([SAFE_LEFT, y + 18, SAFE_LEFT + int(160 * bar_p), y + 32], radius=7, fill=pal["accent"])

                sub_p = _prog(lt, 0.42, 0.32)
                if sub_p > 0.04:
                    sy = y + 66 + int(14 * (1 - sub_p))
                    tag_txt = "रोस्टेड मखाना" if is_hi else "Roasted Makhana"
                    tw = _measure_mixed(d, tag_txt, b_font_name, "Nunito-Bold.ttf", 36)
                    d.rounded_rectangle([SAFE_LEFT, sy, SAFE_LEFT + tw + 44, sy + 64], radius=32, fill=pal["card"])
                    _draw_mixed(d, (SAFE_LEFT + 22, sy + (11 if is_hi else 13)), tag_txt, b_font_name, "Nunito-Bold.ttf", 36, pal["accent"])
                    hsz = _fit_mixed_size(script["hook_sub"], b_font_name, "Nunito-Bold.ttf", SAFE_W, 34, 24)
                    _draw_mixed(d, (SAFE_LEFT, sy + 88), script["hook_sub"], b_font_name, "Nunito-Bold.ttf", hsz, pal["ink"], dot_fill=pal["accent"], shadow=True)
                return canvas.convert("RGB")

            # ── SCENE 2: Distributor Problem (B-roll + crisp red-cross pain-point cards) ──
            if sc_idx == 1:
                canvas = _get_bg(1, lt, sc_dur)
                canvas.alpha_composite(scrim_prob, (0, 0))
                _draw_brand_bar(canvas, script["kicker"], pal, is_hi, g_prog, logo_sm)
                d = ImageDraw.Draw(canvas)

                y = 430
                for i, line in enumerate(script["prob_title"]):
                    lp = _prog(lt, i * 0.12, 0.28)
                    oy = int(20 * (1 - lp))
                    sz = _fit_mixed_size(line, h_font_name, "Nunito-Bold.ttf", SAFE_W, 84, 50)
                    _draw_mixed(d, (SAFE_LEFT, y + oy), line, h_font_name, "Nunito-Bold.ttf", sz, pal["accent"] if i == 2 else pal["ink"], shadow=True)
                    y += 110

                cy = y + 58
                for idx_c, (ct, cs) in enumerate(script["prob_cards"]):
                    cp = _prog(lt, 0.35 + idx_c * 0.32, 0.32)
                    if cp > 0.04:
                        oy = int(24 * (1 - cp))
                        d.rounded_rectangle(
                            [SAFE_LEFT, cy + oy, SAFE_RIGHT, cy + oy + 148],
                            radius=28,
                            fill=pal["card"],
                            outline=pal["bad"] + (190,),
                            width=3,
                        )
                        _draw_vector_cross(d, SAFE_LEFT + 46, cy + oy + 74, 14, pal["bad"], width=6)
                        tsz = _fit_mixed_size(ct, b_font_name, "Nunito-Bold.ttf", SAFE_W - 110, 36, 26)
                        ssz = _fit_mixed_size(cs, b_font_name, "Nunito-Bold.ttf", SAFE_W - 110, 26, 20)
                        _draw_mixed(d, (SAFE_LEFT + 88, cy + oy + 26), ct, b_font_name, "Nunito-Bold.ttf", tsz, pal["ink"])
                        _draw_mixed(d, (SAFE_LEFT + 88, cy + oy + 80), cs, b_font_name, "Nunito-Bold.ttf", ssz, pal["muted"], dot_fill=pal["accent"])
                    cy += 174
                return canvas.convert("RGB")

            # ── SCENE 3: Solution — Real Uncropped Jar + 3 Distributor Benefit Cards ──
            if sc_idx == 2:
                canvas = _get_bg(2, lt, sc_dur, blur=True)
                canvas.alpha_composite(scrim_sol, (0, 0))
                _draw_brand_bar(canvas, script["kicker"], pal, is_hi, g_prog, logo_sm)

                jp = _prog(lt, 0.05, 0.42)
                jx = (W - jw) // 2
                jy = 382 + int(20 * (1 - jp))
                sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                sh.paste(Image.new("RGBA", (jw, jh), pal["accent"] + (255,)), (jx + 16, jy + 16), jmask)
                canvas = Image.alpha_composite(canvas, sh)
                canvas.paste(jar_fit, (jx, jy), jmask)
                d = ImageDraw.Draw(canvas)

                pt = script["pitch_title"]
                psz = _fit_mixed_size(pt, h_font_name, "Nunito-Bold.ttf", SAFE_W, 74, 46)
                _draw_mixed_centered(d, 962, pt, h_font_name, "Nunito-Bold.ttf", psz, pal["ink"], shadow=True)

                by = 1054
                for idx_b, (bt, bs) in enumerate(script["pitch_benefits"]):
                    bp = _prog(lt, 0.28 + idx_b * 0.28, 0.30)
                    if bp > 0.04:
                        oy = int(20 * (1 - bp))
                        d.rounded_rectangle([SAFE_LEFT, by + oy, SAFE_RIGHT, by + oy + 114], radius=24, fill=pal["card"])
                        d.ellipse([SAFE_LEFT + 26, by + oy + 36, SAFE_LEFT + 76, by + oy + 86], fill=pal["accent"])
                        _draw_vector_check(d, SAFE_LEFT + 51, by + oy + 61, 12, pal["accent_fg"], width=5)
                        tsz = _fit_mixed_size(bt, b_font_name, "Nunito-Bold.ttf", SAFE_W - 120, 34, 24)
                        ssz = _fit_mixed_size(bs, b_font_name, "Nunito-Bold.ttf", SAFE_W - 120, 25, 20)
                        _draw_mixed(d, (SAFE_LEFT + 98, by + oy + 20), bt, b_font_name, "Nunito-Bold.ttf", tsz, pal["ink"])
                        _draw_mixed(d, (SAFE_LEFT + 98, by + oy + 68), bs, b_font_name, "Nunito-Bold.ttf", ssz, pal["muted"], dot_fill=pal["accent"])
                    by += 130
                return canvas.convert("RGB")

            # ── SCENE 4: Proof + Highlighted Contact CTA over Partnership B-roll ──
            canvas = _get_bg(3, lt, sc_dur)
            canvas.alpha_composite(scrim_cta, (0, 0))
            _draw_brand_bar(canvas, script["kicker"], pal, is_hi, g_prog, logo_sm)
            d = ImageDraw.Draw(canvas)

            y = 435
            for i, line in enumerate(script["cta_title"]):
                lp = _prog(lt, i * 0.14, 0.30)
                oy = int(20 * (1 - lp))
                csz = _fit_mixed_size(line, h_font_name, "Nunito-Bold.ttf", SAFE_W, 84, 50)
                _draw_mixed(d, (SAFE_LEFT, y + oy), line, h_font_name, "Nunito-Bold.ttf", csz, pal["accent"] if i == 1 else pal["ink"], shadow=True)
                y += 110

            d.text((SAFE_LEFT, y + 26), "FSSAI  ·  GST  ·  Flipkart  ·  Amazon", font=f_badge, fill=pal["muted"])

            cy = y + 106
            # WhatsApp / Call prominent card
            wp = _prog(lt, 0.25, 0.32)
            oy_w = int(22 * (1 - wp))
            d.rounded_rectangle([SAFE_LEFT, cy + oy_w, SAFE_RIGHT, cy + oy_w + 172], radius=34, fill=pal["wa_bg"])
            _draw_mixed(d, (SAFE_LEFT + 44, cy + oy_w + 26), "व्हाट्सऐप / कॉल" if is_hi else "WHATSAPP / CALL", b_font_name, "Nunito-Bold.ttf", 22, pal["wa_fg"])
            d.text((SAFE_LEFT + 44, cy + oy_w + 72), WHATSAPP_DISPLAY, font=f_phone, fill=pal["wa_fg"])

            cy += 204
            ep = _prog(lt, 0.42, 0.32)
            oy_e = int(22 * (1 - ep))
            d.rounded_rectangle([SAFE_LEFT, cy + oy_e, SAFE_RIGHT, cy + oy_e + 162], radius=34, fill=pal["em_bg"])
            _draw_mixed(d, (SAFE_LEFT + 44, cy + oy_e + 26), "ईमेल" if is_hi else "EMAIL", b_font_name, "Nunito-Bold.ttf", 22, pal["accent"])
            d.text((SAFE_LEFT + 44, cy + oy_e + 76), EMAIL_DISPLAY, font=f_email, fill=pal["em_fg"])

            _draw_mixed(d, (SAFE_LEFT, cy + 206), "www.yummymithila.com", "Quicksand-Bold.ttf", "Quicksand-Bold.ttf", 34, pal["ink"], shadow=True)
            _draw_mixed(d, (SAFE_LEFT, cy + 262), "Darbhanga, Bihar  ·  Pan-India Supply", "Nunito-Bold.ttf", "Nunito-Bold.ttf", 23, pal["muted"], dot_fill=pal["accent"], shadow=True)
            return canvas.convert("RGB")

        for idx in range(total_frames):
            render_frame(idx / fps).save(os.path.join(vtmp, f"frame_{idx:04d}.jpg"), "JPEG", quality=88)

        vo_wav = vo_data["voiceover_path"]
        if music_path and os.path.exists(music_path):
            fc = (
                f"[1:a]volume=1.10[vo];"
                f"[2:a]volume=0.14,afade=t=in:st=0:d=0.6,afade=t=out:st={max(0.5, total_dur - 1.2):.2f}:d=1.2[bg];"
                f"[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[outa]"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-framerate", str(fps), "-i", os.path.join(vtmp, "frame_%04d.jpg"),
                    "-i", vo_wav, "-stream_loop", "-1", "-i", music_path,
                    "-filter_complex", fc, "-map", "0:v", "-map", "[outa]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                    "-c:a", "aac", "-b:a", "160k",
                    "-t", f"{total_dur:.3f}", "-movflags", "+faststart", out_mp4,
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-framerate", str(fps), "-i", os.path.join(vtmp, "frame_%04d.jpg"),
                    "-i", vo_wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0", "-crf", "21",
                    "-c:a", "aac", "-b:a", "160k",
                    "-t", f"{total_dur:.3f}", "-movflags", "+faststart", out_mp4,
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
    return total_dur


def _pick_music() -> str | None:
    tracks = []
    if not os.path.isdir(MUSIC_DIR):
        return None
    for root, _, files in os.walk(MUSIC_DIR):
        for fn in sorted(files):
            if not fn.startswith(".") and fn.lower().endswith(AUDIO_EXTS):
                tracks.append(os.path.join(root, fn))
    return random.choice(tracks) if tracks else None


def _pick_script(history: dict, forced_lang: str = "auto") -> dict:
    reels = history.get("reels", [])
    used_ids = [r.get("script_id") for r in reels[-5:]]
    if forced_lang in ("hi", "en"):
        pool = [s for s in SCRIPTS if s["lang"] == forced_lang and s["id"] not in used_ids] or [
            s for s in SCRIPTS if s["lang"] == forced_lang
        ]
        return pool[0]
    next_lang = "hi" if not reels else ("en" if reels[-1].get("lang") == "hi" else "hi")
    pool = [s for s in SCRIPTS if s["lang"] == next_lang and s["id"] not in used_ids] or [
        s for s in SCRIPTS if s["lang"] == next_lang
    ]
    return pool[0]


def _pick_jar(rules: dict, history: dict) -> str:
    jars = rules.get("rules", {}).get("branded_jar_images") or []
    valid = [j for j in jars if os.path.exists(os.path.join(PACKAGING_DIR, j))]
    if not valid:
        raise RuntimeError("No branded jar images found in assets/packaging")
    recent = {r.get("image") for r in history.get("reels", [])[-4:]}
    pool = [j for j in valid if j not in recent] or valid
    return random.choice(pool)


def _pick_model(rules: dict, history: dict) -> str | None:
    models = rules.get("rules", {}).get("model_images") or []
    valid = [m for m in models if os.path.exists(os.path.join(PACKAGING_DIR, m))]
    if not valid:
        return None
    recent = {r.get("model_image") for r in history.get("reels", [])[-2:]}
    pool = [m for m in valid if m not in recent] or valid
    return random.choice(pool)


def prepare(lang: str = "auto") -> dict:
    rules = _load_json(RULES_PATH, {})
    history = _load_json(HISTORY_PATH, {"reels": [], "used_stock_ids": []})
    used_urls = set(history.get("used_stock_ids", []))
    script = _pick_script(history, forced_lang=lang)
    jar_name = _pick_jar(rules, history)
    jar_path = os.path.join(PACKAGING_DIR, jar_name)
    model_name = _pick_model(rules, history)
    model_path = os.path.join(PACKAGING_DIR, model_name) if model_name else None
    pal = PALETTES[len(history.get("reels", [])) % len(PALETTES)]
    vo_cfg = rules.get("rules", {}).get("voiceover", {})

    with tempfile.TemporaryDirectory() as tmp:
        media_map, used_coverr = _fetch_all_scene_media(script, tmp, used_urls)
        vo_data = generate_scene_voiceovers(
            scenes=script["scenes"],
            work_dir=tmp,
            voice=vo_cfg.get("voice", DEFAULT_VOICE),
            gemini_voice=vo_cfg.get("gemini_reel_voice", "Aoede"),
            style_note="warm, clear, trustworthy Indian female founder tone, natural conversational pace",
            speed_factor=1.0,
            tail_sec=0.85,
        )
        music_path = _pick_music()
        total_dur = _render_video(script, jar_path, pal, vo_data, media_map, music_path, OUT_MP4, model_path=model_path)

    is_hi = script["lang"] == "hi"
    caption = (
        f"{script['caption_body']}\n\n"
        f"{CONTACT_BLOCK_HI if is_hi else CONTACT_BLOCK_EN}\n\n"
        f"{HASHTAGS_HI if is_hi else HASHTAGS_EN}"
    )
    if used_coverr:
        caption += "\n\nVideo B-roll: Coverr (coverr.co)"

    new_ids = [
        info["source_id"] for info in media_map.values()
        if info.get("source_id") and str(info["source_id"]).strip()
    ]
    meta = {
        "date": datetime.datetime.now(IST).date().isoformat(),
        "script_id": script["id"],
        "lang": script["lang"],
        "palette": pal["id"],
        "image": jar_name,
        "duration": round(total_dur, 2),
        "vo_provider": vo_data.get("provider"),
        "vo_error": vo_data.get("error"),
        "used_stock_ids": new_ids,
        "caption": caption,
        "media_rel_path": "published/latest_distributor_reel.mp4",
        "cover_rel_path": "published/latest_distributor_reel_cover.jpg",
    }
    _save_json(PENDING_META, meta)
    print(
        f"[distributor_reel] Prepared {script['id']} ({script['lang'].upper()}) | "
        f"Jar: {jar_name} | Palette: {pal['id']} | Duration: {total_dur:.1f}s | "
        f"VO: {vo_data.get('provider')} | Stock clips: {len(new_ids)}"
    )
    return meta


def publish() -> None:
    meta = _load_json(PENDING_META, {})
    if not meta:
        raise RuntimeError("Missing published/pending_distributor_meta.json")
    repo = os.environ["GITHUB_REPOSITORY"].strip()
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip()
    cb = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    video_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{meta['media_rel_path']}?v={cb}"
    cover_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{meta['cover_rel_path']}?v={cb}"

    ig_media_id = publish_to_instagram(
        media_url=video_url,
        mode="post",
        is_video=True,
        caption=meta.get("caption", ""),
        cover_url=cover_url,
    )
    history = _load_json(HISTORY_PATH, {"reels": [], "used_stock_ids": []})
    history.setdefault("reels", []).append({
        "date": meta["date"],
        "script_id": meta["script_id"],
        "lang": meta["lang"],
        "palette": meta["palette"],
        "image": meta["image"],
        "vo_provider": meta.get("vo_provider"),
        "used_stock_ids": meta.get("used_stock_ids", []),
        "ig_media_id": ig_media_id,
    })
    seen = list(dict.fromkeys((history.get("used_stock_ids") or []) + (meta.get("used_stock_ids") or [])))
    history["used_stock_ids"] = seen[-60:]
    _save_json(HISTORY_PATH, history)
    print(f"[distributor_reel] Published! Media ID: {ig_media_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Yummy Mithila B2B Distributor Reel")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--publish-only", action="store_true")
    parser.add_argument("--lang", choices=["auto", "hi", "en"], default="auto")
    args = parser.parse_args()
    if args.publish_only:
        publish()
    else:
        prepare(lang=args.lang)


if __name__ == "__main__":
    main()
