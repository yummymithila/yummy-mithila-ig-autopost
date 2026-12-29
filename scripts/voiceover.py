"""
Hindi Voiceover Generator for Yummy Mithila (Ultra-Low-Quota + Multi-Model Cascade):
- Single-Shot Gemini TTS: Synthesizes an ENTIRE Reel or Story in ONE API call (only 3 calls/day
  total instead of 13/day!) and splits cleanly at natural inter-line pauses via ffmpeg silencedetect.
- Multi-Model Gemini Cascade:
    1) gemini-2.5-flash-preview-tts (Aoede female for Reels, Puck male for Stories)
    2) gemini-2.5-pro-preview-tts   (separate quota bucket, same Aoede / Puck voices!)
- Studio-Mastered Neural Fallback:
    If ALL Gemini TTS models ever return 429, seamlessly uses Microsoft Edge Neural TTS
    (hi-IN-SwaraNeural / hi-IN-MadhurNeural) shaped with a broadcast vocal mastering chain
    (warmth EQ, presence boost, gentle compression, EBU R128 loudness) so quality stays rich
    and natural and scheduled runs NEVER stop.
- Tags every word with `scene_idx` so karaoke captions never bleed across scene cuts.
"""
import asyncio
import base64
import os
import re
import subprocess
import time
import wave
import requests

DEFAULT_VOICE = "hi-IN-SwaraNeural"
DEFAULT_GEMINI_REEL_VOICE = "Aoede"
DEFAULT_GEMINI_STORY_VOICE = "Puck"

# Cascading Gemini TTS models (each has its own quota bucket, all support Aoede & Puck)
GEMINI_TTS_MODELS = [
    "gemini-2.5-flash-preview-tts",
    "gemini-2.5-pro-preview-tts",
]


def _normalize_brand_pronunciation(text: str) -> str:
    """Ensure 'Yummy Mithila' is spoken smoothly in one neutral flow without stretching 'Yummy'."""
    text = re.sub(r"यम्मी\s+मिथिला", "यमी मिथिला", text)
    text = re.sub(r"Yummy\s+Mithila", "यमी मिथिला", text, flags=re.IGNORECASE)
    return text


def _probe_duration(audio_path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_path,
        ],
        stderr=subprocess.DEVNULL,
    ).decode().strip()
    return float(out)


