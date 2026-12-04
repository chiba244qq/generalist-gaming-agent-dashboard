# Colab Validation Report (fast_v4)
- Timestamp: 2026-12-04 12:19:13 UTC
- Model: Qwen/Qwen2.5-VL-7B-Instruct (qwen25_vl_7b_fast) | Crop: True (512x320) | MaxNewTokens: 72
- Wall time: 149.0s | Mean Normalised Score: 0.0208

## Inference Stats
- Calls: 65 (JSON OK: 62, Fail: 3, LoopBreaks: 0)
- Median latency: 1304.2 ms | Max: 3657.7 ms
- Tool counts: `{"click": 54, "press_key": 7, "skip": 3, "sequence": 1}`

## Game Scores
```text
        game      genre  raw  idle   ref  norm_score
       roads     Racing    0   0.0 818.0      0.0000
falling_down Platformer    0   0.0 102.0      0.0000
       pulse     Action    1   0.0  16.0      0.0625
```

## Sample Raw Outputs
```json
[
  {
    "turn": 4,
    "ok": true,
    "diff": 7.8,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":140,\"y\":240}}"
  },
  {
    "turn": 5,
    "ok": true,
    "diff": 7.6,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":240}}"
  },
  {
    "turn": 6,
    "ok": true,
    "diff": 14.6,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":240}}"
  },
  {
    "turn": 7,
    "ok": true,
    "diff": 15.9,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":250}}"
  },
  {
    "turn": 8,
    "ok": true,
    "diff": 11.2,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":300,\"y\":240}}"
  },
  {
    "turn": 9,
    "ok": true,
    "diff": 11.0,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":300,\"y\":240}}"
  },
  {
    "turn": 10,
    "ok": true,
    "diff": 19.6,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":300,\"y\":240}}"
  },
  {
    "turn": 11,
    "ok": true,
    "diff": 20.3,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":140,\"y\":240}}"
  }
]
```

## Raw Run Log Snippets
- `roads`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 0, 'best_value': 0}
- `falling_down`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 0, 'best_value': 0}
- `pulse`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 1, 'best_value': 1}
