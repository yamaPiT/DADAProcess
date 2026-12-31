#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/dada_upgrade.py
バージョン番号：1.0.0
作成日：2026-12-31
プログラマ名：DADA Programmer Agent
ファイルの概要：
    既存案件リポジトリへ DADA 本体資産のみを安全・決定論的に取り込むアップグレード補助 CLI。
    既定は非破壊ドライラン（--apply 指定時のみ書込）とし、保護対象への書込物理拒否、
    __pycache__ / *.pyc 自動除外、案件独自追記ガード（--force のみ上書き）、
    .gitignore 推奨除外項目の差分マージ追記、および旧版廃止ファイル（stale file）非削除レポートを提供する。
対応機能ID（トレーサビリティ）：
    v7.3.6: UNIT-017 (REQ-016)
"""

from __future__ import annotations

import argparse
import hashlib
import posixpath
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

STANDARD_SKILLS: Tuple[str, ...] = (
    "architect",
    "architecture-reviewer",
    "asdoq-reviewer",
    "code-reviewer",
    "context-reset",
    "context7-mcp",
    "dada-check",
    "dada-process",
    "document-writer",
    "JP-Humanizer",
    "office-document",
    "programmer",
    "requirements-engineer",
    "requirements-reviewer",
    "test-engineer",
    "test-reviewer",
    "unit-test-generator",
)

STANDARD_TOOLS: Tuple[str, ...] = (
    "tools/agent_def_check.py",
    "tools/asdoq_dictionary.json",
    "tools/asdoq_lint.py",
    "tools/dada_benchmark.py",
    "tools/dada_check.py",
    "tools/dada_impact.py",
    "tools/dada_metrics.py",
    "tools/dada_regression.py",
    "tools/dada_sync.py",
    "tools/dada_upgrade.py",
    "tools/dada_verify.py",
    "tools/eval_harness.py",
    "tools/export_skillset.py",
    "tools/office_io.py",
    "tools/package_release.py",
    "tools/release_audit.py",
    "tools/setup_adapter.py",
    "tools/style_check.py",
    "tools/README.md",
)

MANAGED_SINGLE_FILES: Tuple[str, ...] = (
    ".agents/AGENTS.md",
    ".agents/DADA_VERSION",
    "docs/process/phase5_evaluation_guide.md",
)

MANAGED_DIRS: Tuple[str, ...] = (
    "docs/guidelines",
    "docs/templates",
    "docs/examples",
)

# 例外として更新を許可する docs/process/ 配下のガイドファイル
PROCESS_ALLOWED_EXCEPTIONS: Set[str] = {
    "docs/process/phase5_evaluation_guide.md",
}

# 物理的に書込拒否する保護対象プレフィックス（SW205 表12 / ADR-007）
PROTECTED_PREFIXES: Tuple[str, ...] = (
    "src/",
    "tests/",
    "tests_template/",
    "docs/artifacts/",
    "docs/process/",
    "eval_logs/",
    "eval_work/",
    "scratch/",
)

PROTECTED_EXACT_NAMES: Set[str] = {
    "README.md",
    "LICENSE",
}

# 案件独自追記が発生しやすいため差分確認を強制するファイル（--force 未指定時はスキップ警告）
CUSTOMIZABLE_GUARD_FILES: Set[str] = {
    "docs/guidelines/coding_guidelines.md",
}

# .gitignore 推奨 10 項目（機械生成物 6＋隔離・作業 3＋配布 ZIP 1）
GITIGNORE_RECOMMENDED_10: Tuple[str, ...] = (
    "docs/process/check_report.md",
    "docs/process/agent_def_check_report.md",
    "docs/process/phase4_evidence.json",
    "docs/process/change_packet.md",
    "docs/process/.style_snapshots/",
    "docs/process/.verify_cache.json",
    "work_private/",
    "docs/target/private/",
    "eval_work/",
    "/dist/",
)


_WIN_DRIVE_RE = re.compile(r"^[A-Za-z]:/")


def _normalize_rel_path(rel_path: str) -> str:
    """
    関数名：_normalize_rel_path
    戻り値：正規化された POSIX 相対パス文字列（str）
    引数：rel_path (str) - 正規化対象のパス文字列
    関数の概要：バックスラッシュを `/` へ変換し、`posixpath.normpath` および接頭辞 `./` 除去（`lstrip` 不使用）を行う。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    raw = rel_path.replace("\\", "/")
    while raw.startswith("./"):
        raw = raw[2:]
    if raw.startswith("/") or _WIN_DRIVE_RE.match(raw):
        return raw
    norm = posixpath.normpath(raw)
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def _is_ignored_artifact(rel_path: str) -> bool:
    """
    関数名：_is_ignored_artifact
    戻り値：bool - 除外対象の一時バイトコードであれば True
    引数：rel_path (str) - 対象ファイル相対パス
    関数の概要：`__pycache__` や `*.pyc` / `*.pyo` / `*.pyd` を除外判定する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    parts = rel_path.replace("\\", "/").split("/")
    if "__pycache__" in parts:
        return True
    name = parts[-1].lower()
    return name.endswith((".pyc", ".pyo", ".pyd"))


def is_protected_path(rel_path: str) -> bool:
    """
    関数名：is_protected_path
    戻り値：bool - 保護対象（書込物理拒否対象）であれば True
    引数：rel_path (str) - 判定対象の相対または絶対パス文字列
    関数の概要：絶対パス・`..` 脱出・`.env` 系・`PROTECTED_EXACT_NAMES`・`PROTECTED_PREFIXES`（例外除く）を物理拒否判定する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    norm = _normalize_rel_path(rel_path)
    if norm.startswith("/") or _WIN_DRIVE_RE.match(norm):
        return True
    if norm == ".." or norm.startswith("../"):
        return True
    if norm in PROCESS_ALLOWED_EXCEPTIONS:
        return False
    if norm in PROTECTED_EXACT_NAMES:
        return True
    base = norm.rsplit("/", 1)[-1]
    if base == ".env" or (base.startswith(".env.") and base != ".env.example"):
        return True
    return any(norm.startswith(prefix) for prefix in PROTECTED_PREFIXES)


