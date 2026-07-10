# Revenue Estimation Studio — 개발 기획 문서

> 이 문서는 기존 `IBM-FINANCE-AI` 프로젝트를 Streamlit 웹 UI로 만들기 위한 기획/설계 및 실제 구현 내용을 정리한 것이다.

---

## 1. 배경 (Context)

기존 프로젝트는 **2단계 수동 워크플로우**였다.

1. **1단계 (수동)**: 사람이 계약서 DOCX + `USGAAP_ASC606` 가이드를 Bob(AI)에게 주고, `BOB_분석요청_프롬프트.md`의 프롬프트로 분석을 요청해 `계약분석결과_{계약명}.json`을 만든다.
2. **2단계 (스크립트)**: `generate_revenue_estimation.py`가 그 JSON + `Revenue_Estimation_Result_Template.xlsx`를 읽어 `Revenue_Estimation_Result_{계약명}.xlsx`를 생성한다.

**문제**: 1단계가 완전히 수동(복사/붙여넣기/파일 저장)이고 2단계는 CLI라 비개발자가 쓰기 어렵다.

**목표**: 계약서 DOCX 업로드 → Claude API 자동 분석(JSON) → 기존 로직으로 Excel 생성 → 요약 미리보기 + 다운로드까지 이어지는 **단일 Streamlit 웹 앱**. IBM 기업형(Carbon) 디자인 적용.

---

## 2. 확정된 결정 사항

| 항목 | 결정 |
|---|---|
| 범위 | **1+2단계 통합** (DOCX → Claude → JSON → Excel) |
| 결과 표시 | **다운로드 + 요약 미리보기** |
| 디자인 | **IBM 기업형 (Carbon 스타일)** |
| 환율 수집 | **Claude `web_search` 서버툴**로 분석 중 자동 수집 (프롬프트 의도 유지) |
| API 인증 | **환경변수 `ANTHROPIC_API_KEY`** (`.env` 지원) |

**핵심 원칙**: 기존 Excel 생성 로직(`generate_revenue_estimation.py`)은 **재사용**하고 복제하지 않는다. 웹 계층은 그 위에 얇게 얹는다.

---

## 3. 아키텍처 & 디렉토리 구성

```
ibm-finance-ai-main/
├── app.py                            # Streamlit 진입점 (레이아웃/흐름/세션상태)
├── revenue_app/                      # 웹 로직 패키지
│   ├── __init__.py
│   ├── agents.md                     # (본 문서) 개발 기획
│   ├── config.py                     # 모델ID, 경로, IBM 색상 상수
│   ├── prompt.py                     # BOB 분석 프롬프트 이관 + build_prompt()
│   ├── docx_loader.py                # python-docx로 DOCX→텍스트 추출
│   ├── analyzer.py                   # Claude 호출: DOCX텍스트+프롬프트 → 분석 JSON
│   ├── excel_builder.py              # generate_revenue_estimation 함수 재사용 → BytesIO 반환
│   └── ui/
│       ├── __init__.py
│       ├── theme.py                  # CSS 주입, 헤더/스텝 인디케이터, 지표 카드
│       └── summary.py                # JSON → 요약 카드/표 렌더링
├── .streamlit/config.toml            # IBM Carbon 테마(색/폰트)
├── assets/styles.css                 # IBM Plex Sans + Carbon 커스텀 CSS
├── generate_revenue_estimation.py    # 기존 — build_workbook/generate 로직 재사용
├── Revenue_Estimation_Result_Template.xlsx
├── inputfile/USGAAP_ASC606_...docx   # 가이드 기본값으로 번들
└── requirements.txt                  # streamlit / python-dotenv 추가, anthropic 상향
```

---

## 4. 컴포넌트별 책임 & 구현 노트

### `revenue_app/prompt.py`
- `BOB_분석요청_프롬프트.md` 본문을 `ANALYSIS_INSTRUCTIONS` 상수로 이관.
- `build_prompt(contract_text, guide_text) -> str`: 계약서/가이드 텍스트를 프롬프트에 끼워넣음.

### `revenue_app/docx_loader.py`
- `python-docx` 사용. `extract_text(file) -> str`로 문단 + 표 셀 텍스트 추출.
- DOCX는 Claude의 `document` 입력(PDF 전용)으로 못 넣으므로 **텍스트로 추출해 프롬프트에 포함**.

