#!/usr/bin/env python3
"""Build v07 notebook: alexchilton 0.410 Adaptive Coach + Failure Notes + goodpjw OURS_DIGIT_KEYS fix."""

import ast
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC_NB = BASE_DIR / "notebooks" / "ref_alex_0410" / "gga-0-410-adaptive-coach-failure-notes.ipynb"
OUT_DIR = BASE_DIR / "notebooks" / "v07_0410_adaptive_digitfix"
OUT_NB = OUT_DIR / "gga-v07-0410-adaptive-digitfix.ipynb"
OUT_META = OUT_DIR / "kernel-metadata.json"

OUT_DIR.mkdir(parents=True, exist_ok=True)
nb = json.loads(SRC_NB.read_text(encoding="utf-8"))

# Patch Cell 10: apply OURS_DIGIT_KEYS fix to parse_program
old_block = """        verb = toks[0].lower().rstrip(':')
        args = toks[1:]
        nums = [float(a) for a in args if _NUM.match(a)]"""

new_block = """        verb = toks[0].lower().rstrip(':')
        args = toks[1:]
        if (verb in ('tap', 'press', 'key', 'hold', 'keys') and args
                and re.fullmatch(r'\\d', args[0])):
            args = ['Digit' + args[0]] + args[1:]
        nums = [float(a) for a in args if _NUM.match(a)]"""

src10 = "".join(nb["cells"][10]["source"])
assert old_block in src10, "Target parse_program block not found in Cell 10"
src10 = src10.replace(old_block, new_block, 1)
nb["cells"][10]["source"] = [line + "\n" for line in src10.splitlines()]

# Patch Cell 4: set SERVE_AT_S = 13.5 * 60 (safer readiness margin for SGLang startup variance)
src4 = "".join(nb["cells"][4]["source"])
assert "SERVE_AT_S = 13.0 * 60" in src4, "SERVE_AT_S not found in Cell 4"
src4 = src4.replace("SERVE_AT_S = 13.0 * 60", "SERVE_AT_S = 13.5 * 60", 1)
nb["cells"][4]["source"] = [line + "\n" for line in src4.splitlines()]

for i, c in enumerate(nb["cells"]):
    if c.get("cell_type") == "code":
        lines = "".join(c["source"]).splitlines(keepends=True)
        if lines and lines[0].lstrip().startswith("%%"):
            lines = lines[1:]
        lines = [
            (" " * (len(l) - len(l.lstrip())) + "pass\n")
            if l.lstrip().startswith("!")
            else l
            for l in lines
        ]
        ast.parse("".join(lines))

OUT_NB.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding="utf-8")

meta = {
    "id": "tsuyoshichiba/gga-v07-0410-adaptive-digitfix",
    "title": "gga-v07-0410-adaptive-digitfix",
    "code_file": "gga-v07-0410-adaptive-digitfix.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": False,
    "keywords": ["gpu"],
    "dataset_sources": [
        "dfranzen/pennyroyal-v253",
        "carsonrodrigues/py312-portable",
    ],
    "kernel_sources": ["ozertuu/gga-sglang-cache-builder"],
    "competition_sources": ["generalist-gaming-agent"],
    "model_sources": [
        "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
        "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
    ],
    "docker_image": "gcr.io/kaggle-private-byod/python@sha256:9a6bcfda6d03b2cd9aa347ee8c1bae62043328ed0f4afe9bda014e4f8bbf9435",
    "machine_shape": "NvidiaRtxPro6000",
}
OUT_META.write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(f"Built and syntax-checked {OUT_NB}")
