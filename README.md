# Yummy Mithila — Automated Instagram System (@yummymithila)

Automated daily Instagram **Stories (11:00 AM IST)** and **Posts (6:00 PM IST)** powered by GitHub Actions, Gemini API, and Meta's Instagram Graph API — **no Cloudinary required** and **zero watermarks**.

## Daily Schedule
- **11:00 AM IST** — Animated Story (`1080×1920` MP4): Healthy food habits + *Buy healthy food makhana from Yummy Mithila — Buy on Flipkart*.
- **6:00 PM IST** — Animated Feed Post/Reel (`1080×1920` MP4 shared to feed): Benefits of makhana + *Buy on Flipkart* using your real packaging photos (`assets/packaging/`), guaranteed **no image repeats within 7 days**.

## 3-Minute GitHub Setup
1. Create a **Public** GitHub repository (required so Meta's servers can fetch the rendered image/video from GitHub without needing Cloudinary — your API keys stay 100% private in GitHub Secrets).
2. Push this folder to your new repository.
3. In your GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add these **3 secrets**:
   - `IG_ACCESS_TOKEN` — your never-expiring Meta Page Access Token
   - `IG_ACCOUNT_ID` — your Instagram Business Account ID
   - `GEMINI_API_KEY` — your Google AI Studio Gemini API Key
4. Go to **Settings → Actions → General → Workflow permissions**, select **Read and write permissions**, and click **Save**.
5. Go to the **Actions** tab, pick **Daily Instagram Post (6:00 PM IST)** or **Daily Instagram Story (11:00 AM IST)**, and click **Run workflow** to test immediately!

## Customizing Rules Anytime
- Edit `config/rules.json` to change copy rules, hashtags, or switch `post_format` between `"REEL"` (animated) and `"IMAGE"` (static `1080×1350`).
- Drop new product photos into `assets/packaging/` anytime—the bot picks them up automatically.
