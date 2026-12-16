"""
Hindi Voiceover Generator for Yummy Mithila:
- Primary: Gemini 2.5 Flash Preview TTS (Aoede female for Reels, Orus male for Stories)
- Automatic Fallback: Microsoft Edge Neural TTS (hi-IN-SwaraNeural / hi-IN-MadhurNeural)
  if Gemini TTS hits daily quota or errors, guaranteeing zero missed scheduled posts.
- Tags every word with `scene_idx` so karaoke captions never bleed across scene cuts.
"""
import asyncio
import base64
import os
import re
import subprocess
import wave
import requests

DEFAULT_VOICE = "hi-IN-SwaraNeural"
DEFAULT_GEMINI_REEL_VOICE = "Aoede"
DEFAULT_GEMINI_STORY_VOICE = "Orus"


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


def _run_gemini_tts(text: str, out_wav: str, voice_name: str, style_note: str) -> bool:
    """Synthesize natural Hindi speech via Gemini 2.5 Flash Preview TTS. Returns True on success."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return False

    clean_text = _normalize_brand_pronunciation(text)
    prompt = (
        f"Speak the following Hindi line in a {style_note}. "
        f"Pronounce 'यमी मिथिला' smoothly in one neutral flow as a normal brand name "
        f"without emphasizing or stretching 'यमी'. Say ONLY the Hindi line:\n{clean_text}"
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash-preview-tts:generateContent?key={api_key}"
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
    try:
        resp = requests.post(url, json=payload, timeout=45)
        if resp.status_code != 200:
            print(f"[voiceover] Gemini TTS HTTP {resp.status_code}, falling back to edge-tts")
            return False
        candidates = resp.json().get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                raw = base64.b64decode(inline["data"])
                mime = str(inline.get("mimeType") or inline.get("mime_type") or "")
                # Parse sample rate if present (e.g., audio/L16;codec=pcm;rate=24000)
                sr_match = re.search(r"rate=(\d+)", mime)
                sr = int(sr_match.group(1)) if sr_match else 24000
                if "wav" in mime.lower() or raw[:4] == b"RIFF":
                    with open(out_wav, "wb") as f:
                        f.write(raw)
                else:
                    _write_pcm_wav(raw, out_wav, sample_rate=sr)
                return os.path.exists(out_wav) and os.path.getsize(out_wav) > 2000
    except Exception as e:
        print(f"[voiceover] Gemini TTS error ({e}), falling back to edge-tts")
    return False


async def _run_edge_tts(text: str, out_mp3: str, voice: str = DEFAULT_VOICE, rate: str = "+4%") -> list[dict]:
    import edge_tts

    clean_text = _normalize_brand_pronunciation(text)
    communicate = edge_tts.Communicate(text=clean_text, voice=voice, rate=rate)
    word_timings = []
    with open(out_mp3, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_sec = chunk["offset"] / 10_000_000.0
                dur_sec = chunk["duration"] / 10_000_000.0
                word_timings.append({
                    "word": chunk["text"],
                    "start": start_sec,
                    "end": start_sec + max(0.08, dur_sec),
                })
    return word_timings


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
    Generate per-scene Hindi voiceovers (Gemini TTS primary -> edge-tts automatic fallback),
    concatenate into one WAV track with clean gaps + ending tail, and return scene windows &
    scene-tagged word timings.
    """
    os.makedirs(work_dir, exist_ok=True)
    scene_meta = []
    all_words = []
    concat_parts = []
    cursor = 0.0
    gap_sec = 0.22
    provider_used = "edge-tts"

    for idx, sc in enumerate(scenes):
        spoken = sc.get("voiceover_hi", "").strip()
        caption_words = sc.get("subtitle_en", spoken).strip()
        raw_audio = os.path.join(work_dir, f"vo_scene_{idx:02d}.wav")

        ok = False
        if gemini_voice:
            ok = _run_gemini_tts(spoken, raw_audio, voice_name=gemini_voice, style_note=style_note)
            if ok:
                provider_used = f"gemini-tts:{gemini_voice}"

        if not ok:
            raw_audio = os.path.join(work_dir, f"vo_scene_{idx:02d}.mp3")
            asyncio.run(_run_edge_tts(spoken, raw_audio, voice=voice))

        # Optional gentle pacing adjustment (e.g., 1.14x for crisp 20s Stories)
        if abs(speed_factor - 1.0) > 0.02:
            paced = os.path.join(work_dir, f"vo_scene_{idx:02d}_paced.wav")
            subprocess.run(
                ["ffmpeg", "-y", "-i", raw_audio, "-filter:a", f"atempo={speed_factor:.2f}", "-ar", "44100", "-ac", "2", paced],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
            raw_audio = paced

        dur = _probe_duration(raw_audio)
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
        concat_parts.append((raw_audio, pad_after))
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
