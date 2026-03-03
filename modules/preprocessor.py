"""영상 파일 전처리 - base64 인코딩."""

import base64
from pathlib import Path


def video_to_base64(video_path: Path) -> str:
    """MP4 영상 파일을 base64 문자열로 인코딩."""
    with open(video_path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")
