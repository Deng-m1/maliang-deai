from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from maliang_deai_core.api_client import MaliangDeAiClient


class DeAiRewriteTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        auth_val = str(self.runtime.credentials.get("maliang_api_key") or "").strip()
        text = str(tool_parameters.get("text") or "").strip()
        if not text:
            raise ValueError("Input 'text' must not be empty.")

        raw_guard = tool_parameters.get("max_credits_guard", 250)
        try:
            max_credits_guard = max(25.0, min(10000.0, float(raw_guard)))
        except (TypeError, ValueError):
            max_credits_guard = 250.0

        idem_key = str(tool_parameters.get("idempotency_key") or "").strip() or None
        verify_facts = bool(tool_parameters.get("verify_facts", True))

        client = MaliangDeAiClient(auth_key=auth_val, timeout=30)
        result = client.rewrite_and_wait(
            text=text,
            idempotency_key=idem_key,
            poll_interval=2.0,
            max_wait_sec=150.0,
            max_credits_guard=max_credits_guard,
            verify_facts=verify_facts,
        )

        job = result.get("job") or {}
        output_text = str(job.get("output") or "")
        if output_text:
            yield self.create_text_message(output_text[:200_000])
        else:
            yield self.create_text_message(
                f"Job {job.get('id')} finished with status={job.get('status')}: {job.get('error') or 'no output'}"
            )
        yield self.create_json_message(result)
