"""데이터 읽기 API - 영상/기획/패턴/카테고리/내보내기."""

import io
import json
import tempfile

from flask import Blueprint, jsonify, send_file

from modules.pattern_manager import (
    load_patterns,
    load_videos,
    load_plans,
    get_pattern_stats,
    delete_plan,
)
from modules.category_manager import load_categories

data_bp = Blueprint("data", __name__)


@data_bp.route("/api/videos")
def get_videos():
    videos = load_videos()
    return jsonify(videos)


@data_bp.route("/api/videos/<int:idx>")
def get_video(idx):
    videos = load_videos()
    if 0 <= idx < len(videos):
        return jsonify(videos[idx])
    return jsonify({"error": "영상을 찾을 수 없습니다"}), 404


@data_bp.route("/api/plans")
def get_plans():
    plans = load_plans()
    return jsonify(plans)


@data_bp.route("/api/plans/<int:idx>")
def get_plan(idx):
    plans = load_plans()
    if 0 <= idx < len(plans):
        return jsonify(plans[idx])
    return jsonify({"error": "기획을 찾을 수 없습니다"}), 404


@data_bp.route("/api/plans/<int:idx>", methods=["DELETE"])
def remove_plan(idx):
    try:
        delete_plan(idx)
        return jsonify({"ok": True})
    except (IndexError, Exception) as e:
        return jsonify({"error": str(e)}), 400


@data_bp.route("/api/patterns")
def get_patterns():
    patterns = load_patterns()
    stats = get_pattern_stats(patterns)
    return jsonify({"patterns": patterns, "stats": stats})


@data_bp.route("/api/categories")
def get_categories():
    categories = load_categories()
    return jsonify(categories)


@data_bp.route("/api/export/json")
def export_json():
    patterns = load_patterns()
    videos = load_videos()
    stats = get_pattern_stats(patterns)
    export_data = {
        "patterns": patterns,
        "statistics": stats,
        "total_videos_analyzed": len(videos),
    }
    buf = io.BytesIO()
    buf.write(json.dumps(export_data, ensure_ascii=False, indent=2).encode("utf-8"))
    buf.seek(0)
    return send_file(buf, mimetype="application/json", as_attachment=True,
                     download_name="pattern_book.json")


@data_bp.route("/api/export/markdown")
def export_markdown():
    patterns = load_patterns()
    videos = load_videos()
    stats = get_pattern_stats(patterns)

    lines = ["# 숏폼 콘텐츠 패턴북\n"]
    lines.append(f"분석된 영상: {len(videos)}개\n")

    for major, subcats in patterns.items():
        s = stats[major]
        lines.append(f"## {major} ({s['subcategories']}개 소항목, {s['templates']}개 템플릿)\n")
        for subcat, templates in subcats.items():
            lines.append(f"### {subcat}\n")
            for tmpl in templates:
                lines.append(f"- {tmpl}")
            lines.append("")

    if videos:
        lines.append("## 분석된 영상\n")
        lines.append("| # | 제목 | 플랫폼 | 유형 | 분야 |")
        lines.append("|---|------|--------|------|------|")
        for i, v in enumerate(videos, 1):
            title = v.get("title", "-")
            platform = v.get("platform", "-")
            ctype = v.get("content_type", "-")
            cfield = v.get("content_field", "-")
            lines.append(f"| {i} | {title} | {platform} | {ctype} | {cfield} |")

    buf = io.BytesIO()
    buf.write("\n".join(lines).encode("utf-8"))
    buf.seek(0)
    return send_file(buf, mimetype="text/markdown", as_attachment=True,
                     download_name="pattern_book.md")
