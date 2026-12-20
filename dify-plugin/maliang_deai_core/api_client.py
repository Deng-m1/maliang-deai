"""Bounded HTTPS client for Maliang Writer External De-AI API v1 (fixed host only)."""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Tuple

from .fact_lock import audit_fact_diff

MALIANG_API_BASE = "https://maliangwriter.com/api/v1/external/v1"
IDEM_RE = re.compile(r"^[A-Za-z0-9_.:-]{4,128}$")
TERMINAL_STATUSES = {"succeeded", "partial", "failed"}
MAX_LOCAL_INPUT_CHARS = 500_000
MAX_CLOUD_TEXT_CHARS = 150_000


class MaliangApiError(RuntimeError):
    def __init__(self, status: int, code: str, message: str, payload: Any = None):
        super().__init__(f"HTTP {status} [{code}]: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.payload = payload


class MaliangDeAiClient:
    """Client fixed strictly to https://maliangwriter.com/api/v1/external/v1."""

    def __init__(self, auth_key: str, timeout: int = 30):
        self._auth_header = (auth_key or "").strip()
        self.timeout = max(5, min(60, int(timeout)))

    def _require_auth(self) -> str:
        if not self._auth_header:
            raise MaliangApiError(
                401,
                "MISSING_AUTH",
                "Maliang Writer key is not configured in plugin provider settings. "
                "Create a key at https://maliangwriter.com/developer/api-keys "
                "(free accounts include 1,000 credits/month), or use the local offline tools.",
            )
        return self._auth_header

    def _request(
        self,
        method: str,
        endpoint_path: str,
        body: Optional[Dict[str, Any]] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        auth_val = self._require_auth()
        url = f"{MALIANG_API_BASE}{endpoint_path}"
        headers = {
            "Authorization": f"Bearer {auth_val}",
            "Accept": "application/json",
            "User-Agent": "maliang-deai-dify/0.1.0",
        }
        data: Optional[bytes] = None
        if body is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        if extra_headers:
            headers.update(extra_headers)

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                parsed = json.loads(raw) if raw.strip() else {}
                return resp.status, parsed
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {"message": raw[:300]}
            code = str(parsed.get("code") or parsed.get("errorCode") or f"HTTP_{exc.code}")
            msg = str(parsed.get("message") or parsed.get("error") or f"Request failed with HTTP {exc.code}")
            raise MaliangApiError(exc.code, code, msg, parsed) from None
        except urllib.error.URLError as exc:
            raise MaliangApiError(0, "NETWORK_ERROR", f"Network error reaching maliangwriter.com: {exc.reason}") from None

    @staticmethod
    def _unwrap(status: int, payload: Dict[str, Any]) -> Any:
        if isinstance(payload, dict) and payload.get("success") is False:
            raise MaliangApiError(
                status,
                str(payload.get("code") or "API_ERROR"),
                str(payload.get("message") or "Unknown API error"),
                payload,
            )
        return payload.get("data", payload) if isinstance(payload, dict) else payload

    def account(self) -> Dict[str, Any]:
        st, body = self._request("GET", "/account")
        return self._unwrap(st, body)

    def quote(self, text: Optional[str] = None, chars: Optional[int] = None) -> Dict[str, Any]:
        payload: Dict[str, Any] = {}
        if text is not None and text.strip():
            if len(text) > MAX_CLOUD_TEXT_CHARS:
                raise ValueError(f"Input text exceeds {MAX_CLOUD_TEXT_CHARS} characters.")
            payload["text"] = text
        elif chars is not None:
            payload["chars"] = max(1, int(chars))
        else:
            raise ValueError("Provide either text or chars.")
        st, body = self._request("POST", "/de-ai/quote", body=payload)
        return self._unwrap(st, body)

    def submit_job(self, text: str, idempotency_key: Optional[str] = None) -> Tuple[int, Dict[str, Any]]:
        if len(text) > MAX_CLOUD_TEXT_CHARS:
            raise ValueError(f"Input text exceeds {MAX_CLOUD_TEXT_CHARS} characters.")
        headers: Dict[str, str] = {}
        if idempotency_key:
            clean = idempotency_key.strip()
            if not IDEM_RE.match(clean):
                raise ValueError("idempotency_key must match ^[A-Za-z0-9_.:-]{4,128}$")
            headers["Idempotency-Key"] = clean
        st, body = self._request("POST", "/de-ai/jobs", body={"text": text}, extra_headers=headers)
        return st, self._unwrap(st, body)

    def get_job(self, job_id: str, full: bool = True) -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"full": "true" if full else "false"})
        st, body = self._request("GET", f"/de-ai/jobs/{urllib.parse.quote(job_id, safe='')}?{qs}")
        return self._unwrap(st, body)

    def rewrite_and_wait(
        self,
        text: str,
        idempotency_key: Optional[str] = None,
        poll_interval: float = 2.0,
        max_wait_sec: float = 150.0,
        max_credits_guard: float = 250.0,
        verify_facts: bool = True,
    ) -> Dict[str, Any]:
        quote_res = self.quote(text=text)
        quoted = float(quote_res.get("quotedCredits", 0))
        if not quote_res.get("affordable", True):
            raise MaliangApiError(
                402,
                "insufficient_credits",
                f"Estimated {quoted} credits, but account has {quote_res.get('availableCredits')} available. "
                "Top up credits at https://maliangwriter.com/pricing/",
                quote_res,
            )
        if max_credits_guard > 0 and quoted > max_credits_guard:
            raise MaliangApiError(
                412,
                "CREDITS_GUARD_EXCEEDED",
                f"Estimated cost ({quoted} credits for {quote_res.get('chars')} billable chars) exceeds "
                f"max_credits_guard ({max_credits_guard}). Increase max_credits_guard to confirm this rewrite.",
                quote_res,
            )

        idem = (idempotency_key or "").strip() or ("dify-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:20])
        http_status, created = self.submit_job(text, idempotency_key=idem)
        job_id = str(created.get("id") or "")
        if not job_id:
            raise MaliangApiError(http_status, "INVALID_RESPONSE", "Server did not return a job id.", created)

        if created.get("status") in TERMINAL_STATUSES and created.get("output") is not None:
            final_job = created
        else:
            bounded_wait = max(10.0, min(160.0, float(max_wait_sec)))
            deadline = time.monotonic() + bounded_wait
            while True:
                status_view = self.get_job(job_id, full=False)
                st_name = status_view.get("status")
                if st_name in TERMINAL_STATUSES:
                    final_job = self.get_job(job_id, full=True)
                    break
                if time.monotonic() >= deadline:
                    raise MaliangApiError(
                        504,
                        "POLL_TIMEOUT",
                        f"Job {job_id} did not finish within {int(bounded_wait)}s (last status: {st_name}).",
                        status_view,
                    )
                time.sleep(max(1.0, min(5.0, float(poll_interval))))

        result: Dict[str, Any] = {
            "quote": quote_res,
            "idempotency_key": idem,
            "replayed": bool(created.get("replayed", False)),
            "job": final_job,
        }
        output_text = final_job.get("output")
        if verify_facts and isinstance(output_text, str) and output_text.strip():
            result["fact_audit"] = audit_fact_diff(text, output_text)
        return result
