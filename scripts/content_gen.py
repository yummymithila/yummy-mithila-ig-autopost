"""Generate fresh, rule-compliant Instagram Post & Story copy + topic-matched music genre via Gemini API."""
import json
import os
import random
import re
import requests

VALID_GENRES = (
    "indian_and_world",
    "happy_and_upbeat",
    "lofi_and_chill",
    "reels_beats",
    "funk_and_groove",
)

FALLBACK_POSTS = [
    {
        "eyebrow": "MAKHANA SUPERFOOD",
        "headline": "Crunch Smart. Feel Light.",
        "subheadline": "Low in calories, rich in plant protein & fiber for guilt-free evening snacking.",
        "pills": ["High Protein", "Low Calorie", "Olive Oil Roasted"],
        "music_genre": "funk_and_groove",
        "caption": (
            "Craving something crunchy at 5 PM without the post-snack guilt? "
            "Roasted Makhana from Mithila is naturally light, packed with plant protein, "
            "and gentle on digestion—no deep frying, no preservatives.\n\n"
            "Bring home the authentic taste of Yummy Mithila today. "
            "Search 'Yummy Mithila' and Buy on Flipkart!"
        ),
    },
    {
        "eyebrow": "DAILY WELLNESS BENEFIT",
        "headline": "Clean Energy That Lasts",
        "subheadline": "Low glycemic index fox nuts keep your afternoon energy steady without sugar crashes.",
        "pills": ["Low Glycemic", "Antioxidant Rich", "100% Homemade"],
        "music_genre": "reels_beats",
        "caption": (
            "Skip the heavy afternoon slump. Makhana releases energy slowly thanks to its "
            "low glycemic index, making it the ultimate desk and chai-time companion.\n\n"
            "Roasted in olive oil with zero preservatives—straight from Mithila's kitchens. "
            "Buy Yummy Mithila Roasted Makhana on Flipkart today!"
        ),
    },
    {
        "eyebrow": "HEART-FRIENDLY SNACK",
        "headline": "Zero Trans Fat. Pure Crunch.",
        "subheadline": "Naturally rich in magnesium and potassium to support everyday active living.",
        "pills": ["Zero Trans Fat", "Magnesium Rich", "Preservative-Free"],
        "music_genre": "reels_beats",
        "caption": (
            "Good snacking shouldn't mean compromising on taste. Makhana is naturally low "
            "in saturated fat and packed with essential minerals like magnesium and potassium.\n\n"
            "Upgrade your snack shelf with Yummy Mithila—available in Minty Salted, "
            "Cream & Onion, Tomato Twist, and Fiery Peri. Buy on Flipkart now!"
        ),
    },
    {
        "eyebrow": "GUT-FRIENDLY CHOICE",
        "headline": "Light On Your Stomach",
        "subheadline": "Naturally gluten-free and rich in dietary fiber so you stay full without feeling heavy.",
        "pills": ["Gluten-Free", "Fiber Rich", "Small Batch"],
        "music_genre": "lofi_and_chill",
        "caption": (
            "Fried chips leave you sluggish—roasted makhana keeps you light and satisfied. "
            "Naturally gluten-free and rich in fiber, it's the snack your whole family can enjoy.\n\n"
            "Taste tradition with Yummy Mithila. Order your favourite flavours on Flipkart!"
        ),
    },
    {
        "eyebrow": "PROTEIN POWER",
        "headline": "Your Post-Workout Crunch",
        "subheadline": "Wholesome plant protein and calcium in every handful—roasted, never fried.",
        "pills": ["Plant Protein", "Calcium Source", "Roasted Fresh"],
        "music_genre": "reels_beats",
        "caption": (
            "Refuel smart after a walk, workout, or busy workday. Makhana brings together "
            "plant protein, calcium, and irresistible crunch in every bite.\n\n"
            "100% homemade with pure ingredients. Buy Yummy Mithila on Flipkart today!"
        ),
    },
    {
        "eyebrow": "TRADITION MEETS HEALTH",
        "headline": "Ancient Mithila Superfood",
        "subheadline": "Handpicked fox nuts packed with antioxidants for glowing, everyday wellness.",
        "pills": ["Antioxidants", "Pure Ingredients", "Mithila Heritage"],
        "music_genre": "indian_and_world",
        "caption": (
            "Before 'superfoods' were a trend, Mithila kitchens already knew the magic of makhana. "
            "Rich in antioxidants and roasted in olive oil, every jar is pure comfort and crunch.\n\n"
            "Experience authentic Mithila flavours—Buy Yummy Mithila on Flipkart!"
        ),
    },
    {
        "eyebrow": "SMART FAMILY SNACK",
        "headline": "Kids Love It. Parents Trust It.",
        "subheadline": "No artificial flavours, no chemicals—just clean, crunchy roasted makhana.",
        "pills": ["No Chemicals", "Zero Preservatives", "Family Favourite"],
        "music_genre": "happy_and_upbeat",
        "caption": (
            "Finding a snack that tastes amazing AND has a clean ingredient list shouldn't be hard. "
            "Yummy Mithila Roasted Makhana is crafted in small batches with zero preservatives.\n\n"
            "Stock up on our bestselling flavours—Buy on Flipkart today!"
        ),
    },
]

