#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/setup_adapter.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.3.0 の他開発ツール向け薄い入口ファイル生成および必須・推奨環境診断ツール。
    Codex / Claude Code / Grok Build (Cursor互換) / GitHub Copilot 向けに、正本
    （.agents/AGENTS.md および .agents/skills/）を参照するのみの薄い入口ファイルを
    既存ファイル上書き保護付きで生成し、必須環境（Python 3.8+ / Git / .gitignore）と
    推奨環境（janome / GEMINI_API_KEY［生値非表示］）を区分診断する。
対応機能ID（トレーサビリティ）：
    UNIT-009 (REQ-007 / TC-026, TC-027) / v7.3.2: UNIT-003 (REQ-003) / v7.3.4: UNIT-006 (REQ-005) / v7.3.6: UNIT-017 (REQ-016)

終了コード：
    0 = 正常（generate の既存ファイル保護スキップ、check の推奨項目未導入警告を含む）
    1 = check 時の必須項目欠落（Python 3.8未満・Git不在・.gitignore欠落または必須項目不足）
    2 = 不正引数（不正な command / --client）または存在しない --root 指定、IOエラー
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, TextIO, Tuple


# ---------------------------------------------------------------------------
# 定数定義（SW205 UNIT-009 / 表5-9 準拠）
# ---------------------------------------------------------------------------

# 許可されるサブコマンド一覧
VALID_COMMANDS: Tuple[str, ...] = ("generate", "check")

# 許可される --client 指定値一覧
VALID_CLIENTS: Tuple[str, ...] = ("auto", "codex", "claude", "grok", "copilot", "all")

# 実体を生成する具体クライアント4種（決定論的順序）
CONCRETE_CLIENTS: Tuple[str, ...] = ("codex", "claude", "grok", "copilot")

# クライアント名と生成先相対パスの1対1固定マッピング（SW205 表5-9）
CLIENT_OUTPUT_PATHS: Dict[str, str] = {
    "codex": "AGENTS.md",
    "claude": "CLAUDE.md",
    "grok": ".cursor/rules/dada.mdc",
    "copilot": ".github/copilot-instructions.md",
}

# --client auto 判定時に参照するリポジトリ内パスヒント
CLIENT_PATH_HINTS: Dict[str, Tuple[str, ...]] = {
    "codex": ("AGENTS.md", ".codex"),
    "claude": ("CLAUDE.md", ".claude"),
    "grok": (".cursor", ".cursor/rules/dada.mdc", ".grok"),
    "copilot": (".github/copilot-instructions.md",),
}

# --client auto 判定時に参照する環境変数ヒント
CLIENT_ENV_HINTS: Dict[str, Tuple[str, ...]] = {
    "codex": ("CODEX_CI", "CODEX_SANDBOX", "CODEX_HOME", "OPENAI_CODEX"),
    "claude": ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CONFIG_DIR"),
    "grok": ("GROK_CLI", "GROK_BUILD", "CURSOR_TRACE_ID", "CURSOR_AGENT"),
    "copilot": ("GITHUB_COPILOT", "COPILOT_AGENT", "GH_COPILOT"),
}

# check 時に .gitignore 内で必須となる除外項目4件（REQ-007 / UNIT-009）
REQUIRED_GITIGNORE_ENTRIES: Tuple[str, ...] = (
    "docs/process/.verify_cache.json",
    "docs/process/check_report.md",
    "docs/process/agent_def_check_report.md",
    "docs/process/.style_snapshots/",
)

# v7.3.6 推奨の .gitignore 除外項目2件（既定 [WARN] / --strict-gitignore で exit 1 / UNIT-017）
RECOMMENDED_V736_GITIGNORE_ENTRIES: Tuple[str, ...] = (
    "docs/process/phase4_evidence.json",
    "docs/process/change_packet.md",
)

# GEMINI_API_KEY 診断ステータス固定ラベル（APIキー生値露出禁止のポカヨケ）
STATUS_CONFIGURED_ENV = "configured (env)"
STATUS_CONFIGURED_ENV_LOCAL = "configured (.env.local)"
STATUS_CONFIGURED_DOTENV = "configured (.env)"
STATUS_NOT_CONFIGURED = "not configured"


