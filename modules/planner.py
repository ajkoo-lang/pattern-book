"""영상 기획 로직."""

import json

import anthropic

from config import CLAUDE_MODEL, MAX_TOKENS
from modules.pattern_manager import load_patterns, load_videos
from modules.category_manager import load_categories

_client = anthropic.Anthropic()


# 콘텐츠 유형 키워드 매핑
CONTENT_TYPE_KEYWORDS = {
    "튜토리얼/하우투": ["만드는", "만들기", "하는 법", "방법", "따라", "배우", "알려", "가르쳐", "레시피", "조리"],
    "리뷰/추천": ["리뷰", "추천", "비교", "솔직", "후기", "써보", "써봤", "먹어봤"],
    "먹방/맛집탐방": ["먹방", "맛집", "먹는", "시식", "음식", "맛있"],
    "여행 브이로그": ["여행", "관광", "투어", "방문", "다녀왔", "가봤"],
    "일상 브이로그": ["일상", "하루", "브이로그", "vlog", "루틴"],
    "GRWM/루틴": ["grwm", "준비", "루틴", "아침", "출근"],
    "비포애프터/변신": ["비포", "애프터", "변신", "다이어트", "변화", "꾸미기"],
    "언박싱/하울": ["언박싱", "하울", "택배", "개봉"],
    "랭킹/비교": ["랭킹", "순위", "vs", "대결", "비교"],
    "챌린지/트렌드": ["챌린지", "트렌드", "따라하", "유행"],
    "ASMR": ["asmr", "소리", "사운드"],
    "정보/꿀팁": ["꿀팁", "팁", "정보", "알아야", "몰랐"],
    "스토리타임": ["스토리", "사연", "경험", "겪었"],
    "밈/유머/스킷": ["밈", "유머", "웃긴", "코미디", "스킷"],
    "댄스/커버": ["댄스", "안무", "커버", "춤"],
    "광고/협찬": ["광고", "협찬"],
}

# 콘텐츠 분야 키워드 매핑
CONTENT_FIELD_KEYWORDS = {
    "뷰티/메이크업": ["메이크업", "화장", "스킨케어", "뷰티", "파운데이션", "립", "아이"],
    "패션/코디": ["패션", "코디", "옷", "착장", "스타일", "룩북"],
    "헬스/운동": ["운동", "헬스", "피트니스", "다이어트", "요가", "필라테스"],
    "요리/레시피": ["요리", "레시피", "조리", "음식", "재료", "만드는", "끓이"],
    "카페/디저트": ["카페", "커피", "디저트", "베이커리", "라떼", "케이크", "빵"],
    "여행/관광": ["여행", "관광", "호텔", "숙소", "투어", "맛집"],
    "재테크/투자": ["재테크", "투자", "주식", "부동산", "돈", "수입", "월급"],
    "테크/가전": ["테크", "가전", "아이폰", "갤럭시", "노트북", "전자"],
    "인테리어/라이프스타일": ["인테리어", "집", "방", "정리", "수납", "홈"],
    "반려동물": ["강아지", "고양이", "반려", "펫", "애완"],
    "육아/교육": ["육아", "아이", "교육", "아기", "돌봄"],
    "자기계발": ["자기계발", "공부", "독서", "습관", "성장"],
    "연애/관계": ["연애", "커플", "데이트", "남자친구", "여자친구"],
    "게임": ["게임", "플레이", "공략"],
    "음악/악기": ["음악", "기타", "피아노", "악기", "노래"],
    "시사/정치": ["시사", "정치", "뉴스"],
}

# 콘텐츠 유형별 맥락 질문
CONTEXTUAL_QUESTIONS = {
    "튜토리얼/하우투": [
        {"key": "steps", "question": "몇 단계로 나눌 수 있나요?", "example": "3단계, 5단계 등"},
    ],
    "리뷰/추천": [
        {"key": "products", "question": "어떤 제품/서비스를 리뷰하나요?", "example": "카메라, 화장품 등"},
    ],
    "먹방/맛집탐방": [
        {"key": "food", "question": "어떤 음식/메뉴를 다루나요?", "example": "라면, 초밥 등"},
    ],
    "비포애프터/변신": [
        {"key": "change", "question": "어떤 변화를 보여주나요?", "example": "다이어트, 방 정리 등"},
    ],
    "챌린지/트렌드": [
        {"key": "trend", "question": "참고하는 트렌드/챌린지가 있나요?", "example": "틱톡 트렌드명 등"},
    ],
    "GRWM/루틴": [
        {"key": "situation", "question": "어떤 상황의 준비 과정인가요?", "example": "출근, 데이트, 면접 등"},
    ],
    "랭킹/비교": [
        {"key": "items", "question": "비교할 항목은 몇 가지인가요?", "example": "3개, 5개 등"},
    ],
}

