#!/usr/bin/env python3
"""Generate Colab Pro validation & Tracer notebook (v3: Diagnostics, Stats, and Log Export)."""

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
# Generalist Gaming Agent (GGA) — Colab Pro 検証 & Tracer ノートブック (v8)

このノートブックは、Colab Pro (L4 / A100 / T4) 上で以下を高速検証・診断するための統合ハーネスです：
1. **v8 `mouse_first` モード導入**: `"no keyboard"` / `"mouse-only"` / `"drag"` 等を正確に判定し、`click` / `move` / `buttons:["left"]` シーケンスでマウス専用ゲーム（`roads`, `falling_down`, `pulse`）に対応
2. **Start Step 最適化**: Turn 2 からすぐ VLM が画面を見て `NEW GAME` ボタン等を直接操作
3. **未知ゲーム評価 (A)**: `alexchilton/gga-open-jam-games-test-set`（54本）で正規化スコアを算出し、`docs/COLAB_LATEST_REPORT.md` へ出力

> **事前準備**: Colab 左メニューのシークレット（鍵アイコン）に `KAGGLE_USERNAME` と `KAGGLE_KEY` を登録してください。結果を自動で GitHub に Push したい場合は `GITHUB_TOKEN` も登録できます。
"""),
    code_cell("""
#@title 1. 環境セットアップ (Playwright / Chromium / Xvfb / Kaggle)
import os, subprocess, sys

USE_VLLM = False  #@param {type:"boolean"}

!pip install -q kaggle playwright pillow tqdm accelerate transformers qwen-vl-utils pandas bitsandbytes
if USE_VLLM:
    !pip install -q vllm

!apt-get -qq update && apt-get -qq install -y xvfb > /dev/null
!playwright install chromium
!playwright install-deps chromium > /dev/null 2>&1 || true

subprocess.run("pkill -f 'Xvfb :99' || true", shell=True)
subprocess.Popen(["Xvfb", ":99", "-screen", "0", "1920x1080x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ["DISPLAY"] = ":99"
print("Setup complete. DISPLAY=:99 | USE_VLLM =", USE_VLLM)
"""),
    code_cell("""
#@title 2. Kaggle 認証 & GGA + Open Jam Test Set (54ゲーム) 取得
import json, shutil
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
        uploaded = files.upload()
        if "kaggle.json" in uploaded:
            kaggle_json.write_bytes(uploaded["kaggle.json"])

os.chmod(kaggle_json, 0o600)

DATA_DIR = Path("/content/gga_data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
if not (DATA_DIR / "gga" / "protocol.py").exists():
    print("Downloading generalist-gaming-agent...")
    !kaggle competitions download -c generalist-gaming-agent -p /content/gga_data
    !unzip -q -o /content/gga_data/generalist-gaming-agent.zip -d /content/gga_data

OPEN_JAM_DIR = Path("/content/open_jam_work")
if not (OPEN_JAM_DIR / "tools" / "extra_games_score.py").exists():
    print("Downloading alexchilton/gga-open-jam-games-test-set...")
    OPEN_JAM_DIR.mkdir(parents=True, exist_ok=True)
    !kaggle datasets download -d alexchilton/gga-open-jam-games-test-set -p /content/open_jam_work
    !unzip -q -o /content/open_jam_work/gga-open-jam-games-test-set.zip -d /content/open_jam_work

raw_dir = OPEN_JAM_DIR / "data" / "raw"
raw_dir.mkdir(parents=True, exist_ok=True)
if not (raw_dir / "gga").exists():
    shutil.copytree(DATA_DIR / "gga", raw_dir / "gga")
for fname in ["games.json", "__init__.py"]:
    src = DATA_DIR / fname
    if src.exists() and not (raw_dir / fname).exists():
        shutil.copy(src, raw_dir / fname)

import sys
if str(DATA_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_DIR))
os.environ["GGA_ROOT"] = str(DATA_DIR)
os.environ["GGA_SEED"] = "0"
print("Data ready: GGA_ROOT =", os.environ["GGA_ROOT"], "| OPEN_JAM =", OPEN_JAM_DIR)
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
<title>GGA Tracer - {html.escape(self.game_name)}</title>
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
#@title 4. 高速化エージェント & 診断対応ローカル推論サーバー (127.0.0.1:8899)
import base64, io, json, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from statistics import median
import numpy as np
from PIL import Image
from gga.protocol import Action

AGENT_MODE = "qwen25_vl_7b_fast"  #@param ["probe_only", "qwen25_vl_7b_fast"]
MODEL_ID = "Qwen/Qwen2.5-VL-7B-Instruct"  #@param ["Qwen/Qwen2.5-VL-7B-Instruct", "Qwen/Qwen2.5-VL-3B-Instruct"]
LOAD_IN_4BIT = "auto"  #@param ["auto", "always", "never"]
MAX_IMG_W = 512   #@param {type:"integer"}
MAX_IMG_H = 320   #@param {type:"integer"}
MAX_NEW_TOKENS = 64  #@param {type:"integer"}
USE_CROP = True   #@param {type:"boolean"}

vlm_model = None
vlm_processor = None
infer_lock = threading.Lock()

STATS = {"calls": 0, "json_ok": 0, "json_fail": 0, "loop_breaks": 0, "latencies_ms": [], "samples": [], "tools": {}, "briefs": []}
SESSION_STATE = {"prev_arr": None, "history": [], "last_sig": None, "stall_count": 0, "click_streak": 0, "recorder": None, "game_idx": 0}

if AGENT_MODE == "qwen25_vl_7b_fast":
    import os
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    import torch
    from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor, BitsAndBytesConfig
    if vlm_model is None:
        vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3) if torch.cuda.is_available() else 0.0
        use_4bit = (LOAD_IN_4BIT == "always") or (LOAD_IN_4BIT == "auto" and vram_gb < 22.0 and "7B" in MODEL_ID)
        dtype = torch.float16 if vram_gb < 22.0 else torch.bfloat16
        print(f"GPU VRAM: {vram_gb:.1f} GB | Loading {MODEL_ID} | 4bit={use_4bit} | dtype={dtype}")
        vlm_processor = AutoProcessor.from_pretrained(MODEL_ID)
        load_kwargs = {"device_map": "auto"}
        if use_4bit:
            load_kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=dtype,
            )
        else:
            load_kwargs["torch_dtype"] = dtype
        vlm_model = Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL_ID, **load_kwargs)
        vlm_model.eval()
        print("Model loaded successfully.")


