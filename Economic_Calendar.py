"""经济日历MCP服务入口。

功能:
1. 获取经济数据发布日历
2. 获取经济假期日历
3. 获取同类经济事件历史表现
4. 获取同类经济事件历史价格影响
"""

from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from cache_store import TTLCacheStore
from config import TradingKeyConfig
from services import EconomicCalendarService
from tradingkey_client import TradingKeyAPIError, TradingKeyClient

load_dotenv()


def build_service() -> EconomicCalendarService:
    """构建服务实例，便于测试时替换依赖。"""
    cfg = TradingKeyConfig.from_env()
    cache = TTLCacheStore(cache_dir=".cache/tradingkey", ttl_seconds=cfg.cache_ttl_seconds)
    client = TradingKeyClient(config=cfg, cache=cache)
    return EconomicCalendarService(client=client)


SERVICE = build_service()
CONFIG = TradingKeyConfig.from_env()


def _tool_error(message: str) -> Dict[str, Any]:
    """统一工具错误返回结构。"""
    return {
        "ok": False,
        "error": message,
    }


def get_economic_calendar(
    start_at: Any,
    end_at: Any,
    timezone: str = "UTC",
    level: str = "",
    country_code: str = "",
    event_type: str = "",
    headers_override: Optional[Dict[str, str]] = None,
    cookies_override: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """获取经济数据发布日历。"""
    try:
        result = SERVICE.get_economic_calendar(
            start_at=start_at,
            end_at=end_at,
            timezone=timezone,
            level=level,
            country_code=country_code,
            event_type=event_type,
            headers_override=headers_override,
            cookies_override=cookies_override,
        )
        return {"ok": True, "data": result}
    except (ValueError, TypeError, TradingKeyAPIError) as exc:
        return _tool_error(str(exc))


def get_holiday_calendar(
    start_at: Any,
    end_at: Any,
    timezone: str = "UTC",
    country_code: str = "",
    headers_override: Optional[Dict[str, str]] = None,
    cookies_override: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """获取经济假期日历（银行暂停营业提示）。"""
    try:
        result = SERVICE.get_holiday_calendar(
            start_at=start_at,
            end_at=end_at,
            timezone=timezone,
            country_code=country_code,
            headers_override=headers_override,
            cookies_override=cookies_override,
        )
        return {"ok": True, "data": result}
    except (ValueError, TypeError, TradingKeyAPIError) as exc:
        return _tool_error(str(exc))


def get_related_event_history(
    route: str,
    end_at: Any,
    lookback_days: int = 365,
    timezone: str = "UTC",
    headers_override: Optional[Dict[str, str]] = None,
    cookies_override: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """获取同类经济事件历史，并输出低于/符合/超预期分类。"""
    try:
        result = SERVICE.get_related_event_history(
            route=route,
            end_at=end_at,
            lookback_days=lookback_days,
            timezone=timezone,
            headers_override=headers_override,
            cookies_override=cookies_override,
        )
        return {"ok": True, "data": result}
    except (ValueError, TypeError, TradingKeyAPIError) as exc:
        return _tool_error(str(exc))


def get_event_price_impact(
    route: str,
    end_at: Any,
    lookback_days: int = 365,
    symbol: str = "",
    windows: Optional[List[str]] = None,
    timezone: str = "UTC",
    headers_override: Optional[Dict[str, str]] = None,
    cookies_override: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """获取同类事件历史时的价格影响（5m,30m,1h,4h,1d,5d）。"""
    try:
        symbol_value = symbol or CONFIG.default_symbol
        result = SERVICE.get_event_price_impact(
            route=route,
            end_at=end_at,
            lookback_days=lookback_days,
            symbol=symbol_value,
            windows=windows,
            timezone=timezone,
            headers_override=headers_override,
            cookies_override=cookies_override,
        )
        return {"ok": True, "data": result}
    except (ValueError, TypeError, TradingKeyAPIError) as exc:
        return _tool_error(str(exc))


# 保留兼容函数名，便于旧脚本平滑迁移。
def calendar_data_analysis(calendar_json: Dict[str, Any]) -> Optional[Dict[str, Dict[str, Any]]]:
    """兼容旧接口：提取value.list并按publishAt重组。"""
    raw_list = calendar_json.get("value", {}).get("list")
    if not isinstance(raw_list, list):
        return None

    result: Dict[str, Dict[str, Any]] = {}
    for item in raw_list:
        publish_at = str(item.get("publishAt", ""))
        result[publish_at] = {
            "currency": item.get("currency"),
            "route": item.get("route"),
            "level": item.get("level"),
            "previous": item.get("previous"),
            "forecast": item.get("forecast"),
            "actual": item.get("actual"),
            "title": item.get("title"),
            "content": item.get("content"),
        }
    return result


def _mount_mcp_tools() -> Any:
    """注册FastMCP工具。"""
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError(
            "未安装mcp依赖，请先执行: uv pip install -r requirements.txt"
        ) from exc

    mcp = FastMCP("EconomicCalendarMCP")

    @mcp.tool()
    def tool_get_economic_calendar(
        start_at: str,
        end_at: str,
        timezone: str = "UTC",
        level: str = "",
        country_code: str = "",
        event_type: str = "",
    ) -> Dict[str, Any]:
        """获取经济数据发布日历。"""
        return get_economic_calendar(
            start_at=start_at,
            end_at=end_at,
            timezone=timezone,
            level=level,
            country_code=country_code,
            event_type=event_type,
        )

    @mcp.tool()
    def tool_get_holiday_calendar(
        start_at: str,
        end_at: str,
        timezone: str = "UTC",
        country_code: str = "",
    ) -> Dict[str, Any]:
        """获取经济假期日历。"""
        return get_holiday_calendar(
            start_at=start_at,
            end_at=end_at,
            timezone=timezone,
            country_code=country_code,
        )

    @mcp.tool()
    def tool_get_related_event_history(
        route: str,
        end_at: str,
        lookback_days: int = 365,
        timezone: str = "UTC",
    ) -> Dict[str, Any]:
        """获取同类经济事件历史表现。"""
        return get_related_event_history(
            route=route,
            end_at=end_at,
            lookback_days=lookback_days,
            timezone=timezone,
        )

    @mcp.tool()
    def tool_get_event_price_impact(
        route: str,
        end_at: str,
        lookback_days: int = 365,
        symbol: str = "",
        windows: Optional[List[str]] = None,
        timezone: str = "UTC",
    ) -> Dict[str, Any]:
        """获取同类事件历史价格影响。"""
        return get_event_price_impact(
            route=route,
            end_at=end_at,
            lookback_days=lookback_days,
            symbol=symbol,
            windows=windows,
            timezone=timezone,
        )

    return mcp


def main() -> None:
    """启动MCP服务，默认使用HTTP/SSE模式。"""
    mcp = _mount_mcp_tools()
    run_kwargs: Dict[str, Any] = {"transport": CONFIG.transport}

    if CONFIG.transport == "sse":
        run_kwargs.update({"host": CONFIG.host, "port": CONFIG.port})

    try:
        mcp.run(**run_kwargs)
    except TypeError:
        # 兼容不同FastMCP版本的run签名差异。
        mcp.run(transport=CONFIG.transport)


if __name__ == "__main__":
    main()