# 공통 질문
COMMON_QUESTIONS = [
    {
        "key": "target",
        "question": "타겟 시청자는 누구인가요?",
        "example": "20대 여성, 카페 창업자 등",
    },
    {
        "key": "duration",
        "question": "영상 길이는?",
        "choices": ["30초 이내", "30~60초", "60초 이상"],
    },
    {
        "key": "environment",
        "question": "촬영 환경은?",
        "example": "장소, 장비, 인물 출연 여부",
    },
    {
        "key": "key_message",
        "question": "핵심 메시지나 차별점이 있다면?",
    },
]


def detect_content_type(idea: str) -> tuple[str, str]:
    """아이디어 텍스트에서 콘텐츠 유형과 분야를 추정.

    Returns:
        (content_type, content_field) 튜플. 매칭 없으면 빈 문자열.
    """
    idea_lower = idea.lower()

    # 콘텐츠 유형 매칭
    content_type = ""
    best_type_score = 0
    for ctype, keywords in CONTENT_TYPE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in idea_lower)
        if score > best_type_score:
            best_type_score = score
            content_type = ctype

    # 콘텐츠 분야 매칭
    content_field = ""
    best_field_score = 0
    for cfield, keywords in CONTENT_FIELD_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in idea_lower)
        if score > best_field_score:
            best_field_score = score
            content_field = cfield

    return content_type, content_field


def find_matching_videos(idea: str, videos: list) -> list:
    """아이디어와 관련된 레퍼런스 영상을 필터링.

    content_type, content_field, title에서 키워드 매칭.
    """
    idea_lower = idea.lower()
    # 아이디어에서 키워드 추출 (2글자 이상 단어)
    words = [w for w in idea_lower.replace(",", " ").split() if len(w) >= 2]

    scored = []
    for v in videos:
        score = 0
        searchable = " ".join([
            v.get("title", ""),
            v.get("content_type", ""),
            v.get("content_field", ""),
            v.get("summary", ""),
        ]).lower()

        for word in words:
            if word in searchable:
                score += 1

        if score > 0:
            scored.append((score, v))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [v for _, v in scored]


def generate_questions(idea: str, content_type: str) -> list[dict]:
    """공통 질문 + 콘텐츠 유형별 맥락 질문 생성."""
    questions = list(COMMON_QUESTIONS)

    contextual = CONTEXTUAL_QUESTIONS.get(content_type, [])
    if contextual:
        questions.extend(contextual)

    return questions


def _calculate_time_sections(duration_str: str) -> dict:
    """영상 길이 문자열로부터 각 섹션 시간 배분 계산."""
    if "30초 이내" in duration_str:
        total = 30
    elif "60초 이상" in duration_str:
        total = 90
    else:
        total = 60

    # 훅: ~10%, 전개: ~80%, CTA: ~10%
    hook_end = max(2, round(total * 0.1))
    cta_start = total - max(3, round(total * 0.1))

    return {
        "hook": f"0~{hook_end}초",
        "development": f"{hook_end}~{cta_start}초",
        "cta": f"{cta_start}~{total}초",
        "total": total,
    }


def _recommend_pattern(patterns: dict, major: str, content_type: str, content_field: str, videos: list) -> dict:
    """선택 안 된 대항목에 대해 유사 영상 기반 패턴 추천."""
    major_key_map = {"훅": "hook", "전개방식": "development", "CTA": "cta"}
    video_key = major_key_map.get(major, "")

    # 유사 영상에서 가장 많이 사용된 패턴 찾기
    category_counts = {}
    for v in videos:
        pat = v.get(video_key, {})
        cat = pat.get("category", "")
        if cat:
            category_counts[cat] = category_counts.get(cat, 0) + 1

    # 가장 많이 사용된 소항목
    if category_counts:
        best_cat = max(category_counts, key=category_counts.get)
    else:
        # 영상이 없으면 패턴북에서 첫 번째 소항목 선택
        subcats = patterns.get(major, {})
        best_cat = next(iter(subcats), "")

    # 해당 소항목의 첫 번째 템플릿
    templates = patterns.get(major, {}).get(best_cat, [])
    best_template = templates[0] if templates else ""

    return {
        "category": best_cat,
        "templates": [best_template] if best_template else [],
        "is_recommendation": True,
    }


