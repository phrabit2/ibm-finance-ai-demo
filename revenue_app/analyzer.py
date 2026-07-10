"""ICA(IBM Consulting Advantage) 호출: 계약서/가이드 텍스트 → 계약 분석 JSON dict.

ICA는 OpenAI 호환 게이트웨이이므로 /{namespace}/chat/completions 로 호출한다.
- 인증: Authorization: Bearer <ICA_API_KEY>
- Cloudflare 봇 차단(에러 1010) 회피를 위해 브라우저 User-Agent 전송
- thinking / web_search 같은 Anthropic 고유 기능은 사용하지 않음
- 최종 메시지 content에서 JSON 추출 (코드펜스 제거 후 json.loads)
"""

import json
import os
import re

import requests

from .config import (
    API_KEY_ENV,
    ICA_BASE_URL,
    ICA_NAMESPACE,
    MAX_TOKENS,
    REQUEST_TIMEOUT,
    USER_AGENT,
)
from .prompt import build_prompt


class AnalysisError(Exception):
    """분석 실패(인증/네트워크/파싱 실패 포함)를 나타내는 예외."""


def get_api_key(explicit: str | None = None) -> str:
    key = (explicit or os.environ.get(API_KEY_ENV) or "").strip()
    if not key:
        raise AnalysisError(
            f"{API_KEY_ENV}가 설정되지 않았습니다. .env 또는 환경변수에 ICA API 키를 넣으세요."
        )
    return key


def _headers(api_key: str) -> dict:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }


def _endpoint(namespace: str, suffix: str) -> str:
    return f"{ICA_BASE_URL.rstrip('/')}/{namespace.strip('/')}/{suffix.lstrip('/')}"


def probe_models(
    namespace: str = ICA_NAMESPACE, api_key: str | None = None
) -> tuple[list[dict], str | None]:
    """모델 목록을 조회하고 (목록, 오류메시지)를 반환한다.

    성공 시 오류메시지는 None. 실패 시 목록은 빈 리스트이고, 실제 원인(인증/네트워크/
    Cloudflare 차단/JSON 파싱 실패 등)을 사람이 읽을 수 있는 문자열로 담는다.
    배포 환경(클라우드 IP 차단 등) 디버깅을 위해 실패 원인을 노출하는 것이 목적.
    """
    try:
        key = get_api_key(api_key)
    except AnalysisError as exc:
        return [], str(exc)

    url = _endpoint(namespace, "models")
    try:
        resp = requests.get(url, headers=_headers(key), timeout=30)
    except requests.exceptions.RequestException as exc:
        return [], f"네트워크 연결 실패: {exc}"

    if resp.status_code == 401:
        return [], f"인증 실패(401): API 키가 올바른지 확인하세요. {resp.text[:200]}"
    if resp.status_code == 403:
        return [], (
            "접근 거부(403): 배포 서버 IP가 차단되었을 수 있습니다"
            f"(Cloudflare/방화벽). {resp.text[:200]}"
        )
    if resp.status_code >= 400:
        return [], f"HTTP {resp.status_code}: {resp.text[:300]}"

    try:
        payload = resp.json()
    except ValueError:
        snippet = resp.text[:200]
        # Cloudflare 차단 페이지는 HTML(에러 1010 등)로 오므로 JSON 파싱이 실패한다.
        hint = ""
        if "cloudflare" in snippet.lower() or "1010" in snippet:
            hint = " → Cloudflare가 배포 서버 IP를 차단한 것으로 보입니다."
        return [], f"응답이 JSON이 아님(차단 페이지 가능성){hint}: {snippet}"

    # OpenAI 호환: {"data": [{"id": ..., "name": ...}, ...]} / {"models":[...]} / 리스트
    data = payload.get("data") if isinstance(payload, dict) else payload
    if data is None and isinstance(payload, dict):
        data = payload.get("models")
    out = []
    for item in data or []:
        if isinstance(item, dict):
            value = item.get("id") or item.get("model") or item.get("name")
            if not value:
                continue
            label = item.get("name") or item.get("id") or str(value)
            out.append({"label": str(label).strip(), "value": str(value)})
        elif isinstance(item, str):
            out.append({"label": item, "value": item})
    if not out:
        return [], "모델 목록이 비어 있습니다(권한/네임스페이스를 확인하세요)."
    return out, None


