"""URL이 누락된 영상들을 일괄 다운로드 + 분석하는 배치 스크립트."""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import VIDEOS_DIR
from modules.storage import ensure_data_dir
from modules.downloader import download_video
from modules.preprocessor import video_to_base64
from modules.analyzer import analyze_video
from modules.category_manager import load_categories, add_content_type, add_content_field
from modules.pattern_manager import (
    load_patterns,
    apply_analysis_patterns,
    save_video_record,
)

# 분석할 영상 URL 목록
URLS = [
    "https://www.youtube.com/shorts/KdO8YZjE8cw",        # 독고독
    "https://www.youtube.com/shorts/cg9gxMbwwW4",        # 뉴욕세끼 NYeat
    "https://www.instagram.com/reel/DBicK5JRUZj/",       # 유트루
    "https://www.youtube.com/shorts/w0HUO54SXSg",        # 주연 ZUYONI
    "https://www.instagram.com/reel/C6v1vsnPtwp/",       # 젼언니
    "https://www.instagram.com/reel/DEjwrOqSbzA/",       # 홀로나나
    "https://www.instagram.com/reel/C_c7LuZycVI/",       # 류정란 (짧은정란)
    "https://www.instagram.com/reel/DAYLvSHOJUS/",       # 핀아
    "https://www.instagram.com/reel/C7_vBq1SaXI/",       # 펀치바니
]


def main():
    ensure_data_dir()
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)

    total = len(URLS)
    success = 0
    failed = []

    for i, url in enumerate(URLS, 1):
        print(f"\n{'='*60}")
        print(f"[{i}/{total}] {url}")
        print(f"{'='*60}")

        try:
            # 1. 다운로드
            print("  → 다운로드 중...")
            meta = download_video(url)
            video_path = meta["video_path"]
            print(f"  ✓ {meta['title']} ({meta['platform']}, {meta['duration']}s)")

            # 2. 인코딩
            print("  → 영상 인코딩 중...")
            video_b64 = video_to_base64(video_path)
            print(f"  ✓ 인코딩 완료 ({len(video_b64) * 3 // 4 // 1024}KB)")

            # 3. Claude 분석
            print("  → Claude API 분석 중...")
            categories = load_categories()
            patterns = load_patterns()
            result = analyze_video(video_b64, categories, patterns)

            classification = result["classification"]
            analysis = result["patterns"]
            print(f"  ✓ {classification.get('content_type')} / {classification.get('content_field')}")

            # 4. 새 카테고리/패턴 자동 승인
            new_type = classification.get("new_type")
            new_field = classification.get("new_field")
            if new_type:
                categories = add_content_type(categories, new_type)
                classification["content_type"] = new_type
                print(f"  + 새 유형: {new_type}")
            if new_field:
                categories = add_content_field(categories, new_field)
                classification["content_field"] = new_field
                print(f"  + 새 분야: {new_field}")

            # 모든 새 패턴 자동 승인
            confirmed = {"hook": True, "development": True, "cta": True}
            patterns = apply_analysis_patterns(patterns, analysis, confirmed)

            # 5. 저장
            record = {
                "video_file": video_path.name,
                "url": meta.get("url", ""),
                "video_id": meta["video_id"],
                "title": meta["title"],
                "platform": meta["platform"],
                "duration": meta["duration"],
                "uploader": meta.get("uploader", ""),
                "content_type": classification.get("content_type", ""),
                "content_field": classification.get("content_field", ""),
                "summary": classification.get("summary", ""),
                "hook": analysis.get("hook", {}),
                "development": analysis.get("development", {}),
                "cta": analysis.get("cta", {}),
                "analysis_note": analysis.get("analysis_note", ""),
                "analyzed_at": datetime.now().isoformat(),
            }
            save_video_record(record)
            print(f"  ✓ 저장 완료!")
            success += 1

        except Exception as e:
            print(f"  ✗ 실패: {e}")
            failed.append((url, str(e)))

    print(f"\n{'='*60}")
    print(f"완료: {success}/{total} 성공")
    if failed:
        print(f"\n실패 목록:")
        for url, err in failed:
            print(f"  - {url}: {err}")


if __name__ == "__main__":
    main()
