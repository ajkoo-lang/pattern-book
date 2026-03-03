"""JSON 파일 I/O - atomic write 지원."""

import json
import os
import tempfile
from pathlib import Path

from config import (
    CATEGORIES_FILE,
    DATA_DIR,
    PATTERNS_FILE,
    PLANS_FILE,
    VIDEOS_FILE,
    DEFAULT_CONTENT_FIELDS,
    DEFAULT_CONTENT_TYPES,
    DEFAULT_PATTERNS,
)


def ensure_data_dir():
    """data/ 디렉토리 및 기본 스키마 JSON 자동 생성."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not CATEGORIES_FILE.exists():
        write_json(CATEGORIES_FILE, {
            "content_types": DEFAULT_CONTENT_TYPES,
            "content_fields": DEFAULT_CONTENT_FIELDS,
        })

    if not PATTERNS_FILE.exists():
        write_json(PATTERNS_FILE, DEFAULT_PATTERNS)

    if not VIDEOS_FILE.exists():
        write_json(VIDEOS_FILE, [])

    if not PLANS_FILE.exists():
        write_json(PLANS_FILE, [])


def read_json(path: Path) -> dict | list:
    """JSON 파일 읽기."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: dict | list):
    """JSON 파일 쓰기 (atomic write: .tmp → rename)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        dir=path.parent, suffix=".tmp", prefix=path.stem
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except Exception:
        os.unlink(tmp_path)
        raise
