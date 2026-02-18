import re
import subprocess
import sys
from typing import Dict, Optional

from ..utils.logging import get_logger

logger = get_logger(__name__)


BSSID_PATTERN = re.compile(r"([0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5})")


def _run(command: list[str]) -> str:
    return subprocess.check_output(command, stderr=subprocess.STDOUT).decode("utf-8")


def _linux_bssid() -> Dict[str, Optional[str]]:
    try:
        output = _run(["iw", "dev"])
    except Exception as exc:
        logger.info("iw not available: %s", exc)
        return {"bssid": None, "interface": None, "note": "iw not available"}

    interfaces = []
    for line in output.splitlines():
        if "Interface" in line:
            interfaces.append(line.strip().split()[-1])

    for interface in interfaces:
        try:
            link = _run(["iw", "dev", interface, "link"])
        except Exception:
            continue
        match = BSSID_PATTERN.search(link)
        if match:
            return {"bssid": match.group(1), "interface": interface, "note": ""}

    return {"bssid": None, "interface": None, "note": "No Wi-Fi connection"}


def _windows_bssid() -> Dict[str, Optional[str]]:
    try:
        output = _run(["netsh", "wlan", "show", "interfaces"])
    except Exception as exc:
        logger.info("netsh failed: %s", exc)
        return {"bssid": None, "interface": None, "note": "netsh unavailable"}

    match = re.search(
        r"^\s*(?:AP\s+)?BSSID(?:\s+\d+)?\s*:\s*" + BSSID_PATTERN.pattern,
        output,
        re.M
    )
    if match:
        return {"bssid": match.group(1), "interface": None, "note": ""}
    state_match = re.search(r"^\s*State\s*:\s*(\w+)", output, re.M)
    if state_match and state_match.group(1).lower() == "connected":
        return {
            "bssid": None,
            "interface": None,
            "note": "Wi-Fi connected but BSSID not reported"
        }

    return {"bssid": None, "interface": None, "note": "No Wi-Fi connection"}


def get_connected_bssid() -> Dict[str, Optional[str]]:
    if sys.platform.startswith("linux"):
        return _linux_bssid()
    if sys.platform.startswith("win"):
        return _windows_bssid()
    return {"bssid": None, "interface": None, "note": "Unsupported OS"}
