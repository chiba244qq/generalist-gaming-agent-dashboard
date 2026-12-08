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
    (6, "FULL_COMMIT = True", "FULL_COMMIT = False\nPLAY_LIVE_WATCH = False  # True (Interactive Edit only): start model server & watch live gameplay"),
    (6, "SERVE_AT_S = 13.5 * 60", "SERVE_AT_S = 12.5 * 60"),
    (8, "if not (RERUN or FULL_COMMIT):", "if not (RERUN or FULL_COMMIT or PLAY_LIVE_WATCH):"),
    (10, "COACH_THINK = 2000", "COACH_THINK = 1280"),
    (10, "PLAN_MAX_TOKENS=1000", "PLAN_MAX_TOKENS=896"),
]

for cell_idx, old, new in patches:
    src = "".join(nb["cells"][cell_idx]["source"])
    assert old in src, f"Target {old!r} not found in cell {cell_idx}"
    src = src.replace(old, new, 1)
    nb["cells"][cell_idx]["source"] = [line + "\n" for line in src.splitlines()]

watch_md = {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "## 5.5 Live Watch (Interactive Edit Only)\n",
        "\n",
        "Cell 6 で `PLAY_LIVE_WATCH = True` にしてこのセルを実行すると、RTX Pro 6000 上で AI がゲームをプレイする様子をライブ表示・動画保存します（本番 `RERUN` 時は自動スキップされます）。\n",
    ],
}
watch_code = {
    "cell_type": "code",
    "execution_count": None,
    "metadata": {},
    "outputs": [],
    "source": [line + "\n" for line in """WATCH_GAME = 'asteroid_capitalist'  # asteroid_capitalist, blarglike, cavebots, off_line
WATCH_SECONDS = 45
USE_SOLVER = False                  # False: watch Qwen3.8 Coach+Actor | True: watch scripted solver

if not RERUN and PLAY_LIVE_WATCH:
    from statistics import median
    from IPython.display import HTML, Image as Frame, display
    from gga.game import Game

    MANAGER.wait_until(SERVE_AT_S)
    print(f'Live watch ready at {time.time() - NOTEBOOK_START_TIME:.0f}s, model={MANAGER.state}')
    game = Game(WATCH_GAME, video_dir='/kaggle/working')
    game.initialize({'minutes': WATCH_SECONDS / 60})
    tools = game.tools()
    watch_agent = Agent() if USE_SOLVER else StartStepAgent()

    screen = display(HTML('<i>Starting...</i>'), display_id=True)
    status = display(HTML(''), display_id=True)
    turns, latencies = 0, []

    while not game.is_terminal():
        obs = game.get_observation()
        screen.update(Frame(data=obs.image, width=800))
        action = watch_agent.step(obs, tools)
        game.handle_tool(action.tool, action.params)
        turns += 1
        latencies.append(watch_agent.thought_s)
        notes = getattr(getattr(watch_agent, 'gemma', None), 'notes', '') or ''
        status.update(HTML(
            f'Turn {turns} | t={obs.elapsed_s:.1f}s | lat={watch_agent.thought_s*1000:.0f}ms | '
            f'<code>{watch_agent.last_action}</code><br><small>{notes[:200]}</small>'
        ))

    game.stop()
    print(f'Done: {WATCH_GAME} | turns={turns} | median_latency={median(latencies)*1000:.0f}ms')
""".splitlines()],
}

# Insert watch cells just before "## 6. Submit" (last 2 cells)
nb["cells"] = nb["cells"][:-2] + [watch_md, watch_code] + nb["cells"][-2:]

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
