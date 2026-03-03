"""Pattern Book CLI - 숏폼 콘텐츠 패턴 분석 도구."""

import sys
from datetime import datetime
from pathlib import Path

import click

# 프로젝트 루트를 path에 추가
sys.path.insert(0, str(Path(__file__).parent))

from config import BASE_DIR, VIDEOS_DIR
from modules.storage import ensure_data_dir
from modules.downloader import download_video
from modules.preprocessor import video_to_base64
from modules.analyzer import analyze_video
from modules.category_manager import (
    load_categories,
    add_content_type,
    add_content_field,
)
from modules.pattern_manager import (
    load_patterns,
    apply_analysis_patterns,
    save_video_record,
    load_videos,
)
from modules.planner import (
    detect_content_type,
    find_matching_videos,
    generate_questions,
    generate_plan,
)
from ui.console import (
    console,
    create_progress,
    show_step,
    show_success,
    show_error,
    show_warning,
    show_info,
    confirm_new_item,
    show_analysis_result,
    show_pattern_tree,
    show_video_list,
    show_categories,
    prompt_video_idea,
    prompt_reference_mode,
    prompt_video_selection,
    prompt_pattern_selection,
    prompt_questions,
    show_plan,
)
from ui.display import export_json, export_markdown


@click.group()
def cli():
    """숏폼 콘텐츠 패턴 분석 도구 (Pattern Book)"""
    ensure_data_dir()


def _resolve_source(source: str) -> tuple[Path, dict]:
    """입력이 URL이면 다운로드, 로컬 파일이면 그대로 사용.

    Returns:
        (video_path, meta)
    """
    path = Path(source)
    # 로컬 파일인 경우
    if path.exists() and path.is_file():
        return path, {
            "video_path": path,
            "platform": "local",
            "title": path.stem,
            "duration": 0,
            "uploader": "",
            "url": "",
            "video_id": path.stem,
        }

    # videos/ 안의 파일명만 입력한 경우
    in_videos = VIDEOS_DIR / source
    if in_videos.exists():
        return in_videos, {
            "video_path": in_videos,
            "platform": "local",
            "title": in_videos.stem,
            "duration": 0,
            "uploader": "",
            "url": "",
            "video_id": in_videos.stem,
        }

    # URL인 경우 → 다운로드
    meta = download_video(source)
    if meta.get("already_exists"):
        show_info("이미 다운로드된 영상 사용")
    return meta["video_path"], meta


@cli.command()
@click.argument("source")
def analyze(source):
    """영상을 분석하여 패턴을 추출합니다.

    SOURCE: 영상 URL, 로컬 파일 경로, 또는 videos/ 안의 파일명
    """
    console.print("\n[bold]Pattern Book - 영상 분석 시작[/]\n")

    total_steps = 3

    try:
        # [1] 영상 준비
        show_step(1, total_steps, "영상 준비")
        video_path, meta = _resolve_source(source)
        show_success(f"'{meta['title']}' ({meta['platform']})")
        show_info(str(video_path))

        # [2] AI 분석 (영상 통째로 전송)
        show_step(2, total_steps, "영상 분석 (Claude API)")
        categories = load_categories()
        patterns = load_patterns()

        with create_progress() as progress:
            enc_task = progress.add_task("영상 인코딩 중...", total=None)
            video_b64 = video_to_base64(video_path)
            progress.update(enc_task, completed=True)

        show_info(f"영상 크기: {len(video_b64) * 3 // 4 // 1024}KB")

        with create_progress() as progress:
            api_task = progress.add_task("Claude 분석 중...", total=None)
            result = analyze_video(video_b64, categories, patterns)
            progress.update(api_task, completed=True)

        classification = result["classification"]
        analysis = result["patterns"]

        show_success(f"{classification.get('content_type')} / {classification.get('content_field')}")

        # 새 카테고리 확인
        new_type = classification.get("new_type")
        new_field = classification.get("new_field")

        if new_type and confirm_new_item("콘텐츠 유형", new_type):
            categories = add_content_type(categories, new_type)
            classification["content_type"] = new_type
            show_success(f"유형 '{new_type}' 추가됨")

        if new_field and confirm_new_item("콘텐츠 분야", new_field):
            categories = add_content_field(categories, new_field)
            classification["content_field"] = new_field
            show_success(f"분야 '{new_field}' 추가됨")

        # 새 패턴 확인
        confirmed = {}
        for key, label in [("hook", "훅"), ("development", "전개방식"), ("cta", "CTA")]:
            item = analysis.get(key, {})
            is_new = item.get("is_new_category", False) or item.get("is_new_template", False)
            if is_new:
                new_desc = f"{label} > {item.get('category', '')} > {item.get('template', '')}"
                confirmed[key] = confirm_new_item("패턴", new_desc)
            else:
                confirmed[key] = True

        patterns = apply_analysis_patterns(patterns, analysis, confirmed)
        show_success("패턴 적용 완료")

        # [3] 저장 & 결과 표시
        show_step(3, total_steps, "저장 & 결과")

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
            "key_expressions": result.get("key_expressions", []),
            "analysis_note": analysis.get("analysis_note", ""),
            "analyzed_at": datetime.now().isoformat(),
        }
        save_video_record(record)
        show_success("분석 결과 저장됨")

        console.print()
        show_analysis_result(classification, analysis, result.get("key_expressions", []))

    except KeyboardInterrupt:
        show_warning("\n분석이 취소되었습니다.")
    except Exception as e:
        show_error(f"분석 실패: {e}")
        raise click.Abort()


