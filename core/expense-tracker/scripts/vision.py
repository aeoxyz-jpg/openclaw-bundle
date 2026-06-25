"""Receipt vision step: image -> §1-shaped JSON (Workflow B).

Like normalize.py but reads an image via a cloud multimodal model. The model only
reads the receipt (merchant/date/total/line_items); the script does all arithmetic
and the ±2c reconciliation in prepare. Same downstream contract as the text path —
that reuse is the point. See IMPLEMENTATION_SPEC §7, SKILL.md Workflow B.
"""
import base64
import json
import os
import sys
import urllib.request

from normalize import _extract_json

# Cloud vision model via local daemon (:cloud tag, needs `ollama signin`). Picked
# over qwen3.5/minimax on a dogfood: fast (~3.5s), clean JSON, date-only output,
# accurate OCR. Override via env.
RECEIPT_MODEL = os.environ.get("EXPENSE_RECEIPT_MODEL", "gemini-3-flash-preview:cloud")
DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

PROMPT = ('Read this receipt image. Output ONLY JSON: '
          '{"merchant": str, "date": "ISO date (YYYY-MM-DD)", "total": number, '
          '"line_items": [number, ...]}. line_items are the individual prices '
          "(including any tax line), in dollars. Do not compute — just read.")

_BLANK = {"kind": "expense", "value": None, "category": None, "note": None,
          "occurred_at": None, "confidence": None, "needs_clarification": True,
          "line_items": None}


def _http_post(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())


def read_receipt(image_path, now_iso, model=RECEIPT_MODEL, host=DEFAULT_HOST):
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    payload = {"model": model, "prompt": PROMPT, "images": [b64],
               "stream": False, "format": "json"}
    resp = _http_post(f"{host}/api/generate", payload)
    obj = _extract_json(resp.get("response", ""))
    if obj is None or obj.get("total") is None:
        return dict(_BLANK)
    date_raw = obj.get("date")
    occurred = date_raw[:10] if isinstance(date_raw, str) else None
    return {
        "kind": "expense",
        "value": obj.get("total"),
        "category": None,
        "note": obj.get("merchant"),
        "occurred_at": occurred,
        "confidence": None,
        "needs_clarification": False,
        "line_items": obj.get("line_items"),
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: vision.py <image_path> <now_iso>")
    print(json.dumps(read_receipt(sys.argv[1], sys.argv[2]), ensure_ascii=False))
