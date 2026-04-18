"""用户配置持久化 — 读写 prefs.json"""

import json
import os
from pathlib import Path

PREFS_FILE = os.getenv("PREFS_FILE", "/tmp/daily_prefs.json")


def load_prefs() -> dict:
    """从 JSON 文件加载用户配置。"""
    try:
        with open(PREFS_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_prefs(prefs: dict) -> None:
    """保存用户配置到 JSON 文件。"""
    with open(PREFS_FILE, "w") as f:
        json.dump(prefs, f, ensure_ascii=False, indent=2)


def get_prefs() -> dict:
    """读取当前配置（兼容 main.py 的 current_prefs）。"""
    return load_prefs()


def update_prefs(updates: dict) -> dict:
    """部分更新配置，只写入变化的字段。"""
    prefs = load_prefs()
    prefs.update(updates)
    save_prefs(prefs)
    return prefs
