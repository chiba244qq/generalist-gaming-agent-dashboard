# Colab Validation Report (fast_v2)
- Timestamp: 2026-12-04 12:11:49 UTC
- Model: Qwen/Qwen2.5-VL-7B-Instruct (qwen25_vl_7b_fast) | Crop: True (512x320) | MaxNewTokens: 72
- Wall time: 148.0s | Mean Normalised Score: 0.0000

## Inference Stats
- Calls: 84 (JSON OK: 84, Fail: 0)
- Median latency: 856.6 ms | Max: 1320.7 ms
- Tool counts: `{"click": 36, "press_key": 48}`

## Game Scores
```text
        game      genre  raw  idle   ref  norm_score
       roads     Racing    0   0.0 818.0         0.0
falling_down Platformer    0   0.0 102.0         0.0
       pulse     Action    0   0.0  16.0         0.0
```

## Sample Raw Outputs
```json
[
  {
    "turn": 4,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":500,\"y\":500}}"
  },
  {
    "turn": 5,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":500,\"y\":500}}"
  },
  {
    "turn": 6,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":80,\"y\":244}}"
  },
  {
    "turn": 7,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":500,\"y\":500}}"
  },
  {
    "turn": 8,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":500,\"y\":500}}"
  },
  {
    "turn": 9,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":120,\"y\":247}}"
  },
  {
    "turn": 10,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":500,\"y\":500}}"
  },
  {
    "turn": 11,
    "ok": true,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":500,\"y\":500}}"
  }
]
```

## Raw Run Log Snippets
- `roads`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 0, 'best_value': 0}
- `falling_down`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 0, 'best_value': 0}
- `pulse`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 0, 'best_value': 0}
