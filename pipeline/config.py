"""Channel settings. Change these, not the code."""
import os

CHANNEL_NAME = "Abhimanyu Tamang"
HANDLE = "@AbhimanyuTamangAI"
DISCLOSURE = "Narrated with an AI voice"
AUDIENCE = "US/UK English-speaking beginners and intermediates"

# Target length of the long video (minutes). ~150 spoken words per minute.
TARGET_MINUTES = int(os.getenv("TARGET_MINUTES", "16"))
WORDS_PER_MINUTE = 135  # slower, more expressive delivery

# Pillar rotation (20 slots = the agreed mix):
# tools 30%, creator workflows 25%, make money with AI 20%,
# news roundup 15%, tech story 5%, AI & money explainer 5%
PILLARS = {
    "tools": "Free and cheap AI tools that replace paid software, with step-by-step setup",
    "workflows": "AI creator workflows and how to go viral: faceless channels, AI editing, motion design, Shorts",
    "make_money": "Make money with AI, proof only: AI skills businesses pay for, using real public prices with sources; no income promises",
    "news": "This week in AI: the biggest launch plus about 10 short updates that matter",
    "tech_story": "A tech story: how an AI product or tech company was built and competes (no investing angle)",
    "money_explainer": "How AI is changing money and business (banking, payments, fraud, accounting) - education only, never advice",
}
ROTATION = [
    "tools", "workflows", "make_money", "tools", "workflows",
    "news", "tools", "make_money", "workflows", "tech_story",
    "tools", "workflows", "make_money", "news", "tools",
    "workflows", "make_money", "tools", "news", "money_explainer",
]

# News sources (RSS, no keys needed)
FEEDS = [
    "https://hnrss.org/newest?q=AI&points=150",
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    "https://news.google.com/rss/search?q=new+AI+tool+launch&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=free+AI+tool&hl=en-US&gl=US&ceid=US:en",
    # what people are talking about (trend signals only, never used as evidence)
    "https://www.reddit.com/r/artificial/top/.rss?t=week",
    "https://www.reddit.com/r/ChatGPT/top/.rss?t=week",
    "https://www.reddit.com/r/singularity/top/.rss?t=week",
    "https://www.reddit.com/r/SaaS/top/.rss?t=week",
    # startups, investors and big-tech moves (views-by-rudraksh style topics)
    "https://news.google.com/rss/search?q=Y+Combinator+OR+Sequoia+AI+startups&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=OpenAI+OR+Anthropic+OR+Nvidia+OR+DeepSeek&hl=en-US&gl=US&ceid=US:en",
]

# Placeholder voice until the owner's cloned voice is ready (testing only, never published)
PLACEHOLDER_VOICE = os.getenv("PLACEHOLDER_VOICE", "en-US-AndrewNeural")

# Paths
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO_DIR = os.path.join(ROOT, "video")
PUBLIC_DIR = os.path.join(VIDEO_DIR, "public")
OUT_DIR = os.path.join(ROOT, "out")
STATE_FILE = os.path.join(ROOT, "state", "history.json")
