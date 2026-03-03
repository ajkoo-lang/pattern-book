"""패턴북 CRUD 관리."""

from config import PATTERNS_FILE, PLANS_FILE, VIDEOS_FILE
from modules.storage import read_json, write_json


def load_patterns() -> dict:
    """패턴 데이터 로드."""
    return read_json(PATTERNS_FILE)


def save_patterns(patterns: dict):
    """패턴 데이터 저장."""
    write_json(PATTERNS_FILE, patterns)


def add_pattern(
    patterns: dict,
    major: str,
    subcategory: str,
    template: str,
) -> dict:
    """패턴 추가 (대항목 > 소항목 > 템플릿).

    Args:
        major: 대항목 (훅, 전개방식, CTA)
        subcategory: 소항목명
        template: 패턴 템플릿 문자열
    """
    if major not in patterns:
        patterns[major] = {}

    if subcategory not in patterns[major]:
        patterns[major][subcategory] = []

    if template not in patterns[major][subcategory]:
        patterns[major][subcategory].append(template)

    save_patterns(patterns)
    return patterns


def apply_analysis_patterns(
    patterns: dict,
    analysis: dict,
    confirmed_new: dict | None = None,
) -> dict:
    """분석 결과의 패턴을 패턴북에 적용.

    Args:
        analysis: analyzer.extract_patterns() 결과
        confirmed_new: 사용자가 확인한 새 항목 {"hook": bool, "development": bool, "cta": bool}
    """
    if confirmed_new is None:
        confirmed_new = {"hook": True, "development": True, "cta": True}

    mapping = {
        "hook": "훅",
        "development": "전개방식",
        "cta": "CTA",
    }

    for key, major in mapping.items():
        item = analysis.get(key, {})
        if not item:
            continue

        category = item.get("category", "")
        template = item.get("template", "")
        is_new_cat = item.get("is_new_category", False)
        is_new_tmpl = item.get("is_new_template", False)

        if not category or not template:
            continue

        # 새 항목이 아니거나, 사용자가 확인한 경우에만 추가
        if (not is_new_cat and not is_new_tmpl) or confirmed_new.get(key, False):
            patterns = add_pattern(patterns, major, category, template)

    return patterns


def load_videos() -> list:
    """분석된 영상 기록 로드."""
    return read_json(VIDEOS_FILE)


def save_video_record(record: dict):
    """분석된 영상 기록 저장."""
    videos = load_videos()
    videos.append(record)
    write_json(VIDEOS_FILE, videos)


def get_pattern_stats(patterns: dict) -> dict:
    """패턴 통계 조회."""
    stats = {}
    for major, subcats in patterns.items():
        subcat_count = len(subcats)
        template_count = sum(len(t) for t in subcats.values())
        stats[major] = {
            "subcategories": subcat_count,
            "templates": template_count,
        }
    return stats


# ──────────────────────────── 기획(Plans) CRUD ────────────────────────────


def load_plans() -> list:
    """기획된 영상 목록 로드."""
    return read_json(PLANS_FILE)


def save_plan_record(record: dict):
    """기획된 영상 기록 저장."""
    plans = load_plans()
    plans.append(record)
    write_json(PLANS_FILE, plans)


def delete_plan(index: int):
    """기획된 영상 삭제."""
    plans = load_plans()
    if 0 <= index < len(plans):
        plans.pop(index)
        write_json(PLANS_FILE, plans)
