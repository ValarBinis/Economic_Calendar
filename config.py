import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


# TradingKey 默认请求头，作为 .env 未配置时的兜底值。
DEFAULT_HEADERS: Dict[str, str] = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
    "origin": "https://www.tradingkey.com",
    "priority": "u=1, i",
    "referer": "https://www.tradingkey.com/",
    "sec-ch-ua": '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
    "x-metadata-locale": "en-US",
}

# TradingKey 默认 Cookie，建议在 .env 中替换为最新值。
DEFAULT_COOKIES: Dict[str, str] = {
    "_clck": "1ofjmqx%5E2%5Eg3i%5E0%5E2234",
    "sajssdk_2015_cross_new_user": "1",
    "sensorsdata2015jssdkcross": "",
    "_ga": "",
    "_ga_7HWTWJ23NP": "",
    "_clsk": "",
}


@dataclass
class TradingKeyConfig:
    """TradingKey 相关运行配置。"""

    content_base_url: str = "https://api.tradingkey.com/op/content/v1"
    quotes_base_url: str = "https://api.tradingkey.com/quotes/instruments"
    timeout_seconds: int = 20
    cache_ttl_seconds: int = 300
    default_symbol: str = "USDCNH"
    transport: str = "sse"
    host: str = "127.0.0.1"
    port: int = 8000
    headers: Dict[str, str] = field(default_factory=lambda: dict(DEFAULT_HEADERS))
    cookies: Dict[str, str] = field(default_factory=lambda: dict(DEFAULT_COOKIES))

    @staticmethod
    def _load_json_env(name: str, fallback: Dict[str, str]) -> Dict[str, str]:
        """读取 JSON 字符串环境变量，解析失败时回退默认值。"""
        raw = os.getenv(name, "").strip()
        if not raw:
            return dict(fallback)

        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return {str(k): str(v) for k, v in parsed.items()}
        except json.JSONDecodeError:
            pass

        return dict(fallback)

    @classmethod
    def from_env(cls) -> "TradingKeyConfig":
        """从环境变量构建配置，未提供项使用默认值。"""
        timeout = int(os.getenv("TRADINGKEY_TIMEOUT_SECONDS", "20"))
        ttl = int(os.getenv("TRADINGKEY_CACHE_TTL_SECONDS", "300"))
        port = int(os.getenv("MCP_SERVER_PORT", "8000"))

        return cls(
            timeout_seconds=timeout,
            cache_ttl_seconds=ttl,
            default_symbol=os.getenv("TRADINGKEY_DEFAULT_SYMBOL", "USDCNH"),
            transport=os.getenv("MCP_TRANSPORT", "sse"),
            host=os.getenv("MCP_SERVER_HOST", "127.0.0.1"),
            port=port,
            headers=cls._load_json_env("TRADINGKEY_HEADERS_JSON", DEFAULT_HEADERS),
            cookies=cls._load_json_env("TRADINGKEY_COOKIES_JSON", DEFAULT_COOKIES),
        )

    def with_overrides(
        self,
        headers_override: Optional[Dict[str, Any]] = None,
        cookies_override: Optional[Dict[str, Any]] = None,
    ) -> "TradingKeyConfig":
        """按调用参数覆盖 headers/cookies，用于临时请求定制。"""
        merged_headers = dict(self.headers)
        merged_cookies = dict(self.cookies)

        if headers_override:
            merged_headers.update({str(k): str(v) for k, v in headers_override.items()})
        if cookies_override:
            merged_cookies.update({str(k): str(v) for k, v in cookies_override.items()})

        return TradingKeyConfig(
            content_base_url=self.content_base_url,
            quotes_base_url=self.quotes_base_url,
            timeout_seconds=self.timeout_seconds,
            cache_ttl_seconds=self.cache_ttl_seconds,
            default_symbol=self.default_symbol,
            transport=self.transport,
            host=self.host,
            port=self.port,
            headers=merged_headers,
            cookies=merged_cookies,
        )
