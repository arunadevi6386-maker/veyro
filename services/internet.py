import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

client = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)

def internet_search(query):
    try:
        response = client.search(
    query=query,
    search_depth="basic",
    max_results=3
)
        return response

    except Exception:
        return {"error": "search_unavailable"}

if __name__ == "__main__":
    result = internet_search("Latest AI News")
    print(result)