def _sha256(path: Path) -> str:
    """
    関数名：_sha256
    戻り値：SHA-256 16進ダイジェスト文字列（str）
    引数：path (Path) - 対象ファイルパス
    関数の概要：ファイル内容の SHA-256 ハッシュ値を計算する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect_manifest(src_root: Path) -> List[str]:
    """
    関数名：collect_manifest
    戻り値：List[str] - 対象相対 POSIX パスのソート済み一覧
    引数：src_root (Path) - コピー元 DADAProcess ルートディレクトリ
    関数の概要：固定マニフェスト（単体ファイル・標準ツール・標準スキル・管理ディレクトリ）から非除外ファイルを収集する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    collected: Set[str] = set()
    for rel in MANAGED_SINGLE_FILES:
        if (src_root / rel).is_file():
            collected.add(rel)
    for rel in STANDARD_TOOLS:
        if (src_root / rel).is_file():
            collected.add(rel)
    for skill in STANDARD_SKILLS:
        sdir = src_root / ".agents" / "skills" / skill
        if not sdir.is_dir():
            continue
        for fp in sorted(sdir.rglob("*")):
            if fp.is_file():
                rel = fp.relative_to(src_root).as_posix()
                if not _is_ignored_artifact(rel):
                    collected.add(rel)
    for drel in MANAGED_DIRS:
        ddir = src_root / drel
        if not ddir.is_dir():
            continue
        for fp in sorted(ddir.rglob("*")):
            if fp.is_file():
                rel = fp.relative_to(src_root).as_posix()
                if not _is_ignored_artifact(rel):
                    collected.add(rel)
    return sorted(collected)


