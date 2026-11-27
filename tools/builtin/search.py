"""内置搜索工具：支持 Tavily / SerpApi 混合搜索"""
import os
from typing import Any, Dict, List, Optional

import requests

from ..base import Tool, ToolParameter

TAVILY_URL = "https://api.tavily.com/search"
SERPAPI_URL = "https://serpapi.com/search.json"


class SearchTool(Tool):
    """
    智能混合搜索工具

    支持多种搜索引擎后端，智能选择最佳搜索源:
    1. 混合模式 (hybrid) - 智能选择 Tavily 或 SerpApi
    2. Tavily API (tavily) - 面向 AI 的搜索，直接给出答案摘要
    3. SerpApi (serpapi) - 传统 Google 搜索
    """

    def __init__(
        self,
        backend: str = "hybrid",
        tavily_key: Optional[str] = None,
        serpapi_key: Optional[str] = None,
        max_results: int = 3,
        timeout: int = 10,
    ):
        super().__init__(
            name="search",
            description="一个智能网页搜索引擎。支持混合搜索模式，自动选择最佳搜索源。",
        )
        self.backend = backend
        self.tavily_key = tavily_key or os.getenv("TAVILY_API_KEY")
        self.serpapi_key = serpapi_key or os.getenv("SERPAPI_API_KEY")
        self.max_results = max_results
        self.timeout = timeout
        self.available_backends: List[str] = []
        self._setup_backends()

    # ---------- 后端探测 ----------
    def _setup_backends(self):
        """根据是否有 key 判断哪些后端可用"""
        if self.tavily_key:
            self.available_backends.append("tavily")
        if self.serpapi_key:
            self.available_backends.append("serpapi")
        if not self.available_backends:
            print("⚠️ 未检测到 TAVILY_API_KEY 或 SERPAPI_API_KEY，搜索工具将不可用。")

    # ---------- 对外入口 ----------
    def run(self, parameters: Dict[str, Any]) -> str:
        query = parameters.get("query") or parameters.get("input")
        if not query:
            return "错误：缺少 query 参数"

        if self.backend == "tavily":
            return self._search_tavily(query)
        if self.backend == "serpapi":
            return self._search_serpapi(query)
        return self._search_hybrid(query)

    # ---------- 混合搜索 ----------
    def _search_hybrid(self, query: str) -> str:
        """混合搜索 - 优先 Tavily，失败则降级到 SerpApi"""
        if "tavily" in self.available_backends:
            try:
                return self._search_tavily(query)
            except Exception as e:
                print(f"⚠️ Tavily搜索失败: {e}")
                if "serpapi" in self.available_backends:
                    print("🔄 切换到SerpApi搜索")
                    try:
                        return self._search_serpapi(query)
                    except Exception as e2:
                        print(f"⚠️ SerpApi搜索失败: {e2}")
        elif "serpapi" in self.available_backends:
            try:
                return self._search_serpapi(query)
            except Exception as e:
                print(f"⚠️ SerpApi搜索失败: {e}")

        return "❌ 没有可用的搜索源，请配置TAVILY_API_KEY或SERPAPI_API_KEY环境变量"

    # ---------- Tavily ----------
    def _search_tavily(self, query: str) -> str:
        if not self.tavily_key:
            return "❌ 未配置 TAVILY_API_KEY"

        response = requests.post(
            TAVILY_URL,
            json={
                "api_key": self.tavily_key,
                "query": query,
                "search_depth": "basic",
                "include_answer": True,
                "max_results": self.max_results,
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()

        result = f"🎯 Tavily AI搜索结果:{data.get('answer') or '未找到直接答案'}\n\n"

        for i, item in enumerate(data.get("results", [])[: self.max_results], 1):
            result += f"[{i}] {item.get('title', '')}\n"
            result += f"    {item.get('content', '')[:200]}...\n"
            result += f"    来源: {item.get('url', '')}\n\n"

        return result

    # ---------- SerpApi ----------
    def _search_serpapi(self, query: str) -> str:
        if not self.serpapi_key:
            return "❌ 未配置 SERPAPI_API_KEY"

        response = requests.get(
            SERPAPI_URL,
            params={
                "engine": "google",
                "q": query,
                "num": self.max_results,
                "api_key": self.serpapi_key,
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()

        results = data.get("organic_results", [])
        if not results:
            return "未找到相关结果"

        output = "🔍 SerpApi搜索结果:\n\n"
        for i, item in enumerate(results[: self.max_results], 1):
            output += f"[{i}] {item.get('title', '')}\n"
            output += f"    {item.get('snippet', '')[:200]}...\n"
            output += f"    来源: {item.get('link', '')}\n\n"
        return output

    # ---------- 参数定义 ----------
    def get_parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="搜索关键词",
                required=True,
            )
        ]
