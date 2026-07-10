"""IBM Carbon 테마 헬퍼: CSS 주입, 헤더, 섹션 제목, 사이드바 스텝, 지표 카드."""

import html

import streamlit as st

from ..config import APP_TITLE, APP_SUBTITLE, STYLES_PATH


def inject_css():
    """assets/styles.css를 페이지에 주입한다."""
    try:
        css = STYLES_PATH.read_text(encoding="utf-8")
    except OSError:
        return
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# IBM 8-bar 로고를 흉내낸 줄무늬 워드마크 (배경 스트라이프를 글자에 clip)
_IBM_LOGO = '<span class="ibm-logo">IBM</span>'


def render_header():
    """IBM Carbon UI Shell 스타일 상단 앱바 + 페이지 헤더."""
    st.markdown(
        f"""
        <div class="ibm-appbar">
          {_IBM_LOGO}
          <span class="ibm-appbar-sep"></span>
          <span class="ibm-appbar-suite">Consulting&nbsp;Advantage</span>
          <span class="ibm-appbar-spacer"></span>
          <span class="ibm-appbar-env">Revenue&nbsp;Estimation</span>
        </div>
        <div class="ibm-header">
          <h1>{html.escape(APP_TITLE)}</h1>
          <p>{html.escape(APP_SUBTITLE)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def step_title(number: int, text: str):
    """번호가 붙은 섹션 제목."""
    st.markdown(
        f'<div class="ibm-step"><span class="ibm-step-num">{number}</span>'
        f"{html.escape(text)}</div>",
        unsafe_allow_html=True,
    )


def sidebar_brand():
    """사이드바 상단 IBM 브랜드 마크."""
    st.markdown(
        f"""
        <div class="ibm-side-brand">
          {_IBM_LOGO}
          <div class="ibm-side-brand-text">
            <div class="ibm-side-brand-suite">Consulting Advantage</div>
            <div class="ibm-side-brand-app">Revenue Estimation Studio</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_steps(current: int):
    """사이드바 진행 상태 리스트. current: 1=업로드 2=분석 3=생성."""
    labels = ["계약서 업로드", "AI 분석", "Excel 생성"]
    items = []
    for idx, label in enumerate(labels, start=1):
        if idx < current:
            cls, mark = "done", "✓ "
        elif idx == current:
            cls, mark = "active", "▶ "
        else:
            cls, mark = "", "○ "
        items.append(f'<li class="{cls}">{mark}{html.escape(label)}</li>')
    st.markdown(
        f'<ul class="ibm-steplist">{"".join(items)}</ul>',
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, sub: str = ""):
    """단일 지표 카드 HTML을 렌더링한다."""
    sub_html = (
        f'<div class="ibm-card-sub">{html.escape(sub)}</div>' if sub else ""
    )
    st.markdown(
        f"""
        <div class="ibm-card">
          <div class="ibm-card-label">{html.escape(label)}</div>
          <div class="ibm-card-value">{html.escape(value)}</div>
          {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
