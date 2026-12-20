from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from maliang_deai_core.api_client import MAX_LOCAL_INPUT_CHARS
from maliang_deai_core.fact_lock import audit_fact_diff, format_markdown

VALID_MODES = {"auto", "fiction", "article", "academic", "marketing", "tech"}


class VerifyFactDiffTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        original = str(tool_parameters.get("original_text") or "")
        rewritten = str(tool_parameters.get("rewritten_text") or "")
        if not original.strip() or not rewritten.strip():
            raise ValueError("Both 'original_text' and 'rewritten_text' must be non-empty.")
        if len(original) > MAX_LOCAL_INPUT_CHARS or len(rewritten) > MAX_LOCAL_INPUT_CHARS:
            raise ValueError(f"Each input must not exceed {MAX_LOCAL_INPUT_CHARS:,} characters.")

        mode = str(tool_parameters.get("mode") or "auto").strip().lower()
        if mode not in VALID_MODES:
            mode = "auto"

        include_diff = bool(tool_parameters.get("include_diff", False))
        audit = audit_fact_diff(original, rewritten, mode=mode, include_unified_diff=include_diff)
        markdown = format_markdown(audit)[:200_000]

        yield self.create_text_message(markdown)
        yield self.create_json_message(audit)
