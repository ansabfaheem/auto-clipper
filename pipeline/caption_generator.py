import re
from typing import List, Dict, Any, Optional

class SEOCaptionGenerator:
    """
    Auto-generates ready-to-copy-paste SEO-friendly social media captions
    with exactly 5 keyword-targeted viral hashtags for YouTube Shorts, 
    Instagram Reels, and TikTok, derived directly from clip transcriptions.
    """

    STOPWORDS = {
        "the", "and", "that", "have", "for", "not", "with", "you", "this", "but",
        "his", "from", "they", "say", "her", "she", "will", "one", "all", "would",
        "there", "their", "what", "out", "about", "who", "get", "which", "go", "me",
        "when", "make", "can", "like", "time", "no", "just", "him", "know", "take",
        "people", "into", "year", "your", "good", "some", "could", "them", "see",
        "other", "than", "then", "now", "look", "only", "come", "its", "over", "think",
        "also", "back", "after", "use", "two", "how", "our", "work", "first", "well",
        "way", "even", "new", "want", "because", "any", "these", "give", "day", "most", "us"
    }

    NICHE_HASHTAG_MAP = {
        "money": ["#FinanceTips", "#MoneyMindset", "#WealthBuilding", "#FinancialFreedom", "#Investing"],
        "business": ["#BusinessTips", "#Entrepreneurship", "#StartupLife", "#SuccessMindset", "#Leadership"],
        "marketing": ["#MarketingStrategy", "#DigitalMarketing", "#SocialMediaTips", "#Branding", "#GrowthHacking"],
        "crypto": ["#CryptoNews", "#Bitcoin", "#Web3", "#Blockchain", "#CryptoTrading"],
        "fitness": ["#FitnessMotivation", "#WorkoutTips", "#HealthyLifestyle", "#GymTok", "#FitnessGoals"],
        "health": ["#HealthAndWellness", "#Longevity", "#HealthyHabits", "#NutritionTips", "#SelfCare"],
        "mindset": ["#MindsetMatters", "#PersonalGrowth", "#SelfDiscipline", "#MotivationDaily", "#SuccessQuotes"],
        "tech": ["#TechTrends", "#ArtificialIntelligence", "#FutureOfTech", "#CodingLife", "#TechNews"],
        "ai": ["#AITools", "#ArtificialIntelligence", "#MachineLearning", "#FutureTech", "#ProductivityHacks"],
        "podcast": ["#PodcastClips", "#DeepConversation", "#LifeLessons", "#TruthBomb", "#WisdomDaily"],
        "motivation": ["#MotivationDaily", "#DailyInspiration", "#NeverGiveUp", "#OvercomeObstacles", "#KeepGrinding"],
        "habit": ["#ProductivityTips", "#AtomicHabits", "#DailyRoutine", "#FocusMode", "#LifeHacks"],
        "creator": ["#ContentCreator", "#CreatorEconomy", "#VideoEditing", "#ShortFormContent", "#ViralStrategy"],
        "gaming": ["#GTA6", "#GTAClips", "#GamingHighlights", "#GTA6Gameplay", "#Shorts"]
    }

    NICHE_KEYWORDS = {
        "gaming": ["gta", "gta 6", "gameplay", "gaming", "rockstar", "open world", "mission",
                   "heist", "online", "clip", "highlights", "kills", "streamer", "twitch",
                   "youtube gaming", "controller", "playstation", "xbox"]
    }

    VIRAL_GENERAL_HASHTAGS = [
        "#Shorts", "#ViralVideo", "#ReelsViral", "#ForYouPage", "#TrendingNow"
    ]

    def extract_keywords(self, text: str, top_n: int = 8) -> List[str]:
        words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
        freq = {}
        for w in words:
            if w not in self.STOPWORDS:
                freq[w] = freq.get(w, 0) + 1
        sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [w[0] for w in sorted_words[:top_n]]

    def generate_clip_caption(self, 
                              clip_index: int, 
                              transcript_text: str, 
                              clip_title: Optional[str] = None, 
                              target_niche: Optional[str] = None) -> Dict[str, Any]:
        """
        Creates a high-retention, SEO-optimized title, caption, and exactly 5 hashtags.
        """
        clean_text = transcript_text.strip()
        keywords = self.extract_keywords(clean_text)

        # 1. Determine Title / Hook
        if clip_title and clip_title.strip():
            title = clip_title.strip()
        elif clean_text:
            first_sentence = re.split(r"[.!?]", clean_text)[0].strip()
            if len(first_sentence) > 60:
                words = first_sentence.split()[:8]
                title = " ".join(words).title() + "..."
            else:
                title = first_sentence.title()
        else:
            title = f"Viral Short #{clip_index}"

        # Ensure title has an engaging viral hook emoji
        is_gaming = "gaming" in (clip_title or "").lower() or (target_niche == "gaming") or any(k in clean_text.lower() for k in self.NICHE_KEYWORDS.get("gaming", []))
        if is_gaming and not any(e in title for e in ["🎮", "🔥", "⚡"]):
            title = f"🎮 {title}"
        else:
            emojis = ["🔥", "💡", "⚡", "🤯", "🚀", "🎯", "👀", "🎮"]
            chosen_emoji = emojis[(clip_index - 1) % len(emojis)]
            if not any(e in title for e in emojis):
                title = f"{chosen_emoji} {title}"

        # 2. Build 2-3 sentence engaging description
        body_sentences = []
        if clean_text:
            sentences = [s.strip() for s in re.split(r"[.!?]+", clean_text) if len(s.strip()) > 10]
            if sentences:
                body_sentences.append(f'"{sentences[0]}."')
                if len(sentences) > 1:
                    body_sentences.append(f"Here is why this insight matters more than ever.")
                else:
                    body_sentences.append(f"Save this video before you scroll past.")
            else:
                body_sentences.append(f"You won't believe how powerful this principle is once you apply it.")
        else:
            body_sentences.append(f"A powerful highlight you need to hear today.")

        body_sentences.append("Drop your thoughts in the comments below! 👇")
        caption_body = " ".join(body_sentences)

        # 3. Generate EXACTLY 5 relevant hashtags
        hashtags = self._select_5_hashtags(clean_text, keywords, target_niche)

        # 4. Assemble copy-paste bundle
        hashtags_str = " ".join(hashtags)
        formatted_copy = f"{title}\n\n{caption_body}\n\n{hashtags_str}"

        return {
            "clip_index": clip_index,
            "title": title,
            "caption_body": caption_body,
            "hashtags": hashtags,
            "hashtags_str": hashtags_str,
            "formatted_copy": formatted_copy,
            "keywords": keywords[:5]
        }

    def _select_5_hashtags(self, text: str, keywords: List[str], target_niche: Optional[str] = None) -> List[str]:
        chosen = []
        lower_text = text.lower()

        # Check matched niches
        for niche, tags in self.NICHE_HASHTAG_MAP.items():
            matched = niche in lower_text or (target_niche and niche in target_niche.lower())
            if not matched and hasattr(self, 'NICHE_KEYWORDS') and niche in self.NICHE_KEYWORDS:
                matched = any(kw in lower_text for kw in self.NICHE_KEYWORDS[niche])
            if matched:
                for t in tags:
                    if t not in chosen:
                        chosen.append(t)
                        if len(chosen) >= 3:
                            break
            if len(chosen) >= 3:
                break

        # Use top keywords as hashtags
        for kw in keywords:
            if len(chosen) >= 4:
                break
            tag = f"#{kw.capitalize()}"
            if tag not in chosen:
                chosen.append(tag)

        # Fill remaining spots from viral pool to ensure EXACTLY 5
        for general_tag in self.VIRAL_GENERAL_HASHTAGS:
            if len(chosen) >= 5:
                break
            if general_tag not in chosen:
                chosen.append(general_tag)

        return chosen[:5]
