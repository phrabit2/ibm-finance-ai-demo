"""계약서 분석 프롬프트 (BOB_분석요청_프롬프트.md 본문 이관).

build_prompt()가 계약서/가이드 텍스트를 끼워 넣어 최종 프롬프트를 만든다.
"""

# BOB_분석요청_프롬프트.md 의 프롬프트 본문 (계약서/가이드 자리는 텍스트로 대체)
ANALYSIS_INSTRUCTIONS = r"""계약서와 프로젝트 유형 가이드(USGAAP_ASC606) 문서를 분석하여 계약서에서 아래 같은 계약 정보를 JSON 형식으로 추출해주세요.

# 추출할 정보:
1. 계약명 (contract_name)
2. 계약금액 (contract_amount) - 숫자만, VAT 제외
3. 프로젝트사인일 (project_sign_date) - YYYY-MM-DD 형식
4. 프로젝트시작일 (project_start_date) - YYYY-MM-DD 형식
5. 프로젝트종료일 (project_end_date) - YYYY-MM-DD 형식
6. 기간월수 (duration_months) - 시작일부터 종료일까지 개월 수
7. 프로젝트 유형 (project_type):
   - USGAAP_ASC606 문서의 기준에 따라 다음 중 하나로 분류:
     * Managed Services : 월별/분기별 운영, 유지보수, 모니터링, help desk, AMS, 클라우드 운영대행 등 "series" 형태의 반복 서비스
     * Fixed Payment Schedule : 대금청구가 월/분기 등 고정일정으로 이루어지는 계약
     * Milestone : 사전 정의된 단계/산출물 달성 시 청구하는 프로젝트 계약
     * Implementation : 도입, 셋업, 구축, 커스터마이징, 데이터 마이그레이션, 시스템 통합 등
     * Advisory : 전략적 조언, 컨설팅, 보고서 작성, 회의, 전문가 지원 등
     * T&M : (Time and Materials) 시간당/일당 또는 사용량에 따른 청구
     * Other : 위에 해당하지 않는 모든 경우
   - category, revenue_recognition, method, us_gaap_criteria 포함
8. 익월청구여부 (next_month_billing) - true/false
9. 지급 일정 (payment_schedule) - 배열 형태로 각 지급 정보 포함. 익월 청구되는 금액이라 하더라도 해당월의 payment 금액으로 표시해야한다. 예를 들어 2026년 10월분 청구금액은 2026년 11월이 아닌 2026년 10월의 payment로 표시해야한다.
10. 프로젝트 요약 (project_summary) - 주요 내용, 위치, 구성요소 등
11. 계약서 독소 조항 등 중요한 체크리스트

# 환율 정보:
1. 원달러 환율(USD→KRW)은 전일 종가 기준으로 적용합니다 (예: 1 USD = 1,300 KRW).
   - 검색/도구 사용이 가능한 경우 가장 최근 전일 종가를 조회해 반영하세요.
   - 사용자가 아래 '환율 지침'을 제공한 경우, 반드시 그 값을 그대로 사용하세요.
2. 환율 기준일 (KST 기준) 예: "2024-03-15"

# 출력 형식:
반드시 아래 JSON 구조를 따라주세요. 다른 설명 없이 JSON만 출력해주세요.

{
  "contract_info": {
    "contract_name": "계약명",
    "contract_amount": {
      "value": 숫자,
      "currency": "KRW",
      "vat_excluded": true,
      "formatted": "₩12,487,600,000"
    },
    "project_sign_date": "YYYY-MM-DD",
    "project_start_date": "YYYY-MM-DD",
    "project_end_date": "YYYY-MM-DD",
    "duration_months": 숫자,
    "project_type": {
      "category": "Design & Build (D&B)",
      "revenue_recognition": "Over Time",
      "method": "Percentage-of-completion",
      "us_gaap_criteria": "US GAAP 근거 구문"
    },
    "billing_cycle": {
      "next_month_billing": false,
      "payment_terms": "30 days from invoice date after milestone acceptance",
      "payment_structure": "Milestone-based"
    }
  },
  "payment_schedule": [
    {
      "payment_no": 1,
      "type": "선급금",
      "date": "YYYY-MM",
      "percentage": 12,
      "amount": 1498512000,
      "condition": "계약체결 직후",
      "milestone": "Sprint#0 - 계약 체결"
    }
  ],
  "project_summary": {
    "description": "물류센터 자동화 시스템 구축 프로젝트",
    "locations": ["일죽", "신평택", "고창"],
    "main_components": [
      "WCS (Warehouse Control System)",
      "통신솔루션 (Connection Hub)",
      "Digital Twin",
      "AI 최적화 (MLOps)"
    ],
    "sprints": [
      {
        "sprint_no": 1,
        "name": "일죽 센터",
        "period": "2026-02 ~ 2026-08",
        "scope": "WCS, 통신"
      }
    ]
  },
  "parties": {
    "client": {
      "name": "삼성전자 주식회사",
      "role": "위탁자",
      "address": "경기도 수원시 영통구 삼성로 129(매탄동)",
      "representative": "전영현"
    },
    "contractor": {
      "name": "한국아이비엠 주식회사",
      "role": "수탁자",
      "address": "서울특별시 영등포구 국제금융로 10",
      "representative": "이수정"
    }
  },
  "contract_risk_checklist": {
    "penalty_clauses": [
      {
        "type": "지연 위약금",
        "description": "프로젝트 지연 시 일일 계약금액의 0.1% 부과",
        "risk_level": "high",
        "mitigation": "마일스톤별 버퍼 기간 확보"
      }
    ],
    "liability_terms": {
      "warranty_period": "12개월",
      "liability_cap": "계약금액의 100%",
      "indemnification": "제3자 지적재산권 침해에 대한 면책 조항 포함"
    },
    "termination_conditions": [
      {
        "type": "발주자 사유",
        "notice_period": "30일 전 서면 통지",
        "compensation": "수행된 작업에 대한 비례 지급 + 10% 위약금"
      }
    ],
    "payment_risks": {
      "late_payment_penalty": "연 12% 지연이자",
      "payment_guarantee": "은행 지급보증서 제출 여부",
      "retention": "잔금의 10% 하자보수 보증금"
    },
    "scope_change_terms": {
      "change_order_process": "서면 변경요청서 제출 및 쌍방 합의",
      "additional_cost_calculation": "실비 정산 방식",
      "timeline_adjustment": "변경 범위에 따라 협의"
    },
    "intellectual_property": {
      "ownership": "발주자 귀속",
      "license_terms": "수급자는 유지보수 목적으로 사용 가능",
      "third_party_software": "별도 라이선스 계약 필요"
    },
    "force_majeure": {
      "definition": "천재지변, 전쟁, 파업, 정부 규제 등",
      "notification_period": "발생 후 7일 이내 통지",
      "contract_suspension": "불가항력 기간 동안 계약 의무 정지"
    },
    "confidentiality": {
      "duration": "계약 종료 후 3년",
      "scope": "기술정보, 영업비밀, 고객정보",
      "exceptions": "법적 요구, 공개 정보"
    },
    "dispute_resolution": {
      "negotiation_period": "30일",
      "arbitration": "대한상사중재원",
      "governing_law": "대한민국 법률",
      "jurisdiction": "서울중앙지방법원"
    },
    "key_risks": [
      {
        "risk_id": 1,
        "category": "재무",
        "description": "선급금 비율이 낮아 초기 자금 부담",
        "impact": "medium",
        "probability": "high",
        "mitigation": "자체 운영자금 확보"
      }
    ],
    "compliance_requirements": [
      {
        "type": "보안",
        "requirement": "정보보호관리체계(ISMS) 인증",
        "deadline": "프로젝트 시작 전",
        "status": "진행중"
      }
    ],
    "insurance_requirements": {
      "professional_liability": "10억원 이상",
      "general_liability": "5억원 이상",
      "cyber_liability": "필요시"
    }
  },
  "exchange_rate": {
    "USD_to_KRW": {
      "rate": 1300.50,
      "base_date": "2024-03-15",
      "source": "한국은행 기준환율"
    }
  }
}

중요 사항:
- 날짜는 반드시 YYYY-MM-DD 또는 YYYY-MM 형식으로
- 금액은 숫자만 (쉼표 제외)
- JSON 형식을 정확히 지켜주세요
- 프로젝트 유형은 명시된 USGAAP_ASC606 문서의 기준을 참고하여 정확히 분류해주세요
- us_gaap_criteria는 USGAAP_ASC606 문서의 기준을 반드시 포함해야 하며 한국어로 작성되어야 합니다.
- payment_schedule는 계약서의 모든 지급 일정을 포함해주세요
- key_risks는 최소 2개 이상 포함해주세요
- 모든 정보 수집(환율 검색 포함)이 끝난 뒤, 마지막 응답은 다른 설명 없이 JSON 객체만 출력해주세요
"""


def build_prompt(
    contract_text: str, guide_text: str, exchange_hint: str | None = None
) -> str:
    """계약서/가이드 텍스트를 끼워 최종 분석 프롬프트를 생성한다.

    exchange_hint가 주어지면 '환율 지침' 블록을 추가해 그 값을 강제한다.
    """
    hint_block = ""
    if exchange_hint:
        hint_block = f"\n===== 환율 지침 (반드시 이 값을 사용) =====\n{exchange_hint}\n"

    return f"""{ANALYSIS_INSTRUCTIONS}
{hint_block}
===== 계약서 (분석 대상) =====
{contract_text}

===== USGAAP_ASC606 거래유형 분류 실무 가이드 =====
{guide_text}
"""
