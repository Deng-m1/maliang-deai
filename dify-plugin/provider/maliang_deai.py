from __future__ import annotations

from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from maliang_deai_core.api_client import MaliangApiError, MaliangDeAiClient


class MaliangDeAiProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        raw_val = (credentials.get("maliang_api_key") or "").strip()
        if not raw_val:
            return None
        try:
            MaliangDeAiClient(auth_key=raw_val, timeout=20).account()
        except MaliangApiError as exc:
            raise ToolProviderCredentialValidationError(
                f"Maliang API verification failed ({exc.code}): {exc.message}"
            ) from None
        except Exception as exc:
            raise ToolProviderCredentialValidationError(
                f"Could not reach Maliang API for verification: {type(exc).__name__}"
            ) from None
        return None
