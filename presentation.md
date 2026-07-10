# Revenue Estimation Studio — 세션 발표 자료

> 계약서(DOCX) 업로드 한 번으로 → AI 분석(JSON) → Revenue Estimation Excel 자동 생성/다운로드까지 이어지는 단일 웹 앱.
> 본 문서는 "무엇을, 왜, 어떻게 설계·구현했는가"를 발표하기 위한 스피커 노트입니다.

---

## 0. 한 줄 요약 (엘리베이터 피치)

기존에 **사람 손을 여러 번 거치던 2단계 수동 워크플로우**를,
계약서만 올리면 끝나는 **엔드투엔드 웹 앱**으로 통합했습니다.
핵심은 "새로 만들지 않고, 검증된 기존 로직 위에 얇은 웹 계층을 얹었다"는 점입니다.

---

## 1. 배경 — 왜 만들었나 (Problem)

기존 프로세스는 두 단계였고, 두 단계 모두 사람이 개입해야 했습니다.

| 단계 | 내용 | 문제점 |
|---|---|---|
| **1단계 (완전 수동)** | 사람이 계약서 DOCX + USGAAP ASC606 가이드를 AI에게 주고, 정해진 프롬프트로 분석 요청 → 나온 JSON을 직접 파일로 저장 | 복사·붙여넣기·파일 저장을 사람이 반복. 실수·비일관성 발생 |
| **2단계 (CLI 스크립트)** | `generate_revenue_estimation.py`가 그 JSON + Excel 템플릿을 읽어 결과 Excel 생성 | 터미널·Python 실행이 필요 → **비개발자(현업 재무 담당자)가 쓰기 어려움** |

**결론:** 로직은 이미 있는데, 그걸 쓰기 위한 진입장벽이 너무 높았다.
→ "현업이 클릭 몇 번으로 끝낼 수 있게 하자"가 이 프로젝트의 출발점.

---

## 2. 목표 & 설계 원칙 (Design Intent)

**목표:** DOCX 업로드 → AI 자동 분석 → Excel 생성/미리보기/다운로드까지 **하나의 화면**에서.

설계할 때 지킨 4가지 원칙:

1. **기존 로직 재사용, 복제 금지**
   - 검증된 Excel 생성 엔진(`generate_revenue_estimation.py`)은 그대로 두고, 웹은 그 위에 얇게 얹는다.
   - → 버그 재발 방지 + CLI/웹 결과가 항상 동일함을 보장.

2. **관심사 분리 (얇은 계층 구조)**
   - `app.py`(화면·흐름) / `revenue_app`(도메인 로직) / `generate_revenue_estimation.py`(Excel 엔진)를 명확히 분리.

3. **비개발자 친화**
   - 터미널 없이 브라우저에서. 진행 상황 표시, 오류 시 친절한 안내, 잘못된 결과는 화면에서 직접 보정 가능.

4. **기업형 신뢰감 (IBM Carbon 디자인)**
   - 사내 재무 도구인 만큼 IBM Consulting Advantage 톤의 정돈된 UI.

---

## 3. 아키텍처 한눈에 보기

```
┌──────────────────────────────────────────────────────────┐
│  app.py  (Streamlit — 레이아웃 · 4스텝 흐름 · 세션 상태)     │
└───────────────┬──────────────────────────────────────────┘
                │
    ┌───────────┴─────────────────────────────────┐
    │              revenue_app/ (도메인 계층)         │
    │                                               │
    │  docx_loader.py   DOCX → 텍스트 추출           │
    │  prompt.py        분석 프롬프트 조립            │
    │  analyzer.py      ICA(AI) 호출 → 분석 JSON     │
    │  excel_builder.py 기존 엔진 호출 → bytes 반환   │
    │  ui/theme.py      Carbon CSS · 헤더 · 스텝      │
    │  ui/summary.py    JSON → 요약 카드/표           │
    │  config.py        경로 · API · 색상 상수        │
    └───────────┬───────────────────────────────────┘
                │ (재사용, 복제 안 함)
    ┌───────────┴───────────────────────────────────┐
    │  generate_revenue_estimation.py (기존 Excel 엔진) │
    │  build_workbook() · fill_* · Revenue 계산       │
    └────────────────────────────────────────────────┘
```

