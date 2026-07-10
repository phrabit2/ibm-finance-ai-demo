"""DOCX 텍스트 추출 (python-docx).

Claude는 문서 입력으로 PDF만 직접 지원하므로, DOCX는 텍스트로 추출해
프롬프트에 포함한다. 문단 + 표 셀 텍스트를 모두 수집한다.
"""

from docx import Document


def extract_text(file) -> str:
    """업로드된 파일 객체(또는 경로)에서 문단/표 텍스트를 추출한다.

    Args:
        file: file-like 객체(Streamlit UploadedFile) 또는 파일 경로(str/Path)

    Returns:
        추출된 전체 텍스트
    """
    document = Document(file)
    parts = []

    # 문단
    for para in document.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    # 표 (셀 텍스트를 탭으로 구분, 행 단위 줄바꿈)
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                parts.append("\t".join(cells))

    return "\n".join(parts)