FALLBACK_STORIES = [
    {
        "eyebrow": "HEALTHY HABIT #1",
        "headline": "Swap 5 PM Chips For Crunch",
        "habit_tip": "Keep a jar of roasted makhana at your desk so evening cravings stay clean and light.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "funk_and_groove",
    },
    {
        "eyebrow": "MORNING WELLNESS TIP",
        "headline": "Hydrate First, Snack Smart",
        "habit_tip": "Start with water and pair your mid-morning tea with protein-rich roasted makhana.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "happy_and_upbeat",
    },
    {
        "eyebrow": "CLEAN EATING HABIT",
        "headline": "Read The Back Of The Pack",
        "habit_tip": "Choose snacks with zero preservatives and olive-oil roasting over deep-fried namkeen.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "lofi_and_chill",
    },
    {
        "eyebrow": "SMART SNACKING",
        "headline": "Eat Mindfully, Not Heavily",
        "habit_tip": "Portion a handful of crunchy fox nuts between meals to stay full and energized all day.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "indian_and_world",
    },
    {
        "eyebrow": "DAILY HABIT CHECK",
        "headline": "Ditch Refined Sugar Cravings",
        "habit_tip": "Beat late-night munchies with light, fiber-rich Yummy Mithila Roasted Makhana.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "lofi_and_chill",
    },
    {
        "eyebrow": "WELLNESS ROUTINE",
        "headline": "Fuel Your Workday Cleanly",
        "habit_tip": "Swap heavy biscuits for low-glycemic makhana to stay focused without afternoon slumps.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "reels_beats",
    },
    {
        "eyebrow": "FAMILY FOOD HABIT",
        "headline": "Keep Healthy Snacks Visible",
        "habit_tip": "When wholesome roasted makhana is on the kitchen counter, everyone reaches for better food.",
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "happy_and_upbeat",
    },
]


def _extract_json(text: str) -> dict:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    return json.loads(text)


def infer_music_genre(copy_data: dict, rules: dict) -> str:
    """Validate Gemini's chosen genre or infer the best matching genre from keywords."""
    g = str(copy_data.get("music_genre", "")).strip().lower()
    if g in VALID_GENRES:
        return g

    text_blob = " ".join(
        str(copy_data.get(k, "")) for k in ("eyebrow", "headline", "subheadline", "habit_tip", "caption")
    ).lower()
    genres_cfg = rules.get("music_rules", {}).get("genres", {})
    best_genre, best_score = "indian_and_world", -1
    for genre_key, cfg in genres_cfg.items():
        score = sum(1 for kw in cfg.get("keywords", []) if kw.lower() in text_blob)
        if score > best_score:
            best_score = score
            best_genre = genre_key
    return best_genre