def reset_stats():
    STATS["calls"] = 0
    STATS["json_ok"] = 0
    STATS["json_fail"] = 0
    STATS["loop_breaks"] = 0
    STATS["latencies_ms"] = []
    STATS["samples"] = []
    STATS["tools"] = {}
    STATS["briefs"] = []
    SESSION_STATE["prev_arr"] = None
    SESSION_STATE["history"] = []
    SESSION_STATE["last_sig"] = None
    SESSION_STATE["stall_count"] = 0
    SESSION_STATE["click_streak"] = 0


def detect_game_area(img: Image.Image):
    arr = np.asarray(img)
    h, w, _ = arr.shape
    if not USE_CROP or h < 100 or w < 100:
        return img, (0, 0, w, h)
    bg = arr[0, 0].astype(np.int16)
    diff = np.abs(arr.astype(np.int16) - bg).max(axis=2) > 12
    ys, xs = np.where(diff)
    if len(xs) < 100 or len(ys) < 100:
        return img, (0, 0, w, h)
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    cw, ch = x1 - x0, y1 - y0
    if cw < w * 0.25 or ch < h * 0.25 or (cw > w * 0.96 and ch > h * 0.96):
        return img, (0, 0, w, h)
    return img.crop((x0, y0, x1, y1)), (x0, y0, cw, ch)


def infer_control_mode(brief: str) -> str:
    b = (brief or "").lower()
    if "no keyboard" in b or "mouse-only" in b or "mouse only" in b:
        return "mouse_first"
    kb_kw = ("arrow", "wasd", "keyboard", "spacebar", "space key")
    mouse_kw = ("mouse", "click", "drag", "cursor")
    has_kb = any(k in b for k in kb_kw)
    has_mouse = any(k in b for k in mouse_kw)
    if has_mouse and not has_kb:
        return "mouse_first"
    if has_kb and not has_mouse:
        return "keyboard_first"
    return "hybrid"


