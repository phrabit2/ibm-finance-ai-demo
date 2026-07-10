"""IBM Consulting Advantage — Revenue Estimation Studio (Streamlit 앱).

계약서 DOCX 업로드 → ICA(Claude) 분석(JSON) → Revenue Estimation Excel 생성/다운로드.
"""

import json
import os
import sys
from pathlib import Path

# 프로젝트 루트를 import path에 추가 (generate_revenue_estimation, revenue_app)
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

# .env 지원 (선택)
try:
    from dotenv import load_dotenv

    # override=True: .env를 항상 우선 적용 (셸에 남은 오래된/오타 export가 가리는 것 방지)
    load_dotenv(ROOT / ".env", override=True)
except Exception:
    pass

from revenue_app import analyzer, docx_loader
from revenue_app.config import (
    API_KEY_ENV,
    APP_TITLE,
    DEFAULT_ASSISTANT_NAME,
    DEFAULT_GUIDE_PATH,
    ICA_MODEL,
    ICA_NAMESPACE,
    TEMPLATE_PATH,
)
from revenue_app.excel_builder import generate_excel_from_data, output_filename
from revenue_app.ui import summary, theme

st.set_page_config(page_title=APP_TITLE, page_icon="📊", layout="wide")
theme.inject_css()

NAMESPACES = ["chat-models", "assistants", "agents", "digital-workforce"]


# --- 세션 상태 초기화 -------------------------------------------------------
def _init_state():
    st.session_state.setdefault("analysis_json", None)
    st.session_state.setdefault("excel_bytes", None)
    st.session_state.setdefault("excel_error", None)


_init_state()


def _current_step() -> int:
    if st.session_state.analysis_json is None:
        return 1
    if st.session_state.excel_bytes is None:
        return 2
    return 3


def _reset():
    st.session_state.analysis_json = None
    st.session_state.excel_bytes = None
    st.session_state.excel_error = None


@st.cache_data(show_spinner=False)
def _cached_models(namespace: str, key_fingerprint: str, _api_key: str):
    """(models, error) 반환. error는 실패 원인 문자열(성공 시 None).

    _api_key는 앞의 언더스코어 때문에 캐시 키에서 제외된다(키 노출 방지). 대신
    key_fingerprint로 키가 바뀌면 캐시가 무효화된다.
    """
    return analyzer.probe_models(namespace, api_key=_api_key)


def _order_models(options: list, pin_label: str) -> list:
    """pin_label과 일치하는 항목을 맨 위로 올리고, 나머지는 라벨순 정렬."""
    pinned = [o for o in options if o.get("label", "").strip() == pin_label]
    rest = sorted(
        (o for o in options if o.get("label", "").strip() != pin_label),
        key=lambda o: o.get("label", "").lower(),
    )
    return pinned + rest