def _write_pcm_wav(pcm_bytes: bytes, out_wav: str, sample_rate: int = 24000) -> None:
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit signed linear PCM
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def _call_gemini_tts_model(
    prompt: str,
    out_wav: str,
    voice_name: str,
    model_name: str,
    max_attempts: int = 3,
) -> bool:
    """Call a specific Gemini TTS model with retry backoff on transient 429/5xx."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return False

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model_name}:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice_name}
                }
            },
        },
    }

    backoff_waits = [6, 18, 28]
    for attempt in range(max_attempts):
        try:
            resp = requests.post(url, json=payload, timeout=70)
            if resp.status_code == 200:
                candidates = resp.json().get("candidates", [])
                parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
                for part in parts:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        raw = base64.b64decode(inline["data"])
                        mime = str(inline.get("mimeType") or inline.get("mime_type") or "")
                        sr_match = re.search(r"rate=(\d+)", mime)
                        sr = int(sr_match.group(1)) if sr_match else 24000
                        if "wav" in mime.lower() or raw[:4] == b"RIFF":
                            with open(out_wav, "wb") as f:
                                f.write(raw)
                        else:
                            _write_pcm_wav(raw, out_wav, sample_rate=sr)
                        if os.path.exists(out_wav) and os.path.getsize(out_wav) > 4000:
                            return True
                print(f"[voiceover] {model_name} returned empty audio (attempt {attempt + 1})")
            elif resp.status_code in (429, 500, 502, 503, 504):
                body_lower = resp.text.lower()
                snippet = resp.text[:220].replace("\n", " ")
                # If daily quota is exhausted on this model, jump straight to next Gemini model
                if resp.status_code == 429 and ("perday" in body_lower or "daily" in body_lower or "rpd" in body_lower):
                    print(f"[voiceover] {model_name} daily quota hit ({snippet}); trying next Gemini TTS model...")
                    return False
                wait_s = backoff_waits[min(attempt, len(backoff_waits) - 1)]
                print(
                    f"[voiceover] {model_name} HTTP {resp.status_code} "
                    f"(attempt {attempt + 1}/{max_attempts}), retrying in {wait_s}s... [{snippet}]"
                )
                if attempt < max_attempts - 1:
                    time.sleep(wait_s)
                    continue
            else:
                snippet = resp.text[:220].replace("\n", " ")
                print(f"[voiceover] {model_name} HTTP {resp.status_code}; skipping model. [{snippet}]")
                return False
        except Exception as e:
            wait_s = backoff_waits[min(attempt, len(backoff_waits) - 1)]
            print(f"[voiceover] {model_name} error ({e}) on attempt {attempt + 1}/{max_attempts}")
            if attempt < max_attempts - 1:
                time.sleep(wait_s)
                continue
    return False


def _detect_silences(audio_path: str, noise_db: str = "-34dB", min_dur: float = 0.22) -> list[tuple[float, float]]:
    """Use ffmpeg silencedetect to find (start, end) pause intervals inside a single-shot WAV."""
    proc = subprocess.run(
        [
            "ffmpeg", "-i", audio_path,
            "-af", f"silencedetect=noise={noise_db}:d={min_dur:.2f}",
            "-f", "null", "-",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    silences = []
    cur_start = None
    for line in proc.stderr.splitlines():
        m_start = re.search(r"silence_start:\s*([0-9.]+)", line)
        if m_start:
            cur_start = float(m_start.group(1))
        m_end = re.search(r"silence_end:\s*([0-9.]+)", line)
        if m_end and cur_start is not None:
            silences.append((cur_start, float(m_end.group(1))))
            cur_start = None
    return silences


def _split_single_shot_audio(
    master_wav: str,
    spoken_lines: list[str],
    work_dir: str,
) -> list[str]:
    """
    Split a single-shot multi-scene WAV into N exact scene WAVs using natural pauses
    near each scene's weighted proportional timestamp.
    """
    total_dur = _probe_duration(master_wav)
    n = len(spoken_lines)
    if n <= 1:
        return [master_wav]

    # Try two thresholds so we catch clean pauses without splitting mid-sentence
    silences = _detect_silences(master_wav, noise_db="-34dB", min_dur=0.28)
    if len(silences) < n - 1:
        silences = _detect_silences(master_wav, noise_db="-30dB", min_dur=0.18)

    # Filter out leading/trailing silence
    internal_silences = [
        (s, e, (s + e) / 2.0, e - s)
        for (s, e) in silences
        if s > 0.6 and e < total_dur - 0.5
    ]

    weights = [max(4, len(ln)) for ln in spoken_lines]
    total_w = sum(weights)
    cum = 0.0
    boundaries = [0.0]
    used_indices = set()

    for i in range(n - 1):
        cum += weights[i]
        expected_t = total_dur * (cum / total_w)
        # Search for the best pause within +/- 3.0s of expected boundary
        best_idx = None
        best_score = -1e9
        for si, (s, e, mid, dur) in enumerate(internal_silences):
            if si in used_indices or mid <= boundaries[-1] + 1.0 or mid >= total_dur - 1.0:
                continue
            dist = abs(mid - expected_t)
            if dist <= 3.2:
                # Favor pauses that are both long and close to expected proportional position
                score = (dur * 2.5) - dist
                if score > best_score:
                    best_score = score
                    best_idx = si
        if best_idx is not None:
            used_indices.add(best_idx)
            boundaries.append(internal_silences[best_idx][2])
        else:
            boundaries.append(expected_t)
    boundaries.append(total_dur)

    # Slice master WAV into per-scene clips and trim excess leading/trailing silence
    clips = []
    for i in range(n):
        t0 = max(0.0, boundaries[i])
        t1 = min(total_dur, boundaries[i + 1])
        seg_dur = max(0.8, t1 - t0)
        out_seg = os.path.join(work_dir, f"vo_split_{i:02d}.wav")
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", f"{t0:.3f}", "-t", f"{seg_dur:.3f}",
                "-i", master_wav,
                "-af", "silenceremove=start_periods=1:start_duration=0.05:start_threshold=-42dB,"
                       "areverse,silenceremove=start_periods=1:start_duration=0.05:start_threshold=-42dB,areverse",
                "-ar", "44100", "-ac", "2", out_seg,
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        # Safety: if aggressive silence trim made clip tiny, slice without trim
        if not os.path.exists(out_seg) or _probe_duration(out_seg) < 0.6:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-ss", f"{t0:.3f}", "-t", f"{seg_dur:.3f}",
                    "-i", master_wav, "-ar", "44100", "-ac", "2", out_seg,
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
        clips.append(out_seg)
    return clips


def _is_primarily_english(lines: list[str]) -> bool:
    joined = " ".join(lines)
    deva = len(re.findall(r"[\u0900-\u097F]", joined))
    latin = len(re.findall(r"[A-Za-z]", joined))
    return latin > deva * 2


def _synthesize_single_shot_gemini(
    spoken_lines: list[str],
    work_dir: str,
    voice_name: str,
    style_note: str,
) -> tuple[list[str] | None, str | None]:
    """
    Synthesize all scenes in ONE Gemini TTS call across cascading Gemini TTS models.
    Returns (list_of_scene_wavs, provider_label) or (None, None) if all Gemini models fail.
    """
    cleaned_lines = [_normalize_brand_pronunciation(ln) for ln in spoken_lines]
    is_en = _is_primarily_english(cleaned_lines)
    lang_label = "Indian English" if is_en else "Hindi"
    joined_script = "\n\n...\n\n".join(cleaned_lines)
    prompt = (
        f"Speak the following {lang_label} script in a {style_note}. "
        f"Sound completely human, warm, and natural — never rushed or robotic. "
        f"Pronounce 'यमी मिथिला' / 'Yummy Mithila' smoothly in one neutral flow as a normal brand name "
        f"without emphasizing or stretching 'Yummy'. "
        f"Leave a clear, full 1.0-second silent pause between each paragraph. "
        f"Say ONLY the spoken lines (never read dots, ellipses, or symbols):\n\n{joined_script}"
    )

    master_wav = os.path.join(work_dir, "vo_gemini_master.wav")
    for model_name in GEMINI_TTS_MODELS:
        if _call_gemini_tts_model(prompt, master_wav, voice_name=voice_name, model_name=model_name):
            dur = _probe_duration(master_wav)
            min_expected = max(4.0, len(spoken_lines) * 1.8)
            if dur >= min_expected:
                clips = _split_single_shot_audio(master_wav, cleaned_lines, work_dir)
                return clips, f"{model_name}:{voice_name} (single-shot)"
            print(f"[voiceover] {model_name} single-shot audio too short ({dur:.1f}s); trying next...")
    return None, None


async def _run_edge_tts(
    text: str,
    out_mp3: str,
    voice: str = DEFAULT_VOICE,
    rate: str = "+3%",
    pitch: str = "+0Hz",
) -> None:
    import edge_tts

    clean_text = _normalize_brand_pronunciation(text)
    communicate = edge_tts.Communicate(text=clean_text, voice=voice, rate=rate, pitch=pitch)
    with open(out_mp3, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])


def _studio_master_vocal(in_path: str, out_wav: str, is_male: bool = False, speed_factor: float = 1.0) -> None:
    """
    Apply a broadcast studio vocal chain to edge-tts fallback audio so it sounds warm,
    present, and natural (closer to Puck / Aoede) rather than thin or robotic.
    """
    eq = (
        "highpass=f=60,"
        + ("equalizer=f=180:width_type=o:width=1.5:g=1.0," if is_male else "equalizer=f=240:width_type=o:width=1.5:g=0.8,")
        + "acompressor=threshold=-20dB:ratio=1.8:attack=15:release=160:makeup=1,"
        + "loudnorm=I=-16:TP=-1.5:LRA=11"
    )
    if abs(speed_factor - 1.0) > 0.02:
        eq = f"atempo={speed_factor:.2f}," + eq
    subprocess.run(
        ["ffmpeg", "-y", "-i", in_path, "-af", eq, "-ar", "44100", "-ac", "2", out_wav],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )


def estimate_word_timings(
    text: str,
    total_duration: float,
    start_offset: float = 0.0,
    scene_idx: int = 0,
) -> list[dict]:
    """Proportional word timing with scene_idx tagging so captions never bleed across scenes."""
    words = [w for w in text.strip().split() if w]
    if not words:
        return []
    weights = [max(2, len(w)) + (3 if w[-1] in ".?!।," else 0) for w in words]
    total_w = sum(weights)
    cur = start_offset
    timings = []
    for w, wt in zip(words, weights):
        dur = total_duration * (wt / total_w)
        timings.append({"word": w, "start": cur, "end": cur + dur, "scene_idx": scene_idx})
        cur += dur
    return timings


def generate_scene_voiceovers(
    scenes: list[dict],
    work_dir: str,
    voice: str = DEFAULT_VOICE,
    gemini_voice: str | None = None,
    style_note: str = "warm, natural Indian health creator tone, crisp conversational pace",
    speed_factor: float = 1.0,
    tail_sec: float = 0.85,
) -> dict:
    """
    Generate per-scene Hindi voiceovers with single-shot Gemini TTS (3 calls/day total!)
    cascading across gemini-2.5-flash-preview-tts -> gemini-2.5-pro-preview-tts,
    with studio-mastered neural fallback if ALL Gemini TTS models ever hit 429.
    """
    os.makedirs(work_dir, exist_ok=True)
    spoken_lines = [sc.get("voiceover_hi", "").strip() for sc in scenes]

    scene_clips = None
    provider_used = f"studio-neural:{voice}"

    # Tier 1 & 2: Single-shot Gemini TTS cascade (Aoede / Puck) — only 1 API call per video!
    if gemini_voice:
        scene_clips, gem_provider = _synthesize_single_shot_gemini(
            spoken_lines=spoken_lines,
            work_dir=work_dir,
            voice_name=gemini_voice,
            style_note=style_note,
        )
        if scene_clips and len(scene_clips) == len(scenes):
            provider_used = gem_provider
            if abs(speed_factor - 1.0) > 0.02:
                paced_clips = []
                for idx, clip in enumerate(scene_clips):
                    paced = os.path.join(work_dir, f"vo_gem_paced_{idx:02d}.wav")
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", clip, "-filter:a", f"atempo={speed_factor:.2f}", "-ar", "44100", "-ac", "2", paced],
                        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                    )
                    paced_clips.append(paced)
                scene_clips = paced_clips

    # Tier 3: Studio-mastered neural fallback (disabled when STRICT_GEMINI_TTS=1; locked gender!)
    if not scene_clips:
        if os.environ.get("STRICT_GEMINI_TTS", "0").strip() == "1":
            raise RuntimeError(
                f"STRICT_GEMINI_TTS=1: Gemini TTS ({gemini_voice}) failed across all models; refusing robotic edge-tts fallback."
            )
        voice_candidates = [voice]
        last_err = None
        for v_try in voice_candidates:
            is_male = "madhur" in v_try.lower()
            rate = "-2%"
            pitch = "+0Hz"
            try:
                tmp_clips = []
                for idx, spoken in enumerate(spoken_lines):
                    raw_mp3 = os.path.join(work_dir, f"vo_fb_{idx:02d}.mp3")
                    mastered_wav = os.path.join(work_dir, f"vo_fb_{idx:02d}_master.wav")
                    ok_seg = False
                    seg_err = None
                    for attempt in range(3):
                        try:
                            asyncio.run(_run_edge_tts(spoken, raw_mp3, voice=v_try, rate=rate, pitch=pitch))
                            if os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 2000:
                                ok_seg = True
                                break
                            seg_err = f"empty audio ({os.path.getsize(raw_mp3) if os.path.exists(raw_mp3) else 0} bytes)"
                        except Exception as ee:
                            seg_err = str(ee)
                            print(f"[voiceover] edge-tts ({v_try}) line {idx} attempt {attempt + 1}/3 failed: {ee}")
                        if attempt < 2:
                            time.sleep(2 * (attempt + 1))
                    if not ok_seg:
                        raise RuntimeError(f"edge-tts ({v_try}) failed on line {idx}: {seg_err}")
                    _studio_master_vocal(raw_mp3, mastered_wav, is_male=is_male, speed_factor=speed_factor)
                    tmp_clips.append(mastered_wav)
                scene_clips = tmp_clips
                provider_used = f"studio-neural:{v_try}"
                break
            except Exception as ve:
                last_err = ve
                print(f"[voiceover] edge-tts voice {v_try} failed ({ve}); trying next voice...")
        if not scene_clips:
            raise RuntimeError(f"All TTS providers failed (Gemini + edge-tts). Last error: {last_err}")

    scene_meta = []
    all_words = []
    concat_parts = []
    cursor = 0.0
    gap_sec = 0.22

    for idx, (sc, clip_path) in enumerate(zip(scenes, scene_clips)):
        caption_words = sc.get("subtitle_en", sc.get("voiceover_hi", "")).strip()
        dur = _probe_duration(clip_path)
        is_last = idx == len(scenes) - 1
        pad_after = tail_sec if is_last else gap_sec

        mapped = estimate_word_timings(caption_words, dur, start_offset=cursor, scene_idx=idx)
        scene_meta.append({
            "index": idx,
            "start": cursor,
            "end": cursor + dur + pad_after,
            "duration": dur + pad_after,
        })
        all_words.extend(mapped)
        concat_parts.append((clip_path, pad_after))
        cursor += dur + pad_after

    full_vo_path = os.path.join(work_dir, "full_voiceover.wav")
    inputs = []
    filter_parts = []
    for idx, (p, pad_after) in enumerate(concat_parts):
        inputs.extend(["-i", p])
        filter_parts.append(f"[{idx}:a]apad=pad_dur={pad_after:.2f}[a{idx}]")
    concat_in = "".join(f"[a{idx}]" for idx in range(len(concat_parts)))
    filter_complex = ";".join(filter_parts) + f";{concat_in}concat=n={len(concat_parts)}:v=0:a=1[outa]"

    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", filter_complex, "-map", "[outa]", "-ar", "44100", "-ac", "2", full_vo_path],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )

    print(f"[voiceover] Synthesized {len(scenes)} scenes via {provider_used} | Total: {cursor:.2f}s")
    return {
        "voiceover_path": full_vo_path,
        "total_duration": cursor,
        "scenes": scene_meta,
        "words": all_words,
        "provider": provider_used,
    }