# ---------------------------------------------------------------------------
# 出力・文字列正規化ヘルパ
# ---------------------------------------------------------------------------

def safe_print(text: str, stream: Optional[TextIO] = None) -> None:
    """
    関数名：safe_print
    戻り値：None
    引数：text (str) - 出力文字列, stream (Optional[TextIO]) - 出力先ストリーム（既定 stdout）
    関数の概要：Windows cp932 等の非UTF-8端末でも UnicodeEncodeError を起こさず安全に出力する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007)
    """
    target = sys.stdout if stream is None else stream
    try:
        print(text, file=target)
    except UnicodeEncodeError:
        enc = getattr(target, "encoding", None) or "cp932"
        sanitized = text.encode(enc, errors="replace").decode(enc, errors="replace")
        print(sanitized, file=target)


def _strip_matching_quotes(value: str) -> str:
    """
    関数名：_strip_matching_quotes
    戻り値：str - 前後の対になる引用符を除去した文字列
    引数：value (str) - 対象文字列
    関数の概要：環境変数や .env 値の外側の単一・二重引用符を除去する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007)
    """
    trimmed = value.strip()
    if len(trimmed) >= 2 and (
        (trimmed[0] == '"' and trimmed[-1] == '"')
        or (trimmed[0] == "'" and trimmed[-1] == "'")
    ):
        return trimmed[1:-1].strip()
    return trimmed


def _has_dotenv_key(dotenv_path: Path, key_name: str) -> bool:
    """
    関数名：_has_dotenv_key
    戻り値：bool - 非空値が設定されていれば True
    引数：dotenv_path (Path) - .env系ファイルパス, key_name (str) - 検索するキー名
    関数の概要：.env系ファイルに指定キーが非空で設定されているか判定する（生値は返却しない）。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
    """
    if not dotenv_path.is_file():
        return False
    try:
        content = dotenv_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False

    # 各行を走査し、コメント行を除外して KEY=VALUE 形式を判定する（生値は返さない）
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() != key_name:
            continue
        if _strip_matching_quotes(v):
            return True
    return False


# ---------------------------------------------------------------------------
# 薄い入口ファイル生成（generate）
# ---------------------------------------------------------------------------