**데이터 흐름 (Happy Path):**
`DOCX 업로드` → `텍스트 추출` → `프롬프트 조립` → `ICA 분석` → `JSON` → `요약 미리보기` → `Excel 생성` → `다운로드`

---

## 4. 컴포넌트별 설계 의도 & 구현 노트

발표 시 "이 조각을 왜 이렇게 만들었는지"를 하나씩 설명하는 부분입니다.

### 4-1. `docx_loader.py` — 입력 처리
- **의도:** 계약서는 DOCX 형식. AI에 그대로 못 넣으므로 텍스트로 변환해야 함.
- **구현:** `python-docx`로 **문단 + 표 셀**을 모두 추출. (계약서 핵심 정보인 지급일정·금액은 대부분 표 안에 있어 표 추출이 필수)
- **포인트:** 파일 객체(Streamlit 업로드)와 파일 경로(번들 기본 가이드) 모두 처리 가능하게 설계.

### 4-2. `prompt.py` — 분석 지침
- **의도:** 기존 `BOB_분석요청_프롬프트.md`에 축적된 노하우(추출 항목, USGAAP 분류 기준, JSON 스키마)를 그대로 코드로 이관.
- **구현:** `ANALYSIS_INSTRUCTIONS` 상수 + `build_prompt(계약서, 가이드, 환율지침)`으로 최종 프롬프트 조립.
- **핵심 지침:** 프로젝트 유형 7종 분류(Managed Services / Fixed Payment / Milestone / Implementation / Advisory / T&M / Other), 익월청구 처리 규칙, "설명 없이 JSON만 출력".

### 4-3. `analyzer.py` — AI 호출 (핵심)
- **의도:** IBM 사내 게이트웨이인 **ICA(IBM Consulting Advantage)** 를 통해 분석. ICA는 **OpenAI 호환 REST 게이트웨이**라 `/{namespace}/chat/completions`로 호출.
- **주요 설계 결정 (발표 하이라이트):**
  - **네임스페이스 개념:** `chat-models`(원시 모델) / `assistants` / `agents` / `digital-workforce`. 기본값은 계약 분석 전용 **assistant**를 쓰도록 `assistants`.
  - **모델 동적 조회:** 앱이 `list_models()`로 사용 가능한 assistant/agent 목록을 불러와 사이드바 드롭다운으로 선택. 실패 시 수동 입력으로 폴백.
    - assistant/agent는 사람이 읽는 **이름(label)** 으로 보여주고, 내부적으로는 **id(value)** 로 호출.
  - **robust JSON 파싱:** AI가 앞뒤 설명이나 ```json``` 코드펜스를 붙여도 견디도록 `extract_json()`이 코드펜스 제거 → 첫 `{`~마지막 `}` 구간만 취해 파싱.
  - **방어적 예외 처리:** 401(인증)/403(봇 차단·방화벽)/기타 상태코드별로 사람이 이해하는 오류 메시지. Cloudflare 봇 차단(1010) 회피용 브라우저 User-Agent 전송.
  - **긴 응답 대비:** `MAX_TOKENS=16000`, `REQUEST_TIMEOUT=300s`.

> 💡 **발표 팁 — 설계 진화 스토리:**
> 초기 기획(`agents.md`)은 Anthropic SDK를 직접 쓰고 `web_search`/thinking을 활용하는 안이었으나,
> 실제로는 **사내 표준인 ICA 게이트웨이로 전환**했습니다.
> "외부 API 직접 호출"에서 "사내 거버넌스를 지키는 게이트웨이 경유"로 바꾼 것 —
> 실무에서 보안/규정 요건에 맞춰 설계를 조정한 좋은 사례로 설명 가능.