def generate_copy(mode: str, rules: dict, recent_headlines: list[str]) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    recent_str = ", ".join(recent_headlines[-14:]) if recent_headlines else "None"

    genre_guide = "\n".join(
        f'- "{k}": {v["description"]}'
        for k, v in rules.get("music_rules", {}).get("genres", {}).items()
    )

    if mode == "post":
        prompt = f"""You are a senior social media copywriter for "{rules['brand']['name']}" ({rules['brand']['handle']}), an authentic Indian brand selling homemade, olive-oil roasted, preservative-free Mithila makhana (fox nuts) on Flipkart.

Create fresh content for today's 6 PM Instagram Post.
Rules:
- Focus strictly on ONE specific health benefit of makhana (e.g., high plant protein, low calorie, gluten-free, rich in magnesium/calcium, antioxidant-rich, low glycemic index, gut-friendly fiber, zero trans fat, heart-friendly, great for kids/office snacking).
- Include a clear "Buy on Flipkart" call-to-action.
- Do NOT repeat or closely paraphrase any of these recent headlines: {recent_str}
- Never make medical cure claims and never mention AI.
- Pick the single most relevant background music genre for this topic from these exact keys:
{genre_guide}

Return ONLY valid JSON with these exact keys:
{{
  "eyebrow": "2-3 UPPERCASE WORDS (e.g. MAKHANA SUPERFOOD)",
  "headline": "3-5 punchy words (max 28 chars, looks great in large editorial serif)",
  "subheadline": "1 crisp sentence explaining the benefit (max 90 chars)",
  "pills": ["2-word badge", "2-word badge", "2-word badge"],
  "music_genre": "one exact genre key from the list above",
  "caption": "Engaging 2-paragraph Instagram caption (60-90 words) highlighting the makhana benefit and ending with a clear 'Buy Yummy Mithila on Flipkart' CTA. Do NOT include hashtags (we append them automatically)."
}}"""
    else:
        prompt = f"""You are a senior social media copywriter for "{rules['brand']['name']}" ({rules['brand']['handle']}), an authentic Indian brand selling healthy, homemade, olive-oil roasted makhana on Flipkart.

Create fresh content for today's 11 AM Instagram Story.
Rules:
- Share ONE simple, actionable daily healthy food habit (e.g., swapping fried evening snacks, mindful portioning, reading ingredient labels, staying hydrated before snacking, avoiding refined sugar slumps, packing clean travel/office snacks).
- Connect it naturally to choosing healthy makhana from Yummy Mithila and include a clear "Buy on Flipkart" CTA.
- Do NOT repeat or closely paraphrase any of these recent headlines: {recent_str}
- Never mention AI.
- Pick the single most relevant background music genre for this topic from these exact keys:
{genre_guide}

Return ONLY valid JSON with these exact keys:
{{
  "eyebrow": "2-3 UPPERCASE WORDS (e.g. DAILY HEALTHY HABIT)",
  "headline": "3-5 punchy words (max 28 chars)",
  "habit_tip": "1 crisp, motivating tip (max 105 chars) linking the healthy habit to Yummy Mithila makhana",
  "cta_text": "Buy Healthy Makhana on Flipkart",
  "music_genre": "one exact genre key from the list above"
}}"""

    if api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.85,
                "responseMimeType": "application/json",
            },
        }
        try:
            resp = requests.post(url, json=payload, timeout=30)
            if resp.status_code == 200:
                raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                data = _extract_json(raw_text)
                if mode == "post" and all(k in data for k in ("eyebrow", "headline", "subheadline", "pills", "caption")):
                    data["pills"] = [str(p)[:22] for p in data["pills"][:3]]
                    data["music_genre"] = infer_music_genre(data, rules)
                    hashtags = " ".join(rules["post"]["hashtags"])
                    data["full_caption"] = f"{data['caption'].strip()}\n\n{hashtags}"
                    return data
                if mode == "story" and all(k in data for k in ("eyebrow", "headline", "habit_tip")):
                    data.setdefault("cta_text", "Buy Healthy Makhana on Flipkart")
                    data["music_genre"] = infer_music_genre(data, rules)
                    return data
        except Exception as e:
            print(f"[content_gen] Gemini API fallback triggered: {e}")

    # Curated fallback (guarantees zero missed days)
    pool = FALLBACK_POSTS if mode == "post" else FALLBACK_STORIES
    unused = [item for item in pool if item["headline"] not in recent_headlines]
    chosen = dict(random.choice(unused or pool))
    chosen["music_genre"] = infer_music_genre(chosen, rules)
    if mode == "post":
        hashtags = " ".join(rules["post"]["hashtags"])
        chosen["full_caption"] = f"{chosen['caption'].strip()}\n\n{hashtags}"
    return chosen