def list_models(namespace: str = ICA_NAMESPACE, api_key: str | None = None) -> list[dict]:
    """해당 네임스페이스에서 사용 가능한 모델 목록을 반환한다.

    각 항목은 {"label": 표시용 이름, "value": chat 호출용 식별자} 형태.
    실패하면 빈 리스트를 반환한다(앱은 수동 입력으로 폴백).
    """
    models, _ = probe_models(namespace, api_key)
    return models


def extract_json(text: str) -> dict:
    """모델 응답 텍스트에서 JSON 객체를 robust하게 파싱한다."""
    if not text or not text.strip():
        raise AnalysisError("모델 응답이 비어 있습니다.")

    candidate = text.strip()

    # ```json ... ``` 또는 ``` ... ``` 코드펜스 제거
    fence = re.search(r"```(?:json)?\s*(.*?)```", candidate, re.DOTALL)
    if fence:
        candidate = fence.group(1).strip()

    # 첫 '{' ~ 마지막 '}' 구간만 취함 (앞뒤 설명 텍스트 방어)
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = candidate[start : end + 1]

    try:
        return json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise AnalysisError(f"JSON 파싱에 실패했습니다: {exc}") from exc


def analyze(
    contract_text: str,
    guide_text: str,
    model: str,
    namespace: str = ICA_NAMESPACE,
    api_key: str | None = None,
    exchange_hint: str | None = None,
    progress=None,
) -> dict:
    """계약서/가이드 텍스트를 ICA로 분석해 JSON dict를 반환한다.

    Args:
        contract_text: 계약서 텍스트
        guide_text: USGAAP 가이드 텍스트
        model: ICA 모델/assistant/agent 식별자
        namespace: ICA 챗 네임스페이스 (chat-models/assistants/agents/digital-workforce)
        api_key: ICA API 키 (없으면 ICA_API_KEY 환경변수)
        exchange_hint: 사용자가 제공한 환율 지침 (선택). 있으면 프롬프트에 강제 반영.
        progress: 진행 메시지 콜백 (선택)
    """
    def _notify(msg: str):
        if progress:
            progress(msg)

    if not model:
        raise AnalysisError("사용할 모델을 지정하세요.")

    key = get_api_key(api_key)
    prompt = build_prompt(contract_text, guide_text, exchange_hint)
    url = _endpoint(namespace, "chat/completions")
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": MAX_TOKENS,
        "stream": False,
    }

    _notify(f"ICA({namespace})에 계약서 분석을 요청하는 중… (model={model})")
    try:
        resp = requests.post(
            url, headers=_headers(key), json=body, timeout=REQUEST_TIMEOUT
        )
    except requests.exceptions.RequestException as exc:
        raise AnalysisError(f"ICA 연결에 실패했습니다: {exc}") from exc

    if resp.status_code == 401:
        raise AnalysisError(
            "ICA 인증 실패(401). API 키가 올바른지 확인하세요. "
            f"서버 응답: {resp.text[:200]}"
        )
    if resp.status_code == 403:
        raise AnalysisError(
            "ICA 접근 거부(403). 네트워크/방화벽 또는 봇 차단 여부를 확인하세요. "
            f"서버 응답: {resp.text[:200]}"
        )
    if resp.status_code >= 400:
        raise AnalysisError(
            f"ICA API 오류 {resp.status_code}: {resp.text[:300]}"
        )

    try:
        payload = resp.json()
    except ValueError as exc:
        raise AnalysisError(f"ICA 응답이 JSON이 아닙니다: {resp.text[:200]}") from exc

    _notify("응답을 파싱하는 중…")
    content = _extract_content(payload)
    return extract_json(content)


def _extract_content(payload: dict) -> str:
    """OpenAI 호환 응답에서 assistant 메시지 텍스트를 추출한다."""
    try:
        choices = payload["choices"]
        message = choices[0]["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AnalysisError(
            f"예상치 못한 ICA 응답 구조입니다: {json.dumps(payload)[:300]}"
        ) from exc

    content = message.get("content", "")
    # content가 리스트(멀티파트)인 경우 text 조각만 이어붙임
    if isinstance(content, list):
        parts = []
        for blk in content:
            if isinstance(blk, dict) and blk.get("type") in (None, "text"):
                parts.append(blk.get("text", ""))
            elif isinstance(blk, str):
                parts.append(blk)
        content = "".join(parts)
    return content or ""
