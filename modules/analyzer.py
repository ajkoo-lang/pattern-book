"""Claude API 기반 콘텐츠 분석 - 영상 통째로 분석."""

import json

import anthropic

from config import CLAUDE_MODEL, MAX_TOKENS


client = anthropic.Anthropic()


def analyze_video(
    video_b64: str,
    categories: dict,
    existing_patterns: dict,
) -> dict:
    """영상을 통째로 Claude에 전송하여 분류 + 패턴 추출을 1회 호출로 수행.

    Returns:
        {
            "classification": {
                "content_type": str,
                "content_field": str,
                "summary": str,
                "new_type": str | None,
                "new_field": str | None,
            },
            "patterns": {
                "hook": { "category", "template", "actual_text", "is_new_category", "is_new_template" },
                "development": { ... },
                "cta": { ... },
                "analysis_note": str,
            }
        }
    """
    types_list = ", ".join(categories["content_types"])
    fields_list = ", ".join(categories["content_fields"])
    patterns_desc = _format_patterns_for_prompt(existing_patterns)

    prompt = f"""당신은 숏폼 영상 콘텐츠 패턴 분석 전문가입니다.
첨부된 영상을 시청하고 다음 두 가지를 분석해주세요.

## 1. 콘텐츠 분류

### 콘텐츠 유형 (다음 중 선택, 해당 없으면 새 유형 제안)
{types_list}

### 콘텐츠 분야 (다음 중 선택, 해당 없으면 새 분야 제안)
{fields_list}

## 2. 패턴 추출 (훅 / 전개방식 / CTA)

### 현재 등록된 패턴 분류 체계
{patterns_desc}

각 대항목(훅, 전개방식, CTA)에 대해:
1. 기존 소항목 중 가장 적합한 것을 선택하세요
2. 기존 패턴 템플릿 중 이 영상의 실제 내용을 포괄할 수 있는 것을 선택하세요
3. 일치하는 것이 없으면 새로운 소항목/템플릿을 제안하세요

### 중요: template과 actual_text의 위계 관계
- template: 추상화된 재사용 가능한 패턴 (X, Y 등의 변수 포함)
  예) "X하는 사람 99%가 모르는 Y", "저장해두고 다음에 X 할 때 참고하세요"
- actual_text: 이 영상에서 template이 구체화된 실제 텍스트/장면
  예) "쿠션 바르는 사람 99%가 모르는 꿀팁", "저장해두고 다음에 쿠션 살 때 참고하세요"
- template에 변수(X, Y)를 대입하면 actual_text가 되어야 합니다
- template은 반드시 actual_text보다 추상적이어야 합니다 (동일하면 안 됨, 영상이 템플릿을 그대로 사용한 경우만 예외)
- 기존 template이 actual_text를 논리적으로 포괄하지 못하면, 새 template을 제안하세요
- 내용이 다른 영상에 억지로 기존 template을 끼워맞추지 마세요

## 3. 핵심 반복 표현 (Key Expressions)

영상 전반에서 **반복적으로 등장하는 표현**을 추출하세요:
- 리프레인/후렴구처럼 반복되는 핵심 문구
- 장면 전환마다 반복되는 캐치프레이즈
- 텍스트 오버레이나 음성으로 2회 이상 반복되는 표현

없으면 빈 배열 []로 응답하세요.

## 응답 형식 (JSON만 출력)
{{
    "classification": {{
        "content_type": "유형",
        "content_field": "분야",
        "summary": "영상 내용 한 줄 요약 (30자 이내)",
        "new_type": null,
        "new_field": null
    }},
    "patterns": {{
        "hook": {{
            "category": "소항목명",
            "template": "추상화된 패턴 템플릿 (X/Y 변수 포함)",
            "actual_text": "이 영상에서 template이 구체화된 실제 텍스트/장면",
            "is_new_category": false,
            "is_new_template": false
        }},
        "development": {{
            "category": "소항목명",
            "template": "추상화된 전개 패턴 (구체적 내용은 변수로)",
            "actual_text": "이 영상의 실제 전개 방식 설명",
            "is_new_category": false,
            "is_new_template": false
        }},
        "cta": {{
            "category": "소항목명",
            "template": "추상화된 CTA 패턴 (X/Y 변수 포함)",
            "actual_text": "이 영상의 실제 CTA 텍스트/장면",
            "is_new_category": false,
            "is_new_template": false
        }},
        "analysis_note": "패턴 분석에 대한 간단한 메모"
    }},
    "key_expressions": [
        {{
            "phrase": "반복되는 구체적 표현",
            "count": 3,
            "context": "어떤 맥락에서 반복되는지 설명"
        }}
    ]
}}

JSON만 출력하고 다른 텍스트는 포함하지 마세요."""

    content = [
        {
            "type": "video",
            "source": {
                "type": "base64",
                "media_type": "video/mp4",
                "data": video_b64,
            },
        },
        {"type": "text", "text": prompt},
    ]

    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": content}],
    )

    return _parse_json_response(response.content[0].text)


def _format_patterns_for_prompt(patterns: dict) -> str:
    """패턴 데이터를 프롬프트용 텍스트로 포맷."""
    lines = []
    for major, subcats in patterns.items():
        lines.append(f"\n### {major}")
        for subcat, templates in subcats.items():
            templates_str = " / ".join(templates)
            lines.append(f"  - {subcat}: {templates_str}")
    return "\n".join(lines)


def _parse_json_response(text: str) -> dict:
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
