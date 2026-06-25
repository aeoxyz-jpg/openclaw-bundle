"""Text-path orchestration: extract = normalize + prepare (agent's step 1).

The agent calls extract() first, then — after any read-back confirmation — calls
log_entry.log_entry() with the SAME prepared row (step 2). Keeping extract and
commit separate lets the agent hold the row across the confirmation turn without
re-running the model. See SKILL.md Workflow A, IMPLEMENTATION_SPEC §6.
"""
import json
import sys

import normalize
import prepare
import vision


def extract(raw_text, now_iso, source="text"):
    n = normalize.normalize(raw_text, now_iso)
    return prepare.prepare(n, now_iso, source=source)


def extract_receipt(image_path, now_iso, receipt_path=None):
    n = vision.read_receipt(image_path, now_iso)
    return prepare.prepare(n, now_iso, source="receipt", receipt_path=receipt_path)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: flow.py <raw_text> <now_iso>")
    print(json.dumps(extract(sys.argv[1], sys.argv[2]), ensure_ascii=False))
