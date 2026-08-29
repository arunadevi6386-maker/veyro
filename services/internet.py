import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

client = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)

def internet_search(query, search_depth="basic", max_results=3):
    """Run the configured server-side Tavily search without exposing its key."""
    try:
        response = client.search(
            query=query,
            search_depth=search_depth,
            max_results=max_results,
        )
        return response

    except Exception:
        return {"error": "search_unavailable"}

if __name__ == "__main__":
    result = internet_search("Latest AI News")
    print(result)
