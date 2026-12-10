#!/usr/bin/env python3
"""Build v06 notebook: v05 stable base (0.360) + sonnguyen 0.403 faster-turns/64k-convo + PLAN_EVERY_S=10."""

import ast
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
V05_NB = BASE_DIR / "notebooks" / "v05_turn_mode_stable" / "gga-v05-turn-mode-stable.ipynb"
OUT_DIR = BASE_DIR / "notebooks" / "v06_faster_turns_64k"
OUT_NB = OUT_DIR / "gga-v06-faster-turns-64k.ipynb"
OUT_META = OUT_DIR / "kernel-metadata.json"

OUT_DIR.mkdir(parents=True, exist_ok=True)
nb = json.loads(V05_NB.read_text(encoding="utf-8"))

patches = [
    (10, "CONVO_TRIM_AT = 44000", "CONVO_TRIM_AT = 60000"),
    (10, "CONVO_KEEP_PAIRS = 3", "CONVO_KEEP_PAIRS = 4"),
    (10, "PLAN_EVERY_S=15.0", "PLAN_EVERY_S=10.0"),
    (13, "TURN_SETTLE_S = 1.2", "TURN_SETTLE_S = 0.8"),
    (13, "TURN_SETTLE_MAX_S = 4.0", "TURN_SETTLE_MAX_S = 3.0"),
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
    "id": "tsuyoshichiba/gga-v06-faster-turns-64k",
    "title": "gga-v06-faster-turns-64k",
    "code_file": "gga-v06-faster-turns-64k.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": False,
    "keywords": [],
    "dataset_sources": ["dfranzen/pennyroyal-v253"],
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
