# Colab Validation Report (fast_v5)
- Timestamp: 2026-12-05 09:51:30 UTC
- Model: Qwen/Qwen2.5-VL-7B-Instruct (qwen25_vl_7b_fast) | Crop: True (512x320) | MaxNewTokens: 72
- Wall time: 155.0s | Mean Normalised Score: 0.2292

## Inference Stats
- Calls: 42 (JSON OK: 41, Fail: 1, LoopBreaks: 0)
- Median latency: 2098.6 ms | Max: 6018.8 ms
- Tool counts: `{"click": 28, "press_key": 6, "sequence": 7, "skip": 1}`

## Game Scores
```text
        game      genre  raw  idle   ref  norm_score
       roads     Racing    0   0.0 818.0      0.0000
falling_down Platformer    0   0.0 102.0      0.0000
       pulse     Action   11   0.0  16.0      0.6875
```

## Sample Raw Outputs
```json
[
  {
    "turn": 4,
    "ok": true,
    "diff": 7.8,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":200}}"
  },
  {
    "turn": 5,
    "ok": true,
    "diff": 4.1,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":200}}"
  },
  {
    "turn": 6,
    "ok": true,
    "diff": 13.6,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":250}}"
  },
  {
    "turn": 7,
    "ok": true,
    "diff": 10.6,
    "tool": "sequence",
    "raw": "{\"tool\":\"sequence\",\"params\":{\"steps\":[{\"keys\":[\"ArrowUp\"],\"duration_ms\":200},{\"keys\":[\"ArrowDown\"],\"duration_ms\":250}],\"total_duration_ms\":450}}"
  },
  {
    "turn": 8,
    "ok": true,
    "diff": 27.0,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":200}}"
  },
  {
    "turn": 9,
    "ok": true,
    "diff": 15.7,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":100,\"y\":200}}"
  },
  {
    "turn": 10,
    "ok": true,
    "diff": 21.5,
    "tool": "click",
    "raw": "{\"tool\":\"click\",\"params\":{\"x\":400,\"y\":250}}"
  },
  {
    "turn": 11,
    "ok": true,
    "diff": 42.5,
    "tool": "sequence",
    "raw": "{\"tool\":\"sequence\",\"params\":{\"steps\":[{\"keys\":[\"ArrowUp\"],\"duration_ms\":200},{\"keys\":[\"ArrowUp\"],\"duration_ms\":200},{\"keys\":[\"ArrowUp\"],\"duration_ms\":200},{\"key"
  }
]
```

## Raw Run Log Snippets
- `roads`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 0, 'best_value': 0}
- `falling_down`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 0, 'best_value': 0}
- `pulse`: keys=['game', 'agent', 'steps', 'status', 'action_errors', 'action_error_count', 'frames_seen', 'score'] | reading={'state': 'playing', 'value': 11, 'best_value': 11}