### 4-4. `excel_builder.py` — 기존 엔진 재사용
- **의도:** Excel 생성 로직은 절대 새로 짜지 않는다. 기존 `build_workbook()`을 그대로 import.
- **구현:** `generate_excel_from_data(data)` → `build_workbook`으로 채운 뒤 파일이 아닌 **메모리(BytesIO)** 로 저장해 bytes 반환 → Streamlit 다운로드 버튼에 바로 연결.
- **효과:** CLI와 웹이 **완전히 같은 코드**를 타므로 결과가 항상 일치.

### 4-5. `generate_revenue_estimation.py` — 소폭 리팩터
- **의도:** 기존 함수가 "파일 경로 → 파일 저장"에 묶여 있어 웹에서 재사용 불가.
- **구현:** `generate_excel(경로들)`을 → `build_workbook(data, template)`(경로 비의존, 채워진 워크북 반환) + 저장부로 **분리**.
- **원칙:** 기존 CLI `main()` 동작은 그대로 유지(하위호환).
- **엔진 내부:** Fact Sheet 채우기, 프로젝트 유형에 따라 **Billing_Case / POC_Case 시트 분기**, 월별 Revenue Recognition 계산, 지급일정 매핑, Key Risks 표 작성.

### 4-6. `app.py` — 화면 & 흐름
- **의도:** 현업이 위에서 아래로 따라만 하면 되는 **4스텝 선형 흐름**.
- **구현:**
  - `st.session_state`로 `analysis_json`, `excel_bytes`를 rerun 간 유지 (Streamlit은 상호작용마다 스크립트 전체를 재실행하므로 상태 보존이 핵심).
  - **사이드바:** 3-스텝 진행 표시 · API 키 감지 상태 · ICA 네임스페이스/모델 선택 · 전체 초기화.
  - **메인 4스텝:**
    1. 계약서 DOCX(필수) + 가이드 DOCX(선택, 미업로드 시 번들 기본 가이드)
    2. 분석 결과 JSON 표시 + **직접 편집/보정** 기능 (AI가 틀리면 사람이 고칠 수 있게)
    3. 요약 미리보기 (지표 카드 · 지급일정표 · 리스크표 · 프로젝트 요약)
    4. Excel 생성 → 다운로드 버튼
  - **폴백 UX:** 검색·도구를 못 쓰는 모델을 대비해 환율을 수동 입력하면 그 값을 강제 사용.

### 4-7. 디자인 (IBM Carbon)
- `.streamlit/config.toml`: primary `#0f62fe`, 배경 흰색, 텍스트 `#161616` — Carbon 팔레트.
- `assets/styles.css`: IBM Plex Sans 폰트, 각진 모서리(radius 0), 카드/버튼/리스크 배지 Carbon 톤.
- `ui/theme.py`: 헤더 배너 · 스텝 인디케이터 · 지표 카드 헬퍼로 화면 일관성 유지.

---

## 5. ICA API 명세(Swagger)에서 무엇을, 왜, 어떻게 썼나

발표 하이라이트 — "주어진 ICA Developer Swagger 명세를 어떻게 읽고 선택했는가".

### 공통 규칙 (모든 호출에 적용)

- **Base URL:** `https://api.nextgen-beta.ica.ibm.com/ica/v1` (환경변수 `ICA_BASE_URL`로 교체 가능)
- **경로 패턴:** `/{namespace}/{리소스}` — Swagger가 네임스페이스로 API를 나눠 놓음
  - 네임스페이스: `chat-models`(원시 모델) · `assistants` · `agents` · `digital-workforce`
- **인증:** HTTP 헤더 `Authorization: Bearer <ICA_API_KEY>` (ICA UI → Settings → API Keys에서 발급)
- **호환성:** ICA는 **OpenAI 호환 게이트웨이** → 요청/응답 스키마가 OpenAI Chat Completions와 동일해 표준 REST(`requests`)만으로 연동
- **추가 헤더:** `Content-Type`/`Accept: application/json` + 브라우저 `User-Agent`(Cloudflare 봇 차단 에러 1010 회피)