def render_entry_content(client: str) -> str:
    """
    関数名：render_entry_content
    戻り値：str - 対象クライアント向けの薄い入口ファイル本文（スキル本文非複製）
    引数：client (str) - クライアント識別子（codex / claude / grok / copilot）
    関数の概要：
        正本（.agents/AGENTS.md と .agents/skills/）への参照および環境別モデル配分・
        並列抑止ルール数行のみを含む薄い入口テキストを生成する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
    """
    if client not in CLIENT_OUTPUT_PATHS:
        raise ValueError(f"Unsupported client: {client}")

    # 1. Grok Build (Cursor互換 .cursor/rules/dada.mdc) 向け入口
    if client == "grok":
        return (
            "---\n"
            "description: DADA Process thin entry pointer referencing .agents/AGENTS.md and .agents/skills/\n"
            "alwaysApply: true\n"
            "---\n\n"
            "<!-- Generated by tools/setup_adapter.py (UNIT-009). Thin pointer only; do not duplicate skill bodies. -->\n"
            "# DADA Process Entry (Grok Build / Cursor Compatible)\n\n"
            "- Canonical rules: `.agents/AGENTS.md`\n"
            "- On-demand skills: `.agents/skills/` (load only the active phase skill as needed)\n"
            "- Setup & upgrade guides: `docs/guidelines/multi_tool_setup_guide.md`, `docs/guidelines/upgrade_guide.md`\n"
            "- Model allocation (`docs/guidelines/model_allocation_guide.md`, Pattern B/C): "
            "avoid unrestricted parallel subagents or `/swarm`; use `python tools/dada_impact.py extract` "
            "for minimal context loading, keep ASDoQ 6-characteristic review single-context (non-parallel), "
            "and verify with `python tools/dada_verify.py`.\n"
        )

    # 2. Claude Code (CLAUDE.md) 向け入口
    if client == "claude":
        return (
            "<!-- Generated by tools/setup_adapter.py (UNIT-009). Thin pointer only; do not duplicate skill bodies. -->\n"
            "# DADA Process Entry (Claude Code)\n\n"
            "- Canonical rules: `.agents/AGENTS.md`\n"
            "- On-demand skills: `.agents/skills/` (load only the active phase skill as needed)\n"
            "- Setup & upgrade guides: `docs/guidelines/multi_tool_setup_guide.md`, `docs/guidelines/upgrade_guide.md`\n"
            "- Model allocation (`docs/guidelines/model_allocation_guide.md`, Pattern A): "
            "delegate well-specified Phase 4 routine UNIT tasks and exploration to a light/fast subagent, "
            "escalate to a higher reasoning tier after 2 consecutive failures on the same test, "
            "keep ASDoQ 6-characteristic review single-context (no parallel swarm), "
            "and verify with `python tools/dada_verify.py`.\n"
        )

    # 3. Codex (AGENTS.md) 向け入口
    if client == "codex":
        return (
            "<!-- Generated by tools/setup_adapter.py (UNIT-009). Thin pointer only; do not duplicate skill bodies. -->\n"
            "# DADA Process Entry (Codex)\n\n"
            "- Canonical rules: `.agents/AGENTS.md`\n"
            "- On-demand skills: `.agents/skills/` (load only the active phase skill as needed)\n"
            "- Setup & upgrade guides: `docs/guidelines/multi_tool_setup_guide.md`, `docs/guidelines/upgrade_guide.md`\n"
            "- Model allocation (`docs/guidelines/model_allocation_guide.md`, Pattern B): "
            "dynamic per-subagent model switching is unsupported, so avoid unrestricted parallel subagents or `/swarm`; "
            "switch model/reasoning strength manually at `context-reset` boundaries, load slices via "
            "`python tools/dada_impact.py extract`, keep ASDoQ 6-characteristic review single-context, "
            "and verify with `python tools/dada_verify.py`.\n"
        )

    # 4. GitHub Copilot (.github/copilot-instructions.md) 向け入口
    return (
        "<!-- Generated by tools/setup_adapter.py (UNIT-009). Thin pointer only; do not duplicate skill bodies. -->\n"
        "# DADA Process Entry (GitHub Copilot)\n\n"
        "- Canonical rules: `.agents/AGENTS.md`\n"
        "- On-demand skills: `.agents/skills/` (load only the active phase skill as needed)\n"
        "- Setup & upgrade guides: `docs/guidelines/multi_tool_setup_guide.md`, `docs/guidelines/upgrade_guide.md`\n"
        "- Model allocation (`docs/guidelines/model_allocation_guide.md`, Pattern B/C): "
        "avoid unrestricted parallel subagent spawning; use `context-reset` boundaries and "
        "`python tools/dada_impact.py extract` to keep context compact, "
        "keep ASDoQ 6-characteristic review single-context (non-parallel), "
        "and verify with `python tools/dada_verify.py`.\n"
    )


def detect_clients(root: Path, env: Optional[Mapping[str, str]] = None) -> Tuple[List[str], bool]:
    """
    関数名：detect_clients
    戻り値：(対象クライアント一覧, ヒント未検出による既定全選択フラグ)
    引数：root (Path) - リポジトリルート, env (Optional[Mapping[str, str]]) - 環境変数マップ
    関数の概要：
        既存ディレクトリ/入口ファイルおよび環境変数ヒントから対象クライアントを検出する。
        ヒントが1つも検出されない場合は、決定論的に全4クライアントへフォールバックする。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
    """
    env_map = os.environ if env is None else env
    detected: List[str] = []

    # 各クライアントの既存パスヒントと環境変数ヒントを決定論的順序で確認
    for client in CONCRETE_CLIENTS:
        path_matched = any((root / rel).exists() for rel in CLIENT_PATH_HINTS[client])
        env_matched = any(bool(str(env_map.get(var, "")).strip()) for var in CLIENT_ENV_HINTS[client])
        if path_matched or env_matched:
            detected.append(client)

    if detected:
        return detected, False
    return list(CONCRETE_CLIENTS), True


