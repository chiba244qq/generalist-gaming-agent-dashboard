#!/usr/bin/env python3
"""Build v05 notebook: v03 stable base (0.349) + 0.415 Turn Mode v2 (Cells 13 & 19)."""

import ast
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
V03_NB = BASE_DIR / "notebooks" / "v03_tuned_coach_actor" / "gga-v03-tuned-coach-actor.ipynb"
R415_NB = BASE_DIR / "notebooks" / "ref_0415" / "gga-0-415-thinking-coach-fast-actor-turn-mode.ipynb"
OUT_DIR = BASE_DIR / "notebooks" / "v05_turn_mode_stable"
OUT_NB = OUT_DIR / "gga-v05-turn-mode-stable.ipynb"
OUT_META = OUT_DIR / "kernel-metadata.json"

OUT_DIR.mkdir(parents=True, exist_ok=True)
nb = json.loads(V03_NB.read_text(encoding="utf-8"))
nb415 = json.loads(R415_NB.read_text(encoding="utf-8"))

# Transplant Turn Mode v2 (Cell 13) and turn_hold guard (Cell 19) onto v03's proven stable stack
nb["cells"][13]["source"] = nb415["cells"][13]["source"]
nb["cells"][19]["source"] = nb415["cells"][19]["source"]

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
    "id": "tsuyoshichiba/gga-v05-turn-mode-stable",
    "title": "gga-v05-turn-mode-stable",
    "code_file": "gga-v05-turn-mode-stable.ipynb",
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