### 실제로 사용한 엔드포인트는 딱 2개

명세에는 여러 API가 있었지만, 우리 유즈케이스(① 쓸 모델 고르기 ② 계약 분석 1회 호출)에는 **아래 2개면 충분**했습니다. → **최소 표면적 원칙**으로 필요한 것만 채택.

| # | 메서드 · 경로 | 목적(왜) | 사용 방식(어떻게) |
|---|---|---|---|
| 1 | `GET /{namespace}/models` | 사용 가능한 **모델/어시스턴트 목록**을 받아 사이드바 드롭다운을 채움 | `analyzer.list_models()` |
| 2 | `POST /{namespace}/chat/completions` | 계약서+가이드 프롬프트를 보내 **분석 JSON**을 받는 본체 | `analyzer.analyze()` |

### 5-1. `GET /{namespace}/models` — 모델 목록 조회

- **왜 썼나:**
  - 모델/어시스턴트 ID를 **하드코딩하지 않기** 위해. 계정 권한·네임스페이스에 따라 쓸 수 있는 목록이 달라지므로, 명세의 목록 API로 **동적 조회**해서 실제 가능한 것만 보여줌.
  - assistant/agent는 사람이 읽는 **이름**과 호출용 **id(uuid)** 가 다름 → 이름으로 보여주고 id로 호출하려면 이 API가 필요.
- **어떻게 썼나:**
  - `GET /{namespace}/models` + Bearer 헤더로 호출.
  - 응답을 OpenAI 호환 형태(`{"data":[{"id","name"}, ...]}`)로 관대하게 파싱 → `{label: name, value: id}` 목록으로 변환.
  - **사이드바 UX:** 계약 분석 전용 어시스턴트를 맨 위에 고정·기본 선택, 나머지는 이름순 정렬.
  - **폴백 설계:** 목록 조회 실패(권한·네트워크) 시 빈 리스트 반환 → 앱은 **모델 ID 직접 입력**으로 자연스럽게 전환.

### 5-2. `POST /{namespace}/chat/completions` — 계약 분석 (핵심 호출)

- **왜 썼나:**
  - 분석의 본체. OpenAI 호환 Chat Completions 스펙이라, 우리 분석 프롬프트를 `messages`에 실어 보내고 응답 텍스트에서 JSON을 뽑아내면 됨 → 별도 SDK 없이 표준 스펙 하나로 해결.
- **어떻게 썼나 (요청):**
  ```jsonc
  POST /{namespace}/chat/completions
  Authorization: Bearer <ICA_API_KEY>
  {
    "model": "<선택한 모델/assistant id>",
    "messages": [{ "role": "user", "content": "<계약서+가이드+지침 프롬프트>" }],
    "max_tokens": 16000,   // 긴 분석 응답 대비
    "stream": false
  }
  ```
- **어떻게 썼나 (응답 처리):**
  - `choices[0].message.content`에서 텍스트 추출 (멀티파트 리스트면 text 조각만 이어붙임).
  - `extract_json()`으로 ```json``` 코드펜스 제거 + 첫 `{`~마지막 `}` 구간만 취해 파싱 → 모델이 설명을 덧붙여도 견디는 **robust 파싱**.
- **방어적 처리:** 상태코드별 사람이 읽는 오류 — `401`(인증 실패) / `403`(봇 차단·방화벽) / `4xx·5xx`(원문 일부 표시), 타임아웃 300초.

> 💡 **발표 포인트:** "명세를 다 쓰지 않았다"가 핵심 설계 의도입니다.
> Swagger에는 더 많은 API가 있었지만, **네임스페이스 개념**과 **OpenAI 호환**이라는 두 가지만 이해하면
> `models`(고르기) + `chat/completions`(실행) 두 호출로 전체 기능이 완성된다는 걸 파악하고, 딱 그만큼만 연동했습니다.

