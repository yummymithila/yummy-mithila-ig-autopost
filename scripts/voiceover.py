"""Hindi female voiceover generator (Microsoft Edge Neural TTS: hi-IN-SwaraNeural) with word-level timestamps."""
import asyncio
import json
import os
import subprocess

DEFAULT_VOICE = "hi-IN-SwaraNeural"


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


async def _run_edge_tts(text: str, out_mp3: str, voice: str = DEFAULT_VOICE, rate: str = "+4%") -> list[dict]:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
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


def estimate_word_timings(text: str, total_duration: float, start_offset: float = 0.0) -> list[dict]:
    """Proportional word timing fallback when external audio lacks boundary metadata."""
    words = [w for w in text.strip().split() if w]
    if not words:
        return []
    weights = [max(2, len(w)) + (3 if w[-1] in ".?!।," else 0) for w in words]
    total_w = sum(weights)
    cur = start_offset
    timings = []
    for w, wt in zip(words, weights):
        dur = total_duration * (wt / total_w)
        timings.append({"word": w, "start": cur, "end": cur + dur})
        cur += dur
    return timings


def generate_scene_voiceovers(
    scenes: list[dict],
    work_dir: str,
    voice: str = DEFAULT_VOICE,
) -> dict:
    """
    Generate per-scene Hindi voiceovers using hi-IN-SwaraNeural, concatenate into one track,
    and return exact scene start/end windows + word-level karaoke timings.
    """
    os.makedirs(work_dir, exist_ok=True)
    scene_meta = []
    all_words = []
    concat_parts = []
    cursor = 0.0
    gap_sec = 0.25

    for idx, sc in enumerate(scenes):
        spoken = sc.get("voiceover_hi", "").strip()
        caption_words = sc.get("subtitle_en", spoken).strip()
        mp3_path = os.path.join(work_dir, f"vo_scene_{idx:02d}.mp3")

        timings = asyncio.run(_run_edge_tts(spoken, mp3_path, voice=voice))
        dur = _probe_duration(mp3_path)

        # Map exact word timings to display subtitles (clean Hinglish/English or Hindi)
        if timings and caption_words == spoken:
            mapped = [
                {"word": w["word"], "start": cursor + w["start"], "end": cursor + w["end"]}
                for w in timings
            ]
        else:
            mapped = estimate_word_timings(caption_words, dur, start_offset=cursor)

        scene_meta.append({
            "index": idx,
            "start": cursor,
            "end": cursor + dur + gap_sec,
            "duration": dur + gap_sec,
        })
        all_words.extend(mapped)
        concat_parts.append(mp3_path)
        cursor += dur + gap_sec

    # Concatenate scene audio files with crisp 0.25s silence between scenes
    full_vo_path = os.path.join(work_dir, "full_voiceover.wav")
    inputs = []
    filter_parts = []
    for idx, p in enumerate(concat_parts):
        inputs.extend(["-i", p])
        filter_parts.append(f"[{idx}:a]apad=pad_dur={gap_sec}[a{idx}]")
    concat_in = "".join(f"[a{idx}]" for idx in range(len(concat_parts)))
    filter_complex = ";".join(filter_parts) + f";{concat_in}concat=n={len(concat_parts)}:v=0:a=1[outa]"

    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", filter_complex, "-map", "[outa]", "-ar", "44100", "-ac", "2", full_vo_path],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )

    return {
        "voiceover_path": full_vo_path,
        "total_duration": cursor + 0.4,
        "scenes": scene_meta,
        "words": all_words,
    }