def resolve_target_clients(
    root: Path,
    client: str,
    env: Optional[Mapping[str, str]] = None,
) -> Tuple[List[str], bool]:
    """
    関数名：resolve_target_clients
    戻り値：(対象クライアント一覧, auto未検出フォールバックフラグ)
    引数：root (Path) - ルートパス, client (str) - CLI指定値, env (Optional[Mapping[str, str]]) - 環境変数
    関数の概要：--client 指定値（auto/all/個別）から生成対象クライアント一覧を確定する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007)
    """
    if client == "all":
        return list(CONCRETE_CLIENTS), False
    if client == "auto":
        return detect_clients(root, env=env)
    if client in CLIENT_OUTPUT_PATHS:
        return [client], False
    raise ValueError(f"Invalid --client value: {client}")


def _summarize_diff(existing: str, proposed: str, rel_path: str) -> Tuple[bool, int, int]:
    """
    関数名：_summarize_diff
    戻り値：(差分有無, 追加行数, 削除行数)
    引数：existing (str) - 既存内容, proposed (str) - 生成予定内容, rel_path (str) - 相対パス
    関数の概要：既存ファイルと生成予定内容の差分行数を集計する（上書き保護時の警告用）。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-027)
    """
    if existing == proposed:
        return False, 0, 0
    diff_lines = list(
        difflib.unified_diff(
            existing.splitlines(),
            proposed.splitlines(),
            fromfile=f"existing/{rel_path}",
            tofile=f"generated/{rel_path}",
            lineterm="",
        )
    )
    added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
    return True, added, removed


def generate_entries(
    root: Path,
    client: str = "auto",
    force: bool = False,
    env: Optional[Mapping[str, str]] = None,
    dry_run: bool = False,
    existing_only: bool = False,
) -> Dict[str, Any]:
    """
    関数名：generate_entries
    戻り値：Dict[str, Any] - 実行結果辞書（exit_code, auto_fallback, entries, dry_run, existing_only）
    引数：
        root (Path) - リポジトリルート
        client (str) - 対象クライアント（auto/codex/claude/grok/copilot/all）
        force (bool) - 既存ファイルの上書き許可フラグ
        env (Optional[Mapping[str, str]]) - 環境変数マップ（テスト用DI）
        dry_run (bool) - 実ファイルを変更せず予定操作のみ返すフラグ
        existing_only (bool) - 既存入口ファイルが存在するクライアントのみ対象にするフラグ
    関数の概要：
        指定クライアント向けの薄い入口ファイルを生成する。既存ファイルが存在し --force が
        未指定の場合は無断上書きせず、差分警告付きでスキップ記録を返す（終了コード 0）。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026, TC-027) / v7.3.4: UNIT-006 (REQ-005)
    """
    targets, auto_fallback = resolve_target_clients(root, client, env=env)
    results: List[Dict[str, Any]] = []

    for target_client in targets:
        rel_path = CLIENT_OUTPUT_PATHS[target_client]
        dest_path = root / rel_path
        if existing_only and not dest_path.exists():
            continue
        proposed = render_entry_content(target_client)

        # 既存ファイルがある場合は --force の有無で保護スキップまたは上書きを分岐する
        if dest_path.exists():
            existing = dest_path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
            if not force:
                has_diff, added, removed = _summarize_diff(existing, proposed, rel_path)
                results.append(
                    {
                        "client": target_client,
                        "path": rel_path,
                        "action": "skipped",
                        "has_diff": has_diff,
                        "added_lines": added,
                        "removed_lines": removed,
                    }
                )
                continue

            if not dry_run:
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                dest_path.write_text(proposed, encoding="utf-8", newline="\n")
            results.append(
                {
                    "client": target_client,
                    "path": rel_path,
                    "action": "would_overwrite" if dry_run else "overwritten",
                    "has_diff": False,
                    "added_lines": 0,
                    "removed_lines": 0,
                }
            )
            continue

        # 新規作成
        if not dry_run:
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            dest_path.write_text(proposed, encoding="utf-8", newline="\n")
        results.append(
            {
                "client": target_client,
                "path": rel_path,
                "action": "would_create" if dry_run else "created",
                "has_diff": False,
                "added_lines": 0,
                "removed_lines": 0,
            }
        )

    return {
        "exit_code": 0,
        "requested_client": client,
        "auto_fallback": auto_fallback,
        "dry_run": dry_run,
        "existing_only": existing_only,
        "entries": results,
    }