def generate_plan(
    idea: str,
    selected_refs: dict,
    answers: dict,
    patterns: dict,
    videos: list,
) -> dict:
    """모든 입력을 조합하여 기획안 생성.

    Args:
        idea: 사용자 아이디어 텍스트
        selected_refs: 선택된 레퍼런스 패턴 {"훅": {...}, "전개방식": {...}, "CTA": {...}}
                       또는 비어있음 (참고 안 함)
        answers: 질문 답변 dict
        patterns: 전체 패턴북 데이터
        videos: 전체 비디오 목록
    """
    content_type, content_field = detect_content_type(idea)
    duration_str = answers.get("duration", "30~60초")
    time_sections = _calculate_time_sections(duration_str)

    # 관련 영상 찾기 (참고 레퍼런스 및 추천용)
    matching_videos = find_matching_videos(idea, videos)

    sections = []
    major_labels = {"훅": "hook", "전개방식": "development", "CTA": "cta"}

    for major, eng_key in major_labels.items():
        ref = selected_refs.get(major)

        if ref and not ref.get("is_recommendation"):
            # 사용자가 선택한 패턴
            category = ref.get("category", "")
            templates = ref.get("templates", [])
            direction = _generate_direction(
                major, category, templates, idea, answers
            )
            sections.append({
                "name": major,
                "time": time_sections[eng_key],
                "pattern_category": category,
                "pattern_template": " / ".join(templates) if templates else "",
                "direction": direction,
                "is_recommendation": False,
            })
        else:
            # 자동 추천
            rec = _recommend_pattern(patterns, major, content_type, content_field, matching_videos or videos)
            category = rec["category"]
            templates = rec["templates"]
            direction = _generate_direction(
                major, category, templates, idea, answers
            )
            sections.append({
                "name": major,
                "time": time_sections[eng_key],
                "pattern_category": category,
                "pattern_template": " / ".join(templates) if templates else "",
                "direction": direction,
                "is_recommendation": True,
            })

    # 관련 레퍼런스 영상 (최대 3개)
    ref_videos = []
    for v in matching_videos[:3]:
        ref_videos.append({
            "title": v.get("title", ""),
            "content_type": v.get("content_type", ""),
            "content_field": v.get("content_field", ""),
            "hook_category": v.get("hook", {}).get("category", ""),
        })

    return {
        "idea": idea,
        "content_type": content_type or "(미분류)",
        "content_field": content_field or "(미분류)",
        "target": answers.get("target", ""),
        "duration": duration_str,
        "environment": answers.get("environment", ""),
        "key_message": answers.get("key_message", ""),
        "sections": sections,
        "references": ref_videos,
    }


def _generate_direction(
    major: str,
    category: str,
    templates: list,
    idea: str,
    answers: dict,
) -> str:
    """패턴과 아이디어를 결합하여 구체적 연출 방향을 생성."""
    idea_short = idea[:30] if len(idea) > 30 else idea
    key_message = answers.get("key_message", "")

    if major == "훅":
        if "비주얼" in category or "무자막" in category:
            return f"'{idea_short}' 관련 인상적인 비주얼로 시작 → 시청자 시선 고정"
        elif "ASMR" in (templates[0] if templates else ""):
            return f"'{idea_short}' 관련 ASMR 사운드로 시작"
        else:
            return f"'{idea_short}' 관련 {category} 적용 → 궁금증 유발"

    elif major == "전개방식":
        if "스텝" in category:
            steps = answers.get("steps", "3")
            return f"단계별로 과정 보여주기 ({steps}단계) → 완성 클로즈업"
        elif "리스트" in category:
            return f"핵심 포인트를 순차적으로 나열"
        elif "루틴" in category or "프로세스" in category:
            return f"'{idea_short}' 전체 과정을 시간순으로 촬영"
        elif "비포" in category or "애프터" in category:
            return f"변화 전후를 극적으로 대비"
        else:
            return f"'{idea_short}' 내용을 {category} 구조로 전개"

    elif major == "CTA":
        if "암시" in category:
            return "콘텐츠 자체의 매력으로 자연스러운 저장/공유 유도"
        elif "저장" in category:
            return f"'{key_message or idea_short}' → 나중에 참고할 수 있도록 저장 유도"
        elif "댓글" in category:
            return "시청자 경험/의견 질문으로 댓글 유도"
        else:
            return f"{category} 방식으로 시청자 액션 유도"

    return f"{category} 패턴 적용"


