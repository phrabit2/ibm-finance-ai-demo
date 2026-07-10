"""기존 generate_revenue_estimation 로직을 재사용해 Excel을 메모리(bytes)로 생성.

파일 시스템에 쓰지 않고 BytesIO로 반환하여 Streamlit download_button에 바로 넣을 수 있다.
"""

from io import BytesIO

# 기존 스크립트의 로직을 그대로 재사용 (복제 금지)
from generate_revenue_estimation import build_workbook

from .config import TEMPLATE_PATH


def safe_filename(contract_name: str) -> str:
    """파일명에 쓸 수 없는 문자/공백 제거 (기존 main()과 동일 규칙)."""
    name = contract_name or "contract"
    for ch in ['/', '\\', ':', '*', '?', '"', '<', '>', '|', ' ']:
        name = name.replace(ch, '_')
    return name


def generate_excel_from_data(data: dict, template_path=TEMPLATE_PATH) -> bytes:
    """분석 결과 dict를 받아 채워진 Excel 파일을 bytes로 반환한다.

    Args:
        data: 계약 분석 결과 JSON dict
        template_path: 템플릿 xlsx 경로 (기본: 프로젝트 번들 템플릿)

    Returns:
        xlsx 파일 내용 bytes
    """
    wb = build_workbook(data, str(template_path))
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def output_filename(data: dict) -> str:
    """계약명 기반 다운로드 파일명 생성."""
    contract_name = (
        data.get("contract_info", {}).get("contract_name", "contract")
    )
    return f"Revenue_Estimation_Result_{safe_filename(contract_name)}.xlsx"
