"""XDeviceBridge USB discovery and native device connection."""
import json
import shutil
import subprocess

from maa.controller import IOSController
from maa.define import MaaIOSConnectionMethodEnum


def xdb(*args, stdin=None):
    binary = shutil.which("xdb")
    if not binary:
        raise RuntimeError("PATH 中未找到 xdb")
    result = subprocess.run([binary, *args], input=stdin, capture_output=True,
                            text=True, timeout=15, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "xdb 调用失败")
    return result.stdout


def devices():
    reply = json.loads(xdb("-d", "--json", "devices", "-l"))
    return [item["udid"] for item in reply["result"]["devices"]
            if any(c["transport"] == "usb" for c in item["candidates"])]


def game(udid, names):
    commands = [{"method": "connection.open", "params": {"udid": udid, "access": "read"}},
                {"method": "app.list", "params": {}}]
    output = xdb("-d", "rpc-shell", stdin="".join(json.dumps(c) + "\n" for c in commands))
    for line in output.splitlines():
        if not line.startswith("{"):
            continue
        response = json.loads(line)
        if not response.get("ok"):
            raise RuntimeError(str(response.get("error")))
        apps = response.get("result")
        if isinstance(apps, list):
            matches = [a for a in apps if a.get("name") in names]
            if len(matches) == 1:
                return matches[0]
    raise RuntimeError("设备上未唯一匹配到配置中的游戏名称")


def connect(udid, settings, raw, wait):
    if (settings["type"], settings["transport"]) != ("iOS", "usb"):
        raise ValueError("当前设备后端支持 iOS USB")
    controller = IOSController(udid, connection_method=MaaIOSConnectionMethodEnum.USB)
    configured = (controller.set_screenshot_use_raw_size(True) if raw else
                  controller.set_screenshot_target_short_side(settings["short_side"]))
    if not configured:
        raise RuntimeError("截图尺寸设置失败")
    wait(controller.post_connection())
    return controller