# ──────────────────────────── AI 추가 질문 생성 ────────────────────────────


def generate_ai_questions(
    idea: str,
    content_type: str,
    content_field: str,
    selected_refs: dict,
    answers: dict,
) -> list[dict]:
    """Claude API로 기획에 필요한 추가 질문을 생성.

    현재까지 입력된 정보를 분석하여 빠진 기획 요소를 파악하고
    3~5개의 추가 질문을 생성합니다.

    Returns:
        [{"key": "ai_q_1", "question": "...", "example": "..."}, ...]
    """
    refs_desc = ""
    if selected_refs:
        refs_parts = []
        for major, ref in selected_refs.items():
            cat = ref.get("category", "")
            tmpls = ref.get("templates", [])
            refs_parts.append(f"  - {major}: {cat} ({', '.join(tmpls)})")
        refs_desc = "\n".join(refs_parts)
    else:
        refs_desc = "  (선택 없음)"

    answers_desc = "\n".join(
        f"  - {k}: {v}" for k, v in answers.items() if v
    ) or "  (답변 없음)"

    prompt = f"""당신은 숏폼 영상 기획 전문 PD입니다.
아래 정보를 바탕으로, 스토리보드를 작성하기 전에 추가로 확인해야 할 질문을 3~5개 생성해주세요.

## 현재 입력된 정보

- 아이디어: {idea}
- 콘텐츠 유형: {content_type or '(미분류)'}
- 콘텐츠 분야: {content_field or '(미분류)'}

### 선택된 레퍼런스 패턴
{refs_desc}

### 기본 질문 답변
{answers_desc}

## 질문 생성 지침

- 이미 답변된 내용은 다시 묻지 마세요
- 스토리보드를 구체적으로 작성하기 위해 반드시 필요한 정보를 물어보세요
- 질문은 다음과 같은 영역을 다룰 수 있습니다:
  - 시청자의 관심을 끌 핵심 장면/비주얼
  - 영상의 톤앤매너 (유머, 진지, 감성 등)
  - 자막/텍스트 오버레이 스타일
  - BGM/사운드 분위기
  - 촬영 앵글/구도 선호
  - 영상에 반드시 포함할 핵심 내용
  - 참고할 만한 트렌드나 스타일

## 응답 형식 (JSON만 출력)
[
    {{"key": "ai_q_1", "question": "질문 내용", "example": "답변 예시"}},
    {{"key": "ai_q_2", "question": "질문 내용", "example": "답변 예시"}},
    ...
]

JSON만 출력하고 다른 텍스트는 포함하지 마세요."""

    response = _client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": prompt}],
    )

    return _parse_json(response.content[0].text)


# ──────────────────────────── 스토리보드 생성 ────────────────────────────


