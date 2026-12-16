"""Generate fresh, rule-compliant Instagram Post & Story copy + topic-matched music genre via Gemini API."""
import datetime
import json
import os
import random
import re
import time
import requests

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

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
        ist_hour = datetime.datetime.now(IST).hour
        slot_label = "11:00 AM morning" if ist_hour < 15 else "8:30 PM evening"
        slot_vibe = (
            "mid-morning tea / workday healthy food habit"
            if ist_hour < 15
            else "evening wind-down / light guilt-free night snacking habit"
        )
        prompt = f"""You are a senior social media copywriter for "{rules['brand']['name']}" ({rules['brand']['handle']}), an authentic Indian brand selling healthy, homemade, olive-oil roasted makhana on Flipkart.

Create fresh content for today's {slot_label} Instagram Story (focus: {slot_vibe}).
Rules:
- Share ONE simple, actionable daily healthy food habit suited to {slot_label} (e.g., swapping fried evening snacks, mindful portioning, reading ingredient labels, staying hydrated before snacking, avoiding late-night sugar/chips, packing clean office snacks).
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
  "poll_question": "Short relatable {slot_label} healthy-habit question (max 42 chars)",
  "poll_option_a": "Common unhealthy snack (max 26 chars)",
  "poll_option_b": "Healthy roasted makhana swap (max 26 chars)",
  "photo_caption": "2-4 word lowercase polaroid caption",
  "stock_query": "2-4 word real photo query for Wikimedia Commons",
  "beat_voiceovers_hi": [
    "10-12 words Devanagari Hindi {slot_label} poll question for natural Indian male voice",
    "10-12 words Devanagari Hindi daily healthy food habit tip",
    "10-12 words Devanagari Hindi introducing यमी मिथिला roasted makhana (always write यमी मिथिला)",
    "10-12 words Devanagari Hindi Flipkart CTA + reply MAKHANA for link"
  ],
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
        for attempt in range(3):
            try:
                resp = requests.post(url, json=payload, timeout=35)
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
                if attempt < 2:
                    time.sleep(4 * (attempt + 1))
            except Exception as e:
                print(f"[content_gen] Gemini API attempt {attempt + 1}/3 failed: {e}")
                if attempt < 2:
                    time.sleep(4 * (attempt + 1))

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
        "headline": "5 PM Craving Weight-Loss Swap",
        "music_genre": "funk_and_groove",
        "caption": (
            "Save this 5 PM healthy snacking guide! Fried chips (~530 kcal/100g) cause evening sluggishness, "
            "while olive-oil roasted makhana (~347 kcal/100g) gives steady low-GI energy, plant protein, and fiber.\n\n"
            "Search 'Yummy Mithila' on Flipkart to order 100% homemade roasted makhana—and comment your favourite flavour below!"
        ),
        "scenes": [
            {
                "tag": "SAVE THIS • 5 PM HEALTH TIP",
                "line1": "SHAAM KI BHOOKH?",
                "line2": "YE GALTI MAT KARO.",
                "save_cue": "Save & share with your 5 PM chai partner",
                "stock_query": "Masala chai Indian tea snack",
                "voiceover_hi": "शाम की भूख में गलत स्नैक आपकी पूरी डाइट खराब कर सकता है। ये वीडियो अभी सेव कर लो!",
                "subtitle_en": "Shaam ki bhookh mein galat snack aapki poori diet kharab kar sakta hai. Ye video abhi save kar lo!",
            },
            {
                "tag": "THE 5 PM MISTAKE",
                "bad_label": "FRIED CHIPS & NAMKEEN",
                "problem_facts": [
                    ["~530 kcal / 100g", "Deep-fried in refined palm oil"],
                    ["6 PM Energy Crash", "Empty calories & heavy sluggishness"],
                ],
                "stock_query": "Potato chips fried snack",
                "voiceover_hi": "तले हुए चिप्स और नमकीन में होता है पाम ऑयल और खाली कैलोरी, जिससे शाम को आलस और वजन बढ़ता है।",
                "subtitle_en": "Tale hue chips aur namkeen mein palm oil aur khaali calories hoti hain, jisse aalas aur weight badhta hai.",
            },
            {
                "tag": "SMART 5 PM SWAP",
                "headline": "WHY ROASTED MAKHANA WINS",
                "tips": [
                    ["Low Glycemic Index", "Steady energy without sugar crashes"],
                    ["High Plant Protein & Fiber", "Keeps you full & light till dinner"],
                    ["~347 kcal vs 530 kcal", "Lighter on your stomach & waistline"],
                ],
                "stock_query": "Roasted Makhana Foxnut bowl",
                "voiceover_hi": "इसकी जगह रोस्टेड मखाना लो। लो ग्लाइसेमिक इंडेक्स, हाई फाइबर और प्लांट प्रोटीन, जो डिनर तक पेट भरा रखता है।",
                "subtitle_en": "Iski jagah roasted makhana lo. Low glycemic index, high fiber aur plant protein, jo dinner tak pet bhara rakhta hai.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"],
                "voiceover_hi": "और अगर घर जैसा स्वाद चाहिए, तो यमी मिथिला का ऑलिव ऑयल रोस्टेड मखाना ट्राई करो।",
                "subtitle_en": "Aur agar ghar jaisa swad chahiye, toh Yummy Mithila ka olive oil roasted makhana try karo.",
            },
            {
                "comment_cta": "Comment your favourite flavour • Share with a friend",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करो, और कमेंट में बताओ आपका फेवरेट फ्लेवर कौन सा है!",
                "subtitle_en": "Flipkart par Yummy Mithila search karke aaj hi order karo, aur comment mein batao aapka favourite flavour kaun sa hai!",
            },
        ],
    },
    {
        "headline": "Beat 4 PM Office Slump Naturally",
        "music_genre": "lofi_and_chill",
        "caption": (
            "Bookmark this for your workday! Refined-flour biscuits spike blood sugar and trigger afternoon sleepiness. "
            "Switch to low-glycemic roasted makhana for clean focus till 7 PM.\n\n"
            "Search 'Yummy Mithila' on Flipkart and tag your office desk buddy!"
        ),
        "scenes": [
            {
                "tag": "SAVE THIS • WORKDAY TIP",
                "line1": "OFFICE MEIN NEEND?",
                "line2": "CHECK YOUR SNACK.",
                "save_cue": "Share this with your office desk buddy",
                "stock_query": "Office desk coffee laptop",
                "voiceover_hi": "ऑफिस में दोपहर चार बजे नींद आने का असली कारण आपका स्नैक हो सकता है। ये रील अभी सेव करो!",
                "subtitle_en": "Office mein 4 baje neend aane ka asli karan aapka snack ho sakta hai. Save this!",
            },
            {
                "tag": "THE SUGAR CRASH",
                "bad_label": "MAIDA BISCUITS & COOKIES",
                "problem_facts": [
                    ["Refined Flour & Sugar", "Rapid blood-sugar spike then crash"],
                    ["Zero Satiety Fiber", "Hungry again within 45 minutes"],
                ],
                "stock_query": "Biscuits cookies tea snack",
                "voiceover_hi": "मैदा और चीनी वाले बिस्किट पहले शुगर स्पाइक करते हैं, और फिर तुरंत सुस्ती और थकान लाते हैं।",
                "subtitle_en": "Maida aur sugar wale biscuits pehle sugar spike aur fir thakan laate hain.",
            },
            {
                "tag": "CLEAN DESK FUEL",
                "headline": "3 REASONS TO KEEP MAKHANA",
                "tips": [
                    ["Slow-Release Energy", "Low GI keeps focus steady all afternoon"],
                    ["Magnesium & Potassium", "Supports calm nerves during busy days"],
                    ["Zero Mess Crunch", "Clean roasted snack right at your desk"],
                ],
                "stock_query": "Roasted Makhana Foxnut",
                "voiceover_hi": "इसकी जगह डेस्क पर रखो रोस्टेड मखाना। लो ग्लाइसेमिक एनर्जी, मैग्नीशियम और ज़ीरो मैदा।",
                "subtitle_en": "Desk par rakho roasted makhana: low GI energy, magnesium aur zero maida.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["Small Batch", "Olive Oil Roasted", "Zero Preservatives"],
                "voiceover_hi": "बिना प्रिजर्वेटिव वाला क्रंची स्वाद चाहिए तो यमी मिथिला का रोस्टेड मखाना ट्राई करो।",
                "subtitle_en": "Bina preservative crunchy swad ke liye Yummy Mithila roasted makhana try karo.",
            },
            {
                "comment_cta": "Peri Peri or Minty Salted? Comment below!",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी मंगाओ, और कमेंट में अपना फेवरेट फ्लेवर बताओ!",
                "subtitle_en": "Flipkart par Yummy Mithila search karo aur comment mein flavour batao!",
            },
        ],
    },
]


def generate_reel_script(rules: dict, recent_headlines: list[str]) -> dict:
    """Generate a 5-scene high-engagement, IG-safe Hindi-voiced Reel script."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    recent_str = ", ".join(recent_headlines[-14:]) if recent_headlines else "None"
    genre_guide = "\n".join(
        f'- "{k}": {v["description"]}'
        for k, v in rules.get("music_rules", {}).get("genres", {}).items()
    )

    prompt = f"""You are a top Indian health & lifestyle Instagram Reels strategist for "{rules['brand']['name']}" ({rules['brand']['handle']}), selling 100% homemade, olive-oil roasted Mithila makhana on Flipkart.

Create a fresh 5-scene high-engagement Reel script (~22-28 seconds) centered on a REAL searchable health/lifestyle tip (weight management, beating evening cravings, gut health, clean office snacking, blood-sugar steady energy, kids nutrition) that compels viewers to SAVE, SHARE, and COMMENT.

Strict Rules:
- Scene 1 MUST start with a relatable health/lifestyle hook + save/share trigger (NEVER mention the brand or product in Scene 1).
- Scenes 1, 2, and 3 MUST include a simple English `stock_query` (2-4 words) so we fetch a real contextual photo from Wikimedia Commons (e.g., "Masala chai tea", "Potato chips fried", "Roasted Makhana").
- Scene 4 introduces Yummy Mithila naturally.
- Scene 5 drives Flipkart search ("Yummy Mithila") + asks a specific question for COMMENTS and SHARES.
- Voiceover (`voiceover_hi`): Natural, calm, trustworthy Devanagari Hindi for hi-IN-SwaraNeural. ALWAYS write the brand name as "यमी मिथिला" (never "यम्मी मिथिला") so it is spoken smoothly in one go.
- Subtitle (`subtitle_en`): Exact word-for-word Hinglish transliteration of `voiceover_hi` (same word count so karaoke highlights stay 100% locked to speech).
- Do NOT repeat these recent topics: {recent_str}
- Never make medical cure claims and never mention AI.
- Pick the best matching background music genre from:
{genre_guide}

Return ONLY valid JSON:
{{
  "headline": "Short unique Reel title (max 40 chars)",
  "music_genre": "one exact genre key",
  "caption": "Engaging 2-paragraph caption (60-85 words) with save/share value + Flipkart CTA (no hashtags).",
  "scenes": [
    {{
      "tag": "SAVE THIS • HEALTH TIP",
      "line1": "MAX 18 CHARS",
      "line2": "MAX 18 CHARS",
      "save_cue": "Short save/share nudge (max 42 chars)",
      "stock_query": "2-4 word real photo query",
      "voiceover_hi": "12-16 words Hindi hook telling viewer to save this health tip",
      "subtitle_en": "Matching Hinglish subtitle"
    }},
    {{
      "tag": "THE MISTAKE",
      "bad_label": "MAX 22 CHARS",
      "problem_facts": [
        ["Fact 1 Title (max 20 chars)", "Short explanation (max 34 chars)"],
        ["Fact 2 Title (max 20 chars)", "Short explanation (max 34 chars)"]
      ],
      "stock_query": "2-4 word real photo query of unhealthy habit",
      "voiceover_hi": "12-16 words Hindi explaining why the common habit hurts health",
      "subtitle_en": "Matching Hinglish subtitle"
    }},
    {{
      "tag": "SMART HEALTH SWAP",
      "headline": "MAX 24 CHARS",
      "tips": [
        ["Benefit 1 Title", "Short searchable health fact (max 38 chars)"],
        ["Benefit 2 Title", "Short searchable health fact (max 38 chars)"],
        ["Benefit 3 Title", "Short searchable health fact (max 38 chars)"]
      ],
      "stock_query": "Roasted Makhana Foxnut",
      "voiceover_hi": "14-18 words Hindi giving the actionable makhana health swap",
      "subtitle_en": "Matching Hinglish subtitle"
    }},
    {{
      "tag": "MITHILA KE RASOI SE",
      "brand_headline": "Yummy Mithila Roasted Makhana",
      "badges": ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"],
      "voiceover_hi": "10-14 words Hindi introducing यमी मिथिला naturally",
      "subtitle_en": "Matching Hinglish subtitle"
    }},
    {{
      "comment_cta": "Short comment & share question (max 46 chars)",
      "voiceover_hi": "12-15 words Hindi telling viewer to search यमी मिथिला on Flipkart and comment",
      "subtitle_en": "Matching Hinglish subtitle"
    }}
  ]
}}"""

    if api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.85, "responseMimeType": "application/json"},
        }
        for attempt in range(3):
            try:
                resp = requests.post(url, json=payload, timeout=40)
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
                if attempt < 2:
                    time.sleep(4 * (attempt + 1))
            except Exception as e:
                print(f"[content_gen] Gemini Reel script attempt {attempt + 1}/3 failed: {e}")
                if attempt < 2:
                    time.sleep(4 * (attempt + 1))

    unused = [item for item in FALLBACK_REELS if item["headline"] not in recent_headlines]
    chosen = json.loads(json.dumps(random.choice(unused or FALLBACK_REELS)))
    chosen["music_genre"] = infer_music_genre(chosen, rules)
    hashtags = " ".join(rules["post"]["hashtags"])
    chosen["full_caption"] = f"{chosen['caption'].strip()}\n\n{hashtags}"
    return chosen
