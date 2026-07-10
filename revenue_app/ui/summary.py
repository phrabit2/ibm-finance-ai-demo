"""분석 결과 JSON → 요약 미리보기 렌더링 (지표 카드 / 지급일정 / 리스크 / 요약)."""

import pandas as pd
import streamlit as st

from .theme import metric_card


def _fmt_amount(contract_info: dict) -> str:
    amt = contract_info.get("contract_amount", {})
    formatted = amt.get("formatted")
    if formatted:
        return str(formatted)
    value = amt.get("value")
    currency = amt.get("currency", "")
    if isinstance(value, (int, float)):
        return f"{value:,.0f} {currency}".strip()
    return "—"


def render_summary(data: dict):
    """계약 요약을 카드/표로 렌더링한다."""
    contract_info = data.get("contract_info", {}) or {}
    project_type = contract_info.get("project_type", {}) or {}
    exchange = (data.get("exchange_rate", {}) or {}).get("USD_to_KRW", {}) or {}

    # --- 지표 카드 (2행) ---
    row1 = st.columns(3)
    with row1[0]:
        metric_card("계약명", str(contract_info.get("contract_name", "—")))
    with row1[1]:
        metric_card("계약금액 (VAT 제외)", _fmt_amount(contract_info))
    with row1[2]:
        months = contract_info.get("duration_months", "—")
        start = contract_info.get("project_start_date", "")
        end = contract_info.get("project_end_date", "")
        sub = f"{start} ~ {end}".strip(" ~") if (start or end) else ""
        metric_card("기간", f"{months} 개월" if months != "—" else "—", sub)

    row2 = st.columns(3)
    with row2[0]:
        category = project_type.get("category", "—")
        method = project_type.get("method", "")
        metric_card("프로젝트 유형", str(category), str(method))
    with row2[1]:
        rate = exchange.get("rate", "—")
        base = exchange.get("base_date", "")
        rate_str = f"₩{rate:,.2f}" if isinstance(rate, (int, float)) else str(rate)
        metric_card("적용 환율 (USD→KRW)", rate_str, f"기준일 {base}" if base else "")
    with row2[2]:
        billing = contract_info.get("billing_cycle", {}) or {}
        arrears = billing.get("next_month_billing")
        arrears_str = "Yes" if arrears else ("No" if arrears is not None else "—")
        metric_card("익월청구", arrears_str, str(billing.get("payment_structure", "")))

    # --- 지급 일정 ---
    payment_schedule = data.get("payment_schedule", []) or []
    if payment_schedule:
        st.markdown("**지급 일정 (Payment Schedule)**")
        df = pd.DataFrame(payment_schedule)
        preferred = [
            "payment_no", "type", "date", "percentage",
            "amount", "condition", "milestone",
        ]
        cols = [c for c in preferred if c in df.columns] + [
            c for c in df.columns if c not in preferred
        ]
        df = df[cols]
        if "amount" in df.columns:
            df["amount"] = df["amount"].apply(
                lambda v: f"{v:,.0f}" if isinstance(v, (int, float)) else v
            )
        st.dataframe(df, use_container_width=True, hide_index=True)

    # --- 리스크 체크리스트 ---
    key_risks = (
        (data.get("contract_risk_checklist", {}) or {}).get("key_risks", []) or []
    )
    if key_risks:
        st.markdown("**주요 리스크 (Key Risks)**")
        rdf = pd.DataFrame(key_risks)
        preferred = [
            "category", "description", "impact", "probability", "mitigation",
        ]
        cols = [c for c in preferred if c in rdf.columns] + [
            c for c in rdf.columns if c not in preferred and c != "risk_id"
        ]
        st.dataframe(rdf[cols], use_container_width=True, hide_index=True)

    # --- 프로젝트 요약 ---
    summary = data.get("project_summary", {}) or {}
    if summary:
        st.markdown("**프로젝트 요약**")
        desc = summary.get("description")
        if desc:
            st.write(desc)
        comps = summary.get("main_components") or []
        locs = summary.get("locations") or []
        cols = st.columns(2)
        with cols[0]:
            if comps:
                st.caption("주요 구성요소")
                st.markdown("\n".join(f"- {c}" for c in comps))
        with cols[1]:
            if locs:
                st.caption("위치")
                st.markdown("\n".join(f"- {loc}" for loc in locs))
