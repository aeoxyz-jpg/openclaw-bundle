"""Pure, testable helpers for ops/setup.py (and doctor.py voice check).

No CLI, no openclaw.json writes — just rendering, assembly, and engine probes.
Stdlib only (bundle has no pip).
"""
import os
import re
import shutil

_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def render_template(text, mapping):
    """Replace {{KEY}} with mapping[KEY]. Raise KeyError on any unfilled placeholder."""
    def sub(m):
        key = m.group(1)
        if key not in mapping:
            raise KeyError(f"no value for placeholder {{{{{key}}}}}")
        return str(mapping[key])
    return _PLACEHOLDER.sub(sub, text)


def assemble_soul(persona_text, guidance_text):
    """Concatenate a persona card and the memory-guidance into one soul draft."""
    return persona_text.rstrip() + "\n\n---\n\n" + guidance_text.lstrip()


def build_soul_draft(persona_path, guidance_path):
    """Read a persona card + memory-guidance file, return the assembled soul draft."""
    with open(os.path.expanduser(persona_path)) as f:
        persona = f.read()
    with open(os.path.expanduser(guidance_path)) as f:
        guidance = f.read()
    return assemble_soul(persona, guidance)


# brew `whisper-cpp` ships `whisper-cli` (older builds: `main`/`whisper`). Probe in order.
WHISPER_BINS = ("whisper-cli", "whisper-cpp", "whisper", "main")


def check_say():
    """macOS built-in TTS (distribution default). Fully local, zero-install."""
    path = shutil.which("say")
    return ("OK", path) if path else ("FAIL", "macOS `say` not found (expected on macOS)")


def check_whisper(model_path):
    """Local STT = whisper.cpp + a ggml model. WARN (not FAIL): voice is optional infra."""
    binary = next((b for b in WHISPER_BINS if shutil.which(b)), None)
    if not binary:
        return ("WARN", "whisper.cpp not on PATH — `brew install whisper-cpp`")
    if not os.path.exists(os.path.expanduser(model_path)):
        return ("WARN", f"whisper model missing: {model_path} — download a ggml-base model")
    return ("OK", f"{binary} + model {model_path}")


def check_piper(model_path):
    """Optional local TTS upgrade. Absent is fine (default TTS is `say`)."""
    if not shutil.which("piper"):
        return ("WARN", "piper not installed (optional TTS upgrade — `brew install piper-tts`)")
    if not os.path.exists(os.path.expanduser(model_path)):
        return ("WARN", f"piper voice model missing: {model_path}")
    return ("OK", f"piper + {model_path}")
