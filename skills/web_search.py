from duckduckgo_search import DDGS

def run(command: str) -> str:
    try:
        results = []
        ddgs = DDGS()
        for r in ddgs.text(command, max_results=3):
            results.append(f"Title: {r.get('title')}\nSnippet: {r.get('body')}\nURL: {r.get('href')}\n")
        
        if not results:
            return "No web search results found."
            
        return "Web Search Results:\n\n" + "\n".join(results)
    except Exception as e:
        return f"Web search error: {e}"
