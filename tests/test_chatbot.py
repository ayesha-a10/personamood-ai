from pathlib import Path
import sys

# Add src to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
sys.path.append(str(SRC_DIR))

from chatbot import PersonaMoodChatbot

bot = PersonaMoodChatbot()

while True:

    text = input("\nYou: ")

    if text.lower() in ["exit", "quit"]:
        break

    result = bot.chat(text)

    print("\nDetected Personality")
    print(result["personality"])

    print("\nDetected Mood")
    print(result["mood"])

    print("\nPersonaMood-AI")
    print(result["response"])