def infer_action_from_b64(img_b64: str, brief: str, last_action: str, w: int, h: int, turn: int):
    t0 = time.time()
    if turn == 1:
        if SESSION_STATE.get("recorder") and SESSION_STATE["recorder"].steps:
            p = SESSION_STATE["recorder"].save_html()
            print(f"[Server] Saved Open Jam trace: {p}")
        SESSION_STATE["game_idx"] += 1
        SESSION_STATE["recorder"] = TraceRecorder(f"open_jam_g{SESSION_STATE['game_idx']}")
        SESSION_STATE["prev_arr"] = None
        SESSION_STATE["history"] = []
        SESSION_STATE["last_sig"] = None
        SESSION_STATE["stall_count"] = 0
        SESSION_STATE["click_streak"] = 0
        STATS["briefs"].append({"game_idx": SESSION_STATE["game_idx"], "mode": infer_control_mode(brief), "brief": (brief or "")[:300]})

    raw_bytes = base64.b64decode(img_b64)
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    cropped, (x0, y0, cw, ch) = detect_game_area(img)
    img_small = cropped.resize((min(MAX_IMG_W, cw), min(MAX_IMG_H, ch)), Image.BILINEAR)
    cur_arr = np.asarray(img_small, dtype=np.int16)

    pixel_diff = 99.0
    if SESSION_STATE["prev_arr"] is not None and SESSION_STATE["prev_arr"].shape == cur_arr.shape:
        pixel_diff = float(np.abs(cur_arr - SESSION_STATE["prev_arr"]).mean())
    SESSION_STATE["prev_arr"] = cur_arr

    if AGENT_MODE == "probe_only" or turn <= 1:
        tool, params = "click", {"x": w // 2, "y": int(h * 0.65)}
        lat = time.time() - t0
        STATS["calls"] += 1
        STATS["json_ok"] += 1
        STATS["latencies_ms"].append(round(lat * 1000, 1))
        STATS["tools"][tool] = STATS["tools"].get(tool, 0) + 1
        SESSION_STATE["history"].append(f"t{turn}:{tool}(diff={pixel_diff:.1f})")
        return {"tool": tool, "params": params, "cot": f"StartStep({tool})", "latency_s": lat}

    hist_str = " | ".join(SESSION_STATE["history"][-4:]) if SESSION_STATE["history"] else "none"
    ctrl_mode = infer_control_mode(brief)
    force_seq = (ctrl_mode == "keyboard_first") or (ctrl_mode != "mouse_first" and SESSION_STATE["click_streak"] >= 3)

    if force_seq:
        prefill = '{"tool":"sequence","params":{"steps":[{"keys":["'
        prompt = (
            f"Real-time keyboard game. Goal/controls: {brief[:450]}\n"
            f"Recent actions & screen diff: {hist_str}\n"
            "Pick the best single key and duration_ms (150-350) to make progress right now. Output ONLY 1 step and close JSON immediately.\n"
            "Valid KeyNames: ArrowLeft, ArrowRight, ArrowUp, ArrowDown, Space, Enter, w, a, s, d.\n"
            "Complete the JSON sequence:"
        )
    elif ctrl_mode == "mouse_first":
        prefill = '{"tool":"'
        stall_warn = ""
        if pixel_diff < 1.5:
            stall_warn = "WARNING: Screen barely changed! Try a different area, 'move', or a drag sequence.\n"
        prompt = (
            f"Real-time MOUSE-ONLY game. Goal/controls: {brief[:450]}\n"
            f"Recent actions & screen diff: {hist_str}\n"
            f"Current screen diff={pixel_diff:.1f}. {stall_warn}"
            "Do NOT use keyboard keys. Choose the best mouse tool on 0-999 grid:\n"
            '- {"tool":"click","params":{"x":<int 0-999>,"y":<int 0-999>}} (start/jump/click target)\n'
            '- {"tool":"move","params":{"x":<int 0-999>,"y":<int 0-999>}} (steer/aim cursor)\n'
            '- {"tool":"sequence","params":{"steps":[{"buttons":["left"],"x":<int>,"y":<int>,"duration_ms":200},{"buttons":["left"],"x":<int>,"y":<int>,"duration_ms":200}]}} (press/hold/drag)\n'
            "Output ONLY one compact JSON object:"
        )
    else:
        prefill = '{"tool":"'
        stall_warn = ""
        if pixel_diff < 1.5:
            stall_warn = "WARNING: Screen barely changed! Switch to keyboard sequence or click a different UI element.\n"
        prompt = (
            f"Real-time game. Goal/controls: {brief[:450]}\n"
            f"Recent actions & screen diff: {hist_str}\n"
            f"Current screen diff={pixel_diff:.1f}. {stall_warn}"
            "Choose 'sequence' for movement/action or 'click' ONLY on visible buttons/targets.\n"
            "Output ONLY one compact JSON object on 0-999 grid:\n"
            '- {"tool":"sequence","params":{"steps":[{"keys":["<KeyName>"],"duration_ms":250}]}}\n'
            '- {"tool":"click","params":{"x":<int 0-999>,"y":<int 0-999>}}\n'
            "Valid KeyNames: ArrowLeft, ArrowRight, ArrowUp, ArrowDown, Space, Enter, w, a, s, d"
        )

    messages = [{"role": "user", "content": [{"type": "image", "image": img_small}, {"type": "text", "text": prompt}]}]
    text = vlm_processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True) + prefill
    from qwen_vl_utils import process_vision_info
    image_inputs, video_inputs = process_vision_info(messages)

    with infer_lock:
        import torch
        inputs = vlm_processor(text=[text], images=image_inputs, videos=video_inputs, padding=True, return_tensors="pt").to(vlm_model.device)
        with torch.inference_mode():
            out_ids = vlm_model.generate(
                **inputs, max_new_tokens=MAX_NEW_TOKENS, do_sample=False,
                stop_strings=["}]}}"], tokenizer=vlm_processor.tokenizer,
            )
        tail = vlm_processor.batch_decode(out_ids[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]

    gen = prefill + tail
    tool, params = "skip", {}
    parsed_ok = False
    m = re.search(r"\{.*\}", gen, re.DOTALL)
    if m:
        try:
            obj = json.loads(m.group(0))
            tool = obj.get("tool", "skip")
            params = obj.get("params", {}) or {}
            if "x" in params and "y" in params:
                params["x"] = int(max(0, min(w - 1, x0 + params["x"] * cw / 1000.0)))
                params["y"] = int(max(0, min(h - 1, y0 + params["y"] * ch / 1000.0)))
            if tool == "sequence" and isinstance(params.get("steps"), list):
                for st in params["steps"]:
                    if isinstance(st, dict) and "x" in st and "y" in st:
                        st["x"] = int(max(0, min(w - 1, x0 + st["x"] * cw / 1000.0)))
                        st["y"] = int(max(0, min(h - 1, y0 + st["y"] * ch / 1000.0)))
            parsed_ok = True
        except Exception:
            pass

    if not parsed_ok and force_seq:
        km = re.search(r'"keys":\s*\["([^"]+)"', gen)
        if km:
            dm = re.search(r'"duration_ms":\s*(\d+)', gen)
            dur = int(dm.group(1)) if dm else 250
            tool = "sequence"
            params = {"steps": [{"keys": [km.group(1)], "duration_ms": min(400, max(50, dur))}]}
            parsed_ok = True

    # Anti-loop fallback: if identical action repeats with near-zero screen diff, rotate keyboard sequence
    sig = f"{tool}:{json.dumps(params, sort_keys=True)}"
    if sig == SESSION_STATE["last_sig"] and pixel_diff < 1.5:
        SESSION_STATE["stall_count"] += 1
    else:
        SESSION_STATE["stall_count"] = 0
    SESSION_STATE["last_sig"] = sig

    if SESSION_STATE["stall_count"] >= 2:
        if ctrl_mode == "mouse_first":
            pts = [(int(w * 0.35), int(h * 0.5)), (int(w * 0.65), int(h * 0.5)), (int(w * 0.5), int(h * 0.4)), (int(w * 0.5), int(h * 0.7))]
            px, py = pts[(turn + SESSION_STATE["stall_count"]) % len(pts)]
            tool, params = "click", {"x": px, "y": py}
            gen = f"[LOOP_BREAK->click({px},{py})] " + gen
        else:
            rot_keys = ["ArrowRight", "ArrowLeft", "ArrowUp", "Space"]
            rk = rot_keys[(turn + SESSION_STATE["stall_count"]) % len(rot_keys)]
            tool = "sequence"
            params = {"steps": [{"keys": [rk], "duration_ms": 250}]}
            gen = f"[LOOP_BREAK->{rk}] " + gen
        STATS["loop_breaks"] += 1

    if tool == "click":
        SESSION_STATE["click_streak"] += 1
    else:
        SESSION_STATE["click_streak"] = 0

    lat = time.time() - t0
    STATS["calls"] += 1
    STATS["json_ok" if parsed_ok else "json_fail"] += 1
    STATS["latencies_ms"].append(round(lat * 1000, 1))
    STATS["tools"][tool] = STATS["tools"].get(tool, 0) + 1
    SESSION_STATE["history"].append(f"t{turn}:{tool}(diff={pixel_diff:.1f})")
    # Record frame into server-side TraceRecorder for Open Jam playback
    if SESSION_STATE.get("recorder") is not None:
        SESSION_STATE["recorder"].steps.append({
            "turn": turn, "frame": turn, "elapsed_s": 0.0, "latency_ms": round(lat * 1000, 1),
            "tool": tool, "params": params, "ok": True, "error": "", "cot": gen,
            "img_b64": img_b64, "width": w, "height": h,
        })
    if len(STATS["samples"]) < 8:
        STATS["samples"].append({"turn": turn, "ok": parsed_ok, "diff": round(pixel_diff, 1), "tool": tool, "raw": gen[:160]})
    return {"tool": tool, "params": params, "cot": gen, "latency_s": lat}


def extract_brief(info: dict) -> str:
    if not isinstance(info, dict):
        return ""
    parts = []
    for k in ("description", "brief", "goal", "controls", "instructions", "title"):
        v = info.get(k)
        if v:
            parts.append(f"{k}: {v}")
    if not parts:
        parts = [f"{k}: {v}" for k, v in info.items() if k not in ("width", "height", "remaining_s", "frame", "elapsed_s") and v]
    return " | ".join(parts)


class FastColabAgent:
    def __init__(self):
        self.turn = 0
        self.last_cot = ""
        self.thought_s = 0.0

    def step(self, obs, tools):
        self.turn += 1
        img_b64 = base64.b64encode(obs.image).decode("ascii")
        res = infer_action_from_b64(
            img_b64, extract_brief(obs.info), str(obs.last_action),
            obs.info.get("width", 1600), obs.info.get("height", 1000), self.turn,
        )
        self.last_cot = res["cot"]
        self.thought_s = res["latency_s"]
        return Action(res["tool"], res["params"])


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/reset":
            reset_stats()
            SESSION_STATE["recorder"] = None
            SESSION_STATE["game_idx"] = 0
            body = b'{"ok":true}'
        elif self.path == "/save_trace":
            saved = []
            if SESSION_STATE.get("recorder") and SESSION_STATE["recorder"].steps:
                saved.append(str(SESSION_STATE["recorder"].save_html()))
                SESSION_STATE["recorder"] = None
            body = json.dumps({"saved": saved}).encode("utf-8")
        else:
            lats = STATS["latencies_ms"]
            summary = {
                "calls": STATS["calls"],
                "json_ok": STATS["json_ok"],
                "json_fail": STATS["json_fail"],
                "loop_breaks": STATS["loop_breaks"],
                "median_ms": round(median(lats), 1) if lats else 0.0,
                "max_ms": max(lats) if lats else 0.0,
                "tools": STATS["tools"],
                "samples": STATS["samples"],
                "briefs": STATS["briefs"],
            }
            body = json.dumps(summary, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(length))
        res = infer_action_from_b64(
            req["img_b64"], req["brief"], req["last_action"], req["w"], req["h"], req["turn"]
        )
        body = json.dumps(res).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if not globals().get("_HTTP_STARTED"):
    srv = ThreadingHTTPServer(("127.0.0.1", 8899), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _HTTP_STARTED = True
    print("Local inference server listening on http://127.0.0.1:8899 (POST /, GET /stats, GET /reset)")
"""),
    code_cell(r"""
#@title 5. 公開4ゲーム 単体ベンチマーク & ライブ表示 & Tracer 出力
import urllib.request
from statistics import median
from IPython.display import HTML, Image as Frame, display
from gga.game import Game

urllib.request.urlopen("http://127.0.0.1:8899/reset").read()

GAME = "asteroid_capitalist"  #@param ["asteroid_capitalist", "blarglike", "cavebots", "off_line"]
PLAY_SECONDS = 45             #@param {type:"integer"}
LIVE_VIEW = True              #@param {type:"boolean"}

game = Game(GAME, video_dir="/content/traces")
game.initialize({"minutes": PLAY_SECONDS / 60})
tools = game.tools()
agent = FastColabAgent()
recorder = TraceRecorder(GAME)

screen = display(HTML("<i>Starting game...</i>"), display_id=True) if LIVE_VIEW else None
status = display(HTML(""), display_id=True) if LIVE_VIEW else None

turns = 0
refused = []
latencies = []

while not game.is_terminal():
    obs = game.get_observation()
    if LIVE_VIEW:
        screen.update(Frame(data=obs.image, width=720))
    action = agent.step(obs, tools)
    result = game.handle_tool(action.tool, action.params)
    recorder.record(turns + 1, obs, action, result, agent.thought_s, agent.last_cot)
    turns += 1
    latencies.append(agent.thought_s)
    if LIVE_VIEW:
        status.update(HTML(f"Turn {turns} | t={obs.elapsed_s:.1f}s | latency={agent.thought_s*1000:.0f}ms | <code>{action.tool} {action.params}</code>"))
    if not result.get("ok", True) and not game.is_terminal():
        refused.append(result.get("error"))

game.stop()
viewer_path = recorder.save_html()
stats = json.loads(urllib.request.urlopen("http://127.0.0.1:8899/stats").read())
print(f"Done: {GAME} | turns={turns} | median={median(latencies)*1000:.1f}ms | max={max(latencies)*1000:.1f}ms | refused={len(refused)}")
print("Inference Stats:", json.dumps(stats, ensure_ascii=False))
print(f"Tracer saved to: {viewer_path}")
display(HTML(f"<p><b>Tracer generated:</b> <code>{viewer_path}</code></p>"))
"""),
    code_cell(r"""
#@title 6. 未知ゲームベンチマーク + 診断ログ自動レポート出力
import datetime, json, subprocess, sys, time, urllib.request
from pathlib import Path
import pandas as pd

urllib.request.urlopen("http://127.0.0.1:8899/reset").read()

Path("/content/open_jam_agent.py").write_text('''
import base64, json, urllib.request
from gga.protocol import Action

class Agent:
    def __init__(self):
        self.turn = 0

    def step(self, obs, tools):
        self.turn += 1
        info = obs.info if isinstance(obs.info, dict) else {}
        parts = [f"{k}: {info[k]}" for k in ("description", "brief", "goal", "controls", "instructions", "title") if info.get(k)]
        if not parts:
            parts = [f"{k}: {v}" for k, v in info.items() if k not in ("width", "height", "remaining_s", "frame", "elapsed_s") and v]
        payload = json.dumps({
            "img_b64": base64.b64encode(obs.image).decode("ascii"),
            "brief": " | ".join(parts),
            "last_action": str(obs.last_action),
            "w": info.get("width", 1600),
            "h": info.get("height", 1000),
            "turn": self.turn,
        }).encode("utf-8")
        req = urllib.request.Request("http://127.0.0.1:8899", data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            res = json.loads(resp.read())
        return Action(res["tool"], res["params"])
''')

GAMES_TO_EVAL = "roads,falling_down,pulse"  #@param {type:"string"}
MINUTES_PER_GAME = 0.5  #@param {type:"number"}
TAG = "fast_v8"

t0 = time.time()
cmd = [
    sys.executable, "-u", "tools/extra_games_score.py",
    "--agent", "/content/open_jam_agent.py",
    "--games", GAMES_TO_EVAL,
    "--minutes", str(MINUTES_PER_GAME),
    "--jobs", "1",
    "--tag", TAG,
]
out = subprocess.run(cmd, cwd="/content/open_jam_work", capture_output=True, text=True)
wall_s = time.time() - t0

meta = json.loads(Path("/content/open_jam_work/data/extra_games/games_extra.json").read_text())["games"]
rows = []
log_snippets = []
for g in [x.strip() for x in GAMES_TO_EVAL.split(",") if x.strip()]:
    p = Path(f"/content/open_jam_work/logs/extra_games/runs/{TAG}/{g}.json")
    raw = None
    turns_g = None
    refused_g = None
    if p.exists():
        d = json.loads(p.read_text())
        r = d.get("reading") or {}
        raw = r.get("best_value", r.get("value"))
        turns_g = d.get("turns") or d.get("steps")
        refused_g = d.get("refused")
        log_snippets.append(f"- `{g}`: keys={list(d.keys())[:8]} | reading={r}")
    sc = meta[g].get("scoring") or {}
    norm = None
    if raw is not None and sc and sc["reference"] > sc["idle"]:
        norm = min(1.0, max(0.0, (float(raw) - sc["idle"]) / (sc["reference"] - sc["idle"])))
    rows.append({"game": g, "genre": meta[g]["genre"], "raw": raw, "idle": sc.get("idle"), "ref": sc.get("reference"), "norm_score": norm})

df_res = pd.DataFrame(rows)
urllib.request.urlopen("http://127.0.0.1:8899/save_trace").read()
stats = json.loads(urllib.request.urlopen("http://127.0.0.1:8899/stats").read())

report_md = f'''# Colab Validation Report ({TAG})
- Timestamp: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}
- Model: {MODEL_ID} ({AGENT_MODE}) | Crop: {USE_CROP} ({MAX_IMG_W}x{MAX_IMG_H}) | MaxNewTokens: {MAX_NEW_TOKENS}
- Wall time: {wall_s:.1f}s | Mean Normalised Score: {df_res['norm_score'].mean():.4f}

## Inference Stats
- Calls: {stats['calls']} (JSON OK: {stats['json_ok']}, Fail: {stats['json_fail']}, LoopBreaks: {stats.get('loop_breaks', 0)})
- Median latency: {stats['median_ms']} ms | Max: {stats['max_ms']} ms
- Tool counts: `{json.dumps(stats['tools'])}`

## Game Scores
```text
{df_res.to_string(index=False)}
```

## Sample Raw Outputs
```json
{json.dumps(stats['samples'], ensure_ascii=False, indent=2)}
```

## Game Briefs & Control Modes
```json
{json.dumps(stats.get('briefs', []), ensure_ascii=False, indent=2)}
```

## Raw Run Log Snippets
{chr(10).join(log_snippets)}
'''

Path("/content/colab_latest_report.md").write_text(report_md, encoding="utf-8")
print(report_md)
"""),
    code_cell(r"""
#@title 7. (任意) 診断レポートを GitHub リポジトリへ直接 Push する
# Colab Secrets に GITHUB_TOKEN (repo権限) を登録している場合、docs/COLAB_LATEST_REPORT.md として Push できます。
import os, subprocess
from pathlib import Path

REPO_URL = "github.com/chiba244qq/generalist-gaming-agent-dashboard.git"
token = None
try:
    from google.colab import userdata
    token = userdata.get("GITHUB_TOKEN")
except Exception:
    pass

if not token:
    print("GITHUB_TOKEN not found in Colab Secrets. Copy the report printed in Cell 6 above.")
else:
    repo_dir = Path("/content/repo_push")
    subprocess.run(["rm", "-rf", str(repo_dir)], check=True)
    subprocess.run(["git", "clone", f"https://{token}@{REPO_URL}", str(repo_dir)], check=True)
    (repo_dir / "docs" / "COLAB_LATEST_REPORT.md").write_text(
        Path("/content/colab_latest_report.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "colab-runner@users.noreply.github.com"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "Colab Runner"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "add", "docs/COLAB_LATEST_REPORT.md"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-m", "chore: update Colab latest validation report"], check=False)
    subprocess.run(["git", "-C", str(repo_dir), "pull", "--rebase", "origin", "main"], check=False)
    res = subprocess.run(["git", "-C", str(repo_dir), "push", "origin", "main"], capture_output=True, text=True)
    if res.returncode != 0:
        print("Push failed:", res.stderr)
        print("Note: Copy the Cell 6 report text above instead.")
    else:
        print("Pushed docs/COLAB_LATEST_REPORT.md to GitHub! Dashboard Docs section will also show it.")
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
