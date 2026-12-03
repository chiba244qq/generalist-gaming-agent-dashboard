#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Updating GGA Kaggle metrics..."
python3 scripts/update_dashboard.py

if [ -d ".git" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Committing and pushing to GitHub..."
    git add data/dashboard_data.json index.html README.md docs/ scripts/ .github/ update_and_deploy.sh .gitignore .nojekyll
    git commit -m "Auto-update GGA dashboard: $(date '+%Y-%m-%d %H:%M:%S JST')" || echo "No changes to commit"
    git push origin main || echo "Git push skipped or failed (check remote/auth)"
else
    echo "Git repository not initialized yet."
fi
