"""카테고리 분류/관리."""

from config import CATEGORIES_FILE
from modules.storage import read_json, write_json


def load_categories() -> dict:
    """카테고리 데이터 로드."""
    return read_json(CATEGORIES_FILE)


def save_categories(categories: dict):
    """카테고리 데이터 저장."""
    write_json(CATEGORIES_FILE, categories)


def add_content_type(categories: dict, new_type: str) -> dict:
    """새 콘텐츠 유형 추가."""
    if new_type not in categories["content_types"]:
        categories["content_types"].append(new_type)
        save_categories(categories)
    return categories


def add_content_field(categories: dict, new_field: str) -> dict:
    """새 콘텐츠 분야 추가."""
    if new_field not in categories["content_fields"]:
        categories["content_fields"].append(new_field)
        save_categories(categories)
    return categories


def get_type_list(categories: dict) -> list[str]:
    return categories["content_types"]


def get_field_list(categories: dict) -> list[str]:
    return categories["content_fields"]
