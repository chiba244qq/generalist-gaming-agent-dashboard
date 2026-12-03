#!/usr/bin/env python3
"""Generate Colab Pro validation & Tracer notebook for Generalist Gaming Agent."""

import json
from pathlib import Path

OUT_PATH = Path(__file__).resolve().parent.parent / "notebooks" / "colab_validation" / "gga_colab_tracer.ipynb"


def md_cell(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip("\n").splitlines()],
    }


def code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.strip("\n").splitlines()],
    }


cells = [
    md_cell("""
# Generalist Gaming Agent (GGA) — Colab Pro 検証 & Tracer ノートブック

このノートブックは、Kaggle の 6〜7 時間提出待ちを使わずに **Colab Pro (L4 / A100)** 上で以下を高速検証するためのハーネスです：
1. **環境構築**: Playwright + Chromium + Xvfb + `gga` ゲーム環境のセットアップ
2. **Tracer (`viewer.html`)**: 毎ターンのスクリーンショット・クリック座標・応答時間・CoT・Refusal エラーを記録し、単一 HTML ビューアで再生
3. **エージェント検証**: `probe_only`（疎通テスト）または `qwen25_vl_7b`（L4 24GB でも動作する軽量 VLM + StartStep + クロップ）で短縮ベンチマークを実行

> **事前準備**: Colab 左メニューの「シークレット（鍵アイコン）」に `KAGGLE_USERNAME` と `KAGGLE_KEY` を登録しておくと自動でデータ取得できます（未登録の場合は `kaggle.json` のアップロード画面が出ます）。
"""),
    code_cell("""
#@title 1. 環境セットアップ (Playwright / Chromium / Xvfb / Kaggle)
import os, subprocess, sys

!pip install -q kaggle playwright pillow tqdm accelerate transformers qwen-vl-utils
!apt-get -qq update && apt-get -qq install -y xvfb > /dev/null
!playwright install chromium
!playwright install-deps chromium > /dev/null 2>&1 || true

# Xvfb 起動 (重複起動防止)
subprocess.run("pkill -f 'Xvfb :99' || true", shell=True)
subprocess.Popen(["Xvfb", ":99", "-screen", "0", "1920x1080x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ["DISPLAY"] = ":99"
print("Setup complete. DISPLAY=:99")
"""),
    code_cell("""
#@title 2. Kaggle 認証 & GGA データセット取得
import json
from pathlib import Path

kaggle_dir = Path.home() / ".kaggle"
kaggle_dir.mkdir(exist_ok=True)
kaggle_json = kaggle_dir / "kaggle.json"

if not kaggle_json.exists():
    loaded = False
    try:
        from google.colab import userdata
        u = userdata.get("KAGGLE_USERNAME")
        k = userdata.get("KAGGLE_KEY")
        if u and k:
            kaggle_json.write_text(json.dumps({"username": u, "key": k}))
            loaded = True
            print("Loaded Kaggle credentials from Colab Secrets.")
    except Exception:
        pass

    if not loaded:
        from google.colab import files
        print("Upload your kaggle.json:")
        uploaded = files.upload()
        if "kaggle.json" in uploaded:
            kaggle_json.write_bytes(uploaded["kaggle.json"])
            loaded = True

os.chmod(kaggle_json, 0o600)

DATA_DIR = Path("/content/gga_data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
zip_path = DATA_DIR / "generalist-gaming-agent.zip"

if not (DATA_DIR / "gga" / "protocol.py").exists():
    print("Downloading generalist-gaming-agent competition files...")
    !kaggle competitions download -c generalist-gaming-agent -p /content/gga_data
    !unzip -q -o /content/gga_data/generalist-gaming-agent.zip -d /content/gga_data
    print("Unzipped GGA data.")

import sys
sys.path.insert(0, str(DATA_DIR))
os.environ["GGA_ROOT"] = str(DATA_DIR)
os.environ["GGA_SEED"] = "0"
print("GGA_ROOT =", os.environ["GGA_ROOT"])
"""),
    code_cell(r"""
#@title 3. Tracer & HTML ビューア (viewer.html) ジェネレータ
import base64
import html
import json
import time
from pathlib import Path


class TraceRecorder:
    def __init__(self, game_name: str, out_dir: str = "/content/traces"):
        self.game_name = game_name
        self.out_dir = Path(out_dir) / f"{game_name}_{int(time.time())}"
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.steps = []

    def record(self, turn: int, obs, action, result: dict, latency_s: float, cot: str = ""):
        img_b64 = base64.b64encode(obs.image).decode("ascii")
        self.steps.append({
            "turn": turn,
            "frame": getattr(obs, "frame", turn),
            "elapsed_s": round(getattr(obs, "elapsed_s", 0.0), 2),
            "latency_ms": round(latency_s * 1000, 1),
            "tool": action.tool,
            "params": action.params,
            "ok": bool(result.get("ok", True)),
            "error": result.get("error", ""),
            "cot": cot,
            "img_b64": img_b64,
            "width": obs.info.get("width", 1600),
            "height": obs.info.get("height", 1000),
        })

    def save_html(self) -> Path:
        jsonl_path = self.out_dir / "trace.jsonl"
        with open(jsonl_path, "w", encoding="utf-8") as f:
            for s in self.steps:
                row = {k: v for k, v in s.items() if k != "img_b64"}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

        steps_json = json.dumps(self.steps, ensure_ascii=False)
        html_doc = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<title>GGA Tracer — {html.escape(self.game_name)}</title>
<style>
  body {{ font-family: system-ui, sans-serif; background: #0b0f19; color: #e5e7eb; margin: 0; padding: 20px; }}
  .wrap {{ max-width: 1100px; margin: 0 auto; }}
  .controls {{ display: flex; gap: 10px; align-items: center; margin-bottom: 14px; }}
  button {{ background: #4f46e5; color: #fff; border: 0; padding: 8px 14px; border-radius: 6px; cursor: pointer; }}
  .grid {{ display: grid; grid-template-columns: 2fr 1fr; gap: 16px; }}
  .stage {{ position: relative; background: #111827; border: 1px solid #374151; border-radius: 8px; overflow: hidden; }}
  .stage img {{ width: 100%; display: block; }}
  .dot {{ position: absolute; width: 14px; height: 14px; border-radius: 50%; background: rgba(239,68,68,0.85); border: 2px solid #fff; transform: translate(-50%, -50%); pointer-events: none; }}
  .panel {{ background: #111827; border: 1px solid #374151; border-radius: 8px; padding: 14px; font-size: 13px; }}
  pre {{ background: #0b0f19; padding: 10px; border-radius: 6px; overflow-x: auto; white-space: pre-wrap; }}
</style></head>
<body><div class="wrap">
  <h2>GGA Tracer: {html.escape(self.game_name)} ({len(self.steps)} turns)</h2>
  <div class="controls">
    <button onclick="go(-1)">Prev</button>
    <input id="slider" type="range" min="0" max="{max(0, len(self.steps)-1)}" value="0" oninput="render(this.value)" style="flex:1">
    <button onclick="go(1)">Next</button>
    <span id="counter"></span>
  </div>
  <div class="grid">
    <div class="stage"><img id="frame"><div id="dot" class="dot" style="display:none"></div></div>
    <div class="panel">
      <div><strong>Meta:</strong> <span id="meta"></span></div>
      <div><strong>Action:</strong><pre id="action"></pre></div>
      <div><strong>CoT / Notes:</strong><pre id="cot"></pre></div>
      <div style="color:#f87171"><strong>Error:</strong> <span id="err"></span></div>
    </div>
  </div>
</div>
<script>
const STEPS = {steps_json};
let idx = 0;
function go(d) {{ render(Math.max(0, Math.min(STEPS.length - 1, idx + d))); }}
function render(i) {{
  idx = Number(i);
  document.getElementById('slider').value = idx;
  const s = STEPS[idx];
  if (!s) return;
  document.getElementById('counter').textContent = `${{idx+1}} / ${{STEPS.length}}`;
  document.getElementById('frame').src = 'data:image/jpeg;base64,' + s.img_b64;
  document.getElementById('meta').textContent = `turn=${{s.turn}} | t=${{s.elapsed_s}}s | latency=${{s.latency_ms}}ms | ok=${{s.ok}}`;
  document.getElementById('action').textContent = JSON.stringify({{tool: s.tool, params: s.params}}, null, 2);
  document.getElementById('cot').textContent = s.cot || '(none)';
  document.getElementById('err').textContent = s.error || '-';
  const dot = document.getElementById('dot');
  if (s.params && typeof s.params.x === 'number' && typeof s.params.y === 'number') {{
    dot.style.display = 'block';
    dot.style.left = (s.params.x / s.width * 100) + '%';
    dot.style.top = (s.params.y / s.height * 100) + '%';
  }} else {{
    dot.style.display = 'none';
  }}
}}
render(0);
</script></body></html>'''
        viewer_path = self.out_dir / "viewer.html"
        viewer_path.write_text(html_doc, encoding="utf-8")
        return viewer_path
"""),
    code_cell(r"""
#@title 4. 検証用エージェント定義 (probe_only / qwen25_vl_7b)
import io, json, re, time
import numpy as np
from PIL import Image
from gga.protocol import Action

AGENT_MODE = "qwen25_vl_7b"  #@param ["probe_only", "qwen25_vl_7b"]
MODEL_ID = "Qwen/Qwen2.5-VL-7B-Instruct"

vlm_model = None
vlm_processor = None

if AGENT_MODE == "qwen25_vl_7b":
    import torch
    from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
    print(f"Loading {MODEL_ID} in bfloat16...")
    vlm_processor = AutoProcessor.from_pretrained(MODEL_ID)
    vlm_model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        MODEL_ID, torch_dtype=torch.bfloat16, device_map="auto"
    )
    print("Model loaded.")


class ColabTestAgent:
    def __init__(self, mode: str = AGENT_MODE):
        self.mode = mode
        self.turn = 0
        self.last_cot = ""
        self.thought_s = 0.0

    def step(self, obs, tools):
        t0 = time.time()
        self.turn += 1

        if self.mode == "probe_only" or self.turn <= 2:
            key = "Space" if self.turn % 2 == 1 else "Enter"
            action = Action("press_key", {"key": key})
            self.last_cot = f"StartStep probe ({key})"
            self.thought_s = time.time() - t0
            return action

        # Game-area crop & resize for fast VLM inference
        img = Image.open(io.BytesIO(obs.image)).convert("RGB")
        w, h = img.size
        img_small = img.resize((min(800, w), min(500, h)))

        brief = obs.info.get("brief", "")[:400]
        prompt = (
            f"You are playing a real-time browser game. Brief: {brief}\\n"
            f"Last action feedback: {obs.last_action}\\n"
            "Return ONLY one JSON object on 0-999 normalized coordinates, e.g.:\\n"
            '{"tool":"click","params":{"x":500,"y":500}} or '
            '{"tool":"press_key","params":{"key":"ArrowRight"}} or '
            '{"tool":"sequence","params":{"steps":[{"keys":["ArrowUp"],"duration_ms":150}]}}'
        )

        messages = [{"role": "user", "content": [{"type": "image", "image": img_small}, {"type": "text", "text": prompt}]}]
        text = vlm_processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        from qwen_vl_utils import process_vision_info
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = vlm_processor(text=[text], images=image_inputs, videos=video_inputs, padding=True, return_tensors="pt").to(vlm_model.device)

        with torch.no_grad():
            out_ids = vlm_model.generate(**inputs, max_new_tokens=96, do_sample=False)
        gen = vlm_processor.batch_decode(out_ids[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]
        self.last_cot = gen

        action = Action("skip", {})
        m = re.search(r"\\{.*\\}", gen, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(0))
                tool = obj.get("tool", "skip")
                params = obj.get("params", {})
                if "x" in params and "y" in params:
                    params["x"] = int(max(0, min(w - 1, params["x"] * w / 1000)))
                    params["y"] = int(max(0, min(h - 1, params["y"] * h / 1000)))
                action = Action(tool, params)
            except Exception:
                pass

        self.thought_s = time.time() - t0
        return action
"""),
    code_cell("""
#@title 5. 短縮ベンチマーク実行 & Tracer 保存
from statistics import median
from IPython.display import HTML, display
from gga.game import Game

GAME = "asteroid_capitalist"  #@param ["asteroid_capitalist", "blarglike", "cavebots", "off_line"]
PLAY_SECONDS = 45             #@param {type:"integer"}

game = Game(GAME, video_dir="/content/traces")
game.initialize({"minutes": PLAY_SECONDS / 60})
tools = game.tools()
agent = ColabTestAgent()
recorder = TraceRecorder(GAME)

turns = 0
refused = []
latencies = []

while not game.is_terminal():
    obs = game.get_observation()
    action = agent.step(obs, tools)
    result = game.handle_tool(action.tool, action.params)
    recorder.record(turns + 1, obs, action, result, agent.thought_s, agent.last_cot)
    turns += 1
    latencies.append(agent.thought_s)
    if not result.get("ok", True) and not game.is_terminal():
        refused.append(result.get("error"))

game.stop()
viewer_path = recorder.save_html()
print(f"Done: {GAME} | turns={turns} | median_latency={median(latencies)*1000:.1f}ms | max={max(latencies)*1000:.1f}ms | refused={len(refused)}")
print(f"Tracer saved to: {viewer_path}")
display(HTML(f"<p><b>Tracer generated:</b> <code>{viewer_path}</code> (download from Colab Files pane to inspect)</p>"))
"""),
]

notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10.12"},
    },
    "nbformat": 4,
    "nbformat_minor": 4,
}

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
OUT_PATH.write_text(json.dumps(notebook, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Generated {OUT_PATH}")