def find_stale_files(dst_root: Path, manifest_set: Set[str]) -> List[str]:
    """
    関数名：find_stale_files
    戻り値：List[str] - 旧版廃止ファイル候補の相対パス一覧
    引数：dst_root (Path) - 反映先ルートディレクトリ, manifest_set (Set[str]) - 新版マニフェスト集合
    関数の概要：反映先の DADA 管理ディレクトリ内に残る旧版廃止ファイルを非破壊で検出する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    stale: List[str] = []
    scan_dirs: List[Path] = [dst_root / d for d in MANAGED_DIRS]
    for skill in STANDARD_SKILLS:
        scan_dirs.append(dst_root / ".agents" / "skills" / skill)
    for dpath in scan_dirs:
        if not dpath.is_dir():
            continue
        for fp in sorted(dpath.rglob("*")):
            if not fp.is_file():
                continue
            rel = fp.relative_to(dst_root).as_posix()
            if _is_ignored_artifact(rel):
                continue
            if rel not in manifest_set:
                stale.append(rel)
    return sorted(set(stale))


def sync_gitignore_entries(dst_root: Path, apply: bool) -> List[str]:
    """
    関数名：sync_gitignore_entries
    戻り値：List[str] - 不足していた（または追記した）除外項目一覧
    引数：dst_root (Path) - 反映先ルートディレクトリ, apply (bool) - True 時に `.gitignore` へ追記
    関数の概要：`.gitignore` に不足している推奨 10 項目を既存行非削除で差分マージ追記する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    gi_path = dst_root / ".gitignore"
    existing_text = gi_path.read_text(encoding="utf-8-sig", errors="replace") if gi_path.is_file() else ""
    existing_entries: Set[str] = set()
    for raw in existing_text.splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        existing_entries.add(s)
        existing_entries.add(s.lstrip("/"))

    missing: List[str] = []
    for item in GITIGNORE_RECOMMENDED_10:
        if item.startswith("/"):
            # /dist/ は先頭スラッシュ付き完全一致を要求（誤除外 dist/ との混同防止）
            if item not in existing_entries:
                missing.append(item)
        else:
            cands = {item}
            if item.endswith("/"):
                trimmed = item.rstrip("/")
                cands.add(trimmed)
                cands.add(f"{trimmed}/*")
            if not (existing_entries & cands):
                missing.append(item)

    if apply and missing:
        prefix = existing_text
        if prefix and not prefix.endswith("\n"):
            prefix += "\n"
        addition = "\n# DADA v7.3.6 推奨除外項目（dada_upgrade.py 追記）\n" + "\n".join(missing) + "\n"
        gi_path.write_text(prefix + addition, encoding="utf-8", newline="\n")
    return missing


def run_upgrade(
    src_root: Path,
    dst_root: Path,
    *,
    apply: bool = False,
    force: bool = False,
    sync_gitignore: bool = False,
    extra_targets: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    関数名：run_upgrade
    戻り値：Dict[str, Any] - 実行結果辞書（exit_code, mode, created, updated, unchanged, skipped_custom, rejected_protected, stale_files, gitignore_added）
    引数：src_root (Path), dst_root (Path), apply (bool), force (bool), sync_gitignore (bool), extra_targets (Optional[Sequence[str]])
    関数の概要：アップグレード処理を実行し、非破壊ドライランまたは保護付き適用結果を返す。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    manifest = collect_manifest(src_root)
    if not manifest:
        return {
            "exit_code": 2,
            "error": f"コピー元に DADA 本体資産が見つかりません: {src_root}",
            "mode": "apply" if apply else "dry-run",
            "created": [],
            "updated": [],
            "unchanged": [],
            "skipped_custom": [],
            "rejected_protected": [],
            "stale_files": [],
            "gitignore_added": [],
        }

    candidates = list(manifest)
    if extra_targets:
        for t in extra_targets:
            norm = _normalize_rel_path(t)
            if norm not in candidates:
                candidates.append(norm)

    created: List[str] = []
    updated: List[str] = []
    unchanged: List[str] = []
    skipped_custom: List[str] = []
    rejected_protected: List[str] = []

    for rel in sorted(candidates):
        if is_protected_path(rel):
            rejected_protected.append(rel)
            continue
        src_fp = src_root / rel
        if not src_fp.is_file():
            continue
        dst_fp = dst_root / rel
        if not dst_fp.exists():
            created.append(rel)
            if apply:
                dst_fp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_fp, dst_fp)
            continue

        if _sha256(src_fp) == _sha256(dst_fp):
            unchanged.append(rel)
            continue

        if rel in CUSTOMIZABLE_GUARD_FILES and not force:
            skipped_custom.append(rel)
            continue

        updated.append(rel)
        if apply:
            dst_fp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_fp, dst_fp)

    stale_files = find_stale_files(dst_root, set(manifest))
    gitignore_added = sync_gitignore_entries(dst_root, apply=apply) if sync_gitignore else []

    exit_code = 1 if (rejected_protected or skipped_custom) else 0
    return {
        "exit_code": exit_code,
        "mode": "apply" if apply else "dry-run",
        "created": created,
        "updated": updated,
        "unchanged": unchanged,
        "skipped_custom": skipped_custom,
        "rejected_protected": rejected_protected,
        "stale_files": stale_files,
        "gitignore_added": gitignore_added,
    }