@cli.command("list")
def list_videos():
    """분석된 영상 목록을 표시합니다."""
    ensure_data_dir()
    videos = load_videos()
    show_video_list(videos)


@cli.command()
def patterns():
    """패턴북을 트리 형태로 표시합니다."""
    ensure_data_dir()
    pattern_data = load_patterns()
    show_pattern_tree(pattern_data)


@cli.command()
def categories():
    """카테고리 분류 체계를 표시합니다."""
    ensure_data_dir()
    cats = load_categories()
    show_categories(cats)


@cli.command()
@click.option(
    "--format", "fmt",
    type=click.Choice(["json", "markdown"]),
    default="json",
    help="내보내기 형식",
)
@click.option(
    "--output", "-o",
    type=click.Path(),
    default=None,
    help="출력 파일 경로",
)
def export(fmt, output):
    """패턴북을 파일로 내보냅니다."""
    ensure_data_dir()

    if output is None:
        ext = "json" if fmt == "json" else "md"
        output = str(BASE_DIR / f"pattern_book_export.{ext}")

    output_path = Path(output)

    if fmt == "json":
        export_json(output_path)
    else:
        export_markdown(output_path)

    show_success(f"내보내기 완료: {output_path}")


@cli.command()
def plan():
    """레퍼런스 기반 영상 기획안을 생성합니다."""
    console.print("\n[bold]Pattern Book - 영상 기획 도우미[/]\n")

    try:
        # Step 1: 아이디어 입력
        idea = prompt_video_idea()
        if not idea:
            show_warning("아이디어를 입력해주세요.")
            return

        content_type, content_field = detect_content_type(idea)
        if content_type:
            show_info(f"추정 유형: {content_type} / {content_field}")

        # Step 2: 레퍼런스 선택
        patterns_data = load_patterns()
        videos = load_videos()
        selected_refs = {}

        mode = prompt_reference_mode()

        if mode == "video":
            # 영상 전체 참고
            matching = find_matching_videos(idea, videos)
            if not matching:
                matching = videos
            chosen_videos = prompt_video_selection(matching)

            # 선택된 영상의 패턴을 참고 데이터로 변환
            for v in chosen_videos:
                for major, key in [("훅", "hook"), ("전개방식", "development"), ("CTA", "cta")]:
                    pat = v.get(key, {})
                    if pat and major not in selected_refs:
                        selected_refs[major] = {
                            "category": pat.get("category", ""),
                            "templates": [pat.get("template", "")],
                        }

        elif mode == "pattern":
            # 패턴북 항목별 선택
            selected_refs = prompt_pattern_selection(patterns_data)

        # mode == "none" → selected_refs 비어있음 → 자동 추천

        # Step 3: 추가 질문
        questions = generate_questions(idea, content_type)
        answers = prompt_questions(questions)

        # Step 4: 기획안 생성 + 출력
        result = generate_plan(
            idea=idea,
            selected_refs=selected_refs,
            answers=answers,
            patterns=patterns_data,
            videos=videos,
        )
        show_plan(result)

        show_success("기획안 생성 완료!")

    except KeyboardInterrupt:
        show_warning("\n기획이 취소되었습니다.")
    except Exception as e:
        show_error(f"기획 실패: {e}")
        raise click.Abort()


if __name__ == "__main__":
    cli()
