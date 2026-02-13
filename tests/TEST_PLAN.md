# 测试计划

## 目标
- 验证核心工具函数在无网络条件下可稳定运行。
- 验证四个能力接口的输出结构符合设计。
- 验证价格影响计算与历史表现分类逻辑正确。

## 用例范围
1. `tests/test_calendar_utils.py`
- 时间戳转换
- actual vs forecast 分类
- 窗口收益与波动计算
- 聚合统计

2. `tests/test_services.py`
- 经济数据日历
- 假期日历
- 同类历史表现
- 历史价格影响

3. `tests/test_entry_wrappers.py`
- MCP入口包装函数统一返回`ok/data`结构

## 执行命令
```powershell
python -m unittest discover -s tests -p "test_*.py"
```
