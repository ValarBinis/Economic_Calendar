import requests
import pandas as pd
from fake_headers import Headers

def tradingkey_forex_data(symbol: str, interval: str, size: int) -> pd.DataFrame:
    """
    从TradingKey获取外汇数据，返回DataFrame格式，包含OHLC。
    :param symbol: 货币对，如"EURUSD"
    :param interval: 获取的时间周期，可选值："MI1"、"MI15"、"MI30"、"H1"、"H4"、"D1"、"W1"
    :param size: 获取多少根K线数据，最大值为1000
    :return: DataFrame格式的外汇数据，包含open、high、low、close
    example:
    df = tradingkey_forex_data("EURUSD", "H1", 1000)
    """
    mother_url = "https://api.tradingkey.com/quotes/instruments/klines"
    header = Headers(browser="chrome", os="windows").generate()
    params = {
        "symbol": symbol,
        "interval": interval,
        "datetime": "2175436800",
        "size": str(-size)
    }

    # 数据获取
    response = requests.get(mother_url, headers=header, params=params)
    data = response.json()
    dataList = data["value"]["dataList"]

    # 数据清洗
    data_df = pd.DataFrame(dataList)
    data_df['datetime'] = pd.to_datetime(data_df['datetime'], utc=True)
    data_df['datetime'] = data_df['datetime'].dt.tz_convert('Asia/Shanghai').dt.tz_localize(None)
    data_df = data_df.set_index('datetime')

    return data_df


