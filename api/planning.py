"""영상 기획 API - 6단계 기획 위자드."""

from flask import Blueprint, jsonify, request

from modules.planner import (
    detect_content_type,
    find_matching_videos,
    generate_questions,
    generate_ai_questions,
    generate_plan,
    generate_storyboard,
)
from modules.pattern_manager import (
    load_patterns,
    load_videos,
    save_plan_record,
)

planning_bp = Blueprint("planning", __name__)


@planning_bp.route("/api/plan/detect-type", methods=["POST"])
def detect_type():
    data = request.get_json()
    idea = data.get("idea", "")
    content_type, content_field = detect_content_type(idea)
    return jsonify({"content_type": content_type, "content_field": content_field})


@planning_bp.route("/api/plan/matching-videos", methods=["POST"])
def matching_videos():
    data = request.get_json()
    idea = data.get("idea", "")
    videos = load_videos()
    matches = find_matching_videos(idea, videos)
    return jsonify(matches)


@planning_bp.route("/api/plan/questions", methods=["POST"])
def get_questions():
    data = request.get_json()
    idea = data.get("idea", "")
    content_type = data.get("content_type", "")
    questions = generate_questions(idea, content_type)
    return jsonify(questions)


@planning_bp.route("/api/plan/ai-questions", methods=["POST"])
def get_ai_questions():
    data = request.get_json()
    idea = data.get("idea", "")
    content_type = data.get("content_type", "")
    content_field = data.get("content_field", "")
    selected_refs = data.get("selected_refs", {})
    answers = data.get("answers", {})

    try:
        result = generate_ai_questions(
            idea, content_type, content_field, selected_refs, answers
        )
        return jsonify(result)
    except Exception as e:
        # AI 질문 생성 실패 시 빈 목록 반환 (선택적 단계이므로)
        return jsonify([])


@planning_bp.route("/api/plan/generate", methods=["POST"])
def gen_plan():
    data = request.get_json()
    idea = data.get("idea", "")
    selected_refs = data.get("selected_refs", {})
    answers = data.get("answers", {})
    ai_answers = data.get("ai_answers", {})
    content_type = data.get("content_type", "")
    content_field = data.get("content_field", "")

    patterns = load_patterns()
    videos = load_videos()

    try:
        plan_result = generate_plan(idea, selected_refs, answers, patterns, videos)
    except Exception as e:
        return jsonify({"error": f"기획안 생성 실패: {e}"}), 500

    try:
        storyboard = generate_storyboard(
            idea, content_type, content_field,
            selected_refs, answers, ai_answers,
            patterns, videos,
        )
    except Exception as e:
        return jsonify({"error": f"스토리보드 생성 실패: {e}"}), 500

    return jsonify({"plan": plan_result, "storyboard": storyboard})


@planning_bp.route("/api/plan/save", methods=["POST"])
def save_plan():
    data = request.get_json()
    record = data.get("record")
    if not record:
        return jsonify({"error": "기획 데이터가 필요합니다"}), 400
    save_plan_record(record)
    return jsonify({"ok": True})
