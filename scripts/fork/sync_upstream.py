#!/usr/bin/env python3
"""
一键同步上游 PCL-Community/PCL-CE 提交到当前 Fork 分支，并自动去中国大陆限制 + 全局审计。

安全保障：
  1. 强制将 upstream 的 push 地址锁定为 `no_push`，物理防止误推送到上游仓库。
  2. 拒绝在 origin 指向 PCL-Community/PCL-CE 时运行。
  3. 仅当冲突完全落在 6 个受管 Fork 补丁文件内时，才自动采用上游版本并重新幂等应用补丁；
     其它任何文件冲突或上游新增未知地区限制都会中止并明确报错。
  4. 默认仅在本地完成合并提交，不自动推送（传入 --push 才会推送到 origin）。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from apply_fork_patches import MANAGED_PATCH_FILES, REPO_ROOT, apply_all, audit_all

DEFAULT_UPSTREAM_URL = "https://github.com/PCL-Community/PCL-CE.git"
FORBIDDEN_ORIGIN_PATTERNS = (
    "pcl-community/pcl-ce",
    "pcl-community/pcl2-ce",
)
FORK_OWNED_FILES = (
    "README.md",
    "README-EN.md",
    "README-ZH_TW.md",
)


def run_git(
    args: list[str],
    *,
    check: bool = True,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
    )
    if check and result.returncode != 0:
        cmd = "git " + " ".join(args)
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"命令失败 ({result.returncode}): {cmd}\n{detail}")
    return result


def ensure_safe_remotes(upstream_url: str) -> str:
    origin_res = run_git(["remote", "get-url", "origin"], check=False)
    if origin_res.returncode != 0:
        raise RuntimeError("未找到 origin 远程仓库，请先确认 Fork 仓库配置。")
    origin_url = origin_res.stdout.strip()
    lower_origin = origin_url.lower()
    for forbidden in FORBIDDEN_ORIGIN_PATTERNS:
        if forbidden in lower_origin:
            raise RuntimeError(
                f"安全拦截：origin 指向了上游仓库 ({origin_url})，禁止在此仓库上执行同步！"
            )

    upstream_res = run_git(["remote", "get-url", "upstream"], check=False)
    if upstream_res.returncode != 0:
        print(f"[INFO] 添加只读上游远程 upstream -> {upstream_url}")
        run_git(["remote", "add", "upstream", upstream_url])
    run_git(["remote", "set-url", "--push", "upstream", "no_push"])
    return origin_url


def get_unmerged_files() -> list[str]:
    res = run_git(["diff", "--name-only", "--diff-filter=U"])
    return [line.strip().replace("\\", "/") for line in res.stdout.splitlines() if line.strip()]


def abort_merge_if_in_progress() -> None:
    merge_head = run_git(["rev-parse", "-q", "--verify", "MERGE_HEAD"], check=False)
    if merge_head.returncode == 0:
        run_git(["merge", "--abort"], check=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="同步上游 PCL-Community/PCL-CE 提交并保持中国大陆无限制"
    )
    parser.add_argument("--branch", default="dev", help="当前 Fork 目标分支（默认：dev）")
    parser.add_argument("--upstream-branch", default="dev", help="上游分支名（默认：dev）")
    parser.add_argument(
        "--upstream-url",
        default=DEFAULT_UPSTREAM_URL,
        help=f"上游仓库 URL（默认：{DEFAULT_UPSTREAM_URL}）",
    )
    parser.add_argument(
        "--abort-on-conflict",
        action="store_true",
        help="遇到非受管文件冲突或审计失败时自动执行 git merge --abort（适合 CI）",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="同步并审计通过后推送到 origin（绝不推送到 upstream）",
    )
    args = parser.parse_args(argv)

    try:
        origin_url = ensure_safe_remotes(args.upstream_url)

        status = run_git(["status", "--porcelain"]).stdout.strip()
        if status:
            print("[ERROR] 工作区存在未提交改动，请先提交或暂存后再同步：", file=sys.stderr)
            print(status, file=sys.stderr)
            return 1

        current_branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
        if current_branch != args.branch:
            print(
                f"[ERROR] 当前分支为 `{current_branch}`，预期为 `{args.branch}`。"
                f"请先切换分支或传入 --branch {current_branch}。",
                file=sys.stderr,
            )
            return 1

        print(f"[INFO] 正在拉取上游 upstream/{args.upstream_branch} ...")
        run_git(["fetch", "upstream", args.upstream_branch])

        upstream_ref = f"upstream/{args.upstream_branch}"
        ahead_count = int(run_git(["rev-list", "--count", f"HEAD..{upstream_ref}"]).stdout.strip())
        if ahead_count == 0:
            print(f"[OK] 当前分支 `{args.branch}` 已包含 {upstream_ref} 的全部提交。")
            return audit_all(REPO_ROOT)

        upstream_sha = run_git(["rev-parse", "--short", upstream_ref]).stdout.strip()
        print(f"[INFO] 发现上游 {ahead_count} 个新提交（最新：{upstream_sha}），开始合并...")

        managed_set = {p.as_posix() for p in MANAGED_PATCH_FILES}
        fork_owned_set = set(FORK_OWNED_FILES)
        auto_resolvable_set = managed_set | fork_owned_set

        merge_res = run_git(["merge", "--no-commit", "--no-ff", upstream_ref], check=False)
        if merge_res.returncode != 0:
            unmerged = get_unmerged_files()
            unexpected = [f for f in unmerged if f not in auto_resolvable_set]
            if unexpected:
                print(
                    "[ERROR] 以下非受管文件存在合并冲突，需要人工处理：",
                    file=sys.stderr,
                )
                for path in unexpected:
                    print(f"  - {path}", file=sys.stderr)
                if args.abort_on_conflict:
                    abort_merge_if_in_progress()
                    print("[INFO] 已执行 git merge --abort 恢复工作区。", file=sys.stderr)
                return 1

            fork_owned_conflicts = [f for f in unmerged if f in fork_owned_set]
            if fork_owned_conflicts:
                print(
                    f"[INFO] 保留本 Fork 自有文件（{', '.join(fork_owned_conflicts)}）..."
                )
                checkout_ours = run_git(["checkout", "--ours", "--", *fork_owned_conflicts], check=False)
                if checkout_ours.returncode != 0:
                    print(
                        "[ERROR] 保留 Fork 自有文件失败：\n"
                        + (checkout_ours.stderr or checkout_ours.stdout),
                        file=sys.stderr,
                    )
                    if args.abort_on_conflict:
                        abort_merge_if_in_progress()
                    return 1
                run_git(["add", "--", *fork_owned_conflicts])

            managed_conflicts = [f for f in unmerged if f in managed_set]
            if managed_conflicts:
                print(
                    f"[INFO] 仅受管补丁文件存在冲突（{', '.join(managed_conflicts)}），"
                    "采用上游最新版本后自动重应用 Fork 补丁..."
                )
                checkout_res = run_git(["checkout", "--theirs", "--", *managed_conflicts], check=False)
                if checkout_res.returncode != 0:
                    print(
                        "[ERROR] 自动取上游版本失败（可能上游删除或重命名了受管文件）：\n"
                        + (checkout_res.stderr or checkout_res.stdout),
                        file=sys.stderr,
                    )
                    if args.abort_on_conflict:
                        abort_merge_if_in_progress()
                    return 1

        if apply_all(REPO_ROOT) != 0:
            if args.abort_on_conflict:
                abort_merge_if_in_progress()
            return 1

        if audit_all(REPO_ROOT) != 0:
            print(
                "[ERROR] 合并后的全局无限制审计未通过！上游可能引入了新的区域限制机制。",
                file=sys.stderr,
            )
            if args.abort_on_conflict:
                abort_merge_if_in_progress()
            return 1

        existing_managed = [p.as_posix() for p in MANAGED_PATCH_FILES if (REPO_ROOT / p).exists()]
        if existing_managed:
            run_git(["add", "--", *existing_managed])

        commit_subject = (
            f"chore(fork): sync {upstream_ref} ({upstream_sha}) and keep Mainland China unrestricted"
        )
        commit_body = (
            f"Synced {ahead_count} commit(s) from {upstream_ref} ({upstream_sha}).\n"
            "Verified with scripts/fork/apply_fork_patches.py --apply --check."
        )
        run_git(["commit", "-m", commit_subject, "-m", commit_body])
        print(f"[OK] 已完成本地合并提交：{commit_subject}")

        if args.push:
            ensure_safe_remotes(args.upstream_url)
            print(f"[INFO] 正在推送 `{args.branch}` 到 origin ({origin_url}) ...")
            run_git(["push", "origin", args.branch], capture=False)
            print("[OK] 推送完成。")
        else:
            print(f"[TIP] 尚未推送到远程。确认无误后可执行：git push origin {args.branch}")

        return 0
    except Exception as ex:
        print(f"[ERROR] {ex}", file=sys.stderr)
        if args.abort_on_conflict:
            abort_merge_if_in_progress()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