def format_generate_output(result: Dict[str, Any], summary: bool = False) -> str:
    """
    関数名：format_generate_output
    戻り値：str - 標準出力向けの整形テキスト
    引数：result (Dict[str, Any]) - generate_entries の返却値, summary (bool) - 1行要約フラグ
    関数の概要：薄い入口ファイルの生成/保護スキップ結果を一覧または1行サマリへ整形する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, 表5-9)
    """
    entries = result["entries"]
    created = sum(1 for item in entries if item["action"] == "created")
    overwritten = sum(1 for item in entries if item["action"] == "overwritten")
    skipped = sum(1 for item in entries if item["action"] == "skipped")
    would_create = sum(1 for item in entries if item["action"] == "would_create")
    would_overwrite = sum(1 for item in entries if item["action"] == "would_overwrite")
    clients_csv = ",".join(item["client"] for item in entries)

    if summary:
        if result.get("dry_run"):
            return (
                f"SETUP-GENERATE | status=OK | mode=dry-run | would_create={would_create} "
                f"| would_overwrite={would_overwrite} | skipped={skipped} | clients={clients_csv}"
            )
        return (
            f"SETUP-GENERATE | status=OK | created={created} | overwritten={overwritten} "
            f"| skipped={skipped} | clients={clients_csv}"
        )

    lines: List[str] = ["[DADA setup_adapter generate]"]
    if result.get("auto_fallback"):
        lines.append(
            "[INFO] --client auto で固有ヒントが未検出のため、既定の全4クライアントを対象にしました。"
        )
    for item in entries:
        action = item["action"]
        rel_path = item["path"]
        client = item["client"]
        if action == "created":
            lines.append(f"[CREATED] {client} -> {rel_path}")
        elif action == "would_create":
            lines.append(f"[DRY-RUN CREATE] {client} -> {rel_path}")
        elif action == "overwritten":
            lines.append(f"[OVERWRITTEN] {client} -> {rel_path} (--force)")
        elif action == "would_overwrite":
            lines.append(f"[DRY-RUN OVERWRITE] {client} -> {rel_path} (--force)")
        else:
            if item["has_diff"]:
                lines.append(
                    f"[SKIP][WARN] {client} -> {rel_path} "
                    f"(既存ファイルを保護: 差分あり +{item['added_lines']}/-{item['removed_lines']}行。"
                    "差分確認後に上書きする場合は --force を指定してください)"
                )
            else:
                lines.append(
                    f"[SKIP] {client} -> {rel_path} (既存ファイルを保護: 同一内容 / --force 未指定)"
                )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 環境診断（check）
# ---------------------------------------------------------------------------

def _default_git_runner() -> Tuple[bool, str]:
    """
    関数名：_default_git_runner
    戻り値：(利用可否, バージョン文字列または失敗理由)
    引数：なし
    関数の概要：git --version を実行して Git の利用可否を判定する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007)
    """
    try:
        proc = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        return False, f"git unavailable ({type(exc).__name__})"

    if proc.returncode == 0:
        detail = (proc.stdout or "").strip() or "git available"
        return True, detail
    err_detail = (proc.stderr or proc.stdout or "").strip()
    return False, f"git failed (rc={proc.returncode}): {err_detail}".strip()


def _default_janome_checker() -> Tuple[bool, str]:
    """
    関数名：_default_janome_checker
    戻り値：(導入済みか, 状態説明文字列)
    引数：なし
    関数の概要：任意依存パッケージ janome がインポート可能かを軽量検査する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007)
    """
    try:
        spec = importlib.util.find_spec("janome")
    except (ImportError, ValueError):
        spec = None
    if spec is not None:
        return True, "installed"
    return False, "not installed (任意: 日本語形態素詳細解析用)"