FALLBACK_REELS = [
    {
        "headline": "Shaam Ki Bhookh Ka Healthy Solution",
        "music_genre": "funk_and_groove",
        "caption": (
            "Shaam ke 5 baje fried chips aur heavy namkeen ki jagah try karo "
            "Yummy Mithila Roasted Makhana! 100% homemade, olive oil mein roasted, "
            "high plant protein aur zero preservatives.\n\n"
            "Abhi Flipkart par 'Yummy Mithila' search karo aur apna favourite flavour order karo!"
        ),
        "scenes": [
            {
                "tag": "5 PM CRAVING FIX",
                "line1": "SHAAM KI BHOOKH?",
                "line2": "ZERO GUILT CRUNCH.",
                "stamp": "100% ROASTED • NOT FRIED",
                "voiceover_hi": "शाम के पाँच बजते ही कुछ क्रंची खाने का मन करता है ना?",
                "subtitle_en": "Shaam ke 5 baje kuch crunchy khane ka mann karta hai na?",
            },
            {
                "tag": "THE 5 PM MISTAKE",
                "bad_label": "FRIED CHIPS & NAMKEEN",
                "bad_sub": "EXCESS PALM OIL  •  EMPTY CALORIES  •  HEAVY SLUMP",
                "good_label": "ROASTED MAKHANA",
                "good_sub": "OLIVE OIL ROASTED  •  LIGHT & CRUNCHY",
                "box1": "OLIVE OIL",
                "box2": "HIGH PROTEIN",
                "box3": "ZERO GUILT",
                "voiceover_hi": "पर तले हुए चिप्स और नमकीन छोड़कर, अब ट्राई करो रोस्टेड मखाना!",
                "subtitle_en": "Par fried chips aur namkeen chhodkar, try karo Roasted Makhana!",
            },
            {
                "tag": "WHY MAKHANA WINS",
                "headline": "NUTRITION • SAME SERVING",
                "bars": [
                    {"label": "PLANT PROTEIN & FIBER", "value_text": "HIGH", "pct": 0.92, "color": "yellow"},
                    {"label": "CALORIES VS FRIED CHIPS", "value_text": "65% LESS", "pct": 0.35, "color": "cream"},
                    {"label": "PRESERVATIVES & CHEMICALS", "value_text": "0%", "pct": 0.08, "color": "red"},
                ],
                "stamp": "SMART EVENING SUPERFOOD",
                "voiceover_hi": "इसमें है हाई प्लांट प्रोटीन, कम कैलोरी, और ज़ीरो प्रिजर्वेटिव्स।",
                "subtitle_en": "Isme hai high plant protein, kam calories, aur zero preservatives.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "badges": ["100% HOMEMADE", "OLIVE OIL ROASTED", "NO PRESERVATIVES"],
                "voiceover_hi": "यम्मी मिथिला का मखाना है सौ प्रतिशत होममेड और ऑलिव ऑयल में रोस्टेड।",
                "subtitle_en": "Yummy Mithila ka makhana hai 100% homemade aur olive oil roasted.",
            },
            {
                "line1": "ORDER YUMMY MITHILA",
                "line2": "ROASTED MAKHANA",
                "line3": "ON FLIPKART TODAY!",
                "comment_cta": "WHICH FLAVOUR FIRST? TELL US IN COMMENTS",
                "voiceover_hi": "आज ही फ्लिपकार्ट से ऑर्डर करो यम्मी मिथिला रोस्टेड मखाना!",
                "subtitle_en": "Aaj hi Flipkart se order karo Yummy Mithila Roasted Makhana!",
            },
        ],
    },
    {
        "headline": "Office Desk Ka Smart Protein Snack",
        "music_genre": "reels_beats",
        "caption": (
            "Office mein afternoon slump aur biscuits ko kaho bye-bye! "
            "Low glycemic index wala Yummy Mithila Roasted Makhana deta hai steady clean energy "
            "bina sugar crash ke.\n\n"
            "Search 'Yummy Mithila' and Buy on Flipkart today!"
        ),
        "scenes": [
            {
                "tag": "OFFICE ENERGY HACK",
                "line1": "DESK PE NEEND?",
                "line2": "SWAP YOUR SNACK.",
                "stamp": "LOW GLYCEMIC ENERGY",
                "voiceover_hi": "ऑफिस में दोपहर की सुस्ती भगाने के लिए बिस्किट खाते हो?",
                "subtitle_en": "Office mein afternoon slump bhagane ke liye biscuits khate ho?",
            },
            {
                "tag": "THE SUGAR CRASH",
                "bad_label": "MAIDA BISCUITS",
                "bad_sub": "REFINED SUGAR  •  ENERGY CRASH  •  ZERO NUTRITION",
                "good_label": "ROASTED MAKHANA",
                "good_sub": "STEADY ENERGY  •  MAGNESIUM & FIBER RICH",
                "box1": "NO MAIDA",
                "box2": "CLEAN FUEL",
                "box3": "ALL DAY FOCUS",
                "voiceover_hi": "मैदा और चीनी छोड़ो, अब डेस्क पर रखो क्रंची रोस्टेड मखाना।",
                "subtitle_en": "Maida aur sugar chhodo, ab desk par rakho crunchy Roasted Makhana.",
            },
            {
                "tag": "CLEAN WORKDAY FUEL",
                "headline": "WHAT EVERY HANDFUL GIVES",
                "bars": [
                    {"label": "STEADY LOW-GI ENERGY", "value_text": "HIGH", "pct": 0.90, "color": "yellow"},
                    {"label": "GUT-FRIENDLY FIBER", "value_text": "NATURAL", "pct": 0.78, "color": "cream"},
                    {"label": "ADDED REFINED SUGAR", "value_text": "0%", "pct": 0.08, "color": "red"},
                ],
                "stamp": "SMART DESK SUPERFOOD",
                "voiceover_hi": "इसका लो ग्लाइसेमिक इंडेक्स आपको दिन भर एनर्जेटिक और हल्का रखता है।",
                "subtitle_en": "Iska low glycemic index aapko din bhar energetic aur light rakhta hai.",
            },
            {
                "tag": "PURE MITHILA CRAFT",
                "badges": ["SMALL BATCH ROASTED", "OLIVE OIL CRUNCH", "ZERO CHEMICALS"],
                "voiceover_hi": "यम्मी मिथिला का हर जार है स्मॉल बैच में बना, शुद्ध और सुपर टेस्टी।",
                "subtitle_en": "Yummy Mithila ka har jar hai small batch mein bana, pure aur tasty.",
            },
            {
                "line1": "UPGRADE YOUR DESK",
                "line2": "YUMMY MITHILA",
                "line3": "BUY ON FLIPKART!",
                "comment_cta": "PERI PERI OR MINTY SALTED? COMMENT BELOW",
                "voiceover_hi": "अभी फ्लिपकार्ट से मंगाओ यम्मी मिथिला रोस्टेड मखाना!",
                "subtitle_en": "Abhi Flipkart se mangao Yummy Mithila Roasted Makhana!",
            },
        ],
    },
    {
        "headline": "Mithila Ka Ancient Superfood Crunch",
        "music_genre": "indian_and_world",
        "caption": (
            "Superfood trend se pehle hi Mithila ke gharon mein makhana sabka favourite tha! "
            "Antioxidants, calcium aur authentic taste se bhara Yummy Mithila Roasted Makhana "
            "ab seedha aapke ghar tak.\n\n"
            "Order Yummy Mithila on Flipkart today!"
        ),
        "scenes": [
            {
                "tag": "ANCIENT SUPERFOOD",
                "line1": "MITHILA KA MAGIC",
                "line2": "HAR BITE MEIN HEALTH.",
                "stamp": "PURE FOX NUTS • DARBHANGA",
                "voiceover_hi": "क्या आप जानते हैं मिथिला का मखाना भारत का सबसे पुराना सुपरफूड है?",
                "subtitle_en": "Kya aap jaante hain Mithila ka makhana India ka asli superfood hai?",
            },
            {
                "tag": "REAL VS PACKAGED",
                "bad_label": "PROCESSED SNACKS",
                "bad_sub": "ARTIFICIAL FLAVOURS  •  TRANS FAT  •  HEAVY OIL",
                "good_label": "YUMMY MITHILA",
                "good_sub": "HANDPICKED FOX NUTS  •  HOMEMADE MASALA",
                "box1": "GLUTEN FREE",
                "box2": "ANTIOXIDANTS",
                "box3": "PURE TASTE",
                "voiceover_hi": "आर्टिफिशियल स्नैक्स नहीं, चुनिए असली होममेड रोस्टेड मखाना।",
                "subtitle_en": "Artificial snacks nahi, chuniye asli homemade Roasted Makhana.",
            },
            {
                "tag": "FAMILY NUTRITION",
                "headline": "WHY FAMILIES LOVE IT",
                "bars": [
                    {"label": "ANTIOXIDANTS & CALCIUM", "value_text": "RICH", "pct": 0.91, "color": "yellow"},
                    {"label": "LIGHT ON DIGESTION", "value_text": "100% VEGAN", "pct": 0.84, "color": "cream"},
                    {"label": "TRANS FAT & PRESERVATIVES", "value_text": "ZERO", "pct": 0.08, "color": "red"},
                ],
                "stamp": "KIDS & PARENTS FAVOURITE",
                "voiceover_hi": "ये है ग्लूटेन फ्री, एंटीऑक्सीडेंट्स से भरपूर और पूरे परिवार के लिए बेस्ट।",
                "subtitle_en": "Ye hai gluten-free, antioxidants se bharpoor aur family ke liye best.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "badges": ["100% HOMEMADE", "ROASTED IN OLIVE OIL", "4 AMAZING FLAVOURS"],
                "voiceover_hi": "मिथिला की रसोई से सीधे आपके द्वार तक, बिना किसी प्रिजर्वेटिव के।",
                "subtitle_en": "Mithila ki rasoi se seedhe aapke dwar tak, bina kisi preservative ke.",
            },
            {
                "line1": "BRING HOME HEALTH",
                "line2": "YUMMY MITHILA",
                "line3": "BUY ON FLIPKART!",
                "comment_cta": "SAVE THIS REEL FOR YOUR NEXT GROCERY LIST",
                "voiceover_hi": "आज ही फ्लिपकार्ट से ऑर्डर करें यम्मी मिथिला रोस्टेड मखाना!",
                "subtitle_en": "Aaj hi Flipkart se order karein Yummy Mithila Roasted Makhana!",
            },
        ],
    },
]


