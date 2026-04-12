import os

BASE_DIRS = [
    r"d:\zaidsystem\02_Coding\Projects\Jarvis\src\jarvis",
    r"d:\zaidsystem\02_Coding\Projects\Jarvis\scripts"
]

REPLACEMENTS = {
    "from jarvis.stt": "from jarvis.audio",
    "from jarvis.tts": "from jarvis.audio",
    "from jarvis.wakeword": "from jarvis.audio",
    "from jarvis.voice": "from jarvis.audio",
    "from jarvis.system": "from jarvis.core",
    "from jarvis.operator": "from jarvis.brain",
    "from jarvis.realtime": "from jarvis.brain",
    "from jarvis.workflows": "from jarvis.brain",
    "from jarvis.api": "from jarvis.services",
    "from jarvis.service": "from jarvis.services",
    "from jarvis.runtime": "from jarvis.services",
    "import jarvis.stt": "import jarvis.audio",
    "import jarvis.tts": "import jarvis.audio",
    "import jarvis.wakeword": "import jarvis.audio",
    "import jarvis.voice": "import jarvis.audio",
}

def fix_imports():
    for base_dir in BASE_DIRS:
        for root, dirs, files in os.walk(base_dir):
            for file in files:
                if file.endswith(".py"):
                    path = os.path.join(root, file)
                    with open(path, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    new_content = content
                    for old, new in REPLACEMENTS.items():
                        new_content = new_content.replace(old, new)
                    
                    if new_content != content:
                        print(f"Updating {path}")
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(new_content)

if __name__ == "__main__":
    fix_imports()
