"""
开灯脚本 - 控制两盏 Mesh 灯泡 (米家客厅灯) 打开。

依赖: /Users/luy/AI_project/mijia-api 虚拟环境中的 mijiaAPI 包。
使用方式:
    cd /Users/luy/AI_project/mijia-api && uv run python /Users/luy/AI_project/opendoor/opendoor_service/light_on.py
"""

import sys
import json
from pathlib import Path
from typing import Any

# 添加 mijia-api 项目路径以便导入
_MIJIA_PROJECT = Path("/Users/luy/AI_project/mijia-api/myproject")
sys.path.insert(0, str(_MIJIA_PROJECT))

from device_config import load_home_device_names
from light import control_device, response_success, response_fail


def light_on(device_name: str | None = None) -> dict[str, Any]:
    """
    打开指定设备或所有已配置的设备。

    Args:
        device_name: 米家 APP 中的设备名称。
                     若为 None，则打开所有在 home_devices.json 中配置的设备。

    Returns:
        返回控制结果字典 (code, message, data)。
    """
    if device_name:
        # 打开指定设备
        result = control_device("on", device_name)
        return result

    # 打开所有已配置设备
    device_names = load_home_device_names()
    done: list[str] = []
    for name in device_names:
        result = control_device("on", name)
        if result["code"] == -1:
            return result
        if result["code"] != 200:
            prefix = f"已操作: {', '.join(done)}; " if done else ""
            return response_fail(f"{prefix}{name}: {result['message']}")
        done.append(name)

    return response_success(f"已打开: {'、'.join(done)}")


def main() -> int:
    """CLI 入口, 供外部脚本调用。"""
    target = sys.argv[1] if len(sys.argv) > 1 else None
    result = light_on(target)

    print(json.dumps(result, ensure_ascii=False))

    if result["code"] == 200:
        return 0
    if result["code"] == -1:
        return 2  # 需扫码认证
    return 1


if __name__ == "__main__":
    sys.exit(main())
