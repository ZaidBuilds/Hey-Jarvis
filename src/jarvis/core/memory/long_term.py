import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Base directory for memories
MEMORY_DIR = os.path.join("data", "memories")

def ensure_memory_dir():
    if not os.path.exists(MEMORY_DIR):
        os.makedirs(MEMORY_DIR, exist_ok=True)

def save_memory(category, content, title=None):
    """
    Saves a memory/fact into a markdown file in the memories directory.
    Categories could be 'user', 'project', 'facts', etc.
    """
    ensure_memory_dir()
    filename = f"{category.lower()}.md"
    filepath = os.path.join(MEMORY_DIR, filename)
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    title_str = f"### {title or 'New Entry'}"
    entry = f"\n{title_str}\n- **Date**: {timestamp}\n- **Content**: {content}\n\n---\n"
    
    try:
        with open(filepath, "a", encoding="utf-8") as f:
            if os.path.getsize(filepath) == 0:
                f.write(f"# Jarvis Long-Term Memory: {category.capitalize()}\n\n")
            f.write(entry)
        logger.info(f"Memory saved to {filename}")
        return f"Fact recorded in my '{category}' memory, Sir."
    except Exception as e:
        logger.error(f"Failed to save memory: {e}")
        return f"I couldn't record that fact: {e}"

def list_memories():
    ensure_memory_dir()
    files = [f for f in os.listdir(MEMORY_DIR) if f.endswith(".md")]
    return files

def read_memory(category):
    ensure_memory_dir()
    filename = f"{category.lower()}.md"
    filepath = os.path.join(MEMORY_DIR, filename)
    
    if not os.path.exists(filepath):
        return f"I don't have a '{category}' memory file yet, Sir."
        
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading memory: {e}"

def search_memory(query):
    """
    Simple keyword search across all memory files.
    """
    ensure_memory_dir()
    results = []
    files = list_memories()
    
    for f in files:
        content = read_memory(f.replace(".md", ""))
        if query.lower() in content.lower():
            results.append(f"From {f}:\n{content[:200]}...")
            
    if not results:
        return "I couldn't find anything related in my long-term memory, Sir."
    
    return "\n\n".join(results)