def generate_reel_script(rules: dict, recent_headlines: list[str]) -> dict:
    """Generate a 5-scene high-retention Hindi-voiced Reel script for the kinetic Reel engine."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    recent_str = ", ".join(recent_headlines[-14:]) if recent_headlines else "None"
    genre_guide = "\n".join(
        f'- "{k}": {v["description"]}'
        for k, v in rules.get("music_rules", {}).get("genres", {}).items()
    )

    prompt = f"""You are a viral Indian Instagram Reel scriptwriter for "{rules['brand']['name']}" ({rules['brand']['handle']}), an authentic Indian brand selling homemade, olive-oil roasted, preservative-free Mithila makhana on Flipkart.

Create a fresh 5-scene high-retention Reel script (total ~18-22 seconds spoken) about ONE specific health benefit or everyday snacking moment of roasted makhana.
Rules:
- Voiceover (`voiceover_hi`) MUST be in natural, warm, conversational Hindi written in Devanagari script (for Microsoft Neural voice hi-IN-SwaraNeural). Keep each scene's line short (10-14 words max).
- Subtitle (`subtitle_en`) MUST be the matching crisp Hinglish line (Latin script) so karaoke captions render cleanly on screen.
- On-screen visual headlines/labels MUST be ultra-short punchy English/Hinglish (max 22 chars per line so nothing overflows).
- Do NOT repeat any of these recent topics/headlines: {recent_str}
- Never make medical cure claims and never mention AI.
- Pick the best matching background music genre from:
{genre_guide}

