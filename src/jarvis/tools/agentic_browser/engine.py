import re
import logging
from jarvis.tools.smart_tools import smart_web_search, smart_web_fetch, smart_summarize

logger = logging.getLogger(__name__)

class AgenticBrowser:
    """
    A multi-step browsing agent that can research a topic deeply.
    Portions of this logic are inspired by advanced agentic workflows.
    """
    
    def __init__(self, max_steps=3):
        self.max_steps = max_steps
        self.history = []

    def research(self, query):
        """
        Deeply research a query by searching and fetching multiple sources if needed.
        """
        logger.info(f"AgenticBrowser: Starting research for '{query}'")
        
        # Step 1: Initial Search
        search_results = smart_web_search(query)
        self.history.append({"step": "search", "query": query, "output": search_results})
        
        # Step 2: Extract URLs
        urls = re.findall(r'https?://[^\s\n]+', search_results)
        logger.info(f"AgenticBrowser: Found {len(urls)} potential URLs in search results.")
        
        if not urls:
            logger.warning(f"AgenticBrowser: No URLs extracted from results: {search_results[:200]}...")
            return f"I searched for '{query}' but found no detailed articles to read, Sir."

        # Step 3: Fetch Top 2-3 Sources and Summarize
        aggregated_info = ""
        fetch_count = 0
        
        for url in urls[:self.max_steps]:
            # Clean URL (remove trailing punctuation often found in LLM/search outputs)
            url = url.rstrip(').,')
            
            logger.info(f"AgenticBrowser: Fetching source {fetch_count+1}: {url}")
            page_content = smart_web_fetch(url)
            
            if "Error" not in page_content:
                aggregated_info += f"\n--- Source: {url} ---\n{page_content[:2000]}\n"
                fetch_count += 1
                self.history.append({"step": "fetch", "url": url, "success": True})
            else:
                self.history.append({"step": "fetch", "url": url, "success": False})

        if not aggregated_info:
            return "I attempted to read the top results, but the pages were inaccessible, Sir."

        # Step 4: Final Synthesis
        logger.info("AgenticBrowser: Synthesizing final report")
        final_prompt = (
            f"You are a sophisticated research assistant. Synthesize a professional, cohesive research report "
            f"for the query: '{query}'.\n\n"
            f"RULES:\n"
            f"1. Structure the response with clear headings.\n"
            f"2. Mention key findings from the provided sources.\n"
            f"3. Use a tone suitable for a high-end AI assistant.\n\n"
            f"DATA SOURCES:\n{aggregated_info}"
        )
        
        from jarvis.ai.agentic_engine import ai_think
        final_report = ai_think(final_prompt, max_tokens=1500)
        
        sources_list = "\n".join([f"- {url}" for url in urls[:fetch_count]])
        
        return (
            f"Sir, I have analyzed the top {fetch_count} sources related to your inquiry: '{query}'.\n\n"
            f"### 🧪 Research Synthesis\n{final_report}\n\n"
            f"### 📚 Sources Consulted\n{sources_list}\n\n"
            f"Would you like me to dive deeper into any of these specific points?"
        )

def browse_and_summarize(query):
    agent = AgenticBrowser()
    return agent.research(query)
