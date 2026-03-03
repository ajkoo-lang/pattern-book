"""Rich 터미널 UI 컴포넌트."""

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.tree import Tree
from rich.text import Text

console = Console()


def create_progress() -> Progress:
    """분석 파이프라인 진행률 표시 바 생성."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    )


def show_step(step: int, total: int, description: str):
    """파이프라인 단계 표시."""
    console.print(f"\n[bold cyan][{step}/{total}][/] {description}")


def show_success(message: str):
    console.print(f"[bold green]✓[/] {message}")


def show_error(message: str):
    console.print(f"[bold red]✗[/] {message}")


def show_warning(message: str):
    console.print(f"[bold yellow]![/] {message}")


def show_info(message: str):
    console.print(f"[dim]  {message}[/]")


def confirm_new_item(item_type: str, item_name: str) -> bool:
    """새 카테고리/패턴 추가 사용자 확인."""
    return Confirm.ask(
        f"  새로운 {item_type} [bold yellow]'{item_name}'[/] 을(를) 추가할까요?"
    )


def show_analysis_result(classification: dict, patterns: dict, key_expressions: list | None = None):
    """분석 결과 패널 표시."""
    # 분류 결과
    cls_table = Table(show_header=False, box=None, padding=(0, 2))
    cls_table.add_column(style="bold")
    cls_table.add_column()
    cls_table.add_row("유형", classification.get("content_type", "-"))
    cls_table.add_row("분야", classification.get("content_field", "-"))
    cls_table.add_row("요약", classification.get("summary", "-"))

    console.print(Panel(cls_table, title="[bold]콘텐츠 분류", border_style="blue"))

    # 패턴 결과
    pattern_table = Table(show_header=True, border_style="green")
    pattern_table.add_column("대항목", style="bold")
    pattern_table.add_column("소항목")
    pattern_table.add_column("패턴 템플릿")
    pattern_table.add_column("실제 텍스트", max_width=40)

    mapping = {"hook": "훅", "development": "전개방식", "cta": "CTA"}
    for key, label in mapping.items():
        item = patterns.get(key, {})
        if item:
            new_marker = " [yellow](NEW)[/]" if item.get("is_new_category") or item.get("is_new_template") else ""
            pattern_table.add_row(
                label,
                item.get("category", "-") + new_marker,
                item.get("template", "-"),
                item.get("actual_text", "-"),
            )

    console.print(Panel(pattern_table, title="[bold]패턴 분석", border_style="green"))

    # 핵심 반복 표현
    key_exprs = key_expressions or []
    if key_exprs:
        expr_table = Table(show_header=True, border_style="yellow")
        expr_table.add_column("반복 표현", style="bold")
        expr_table.add_column("횟수", justify="center")
        expr_table.add_column("맥락", max_width=50)

        for expr in key_exprs:
            expr_table.add_row(
                f"\"{expr.get('phrase', '')}\"",
                str(expr.get("count", "?")),
                expr.get("context", "-"),
            )

        console.print(Panel(expr_table, title="[bold]핵심 반복 표현", border_style="yellow"))

    note = patterns.get("analysis_note", "")
    if note:
        console.print(f"  [dim]메모: {note}[/]")


def show_pattern_tree(patterns: dict):
    """패턴북 트리 표시."""
    tree = Tree("[bold]패턴북", guide_style="dim")

    for major, subcats in patterns.items():
        major_branch = tree.add(f"[bold cyan]{major}")
        for subcat, templates in subcats.items():
            sub_branch = major_branch.add(f"[yellow]{subcat}")
            for tmpl in templates:
                sub_branch.add(f"[dim]{tmpl}")

    console.print(tree)


def show_video_list(videos: list):
    """분석된 영상 목록 테이블."""
    if not videos:
        show_warning("분석된 영상이 없습니다.")
        return

    table = Table(title="분석된 영상 목록", border_style="blue")
    table.add_column("#", style="dim", width=4)
    table.add_column("제목", max_width=40)
    table.add_column("플랫폼")
    table.add_column("유형")
    table.add_column("분야")
    table.add_column("분석일")

    for i, v in enumerate(videos, 1):
        table.add_row(
            str(i),
            v.get("title", "-"),
            v.get("platform", "-"),
            v.get("content_type", "-"),
            v.get("content_field", "-"),
            v.get("analyzed_at", "-")[:10] if v.get("analyzed_at") else "-",
        )

    console.print(table)


def show_categories(categories: dict):
    """카테고리 목록 표시."""
    table = Table(title="카테고리 분류 체계", border_style="blue")
    table.add_column("구분", style="bold")
    table.add_column("항목")

    types_str = " | ".join(categories.get("content_types", []))
    fields_str = " | ".join(categories.get("content_fields", []))
    table.add_row("콘텐츠 유형", types_str)
    table.add_row("콘텐츠 분야", fields_str)

    console.print(table)


# ─── 기획 도우미 UI ───────────────────────────────────────


def _parse_multi_choice(text: str, max_val: int) -> list[int]:
    """쉼표 구분 숫자 입력을 파싱하여 유효한 인덱스 리스트 반환."""
    result = []
    for part in text.replace(" ", "").split(","):
        part = part.strip()
        if part.isdigit():
            n = int(part)
            if 1 <= n <= max_val and n not in result:
                result.append(n)
    return result


def prompt_video_idea() -> str:
    """아이디어 입력 프롬프트."""
    console.print("\n[bold cyan]━━━ Step 1: 영상 아이디어 ━━━[/]")
    idea = Prompt.ask("[bold]어떤 영상을 찍으려고 하시나요?")
    return idea.strip()


def prompt_reference_mode() -> str:
    """레퍼런스 참고 방식 선택.

    Returns:
        "video" / "pattern" / "none"
    """
    console.print("\n[bold cyan]━━━ Step 2: 레퍼런스 선택 ━━━[/]")
    console.print("패턴북 레퍼런스를 참고하시겠습니까?")
    console.print("  [bold][1][/] 레퍼런스 영상 전체 참고")
    console.print("  [bold][2][/] 패턴북 항목별 선택 (복수선택)")
    console.print("  [bold][3][/] 참고하지 않음")

    choice = Prompt.ask("선택", choices=["1", "2", "3"], default="2")
    return {"1": "video", "2": "pattern", "3": "none"}[choice]


def prompt_video_selection(videos: list) -> list:
    """관련 영상 목록에서 선택.

    Args:
        videos: find_matching_videos()로 필터링된 영상 목록

    Returns:
        선택된 영상 dict 리스트
    """
    if not videos:
        show_warning("관련 영상이 없습니다. 전체 영상 목록을 표시합니다.")
        return []

    console.print(f"\n관련 영상 [bold]{len(videos)}[/]개 발견:")
    for i, v in enumerate(videos, 1):
        title = v.get("title", "-")[:40]
        ctype = v.get("content_type", "")
        cfield = v.get("content_field", "")
        hook_cat = v.get("hook", {}).get("category", "")
        console.print(f"  [bold][{i}][/] {title}")
        console.print(f"      [dim]{ctype} | {cfield} | 훅: {hook_cat}[/]")

    text = Prompt.ask(
        "참고할 영상 번호 (복수선택, 쉼표 구분)",
        default="1",
    )
    indices = _parse_multi_choice(text, len(videos))
    return [videos[i - 1] for i in indices]


def prompt_pattern_selection(patterns: dict) -> dict:
    """패턴북 3단계 계층 선택.

    Returns:
        {"훅": {"category": str, "templates": [str]}, ...}
    """
    major_labels = list(patterns.keys())  # ["훅", "전개방식", "CTA"]
    selected = {}

    # 1) 대항목 선택
    console.print("\n참고할 대항목을 선택하세요 (복수선택, 쉼표 구분):")
    for i, major in enumerate(major_labels, 1):
        subcat_count = len(patterns[major])
        console.print(f"  [bold][{i}][/] {major} ({subcat_count}개 소항목)")

    text = Prompt.ask("선택")
    major_indices = _parse_multi_choice(text, len(major_labels))
    chosen_majors = [major_labels[i - 1] for i in major_indices]

    if not chosen_majors:
        return selected

    # 2) 각 대항목 → 소항목 → 템플릿 선택
    for major in chosen_majors:
        subcats = patterns[major]
        subcat_names = list(subcats.keys())

        console.print(f"\n[bold yellow][{major}][/] 소항목 선택:")
        for i, subcat in enumerate(subcat_names, 1):
            tmpl_count = len(subcats[subcat])
            console.print(f"  [bold][{i}][/] {subcat} ({tmpl_count})")

        sub_text = Prompt.ask("선택")
        sub_indices = _parse_multi_choice(sub_text, len(subcat_names))

        if not sub_indices:
            continue

        # 소항목 1개만 선택 (첫 번째)
        chosen_subcat = subcat_names[sub_indices[0] - 1]
        templates = subcats[chosen_subcat]

        console.print(f"\n[bold yellow][{major} > {chosen_subcat}][/] 템플릿 선택 (복수선택):")
        for i, tmpl in enumerate(templates, 1):
            console.print(f"  [bold][{i}][/] {tmpl}")

        tmpl_text = Prompt.ask("선택", default="1")
        tmpl_indices = _parse_multi_choice(tmpl_text, len(templates))
        chosen_templates = [templates[i - 1] for i in tmpl_indices]

        selected[major] = {
            "category": chosen_subcat,
            "templates": chosen_templates,
        }

    return selected


def prompt_questions(questions: list[dict]) -> dict:
    """질문 목록 표시 → 답변 수집."""
    console.print("\n[bold cyan]━━━ Step 3: 추가 질문 ━━━[/]")
    answers = {}

    for i, q in enumerate(questions, 1):
        key = q["key"]
        question = q["question"]
        example = q.get("example", "")
        choices = q.get("choices")

        if choices:
            # 선택형 질문
            console.print(f"\n[bold]Q{i}. {question}[/]")
            for j, c in enumerate(choices, 1):
                console.print(f"  [{j}] {c}")
            choice_text = Prompt.ask("선택", default="2")
            idx = int(choice_text) - 1 if choice_text.isdigit() else 1
            idx = max(0, min(idx, len(choices) - 1))
            answers[key] = choices[idx]
        else:
            # 자유 입력 질문
            prompt_text = f"Q{i}. {question}"
            if example:
                prompt_text += f" [dim](예: {example})[/]"
            answers[key] = Prompt.ask(prompt_text, default="")

    return answers


def show_plan(plan: dict):
    """기획안을 Rich Panel로 출력."""
    console.print("\n[bold cyan]━━━ Step 4: 기획안 ━━━[/]")

    # 기본 정보 테이블
    info_table = Table(show_header=False, box=None, padding=(0, 2))
    info_table.add_column(style="bold", width=14)
    info_table.add_column()
    info_table.add_row("콘텐츠 유형", plan.get("content_type", "-"))
    info_table.add_row("콘텐츠 분야", plan.get("content_field", "-"))
    info_table.add_row("타겟", plan.get("target", "-") or "-")
    info_table.add_row("길이", plan.get("duration", "-"))
    if plan.get("environment"):
        info_table.add_row("촬영 환경", plan["environment"])
    if plan.get("key_message"):
        info_table.add_row("핵심 메시지", plan["key_message"])

    console.print(Panel(info_table, title="[bold]기본 정보", border_style="blue"))

    # 섹션별 기획
    for section in plan.get("sections", []):
        name = section["name"]
        time = section.get("time", "")
        category = section.get("pattern_category", "")
        template = section.get("pattern_template", "")
        direction = section.get("direction", "")
        is_rec = section.get("is_recommendation", False)

        rec_tag = " [yellow](자동 추천)[/]" if is_rec else ""

        section_table = Table(show_header=False, box=None, padding=(0, 2))
        section_table.add_column(style="bold", width=14)
        section_table.add_column()
        section_table.add_row("방식", f"{category}{rec_tag}")
        if template:
            section_table.add_row("패턴", template)
        section_table.add_row("연출", direction)

        title = f"[bold]{name} | {time}[/]"
        border = {"훅": "cyan", "전개": "green", "CTA": "magenta"}.get(name, "white")
        console.print(Panel(section_table, title=title, border_style=border))

    # 레퍼런스 영상
    refs = plan.get("references", [])
    if refs:
        ref_lines = []
        for r in refs:
            title = r.get("title", "")[:40]
            ctype = r.get("content_type", "")
            hook = r.get("hook_category", "")
            ref_lines.append(f"  {title} [dim]({ctype}, 훅: {hook})[/]")

        ref_text = "\n".join(ref_lines)
        console.print(Panel(
            ref_text,
            title="[bold]관련 레퍼런스",
            border_style="dim",
        ))