Return ONLY valid JSON matching this exact 5-scene structure:
{{
  "headline": "Short unique Reel title (max 40 chars)",
  "music_genre": "one exact genre key from the list above",
  "caption": "Engaging 2-paragraph Hinglish/English Instagram caption (50-80 words) ending with 'Buy Yummy Mithila on Flipkart' CTA (no hashtags).",
  "scenes": [
    {{
      "tag": "2-3 UPPERCASE WORDS",
      "line1": "MAX 18 CHARS",
      "line2": "MAX 18 CHARS",
      "stamp": "MAX 24 CHARS",
      "voiceover_hi": "10-14 words in natural Devanagari Hindi hook",
      "subtitle_en": "Matching Hinglish karaoke subtitle"
    }},
    {{
      "tag": "2-3 UPPERCASE WORDS",
      "bad_label": "MAX 20 CHARS",
      "bad_sub": "3 short bullet points separated by •",
      "good_label": "ROASTED MAKHANA",
      "good_sub": "2 short benefits separated by •",
      "box1": "MAX 12 CHARS",
      "box2": "MAX 12 CHARS",
      "box3": "MAX 12 CHARS",
      "voiceover_hi": "10-14 words in Devanagari Hindi explaining the smart swap",
      "subtitle_en": "Matching Hinglish karaoke subtitle"
    }},
    {{
      "tag": "WHY MAKHANA WINS",
      "headline": "MAX 24 CHARS",
      "bars": [
        {{"label": "METRIC 1", "value_text": "SHORT VALUE", "pct": 0.90, "color": "yellow"}},
        {{"label": "METRIC 2", "value_text": "SHORT VALUE", "pct": 0.45, "color": "cream"}},
        {{"label": "PRESERVATIVES", "value_text": "0%", "pct": 0.08, "color": "red"}}
      ],
      "stamp": "MAX 24 CHARS",
      "voiceover_hi": "10-14 words in Devanagari Hindi highlighting the nutrition win",
      "subtitle_en": "Matching Hinglish karaoke subtitle"
    }},
    {{
      "tag": "MITHILA KE RASOI SE",
      "badges": ["100% HOMEMADE", "OLIVE OIL ROASTED", "NO PRESERVATIVES"],
      "voiceover_hi": "10-14 words in Devanagari Hindi introducing Yummy Mithila quality",
      "subtitle_en": "Matching Hinglish karaoke subtitle"
    }},
    {{
      "line1": "ORDER YUMMY MITHILA",
      "line2": "ROASTED MAKHANA",
      "line3": "ON FLIPKART TODAY!",
      "comment_cta": "MAX 38 CHARS ENGAGEMENT QUESTION",
      "voiceover_hi": "8-12 words in Devanagari Hindi Flipkart CTA",
      "subtitle_en": "Matching Hinglish karaoke subtitle"
    }}
  ]
}}"""

    if api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.85,
                "responseMimeType": "application/json",
            },
        }
        try:
            resp = requests.post(url, json=payload, timeout=35)
            if resp.status_code == 200:
                raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                data = _extract_json(raw_text)
                if (
                    isinstance(data.get("scenes"), list)
                    and len(data["scenes"]) == 5
                    and all(s.get("voiceover_hi") for s in data["scenes"])
                ):
                    data["music_genre"] = infer_music_genre(data, rules)
                    hashtags = " ".join(rules["post"]["hashtags"])
                    data["full_caption"] = f"{data.get('caption', '').strip()}\n\n{hashtags}"
                    return data
        except Exception as e:
            print(f"[content_gen] Gemini Reel script fallback triggered: {e}")

    unused = [item for item in FALLBACK_REELS if item["headline"] not in recent_headlines]
    chosen = json.loads(json.dumps(random.choice(unused or FALLBACK_REELS)))
    chosen["music_genre"] = infer_music_genre(chosen, rules)
    hashtags = " ".join(rules["post"]["hashtags"])
    chosen["full_caption"] = f"{chosen['caption'].strip()}\n\n{hashtags}"
    return chosen