### `revenue_app/analyzer.py` — Claude 호출 (핵심)
- SDK: `anthropic`. `Anthropic()` 무인자 생성 → `ANTHROPIC_API_KEY` 자동 사용.
- 모델: `claude-opus-4-8`, `thinking={"type": "adaptive"}` **명시** (Opus 4.8은 미지정 시 thinking off).
- 환율: `tools=[web_search_20260209]` 서버툴로 "전일 종가 원달러 환율" 검색.
- 긴 응답 대비 **스트리밍**(`client.messages.stream`) + `max_tokens≈16000`, `get_final_message()`로 타임아웃 보호.
- 서버툴 루프: `stop_reason == "pause_turn"`이면 재전송으로 재개 (최대 `MAX_PAUSE_RESUMES`회).
- JSON 파싱: `extract_json()`이 코드펜스(```json```) 제거 + 첫 `{`~마지막 `}` 구간 취해 `json.loads`. 실패 시 `AnalysisError`.
- (참고) web_search는 citations를 유발할 수 있어 구조화 출력(`output_config.format`)과 충돌 가능 → 텍스트→robust 파싱 방식 채택.

### `revenue_app/excel_builder.py` — 기존 로직 재사용
- `generate_revenue_estimation.build_workbook`을 import해서 사용.
- `generate_excel_from_data(data, template_path) -> bytes`: `build_workbook`으로 채운 뒤 `wb.save(BytesIO())`로 메모리 저장 → bytes 반환.
- `output_filename(data)`: 계약명 기반 안전한 다운로드 파일명 생성.

### `generate_revenue_estimation.py` (기존, 소폭 리팩터)
- `generate_excel(json_path, template, output_path)`을 **`build_workbook(data, template)` + `generate_excel(...)`** 로 분리.
- `build_workbook`: 파일경로 비의존, 채워진 `openpyxl.Workbook` 반환 → CLI/웹 공통 재사용.
- CLI `main()` 동작은 그대로 유지(하위호환).

### `app.py` — 레이아웃 & 흐름
`st.session_state`로 `analysis_json`, `excel_bytes`를 rerun 간 유지.
- **사이드바**: 타이틀, 3-스텝 진행 표시, API 키 감지 상태, 전체 초기화.
- **메인 4스텝**:
  1. **파일 업로드**: 계약서 DOCX(필수) + 가이드 DOCX(선택, 미업로드 시 번들 기본 가이드).
  2. **분석 결과(JSON)**: `st.json` + expander 내 편집용 `text_area`(수동 보정 후 재적용).
  3. **요약 미리보기**: 지표 카드(계약명/금액/기간/유형/환율/익월청구), 지급일정표, 리스크표, 프로젝트 요약.
  4. **Excel 생성/다운로드**: `generate_excel_from_data` → `st.download_button`.

### 디자인 (IBM Carbon)
- `.streamlit/config.toml`: `primaryColor=#0f62fe`, `backgroundColor=#ffffff`, `secondaryBackgroundColor=#f4f4f4`, `textColor=#161616`.
- `assets/styles.css`: IBM Plex Sans 웹폰트, 각진 모서리(radius 0), 카드/표/버튼 Carbon 톤, 리스크 배지.
- `ui/theme.py`: 헤더 배너, 스텝 인디케이터, 지표 카드 헬퍼.

---

## 5. 재사용 대상 (신규 코드 최소화)
- `generate_revenue_estimation.py`: `build_workbook` / `fill_fact_sheet` / `fill_billing_case` / `fill_poc_case` / `fill_key_risks` / `format_project_type` / `generate_month_range` / `create_payment_dict`.
- `BOB_분석요청_프롬프트.md`: 프롬프트 본문(`prompt.py`로 이관).
- `Revenue_Estimation_Result_Template.xlsx`: 템플릿.
- `inputfile/USGAAP_ASC606_...docx`: 기본 가이드.

---

## 6. 실행 방법

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # 또는 .env 파일
streamlit run app.py
```

> ⚠️ `claude-opus-4-8`·`web_search_20260209`는 최신 `anthropic` SDK가 필요하다(`requirements.txt`에서 `anthropic>=0.69.0`). 구버전 SDK에서는 동작하지 않는다.

---

## 7. 검증 (End-to-End)

1. **오프라인 로직 대조**: 샘플 데이터로 웹 경로(`generate_excel_from_data`)와 기존 CLI(`generate_excel`) 결과를 셀 단위로 대조 → **완전 일치**(POC/Billing 분기 모두).
2. **분기 확인**: Managed Services/Fixed Payment → Billing_Case, Milestone/Implementation/Advisory → POC_Case (불필요 시트 삭제 포함).
3. **모듈/앱 기동**: 전 모듈 임포트·`app.py` 컴파일·DOCX 추출·JSON 파서·Streamlit 헤드리스 부팅(HTTP 200) 확인.
4. **엣지**: API 키 미설정 시 경고 + 버튼 비활성, DOCX 아닌 파일 거부, JSON 파싱 실패 시 오류 표시 및 재시도 안내.
