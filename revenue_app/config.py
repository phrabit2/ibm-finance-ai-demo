"""앱 전역 설정: 경로, ICA API, IBM Carbon 색상 상수."""

import os
from pathlib import Path

# --- 경로 -------------------------------------------------------------------
# 프로젝트 루트 (이 파일 기준 상위 디렉토리)
ROOT_DIR = Path(__file__).resolve().parent.parent

TEMPLATE_PATH = ROOT_DIR / "Revenue_Estimation_Result_Template.xlsx"
ASSETS_DIR = ROOT_DIR / "assets"
STYLES_PATH = ASSETS_DIR / "styles.css"
INPUT_DIR = ROOT_DIR / "inputfile"

# 기본 USGAAP 가이드 (사용자가 별도 업로드하지 않으면 이 파일을 사용)
DEFAULT_GUIDE_PATH = INPUT_DIR / "USGAAP_ASC606_거래유형분류_실무가이드_v1_20260602.docx"

# --- IBM Consulting Advantage (ICA) API -------------------------------------
# ICA는 OpenAI 호환 게이트웨이. Authorization: Bearer <ICA_API_KEY>.
# 키는 ICA UI → Settings → API Keys → ICA APIs 에서 발급.
ICA_BASE_URL = os.environ.get(
    "ICA_BASE_URL", "https://api.nextgen-beta.ica.ibm.com/ica/v1"
)
# 챗 네임스페이스: chat-models(원시 모델) / assistants / agents / digital-workforce
# 우리 유즈케이스는 계약 분석 어시스턴트를 쓰므로 기본값을 assistants로.
ICA_NAMESPACE = os.environ.get("ICA_NAMESPACE", "assistants")
# 사용할 모델(assistant/agent) 식별자. 앱 실행 후 목록에서 선택하거나 여기서 기본값 지정.
ICA_MODEL = os.environ.get("ICA_MODEL", "")
API_KEY_ENV = "ICA_API_KEY"

# assistants/agents에서 항상 상단에 고정하고 기본 선택할 어시스턴트 이름
DEFAULT_ASSISTANT_NAME = os.environ.get(
    "ICA_DEFAULT_ASSISTANT",
    "Contract Analysis and Requirements Summarization Specialist",
)

MAX_TOKENS = 16000
REQUEST_TIMEOUT = 300  # 초 (긴 응답 대비)

# Cloudflare 봇 차단(에러 1010) 회피용 브라우저 User-Agent
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# --- IBM Carbon 색상 팔레트 --------------------------------------------------
IBM_BLUE_60 = "#0f62fe"   # primary / interactive
IBM_BLUE_70 = "#0043ce"
IBM_GRAY_100 = "#161616"  # text
IBM_GRAY_70 = "#525252"
IBM_GRAY_20 = "#e0e0e0"   # borders
IBM_GRAY_10 = "#f4f4f4"   # secondary background
IBM_WHITE = "#ffffff"
IBM_RED_60 = "#da1e28"    # danger / high risk
IBM_YELLOW_30 = "#f1c21b"  # medium risk / warning
IBM_GREEN_50 = "#24a148"   # success / low risk

RISK_COLORS = {
    "high": IBM_RED_60,
    "medium": IBM_YELLOW_30,
    "low": IBM_GREEN_50,
}

APP_TITLE = "Revenue Estimation Studio"
APP_SUBTITLE = "계약서 분석부터 Revenue Estimation Excel 생성까지 — IBM Consulting Advantage"
