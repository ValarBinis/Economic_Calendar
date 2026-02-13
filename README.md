# Economic Calendar MCP

基于 TradingKey API 的外汇经济日历 MCP 服务，已实现以下能力：

1. 获取经济数据发布日历（`DATA`）
2. 获取经济假期日历（`HOLIDAY`）
3. 获取同类经济事件历史表现（`actual vs forecast`：低于/符合/超预期）
4. 获取同类事件历史价格影响（`5m/30m/1h/4h/1d/5d`）

## 项目结构

- `Economic_Calendar.py`：MCP 服务入口（FastMCP）
- `services.py`：业务服务层
- `tradingkey_client.py`：TradingKey API 客户端
- `calendar_utils.py`：时间/分类/价格影响计算工具
- `cache_store.py`：短 TTL 缓存（文件优先，失败降级内存）
- `config.py`：配置读取与默认参数
- `tests/`：测试与测试报告
- `plan/`：计划文档

## 环境准备（按项目要求）

```powershell
cd D:\Coding\MCP\Forex_Markets_Analysis\Economic_Calendar
uv venv
uv pip install -r requirements.txt
```

## 配置

1. 复制 `.env.example` 为 `.env`
2. 更新 `TRADINGKEY_HEADERS_JSON` 与 `TRADINGKEY_COOKIES_JSON` 为有效参数

关键配置项：

- `TRADINGKEY_DEFAULT_SYMBOL`：默认价格影响货币对（默认 `USDCNH`）
- `TRADINGKEY_CACHE_TTL_SECONDS`：缓存TTL（秒）
- `MCP_TRANSPORT`：传输方式（本项目默认 `sse`）
- `MCP_SERVER_HOST` / `MCP_SERVER_PORT`：HTTP/SSE监听地址

## 启动 MCP（HTTP/SSE）

```powershell
uv run Economic_Calendar.py
```

## MCP 服务器配置

以下配置可直接用于 MCP Client（如 Claude Desktop）连接本项目。

```json
{
  "mcpServers": {
    "economic_calendar": {
      "command": "uv",
      "args": ["run", "Economic_Calendar.py"]
    }
  }
}
```

## 服务配置（魔塔社区）

如果你在魔塔社区通过 README 自动解析创建 MCP 服务，建议保留以下配置块（可被识别为服务配置模板）：

```json
{
  "mcpServers": {
    "economic_calendar": {
      "command": "uv",
      "args": ["run", "Economic_Calendar.py"],
      "env": {
        "MCP_TRANSPORT": "sse",
        "MCP_SERVER_HOST": "0.0.0.0",
        "MCP_SERVER_PORT": "8000",
        "TRADINGKEY_DEFAULT_SYMBOL": "USDCNH",
        "TRADINGKEY_TIMEOUT_SECONDS": "20",
        "TRADINGKEY_CACHE_TTL_SECONDS": "300",
        "TRADINGKEY_HEADERS_JSON": "{\"accept\":\"application/json, text/plain, */*\",\"x-metadata-locale\":\"en-US\"}",
        "TRADINGKEY_COOKIES_JSON": "{\"_clck\":\"<your_cookie>\",\"_ga\":\"<your_cookie>\"}"
      }
    }
  }
}
```

如果你使用托管后的 HTTP/SSE 地址（而不是本地 `command` 启动），可使用：

```json
{
  "mcpServers": {
    "economic_calendar": {
      "url": "https://<your-host>/sse"
    }
  }
}
```

## MCP Tools

1. `tool_get_economic_calendar`
- 参数：`start_at`, `end_at`, `timezone?`, `level?`, `country_code?`, `event_type?`
- 返回：经济数据事件列表

2. `tool_get_holiday_calendar`
- 参数：`start_at`, `end_at`, `timezone?`, `country_code?`
- 返回：假期事件列表 + 银行暂停营业风险提示

3. `tool_get_related_event_history`
- 参数：`route`, `end_at`, `lookback_days?`, `timezone?`
- 返回：同类历史事件 + `above/inline/below/unknown`

4. `tool_get_event_price_impact`
- 参数：`route`, `end_at`, `lookback_days?`, `symbol?`, `windows?`, `timezone?`
- 返回：每次事件在各窗口的方向、收益、波动，以及聚合统计

## 说明

- 缓存策略：在线优先；若托管环境磁盘不可写，自动降级为内存缓存。
- 分类规则固定为 `actual vs forecast`。
- 若用户指定 `symbol`，则价格影响按该货币对计算；未指定时使用默认 `USDCNH`。

## 测试

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

测试目的与结果见：
- `tests/TEST_PLAN.md`
- `tests/TEST_REPORT.md`
