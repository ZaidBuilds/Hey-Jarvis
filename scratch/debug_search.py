import os
import sys

# Add src to path
sys.path.append(os.path.abspath("src"))

from jarvis.tools.smart_tools import smart_web_search
import re

query = "the newest electric car models planned for 2026 and their battery ranges"
print(f"Testing search for: {query}")

def safe_print(text):
    try:
        print(text.encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding))
    except:
        print(text.encode('ascii', errors='ignore').decode('ascii'))

results = smart_web_search(query)
print("\n--- Search Results ---")
safe_print(results)
print("----------------------")

urls = re.findall(r'https?://[^\s\n]+', results)
print(f"\nFound {len(urls)} URLs:")
for u in urls:
    safe_print(f"  - {u}")

if not urls:
    print("\n[ERROR] No URLs found in results!")
