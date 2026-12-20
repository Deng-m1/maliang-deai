from __future__ import annotations

import json
from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from maliang_deai_core.api_client import MAX_LOCAL_INPUT_CHARS
from maliang_deai_core.fact_lock import extract_fact_anchors

VALID_MODES = {"auto", "fiction", "article", "academic", "marketing", "tech"}


class ExtractFactLockTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        text = str(tool_parameters.get("text") or "")
        if not text.strip():
            raise ValueError("Input 'text' must not be empty.")
        if len(text) > MAX_LOCAL_INPUT_CHARS:
            raise ValueError(f"Input 'text' exceeds the {MAX_LOCAL_INPUT_CHARS:,} character limit.")

        mode = str(tool_parameters.get("mode") or "auto").strip().lower()
        if mode not in VALID_MODES:
            mode = "auto"

        extracted = extract_fact_anchors(text, mode=mode)
        lines = [
            f"Fact-Lock v2 Anchors (mode={extracted['mode']}, lang={extracted['lang']})",
            "",
        ]
        for anchor_type in extracted.get("active_anchor_types", []):
            values = extracted.get("anchors", {}).get(anchor_type, [])
            preview = ", ".join(values[:12]) if values else "(none)"
            if len(values) > 12:
                preview += f" ... (+{len(values) - 12} more)"
            lines.append(f"- {anchor_type} ({len(values)}): {preview}")

        summary_text = "\n".join(lines)[:200_000]
        yield self.create_text_message(summary_text)
        yield self.create_json_message(json.loads(json.dumps(extracted, ensure_ascii=False)))
