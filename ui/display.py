"""포맷터 - 패턴북 내보내기 등."""

import json
from pathlib import Path

from modules.pattern_manager import load_patterns, load_videos, get_pattern_stats


def export_json(output_path: Path):
    """패턴북 JSON 내보내기."""
    patterns = load_patterns()
    videos = load_videos()
    stats = get_pattern_stats(patterns)

    export_data = {
        "patterns": patterns,
        "statistics": stats,
        "total_videos_analyzed": len(videos),
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)

    return output_path


def export_markdown(output_path: Path):
    """패턴북 Markdown 내보내기."""
    patterns = load_patterns()
    videos = load_videos()
    stats = get_pattern_stats(patterns)

    lines = ["# 숏폼 콘텐츠 패턴북\n"]

    # 통계
    lines.append(f"분석된 영상: {len(videos)}개\n")

    # 패턴 트리
    for major, subcats in patterns.items():
        s = stats[major]
        lines.append(f"## {major} ({s['subcategories']}개 소항목, {s['templates']}개 템플릿)\n")

        for subcat, templates in subcats.items():
            lines.append(f"### {subcat}\n")
            for tmpl in templates:
                lines.append(f"- {tmpl}")
            lines.append("")

    # 분석된 영상 목록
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

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return output_path
