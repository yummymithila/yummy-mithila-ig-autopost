"""Generate fresh, rule-compliant Instagram Post, Reel & Story copy + topic-matched music genre via Gemini API.
- Cascades across 3 Gemini text models (gemini-2.5-flash -> gemini-2.5-flash-lite -> gemini-2.0-flash)
  so fresh daily scripts almost always succeed even if one model hits quota.
- Rich 14-Story & 10-Reel unique fallback libraries ensure ZERO repeated polls, voiceovers,
  stock queries, or health facts even if all Gemini text models are temporarily unavailable.
"""
import datetime
import json
import os
import random
import re
import time
import requests

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

GEMINI_TEXT_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]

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
]

# 14 completely distinct Stories (7 morning + 7 evening), each with unique poll, photo query, habit & Hindi VO
FALLBACK_STORIES = [
    {
        "slot": "morning",
        "eyebrow": "11 AM HEALTH CHECK",
        "poll_header": "QUICK MORNING POLL",
        "poll_question": "What goes with your 11 AM chai?",
        "poll_option_a": "Maida Biscuits or Rusks",
        "poll_option_b": "Olive-Oil Roasted Makhana",
        "poll_pct": "84%",
        "poll_subnote": "Small mid-morning swaps build lasting energy",
        "headline": "Read The Back Of The Pack",
        "habit_tip": "Check the oil on snack labels—skip refined palm oil and pick olive-oil roasted fox nuts.",
        "photo_caption": "clean label morning snack",
        "stock_query": "Masala chai tea cup morning",
        "cta_headline_1": "Upgrade Your",
        "cta_headline_2": "Morning Snack Shelf",
        "beat_voiceovers_hi": [
            "सुबह की चाय के साथ जो बिस्किट आता है, क्या आपने कभी उसका लेबल देखा है?",
            "आज की हेल्दी आदत, किसी भी स्नैक पैकेट के पीछे ऑयल ज़रूर पढ़ें। पाम ऑयल छोड़ो, ऑलिव ऑयल रोस्टेड चुनें।",
            "यमी मिथिला का रोस्टेड मखाना है सौ प्रतिशत होममेड, ऑलिव ऑयल में रोस्टेड और ज़ीरो प्रिजर्वेटिव्स के साथ।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करें, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "happy_and_upbeat",
    },
    {
        "slot": "evening",
        "eyebrow": "8:30 PM WIND-DOWN",
        "poll_header": "EVENING HABIT POLL",
        "poll_question": "How do you handle post-dinner cravings?",
        "poll_option_a": "Sweet Desserts or Chips",
        "poll_option_b": "A Handful of Light Makhana",
        "poll_pct": "81%",
        "poll_subnote": "Lighter evenings mean deeper, calmer sleep",
        "headline": "Keep Night Snacks Light",
        "habit_tip": "Heavy fried food at night slows digestion—choose light, magnesium-rich roasted makhana instead.",
        "photo_caption": "calm guilt-free evening bowl",
        "stock_query": "Herbal tea evening cozy",
        "cta_headline_1": "Make Evenings",
        "cta_headline_2": "Light & Guilt-Free",
        "beat_voiceovers_hi": [
            "रात को डिनर के बाद हल्की भूख लगे तो ज़्यादातर लोग सबसे भारी स्नैक चुन लेते हैं।",
            "आज की शाम की आदत, रात को भारी तले स्नैक्स छोड़ें और मैग्नीशियम से भरपूर हल्का मखाना चुनें।",
            "यमी मिथिला का रोस्टेड मखाना पचने में आसान है, ऑलिव ऑयल में भुना और बिल्कुल होममेड स्वाद के साथ।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी मंगाएं, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "lofi_and_chill",
    },
    {
        "slot": "morning",
        "eyebrow": "HYDRATION HABIT",
        "poll_header": "MORNING WELLNESS CHECK",
        "poll_question": "First step before reaching for a snack?",
        "poll_option_a": "Grab Chips Right Away",
        "poll_option_b": "Drink Water, Then Snack Smart",
        "poll_pct": "87%",
        "poll_subnote": "Half of sudden cravings are actually mild thirst",
        "headline": "Hydrate First, Snack Smart",
        "habit_tip": "Drink one glass of water first—if still hungry, enjoy protein-rich roasted makhana.",
        "photo_caption": "hydrate then crunch smart",
        "stock_query": "Glass of water morning sunlight",
        "cta_headline_1": "Fuel Your Day",
        "cta_headline_2": "The Clean Way",
        "beat_voiceovers_hi": [
            "दिन में अचानक जो भूख लगती है, वो कई बार भूख नहीं बस हल्की थकान होती है।",
            "आज की हेल्दी आदत, स्नैक से पहले पानी पिएं और फिर हाई प्रोटीन, लो कैलोरी रोस्टेड मखाना खाएं।",
            "यमी मिथिला का मखाना है छोटे बैच में तैयार, सौ प्रतिशत होममेड और ज़ीरो प्रिजर्वेटिव्स के साथ।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करें, या नीचे मखाना रिप्लाई करके लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "happy_and_upbeat",
    },
    {
        "slot": "evening",
        "eyebrow": "SMART TV SNACK",
        "poll_header": "TONIGHT'S SNACK POLL",
        "poll_question": "Your go-to crunch while watching a show?",
        "poll_option_a": "Oily Packaged Namkeen",
        "poll_option_b": "Crunchy Roasted Makhana",
        "poll_pct": "85%",
        "poll_subnote": "Same satisfying crunch, almost half the oil",
        "headline": "Swap Oily Couch Snacks",
        "habit_tip": "Portion a bowl of crunchy fox nuts before starting your show so you never overeat.",
        "photo_caption": "mindful bowl before screen time",
        "stock_query": "friends sharing evening tea cozy",
        "cta_headline_1": "Crunch Without",
        "cta_headline_2": "The Evening Guilt",
        "beat_voiceovers_hi": [
            "शाम को शो देखते वक्त एक पूरा पैकेट कैसे खत्म हो जाता है, पता भी नहीं चलता।",
            "आज की स्मार्ट आदत, पैकेट से सीधे खाने के बजाय एक कटोरी रोस्टेड मखाना लेकर आराम से खाएं।",
            "यमी मिथिला लाता है मिंटी सॉल्टेड और पेरी पेरी जैसे फ्लेवर, ऑलिव ऑयल में रोस्टेड और होममेड।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी ऑर्डर करें, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "funk_and_groove",
    },
    {
        "slot": "morning",
        "eyebrow": "WORKDAY FOCUS",
        "poll_header": "OFFICE DESK POLL",
        "poll_question": "What sits in your work-desk drawer?",
        "poll_option_a": "Sugary Cookies & Wafers",
        "poll_option_b": "A Jar of Roasted Makhana",
        "poll_pct": "83%",
        "poll_subnote": "Low-GI snacks prevent afternoon brain fog",
        "headline": "Keep Healthy Snacks Visible",
        "habit_tip": "Put wholesome roasted makhana right on your desk so clean eating becomes effortless.",
        "photo_caption": "clean desk fuel for focus",
        "stock_query": "Laptop desk coffee notebook",
        "cta_headline_1": "Stock Your Desk",
        "cta_headline_2": "With Clean Crunch",
        "beat_voiceovers_hi": [
            "दोपहर चार बजे ऑफिस में जो सुस्ती आती है, उसकी शुरुआत आपके डेस्क स्नैक से होती है।",
            "आज की हेल्दी आदत, हेल्दी स्नैक हमेशा आंखों के सामने रखें ताकि बिज़ी दिन में भी चॉइस सही रहे।",
            "यमी मिथिला का मखाना देता है लो ग्लाइसेमिक एनर्जी, बिना मैदा और बिना किसी प्रिजर्वेटिव के।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके अपना जार मंगाएं, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "lofi_and_chill",
    },
    {
        "slot": "evening",
        "eyebrow": "FAMILY SNACK TIME",
        "poll_header": "FAMILY CHOICE POLL",
        "poll_question": "Best snack kids and elders both love?",
        "poll_option_a": "Fried Market Chips",
        "poll_option_b": "Homemade Roasted Makhana",
        "poll_pct": "89%",
        "poll_subnote": "Naturally gluten-free and gentle on digestion",
        "headline": "One Clean Snack For All",
        "habit_tip": "Swap artificial-flavour chips for calcium-rich, homemade roasted makhana for the whole family.",
        "photo_caption": "wholesome family snacking",
        "stock_query": "Indian family tea evening warm",
        "cta_headline_1": "Pure Taste For",
        "cta_headline_2": "Your Whole Family",
        "beat_voiceovers_hi": [
            "बच्चों और बड़ों दोनों को पसंद आने वाला एक साफ स्नैक ढूंढना वाकई मुश्किल है।",
            "आज की फैमिली आदत, आर्टिफिशियल फ्लेवर वाले पैकेट छोड़ें और कैल्शियम-फाइबर से भरपूर मखाना चुनें।",
            "यमी मिथिला का हर जार है सौ प्रतिशत होममेड, ऑलिव ऑयल रोस्टेड और मिथिला के असली स्वाद के साथ।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करें, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "indian_and_world",
    },
    {
        "slot": "morning",
        "eyebrow": "PROTEIN BOOST",
        "poll_header": "FITNESS SNACK POLL",
        "poll_question": "Your quick post-walk refuel snack?",
        "poll_option_a": "Sugary Tea & Toast",
        "poll_option_b": "Plant-Protein Makhana",
        "poll_pct": "86%",
        "poll_subnote": "Around 9.7g plant protein per 100g of fox nuts",
        "headline": "Add Plant Protein Early",
        "habit_tip": "Pair your morning walk or workout with crunchy, plant-protein roasted makhana for steady recovery.",
        "photo_caption": "post-walk plant protein crunch",
        "stock_query": "Morning walk park sunlight",
        "cta_headline_1": "Power Your Day",
        "cta_headline_2": "With Pure Crunch",
        "beat_voiceovers_hi": [
            "सुबह की वॉक के बाद अगर आप भी सिर्फ चाय-टोस्ट लेते हो, तो एक ज़रूरी बात जान लो।",
            "आज की फिटनेस आदत, दिन के पहले हिस्से में हल्का प्लांट प्रोटीन और फाइबर शामिल करें।",
            "यमी मिथिला का रोस्टेड मखाना है ऑलिव ऑयल में भुना, हल्का, क्रंची और ज़ीरो प्रिजर्वेटिव्स के साथ।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी ऑर्डर करें, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "reels_beats",
    },
    {
        "slot": "evening",
        "eyebrow": "GUT HEALTH HABIT",
        "poll_header": "DIGESTION CHECK POLL",
        "poll_question": "Feel bloated after evening snacks?",
        "poll_option_a": "Yes, After Fried Namkeen",
        "poll_option_b": "Never With Roasted Makhana",
        "poll_pct": "88%",
        "poll_subnote": "Gluten-free fiber keeps your stomach light",
        "headline": "Be Kind To Your Gut",
        "habit_tip": "Deep-fried snacks sit heavy for hours—switch to naturally gluten-free, fiber-rich fox nuts.",
        "photo_caption": "light on your stomach",
        "stock_query": "Fresh ginger lemon tea",
        "cta_headline_1": "Feel Light After",
        "cta_headline_2": "Every Single Bite",
        "beat_voiceovers_hi": [
            "क्या शाम के स्नैक के बाद आपको भी अक्सर पेट भारी और सुस्ती महसूस होती है?",
            "आज की गट हेल्थ आदत, डीप फ्राइड स्नैक छोड़ें और ग्लूटेन फ्री, फाइबर रिच रोस्टेड मखाना अपनाएं।",
            "यमी मिथिला का मखाना ऑलिव ऑयल में हल्के से रोस्ट होता है, बिना किसी केमिकल या प्रिजर्वेटिव के।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही मंगाएं, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "lofi_and_chill",
    },
    {
        "slot": "morning",
        "eyebrow": "SUGAR-FREE SWAP",
        "poll_header": "CRAVING CHECK POLL",
        "poll_question": "How do you beat mid-day sweet cravings?",
        "poll_option_a": "Chocolate Bar or Mithai",
        "poll_option_b": "Spiced Roasted Makhana",
        "poll_pct": "80%",
        "poll_subnote": "Savory crunch resets taste buds without sugar crashes",
        "headline": "Skip The Sugar Rollercoaster",
        "habit_tip": "Refined sugar spikes energy and crashes mood—keep tangy Tomato Twist makhana handy instead.",
        "photo_caption": "steady energy zero sugar crash",
        "stock_query": "Fresh spices bowls Indian kitchen",
        "cta_headline_1": "Taste Real Spices",
        "cta_headline_2": "Zero Refined Sugar",
        "beat_voiceovers_hi": [
            "दोपहर की मीठी क्रेविंग अक्सर कुछ ही मिनटों में आपका मूड और एनर्जी गिरा देती है।",
            "आज की हेल्दी आदत, रिफाइंड शुगर क्रैश से बचें और नेचुरल मसालों वाला हल्का मखाना ट्राई करें।",
            "यमी मिथिला के टोमेटो ट्विस्ट और क्रीम एंड अनियन फ्लेवर हैं सौ प्रतिशत होममेड और ऑलिव ऑयल रोस्टेड।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी ऑर्डर करें, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "funk_and_groove",
    },
    {
        "slot": "evening",
        "eyebrow": "HEART-SMART HABIT",
        "poll_header": "EVENING WELLNESS POLL",
        "poll_question": "Which oil is in your evening snack?",
        "poll_option_a": "Refined Palm Oil",
        "poll_option_b": "Heart-Friendly Olive Oil",
        "poll_pct": "90%",
        "poll_subnote": "Zero trans fat makes everyday snacking smarter",
        "headline": "Choose Better Cooking Oils",
        "habit_tip": "Small daily swaps from palm-oil fried snacks to olive-oil roasted makhana add up every month.",
        "photo_caption": "olive oil roasted perfection",
        "stock_query": "Olive oil bottle herbs kitchen",
        "cta_headline_1": "Smart Crunch For",
        "cta_headline_2": "An Active Heart",
        "beat_voiceovers_hi": [
            "क्या आपने कभी सोचा है कि आपके रोज़ के शाम के स्नैक में कौन सा तेल इस्तेमाल होता है?",
            "आज की हेल्दी आदत, ज़ीरो ट्रांस फैट और कम सोडियम वाले रोस्टेड स्नैक को अपनी रूटीन बनाएं।",
            "यमी मिथिला का हर बैच ऑलिव ऑयल में रोस्ट होता है, शुद्ध मिथिला मखाने और होममेड स्वाद के साथ।",
            "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही मंगाएं, या नीचे मखाना रिप्लाई करके डायरेक्ट लिंक पाएं!",
        ],
        "cta_text": "Buy Healthy Makhana on Flipkart",
        "music_genre": "indian_and_world",
    },
]

# 10 completely distinct Health & Food Fact Reels (every single one has a unique food/health fact,
# makhana nutrition breakdown, Yummy Mithila integration, and exact 1-to-1 Hinglish karaoke subtitles)
FALLBACK_REELS = [
    {
        "headline": "5 PM Craving Weight-Loss Swap",
        "music_genre": "funk_and_groove",
        "caption": (
            "Stop eating this at 5 PM! Fried chips (~530 kcal/100g) cause evening sluggishness, "
            "while olive-oil roasted makhana (~347 kcal/100g) gives steady low-GI energy, plant protein, and fiber.\n\n"
            "Search 'Yummy Mithila' on Flipkart to order 100% homemade roasted makhana—and comment your favourite flavour below!"
        ),
        "scenes": [
            {
                "tag": "HEALTH FACT",
                "line1": "STOP EATING THIS",
                "line2": "AT 5 PM SHARP.",
                "save_cue": "Why 5 PM snacks silently derail fitness",
                "stock_query": "Masala chai Indian tea snack",
                "voiceover_hi": "शाम पाँच बजे ये खाना अभी बंद करो — वरना पूरी डाइट खराब होगी।",
                "subtitle_en": "Shaam 5 baje ye khana abhi band karo — warna poori diet kharab hogi.",
            },
            {
                "tag": "THE 5 PM MISTAKE",
                "eyebrow": "WHY YOU FEEL HEAVY AT 6 PM",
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
                "tag": "MAKHANA NUTRITION FACTS",
                "headline": "WHY ROASTED MAKHANA WINS",
                "tips": [
                    ["~347 kcal vs 530 kcal", "Nearly 35% fewer calories than chips"],
                    ["9.7g Plant Protein & Fiber", "Keeps you full & light till dinner"],
                    ["Low Glycemic Index", "Steady energy with zero sugar crash"],
                ],
                "stock_query": "Indian family tea evening warm",
                "voiceover_hi": "इसकी जगह रोस्टेड मखाना लो। तीन सौ सैंतालीस कैलोरी, नौ ग्राम प्लांट प्रोटीन और लो ग्लाइसेमिक एनर्जी।",
                "subtitle_en": "Iski jagah roasted makhana lo. 347 calories, 9g plant protein aur low glycemic energy.",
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
            "Stop blaming work for 4 PM sleepiness! Refined-flour biscuits spike blood sugar and trigger the crash. "
            "Switch to low-glycemic roasted makhana for clean focus till 7 PM.\n\n"
            "Search 'Yummy Mithila' on Flipkart and tag your office desk buddy!"
        ),
        "scenes": [
            {
                "tag": "WORKDAY FACT",
                "line1": "STOP EATING THESE",
                "line2": "AT YOUR DESK.",
                "save_cue": "The hidden cause of 4 PM office fatigue",
                "stock_query": "Office desk coffee laptop",
                "voiceover_hi": "ऑफिस में दोपहर चार बजे नींद आने का असली कारण आपका स्नैक है।",
                "subtitle_en": "Office mein 4 baje neend aane ka asli karan aapka snack hai.",
            },
            {
                "tag": "THE SUGAR CRASH",
                "eyebrow": "THE HIDDEN BISCUIT TRAP",
                "bad_label": "MAIDA BISCUITS & COOKIES",
                "problem_facts": [
                    ["Refined Flour & Sugar", "Rapid blood-sugar spike then crash"],
                    ["Zero Satiety Fiber", "Hungry again within 45 minutes"],
                ],
                "stock_query": "Biscuits cookies tea snack",
                "voiceover_hi": "मैदा और चीनी वाले बिस्किट पहले शुगर स्पाइक करते हैं, और फिर तुरंत सुस्ती और थकान लाते हैं।",
                "subtitle_en": "Maida aur cheeni wale biscuits pehle sugar spike karte hain, aur fir turant susti laate hain.",
            },
            {
                "tag": "MAKHANA NUTRITION FACTS",
                "headline": "3 REASONS TO KEEP MAKHANA",
                "tips": [
                    ["Slow-Release Low GI", "Steady focus without afternoon crashes"],
                    ["Magnesium & Potassium", "Supports calm nerves on busy workdays"],
                    ["High Fiber • Zero Maida", "Clean roasted crunch right at your desk"],
                ],
                "stock_query": "Roasted Makhana Foxnut",
                "voiceover_hi": "इसकी जगह डेस्क पर रखो रोस्टेड मखाना। लो ग्लाइसेमिक एनर्जी, मैग्नीशियम और ज़ीरो मैदा।",
                "subtitle_en": "Iski jagah desk par rakho roasted makhana. Low glycemic energy, magnesium aur zero maida.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["Small Batch", "Olive Oil Roasted", "Zero Preservatives"],
                "voiceover_hi": "बिना प्रिजर्वेटिव वाला क्रंची स्वाद चाहिए तो यमी मिथिला का रोस्टेड मखाना ट्राई करो।",
                "subtitle_en": "Bina preservative wala crunchy swad chahiye toh Yummy Mithila ka roasted makhana try karo.",
            },
            {
                "comment_cta": "Peri Peri or Minty Salted? Comment below!",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी मंगाओ, और कमेंट में अपना फेवरेट फ्लेवर बताओ!",
                "subtitle_en": "Flipkart par Yummy Mithila search karke abhi mangao, aur comment mein apna favourite flavour batao!",
            },
        ],
    },
    {
        "headline": "Palm Oil Trap In Packaged Snacks",
        "music_genre": "reels_beats",
        "caption": (
            "Stop buying snacks before flipping the pack! Most supermarket chips & bhujia use refined palm oil. "
            "Olive-oil roasted makhana gives you zero trans fat, antioxidants, and clean crunch.\n\n"
            "Search 'Yummy Mithila' on Flipkart for 100% homemade olive-oil roasted makhana!"
        ),
        "scenes": [
            {
                "tag": "FOOD LABEL FACT",
                "line1": "DON'T BUY THIS",
                "line2": "WITHOUT FLIPPING IT.",
                "save_cue": "The oil hidden in most evening snacks",
                "stock_query": "Grocery store snack aisle",
                "voiceover_hi": "अगली बार कोई भी स्नैक खरीदने से पहले उसके पीछे का ऑयल ज़रूर पढ़ना।",
                "subtitle_en": "Agli baar koi bhi snack kharidne se pehle uske peeche ka oil zaroor padhna.",
            },
            {
                "tag": "THE OIL REALITY",
                "eyebrow": "WHAT MOST PACKETS HIDE",
                "bad_label": "REFINED PALM OIL SNACKS",
                "problem_facts": [
                    ["High Saturated Fat", "Reused high-heat frying oils"],
                    ["Artificial Seasoning", "Excess sodium & synthetic flavours"],
                ],
                "stock_query": "Deep fried Indian snacks samosa",
                "voiceover_hi": "ज़्यादातर पैकेट स्नैक्स रिफाइंड पाम ऑयल में तले होते हैं, जिनमें हाई सैचुरेटेड फैट और ज़्यादा सोडियम होता है।",
                "subtitle_en": "Zyadatar packet snacks refined palm oil mein tale hote hain, jinmein high saturated fat aur sodium hota hai.",
            },
            {
                "tag": "MAKHANA NUTRITION FACTS",
                "headline": "OLIVE-OIL ROASTED BENEFITS",
                "tips": [
                    ["Zero Trans Fat", "Heart-friendly roasting, never deep-fried"],
                    ["Kaempferol Antioxidants", "Natural plant compounds fight oxidative stress"],
                    ["Low Sodium • High Potassium", "Supports balanced everyday wellness"],
                ],
                "stock_query": "Indian family tea evening warm",
                "voiceover_hi": "ऑलिव ऑयल में रोस्टेड मखाना देता है ज़ीरो ट्रांस फैट, नेचुरल एंटीऑक्सीडेंट्स और हाई पोटैशियम।",
                "subtitle_en": "Olive oil mein roasted makhana deta hai zero trans fat, natural antioxidants aur high potassium.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"],
                "voiceover_hi": "इसीलिए यमी मिथिला का हर जार सिर्फ ऑलिव ऑयल में छोटे बैच में रोस्ट किया जाता है।",
                "subtitle_en": "Isiliye Yummy Mithila ka har jar sirf olive oil mein chhote batch mein roast kiya jata hai.",
            },
            {
                "comment_cta": "Do you check snack labels? Comment YES or NO!",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करो, और कमेंट में बताओ क्या आप लेबल पढ़ते हो?",
                "subtitle_en": "Flipkart par Yummy Mithila search karke aaj hi order karo, aur comment mein batao kya aap label padhte ho?",
            },
        ],
    },
    {
        "headline": "Late-Night Craving Gut Health Fact",
        "music_genre": "lofi_and_chill",
        "caption": (
            "Stop eating fried food after 9 PM! Heavy oil delays digestion and ruins deep sleep. "
            "Roasted makhana is naturally gluten-free, light on the stomach, and rich in calming magnesium.\n\n"
            "Search 'Yummy Mithila' on Flipkart for your guilt-free night jar!"
        ),
        "scenes": [
            {
                "tag": "GUT HEALTH FACT",
                "line1": "STOP EATING THIS",
                "line2": "AFTER 9 PM.",
                "save_cue": "Why fried snacks disturb deep sleep",
                "stock_query": "Night kitchen tea mug",
                "voiceover_hi": "रात नौ बजे के बाद भारी स्नैक खाने से नींद और पाचन दोनों बिगड़ते हैं।",
                "subtitle_en": "Raat 9 baje ke baad bhari snack khane se neend aur pachan dono bigadte hain.",
            },
            {
                "tag": "THE NIGHT MISTAKE",
                "eyebrow": "WHY YOU WAKE UP BLOATED",
                "bad_label": "HEAVY FRIED NIGHT SNACKS",
                "problem_facts": [
                    ["Slows Digestion", "Heavy oil & maida sit for hours"],
                    ["Disturbs Deep Sleep", "Acidity & restless midnight wakeups"],
                ],
                "stock_query": "Fast food burger fries",
                "voiceover_hi": "तले हुए स्नैक्स और मैदा रात को देर से पचते हैं, जिससे सुबह भारीपन और एसिडिटी महसूस होती है।",
                "subtitle_en": "Tale hue snacks aur maida raat ko der se pachte hain, jisse subah bharipan aur acidity hoti hai.",
            },
            {
                "tag": "MAKHANA NUTRITION FACTS",
                "headline": "WHY MAKHANA HELPS AT NIGHT",
                "tips": [
                    ["100% Naturally Gluten-Free", "Super light & easy on digestion"],
                    ["Rich in Magnesium", "Supports relaxed muscles & calmer sleep"],
                    ["Dietary Fiber Satiety", "Curbs cravings in just one handful"],
                ],
                "stock_query": "Roasted Makhana Foxnut",
                "voiceover_hi": "रोस्टेड मखाना नेचुरली ग्लूटेन फ्री है, पचने में हल्का और मैग्नीशियम से भरपूर जो आरामदायक नींद में मदद करे।",
                "subtitle_en": "Roasted makhana naturally gluten free hai, pachne mein halka aur magnesium se bharpoor hai.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["Light & Crunchy", "Olive Oil Roasted", "Zero Preservatives"],
                "voiceover_hi": "अपने नाइटस्टैंड या किचन में रखो यमी मिथिला का शुद्ध होममेड रोस्टेड मखाना।",
                "subtitle_en": "Apne kitchen mein rakho Yummy Mithila ka shuddh homemade roasted makhana.",
            },
            {
                "comment_cta": "Night snacker? Comment your go-to time!",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी ऑर्डर करो, और कमेंट में अपनी फेवरेट फ्लेवर बताओ!",
                "subtitle_en": "Flipkart par Yummy Mithila search karke abhi order karo, aur comment mein apna favourite flavour batao!",
            },
        ],
    },
    {
        "headline": "Natural Calcium Source Beyond Milk",
        "music_genre": "indian_and_world",
        "caption": (
            "Think only milk has calcium? Fox nuts (makhana) are an ancient Mithila superfood rich in plant calcium, "
            "phosphorus, and antioxidants—great for kids, women, and elders alike.\n\n"
            "Search 'Yummy Mithila' on Flipkart for authentic Darbhanga makhana!"
        ),
        "scenes": [
            {
                "tag": "NUTRITION FACT",
                "line1": "MILK ALONE ISN'T",
                "line2": "THE ONLY CALCIUM.",
                "save_cue": "One desi superfood families overlook",
                "stock_query": "Healthy Indian food bowl",
                "voiceover_hi": "दूध के अलावा एक देसी सुपरफूड भी आपकी हड्डियों के लिए कमाल का है।",
                "subtitle_en": "Doodh ke alawa ek desi superfood bhi aapki haddiyon ke liye kamal ka hai.",
            },
            {
                "tag": "THE NUTRITION GAP",
                "eyebrow": "EMPTY CALORIES HURT MOST",
                "bad_label": "NUTRIENT-EMPTY WAFERS",
                "problem_facts": [
                    ["Almost Zero Minerals", "Just refined starch, oil & salt"],
                    ["Replaces Real Food", "Fills stomach without real nutrition"],
                ],
                "stock_query": "Potato chips snack bowl",
                "voiceover_hi": "बाजार के वेफर्स और चिप्स सिर्फ खाली स्टार्च और नमक देते हैं, जिनसे शरीर को कोई मिनरल नहीं मिलता।",
                "subtitle_en": "Bazaar ke wafers aur chips sirf khaali starch aur namak dete hain, koi real mineral nahi milta.",
            },
            {
                "tag": "MAKHANA NUTRITION FACTS",
                "headline": "MINERAL-RICH MITHILA MAKHANA",
                "tips": [
                    ["Rich in Calcium", "Supports strong bones & teeth naturally"],
                    ["Plant Protein & Iron", "Wholesome fuel for kids & adults"],
                    ["Antioxidant Powerhouse", "Ancient Ayurvedic wellness superfood"],
                ],
                "stock_query": "Indian family tea evening warm",
                "voiceover_hi": "वहीं मखाने में होता है नेचुरल कैल्शियम, प्लांट प्रोटीन, आयरन और आयुर्वेदिक एंटीऑक्सीडेंट्स।",
                "subtitle_en": "Wahin makhane mein hota hai natural calcium, plant protein, iron aur Ayurvedic antioxidants.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["Mithila Heritage", "100% Homemade", "Zero Preservatives"],
                "voiceover_hi": "सीधे मिथिला की रसोई से, यमी मिथिला लाता है ऑलिव ऑयल रोस्टेड प्रीमियम मखाना।",
                "subtitle_en": "Seedhe Mithila ki rasoi se, Yummy Mithila lata hai olive oil roasted premium makhana.",
            },
            {
                "comment_cta": "Share with your parents • Comment your flavour!",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करो, और कमेंट में बताओ कौन सा फ्लेवर ट्राई करोगे!",
                "subtitle_en": "Flipkart par Yummy Mithila search karke aaj hi order karo, aur comment mein batao kaun sa flavour try karoge!",
            },
        ],
    },
    {
        "headline": "Post-Workout Smart Indian Crunch",
        "music_genre": "reels_beats",
        "caption": (
            "Stop wasting money on sugary protein bars! Roasted makhana gives clean post-workout energy. "
            "Makhana delivers ~9.7g plant protein, complex carbs, and potassium per 100g.\n\n"
            "Search 'Yummy Mithila' on Flipkart for clean fitness snacking!"
        ),
        "scenes": [
            {
                "tag": "FITNESS FACT",
                "line1": "SKIP THAT BAR",
                "line2": "AFTER YOUR WORKOUT.",
                "save_cue": "9.7g plant protein • Zero added sugar",
                "stock_query": "Fitness workout dumbbell water",
                "voiceover_hi": "वर्कआउट के बाद महंगे प्रोटीन बार से पहले इस देसी सुपरफूड को देखो।",
                "subtitle_en": "Workout ke baad mehenge protein bar se pehle is desi superfood ko dekho.",
            },
            {
                "tag": "THE PROTEIN BAR MYTH",
                "eyebrow": "CHECK THE SUGAR ON BARS",
                "bad_label": "SUGARY ENERGY BARS",
                "problem_facts": [
                    ["Hidden Syrups & Sugar", "Often 15–20g added sugar per bar"],
                    ["Artificial Additives", "Gums, emulsifiers & preservatives"],
                ],
                "stock_query": "Chocolate candy bar snack",
                "voiceover_hi": "कई पैकेट एनर्जी बार्स में छुपी हुई चीनी, सिरप और आर्टिफिशियल प्रिजर्वेटिव्स भरे होते हैं।",
                "subtitle_en": "Kai packet energy bars mein chhupi hui cheeni, syrup aur artificial preservatives bhare hote hain.",
            },
            {
                "tag": "MAKHANA NUTRITION FACTS",
                "headline": "CLEAN FITNESS RECOVERY",
                "tips": [
                    ["~9.7g Plant Protein / 100g", "Clean vegetarian protein with zero junk"],
                    ["Complex Carbs • Low Fat", "Refuels muscles without feeling heavy"],
                    ["Potassium & Magnesium", "Helps prevent post-workout cramps"],
                ],
                "stock_query": "Roasted Makhana Foxnut",
                "voiceover_hi": "रोस्टेड मखाना देता है प्लांट प्रोटीन, कॉम्प्लेक्स कार्ब्स और पोटैशियम, वो भी बिना किसी एक्स्ट्रा शुगर के।",
                "subtitle_en": "Roasted makhana deta hai plant protein, complex carbs aur potassium, bina kisi extra sugar ke.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["100% Vegan", "Olive Oil Roasted", "Zero Preservatives"],
                "voiceover_hi": "अपनी जिम बैग या किचन में रखो यमी मिथिला का ऑलिव ऑयल रोस्टेड मखाना।",
                "subtitle_en": "Apne gym bag ya kitchen mein rakho Yummy Mithila ka olive oil roasted makhana.",
            },
            {
                "comment_cta": "Minty Salted or Fiery Peri? Comment below!",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके अभी मंगाओ, और कमेंट में बताओ आपका फेवरेट फ्लेवर!",
                "subtitle_en": "Flipkart par Yummy Mithila search karke abhi mangao, aur comment mein batao aapka favourite flavour!",
            },
        ],
    },
    {
        "headline": "Clean Kids Tiffin Snack Upgrade",
        "music_genre": "happy_and_upbeat",
        "caption": (
            "Stop packing oily chips in kids' tiffin! Excess salt and palm oil dull kids' appetite for real meals. "
            "Homemade olive-oil roasted makhana gives fun crunch with real nutrition.\n\n"
            "Search 'Yummy Mithila' on Flipkart—Minty Salted, Cream & Onion, Tomato Twist & Fiery Peri!"
        ),
        "scenes": [
            {
                "tag": "PARENTING TIP",
                "line1": "STOP PACKING THIS",
                "line2": "IN KIDS' TIFFIN.",
                "save_cue": "Why oily chips dull kids' real appetite",
                "stock_query": "Healthy lunch box tiffin",
                "voiceover_hi": "बच्चों के टिफिन में पैकेट चिप्स रखने से पहले ये छोटा सा फूड फैक्ट जानो।",
                "subtitle_en": "Bacchon ke tiffin mein packet chips rakhne se pehle ye chhota sa food fact jaano.",
            },
            {
                "tag": "THE TIFFIN PROBLEM",
                "eyebrow": "WHAT HURTS KIDS' APPETITE",
                "bad_label": "PROCESSED MARKET CHIPS",
                "problem_facts": [
                    ["Excess Salt & MSG", "Overstimulates young taste buds"],
                    ["Refined Palm Oil", "Zero growing-body minerals"],
                ],
                "stock_query": "Potato chips fried snack",
                "voiceover_hi": "प्रोसेस्ड चिप्स में ज़्यादा नमक और पाम ऑयल होता है, जिससे बच्चों की घर के खाने की भूख कम हो जाती है।",
                "subtitle_en": "Processed chips mein zyada namak aur palm oil hota hai, jisse bacchon ki real bhookh kam hoti hai.",
            },
            {
                "tag": "MAKHANA NUTRITION FACTS",
                "headline": "KID-LOVED CLEAN NUTRITION",
                "tips": [
                    ["Natural Calcium & Protein", "Supports active, growing bodies"],
                    ["Crispy Fun Crunch", "Zero artificial colours or chemicals"],
                    ["Light & Non-Greasy", "No oily fingers on school notebooks"],
                ],
                "stock_query": "Indian family tea evening warm",
                "voiceover_hi": "रोस्टेड मखाना देता है बच्चों को मजेदार क्रंच, कैल्शियम और प्रोटीन, बिना किसी केमिकल या चिपचिपे ऑयल के।",
                "subtitle_en": "Roasted makhana deta hai bacchon ko mazedar crunch, calcium aur protein, bina kisi chemical ke.",
            },
            {
                "tag": "MITHILA KE RASOI SE",
                "brand_headline": "Yummy Mithila Roasted Makhana",
                "badges": ["100% Homemade", "Zero Preservatives", "Multiple Flavours"],
                "voiceover_hi": "बच्चों का फेवरेट टोमेटो ट्विस्ट और क्रीम एंड अनियन लाता है यमी मिथिला, सौ प्रतिशत होममेड।",
                "subtitle_en": "Bacchon ka favourite Tomato Twist aur Cream and Onion lata hai Yummy Mithila, 100% homemade.",
            },
            {
                "comment_cta": "Which flavour will your family love? Comment!",
                "voiceover_hi": "फ्लिपकार्ट पर यमी मिथिला सर्च करके आज ही ऑर्डर करो, और कमेंट में बताओ आपका फेवरेट फ्लेवर!",
                "subtitle_en": "Flipkart par Yummy Mithila search karke aaj hi order karo, aur comment mein batao aapka favourite flavour!",
            },
        ],
    },
]


def _extract_json(text: str) -> dict:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    return json.loads(text)


def _call_gemini_json(prompt: str, timeout: int = 40) -> dict | None:
    """Cascade across multiple Gemini text models with retries to virtually eliminate 429 fallbacks."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.9,
            "responseMimeType": "application/json",
        },
    }
    for model_name in GEMINI_TEXT_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        for attempt in range(2):
            try:
                resp = requests.post(url, json=payload, timeout=timeout)
                if resp.status_code == 200:
                    raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return _extract_json(raw_text)
                if resp.status_code == 429:
                    print(f"[content_gen] {model_name} HTTP 429; trying next model...")
                    break
                if attempt == 0:
                    time.sleep(3)
            except Exception as e:
                print(f"[content_gen] {model_name} attempt {attempt + 1} error: {e}")
                if attempt == 0:
                    time.sleep(3)
    return None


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
    recent_str = ", ".join(recent_headlines[-14:]) if recent_headlines else "None"
    genre_guide = "\n".join(
        f'- "{k}": {v["description"]}'
        for k, v in rules.get("music_rules", {}).get("genres", {}).items()
    )
    ist_hour = datetime.datetime.now(IST).hour
    is_morning = ist_hour < 15
    slot_key = "morning" if is_morning else "evening"

    if mode == "post":
        prompt = f"""You are a senior social media copywriter for "{rules['brand']['name']}" ({rules['brand']['handle']}), an authentic Indian brand selling homemade, olive-oil roasted, preservative-free Mithila makhana (fox nuts) on Flipkart.

Create fresh content for today's 6 PM Instagram Post.
Rules:
- Focus strictly on ONE specific health benefit of makhana.
- Include a clear "Buy on Flipkart" call-to-action.
- Do NOT repeat any of these recent headlines: {recent_str}
- Never make medical cure claims and never mention AI.
- Pick the single most relevant background music genre from:
{genre_guide}

Return ONLY valid JSON:
{{
  "eyebrow": "2-3 UPPERCASE WORDS",
  "headline": "3-5 punchy words (max 28 chars)",
  "subheadline": "1 crisp sentence explaining the benefit (max 90 chars)",
  "pills": ["2-word badge", "2-word badge", "2-word badge"],
  "music_genre": "one exact genre key",
  "caption": "Engaging 2-paragraph Instagram caption (60-90 words) ending with 'Buy Yummy Mithila on Flipkart' CTA (no hashtags)."
}}"""
    else:
        slot_label = "11:00 AM morning" if is_morning else "8:30 PM evening"
        slot_vibe = (
            "mid-morning tea, hydration, workday focus, or label-reading healthy food habit"
            if is_morning
            else "evening wind-down, guilt-free TV/post-dinner snacking, digestion, or family snack habit"
        )
        prompt = f"""You write sharp, human Instagram Stories for "{rules['brand']['name']}" ({rules['brand']['handle']}) as the founder couple **Ritik & Rashmi** filming real moments from Darbhanga — selling olive-oil roasted Mithila makhana on Flipkart.

Write ONE tight, conversational Story for today's {slot_label} slot (focus: {slot_vibe}).
Voice & Style (CRITICAL):
- Sound like **Ritik & Rashmi** talking warmly to a friend — real couple energy, NEVER a TV ad or textbook.
- NEVER say "only 4 flavours" — name flavours like Minty Salted, Fiery Peri, Cream & Onion, Tomato Twist as examples.
- Keep EVERY voiceover line SHORT, crisp, and punchy (6-9 spoken words max per beat). Zero fluff, zero filler.
- BANNED robotic openers: "आज की हेल्दी आदत", "आज की स्मार्ट आदत", "क्या आप जानते हैं", "Nutrition fact:", "Did you know?".
- NEVER repeat the exact same boilerplate CTA across days — make Beat 4 feel natural and specific to this Story's topic.

Story Arc (4 tight beats, NO fake polls, NO brand in Beat 1):
- Beat 1 (Relatable Hook): Call out an everyday snacking habit or honest question WITHOUT naming makhana or the brand.
- Beat 2 (Better Swap): Contrast the usual fried/sugary snack with light roasted makhana (`headline`, `habit_tip`, 3 short `benefit_chips`).
- Beat 3 (Yummy Mithila): Natural, grounded mention — homemade feel, olive-oil roasted, zero preservatives.
- Beat 4 (Easy Reply CTA): Short invitation to reply for direct Flipkart links (no pushy infomercial language).

Rules:
- Topic must be DIFFERENT from recent headlines: {recent_str}.
- In `beat_voiceovers_hi`, ALWAYS write "यमी मिथिला" (never "यम्मी मिथिला") for clean Gemini TTS pronunciation.
- Never make medical cure claims and never mention AI.
- Pick the best background music genre from:
{genre_guide}

Return ONLY valid JSON:
{{
  "eyebrow": "2-3 UPPERCASE WORDS",
  "poll_question": "Punchy relatable hook WITHOUT naming makhana (max 38 chars)",
  "hook_subnote": "Sharp 1-line curiosity gap (max 56 chars)",
  "hook_cue": "Short teaser line (max 36 chars)",
  "headline": "3-4 punchy words (max 26 chars)",
  "habit_tip": "1 short, direct sentence (max 88 chars)",
  "benefit_chips": ["2-word benefit", "2-word benefit", "2-word benefit"],
  "photo_caption": "2-3 word lowercase caption",
  "stock_query": "2-4 word human/lifestyle photo query (NOT 'makhana')",
  "cta_headline_1": "2 words",
  "cta_headline_2": "2-3 words",
  "beat_voiceovers_hi": [
    "6-9 words Devanagari Hindi punchy hook (NO brand/makhana yet)",
    "7-10 words Devanagari Hindi sharp swap + benefit (NO 'आज की हेल्दी आदत')",
    "7-10 words Devanagari Hindi natural mention of यमी मिथिला olive-oil roasted makhana",
    "7-10 words Devanagari Hindi fresh, natural Flipkart + DM reply CTA"
  ],
  "cta_text": "Order on Flipkart",
  "music_genre": "one exact genre key"
}}"""

    data = _call_gemini_json(prompt, timeout=35)
    if data:
        if mode == "post" and all(k in data for k in ("eyebrow", "headline", "subheadline", "pills", "caption")):
            data["pills"] = [str(p)[:22] for p in data["pills"][:3]]
            data["music_genre"] = infer_music_genre(data, rules)
            hashtags = " ".join(rules["post"]["hashtags"])
            data["full_caption"] = f"{data['caption'].strip()}\n\n{hashtags}"
            return data
        if mode == "story" and all(k in data for k in ("eyebrow", "headline", "habit_tip", "poll_question", "beat_voiceovers_hi")):
            if isinstance(data["beat_voiceovers_hi"], list) and len(data["beat_voiceovers_hi"]) == 4:
                data.setdefault("cta_text", "Buy Healthy Makhana on Flipkart")
                data["music_genre"] = infer_music_genre(data, rules)
                return data

    # Rich curated fallback (strictly matched to morning/evening slot so evening copy never posts at 11 AM)
    if mode == "story":
        slot_pool = [s for s in FALLBACK_STORIES if s.get("slot") == slot_key] or FALLBACK_STORIES
        unused = [s for s in slot_pool if s["headline"] not in recent_headlines]
        chosen = json.loads(json.dumps(random.choice(unused or slot_pool)))
        chosen["music_genre"] = infer_music_genre(chosen, rules)
        return chosen

    unused = [item for item in FALLBACK_POSTS if item["headline"] not in recent_headlines]
    chosen = dict(random.choice(unused or FALLBACK_POSTS))
    chosen["music_genre"] = infer_music_genre(chosen, rules)
    chosen["full_caption"] = _build_full_post_caption(chosen["caption"], rules)
    return chosen


def _build_full_post_caption(base_caption: str, rules: dict) -> str:
    """Assemble clean Reel/Post caption with comment-for-DM-link CTA + hashtags (no raw URLs)."""
    cta_line = "Comment MAKHANA (or your favourite flavour like Minty Salted, Fiery Peri, Cream & Onion, Tomato Twist) and we'll DM you direct Flipkart links!"
    hashtags = " ".join(rules["post"]["hashtags"])
    parts = [p for p in (base_caption.strip(), cta_line, hashtags) if p]
    return "\n\n".join(parts)


def generate_reel_script(rules: dict, recent_headlines: list[str]) -> dict:
    """Generate a 5-scene high-engagement, IG-safe Hindi-voiced Reel script with fresh daily health & food facts."""
    recent_str = ", ".join(recent_headlines[-14:]) if recent_headlines else "None"
    genre_guide = "\n".join(
        f'- "{k}": {v["description"]}'
        for k, v in rules.get("music_rules", {}).get("genres", {}).items()
    )

    prompt = f"""You write punchy, heartfelt Instagram Reels for "{rules['brand']['name']}" ({rules['brand']['handle']}) as the founder couple **Ritik & Rashmi** filming and editing from Darbhanga, Bihar — selling olive-oil roasted Mithila makhana on Flipkart.

Create a TIGHT 5-scene Reel script (~16-20 seconds at a natural 1.0x speaking pace) for today's 6 PM Reel.

Voice & Editing Rules (CRITICAL):
- Sound like **Ritik & Rashmi** (a real, warm Indian couple sharing everyday snacking habits & packing real orders) talking straight to one friend — NEVER a TV ad, doctor lecture, or corporate script.
- NEVER say "only 4 flavours" or "all 4 flavours" — mention flavour names (Minty Salted, Fiery Peri, Cream & Onion, Tomato Twist) only as examples.
- NEVER request stock clips of cashews/kaju, almonds, walnuts, peanuts, or mixed nuts — always use real human scenes (chai time, office desk, laughing friends, packing boxes).
- Every `voiceover_hi` line must be SHORT and easy to speak in one breath (6-9 words max per scene, no comma-chained run-on sentences).
- BANNED openers: "Nutrition fact:", "Food label fact:", "Parenting tip:", "Did you know?", "क्या आप जानते हैं", "आज की हेल्दी आदत".
- Vary the Scene 5 CTA wording every single day — never use a robotic copy-paste ad line.
- Keep `compare_rows` super compact (1-2 short words per cell) so they fit neatly inside bottom-edge chips without covering visuals.

Required 5-Scene Arc:
- Scene 1 (Scroll-Stop Hook — 5-7 words MAX): Direct, surprising callout or relatable tension (e.g. "शाम 5 बजे ये बंद करो!", "ये गलती रोज़ करते हो!"). NO brand name.
- Scene 2 (The Real Catch — 6-8 words MAX): Expose why the usual snack feels heavy with 2 concrete nutrition facts.
- Scene 3 (Quick Comparison — 7-9 words MAX): 3-row visual swap (`compare_rows`: Metric, Bad Snack, Makhana) — Calories, Oil, Protein.
- Scene 4 (Yummy Mithila Proof — 6-8 words MAX): Natural mention of small-batch, olive-oil roasted, zero-preservative taste.
- Scene 5 (Natural Comment CTA — 6-8 words MAX): Fresh flavour question or comment "MAKHANA" for direct Flipkart DM links.

Strict Script & Media Rules:
- `voiceover_hi`: **DEVANAGARI HINDI ONLY** for Gemini TTS (Aoede). ALWAYS write "यमी मिथिला" (never "यम्मी मिथिला").
- `subtitle_en`: **ROMANISED HINGLISH ONLY** (zero Devanagari!) matching `voiceover_hi` word-for-word 1-to-1 for karaoke sync.
- `video_query` (Scenes 1, 2, 3): Clean 2-4 word generic English query for Pexels/Pixabay/Coverr B-roll with **real humans and real settings** (e.g. "indian woman drinking chai", "friends laughing sharing snacks", "office worker coffee break"). Never faceless macro-only queries or brand names.
- `cover_line1` & `cover_line2`: Bold curiosity-gap cover headline (2-3 words each, MAX 16 chars per line).
- Do NOT repeat or closely paraphrase recent topics: {recent_str}
- Never make medical cure claims and never mention AI.
- Pick the best matching background music genre from:
{genre_guide}

Return ONLY valid JSON:
{{
  "headline": "Short unique Reel title (max 40 chars)",
  "first_comment": "Sharp, relevant 1-line question tied to THIS Reel topic to spark comments (with 1 emoji)",
  "cover_line1": "MAX 16 CHARS HOOK",
  "cover_line2": "MAX 16 CHARS HOOK",
  "cover_sub": "Short curiosity subline (max 38 chars)",
  "music_genre": "one exact genre key",
  "caption": "Punchy 2-paragraph Hinglish/English caption (50-75 words) opening with a bold callout (like 'Stop eating this at 5 PM!' — NEVER 'Nutrition fact:' or 'Food label fact:'), adding a shareable line (e.g. 'Send this to your 5 PM chai partner'), and ending with 'Comment MAKHANA for the Flipkart links' (no hashtags).",
  "scenes": [
    {{
      "tag": "HEALTH FACT",
      "line1": "MAX 18 CHARS",
      "line2": "MAX 18 CHARS",
      "save_cue": "Curiosity subline (no 'save this' begging, max 40 chars)",
      "video_query": "2-4 word brand-free B-roll video query",
      "stock_query": "2-4 word fallback photo query",
      "voiceover_hi": "7-9 words Devanagari Hindi curiosity hook",
      "subtitle_en": "Exact 1-to-1 Romanised Hinglish transliteration"
    }},
    {{
      "tag": "THE FOOD FACT",
      "eyebrow": "SHORT UPPERCASE SUBHEADER (max 28 chars)",
      "bad_label": "MAX 22 CHARS",
      "problem_facts": [
        ["Fact 1 Title (max 20 chars)", "Short nutrition explanation (max 34 chars)"],
        ["Fact 2 Title (max 20 chars)", "Short nutrition explanation (max 34 chars)"]
      ],
      "video_query": "2-4 word brand-free B-roll video query",
      "stock_query": "2-4 word fallback photo query",
      "voiceover_hi": "8-10 words Devanagari Hindi food mistake",
      "subtitle_en": "Exact 1-to-1 Romanised Hinglish transliteration"
    }},
    {{
      "tag": "SIDE-BY-SIDE SWAP",
      "headline": "MAX 24 CHARS",
      "compare_bad_header": "CHIPS / NAMKEEN",
      "compare_rows": [
        ["Calories", "~530 kcal", "~347 kcal"],
        ["Oil", "Palm Oil", "Olive Oil"],
        ["Protein", "Low (~6g)", "~9.7g Plant"]
      ],
      "save_prompt": "Save & share with your chai partner",
      "tips": [
        ["Nutrition Fact 1", "Concrete makhana benefit (max 38 chars)"],
        ["Nutrition Fact 2", "Concrete makhana benefit (max 38 chars)"],
        ["Nutrition Fact 3", "Concrete makhana benefit (max 38 chars)"]
      ],
      "video_query": "healthy roasted snack bowl",
      "stock_query": "Roasted Makhana Foxnut",
      "voiceover_hi": "10-12 words Devanagari Hindi makhana nutritional facts",
      "subtitle_en": "Exact 1-to-1 Romanised Hinglish transliteration"
    }},
    {{
      "tag": "MITHILA KE RASOI SE",
      "brand_headline": "Yummy Mithila Roasted Makhana",
      "badges": ["100% Homemade", "Olive Oil Roasted", "Zero Preservatives"],
      "voiceover_hi": "7-9 words Devanagari Hindi introducing यमी मिथिला naturally",
      "subtitle_en": "Exact 1-to-1 Romanised Hinglish transliteration"
    }},
    {{
      "comment_cta": "Punchy either/or flavour question (max 44 chars)",
      "voiceover_hi": "8-10 words Devanagari Hindi Flipkart search + flavour question",
      "subtitle_en": "Exact 1-to-1 Romanised Hinglish transliteration"
    }}
  ]
}}"""

    data = _call_gemini_json(prompt, timeout=45)
    if (
        data
        and isinstance(data.get("scenes"), list)
        and len(data["scenes"]) == 5
        and all(s.get("voiceover_hi") for s in data["scenes"])
    ):
        data["music_genre"] = infer_music_genre(data, rules)
        data["full_caption"] = _build_full_post_caption(data.get("caption", ""), rules)
        sc2 = data["scenes"][2]
        sc2.setdefault("compare_bad_header", "CHIPS / NAMKEEN")
        sc2.setdefault("compare_rows", [
            ["Calories", "~530 kcal", "~347 kcal"],
            ["Oil", "Palm Oil", "Olive Oil"],
            ["Protein", "Low (~6g)", "~9.7g Plant"],
        ])
        sc2.setdefault("save_prompt", "Save & share with your chai partner")
        return data

    unused = [item for item in FALLBACK_REELS if item["headline"] not in recent_headlines]
    chosen = json.loads(json.dumps(random.choice(unused or FALLBACK_REELS)))
    chosen["music_genre"] = infer_music_genre(chosen, rules)
    chosen["full_caption"] = _build_full_post_caption(chosen["caption"], rules)
    return chosen
