"""Git 自動提交與推播至 GitHub 模組。"""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def publish_to_github(repo_root: Path, report_date: str, branch: str = "main") -> bool:
    """將 docs/ 日報更新提交並推播到 GitHub origin。"""
    if not (repo_root / ".git").exists():
        logger.warning("目前資料夾尚未初始化為 Git 倉庫，跳過 GitHub 推播。請先依 README 綁定 GitHub Remote。")
        return False

    remote_check = _run_git(["remote", "get-url", "origin"], repo_root)
    if remote_check.returncode != 0:
        logger.warning("尚未設定 Git remote 'origin'，跳過 GitHub 推播。")
        return False

    add_res = _run_git(["add", "docs"], repo_root)
    if add_res.returncode != 0:
        logger.error("git add 失敗: %s", add_res.stderr.strip())
        return False

    diff_res = _run_git(["diff", "--cached", "--quiet"], repo_root)
    if diff_res.returncode == 0:
        logger.info("docs/ 沒有新的變更需要提交，跳過推播。")
        return True

    commit_msg = f"chore(daily): AI 新聞與 GitHub 日報 {report_date}"
    commit_res = _run_git(["commit", "-m", commit_msg], repo_root)
    if commit_res.returncode != 0:
        logger.error("git commit 失敗: %s", commit_res.stderr.strip())
        return False

    push_res = _run_git(["push", "origin", branch], repo_root)
    if push_res.returncode != 0:
        logger.error("git push 失敗: %s", push_res.stderr.strip())
        return False

    logger.info("已成功推播日報至 GitHub (%s 分支)", branch)
    return True