# --- 사이드바 ---------------------------------------------------------------
with st.sidebar:
    theme.sidebar_brand()
    theme.sidebar_steps(_current_step())

    st.divider()
    st.caption("ICA API 키")
    # 배포 데모: 사용자가 웹에서 직접 API 키를 입력한다.
    # (.env가 있으면 로컬 개발 편의를 위해 기본값으로 채워지지만, 배포 환경에는
    #  .env가 포함되지 않으므로 사용자가 직접 붙여넣어야 한다.)
    _env_key = os.environ.get(API_KEY_ENV, "").strip()
    api_key = st.text_input(
        API_KEY_ENV,
        value=_env_key,
        type="password",
        placeholder="여기에 ICA API 키를 붙여넣으세요",
        help="ICA UI → Settings → API Keys → ICA APIs 에서 발급한 키를 입력하세요. "
        "키는 이 세션에서만 사용되며 저장되지 않습니다.",
    ).strip()
    has_key = bool(api_key)
    if has_key:
        st.success("API 키 입력됨", icon="✅")
    else:
        st.warning("API 키를 입력하세요.", icon="⚠️")
        st.caption("위 입력란에 ICA API 키를 붙여넣으면 모델 목록이 조회됩니다.")

    st.divider()
    st.caption("ICA 연결 설정")
    namespace = st.selectbox(
        "네임스페이스",
        NAMESPACES,
        index=NAMESPACES.index(ICA_NAMESPACE) if ICA_NAMESPACE in NAMESPACES else 0,
        help="chat-models=원시 모델, assistants/agents=검색·도구 지원 가능",
    )

    # 모델 목록 조회 (실패 시 수동 입력). 항목: {label(name), value(id)}
    key_fp = api_key[-6:] if has_key else ""
    raw_models, models_error = (
        _cached_models(namespace, key_fp, api_key) if has_key else ([], None)
    )
    if raw_models:
        options = _order_models(raw_models, DEFAULT_ASSISTANT_NAME)
        # 기본 선택 인덱스: 고정 항목이 있으면 0, 아니면 ICA_MODEL(value)과 매칭
        default_idx = 0
        if not any(o["label"].strip() == DEFAULT_ASSISTANT_NAME for o in options):
            for i, o in enumerate(options):
                if ICA_MODEL and o["value"] == ICA_MODEL:
                    default_idx = i
                    break
        sel_idx = st.selectbox(
            "모델",
            range(len(options)),
            index=default_idx,
            format_func=lambda i: options[i]["label"],
            help="assistants/agents는 이름으로 표시되고, 내부적으로는 해당 ID로 호출됩니다.",
        )
        model = options[sel_idx]["value"]
        st.caption(f"model id: {model}")
    else:
        model = st.text_input(
            "모델 ID (목록 조회 실패 — 직접 입력)",
            value=ICA_MODEL,
            placeholder="예: claude-3-5-sonnet",
        )
        if has_key:
            if models_error:
                st.error(f"모델 목록 조회 실패: {models_error}")
            st.caption(
                "이 앱이 배포 서버(예: Streamlit Cloud)에서 실행 중이라면, ICA 게이트웨이가 "
                "해당 서버 IP를 차단(Cloudflare/방화벽)했을 수 있습니다. 위 오류 메시지를 확인하세요."
            )

    # --- 연결 진단 (배포 환경 디버깅용) --------------------------------------
    with st.expander("🔧 연결 진단"):
        st.caption("현재 실행 서버에서 ICA 게이트웨이에 실제로 연결되는지 즉시 확인합니다.")
        if st.button("연결 테스트", use_container_width=True, disabled=not has_key):
            with st.spinner("ICA에 연결 시도 중…"):
                _models, _err = analyzer.probe_models(namespace, api_key=api_key)
            if _err:
                st.error(f"실패: {_err}")
            else:
                st.success(f"성공: 모델 {len(_models)}개 조회됨")

    st.divider()
    if st.button("전체 초기화", use_container_width=True):
        _reset()
        st.rerun()


# --- 메인 -------------------------------------------------------------------
theme.render_header()

# Step 1: 파일 업로드
theme.step_title(1, "계약서 업로드")
col_a, col_b = st.columns(2)
with col_a:
    contract_file = st.file_uploader(
        "계약서 (DOCX, 필수)", type=["docx"], key="contract_upload"
    )
with col_b:
    guide_file = st.file_uploader(
        "USGAAP_ASC606 가이드 (DOCX, 선택 — 미업로드 시 기본 가이드 사용)",
        type=["docx"],
        key="guide_upload",
    )
    if guide_file is None:
        if DEFAULT_GUIDE_PATH.exists():
            st.caption(f"기본 가이드 사용: {DEFAULT_GUIDE_PATH.name}")
        else:
            st.caption("⚠️ 기본 가이드 파일을 찾을 수 없습니다. 직접 업로드하세요.")

# 환율 지침 (선택) — ICA 검색이 불가한 모델일 때 수동 폴백
with st.expander("환율 지침 (선택 — 검색 미지원 모델용 폴백)"):
    st.caption(
        "검색·도구가 되는 네임스페이스/모델이면 자동 조회됩니다. "
        "아래 값을 입력하면 해당 값을 강제로 사용합니다."
    )
    ex_cols = st.columns(3)
    with ex_cols[0]:
        ex_rate = st.number_input(
            "USD→KRW 환율", min_value=0.0, value=0.0, step=0.01, format="%.2f"
        )
    with ex_cols[1]:
        ex_date = st.text_input("기준일 (YYYY-MM-DD)", value="")
    with ex_cols[2]:
        ex_source = st.text_input("출처", value="")


