from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from maliang_deai_core.api_client import MAX_LOCAL_INPUT_CHARS
from maliang_deai_core.scanner import format_markdown, scan_text

VALID_MODES = {"auto", "fiction", "article", "academic", "marketing", "tech"}
VALID_LANGS = {"auto", "zh", "en", "ja", "ko"}


class ScanAiTicsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        text = str(tool_parameters.get("text") or "")
        if not text.strip():
            raise ValueError("Input 'text' must not be empty.")
        if len(text) > MAX_LOCAL_INPUT_CHARS:
            raise ValueError(f"Input 'text' exceeds the {MAX_LOCAL_INPUT_CHARS:,} character limit.")

        mode = str(tool_parameters.get("mode") or "auto").strip().lower()
        if mode not in VALID_MODES:
            mode = "auto"

        lang = str(tool_parameters.get("lang") or "auto").strip().lower()
        if lang not in VALID_LANGS:
            lang = "auto"

        raw_top_k = tool_parameters.get("top_k", 5)
        try:
            top_k = max(1, min(30, int(raw_top_k)))
        except (TypeError, ValueError):
            top_k = 5

        report = scan_text(text, mode=mode, model="auto", lang=lang, top_k=top_k)
        markdown = format_markdown(report)[:200_000]

        yield self.create_text_message(markdown)
        yield self.create_json_message(report)
