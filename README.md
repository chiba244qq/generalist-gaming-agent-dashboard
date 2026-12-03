# Generalist Gaming Agent (GGA) — Competition Dashboard

Kaggle コンペティション [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent) の提出状況・リーダーボード・実験パイプラインを管理するライブダッシュボードです。

## 構成
- `index.html`: GitHub Pages 用ライブダッシュボード（Tailwind CSS + Chart.js + Lucide Icons）
- `scripts/update_dashboard.py`: Kaggle API から最新の提出履歴・リーダーボード・ディスカッション・カーネル状態を取得し `data/dashboard_data.json` を生成
- `.github/workflows/update.yml`: 毎時0分にデータを自動更新する GitHub Actions ワークフロー
- `notebooks/`: 提出用 Kaggle Notebook 管理ディレクトリ
- `docs/GGA_STRATEGY_AND_GUIDE.md`: コンペ解説・Discussion/Code調査・攻略戦略ドキュメント
- `docs/V02_0388_STACK_EXPLAINED.md`: 候補A（`0.388` Stateful Thinking Coach + Fast Actor）の仕組みと解説

## GitHub Actions 自動更新の設定
GitHub リポジトリの `Settings > Secrets and variables > Actions` に以下を登録すると、毎時自動更新が有効になります：
- `KAGGLE_USERNAME`
- `KAGGLE_KEY`
