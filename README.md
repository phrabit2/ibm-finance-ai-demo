# Revenue Estimation 자동화 시스템

## 개요
계약서를 분석하여 Revenue Estimation Excel 파일을 자동으로 생성하는 시스템입니다.

## 프로세스

본 시스템은 **2단계 프로세스**로 진행됩니다:

### 1단계: 계약서 분석 및 JSON 생성

분석 프롬프트를 이용하여 계약서로부터 필요한 정보를 추출하고 JSON 파일을 생성합니다.

**입력:**
- **입력 1**: 계약서 (DOCX 형식)
- **입력 2**: USGAAP ASC606 거래유형 분류 실무가이드 문서

**프로세스:**
1. `BOB_분석요청_프롬프트.md`에 정의된 프롬프트를 사용
2. Bob(AI Assistant)에게 계약서와 USGAAP 가이드 문서를 함께 제공
3. Bob이 계약서를 분석하여 다음 정보를 추출:
   - 계약 기본 정보 (계약명, 금액, 기간 등)
   - 프로젝트 유형 분류 (USGAAP ASC606 기준)
   - 지급 일정 (Payment Schedule)
   - 프로젝트 요약 및 위험 요소
   - 환율 정보

**출력:**
- `계약분석결과_{계약명}.json` 파일

### 2단계: Excel 파일 생성

생성된 JSON 파일의 내용을 Template Excel 형식으로 변환하여 Revenue Estimation Excel 파일을 생성합니다.

**입력:**
- 1단계에서 생성된 JSON 파일
- `Revenue_Estimation_Result_Template.xlsx` (템플릿 파일)

**프로세스:**
1. `generate_revenue_estimation.py` 스크립트 실행
2. JSON 데이터를 읽어서 파싱
3. 템플릿 Excel 파일을 로드
4. JSON 데이터를 Excel 형식에 맞게 변환 및 입력:
   - 계약 정보 입력
   - 월별 Revenue Recognition 계산
   - Payment Schedule 매핑
   - 수식 및 포맷 적용

**출력:**
- `Revenue_Estimation_{계약명}.xlsx` 파일

## 사용 방법

### 1단계 실행
```bash
# Bob에게 다음과 같이 요청:
1. 계약서 파일 첨부
2. USGAAP_ASC606_거래유형분류_실무가이드_v1_20260602.docx 파일 첨부
3. BOB_분석요청_프롬프트.md의 프롬프트 복사하여 붙여넣기
4. Bob이 생성한 JSON을 "계약분석결과_{계약명}.json" 파일로 저장
```

### 2단계 실행
```bash
# Python 스크립트 실행
python generate_revenue_estimation.py {json파일}
```

## 필요 환경

### Python 패키지
```bash
pip install -r requirements.txt
```

필요한 패키지:
- openpyxl: Excel 파일 처리
- python-dateutil: 날짜 계산

## 파일 구조

```
Working_revenue/
├── README.md                                    # 본 문서
├── BOB_분석요청_프롬프트.md                      # 1단계 분석 프롬프트
├── generate_revenue_estimation.py               # 2단계 Excel 생성 스크립트
├── requirements.txt                             # Python 패키지 목록
├── Revenue_Estimation_Result_Template.xlsx      # Excel 템플릿
├── inputfile/                                   # 입력 파일 디렉토리
│   ├── USGAAP_ASC606_거래유형분류_실무가이드_v1_20260602.docx
│   └── 계약서원본/                              # 계약서 파일들
└── 현업제공/                                    # 참고 자료
```

## 장점

✅ **자동화**: 수동 작업을 최소화하여 시간 절약  
✅ **정확성**: USGAAP ASC606 기준에 따른 정확한 프로젝트 유형 분류  
✅ **일관성**: 템플릿 기반으로 일관된 형식의 결과물 생성  
✅ **추적성**: JSON 파일로 분석 결과 보관 및 검증 가능  
✅ **유연성**: JSON 수정을 통한 결과 조정 가능

## 주의사항

- 계약서는 DOCX 형식이어야 합니다
- JSON 파일의 형식이 정확해야 Excel 생성이 가능합니다
- 날짜는 YYYY-MM-DD 형식을 준수해야 합니다
- 금액은 VAT 제외 금액으로 입력되어야 합니다

## 문의

프로젝트 관련 문의사항이 있으시면 담당자에게 연락해주세요.
