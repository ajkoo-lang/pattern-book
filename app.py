"""Pattern Book — Streamlit 웹 UI."""

import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from modules.planner import (
    detect_content_type,
    find_matching_videos,
    generate_ai_questions,
    generate_plan,
    generate_questions,
    generate_storyboard,
)
from modules.pattern_manager import (
    apply_analysis_patterns,
    delete_plan,
    get_pattern_stats,
    load_patterns,
    load_plans,
    load_videos,
    save_plan_record,
    save_video_record,
)
from modules.category_manager import load_categories
from modules.analyzer import analyze_video
from modules.downloader import download_video
from modules.preprocessor import video_to_base64
from config import VIDEOS_DIR
from modules.storage import ensure_data_dir

# 데이터 디렉토리 초기화
ensure_data_dir()

# Streamlit Cloud secrets → 환경변수
import os
if not os.environ.get("ANTHROPIC_API_KEY") and hasattr(st, "secrets"):
    try:
        os.environ["ANTHROPIC_API_KEY"] = st.secrets["ANTHROPIC_API_KEY"]
    except (KeyError, FileNotFoundError):
        pass

# ──────────────────────────── 페이지 설정 ────────────────────────────

st.set_page_config(page_title="Pattern Book", page_icon="🎬", layout="wide")

# ──────────────────────────── 사이드바 ────────────────────────────

st.sidebar.title("Pattern Book")
page = st.sidebar.radio(
    "메뉴",
    ["영상 기획", "기획된 영상 목록", "영상 분석", "분석된 영상 목록", "패턴북", "카테고리", "내보내기"],
    label_visibility="collapsed",
)


# ══════════════════════════════════════════════════════════════════
# 1. 영상 기획 — 4-step wizard
# ══════════════════════════════════════════════════════════════════

