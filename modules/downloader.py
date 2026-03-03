"""yt-dlp 기반 영상 다운로드 → videos/ 폴더에 영구 저장."""

import json
import re
import subprocess
from pathlib import Path

from config import MAX_VIDEO_HEIGHT, VIDEOS_DIR


def detect_platform(url: str) -> str:
    """URL에서 플랫폼 자동 식별."""
    url_lower = url.lower()
    if "youtube.com" in url_lower or "youtu.be" in url_lower:
        return "youtube"
    elif "tiktok.com" in url_lower:
        return "tiktok"
    elif "instagram.com" in url_lower:
        return "instagram"
    return "unknown"


def download_video(url: str) -> dict:
    """영상 다운로드 → videos/ 폴더에 저장, 메타데이터 반환."""
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    platform = detect_platform(url)

    # 메타데이터 가져오기
    meta_cmd = [
        "yt-dlp",
        "--dump-json",
        "--no-download",
    ]
    # Instagram은 쿠키 필요
    if platform == "instagram":
        meta_cmd += ["--cookies-from-browser", "chrome"]
    meta_cmd.append(url)
    result = subprocess.run(
        meta_cmd, capture_output=True, text=True, timeout=60
    )
    if result.returncode != 0:
        raise RuntimeError(f"메타데이터 가져오기 실패: {result.stderr.strip()}")

    meta = json.loads(result.stdout)
    video_id = meta.get("id", "unknown")
    title = meta.get("title", "untitled")
    duration = meta.get("duration", 0)
    uploader = meta.get("uploader", "unknown")

    safe_id = re.sub(r'[^\w\-]', '_', video_id)
    video_path = VIDEOS_DIR / f"{safe_id}.mp4"

    # 이미 다운로드된 영상이면 스킵
    if video_path.exists():
        return {
            "video_path": video_path,
            "platform": platform,
            "title": title,
            "duration": duration,
            "uploader": uploader,
            "url": url,
            "video_id": video_id,
            "already_exists": True,
        }

    download_cmd = [
        "yt-dlp",
        "-f", f"bestvideo[height<={MAX_VIDEO_HEIGHT}]+bestaudio/best[height<={MAX_VIDEO_HEIGHT}]",
        "--merge-output-format", "mp4",
        "-o", str(video_path),
        "--no-playlist",
    ]
    if platform == "instagram":
        download_cmd += ["--cookies-from-browser", "chrome"]
    download_cmd.append(url)
    result = subprocess.run(
        download_cmd, capture_output=True, text=True, timeout=300
    )
    if result.returncode != 0:
        raise RuntimeError(f"영상 다운로드 실패: {result.stderr.strip()}")

    return {
        "video_path": video_path,
        "platform": platform,
        "title": title,
        "duration": duration,
        "uploader": uploader,
        "url": url,
        "video_id": video_id,
        "already_exists": False,
    }
