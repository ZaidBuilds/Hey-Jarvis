import logging
from jarvis.plugins.base import JarvisPlugin
from jarvis.tools.smart_tools import smart_web_search, smart_web_fetch, smart_summarize

logger = logging.getLogger(__name__)

class BrowserAgentPlugin(JarvisPlugin):
    """
    Advanced Browser Agent that can search the web, fetch pages, and summarize info.
    It combines several smart tools to provide a Claude-like browsing experience.
    """
    
    def __init__(self):
        super().__init__(
            name="Browser Agent",
            keywords=["search", "find info", "who is", "what is", "browse", "website", "research", "deep search", "perplexity"],
            description="Agentic browsing: Deep multi-source research and synthesis"
        )
        self.capabilities = ["web_search", "web_fetch", "summarization", "agentic_research"]

    def can_handle(self, query: str) -> bool:
        clean_query = query.lower()
        if clean_query.startswith("arvis"):
            clean_query = "j" + clean_query
        triggers = ["who is", "what is", "search for", "find info about", "look up", "browse", "research", "deep dive", "perplexity"]
        return any(t in clean_query for t in triggers)

    def execute(self, query: str) -> str:
        # Normalize query: handle artifacts like "arvis"
        clean_query = query.lower()
        if clean_query.startswith("arvis"):
            clean_query = "j" + clean_query
            
        search_query = clean_query
        triggers = ["research deeply", "research for", "research", "search for", "find info about", "look up", "who is", "what is", "browse", "perplexity"]
        for t in triggers:
            if t in clean_query:
                search_query = clean_query.split(t)[-1].strip()
                search_query = search_query.strip(' ".\'?')
                break
        
        from jarvis.tools.agentic_browser.engine import browse_and_summarize
        return browse_and_summarize(search_query)

# The registry in main.py auto-discovery will pick this up if we register it in __init__ or if it's in builtin/
# However, the builtin loader scans all files.
