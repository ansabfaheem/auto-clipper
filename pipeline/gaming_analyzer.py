import os
import re
from typing import List, Dict, Any, Optional

class GamingAnalyzer:
    """
    AI Gaming Highlight Discovery Engine.
    Detects high-energy gameplay moments, clutches, streamer reactions,
    shouting, missions, and action sequences from transcripts.
    """

    GAMING_KEYWORDS = {
        # Tier 1 — highest weight (3.0)
        "high_energy": [
            "insane", "no way", "oh my god", "lets go", "holy", 
            "clutch", "bro", "wait", "crazy", "what the", "unbelievable"
        ],
        # Tier 2 — medium weight (2.0)
        "game_specific": [
            "gta", "gta 6", "rockstar", "heist", "mission", "online", 
            "wanted", "police", "car", "shoot", "kill", "money", "million"
        ],
        # Tier 3 — base weight (1.0)
        "reaction": [
            "look at this", "did you see", "i cant believe", "literally", 
            "actually", "just", "wow", "dude"
        ]
    }

    TIER_WEIGHTS = {
        "high_energy": 3.0,
        "game_specific": 2.0,
        "reaction": 1.0
    }

    def __init__(self):
        pass

    def _normalize_segments(self, transcript_segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Normalizes transcript segments into clean sentence structures with start, end, text, and words.
        """
        sentences = []
        if not transcript_segments:
            return sentences

        for seg in transcript_segments:
            text = seg.get("text", "").strip()
            if not text:
                continue
            st = float(seg.get("start", 0.0))
            en = float(seg.get("end", max(st + 1.0, st)))
            words = seg.get("words", [])
            sentences.append({
                "start": st,
                "end": en,
                "text": text,
                "words": words
            })
        return sentences

    def _score_window(self, window_sentences: List[Dict[str, Any]], window_words: List[Dict[str, Any]]) -> float:
        """
        Scores a candidate gaming window based on:
        - Word keywords matching Tier 1 (3.0), Tier 2 (2.0), Tier 3 (1.0)
        - Multi-word phrases matching the tiers
        - Sentences ending in '?' or '!' (+1.5 each)
        - Words containing numeric digits (+1.0 each)
        """
        score = 0.0
        full_text = " ".join([s["text"] for s in window_sentences]).lower()

        # 1. Multi-word phrase matching across full window text
        for tier, phrases in self.GAMING_KEYWORDS.items():
            weight = self.TIER_WEIGHTS[tier]
            for phrase in phrases:
                if " " in phrase:
                    # Count occurrences of multi-word phrase
                    count = len(re.findall(re.escape(phrase), full_text))
                    score += count * weight

        # 2. Per-word scoring
        # Extract clean words from window_words or full_text
        if window_words:
            word_tokens = [w.get("word", "").strip().lower() for w in window_words]
        else:
            word_tokens = [w.lower() for w in re.findall(r"\b[\w']+\b", full_text)]

        for w in word_tokens:
            clean_w = re.sub(r"[^\w]", "", w)
            if not clean_w:
                continue

            # Check single-word keywords across tiers
            for tier, keywords in self.GAMING_KEYWORDS.items():
                single_keywords = [k for k in keywords if " " not in k]
                if clean_w in single_keywords:
                    score += self.TIER_WEIGHTS[tier]

            # +1.0 for any numeric token (kill counts, money amounts)
            if any(char.isdigit() for char in w):
                score += 1.0

        # 3. +1.5 for any sentence ending in '?' or '!'
        for s in window_sentences:
            s_text = s.get("text", "").strip()
            if s_text.endswith("?") or s_text.endswith("!"):
                score += 1.5

        return score

    def discover_clips(self, 
                       transcript_segments: List[Dict[str, Any]], 
                       total_duration: float, 
                       clip_count: int = 5, 
                       target_clip_len: float = 60.0) -> List[Dict[str, Any]]:
        """
        Long Form sub-mode: returns N best clip windows as list of dicts.
        Uses a sliding window of target_clip_len seconds across the transcript.
        Snaps each window to nearest sentence boundaries, enforces minimum 15s gap between clips.
        """
        total_duration = float(total_duration) if total_duration else 60.0
        exact_duration = round(min(float(target_clip_len), total_duration), 1)
        if exact_duration <= 0:
            exact_duration = min(60.0, total_duration)

        sentences = self._normalize_segments(transcript_segments)
        if not sentences:
            return self._fallback_clips(total_duration, clip_count, exact_duration)

        candidate_windows = []
        n_sentences = len(sentences)

        # Slide across sentences snapping start to sentence boundaries
        for i in range(n_sentences):
            start_t = round(sentences[i]["start"], 2)
            end_t = round(start_t + exact_duration, 2)
            if end_t > total_duration:
                end_t = round(total_duration, 2)
                start_t = round(max(0.0, end_t - exact_duration), 2)

            # Snap end time to nearest sentence boundary within window or end of window
            window_sentences = [
                s for s in sentences 
                if s["start"] >= start_t and s["start"] < end_t
            ]
            if not window_sentences:
                window_sentences = [sentences[i]]

            window_words = []
            for s in window_sentences:
                window_words.extend(s.get("words", []))

            score = self._score_window(window_sentences, window_words)
            first_sentence = window_sentences[0]["text"] if window_sentences else ""

            candidate_windows.append({
                "start": start_t,
                "end": end_t,
                "duration": round(end_t - start_t, 1),
                "score": score,
                "first_sentence": first_sentence,
                "words": window_words,
                "window_sentences": window_sentences
            })

        # Rank all windows by score descending
        candidate_windows.sort(key=lambda w: w["score"], reverse=True)

        selected_clips = []
        used_starts = []
        min_gap = 15.0  # Enforce minimum 15-second gap between selected clip start times

        for cand in candidate_windows:
            s = cand["start"]
            too_close = any(abs(s - us) < min_gap for us in used_starts)
            if not too_close:
                used_starts.append(s)
                clip_idx = len(selected_clips) + 1
                norm_score = min(99, max(80, int(85 + (cand["score"] * 1.5))))

                colors = ["#10B981", "#8B5CF6", "#F59E0B", "#EC4899", "#3B82F6"]
                selected_clips.append({
                    "id": clip_idx,
                    "start": cand["start"],
                    "end": cand["end"],
                    "duration": cand["duration"],
                    "title": f"Gaming Clip #{clip_idx}",
                    "quote": cand["first_sentence"],
                    "score": norm_score,
                    "tag": "🎮 Gaming Highlight",
                    "color": colors[(clip_idx - 1) % len(colors)],
                    "words": cand["words"]
                })

                if len(selected_clips) >= clip_count:
                    break

        # If not enough clips discovered due to short speech, fill remainder with spaced windows
        if len(selected_clips) < clip_count:
            fillers = self._fallback_clips(total_duration, clip_count, exact_duration)
            for f in fillers:
                if len(selected_clips) >= clip_count:
                    break
                if not any(abs(f["start"] - us) < min_gap for us in used_starts):
                    used_starts.append(f["start"])
                    selected_clips.append(f)

        # Sort chronologically by start time and re-index
        selected_clips.sort(key=lambda x: x["start"])
        for idx, clip in enumerate(selected_clips):
            clip["id"] = idx + 1
            clip["title"] = f"Gaming Clip #{idx + 1}"

        return selected_clips

    def discover_single_highlight(self, 
                                 transcript_segments: List[Dict[str, Any]], 
                                 total_duration: float, 
                                 target_len: float = 60.0) -> Dict[str, Any]:
        """
        Short Clip sub-mode: returns exactly 1 clip window as a dict.
        Scores every target_len-second window and finds the single window with the highest score.
        If the best window is shorter than target_len, expands end time (clamped to total_duration).
        If longer, trims to target_len from the peak start.
        """
        total_duration = float(total_duration) if total_duration else 60.0
        exact_duration = round(min(float(target_len), total_duration), 1)
        if exact_duration <= 0:
            exact_duration = min(60.0, total_duration)

        sentences = self._normalize_segments(transcript_segments)
        if not sentences:
            return {
                "id": 1,
                "start": 0.0,
                "end": exact_duration,
                "duration": exact_duration,
                "title": "Gaming Clip #1",
                "quote": "Ultimate Gaming Highlight",
                "score": 96,
                "tag": "🎮 Gaming Highlight",
                "words": []
            }

        candidate_windows = []
        n_sentences = len(sentences)

        for i in range(n_sentences):
            start_t = round(sentences[i]["start"], 2)
            end_t = round(start_t + exact_duration, 2)
            if end_t > total_duration:
                end_t = round(total_duration, 2)
                start_t = round(max(0.0, end_t - exact_duration), 2)

            window_sentences = [
                s for s in sentences 
                if s["start"] >= start_t and s["start"] < end_t
            ]
            if not window_sentences:
                window_sentences = [sentences[i]]

            window_words = []
            for s in window_sentences:
                window_words.extend(s.get("words", []))

            score = self._score_window(window_sentences, window_words)
            first_sentence = window_sentences[0]["text"] if window_sentences else ""

            candidate_windows.append({
                "start": start_t,
                "end": end_t,
                "duration": round(end_t - start_t, 1),
                "score": score,
                "first_sentence": first_sentence,
                "words": window_words
            })

        if not candidate_windows:
            best_start = 0.0
            best_end = exact_duration
            best_score = 90
            quote = sentences[0]["text"] if sentences else "Gaming Highlight"
            words = sentences[0].get("words", []) if sentences else []
        else:
            candidate_windows.sort(key=lambda w: w["score"], reverse=True)
            best = candidate_windows[0]
            best_start = best["start"]
            best_end = best["end"]
            best_score = min(99, max(85, int(88 + (best["score"] * 1.5))))
            quote = best["first_sentence"]
            words = best["words"]

        # Ensure exact target_len duration
        current_dur = round(best_end - best_start, 1)
        if current_dur < exact_duration:
            best_end = round(min(total_duration, best_start + exact_duration), 1)
            if round(best_end - best_start, 1) < exact_duration and total_duration >= exact_duration:
                best_start = round(max(0.0, best_end - exact_duration), 1)
        elif current_dur > exact_duration:
            best_end = round(best_start + exact_duration, 1)

        final_dur = round(best_end - best_start, 1)

        return {
            "id": 1,
            "start": best_start,
            "end": best_end,
            "duration": final_dur,
            "title": "Gaming Clip #1",
            "quote": quote or "Top Gaming Moment",
            "score": best_score,
            "tag": "🎮 Gaming Highlight",
            "color": "#10B981",
            "words": words
        }

    def _fallback_clips(self, total_duration: float, clip_count: int, target_len: float) -> List[Dict[str, Any]]:
        clips = []
        win = min(float(total_duration), float(target_len))
        step = max(1.0, (float(total_duration) - win) / max(1, clip_count))

        for i in range(clip_count):
            st = round(i * step, 1)
            en = round(min(float(total_duration), st + win), 1)
            if en - st < win and float(total_duration) >= win:
                st = round(max(0.0, en - win), 1)
            dur = round(en - st, 1)

            clips.append({
                "id": i + 1,
                "start": st,
                "end": en,
                "duration": dur,
                "title": f"Gaming Clip #{i + 1}",
                "quote": f"High energy action moment at {int(st)}s",
                "score": max(80, 96 - (i * 2)),
                "tag": "🎮 Gaming Highlight",
                "words": []
            })
        return clips
