"""영상 분석 API - 백그라운드 태스크 기반."""

import os
import threading
import uuid
from datetime import datetime
from pathlib import Path

from flask import Blueprint, jsonify, request

from config import VIDEOS_DIR
from modules.downloader import download_video
from modules.preprocessor import video_to_base64
from modules.analyzer import analyze_video
from modules.pattern_manager import (
    load_patterns,
    apply_analysis_patterns,
    save_patterns,
    save_video_record,
)
from modules.category_manager import (
    load_categories,
    save_categories,
    add_content_type,
    add_content_field,
)

analysis_bp = Blueprint("analysis", __name__)

# 인메모리 태스크 저장소
TASKS: dict[str, dict] = {}


def _run_analysis(task_id: str, video_path: Path = None, url: str = None):
    """백그라운드 분석 실행."""
    task = TASKS[task_id]
    try:
        # 다운로드 (URL인 경우)
        if url:
            task["status"] = "downloading"
            info = download_video(url)
            video_path = info["video_path"]
            task["video_info"] = info
        else:
            task["video_info"] = {
                "video_path": str(video_path),
                "platform": "upload",
                "title": video_path.stem,
                "duration": 0,
                "uploader": "",
                "url": "",
                "video_id": "",
            }

        # 인코딩
        task["status"] = "encoding"
        video_b64 = video_to_base64(video_path)

        # 분석
        task["status"] = "analyzing"
        categories = load_categories()
        patterns = load_patterns()
        result = analyze_video(video_b64, categories, patterns)

        task["status"] = "done"
        task["result"] = result

    except Exception as e:
        task["status"] = "error"
        task["error"] = str(e)


@analysis_bp.route("/api/analysis/start-url", methods=["POST"])
def start_url_analysis():
    data = request.get_json()
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "URL이 필요합니다"}), 400

    task_id = str(uuid.uuid4())[:8]
    TASKS[task_id] = {"status": "queued", "created": datetime.now().isoformat()}

    t = threading.Thread(target=_run_analysis, args=(task_id,), kwargs={"url": url})
    t.daemon = True
    t.start()

    return jsonify({"task_id": task_id})


@analysis_bp.route("/api/analysis/start-upload", methods=["POST"])
def start_upload_analysis():
    if "file" not in request.files:
        return jsonify({"error": "파일이 필요합니다"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "파일이 필요합니다"}), 400

    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    save_path = VIDEOS_DIR / file.filename
    file.save(save_path)

    task_id = str(uuid.uuid4())[:8]
    TASKS[task_id] = {"status": "queued", "created": datetime.now().isoformat()}

    t = threading.Thread(
        target=_run_analysis, args=(task_id,), kwargs={"video_path": save_path}
    )
    t.daemon = True
    t.start()

    return jsonify({"task_id": task_id})


@analysis_bp.route("/api/analysis/status/<task_id>")
def get_task_status(task_id):
    task = TASKS.get(task_id)
    if not task:
        return jsonify({"error": "태스크를 찾을 수 없습니다"}), 404

    resp = {"status": task["status"]}
    if task["status"] == "done":
        resp["result"] = task["result"]
        resp["video_info"] = task["video_info"]
    elif task["status"] == "error":
        resp["error"] = task.get("error", "알 수 없는 오류")

    return jsonify(resp)


@analysis_bp.route("/api/analysis/save", methods=["POST"])
def save_analysis():
    data = request.get_json()
    result = data.get("result")
    video_info = data.get("video_info")
    confirmed_new = data.get("confirmed_new", {})

    if not result or not video_info:
        return jsonify({"error": "분석 결과와 영상 정보가 필요합니다"}), 400

    # 카테고리 업데이트
    categories = load_categories()
    cls = result.get("classification", {})
    if cls.get("new_type"):
        categories = add_content_type(categories, cls["new_type"])
        save_categories(categories)
    if cls.get("new_field"):
        categories = add_content_field(categories, cls["new_field"])
        save_categories(categories)

    # 패턴 업데이트
    patterns = load_patterns()
    patterns = apply_analysis_patterns(patterns, result, confirmed_new)
    save_patterns(patterns)

    # 영상 기록 저장
    record = {
        "video_file": str(video_info.get("video_path", "")),
        "url": video_info.get("url", ""),
        "video_id": video_info.get("video_id", ""),
        "title": video_info.get("title", ""),
        "platform": video_info.get("platform", ""),
        "duration": video_info.get("duration", 0),
        "uploader": video_info.get("uploader", ""),
        "content_type": cls.get("content_type", ""),
        "content_field": cls.get("content_field", ""),
        "summary": cls.get("summary", ""),
        "hook": result.get("patterns", {}).get("hook", {}),
        "development": result.get("patterns", {}).get("development", {}),
        "cta": result.get("patterns", {}).get("cta", {}),
        "key_expressions": result.get("key_expressions", []),
        "analysis_note": result.get("patterns", {}).get("analysis_note", ""),
        "analyzed_at": datetime.now().isoformat(),
    }
    save_video_record(record)

    return jsonify({"ok": True})
