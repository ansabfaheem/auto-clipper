import os
import re
from typing import List, Dict, Any, Optional

class SubtitleEngine:
    """
    Renders 10 distinct, ultra-premium, professional viral creator subtitle templates
    (Hormozi, MrBeast, Ali Abdaal, Iman Gadzhi, Submagic, Devin, Karaoke Green, Flame Ruby, Editorial, Bubblegum)
    using libass with dynamic word-by-word active-word highlighting.
    """

    PRESET_STYLES = {
        "hormozi": {
            "name": "Alex Hormozi Yellow",
            "creator": "Alex Hormozi",
            "font": "Montserrat Black",
            "fontsize": 72,
            "primary_color": "&H00FFFFFF",     # Pure White
            "highlight_color": "&H0000E6FF",   # Electric Hormozi Yellow (&H00BBGGRR&)
            "outline_color": "&H00000000",     # 6px Black
            "outline_width": 6,
            "shadow": 3,
            "bold": 1,
            "border_style": 1,                 # Outline + Shadow
            "uppercase": True,
            "scale_bounce": 116,
            "description": "Bold white with 6px black outline and vibrant electric yellow spoken word pop."
        },
        "mrbeast": {
            "name": "MrBeast Explosive",
            "creator": "MrBeast",
            "font": "Montserrat Black",
            "fontsize": 76,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H000045FF",   # Flame Orange-Red
            "outline_color": "&H00000000",
            "outline_width": 7,
            "shadow": 4,
            "bold": 1,
            "border_style": 1,
            "uppercase": True,
            "scale_bounce": 120,
            "description": "High-impact bold typography with aggressive stroke and flame red/orange word pop."
        },
        "ali_abdaal": {
            "name": "Ali Abdaal Storyteller",
            "creator": "Ali Abdaal",
            "font": "Montserrat Bold",
            "fontsize": 64,
            "primary_color": "&H00F8FAFC",
            "highlight_color": "&H00F8B438",   # Sky Cyan
            "outline_color": "&H00201510",
            "outline_width": 3,
            "shadow": 1,
            "bold": 1,
            "border_style": 1,
            "uppercase": False,
            "scale_bounce": 108,
            "description": "Clean, intelligent aesthetic in sentence casing with soft drop shadow and sky-blue highlight."
        },
        "iman_gadzhi": {
            "name": "Iman Gadzhi Luxury Box",
            "creator": "Iman Gadzhi",
            "font": "Montserrat Bold",
            "fontsize": 64,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H0012C4F5",   # Warm Imperial Gold
            "outline_color": "&H00000000",
            "outline_width": 0,
            "shadow": 0,
            "bold": 1,
            "border_style": 3,                 # Opaque / Translucent Bounding Box
            "back_color": "&HA008080C",        # Semi-transparent dark luxury background
            "uppercase": True,
            "scale_bounce": 110,
            "description": "High-status luxury format with translucent black backing box and imperial gold accent."
        },
        "submagic_neon": {
            "name": "Submagic Cyberpunk Neon",
            "creator": "Submagic AI",
            "font": "Montserrat Black",
            "fontsize": 70,
            "primary_color": "&H00FFF4E0",
            "highlight_color": "&H00FFFF00",   # Bright Aqua Cyan
            "outline_color": "&H00501010",     # Deep Indigo stroke
            "outline_width": 6,
            "shadow": 2,
            "bold": 1,
            "border_style": 1,
            "uppercase": True,
            "scale_bounce": 115,
            "description": "Modern TikTok tech style with deep indigo border and vivid neon cyan glowing pop."
        },
        "devin_purple": {
            "name": "Devin Electric Purple",
            "creator": "Tech / SaaS AI",
            "font": "Montserrat Black",
            "fontsize": 72,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H00FF00DD",   # Radiant Ultraviolet
            "outline_color": "&H00280520",
            "outline_width": 6,
            "shadow": 3,
            "bold": 1,
            "border_style": 1,
            "uppercase": True,
            "scale_bounce": 115,
            "description": "Ultraviolet neon glow with deep contrast for AI, coding, and futuristic finance shorts."
        },
        "karaoke_green": {
            "name": "TikTok Karaoke Green",
            "creator": "TikTok Viral",
            "font": "Montserrat Black",
            "fontsize": 72,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H0050FA7B",   # Spring Mint Green
            "outline_color": "&H00000000",
            "outline_width": 6,
            "shadow": 2,
            "bold": 1,
            "border_style": 1,
            "uppercase": True,
            "scale_bounce": 118,
            "description": "High-energy entertainment style with spring mint green jumping karaoke highlight."
        },
        "flame_ruby": {
            "name": "CapCut Flame Ruby",
            "creator": "CapCut Viral",
            "font": "Montserrat Black",
            "fontsize": 74,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H002020FF",   # Crimson Red
            "outline_color": "&H00000000",
            "outline_width": 7,
            "shadow": 3,
            "bold": 1,
            "border_style": 1,
            "uppercase": True,
            "scale_bounce": 116,
            "description": "Aggressive, commanding red highlight designed for gym, motivational, and breaking news hooks."
        },
        "minimal_editorial": {
            "name": "Minimalist Editorial Podcast",
            "creator": "High-End Podcasts",
            "font": "Montserrat Bold",
            "fontsize": 58,
            "primary_color": "&H00EBEBEB",
            "highlight_color": "&H0024BFFB",   # Warm Amber
            "outline_color": "&H001A1A1A",
            "outline_width": 2,
            "shadow": 2,
            "bold": 1,
            "border_style": 1,
            "uppercase": False,
            "scale_bounce": 106,
            "description": "Understated, professional editorial typography with gentle amber emphasis for thoughtful interviews."
        },
        "bubblegum_pop": {
            "name": "Bubblegum Comic Pop",
            "creator": "Gen Z Comedy",
            "font": "Montserrat Black",
            "fontsize": 72,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H00C040FF",   # Hot Pink
            "outline_color": "&H001A0A20",
            "outline_width": 6,
            "shadow": 3,
            "bold": 1,
            "border_style": 1,
            "uppercase": True,
            "scale_bounce": 118,
            "description": "Vibrant comic bubble energy with electric pink emphasis for humor and viral pop-culture clips."
        }
    }

    def __init__(self):
        pass

    @classmethod
    def get_available_styles(cls) -> List[Dict[str, Any]]:
        return [{"id": k, **v} for k, v in cls.PRESET_STYLES.items()]

    def format_time_ass(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centisecs = int(round((seconds - int(seconds)) * 100))
        if centisecs >= 100:
            centisecs = 99
        return f"{hours}:{minutes:02d}:{secs:02d}.{centisecs:02d}"

    def hex_to_ass_color(self, hex_color: str) -> str:
        hex_color = hex_color.lstrip("#")
        if len(hex_color) == 3:
            hex_color = "".join([c*2 for c in hex_color])
        if len(hex_color) == 6:
            r = hex_color[0:2]
            g = hex_color[2:4]
            b = hex_color[4:6]
            return f"&H00{b}{g}{r}&"
        return "&H00FFFFFF&"

    def generate_ass_file(self, segments: List[Dict[str, Any]], 
                          output_path: str, 
                          style_id: str = "hormozi", 
                          custom_overrides: Optional[Dict[str, Any]] = None,
                          video_w: int = 1080, 
                          video_h: int = 1920,
                          clip_start_offset: float = 0.0) -> str:
        """
        Builds a production-ready ASS subtitle script with dynamic word-by-word karaoke highlighting
        using the selected professional template.
        Automatically normalizes timestamps so subtitles start from 0.0s of the cut clip.
        """
        style = dict(self.PRESET_STYLES.get(style_id, self.PRESET_STYLES["hormozi"]))
        if custom_overrides:
            style.update(custom_overrides)

        font_name = style.get("font", "Montserrat")
        # Ensure clean font matching with assets/fonts
        if "Black" in font_name:
            font_name = "Montserrat"
        elif "Bold" in font_name:
            font_name = "Montserrat"

        font_size = style.get("fontsize", 72)
        primary_col = style.get("primary_color", "&H00FFFFFF")
        highlight_col = style.get("highlight_color", "&H0000E6FF")
        outline_col = style.get("outline_color", "&H00000000")
        back_col = style.get("back_color", "&H80000000")
        border_style = style.get("border_style", 1)
        outline_w = style.get("outline_width", 6)
        shadow_w = style.get("shadow", 3)
        bold_val = style.get("bold", 1)
        uppercase = style.get("uppercase", True)
        scale_bounce = style.get("scale_bounce", 115)

        # Standard vertical position (margin from bottom)
        # Positioned slightly above the TikTok/Reels UI bottom caption danger zone
        margin_v = style.get("margin_v", int(video_h * 0.28))

        header = f"""[Script Info]
Title: AutoClip Professional Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
PlayResX: {video_w}
PlayResY: {video_h}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: AutoClipMain,{font_name},{font_size},{primary_col},{highlight_col},{outline_col},{back_col},{bold_val},0,0,0,100,100,1,0,{border_style},{outline_w},{shadow_w},2,40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        dialogue_lines = []

        # Determine time normalization offset so subtitles start from 0.0s of the cut clip
        base_offset = float(clip_start_offset)
        if base_offset == 0.0 and segments:
            first_st = float(segments[0].get("start", 0.0))
            if first_st > 3.0:
                base_offset = first_st

        for seg in segments:
            raw_s = float(seg.get("start", 0.0))
            raw_e = float(seg.get("end", 0.0))
            seg_start = max(0.0, round(raw_s - base_offset, 2))
            seg_end = max(seg_start + 0.2, round(raw_e - base_offset, 2))
            words = seg.get("words", [])

            if not words:
                text = seg.get("text", "")
                if uppercase:
                    text = text.upper()
                start_str = self.format_time_ass(seg_start)
                end_str = self.format_time_ass(seg_end)
                dialogue_lines.append(f"Dialogue: 0,{start_str},{end_str},AutoClipMain,,0,0,0,,{text}")
                continue

            # Word-by-Word Active Karaoke Highlight Animation
            for active_idx, active_word_data in enumerate(words):
                w_s = float(active_word_data.get("start", raw_s))
                w_e = float(active_word_data.get("end", raw_e))
                w_start = max(0.0, round(w_s - base_offset, 2))
                w_end = max(w_start + 0.18, round(w_e - base_offset, 2))

                w_start_str = self.format_time_ass(w_start)
                w_end_str = self.format_time_ass(w_end)

                styled_phrase = []
                for i, w in enumerate(words):
                    word_text = w.get("word", "")
                    if uppercase:
                        word_text = word_text.upper()

                    if i == active_idx:
                        # Animated active word pop with scale enlargement and vibrant highlight color
                        styled_phrase.append(f"{{\\c{highlight_col}\\fscx{scale_bounce}\\fscy{scale_bounce}}}{word_text}{{\\rAutoClipMain}}")
                    else:
                        styled_phrase.append(word_text)

                line_content = " ".join(styled_phrase)
                dialogue_lines.append(f"Dialogue: 0,{w_start_str},{w_end_str},AutoClipMain,,0,0,0,,{line_content}")

        full_content = header + "\n".join(dialogue_lines) + "\n"

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(full_content)

        return os.path.abspath(output_path)
