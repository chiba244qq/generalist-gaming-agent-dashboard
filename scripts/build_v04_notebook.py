#!/usr/bin/env python3
"""Build v04 notebook from 0.429 Turn Mode v2 + Controller Trial/Lead stack."""

import ast
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC_NB = BASE_DIR / "notebooks" / "ref_0429" / "gga-agent-0-429.ipynb"
OUT_DIR = BASE_DIR / "notebooks" / "v04_0429_turn_mode"
OUT_NB = OUT_DIR / "gga-v04-0429-turn-mode.ipynb"
OUT_META = OUT_DIR / "kernel-metadata.json"

OUT_DIR.mkdir(parents=True, exist_ok=True)
nb = json.loads(SRC_NB.read_text(encoding="utf-8"))

patches = [
    (6, "FULL_COMMIT = True", "FULL_COMMIT = False"),
    (6, "SERVE_AT_S = 13.5 * 60", "SERVE_AT_S = 12.5 * 60"),
    (10, "COACH_THINK = 2000", "COACH_THINK = 1280"),
    (10, "PLAN_MAX_TOKENS=1000", "PLAN_MAX_TOKENS=896"),
]

for cell_idx, old, new in patches:
    src = "".join(nb["cells"][cell_idx]["source"])
    assert old in src, f"Target {old!r} not found in cell {cell_idx}"
    src = src.replace(old, new, 1)
    nb["cells"][cell_idx]["source"] = [line + "\n" for line in src.splitlines()]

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
    "id": "tsuyoshichiba/gga-v04-0429-turn-mode",
    "title": "gga-v04-0429-turn-mode",
    "code_file": "gga-v04-0429-turn-mode.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": False,
    "keywords": ["gpu"],
    "dataset_sources": ["dfranzen/pennyroyal-v253"],
    "kernel_sources": ["ozertuu/gga-sglang-cache-builder"],
    "competition_sources": ["generalist-gaming-agent"],
    "model_sources": [
        "dfranzen/albucino-qwen3-8-flash-next-drafter/Transformers/default/1",
        "dfranzen/intel-qwen3.8-flash-next-w4a16-autoround/Transformers/default/1",
    ],
    "docker_image": "gcr.io/kaggle-images/python@sha256:17b2fc7f27c25c6c2fd4230ec8e66097ab2b89fc88e1e4d6f338b72e1ee0bc3e",
    "machine_shape": "NvidiaRtxPro6000",
}
OUT_META.write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(f"Built and syntax-checked {OUT_NB}")