def generate_storyboard(
    idea: str,
    content_type: str,
    content_field: str,
    selected_refs: dict,
    answers: dict,
    ai_answers: dict,
    patterns: dict,
    videos: list,
) -> dict:
    """Claude API로 상세 스토리보드를 생성.

    Returns:
        {
            "overview": "전체 개요",
            "concept": "컨셉 설명",
            "total_duration": "60초",
            "timeline": [
                {
                    "time": "0~3초",
                    "section": "훅",
                    "description": "장면 설명",
                    "visual": "화면 구성",
                    "audio": "음성/BGM",
                    "text_overlay": "자막/텍스트",
                    "direction_note": "연출 노트"
                },
                ...
            ],
            "production_tips": ["촬영 팁1", ...],
            "key_message": "핵심 메시지"
        }
    """
    # 레퍼런스 패턴 설명
    refs_desc = ""
    if selected_refs:
        refs_parts = []
        for major, ref in selected_refs.items():
            cat = ref.get("category", "")
            tmpls = ref.get("templates", [])
            refs_parts.append(f"  - {major}: {cat} ({', '.join(tmpls)})")
        refs_desc = "\n".join(refs_parts)
    else:
        refs_desc = "  (선택 없음)"

    # 모든 답변 통합
    all_answers_parts = []
    for k, v in answers.items():
        if v:
            all_answers_parts.append(f"  - {k}: {v}")
    for k, v in ai_answers.items():
        if v:
            all_answers_parts.append(f"  - {k}: {v}")
    all_answers_desc = "\n".join(all_answers_parts) or "  (답변 없음)"

    # 패턴북 요약
    patterns_desc = ""
    for major, subcats in patterns.items():
        patterns_desc += f"\n### {major}\n"
        for subcat, templates in subcats.items():
            patterns_desc += f"  - {subcat}: {' / '.join(templates)}\n"

    # 유사 영상 레퍼런스
    matching = find_matching_videos(idea, videos)[:3]
    ref_videos_desc = ""
    if matching:
        for v in matching:
            hook_text = v.get("hook", {}).get("actual_text", "")
            dev_text = v.get("development", {}).get("actual_text", "")
            cta_text = v.get("cta", {}).get("actual_text", "")
            ref_videos_desc += (
                f"  - {v.get('title', '?')}: "
                f"훅={hook_text}, 전개={dev_text}, CTA={cta_text}\n"
            )
    else:
        ref_videos_desc = "  (유사 영상 없음)"

    duration_str = answers.get("duration", "30~60초")

    prompt = f"""당신은 숏폼 영상 기획 전문 PD입니다.
아래 정보를 바탕으로 최대한 상세하고 실제 촬영에 바로 활용할 수 있는 스토리보드를 작성해주세요.

## 입력 정보

- 아이디어: {idea}
- 콘텐츠 유형: {content_type or '(미분류)'}
- 콘텐츠 분야: {content_field or '(미분류)'}
- 영상 길이: {duration_str}

### 선택된 레퍼런스 패턴
{refs_desc}

### 질문 답변 (기본 + 추가)
{all_answers_desc}

### 참고 가능한 패턴북
{patterns_desc}

### 유사 영상 레퍼런스
{ref_videos_desc}

## 스토리보드 작성 지침

1. **전체 개요**: 영상의 컨셉, 톤앤매너, 타겟 시청자, 핵심 메시지를 요약
2. **타임라인**: 초 단위로 상세히 나누어 작성
   - 각 구간마다: 장면 설명, 화면 구성(비주얼), 음성/BGM, 자막/텍스트 오버레이, 연출 노트
   - 훅(첫 1~3초)은 특히 상세하게 — 시청자가 스크롤을 멈추는 순간이므로
   - 전개 부분은 핵심 내용별로 세분화
   - CTA는 자연스러우면서도 명확하게
3. **촬영 팁**: 실제 촬영 시 참고할 사항

## 응답 형식 (JSON만 출력)
{{
    "overview": "영상 전체 개요 (3~5문장)",
    "concept": "컨셉 한 줄 요약",
    "total_duration": "{duration_str}",
    "timeline": [
        {{
            "time": "0~3초",
            "section": "훅",
            "description": "이 구간에서 일어나는 일 상세 설명",
            "visual": "화면에 보이는 것 (앵글, 구도, 인물, 배경 등)",
            "audio": "음성 대사, BGM, 효과음 등",
            "text_overlay": "화면에 표시되는 자막/텍스트",
            "direction_note": "연출 포인트, 편집 기법 등"
        }},
        ...
    ],
    "production_tips": ["촬영/편집 팁 1", "팁 2", ...],
    "key_message": "영상의 핵심 메시지 한 줄"
}}

타임라인은 최소 5개 이상의 구간으로 세분화해주세요.
JSON만 출력하고 다른 텍스트는 포함하지 마세요."""

    response = _client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": prompt}],
    )

    return _parse_json(response.content[0].text)


def _parse_json(text: str):
    """Claude 응답에서 JSON 파싱."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        json_lines = []
        in_block = False
        for line in lines:
            if line.startswith("```") and not in_block:
                in_block = True
                continue
            elif line.startswith("```") and in_block:
                break
            elif in_block:
                json_lines.append(line)
        text = "\n".join(json_lines)
    return json.loads(text)
