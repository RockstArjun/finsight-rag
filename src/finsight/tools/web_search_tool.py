"""
Web search fallback tool (Tavily) used only when the relevance grader
decides internal filings don't cover the query — e.g. very recent news,
stock price today, analyst sentiment not present in filings. Results are
clearly tagged with source_type="web" in metadata so the generator/citation
formatter distinguish them from primary-source filing citations.
"""


class WebSearchTool:
    def __init__(self, api_key: str):
        self.api_key = api_key

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        raise NotImplementedError
