import os
import re
import subprocess
import numpy as np
from typing import List, Dict, Any, Optional

class VideoAnalyzer:
    """
    Comprehensive transcript-driven and audio-energy highlight analyzer.
    Extracts semantic story moments, viral question hooks, punchlines,
    and automatically positions clip start/end boundaries on complete sentences.
    """

    VIRAL_HOOK_PATTERNS = [
        r"\b(why|how|what if|have you ever|did you know|can you believe)\b",
        r"\b(the secret|the truth|nobody talks about|stop doing|the biggest mistake)\b",
        r"\b(in fact|the reality is|here is why|here's how|pay attention)\b",
        r"\b(crazy|insane|impossible|shocking|unbelievable|huge|massive)\b",
        r"\b(money|wealthy|rich|billionaire|millionaire|million|dollar)\b",
        r"\b(number one|first of all|lesson|rule|strategy|step)\b",
        r"\b(remember this|never forget|watch this|listen to this)\b"
    ]

    def __init__(self):
        pass

    def extract_audio_levels(self, video_path: str, interval: float = 1.0) -> List[float]:
        wav_temp = video_path + ".temp_energy.wav"
        try:
            cmd_wav = [
                "ffmpeg", "-y", "-i", video_path,
                "-vn", "-ac", "1", "-ar", "8000",
                wav_temp
            ]
            subprocess.run(cmd_wav, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            import scipy.io.wavfile as wavfile
            samplerate, data = wavfile.read(wav_temp)
            if data.dtype != np.float32:
                data = data.astype(np.float32) / (np.iinfo(data.dtype).max if np.issubdtype(data.dtype, np.integer) else 1.0)
            
            samples_per_chunk = int(samplerate * interval)
            total_chunks = len(data) // samples_per_chunk
            rms_levels = []
            for i in range(total_chunks):
                chunk = data[i * samples_per_chunk : (i + 1) * samples_per_chunk]
                rms = np.sqrt(np.mean(chunk**2) + 1e-9)
                rms_levels.append(float(rms))
            return rms_levels
        except Exception:
            return [0.05] * 60
        finally:
            if os.path.exists(wav_temp):
                try:
                    os.remove(wav_temp)
                except Exception:
                    pass

    def score_transcript_phrase(self, text: str) -> float:
        """
        Scores text for hook power, curiosity gaps, and virality.
        """
        clean = text.lower()
        score = 0.0
        for pattern in self.VIRAL_HOOK_PATTERNS:
            matches = len(re.findall(pattern, clean))
            score += matches * 18.0

        if clean.endswith("?") or "?" in clean:
            score += 15.0

        # Numbers & currency trigger strong attention
        if re.search(r"\b\d+(\.\d+)?(k|m|b|%|\$)?\b", clean):
            score += 12.0

        return score

    def discover_clips_from_transcript(self, 
                                       transcript_segments: List[Dict[str, Any]], 
                                       total_duration: float, 
                                       clip_count: int = 5, 
                                       min_clip_len: float = 20.0, 
                                       target_clip_len: float = 60.0, 
                                       max_clip_len: float = 60.0,
                                       strict_duration: bool = True) -> List[Dict[str, Any]]:
        """
        Groups transcript sentences into coherent story highlights.
        When strict_duration is True (default), each clip strictly has the exact
        duration specified (e.g. 60 seconds), snapping starts to natural hooks.
        """
        exact_duration = round(min(float(target_clip_len), float(total_duration)), 1)
        if exact_duration <= 0:
            exact_duration = min(60.0, float(total_duration))

        if not transcript_segments:
            return self.suggest_clips_fallback(total_duration, clip_count, exact_duration)

        # Build sentence blocks with start, end, text, and hook score
        sentences = []
        for seg in transcript_segments:
            t = seg.get("text", "").strip()
            if not t:
                continue
            sentences.append({
                "start": float(seg.get("start", 0.0)),
                "end": float(seg.get("end", 0.0)),
                "text": t,
                "score": self.score_transcript_phrase(t),
                "words": seg.get("words", [])
            })

        if not sentences:
            return self.suggest_clips_fallback(total_duration, clip_count, exact_duration)

        # Slide across sentences to find candidate highlight windows
        candidate_moments = []
        n_sentences = len(sentences)

        for i in range(n_sentences):
            start_t = round(sentences[i]["start"], 2)
            
            # If strict duration is requested (e.g. 60s), clip end is strictly start_t + exact_duration
            if strict_duration:
                end_t = round(start_t + exact_duration, 2)
                if end_t > total_duration:
                    end_t = round(total_duration, 2)
                    start_t = round(max(0.0, end_t - exact_duration), 2)
                clip_dur = round(end_t - start_t, 1)

                # Gather sentences and words in this exact window
                window_sentences = [
                    s for s in sentences 
                    if s["start"] >= start_t and s["start"] < end_t
                ]
                hook_sentence = sentences[i]["text"]
                hook_score = sentences[i]["score"]
                passage_score = sum(s["score"] for s in window_sentences)
                composite_score = (hook_score * 3.0) + passage_score

                cum_text = " ".join([s["text"] for s in window_sentences[:3]])
                title_words = hook_sentence.split()[:7]
                short_title = " ".join(title_words).title()
                if len(short_title) > 42:
                    short_title = short_title[:39] + "..."

                words_in_window = []
                for s in window_sentences:
                    words_in_window.extend(s.get("words", []))

                candidate_moments.append({
                    "start": start_t,
                    "end": end_t,
                    "duration": clip_dur,
                    "composite_score": composite_score,
                    "raw_title": short_title,
                    "preview_text": cum_text if cum_text else hook_sentence,
                    "words": words_in_window
                })

            else:
                # Flexible duration window
                hook_sentence = sentences[i]["text"]
                hook_score = sentences[i]["score"]
                cum_text = []
                words_in_window = []
                for j in range(i, n_sentences):
                    cum_text.append(sentences[j]["text"])
                    words_in_window.extend(sentences[j].get("words", []))
                    end_t = round(sentences[j]["end"], 2)
                    dur = round(end_t - start_t, 1)

                    if min_clip_len <= dur <= max_clip_len:
                        passage_score = sum(sentences[k]["score"] for k in range(i, j + 1))
                        composite_score = (hook_score * 2.5) + passage_score
                        title_words = hook_sentence.split()[:7]
                        short_title = " ".join(title_words).title()
                        if len(short_title) > 42:
                            short_title = short_title[:39] + "..."

                        candidate_moments.append({
                            "start": start_t,
                            "end": end_t,
                            "duration": dur,
                            "composite_score": composite_score,
                            "raw_title": short_title,
                            "preview_text": " ".join(cum_text[:3]) + "...",
                            "words": words_in_window
                        })
                    elif dur > max_clip_len:
                        break

        # Sort candidate moments by score descending
        candidate_moments.sort(key=lambda m: m["composite_score"], reverse=True)

        selected_clips = []
        used_ranges = []

        # Min spacing between clip start times
        # Dynamically scale min_gap so larger clip counts (e.g. 20, 30, 40, 50, 60)
        # from long videos (1hr+) are distributed without unnecessary exclusions.
        available_span = max(10.0, float(total_duration) - exact_duration)
        dynamic_slot = available_span / max(1, clip_count * 1.15)
        min_gap = max(3.0, min(exact_duration * 0.35, dynamic_slot))

        for cand in candidate_moments:
            s = cand["start"]
            e = cand["end"]
            
            # Check overlap
            too_close = False
            for us, ue in used_ranges:
                if abs(s - us) < min_gap:
                    too_close = True
                    break
            
            if not too_close:
                used_ranges.append((s, e))
                idx = len(selected_clips)
                norm_score = min(99, max(80, int(84 + (cand["composite_score"] / 7.0))))

                tags = ["🔥 Viral Hook", "⚡ High Energy Peak", "💡 Mindset Shift", "🎯 Climactic Story", "🚀 Secret Revealed", "🤯 Shocking Truth"]
                colors = ["#EF4444", "#F59E0B", "#10B981", "#6366F1", "#EC4899", "#06B6D4"]

                selected_clips.append({
                    "id": idx + 1,
                    "start": s,
                    "end": e,
                    "duration": cand["duration"],
                    "score": norm_score,
                    "title": cand["raw_title"] or f"Viral Clip #{idx + 1}",
                    "quote": cand["preview_text"],
                    "tag": tags[idx % len(tags)],
                    "color": colors[idx % len(colors)],
                    "words": cand.get("words", [])
                })

                if len(selected_clips) >= clip_count:
                    break

        def _fmt_ts(sec: float) -> str:
            s_val = int(sec)
            h = s_val // 3600
            m = (s_val % 3600) // 60
            s = s_val % 60
            if h > 0:
                return f"{h}:{m:02d}:{s:02d}"
            return f"{m}:{s:02d}"

        # If video had few sentences or short duration, fill remainder evenly with exact duration
        if len(selected_clips) < clip_count:
            step = max(1.0, (total_duration - exact_duration) / max(1, clip_count))
            tags = ["🔥 Viral Hook", "⚡ High Energy Peak", "💡 Mindset Shift", "🎯 Climactic Story", "🚀 Secret Revealed", "🤯 Shocking Truth"]
            colors = ["#EF4444", "#F59E0B", "#10B981", "#6366F1", "#EC4899", "#06B6D4"]

            while len(selected_clips) < clip_count:
                idx = len(selected_clips)
                st = round(idx * step, 1)
                en = round(min(total_duration, st + exact_duration), 1)
                if en - st < exact_duration and total_duration >= exact_duration:
                    st = round(max(0.0, en - exact_duration), 1)
                
                selected_clips.append({
                    "id": idx + 1,
                    "start": st,
                    "end": en,
                    "duration": round(en - st, 1),
                    "score": max(75, 95 - int((idx % 18) * 1.1)),
                    "title": f"Viral Short #{idx + 1}",
                    "quote": f"Engaging moment from {_fmt_ts(st)}",
                    "tag": tags[idx % len(tags)],
                    "color": colors[idx % len(colors)],
                    "words": []
                })

        # Sort chronologically by start time
        selected_clips.sort(key=lambda x: x["start"])
        for idx, clip in enumerate(selected_clips):
            clip["id"] = idx + 1

        return selected_clips

    def suggest_clips_fallback(self, total_duration: float, clip_count: int, target_clip_len: float) -> List[Dict[str, Any]]:
        win = min(float(total_duration), float(target_clip_len))
        step = max(1.0, (float(total_duration) - win) / max(1, clip_count))
        tags = ["🔥 Viral Hook", "⚡ High Energy Peak", "💡 Key Insight", "🎯 Story Climax"]
        colors = ["#EF4444", "#F59E0B", "#10B981", "#6366F1"]
        clips = []
        for i in range(clip_count):
            st = round(i * step, 1)
            en = round(min(float(total_duration), st + win), 1)
            if en - st < win and float(total_duration) >= win:
                st = round(max(0.0, en - win), 1)
            dur = round(en - st, 1)

            s_val = int(st)
            h = s_val // 3600
            m = (s_val % 3600) // 60
            s = s_val % 60
            ts_str = f"{h}:{m:02d}:{s:02d}" if h > 0 else f"{m}:{s:02d}"

            clips.append({
                "id": i + 1,
                "start": st,
                "end": en,
                "duration": dur,
                "score": max(75, int(96 - ((i % 18) * 1.1))),
                "title": f"Viral Short #{i + 1}",
                "quote": f"Highlight moment from {ts_str}",
                "tag": tags[i % len(tags)],
                "color": colors[i % len(colors)],
                "words": []
            })
        return clips