def format_upgrade_report(result: Dict[str, Any], summary: bool = False) -> str:
    """
    関数名：format_upgrade_report
    戻り値：str - 整形済みレポート文字列
    引数：result (Dict[str, Any]) - `run_upgrade()` の戻り値辞書, summary (bool) - True 時は 1 行要約のみ
    関数の概要：実行結果を 1 行サマリまたは Markdown 詳細レポートへ整形する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    status = "WARN" if result["exit_code"] == 1 else ("APPLIED" if result["mode"] == "apply" else "DRY-RUN")
    if summary:
        return (
            f"DADA-UPGRADE: {status} | mode={result['mode']} "
            f"| created={len(result['created'])} | updated={len(result['updated'])} "
            f"| unchanged={len(result['unchanged'])} | skipped_custom={len(result['skipped_custom'])} "
            f"| rejected={len(result['rejected_protected'])} | stale={len(result['stale_files'])} "
            f"| gitignore_added={len(result['gitignore_added'])}"
        )

    lines = [
        f"# DADA Upgrade Report ({status} / mode={result['mode']})",
        f"- 新規作成: {len(result['created'])} 件",
        f"- 更新対象: {len(result['updated'])} 件",
        f"- 同一（変更なし）: {len(result['unchanged'])} 件",
    ]
    if result["rejected_protected"]:
        lines.append(f"- [REJECTED] 保護対象書込拒否: {', '.join(result['rejected_protected'])}")
    if result["skipped_custom"]:
        lines.append(f"- [WARN] 独自追記ガードによるスキップ（--force で上書き可）: {', '.join(result['skipped_custom'])}")
    if result["stale_files"]:
        lines.append(f"- [INFO] 旧版廃止ファイル候補（自動削除なし）: {', '.join(result['stale_files'])}")
    if result["gitignore_added"]:
        label = "追記済" if result["mode"] == "apply" else "追記予定"
        lines.append(f"- .gitignore 差分（{label}）: {', '.join(result['gitignore_added'])}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：argparse.ArgumentParser - CLI 引数パーサ
    引数：なし
    関数の概要：`dada_upgrade.py` のコマンドライン引数定義を構築する。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    parser = argparse.ArgumentParser(
        prog="dada_upgrade.py",
        description="既存案件へ DADA 本体資産のみを安全に取り込むアップグレード補助 CLI (UNIT-017)",
    )
    parser.add_argument("--from", dest="src", required=True, help="コピー元 DADAProcess ディレクトリ")
    parser.add_argument("--to", dest="dst", required=True, help="反映先の案件リポジトリディレクトリ")
    parser.add_argument("--apply", action="store_true", help="実ファイルを更新する（未指定時はドライラン）")
    parser.add_argument("--dry-run", action="store_true", help="ドライランを明示する（--apply より優先）")
    parser.add_argument("--force", action="store_true", help="独自追記ガード対象ファイルの上書きを許可する")
    parser.add_argument("--sync-gitignore", action="store_true", help=".gitignore 推奨 10 項目を差分マージ追記する")
    parser.add_argument("--summary", action="store_true", help="要約 1 行のみ出力する")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """
    関数名：main
    戻り値：int - 終了コード（0=成功, 1=保護拒否/独自追記スキップ警告, 2=必須パス不在/引数エラー）
    引数：argv (Optional[Sequence[str]]) - コマンドライン引数配列（None 時は sys.argv[1:]）
    関数の概要：CLI 引数を検証し、`run_upgrade()` を実行してレポート出力および終了コードを返す。
    対応機能ID（トレーサビリティ）：v7.3.6: UNIT-017 (REQ-016)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    src_root = Path(args.src).resolve()
    dst_root = Path(args.dst).resolve()
    if not src_root.is_dir():
        print(f"[ERROR] コピー元ディレクトリが存在しません: {args.src}", file=sys.stderr)
        return 2
    if not dst_root.is_dir():
        print(f"[ERROR] 反映先ディレクトリが存在しません: {args.dst}", file=sys.stderr)
        return 2

    apply_flag = bool(args.apply) and not bool(args.dry_run)
    result = run_upgrade(
        src_root,
        dst_root,
        apply=apply_flag,
        force=bool(args.force),
        sync_gitignore=bool(args.sync_gitignore),
    )
    if result.get("error"):
        print(f"[ERROR] {result['error']}", file=sys.stderr)
        return int(result["exit_code"])

    print(format_upgrade_report(result, summary=bool(args.summary)))
    return int(result["exit_code"])


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    raise SystemExit(main())