def _build_exchange_hint() -> str | None:
    if ex_rate and ex_rate > 0:
        parts = [f"USD_to_KRW rate = {ex_rate}"]
        if ex_date:
            parts.append(f"base_date = {ex_date}")
        if ex_source:
            parts.append(f"source = {ex_source}")
        return ", ".join(parts)
    return None


analyze_clicked = st.button(
    "분석 시작",
    type="primary",
    disabled=(contract_file is None or not has_key or not model),
    use_container_width=False,
)

if analyze_clicked:
    try:
        with st.status("계약서를 분석하는 중…", expanded=True) as status:
            status.write("계약서 텍스트를 추출하는 중…")
            contract_text = docx_loader.extract_text(contract_file)
            if not contract_text.strip():
                raise analyzer.AnalysisError("계약서에서 텍스트를 추출하지 못했습니다.")

            if guide_file is not None:
                guide_text = docx_loader.extract_text(guide_file)
            elif DEFAULT_GUIDE_PATH.exists():
                guide_text = docx_loader.extract_text(str(DEFAULT_GUIDE_PATH))
            else:
                guide_text = ""

            result = analyzer.analyze(
                contract_text,
                guide_text,
                model=model,
                namespace=namespace,
                api_key=api_key,
                exchange_hint=_build_exchange_hint(),
                progress=status.write,
            )

            st.session_state.analysis_json = result
            st.session_state.excel_bytes = None
            st.session_state.excel_error = None
            status.update(label="분석 완료", state="complete")
    except analyzer.AnalysisError as exc:
        st.error(f"분석 실패: {exc}")
    except Exception as exc:  # noqa: BLE001
        st.error(f"예상치 못한 오류: {exc}")


# Step 2: 분석 결과 (JSON)
data = st.session_state.analysis_json
if data is not None:
    theme.step_title(2, "분석 결과 (JSON)")
    st.json(data, expanded=False)

    with st.expander("JSON 직접 편집 / 보정"):
        edited = st.text_area(
            "필요 시 JSON을 수정한 뒤 '적용'을 누르세요.",
            value=json.dumps(data, ensure_ascii=False, indent=2),
            height=300,
            key="json_editor",
        )
        if st.button("수정 내용 적용"):
            try:
                st.session_state.analysis_json = json.loads(edited)
                st.session_state.excel_bytes = None
                st.success("JSON을 적용했습니다.")
                st.rerun()
            except json.JSONDecodeError as exc:
                st.error(f"JSON 형식 오류: {exc}")

    # Step 3: 요약 미리보기
    theme.step_title(3, "요약 미리보기")
    try:
        summary.render_summary(st.session_state.analysis_json)
    except Exception as exc:  # noqa: BLE001
        st.warning(f"요약 렌더링 중 문제가 발생했습니다: {exc}")

    # Step 4: Excel 생성 / 다운로드
    theme.step_title(4, "Revenue Estimation Excel")
    if not TEMPLATE_PATH.exists():
        st.error(f"템플릿을 찾을 수 없습니다: {TEMPLATE_PATH}")
    else:
        if st.button("Excel 생성", type="primary"):
            try:
                st.session_state.excel_bytes = generate_excel_from_data(
                    st.session_state.analysis_json
                )
                st.session_state.excel_error = None
            except Exception as exc:  # noqa: BLE001
                st.session_state.excel_bytes = None
                st.session_state.excel_error = str(exc)

        if st.session_state.excel_error:
            st.error(f"Excel 생성 실패: {st.session_state.excel_error}")

        if st.session_state.excel_bytes:
            fname = output_filename(st.session_state.analysis_json)
            st.success("Excel 생성 완료. 아래 버튼으로 내려받으세요.")
            st.download_button(
                label=f"⬇ {fname} 다운로드",
                data=st.session_state.excel_bytes,
                file_name=fname,
                mime=(
                    "application/vnd.openxmlformats-officedocument"
                    ".spreadsheetml.sheet"
                ),
                use_container_width=False,
            )