---

## 6. 기술적 의사결정 요약 (Q&A 대비)

| 결정 | 이유 |
|---|---|
| **ICA 게이트웨이 경유** | 사내 보안/거버넌스 준수. OpenAI 호환이라 표준 REST로 단순 연동 |
| **DOCX → 텍스트 추출** | AI 문서 입력이 제한적 + 표 안의 지급일정을 놓치지 않기 위해 |
| **텍스트 응답 → robust 파싱** | 구조화 출력이 검색/도구와 충돌할 수 있어, 관대한 파서가 더 안정적 |
| **기존 엔진 재사용(복제 금지)** | CLI/웹 결과 일치 보장, 유지보수 지점 단일화 |
| **BytesIO 반환** | 서버에 파일을 남기지 않고 곧바로 다운로드 (stateless·클린) |
| **세션 상태 보존** | Streamlit 재실행 모델에서 단계별 결과 유지 필수 |
| **JSON 직접 편집 허용** | AI 결과의 오류를 사람이 최종 검수·보정 (Human-in-the-loop) |

---

## 7. 검증 (신뢰성 근거)

발표에서 "제대로 동작하는가?"에 답하는 부분:

1. **로직 대조:** 샘플 데이터로 웹 경로(`generate_excel_from_data`)와 기존 CLI(`generate_excel`) 결과를 **셀 단위로 대조 → 완전 일치** (POC/Billing 분기 모두).
2. **분기 확인:** Managed Services/Fixed Payment → Billing_Case, Milestone/Implementation/Advisory → POC_Case (불필요 시트 삭제 포함).
3. **기동 확인:** 전 모듈 임포트 · `app.py` 컴파일 · DOCX 추출 · JSON 파서 · Streamlit 헤드리스 부팅(HTTP 200).
4. **엣지 케이스:** API 키 미설정 시 경고+버튼 비활성 / DOCX 아닌 파일 거부 / JSON 파싱 실패 시 오류 표시 및 재시도 안내.

---

## 8. 데모 시나리오 (라이브 시연 순서)

1. 앱 실행 → 사이드바에서 **ICA_API_KEY 감지 ✅** 확인, 네임스페이스/모델 선택.
2. `inputfile/`의 샘플 계약서(POC_Case_SoW.docx 또는 Billing_Case_SoW.docx) 업로드.
3. **분석 시작** → 진행 상황(텍스트 추출 → ICA 요청 → 파싱) 실시간 표시.
4. 나온 **JSON 확인**, 필요 시 편집기에서 한 필드 보정 시연.
5. **요약 미리보기** — 계약명/금액/기간/유형/환율, 지급일정표, 리스크표.
6. **Excel 생성 → 다운로드**, 열어서 Fact Sheet + 분기 시트 결과 확인.

```bash
pip install -r requirements.txt
# .env 에 ICA_API_KEY=... 설정
streamlit run app.py
```

---

## 9. 성과 & 향후 과제

**성과**
- 2단계 수동 워크플로우 → **원클릭 엔드투엔드 웹 앱**으로 통합.
- 비개발자도 사용 가능, 결과 일관성 보장, 검증 결과 화면 확인·보정 가능.

**향후 과제 (로드맵)**
- 여러 계약서 **일괄(batch) 처리**.
- 분석 이력 저장·비교, 결과 승인 워크플로우.
- 프롬프트/스키마 **버전 관리** 및 회귀 테스트 자동화.
- PDF 등 추가 입력 포맷 지원, 환율 자동 조회 안정화.

---

### 발표 마무리 멘트 (제안)
> "핵심은 '검증된 로직을 다시 짜지 않고, 그 위에 사람이 쓸 수 있는 얇은 계층을 얹었다'는 것입니다.
> 그래서 결과의 정확성은 기존 엔진이 보장하고, 웹 계층은 접근성과 사용성만 책임집니다."
