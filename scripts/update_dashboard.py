#!/usr/bin/env python3
"""Fetch latest Kaggle status for Generalist Gaming Agent and output data/dashboard_data.json."""

import datetime
import json
from pathlib import Path

COMPETITION = "generalist-gaming-agent"
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_FILE = BASE_DIR / "data" / "dashboard_data.json"
TRACKED_KERNELS = [
    "tsuyoshichiba/gga-v07-0410-adaptive-digitfix",
    "tsuyoshichiba/gga-v06-faster-turns-64k",
    "tsuyoshichiba/gga-v05-turn-mode-stable",
    "tsuyoshichiba/gga-v04-0429-turn-mode",
    "tsuyoshichiba/gga-v03-tuned-coach-actor",
    "tsuyoshichiba/gga-v02-0388-baseline",
    "tsuyoshichiba/gga-v01-gemma-4-31b-starter-baseline",
]


def safe_float(val, default=None):
    try:
        if val is None or val == "":
            return default
        return float(val)
    except (ValueError, TypeError):
        return default


def main():
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    now_jst = now_utc.astimezone(datetime.timezone(datetime.timedelta(hours=9)))

    # 1. Fetch Submissions
    print("Fetching submissions...")
    submissions = []
    active_submission = None
    try:
        raw_subs = api.competition_submissions(COMPETITION)
    except Exception as e:
        print(f"Submission fetch warning: {e}")
        raw_subs = []

    for s in raw_subs:
        dt = s.date.replace(tzinfo=datetime.timezone.utc)
        dt_jst = dt.astimezone(datetime.timezone(datetime.timedelta(hours=9)))
        status_str = str(s.status).replace("SubmissionStatus.", "")

        sub_info = {
            "ref": s.ref,
            "date_utc": dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "date_jst": dt_jst.strftime("%Y-%m-%d %H:%M:%S JST"),
            "status": status_str,
            "score": safe_float(s.public_score, None),
            "description": s.description or "",
            "error": s.error_description or "",
        }
        submissions.append(sub_info)

        if status_str == "PENDING" and active_submission is None:
            elapsed_sec = (now_utc - dt).total_seconds()
            elapsed_hours = elapsed_sec / 3600.0
            est_total_hours = 6.5  # GGA 32-game eval typically takes ~6-7 hours
            progress_pct = min(98.0, max(5.0, (elapsed_hours / est_total_hours) * 100.0))
            est_done_jst = dt_jst + datetime.timedelta(hours=est_total_hours)

            active_submission = {
                "ref": s.ref,
                "description": s.description or "",
                "start_jst": dt_jst.strftime("%Y-%m-%d %H:%M:%S JST"),
                "elapsed_hours": round(elapsed_hours, 2),
                "progress_pct": round(progress_pct, 1),
                "est_completion_jst": est_done_jst.strftime("%Y-%m-%d %H:%M:%S JST"),
            }

    completed = [s for s in submissions if s["status"] == "COMPLETE" and s["score"] is not None]
    best_score = max([s["score"] for s in completed]) if completed else 0.0

    # 2. Fetch Leaderboard
    print("Fetching leaderboard...")
    leaderboard = []
    my_team_info = None
    try:
        raw_lb = api.competition_leaderboard_view(COMPETITION)
    except Exception as e:
        print(f"Leaderboard fetch warning: {e}")
        raw_lb = []

    for i, entry in enumerate(raw_lb, 1):
        team_name = getattr(entry, "team_name", getattr(entry, "teamName", ""))
        score_float = safe_float(getattr(entry, "score", 0.0), 0.0)
        is_my_team = "tsuyoshi chiba" in team_name.lower() or "chiba" in team_name.lower()
        lb_item = {
            "rank": i,
            "team_name": team_name,
            "score": score_float,
            "is_my_team": is_my_team,
        }
        leaderboard.append(lb_item)
        if is_my_team and my_team_info is None:
            my_team_info = lb_item

    if not my_team_info:
        my_team_info = {
            "rank": None,
            "team_name": "Tsuyoshi Chiba",
            "score": best_score,
            "is_my_team": True,
        }

    top_score = leaderboard[0]["score"] if leaderboard else 0.588

    # 3. Fetch Discussions (Top 15)
    print("Fetching forum topics...")
    topics = []
    try:
        t_resp = api.competition_list_topics(COMPETITION)
        t_list = getattr(t_resp, "topics", []) if not isinstance(t_resp, list) else t_resp
        for t in t_list[:15]:
            tid = getattr(t, "id", "")
            title = getattr(t, "title", "")
            votes = getattr(t, "votes", 0) or getattr(t, "vote_count", 0)
            comments = getattr(t, "comment_count", 0)
            author = getattr(t, "author_name", "") or ""
            url = getattr(t, "topic_url", "") or f"/competitions/{COMPETITION}/discussion/{tid}"
            topics.append({
                "id": tid,
                "title": title,
                "votes": votes or 0,
                "comments": comments or 0,
                "author": author,
                "url": f"https://www.kaggle.com{url}" if str(url).startswith("/") else url,
            })
    except Exception as e:
        print(f"Forum fetch warning: {e}")

    # 4. Track Kernel Runs
    print("Fetching tracked kernel statuses...")
    kernel_runs = []
    for k_ref in TRACKED_KERNELS:
        try:
            k_status = api.kernels_status(k_ref)
            status_val = getattr(k_status, "status", str(k_status))
            msg_val = getattr(k_status, "failure_message", "") or ""
            kernel_runs.append({
                "ref": k_ref,
                "status": str(status_val).replace("KernelWorkerStatus.", ""),
                "failure_message": msg_val,
                "url": f"https://www.kaggle.com/code/{k_ref}",
            })
        except Exception as e:
            kernel_runs.append({
                "ref": k_ref,
                "status": "UNKNOWN",
                "failure_message": str(e),
                "url": f"https://www.kaggle.com/code/{k_ref}",
            })

    # 5. Scan Markdown Docs
    docs_list = []
    docs_dir = BASE_DIR / "docs"
    if docs_dir.exists():
        for md_path in sorted(docs_dir.glob("*.md")):
            title = md_path.stem
            summary = ""
            try:
                lines = md_path.read_text(encoding="utf-8").splitlines()
                for line in lines:
                    s = line.strip()
                    if s.startswith("# "):
                        title = s[2:].strip()
                    elif s and not s.startswith("#") and not s.startswith(">") and not s.startswith("---") and not summary:
                        summary = s[:120]
                    if title != md_path.stem and summary:
                        break
            except Exception:
                pass
            docs_list.append({
                "filename": md_path.name,
                "path": f"docs/{md_path.name}",
                "title": title,
                "summary": summary,
            })

    # 6. Assemble Payload
    payload = {
        "competition": COMPETITION,
        "last_updated_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "last_updated_jst": now_jst.strftime("%Y-%m-%d %H:%M:%S JST"),
        "deadline_utc": "2027-03-01 23:59:00 UTC",
        "active_job": active_submission,
        "my_team": my_team_info,
        "best_score": best_score,
        "benchmarks": {
            "top_public_lb": top_score,
            "public_notebook_best": 0.429,
            "official_starter_gemma4": 0.093,
            "official_starter_drex": 0.058,
            "human_baseline": 1.0,
        },
        "submissions": submissions,
        "kernel_runs": kernel_runs,
        "docs": docs_list,
        "leaderboard_sample": leaderboard[:15],
        "discussions": topics,
        "pipeline": [
            {
                "version": "v07: 0.410 Adaptive Coach + Failure Notes + Digit-Key Fix",
                "kernel_ref": "tsuyoshichiba/gga-v07-0410-adaptive-digitfix",
                "status": kernel_runs[0]["status"] if len(kernel_runs) > 0 else "RUNNING",
                "expected_score": "Public 0.38〜0.42+ 狙い（Bronze 0.394 / Silver 0.407 圏内）",
                "objective": "alexchilton 0.410 (Adaptive Coach 1300/2000 + Failure Notes) + goodpjw OURS_DIGIT_KEYS (1-9キー修正) + SERVE_AT=13.5m",
                "next_step": "Save & Run All 完了後に Submit を実行",
            },
            {
                "version": "v06: v05 Base + Faster Turns (0.8s/3.0s) + 60k Convo + Re-plan 10s",
                "kernel_ref": "tsuyoshichiba/gga-v06-faster-turns-64k",
                "status": kernel_runs[1]["status"] if len(kernel_runs) > 1 else "COMPLETE",
                "expected_score": "Public 0.353 確定（Ref 59642638）",
                "objective": "v05 (0.360) に sonnguyen 0.403 の 4パッチ（CONVO_TRIM_AT=60000, KEEP_PAIRS=4, TURN_SETTLE_S=0.8/3.0）と PLAN_EVERY_S=10.0 を適用",
                "next_step": "完了（v07 で Adaptive Coach + Digit-Key Fix へ進化）",
            },
            {
                "version": "v05: v03 Stable Base + 0.415 Turn Mode v2",
                "kernel_ref": "tsuyoshichiba/gga-v05-turn-mode-stable",
                "status": kernel_runs[1]["status"] if len(kernel_runs) > 1 else "COMPLETE",
                "expected_score": "Public 0.360 確定（Ref 59581478 / 自己ベスト）",
                "objective": "v03 (0.349 安定完走基盤) に 0.415 の Turn Mode v2 + turn_hold ガードのみを移植",
                "next_step": "完了（v06 で Faster Turns & 60k 履歴保持へ進化）",
            },
            {
                "version": "v04: 0.429 Turn Mode v2 + Controller Trial/Lead (Tuned)",
                "kernel_ref": "tsuyoshichiba/gga-v04-0429-turn-mode",
                "status": kernel_runs[1]["status"] if len(kernel_runs) > 1 else "COMPLETE",
                "expected_score": "Server Disconnected / Timeout（Ref 59528306）",
                "objective": "0.429 Turn Mode v2 + ctl_trial()/s.lead()/ctl_motion_mask() + COACH_THINK=1280, SERVE_AT=12.5m",
                "next_step": "v05 へ安定版アプローチを切り替えて再検証",
            },
            {
                "version": "v03: Tuned Coach-Actor (COACH_THINK=1024, SERVE_AT=12.5m)",
                "kernel_ref": "tsuyoshichiba/gga-v03-tuned-coach-actor",
                "status": kernel_runs[1]["status"] if len(kernel_runs) > 1 else "COMPLETE",
                "expected_score": "Public 0.349 確定（Ref 59440003）",
                "objective": "v02 (0.317) からの改善：COACH_THINK 2000→1024, PLAN_MAX_TOKENS 1000→768, SERVE_AT_S 13.0m→12.5m",
                "next_step": "完了（v04 で Turn Mode v2 へ進化）",
            },
            {
                "version": "v02: Stateful Thinking Coach + Fast Actor (0.388 Stack)",
                "kernel_ref": "tsuyoshichiba/gga-v02-0388-baseline",
                "status": kernel_runs[2]["status"] if len(kernel_runs) > 2 else "COMPLETE",
                "expected_score": "Public 0.317 確定（Ref 59286950）",
                "objective": "公開最高 0.388 スタックの再現と、96GB VRAM 環境での 6.5分起動・非同期制御・ログの確認",
                "next_step": "完了",
            },
            {
                "version": "v01: Official Gemma 4 31B Starter Baseline",
                "kernel_ref": "tsuyoshichiba/gga-v01-gemma-4-31b-starter-baseline",
                "status": kernel_runs[3]["status"] if len(kernel_runs) > 3 else "COMPLETE",
                "expected_score": "Public 0.093 確定（Ref 59282521）",
                "objective": "RTX Pro 6000 (96GB) 環境での GGAInferenceServer 疎通・評価時間・ログ形式のベースライン確認",
                "next_step": "完了",
            },
        ],
        "key_insights": [
            {
                "title": "Thinking Coach + Fast Actor 非同期二層構成",
                "tag": "ARCHITECTURE",
                "desc": "公開上位（0.35〜0.388）は、低頻度で戦略を立案する Coach と高頻度で操作を返す Actor を分離し、sequence マクロを活用しています。",
            },
            {
                "title": "Run-to-run variance（再現性ブレ）と時間コスト",
                "tag": "RISK",
                "desc": "同一コードでもスコアが大きく変動する報告があり、1回の提出評価に約6〜7時間を要するため、4サンプルゲームでのローカルハーネス評価が不可欠です。",
            },
            {
                "title": "Private 16ゲームの未知環境リスク",
                "tag": "GENERALIZATION",
                "desc": "全32ゲームのうち Public 16 / Private 16 が完全に分離されているため、公開4ゲームへの過剰適合を避ける汎用プロンプト・適応設計が重要です。",
            },
        ],
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Dashboard data written to {OUTPUT_FILE} ({len(submissions)} submissions, {len(leaderboard)} lb entries)")


if __name__ == "__main__":
    main()
