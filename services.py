from collections import Counter
from typing import Any, Dict, List, Optional

from calendar_utils import (
    classify_surprise,
    compute_window_impact,
    default_windows,
    normalize_calendar_item,
    summarize_window_impacts,
    to_unix_timestamp,
)
from tradingkey_client import TradingKeyClient


class EconomicCalendarService:
    """经济日历领域服务，聚合TradingKey接口并提供标准输出。"""

    def __init__(self, client: TradingKeyClient) -> None:
        self.client = client

    def get_economic_calendar(
        self,
        start_at: Any,
        end_at: Any,
        timezone: str = "UTC",
        level: str = "",
        country_code: str = "",
        event_type: str = "",
        headers_override: Optional[Dict[str, str]] = None,
        cookies_override: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        start_ts = to_unix_timestamp(start_at)
        end_ts = to_unix_timestamp(end_at)

        raw_items = self.client.get_calendar(
            start_at=start_ts,
            end_at=end_ts,
            calendar_type="DATA",
            level=level,
            country_code=country_code,
            event_type=event_type,
            headers_override=headers_override,
            cookies_override=cookies_override,
        )

        items = [normalize_calendar_item(i, timezone_name=timezone) for i in raw_items]
        items.sort(key=lambda x: x["publish_at"])

        return {
            "type": "DATA",
            "count": len(items),
            "start_at": start_ts,
            "end_at": end_ts,
            "items": items,
        }

    def get_holiday_calendar(
        self,
        start_at: Any,
        end_at: Any,
        timezone: str = "UTC",
        country_code: str = "",
        headers_override: Optional[Dict[str, str]] = None,
        cookies_override: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        start_ts = to_unix_timestamp(start_at)
        end_ts = to_unix_timestamp(end_at)

        raw_items = self.client.get_calendar(
            start_at=start_ts,
            end_at=end_ts,
            calendar_type="HOLIDAY",
            level="",
            country_code=country_code,
            event_type="",
            headers_override=headers_override,
            cookies_override=cookies_override,
        )

        items = [normalize_calendar_item(i, timezone_name=timezone) for i in raw_items]
        for item in items:
            # 提供银行暂停营业的直观提示，方便上层策略使用。
            item["bank_pause_hint"] = (
                f"{item.get('currency', '')} 相关市场可能因假期流动性下降或暂停，"
                "请谨慎评估点差与滑点风险。"
            )

        items.sort(key=lambda x: x["publish_at"])

        return {
            "type": "HOLIDAY",
            "count": len(items),
            "start_at": start_ts,
            "end_at": end_ts,
            "items": items,
        }

    def get_related_event_history(
        self,
        route: str,
        end_at: Any,
        lookback_days: int,
        timezone: str = "UTC",
        headers_override: Optional[Dict[str, str]] = None,
        cookies_override: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        end_ts = to_unix_timestamp(end_at)
        start_ts = end_ts - lookback_days * 86400

        raw_items = self.client.get_related_events(
            route=route,
            start_at=start_ts,
            end_at=end_ts,
            headers_override=headers_override,
            cookies_override=cookies_override,
        )

        items: List[Dict[str, Any]] = []
        summary_counter = Counter()
        for raw in raw_items:
            normalized = normalize_calendar_item(raw, timezone_name=timezone)
            surprise = classify_surprise(normalized.get("actual"), normalized.get("forecast"))
            normalized["surprise"] = surprise
            items.append(normalized)
            summary_counter[surprise] += 1

        items.sort(key=lambda x: x["publish_at"])

        return {
            "route": route,
            "lookback_days": lookback_days,
            "count": len(items),
            "surprise_summary": {
                "above": summary_counter.get("above", 0),
                "inline": summary_counter.get("inline", 0),
                "below": summary_counter.get("below", 0),
                "unknown": summary_counter.get("unknown", 0),
            },
            "items": items,
        }

    def get_event_price_impact(
        self,
        route: str,
        end_at: Any,
        lookback_days: int,
        symbol: str,
        windows: Optional[List[str]] = None,
        timezone: str = "UTC",
        headers_override: Optional[Dict[str, str]] = None,
        cookies_override: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        history = self.get_related_event_history(
            route=route,
            end_at=end_at,
            lookback_days=lookback_days,
            timezone=timezone,
            headers_override=headers_override,
            cookies_override=cookies_override,
        )

        window_specs = default_windows()
        selected_windows = windows or list(window_specs.keys())

        for name in selected_windows:
            if name not in window_specs:
                raise ValueError(f"不支持的窗口: {name}")

        # 聚合统计容器。
        agg_returns: Dict[str, List[float]] = {name: [] for name in selected_windows}
        agg_ranges: Dict[str, List[float]] = {name: [] for name in selected_windows}
        agg_direction: Dict[str, Counter] = {name: Counter() for name in selected_windows}

        impacted_events: List[Dict[str, Any]] = []
        interval_seconds_map = {
            "MI1": 60,
            "MI15": 900,
            "MI30": 1800,
            "H1": 3600,
            "H4": 14400,
            "D1": 86400,
            "W1": 604800,
        }

        for event in history["items"]:
            publish_at = int(event["publish_at"])
            event_impacts: Dict[str, Any] = {}

            for window_name in selected_windows:
                spec = window_specs[window_name]
                interval = spec["interval"]
                window_seconds = spec["seconds"]
                target_ts = publish_at + window_seconds
                anchor_ts = target_ts + interval_seconds_map.get(interval, 60)

                raw_klines = self.client.get_klines(
                    symbol=symbol,
                    interval=interval,
                    anchor_timestamp=anchor_ts,
                    size=-int(spec["size"]),
                    headers_override=headers_override,
                    cookies_override=cookies_override,
                )

                impact = compute_window_impact(
                    raw_klines=raw_klines,
                    event_ts=publish_at,
                    target_ts=target_ts,
                )

                if impact is not None:
                    agg_returns[window_name].append(float(impact["return_pct"]))
                    agg_ranges[window_name].append(float(impact["range_pct"]))
                    agg_direction[window_name][impact["direction"]] += 1

                event_impacts[window_name] = impact

            enriched_event = dict(event)
            enriched_event["impacts"] = event_impacts
            impacted_events.append(enriched_event)

        summary: Dict[str, Any] = {}
        for window_name in selected_windows:
            summary[window_name] = {
                "return_pct": summarize_window_impacts(agg_returns[window_name]),
                "range_pct": summarize_window_impacts(agg_ranges[window_name]),
                "direction": {
                    "up": agg_direction[window_name].get("up", 0),
                    "down": agg_direction[window_name].get("down", 0),
                    "flat": agg_direction[window_name].get("flat", 0),
                },
            }

        return {
            "route": route,
            "symbol": symbol,
            "lookback_days": lookback_days,
            "windows": selected_windows,
            "count": len(impacted_events),
            "summary": summary,
            "items": impacted_events,
        }
