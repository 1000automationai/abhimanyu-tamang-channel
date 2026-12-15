"""Make the same sentence in several realistic AI voices so the owner can pick one."""
import os

from . import tts

LINE = ("Every week, something big happens in artificial intelligence, and most people only see the headlines. "
        "Today, we go one level deeper. What actually changed, who wins, and what can you do with it right now? "
        "Here's the surprising part: the best tool for the job might already be free.")
VOICES = {
    "1_us_male_michael": "am_michael",
    "2_us_male_fenrir": "am_fenrir",
    "3_us_male_puck": "am_puck",
    "4_us_male_echo": "am_echo",
    "5_uk_male_george": "bm_george",
    "6_uk_male_fable": "bm_fable",
    "7_us_female_heart": "af_heart",
    "8_us_female_bella": "af_bella",
}

if __name__ == "__main__":
    os.makedirs("out/voices", exist_ok=True)
    for name, vid in VOICES.items():
        tts._kokoro_say(LINE, f"out/voices/{name}.mp3", voice=vid)
        print("made", name)