def detect_gemini_api_key_status(
    root: Path,
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """
    関数名：detect_gemini_api_key_status
    戻り値：str - configured (env) / configured (.env.local) / configured (.env) / not configured
    引数：root (Path) - リポジトリルート, env (Optional[Mapping[str, str]]) - 環境変数マップ
    関数の概要：
        GEMINI_API_KEY の設定元を優先順位（環境変数 > .env.local > .env）で判定する。
        セキュリティ不変条件として、キー文字列そのものは一切保持・返却・出力しない。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
    """
    env_map = os.environ if env is None else env
    raw_env = str(env_map.get("GEMINI_API_KEY", ""))
    if _strip_matching_quotes(raw_env):
        return STATUS_CONFIGURED_ENV

    if _has_dotenv_key(root / ".env.local", "GEMINI_API_KEY"):
        return STATUS_CONFIGURED_ENV_LOCAL

    if _has_dotenv_key(root / ".env", "GEMINI_API_KEY"):
        return STATUS_CONFIGURED_DOTENV

    return STATUS_NOT_CONFIGURED


def has_unanchored_dist_ignore(raw_text: str) -> bool:
    """
    関数名：has_unanchored_dist_ignore
    戻り値：bool（先頭スラッシュなし dist / dist/ により docs/dist/ が誤無視される状態なら True）
    引数：raw_text (str) - .gitignore ファイル本文
    関数の概要：先頭 / なしの dist または dist/ 行があり、かつ !docs/dist/ 系の打消し行がないか検査する。
    対応機能ID（トレーサビリティ）：v7.3.2 UNIT-003 (REQ-003)
    """
    has_bad_dist = False
    has_docs_dist_negation = False
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line in ("dist", "dist/"):
            has_bad_dist = True
        elif line in ("!docs/dist", "!docs/dist/", "!docs/dist/**", "!/docs/dist", "!/docs/dist/", "!/docs/dist/**"):
            has_docs_dist_negation = True
    return has_bad_dist and not has_docs_dist_negation


def _check_gitignore(root: Path) -> Tuple[bool, str]:
    """
    関数名：_check_gitignore
    戻り値：(必須項目全充足かつ誤除外なしなら True, 詳細メッセージ)
    引数：root (Path) - リポジトリルート
    関数の概要：.gitignore の実在・必須除外4項目・先頭スラッシュなし dist/ 誤除外を検査する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-027) / v7.3.2: UNIT-003 (REQ-003)
    """
    gitignore_path = root / ".gitignore"
    if not gitignore_path.is_file():
        return False, ".gitignore が存在しません"

    try:
        raw_text = gitignore_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        return False, f".gitignore 読込失敗: {exc}"

    entries = set()
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        entries.add(line.lstrip("/"))

    # 必須4項目それぞれの登録有無を確認（ディレクトリ指定の表記ゆれを許容）
    missing: List[str] = []
    for req in REQUIRED_GITIGNORE_ENTRIES:
        candidates = {req}
        if req.endswith("/"):
            trimmed = req.rstrip("/")
            candidates.add(trimmed)
            candidates.add(f"{trimmed}/*")
        if not (entries & candidates):
            missing.append(req)

    if missing:
        return False, "不足除外項目: " + ", ".join(missing)
    if has_unanchored_dist_ignore(raw_text):
        return (
            False,
            "先頭スラッシュなしの 'dist/' が記載されており docs/dist/ まで無視されます。'/dist/' へ修正してください",
        )
    return True, f"必須除外 {len(REQUIRED_GITIGNORE_ENTRIES)} 項目登録済"


def _check_gitignore_recommended_v736(root: Path) -> Tuple[bool, str]:
    """v7.3.6 新設一時生成物 2 項目の .gitignore 登録有無を診断する（v7.3.6 UNIT-017）。"""
    gitignore_path = root / ".gitignore"
    if not gitignore_path.is_file():
        return False, "未登録: " + ", ".join(RECOMMENDED_V736_GITIGNORE_ENTRIES)
    try:
        raw_text = gitignore_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False, ".gitignore 読込失敗"
    entries = {
        raw_line.strip().lstrip("/")
        for raw_line in raw_text.splitlines()
        if raw_line.strip() and not raw_line.strip().startswith("#")
    }
    missing = [item for item in RECOMMENDED_V736_GITIGNORE_ENTRIES if item not in entries]
    if missing:
        return False, "推奨除外項目未登録: " + ", ".join(missing)
    return True, f"推奨除外 {len(RECOMMENDED_V736_GITIGNORE_ENTRIES)} 項目登録済"


def check_environment(
    root: Path,
    *,
    python_version: Optional[Tuple[int, ...]] = None,
    git_runner: Optional[Callable[[], Tuple[bool, str]]] = None,
    janome_checker: Optional[Callable[[], Tuple[bool, str]]] = None,
    env: Optional[Mapping[str, str]] = None,
    strict_gitignore: bool = False,
) -> Dict[str, Any]:
    """
    関数名：check_environment
    戻り値：Dict[str, Any] - 区分別診断結果（exit_code, required, recommended）
    引数：
        root (Path) - 検査対象リポジトリルート
        python_version (Optional[Tuple[int, ...]]) - Pythonバージョン注入（テスト用DI）
        git_runner (Optional[Callable[[], Tuple[bool, str]]]) - Git確認関数注入（テスト用DI）
        janome_checker (Optional[Callable[[], Tuple[bool, str]]]) - janome確認関数注入（テスト用DI）
        env (Optional[Mapping[str, str]]) - 環境変数マップ注入（テスト用DI）
        strict_gitignore (bool) - v7.3.6 推奨 .gitignore 2 項目欠落を FAIL（exit 1）扱いにするフラグ
    関数の概要：
        必須環境（Python 3.8+・Git・.gitignore必須除外項目）と推奨環境（janome・GEMINI_API_KEY・v7.3.6推奨除外2項目）
        を区分診断し、必須欠落時は exit_code=1、推奨未導入のみ時は exit_code=0（--strict-gitignore 時は 1）を返す。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026, TC-027) / v7.3.6: UNIT-017 (REQ-016)
    """
    py_ver = tuple(sys.version_info[:3]) if python_version is None else tuple(python_version)
    py_ok = (py_ver[0], py_ver[1]) >= (3, 8) if len(py_ver) >= 2 else False
    py_ver_str = ".".join(str(part) for part in py_ver[:3])
    py_detail = f"Python {py_ver_str}" + ("" if py_ok else " (3.8以上が必須)")

    git_fn = _default_git_runner if git_runner is None else git_runner
    git_ok, git_detail = git_fn()

    gitignore_ok, gitignore_detail = _check_gitignore(root)
    gi_v736_ok, gi_v736_detail = _check_gitignore_recommended_v736(root)

    janome_fn = _default_janome_checker if janome_checker is None else janome_checker
    janome_ok, janome_detail = janome_fn()

    key_status = detect_gemini_api_key_status(root, env=env)
    key_ok = key_status != STATUS_NOT_CONFIGURED

    required_items: List[Dict[str, str]] = [
        {"name": "Python 3.8+", "status": "OK" if py_ok else "FAIL", "detail": py_detail},
        {"name": "Git", "status": "OK" if git_ok else "FAIL", "detail": git_detail},
        {"name": ".gitignore", "status": "OK" if gitignore_ok else "FAIL", "detail": gitignore_detail},
    ]
    if strict_gitignore and not gi_v736_ok:
        required_items.append({"name": ".gitignore (v7.3.6)", "status": "FAIL", "detail": gi_v736_detail})
    recommended_items: List[Dict[str, str]] = [
        {"name": "janome", "status": "OK" if janome_ok else "WARN", "detail": janome_detail},
        {"name": "GEMINI_API_KEY", "status": "OK" if key_ok else "WARN", "detail": key_status},
    ]
    if not (strict_gitignore and not gi_v736_ok):
        recommended_items.append(
            {"name": ".gitignore (v7.3.6)", "status": "OK" if gi_v736_ok else "WARN", "detail": gi_v736_detail}
        )

    all_required_ok = all(item["status"] == "OK" for item in required_items)
    exit_code = 0 if all_required_ok else 1

    return {
        "exit_code": exit_code,
        "required": required_items,
        "recommended": recommended_items,
        "gemini_api_key_status": key_status,
    }


def format_check_output(result: Dict[str, Any], summary: bool = False) -> str:
    """
    関数名：format_check_output
    戻り値：str - 区分診断表または1行サマリ文字列
    引数：result (Dict[str, Any]) - check_environment の返却値, summary (bool) - 1行要約フラグ
    関数の概要：環境診断結果を必須/推奨の区分付き表または1行サマリに整形する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, 表5-9)
    """
    req_items = result["required"]
    rec_items = result["recommended"]
    req_ok_count = sum(1 for item in req_items if item["status"] == "OK")
    warn_count = sum(1 for item in rec_items if item["status"] == "WARN")
    overall = "OK" if result["exit_code"] == 0 else "FAIL"

    if summary:
        return (
            f"SETUP-CHECK | status={overall} | required={req_ok_count}/{len(req_items)} "
            f"| warnings={warn_count} | GEMINI_API_KEY={result['gemini_api_key_status']}"
        )

    lines: List[str] = [
        "[DADA setup_adapter check]",
        "| 区分 | 項目 | 状態 | 詳細 |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for item in req_items:
        lines.append(f"| 必須 | {item['name']} | {item['status']} | {item['detail']} |")
    for item in rec_items:
        lines.append(f"| 推奨 | {item['name']} | {item['status']} | {item['detail']} |")

    if result["exit_code"] != 0:
        lines.append("[FAIL] 必須項目に欠落があります。上記 FAIL 項目を解消してから再実行してください。")
    elif warn_count > 0:
        lines.append("[WARN] 必須項目はすべて満たしています（推奨項目の未設定は警告のみ・終了コード 0）。")
    else:
        lines.append("[OK] 必須・推奨項目ともに利用可能です。")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI エントリーポイント
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：argparse.ArgumentParser - 引数パーサ
    引数：なし
    関数の概要：SW205 表5-9 準拠の CLI パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, 表5-9)
    """
    parser = argparse.ArgumentParser(
        prog="setup_adapter.py",
        description="DADAプロセス他ツール向け薄い入口ファイル生成・環境診断ツール (UNIT-009)",
    )
    parser.add_argument(
        "command",
        choices=VALID_COMMANDS,
        help="実行コマンド (generate | check)",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="対象リポジトリルートディレクトリ（既定: .）",
    )
    parser.add_argument(
        "--client",
        default="auto",
        choices=VALID_CLIENTS,
        help="対象クライアント (auto | codex | claude | grok | copilot | all、既定: auto)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="既存の入口ファイルを上書き許可する（未指定時は保護スキップ）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="実ファイルを変更せず予定操作のみ表示する",
    )
    parser.add_argument(
        "--existing-only",
        action="store_true",
        help="既存の入口ファイルがあるクライアントのみ対象とし新規作成しない",
    )
    parser.add_argument(
        "--strict-gitignore",
        action="store_true",
        help="v7.3.6 推奨 .gitignore 2 項目（phase4_evidence.json / change_packet.md）の欠落を FAIL（exit 1）扱いにする",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="1行要約のみを標準出力へ表示する",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """
    関数名：main
    戻り値：int - 終了コード (0=正常, 1=check必須欠落, 2=引数不正・--root不在・IOエラー)
    引数：argv (Optional[Sequence[str]]) - コマンドライン引数（None時は sys.argv[1:]）
    関数の概要：CLI引数を検証し、generate または check を実行して結果を出力する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, 表5-9)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    # --root の存在・ディレクトリ検証（不在時は終了コード 2）
    if not str(args.root).strip():
        safe_print("[ERROR] --root に空文字は指定できません。", stream=sys.stderr)
        return 2

    root_path = Path(args.root).resolve()
    if not root_path.exists() or not root_path.is_dir():
        safe_print(
            f"[ERROR] 指定されたルートディレクトリが存在しません: {args.root}",
            stream=sys.stderr,
        )
        return 2

    try:
        if args.command == "generate":
            gen_result = generate_entries(
                root=root_path,
                client=args.client,
                force=bool(args.force),
                dry_run=bool(args.dry_run),
                existing_only=bool(args.existing_only),
            )
            safe_print(format_generate_output(gen_result, summary=bool(args.summary)))
            return int(gen_result["exit_code"])

        chk_result = check_environment(root=root_path, strict_gitignore=bool(args.strict_gitignore))
        safe_print(format_check_output(chk_result, summary=bool(args.summary)))
        return int(chk_result["exit_code"])
    except OSError as exc:
        safe_print(f"[ERROR] ファイル入出力エラー: {exc}", stream=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
