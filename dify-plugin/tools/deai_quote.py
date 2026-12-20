from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from maliang_deai_core.api_client import MaliangDeAiClient


class DeAiQuoteTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        auth_val = str(self.runtime.credentials.get("maliang_api_key") or "").strip()
        text = str(tool_parameters.get("text") or "").strip()
        raw_chars = tool_parameters.get("chars")
        chars: int | None = None
        if raw_chars is not None and str(raw_chars).strip() != "":
            chars = int(float(raw_chars))

        if not text and chars is None:
            raise ValueError("Provide either 'text' or 'chars' to estimate credits.")

        client = MaliangDeAiClient(auth_key=auth_val, timeout=30)
        result = client.quote(text=text or None, chars=chars)

        summary = (
            f"Billable chars: {result.get('chars')} | "
            f"Quoted credits: {result.get('quotedCredits')} | "
            f"Available credits: {result.get('availableCredits')} | "
            f"Affordable: {result.get('affordable')}"
        )
        yield self.create_text_message(summary)
        yield self.create_json_message(result)
