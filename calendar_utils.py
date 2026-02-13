import datetime as dt
import statistics
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union
from zoneinfo import ZoneInfo


DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def timestamp_switch(date_input: Union[str, int, float]) -> Union[int, str, None]:
    """兼容旧接口：字符串转时间戳，或时间戳转字符串。"""
    if isinstance(date_input, str):
        parsed = dt.datetime.strptime(date_input, DATE_FORMAT)
        return int(parsed.replace(tzinfo=dt.timezone.utc).timestamp())

    if isinstance(date_input, (int, float)):
        return dt.datetime.fromtimestamp(float(date_input), tz=dt.timezone.utc).strftime(DATE_FORMAT)

    raise TypeError(f"不支持的输入类型: {type(date_input)}")


def to_unix_timestamp(value: Union[str, int, float]) -> int:
    """将字符串或数值统一转换为秒级时间戳。"""
    if isinstance(value, str):
        parsed = dt.datetime.strptime(value, DATE_FORMAT)
        return int(parsed.replace(tzinfo=dt.timezone.utc).timestamp())

    if isinstance(value, (int, float)):
        v = int(value)
        # 若是毫秒时间戳，则转换为秒。
        if v > 10_000_000_000:
            return v // 1000
        return v

    raise TypeError(f"不支持的时间类型: {type(value)}")


def to_datetime_string(timestamp: Union[int, float], timezone_name: str = "UTC") -> str:
    """将秒级时间戳转换为指定时区字符串。"""
    ts = to_unix_timestamp(timestamp)
    tz = ZoneInfo(timezone_name)
    return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).astimezone(tz).strftime(DATE_FORMAT)


def parse_float(value: Any) -> Optional[float]:
    """把字符串数字安全转换为 float，不可解析返回 None。"""
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        cleaned = value.replace(",", "").replace("%", "").strip()
        if cleaned == "":
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None

    return None


def classify_surprise(actual: Any, forecast: Any) -> str:
    """根据 actual vs forecast 分类历史表现。"""
    actual_num = parse_float(actual)
    forecast_num = parse_float(forecast)

    if actual_num is None or forecast_num is None:
        return "unknown"
    if actual_num > forecast_num:
        return "above"
    if actual_num < forecast_num:
        return "below"
    return "inline"


def normalize_calendar_item(item: Dict[str, Any], timezone_name: str = "UTC") -> Dict[str, Any]:
    """将 TradingKey 事件数据标准化为统一输出结构。"""
    publish_at = to_unix_timestamp(item.get("publishAt", 0))
    return {
        "route": item.get("route", ""),
        "publish_at": publish_at,
        "publish_at_text": to_datetime_string(publish_at, timezone_name=timezone_name),
        "currency": item.get("currency", ""),
        "title": item.get("title", ""),
        "content": item.get("content", ""),
        "level": item.get("level", ""),
        "previous": item.get("previous", ""),
        "forecast": item.get("forecast", ""),
        "actual": item.get("actual", ""),
        "potency_symbol": item.get("potencySymbol", ""),
    }


def _find_bar_indices(
    bars: List[Dict[str, Any]],
    event_ts: int,
    target_ts: int,
) -> Optional[Tuple[int, int]]:
    """从K线序列中找出事件基准点与目标窗口终点索引。"""
    if not bars:
        return None

    timestamps = [int(b["datetime"]) for b in bars]

    base_index = None
    target_index = None

    for idx, ts in enumerate(timestamps):
        if ts <= event_ts:
            base_index = idx
        if ts <= target_ts:
            target_index = idx

    if base_index is None:
        base_index = 0
    if target_index is None:
        target_index = len(timestamps) - 1

    if target_index < base_index:
        return None

    return base_index, target_index


def compute_window_impact(
    raw_klines: Iterable[Dict[str, Any]],
    event_ts: int,
    target_ts: int,
    flat_threshold: float = 1e-5,
) -> Optional[Dict[str, Any]]:
    """计算事件窗口的收益率与波动率。"""
    bars: List[Dict[str, Any]] = []
    for row in raw_klines:
        ts = to_unix_timestamp(row.get("datetime", 0))
        close_price = parse_float(row.get("close"))
        high_price = parse_float(row.get("high"))
        low_price = parse_float(row.get("low"))
        if close_price is None or high_price is None or low_price is None:
            continue
        bars.append(
            {
                "datetime": ts,
                "close": close_price,
                "high": high_price,
                "low": low_price,
            }
        )

    bars.sort(key=lambda x: x["datetime"])
    idx_pair = _find_bar_indices(bars, event_ts=event_ts, target_ts=target_ts)
    if not idx_pair:
        return None

    base_idx, target_idx = idx_pair
    base_price = bars[base_idx]["close"]
    target_price = bars[target_idx]["close"]
    if base_price <= 0:
        return None

    window_bars = bars[base_idx : target_idx + 1]
    window_high = max(b["high"] for b in window_bars)
    window_low = min(b["low"] for b in window_bars)

    return_pct = (target_price - base_price) / base_price
    range_pct = (window_high - window_low) / base_price

    if return_pct > flat_threshold:
        direction = "up"
    elif return_pct < -flat_threshold:
        direction = "down"
    else:
        direction = "flat"

    return {
        "base_price": base_price,
        "target_price": target_price,
        "return_pct": round(return_pct, 6),
        "range_pct": round(range_pct, 6),
        "direction": direction,
    }


def summarize_window_impacts(values: List[float]) -> Dict[str, Optional[float]]:
    """对窗口收益/波动样本做基础统计。"""
    if not values:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "p25": None,
            "p75": None,
        }

    sorted_values = sorted(values)
    p25_idx = max(0, int((len(sorted_values) - 1) * 0.25))
    p75_idx = max(0, int((len(sorted_values) - 1) * 0.75))

    return {
        "count": len(values),
        "mean": round(statistics.fmean(values), 6),
        "median": round(statistics.median(values), 6),
        "p25": round(sorted_values[p25_idx], 6),
        "p75": round(sorted_values[p75_idx], 6),
    }


def default_windows() -> Dict[str, Dict[str, int]]:
    """定义价格影响窗口以及推荐K线粒度。"""
    return {
        "5m": {"seconds": 5 * 60, "interval": "MI1", "size": 90},
        "30m": {"seconds": 30 * 60, "interval": "MI1", "size": 160},
        "1h": {"seconds": 60 * 60, "interval": "MI1", "size": 260},
        "4h": {"seconds": 4 * 60 * 60, "interval": "MI15", "size": 220},
        "1d": {"seconds": 24 * 60 * 60, "interval": "H1", "size": 120},
        "5d": {"seconds": 5 * 24 * 60 * 60, "interval": "H1", "size": 320},
    }
