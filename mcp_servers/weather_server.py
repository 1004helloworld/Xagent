# /Users/chailingxiang/Desktop/vs-nanobot/Xagent/mcp_servers/weather_server.py

#
# 启动方式（手动测）：
#     python /Users/chailingxiang/Desktop/vs-nanobot/Xagent/mcp_servers/weather_server.py
# 但你**几乎不会**这样手动启动它——
# Xagent 会通过 stdio 在背后自动拉起这个进程。

from mcp.server.fastmcp import FastMCP

# ① 创建 MCP server 实例。name 是 server 的自我介绍，client 握手时能看到。
mcp = FastMCP("weather-server")

# ② 写死的"天气数据库"——真实场景请接气象 API
_FAKE_WEATHER = {
    "北京": {"condition": "晴", "temp_low": 18, "temp_high": 25, "aqi": 80},
    "上海": {"condition": "多云", "temp_low": 20, "temp_high": 27, "aqi": 55},
    "广州": {"condition": "雷阵雨", "temp_low": 24, "temp_high": 30, "aqi": 40},
    "深圳": {"condition": "阵雨", "temp_low": 23, "temp_high": 29, "aqi": 45},
    "杭州": {"condition": "阴", "temp_low": 19, "temp_high": 24, "aqi": 65},
    "成都": {"condition": "小雨", "temp_low": 16, "temp_high": 21, "aqi": 90},
}


# ③ 用 @mcp.tool() 装饰器登记一个工具
#    —— 看起来是不是和我们自己写的 @tool 装饰器**惊人地像**？
#    这就是协议标准化的好处：从 LLM 视角，**两边长得几乎一样**。
@mcp.tool()
def get_weather(city: str) -> dict:
    """查询指定城市今天的天气。

    Args:
        city: 中文城市名，例如 "北京" "上海"

    Returns:
        包含 condition（天气状况）、temp_low/temp_high（最低/最高气温摄氏度）、
        aqi（空气质量指数，0~500，越小越好）的字典。未收录城市返回 found=False。
    """
    data = _FAKE_WEATHER.get(city)
    if data is None:
        return {"found": False, "message": f"未收录城市：{city}"}
    return {
        "found": True,
        "city": city,
        **data,
    }


@mcp.tool()
def is_outdoor_run_ok(city: str) -> dict:
    """根据当前天气判断今天是否适合户外跑步。

    Args:
        city: 中文城市名。

    Returns:
        ok（bool，是否适合）+ reason（一句话原因）。
    """
    data = _FAKE_WEATHER.get(city)
    if data is None:
        return {"ok": False, "reason": f"未收录城市：{city}，无法判断"}

    bad_conditions = {"雷阵雨", "暴雨", "大雨"}
    if data["condition"] in bad_conditions:
        return {"ok": False, "reason": f"{city} 今天{data['condition']}，建议改室内"}
    if data["aqi"] > 100:
        return {"ok": False, "reason": f"{city} 今天 AQI={data['aqi']}，空气差不建议户外"}
    if data["temp_high"] > 32:
        return {"ok": False, "reason": f"{city} 今天最高 {data['temp_high']}°C 太热"}
    return {
        "ok": True,
        "reason": f"{city} 今天 {data['condition']}, {data['temp_low']}-{data['temp_high']}°C, AQI={data['aqi']}",
    }


# ④ 入口：以 stdio 方式跑 server
#    "stdio" = 从 stdin 读 JSON-RPC 请求、向 stdout 写 JSON-RPC 响应
if __name__ == "__main__":
    mcp.run(transport="stdio")