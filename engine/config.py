import os
from dotenv import load_dotenv

load_dotenv()

ASSISTANT_NAME = os.environ.get("ASSISTANT_NAME", "Jarvis")
LLM_KEY = os.environ.get("LLM_KEY", "")