def page_plan():
    st.header("영상 기획")

    # session_state 초기화
    defaults = {
        "plan_step": 1,
        "plan_idea": "",
        "plan_content_type": "",
        "plan_content_field": "",
        "plan_ref_mode": "없음",
        "plan_selected_refs": {},
        "plan_answers": {},
        "plan_ai_questions": [],
        "plan_ai_answers": {},
        "plan_result": None,
        "plan_storyboard": None,
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default

    step = st.session_state.plan_step
    total_steps = 6

    # 진행 표시
    step_names = {
        1: "아이디어 입력",
        2: "레퍼런스 선택",
        3: "기본 질문",
        4: "AI 추가 질문",
        5: "스토리보드",
        6: "결과 확인",
    }
    st.progress(step / total_steps, text=f"Step {step}/{total_steps} — {step_names.get(step, '')}")

    # ── Step 1: 아이디어 입력 ──
    if step == 1:
        st.subheader("Step 1. 아이디어 입력")
        idea = st.text_area(
            "영상 아이디어를 입력하세요",
            value=st.session_state.plan_idea,
            height=120,
            placeholder="예: 집에서 쉽게 만드는 카페 라떼 레시피",
        )

        if idea:
            ctype, cfield = detect_content_type(idea)
            if ctype or cfield:
                st.info(
                    f"감지된 유형: **{ctype or '(미분류)'}** · "
                    f"분야: **{cfield or '(미분류)'}**"
                )

        if st.button("다음 →", disabled=not idea, key="step1_next"):
            st.session_state.plan_idea = idea
            ctype, cfield = detect_content_type(idea)
            st.session_state.plan_content_type = ctype
            st.session_state.plan_content_field = cfield
            st.session_state.plan_step = 2
            st.rerun()

    # ── Step 2: 레퍼런스 선택 ──
    elif step == 2:
        st.subheader("Step 2. 레퍼런스 선택")
        st.caption(f"아이디어: {st.session_state.plan_idea}")

        mode = st.radio(
            "참고 방식을 선택하세요",
            ["영상", "패턴", "없음"],
            horizontal=True,
            index=["영상", "패턴", "없음"].index(st.session_state.plan_ref_mode),
        )
        st.session_state.plan_ref_mode = mode

        selected_refs = {}

        if mode == "영상":
            videos = load_videos()
            matches = find_matching_videos(st.session_state.plan_idea, videos)
            if matches:
                st.write(f"관련 영상 **{len(matches)}**건 발견")
                chosen = []
                for v in matches[:10]:
                    label = f"{v.get('title', '제목 없음')} [{v.get('platform', '')}]"
                    if st.checkbox(label, key=f"vid_{v.get('video_id', '')}"):
                        chosen.append(v)
                if chosen:
                    for major, eng in [("훅", "hook"), ("전개방식", "development"), ("CTA", "cta")]:
                        for v in chosen:
                            pat = v.get(eng, {})
                            if pat.get("category"):
                                selected_refs[major] = {
                                    "category": pat["category"],
                                    "templates": [pat.get("template", "")],
                                    "is_recommendation": False,
                                }
                                break
            else:
                st.warning("관련 영상이 없습니다. 다른 모드를 선택하세요.")

        elif mode == "패턴":
            patterns = load_patterns()
            majors = list(patterns.keys())

            selected_majors = st.multiselect(
                "대항목 선택", majors, default=majors
            )

            for major in selected_majors:
                subcats = patterns.get(major, {})
                subcat_names = list(subcats.keys())
                if not subcat_names:
                    continue

                chosen_sub = st.selectbox(
                    f"{major} — 소항목", subcat_names, key=f"sub_{major}"
                )
                templates = subcats.get(chosen_sub, [])
                if templates:
                    chosen_tmpls = st.multiselect(
                        f"{major} — 템플릿", templates, key=f"tmpl_{major}"
                    )
                    if chosen_tmpls:
                        selected_refs[major] = {
                            "category": chosen_sub,
                            "templates": chosen_tmpls,
                            "is_recommendation": False,
                        }

        col_prev, col_next = st.columns(2)
        with col_prev:
            if st.button("← 이전", key="step2_prev"):
                st.session_state.plan_step = 1
                st.rerun()
        with col_next:
            if st.button("다음 →", key="step2_next"):
                st.session_state.plan_selected_refs = selected_refs
                st.session_state.plan_step = 3
                st.rerun()

    # ── Step 3: 기본 질문 답변 ──
    elif step == 3:
        st.subheader("Step 3. 기본 질문")
        st.caption(f"아이디어: {st.session_state.plan_idea}")

        questions = generate_questions(
            st.session_state.plan_idea,
            st.session_state.plan_content_type,
        )

        answers = {}
        for q in questions:
            key = q["key"]
            if "choices" in q:
                answers[key] = st.radio(
                    q["question"],
                    q["choices"],
                    key=f"q_{key}",
                )
            else:
                placeholder = q.get("example", "")
                answers[key] = st.text_input(
                    q["question"],
                    placeholder=placeholder,
                    key=f"q_{key}",
                )

        col_prev, col_next = st.columns(2)
        with col_prev:
            if st.button("← 이전", key="step3_prev"):
                st.session_state.plan_step = 2
                st.rerun()
        with col_next:
            if st.button("AI 추가 질문 생성 →", key="step3_next"):
                st.session_state.plan_answers = answers
                with st.spinner("AI가 추가 질문을 생성하는 중..."):
                    ai_questions = generate_ai_questions(
                        st.session_state.plan_idea,
                        st.session_state.plan_content_type,
                        st.session_state.plan_content_field,
                        st.session_state.plan_selected_refs,
                        answers,
                    )
                st.session_state.plan_ai_questions = ai_questions
                st.session_state.plan_step = 4
                st.rerun()

    # ── Step 4: AI 추가 질문 ──
    elif step == 4:
        st.subheader("Step 4. AI 추가 질문")
        st.caption(
            "입력하신 정보를 바탕으로 AI가 기획에 필요한 추가 질문을 생성했습니다."
        )

        ai_questions = st.session_state.plan_ai_questions
        if not ai_questions:
            st.info("추가 질문이 없습니다. 다음 단계로 진행하세요.")

        ai_answers = {}
        for q in ai_questions:
            key = q.get("key", f"ai_q_{ai_questions.index(q)}")
            example = q.get("example", "")
            ai_answers[key] = st.text_input(
                q["question"],
                placeholder=example,
                key=f"aiq_{key}",
            )

        col_prev, col_next = st.columns(2)
        with col_prev:
            if st.button("← 이전", key="step4_prev"):
                st.session_state.plan_step = 3
                st.rerun()
        with col_next:
            if st.button("스토리보드 생성 →", key="step4_next"):
                st.session_state.plan_ai_answers = ai_answers
                with st.spinner("AI가 상세 스토리보드를 생성하는 중..."):
                    patterns = load_patterns()
                    videos = load_videos()

                    # 기존 기획안도 생성
                    result = generate_plan(
                        st.session_state.plan_idea,
                        st.session_state.plan_selected_refs,
                        st.session_state.plan_answers,
                        patterns,
                        videos,
                    )
                    st.session_state.plan_result = result

                    # 스토리보드 생성
                    storyboard = generate_storyboard(
                        st.session_state.plan_idea,
                        st.session_state.plan_content_type,
                        st.session_state.plan_content_field,
                        st.session_state.plan_selected_refs,
                        st.session_state.plan_answers,
                        ai_answers,
                        patterns,
                        videos,
                    )
                    st.session_state.plan_storyboard = storyboard
                st.session_state.plan_step = 5
                st.rerun()

    # ── Step 5: 스토리보드 결과 ──
    elif step == 5:
        st.subheader("Step 5. 스토리보드")
        storyboard = st.session_state.plan_storyboard
        plan = st.session_state.plan_result
        if not storyboard:
            st.warning("스토리보드 생성 결과가 없습니다.")
            return

        # ── 전체 개요 ──
        st.markdown("### 전체 개요")
        st.info(storyboard.get("overview", ""))
        c1, c2, c3 = st.columns(3)
        c1.metric("컨셉", storyboard.get("concept", "-"))
        c2.metric("영상 길이", storyboard.get("total_duration", "-"))
        c3.metric("핵심 메시지", storyboard.get("key_message", "-"))

        st.divider()

        # ── 타임라인 ──
        st.markdown("### 타임라인")
        timeline = storyboard.get("timeline", [])
        for i, entry in enumerate(timeline):
            section_label = entry.get("section", "")
            time_label = entry.get("time", "")
            with st.expander(
                f"{time_label} — [{section_label}] {entry.get('description', '')[:50]}...",
                expanded=True,
            ):
                st.markdown(f"**장면 설명:** {entry.get('description', '-')}")
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown(f"**화면 구성 (비주얼):**\n{entry.get('visual', '-')}")
                    st.markdown(f"**자막/텍스트:**\n{entry.get('text_overlay', '-')}")
                with col_b:
                    st.markdown(f"**음성/BGM:**\n{entry.get('audio', '-')}")
                    st.markdown(f"**연출 노트:**\n{entry.get('direction_note', '-')}")

        st.divider()

        # ── 촬영 팁 ──
        tips = storyboard.get("production_tips", [])
        if tips:
            st.markdown("### 촬영/편집 팁")
            for tip in tips:
                st.markdown(f"- {tip}")

        st.divider()

        # ── 기획안 요약 (패턴 정보) ──
        if plan:
            with st.expander("패턴 기획안 요약", expanded=False):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("유형", plan.get("content_type", "-"))
                c2.metric("분야", plan.get("content_field", "-"))
                c3.metric("길이", plan.get("duration", "-"))
                c4.metric("타겟", plan.get("target") or "-")

                for section in plan.get("sections", []):
                    badge = " (추천)" if section.get("is_recommendation") else ""
                    st.markdown(
                        f"**{section['name']}{badge}** ({section.get('time', '')}) — "
                        f"{section.get('pattern_category', '-')} / "
                        f"{section.get('pattern_template', '-')}"
                    )
                    st.caption(section.get("direction", ""))

        col_prev, col_next = st.columns(2)
        with col_prev:
            if st.button("← 이전", key="step5_prev"):
                st.session_state.plan_step = 4
                st.rerun()
        with col_next:
            if st.button("저장하고 완료 →", key="step5_next"):
                # 기획 기록 저장
                record = {
                    "idea": st.session_state.plan_idea,
                    "content_type": st.session_state.plan_content_type or "(미분류)",
                    "content_field": st.session_state.plan_content_field or "(미분류)",
                    "ref_mode": st.session_state.plan_ref_mode,
                    "selected_refs": st.session_state.plan_selected_refs,
                    "answers": st.session_state.plan_answers,
                    "ai_answers": st.session_state.plan_ai_answers,
                    "plan": st.session_state.plan_result,
                    "storyboard": st.session_state.plan_storyboard,
                    "created_at": datetime.now().isoformat(),
                }
                save_plan_record(record)
                st.session_state.plan_step = 6
                st.rerun()

    # ── Step 6: 저장 완료 ──
    elif step == 6:
        st.subheader("Step 6. 저장 완료")
        st.success("기획안과 스토리보드가 저장되었습니다!")

        st.markdown("**기획된 영상 목록** 페이지에서 저장된 기획을 확인할 수 있습니다.")

        if st.button("새 기획 시작", key="step6_reset"):
            for k in list(st.session_state.keys()):
                if k.startswith("plan_"):
                    del st.session_state[k]
            st.rerun()


# ══════════════════════════════════════════════════════════════════
# 2. 기획된 영상 목록
# ══════════════════════════════════════════════════════════════════

def page_plan_list():
    st.header("기획된 영상 목록")

    plans = load_plans()
    if not plans:
        st.info("아직 기획된 영상이 없습니다. '영상 기획' 메뉴에서 기획을 시작하세요.")
        return

    st.markdown(f"총 **{len(plans)}**건의 기획이 저장되어 있습니다.")

    # 요약 테이블
    df = pd.DataFrame([
        {
            "#": i + 1,
            "아이디어": p.get("idea", "-")[:40],
            "유형": p.get("content_type", "-"),
            "분야": p.get("content_field", "-"),
            "참고 방식": p.get("ref_mode", "-"),
            "생성일": p.get("created_at", "-")[:10],
        }
        for i, p in enumerate(plans)
    ])
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()

    # 상세 보기
    for i, p in enumerate(plans):
        with st.expander(
            f"{i + 1}. {p.get('idea', '제목 없음')[:60]} "
            f"({p.get('content_type', '-')} / {p.get('content_field', '-')})",
            expanded=False,
        ):
            # ── 기본 정보 ──
            st.markdown("#### 기본 정보")
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**유형:** {p.get('content_type', '-')}")
            c2.markdown(f"**분야:** {p.get('content_field', '-')}")
            c3.markdown(f"**참고 방식:** {p.get('ref_mode', '-')}")

            # ── 선택된 레퍼런스 ──
            refs = p.get("selected_refs", {})
            if refs:
                st.markdown("#### 선택된 레퍼런스 패턴")
                for major, ref in refs.items():
                    cat = ref.get("category", "-")
                    tmpls = ref.get("templates", [])
                    rec = " (추천)" if ref.get("is_recommendation") else ""
                    st.markdown(
                        f"- **{major}{rec}:** {cat} — {', '.join(tmpls) if tmpls else '-'}"
                    )

            # ── 기본 질문 답변 ──
            basic_answers = p.get("answers", {})
            if basic_answers:
                st.markdown("#### 기본 질문 답변")
                for k, v in basic_answers.items():
                    if v:
                        label_map = {
                            "target": "타겟 시청자",
                            "duration": "영상 길이",
                            "environment": "촬영 환경",
                            "key_message": "핵심 메시지",
                            "steps": "단계 수",
                            "products": "리뷰 제품",
                            "food": "음식/메뉴",
                            "change": "변화 내용",
                            "trend": "참고 트렌드",
                            "situation": "상황",
                            "items": "비교 항목",
                        }
                        label = label_map.get(k, k)
                        st.markdown(f"- **{label}:** {v}")

            # ── AI 추가 질문 답변 ──
            ai_answers = p.get("ai_answers", {})
            if ai_answers and any(ai_answers.values()):
                st.markdown("#### AI 추가 질문 답변")
                for k, v in ai_answers.items():
                    if v:
                        st.markdown(f"- **{k}:** {v}")

            # ── 스토리보드 ──
            storyboard = p.get("storyboard")
            if storyboard:
                st.markdown("---")
                st.markdown("#### 스토리보드")

                # 전체 개요
                st.markdown("**전체 개요**")
                st.info(storyboard.get("overview", ""))

                sc1, sc2 = st.columns(2)
                sc1.markdown(f"**컨셉:** {storyboard.get('concept', '-')}")
                sc2.markdown(f"**핵심 메시지:** {storyboard.get('key_message', '-')}")

                # 타임라인
                st.markdown("**타임라인**")
                timeline = storyboard.get("timeline", [])
                for entry in timeline:
                    section = entry.get("section", "")
                    time_str = entry.get("time", "")
                    st.markdown(f"**{time_str} [{section}]**")
                    st.markdown(f"> {entry.get('description', '-')}")

                    tc1, tc2 = st.columns(2)
                    with tc1:
                        st.caption(f"비주얼: {entry.get('visual', '-')}")
                        st.caption(f"자막: {entry.get('text_overlay', '-')}")
                    with tc2:
                        st.caption(f"음성/BGM: {entry.get('audio', '-')}")
                        st.caption(f"연출: {entry.get('direction_note', '-')}")

                # 촬영 팁
                tips = storyboard.get("production_tips", [])
                if tips:
                    st.markdown("**촬영/편집 팁**")
                    for tip in tips:
                        st.markdown(f"- {tip}")

            # 삭제 버튼
            if st.button(f"삭제", key=f"del_plan_{i}"):
                delete_plan(i)
                st.rerun()


# ══════════════════════════════════════════════════════════════════
# 3. 영상 분석
# ══════════════════════════════════════════════════════════════════

def page_analyze():
    st.header("영상 분석")

    tab_url, tab_file = st.tabs(["URL 입력", "파일 업로드"])

    # ── URL 탭 ──
    with tab_url:
        url = st.text_input("영상 URL", placeholder="https://youtube.com/shorts/...")
        if st.button("분석 시작", key="analyze_url", disabled=not url):
            _run_analysis_url(url)

    # ── 파일 업로드 탭 ──
    with tab_file:
        uploaded = st.file_uploader("MP4 파일 업로드", type=["mp4"])
        if uploaded and st.button("분석 시작", key="analyze_file"):
            _run_analysis_file(uploaded)


def _run_analysis_url(url: str):
    """URL로 영상 다운로드 → 분석 → 결과 표시."""
    try:
        with st.spinner("영상 다운로드 중..."):
            meta = download_video(url)

        st.success(
            f"**{meta['title']}** ({meta['platform']}, {meta['duration']}초)"
            + (" — 이미 다운로드됨" if meta.get("already_exists") else "")
        )

        _analyze_and_display(meta["video_path"], meta)
    except Exception as e:
        st.error(f"다운로드 실패: {e}")


def _run_analysis_file(uploaded):
    """업로드된 파일 → 분석 → 결과 표시."""
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = VIDEOS_DIR / uploaded.name
    tmp_path.write_bytes(uploaded.read())

    meta = {
        "video_path": tmp_path,
        "platform": "upload",
        "title": uploaded.name,
        "duration": 0,
        "uploader": "",
        "url": "",
        "video_id": Path(uploaded.name).stem,
    }
    _analyze_and_display(tmp_path, meta)


def _analyze_and_display(video_path: Path, meta: dict):
    """영상 분석 실행 + 결과 표시 + 저장."""
    categories = load_categories()
    patterns = load_patterns()

    with st.spinner("Claude API로 분석 중... (영상 길이에 따라 시간이 걸릴 수 있습니다)"):
        video_b64 = video_to_base64(video_path)
        result = analyze_video(video_b64, categories, patterns)

    classification = result.get("classification", {})
    pat_result = result.get("patterns", {})

    st.divider()
    st.subheader("분류 결과")
    c1, c2, c3 = st.columns(3)
    c1.metric("유형", classification.get("content_type", "-"))
    c2.metric("분야", classification.get("content_field", "-"))
    c3.metric("요약", classification.get("summary", "-"))

    st.subheader("패턴 분석")
    for label, eng_key in [("훅", "hook"), ("전개방식", "development"), ("CTA", "cta")]:
        pat = pat_result.get(eng_key, {})
        if not pat:
            continue
        new_badges = []
        if pat.get("is_new_category"):
            new_badges.append("새 소항목")
        if pat.get("is_new_template"):
            new_badges.append("새 템플릿")
        badge = f" ({', '.join(new_badges)})" if new_badges else ""

        with st.expander(f"{label}{badge}", expanded=True):
            st.markdown(f"**소항목:** {pat.get('category', '-')}")
            st.markdown(f"**템플릿:** {pat.get('template', '-')}")
            st.markdown(f"**실제 텍스트:** {pat.get('actual_text', '-')}")

    if pat_result.get("analysis_note"):
        st.info(f"분석 메모: {pat_result['analysis_note']}")

    # 핵심 반복 표현
    key_exprs = result.get("key_expressions", [])
    if key_exprs:
        st.subheader("핵심 반복 표현")
        for expr in key_exprs:
            st.markdown(
                f"- **\"{expr.get('phrase', '')}\"** — {expr.get('count', '?')}회 반복 · {expr.get('context', '')}"
            )

    # 새 패턴 확인 및 저장
    st.divider()
    has_new = any(
        pat_result.get(k, {}).get("is_new_category") or
        pat_result.get(k, {}).get("is_new_template")
        for k in ["hook", "development", "cta"]
    )

    confirmed_new = {"hook": True, "development": True, "cta": True}
    if has_new:
        st.subheader("새 패턴 확인")
        for eng_key, label in [("hook", "훅"), ("development", "전개방식"), ("cta", "CTA")]:
            pat = pat_result.get(eng_key, {})
            if pat.get("is_new_category") or pat.get("is_new_template"):
                confirmed_new[eng_key] = st.checkbox(
                    f"{label}: {pat.get('category', '')} — {pat.get('template', '')}",
                    value=True,
                    key=f"confirm_{eng_key}",
                )

    if st.button("패턴 저장 및 영상 기록", key="save_analysis"):
        # 패턴 적용
        patterns = apply_analysis_patterns(patterns, pat_result, confirmed_new)

        # 영상 기록 저장
        record = {
            "video_file": str(video_path.name),
            "url": meta.get("url", ""),
            "video_id": meta.get("video_id", ""),
            "title": meta.get("title", ""),
            "platform": meta.get("platform", ""),
            "duration": meta.get("duration", 0),
            "uploader": meta.get("uploader", ""),
            "content_type": classification.get("content_type", ""),
            "content_field": classification.get("content_field", ""),
            "summary": classification.get("summary", ""),
            "hook": pat_result.get("hook", {}),
            "development": pat_result.get("development", {}),
            "cta": pat_result.get("cta", {}),
            "key_expressions": result.get("key_expressions", []),
            "analysis_note": pat_result.get("analysis_note", ""),
            "analyzed_at": datetime.now().isoformat(),
        }
        save_video_record(record)
        st.success("저장 완료!")


# ══════════════════════════════════════════════════════════════════
# 3. 분석된 영상 목록
# ══════════════════════════════════════════════════════════════════

def page_video_list():
    st.header("분석된 영상 목록")

    videos = load_videos()
    if not videos:
        st.info("아직 분석된 영상이 없습니다.")
        return

    # 테이블
    df = pd.DataFrame([
        {
            "#": i + 1,
            "제목": v.get("title", "-"),
            "플랫폼": v.get("platform", "-"),
            "유형": v.get("content_type", "-"),
            "분야": v.get("content_field", "-"),
            "길이(초)": v.get("duration", 0),
            "분석일": v.get("analyzed_at", "-")[:10],
        }
        for i, v in enumerate(videos)
    ])
    st.dataframe(df, use_container_width=True, hide_index=True)

    # 상세 보기
    st.divider()
    for i, v in enumerate(videos):
        with st.expander(f"{i + 1}. {v.get('title', '제목 없음')}"):
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**플랫폼:** {v.get('platform', '-')}")
            c2.markdown(f"**유형:** {v.get('content_type', '-')}")
            c3.markdown(f"**분야:** {v.get('content_field', '-')}")

            st.markdown(f"**요약:** {v.get('summary', '-')}")

            if v.get("url"):
                st.markdown(f"**URL:** {v['url']}")

            for label, eng_key in [("훅", "hook"), ("전개방식", "development"), ("CTA", "cta")]:
                pat = v.get(eng_key, {})
                if pat:
                    st.markdown(
                        f"**{label}:** {pat.get('category', '-')} — "
                        f"{pat.get('template', '-')}"
                    )
                    st.caption(f"실제: {pat.get('actual_text', '-')}")

            key_exprs = v.get("key_expressions", [])
            if key_exprs:
                st.markdown("**핵심 반복 표현:**")
                for expr in key_exprs:
                    st.markdown(
                        f"- \"{expr.get('phrase', '')}\" — {expr.get('count', '?')}회 · {expr.get('context', '')}"
                    )

            if v.get("analysis_note"):
                st.caption(f"메모: {v['analysis_note']}")


# ══════════════════════════════════════════════════════════════════
# 4. 패턴북
# ══════════════════════════════════════════════════════════════════

def page_patterns():
    st.header("패턴북")

    patterns = load_patterns()
    stats = get_pattern_stats(patterns)

    # 통계 메트릭
    cols = st.columns(len(stats))
    for col, (major, s) in zip(cols, stats.items()):
        col.metric(major, f"{s['templates']}개 템플릿", f"{s['subcategories']}개 소항목")

    st.divider()

    # 대항목별 expander
    for major, subcats in patterns.items():
        s = stats[major]
        with st.expander(
            f"{major} — {s['subcategories']}개 소항목, {s['templates']}개 템플릿",
            expanded=False,
        ):
            for subcat, templates in subcats.items():
                st.markdown(f"**{subcat}**")
                for tmpl in templates:
                    st.markdown(f"- {tmpl}")


# ══════════════════════════════════════════════════════════════════
# 5. 카테고리
# ══════════════════════════════════════════════════════════════════

def page_categories():
    st.header("카테고리 분류 체계")

    categories = load_categories()
    types = categories.get("content_types", [])
    fields = categories.get("content_fields", [])

    col1, col2 = st.columns(2)

    with col1:
        st.subheader(f"콘텐츠 유형 ({len(types)})")
        for i, t in enumerate(types, 1):
            st.markdown(f"{i}. {t}")

    with col2:
        st.subheader(f"콘텐츠 분야 ({len(fields)})")
        for i, f in enumerate(fields, 1):
            st.markdown(f"{i}. {f}")


# ══════════════════════════════════════════════════════════════════
# 6. 내보내기
# ══════════════════════════════════════════════════════════════════

def page_export():
    st.header("내보내기")

    patterns = load_patterns()
    videos = load_videos()
    stats = get_pattern_stats(patterns)

    st.markdown(
        f"패턴 **{sum(s['templates'] for s in stats.values())}**개 · "
        f"분석 영상 **{len(videos)}**개"
    )

    col1, col2 = st.columns(2)

    # JSON 내보내기
    with col1:
        export_data = {
            "patterns": patterns,
            "statistics": stats,
            "total_videos_analyzed": len(videos),
        }
        json_str = json.dumps(export_data, ensure_ascii=False, indent=2)
        st.download_button(
            label="JSON 다운로드",
            data=json_str,
            file_name="pattern_book.json",
            mime="application/json",
        )

    # Markdown 내보내기
    with col2:
        lines = ["# 숏폼 콘텐츠 패턴북\n"]
        lines.append(f"분석된 영상: {len(videos)}개\n")

        for major, subcats in patterns.items():
            s = stats[major]
            lines.append(
                f"## {major} ({s['subcategories']}개 소항목, {s['templates']}개 템플릿)\n"
            )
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
                lines.append(
                    f"| {i} | {v.get('title', '-')} | {v.get('platform', '-')} "
                    f"| {v.get('content_type', '-')} | {v.get('content_field', '-')} |"
                )

        md_str = "\n".join(lines)
        st.download_button(
            label="Markdown 다운로드",
            data=md_str,
            file_name="pattern_book.md",
            mime="text/markdown",
        )


# ──────────────────────────── 라우터 ────────────────────────────

PAGE_MAP = {
    "영상 기획": page_plan,
    "기획된 영상 목록": page_plan_list,
    "영상 분석": page_analyze,
    "분석된 영상 목록": page_video_list,
    "패턴북": page_patterns,
    "카테고리": page_categories,
    "내보내기": page_export,
}

PAGE_MAP[page]()
