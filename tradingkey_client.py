import json
from typing import Any, Dict, List, Optional

import requests

from cache_store import TTLCacheStore
from config import TradingKeyConfig


class TradingKeyAPIError(RuntimeError):
    """TradingKey API 请求异常。"""


class TradingKeyClient:
    """TradingKey HTTP 客户端，封装重试、缓存和响应解析。"""

    def __init__(self, config: TradingKeyConfig, cache: TTLCacheStore) -> None:
        self.config = config
        self.cache = cache
        self.session = requests.Session()

    def _build_cache_key(
        self,
        namespace: str,
        url: str,
        params: Dict[str, Any],
        headers: Dict[str, str],
        cookies: Dict[str, str],
    ) -> str:
        # 只对请求参数与凭证做稳定序列化，不泄露原文。
        payload = {
            "namespace": namespace,
            "url": url,
            "params": params,
            "headers": headers,
            "cookies": cookies,
        }
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)

    def _get_json(
        self,
        namespace: str,
        url: str,
        params: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
        cookies: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        merged_headers = headers or self.config.headers
        merged_cookies = cookies or self.config.cookies
        cache_key = self._build_cache_key(namespace, url, params, merged_headers, merged_cookies)

        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached

        try:
            response = self.session.get(
                url,
                params=params,
                headers=merged_headers,
                cookies=merged_cookies,
                timeout=self.config.timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise TradingKeyAPIError(f"请求TradingKey失败: {exc}") from exc
        except ValueError as exc:
            raise TradingKeyAPIError("TradingKey响应不是有效JSON") from exc

        self.cache.set(cache_key, payload)
        return payload

    def get_calendar(
        self,
        start_at: int,
        end_at: int,
        calendar_type: str,
        level: str = "",
        country_code: str = "",
        event_type: str = "",
        headers_override: Optional[Dict[str, str]] = None,
        cookies_override: Optional[Dict[str, str]] = None,
    ) -> List[Dict[str, Any]]:
        url = f"{self.config.content_base_url}/calendar"
        params = {
            "startAt": start_at,
            "endAt": end_at,
            "page": 1,
            "size": 800,
            "type": calendar_type,
            "level": level,
            "isPublish": "DEFAULT",
            "countryCode": country_code,
            "eventType": event_type,
        }

        effective = self.config.with_overrides(headers_override, cookies_override)
        payload = self._get_json(
            namespace="calendar",
            url=url,
            params=params,
            headers=effective.headers,
            cookies=effective.cookies,
        )

        return payload.get("value", {}).get("list", []) or []

    def get_related_events(
        self,
        route: str,
        start_at: int,
        end_at: int,
        headers_override: Optional[Dict[str, str]] = None,
        cookies_override: Optional[Dict[str, str]] = None,
    ) -> List[Dict[str, Any]]:
        url = f"{self.config.content_base_url}/calendar/relate"
        params = {
            "page": 1,
            "size": 99999,
            "route": route,
            "startAt": start_at,
            "endAt": end_at,
        }

        effective = self.config.with_overrides(headers_override, cookies_override)
        payload = self._get_json(
            namespace="calendar_relate",
            url=url,
            params=params,
            headers=effective.headers,
            cookies=effective.cookies,
        )

        return payload.get("value", {}).get("list", []) or []

    def get_klines(
        self,
        symbol: str,
        interval: str,
        anchor_timestamp: int,
        size: int,
        headers_override: Optional[Dict[str, str]] = None,
        cookies_override: Optional[Dict[str, str]] = None,
    ) -> List[Dict[str, Any]]:
        """拉取K线。size使用TradingKey约定：负数表示向前取历史。"""
        url = f"{self.config.quotes_base_url}/klines"
        params = {
            "symbol": symbol,
            "interval": interval,
            "datetime": anchor_timestamp,
            "size": size,
        }

        effective = self.config.with_overrides(headers_override, cookies_override)
        payload = self._get_json(
            namespace="klines",
            url=url,
            params=params,
            headers=effective.headers,
            cookies=effective.cookies,
        )

        data_list = payload.get("value", {}).get("dataList", []) or []
        return data_list
