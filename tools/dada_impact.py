#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/dada_impact.py
バージョン番号：1.0.0
作成日：2026-11-30
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.0 の変更影響範囲解析・凍結違反検知 CLI（旧v7.1 UNIT-002）。
    起点 REQ-ID / UNIT-ID から SW105・SW205・SWP6 の依存グラフ推移閉包（順方向＋上位依存元）、
    該当実装・テストファイル、関連 TC/EV を抽出し、実変更ファイル一覧との照合で凍結範囲違反を検知する。
    循環依存を訪問済み集合で安全に打ち切り、5.0 秒以内で完了する（外部通信なし）。
対応機能ID（トレーサビリティ）：
    UNIT-002 (REQ-003)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import dada_check  # noqa: E402


ID_TOKEN_RE = re.compile(r"\b(?:REQ|UNIT)-\d{1,4}\b")
EV_TOKEN_RE = re.compile(r"\bEV-\d{1,4}\b")
PATH_LIKE_RE = re.compile(r"[A-Za-z0-9_.\-/\\]+\.[A-Za-z0-9]{1,8}")
SHARED_GOV_EXACT_PREFIXES = (
    "docs/process/",
)
SHARED_GOV_PATTERNS = (
    re.compile(r"^docs/artifacts/(?:SW105|SWP6|SW205).*\.md$"),
    re.compile(r"^docs/artifacts/REV101_.*\.md$"),
    re.compile(r"^docs/artifacts/BUG101.*\.md$"),
)


class ImpactError(Exception):
    """起点ID不在・必須文書不足・引数不足エラー（終了コード2）を表す例外。"""


def _norm_rel(path_str: str, root: Path) -> str:
    """
    関数名：_norm_rel
    戻り値：リポジトリルート相対 POSIX パス文字列
    引数：path_str (str), root (Path)
    関数の概要：ファイルパス文字列を `/` 区切りの正規化相対パスへ揃える。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    cleaned = path_str.strip().strip("`").replace("\\", "/")
    cand = Path(cleaned)
    if cand.is_absolute():
        try:
            return cand.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return cleaned
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned


def is_shared_governance_file(rel_path: str) -> bool:
    """
    関数名：is_shared_governance_file
    戻り値：bool - 共有管理ファイル許可リストに含まれる場合 True
    引数：rel_path (str) - 正規化済み相対パス
    関数の概要：SW105 REQ-003 に定義された共有管理ファイル（docs/process/**, 帳票・設計書）か判定する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    if any(rel_path.startswith(p) for p in SHARED_GOV_EXACT_PREFIXES):
        return True
    return any(pat.match(rel_path) for pat in SHARED_GOV_PATTERNS)


def _extract_paths_from_field(val: str) -> List[str]:
    """
    関数名：_extract_paths_from_field
    戻り値：List[str] - 抽出されたファイルパス文字列一覧
    引数：val (str) - SW205 フィールド値
    関数の概要：パス欄文字列からプレースホルダ（TBD 等）を除いた有効ファイルパスを抽出する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    if not val or val.startswith("TBD") or "TBD" in val:
        return []
    found: List[str] = []
    for token in PATH_LIKE_RE.findall(val.replace("`", " ")):
        if token.startswith("v") and re.match(r"^v\d+\.\d+$", token):
            continue
        if "/" not in token and "\\" not in token:
            continue
        found.append(token.replace("\\", "/"))
    return found


def _parse_sw205_graph(sw205: dada_check.Document) -> Dict[str, Any]:
    """
    関数名：_parse_sw205_graph
    戻り値：Dict[str, Any] - ユニット定義、依存先、逆依存、パス群の辞書
    引数：sw205 (dada_check.Document)
    関数の概要：SW205 の UNIT ブロックを解析し、要求対応・順依存・逆依存・宣言パスを構築する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    units: Set[str] = set()
    unit_reqs: Dict[str, Set[str]] = {}
    req_to_units: Dict[str, Set[str]] = {}
    deps: Dict[str, List[str]] = {}
    rev_deps: Dict[str, Set[str]] = {}
    declared_paths: Dict[str, Set[str]] = {}

    for block in sw205.id_blocks("UNIT"):
        uid = block["id"]
        if uid.endswith("-EX"):
            continue
        units.add(uid)
        req_text = sw205.field_value(block, "対応要求")
        reqs = set(dada_check.collect_ids(req_text, "REQ"))
        unit_reqs[uid] = reqs
        for rid in reqs:
            req_to_units.setdefault(rid, set()).add(uid)

        dep_text = sw205.field_value(block, "依存先")
        dep_ids = [d for d in dada_check.collect_ids(dep_text, "UNIT") if not d.endswith("-EX") and d != uid]
        deps[uid] = dep_ids
        for d in dep_ids:
            rev_deps.setdefault(d, set()).add(uid)

        paths: Set[str] = set()
        for field_name in ("成果物パス", "成果物ファイル", "実装ファイルパス", "テストファイルパス"):
            fval = sw205.field_value(block, field_name)
            paths.update(_extract_paths_from_field(fval))
        declared_paths[uid] = paths

    return {
        "units": units,
        "unit_reqs": unit_reqs,
        "req_to_units": req_to_units,
        "deps": deps,
        "rev_deps": rev_deps,
        "declared_paths": declared_paths,
    }


def _scan_repo_id_files(root: Path) -> Tuple[Dict[str, Set[str]], Dict[str, Set[str]]]:
    """
    関数名：_scan_repo_id_files
    戻り値：(unit_to_files, tc_to_files)
    引数：root (Path)
    関数の概要：ソース・テスト・ツール・スキル配下を単一走査し、UNIT-ID / TC-ID を記したファイルを索引化する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    unit_to_files: Dict[str, Set[str]] = {}
    tc_to_files: Dict[str, Set[str]] = {}
    seen_paths: Set[Path] = set()
    candidates: List[Path] = list(dada_check.iter_source_files(root))

    for sub in ("tools", "tests", ".agents", "docs/guidelines"):
        base = root / sub
        if base.is_dir():
            for p in base.rglob("*"):
                if p.is_file() and p.suffix.lower() in (".py", ".md") and "__pycache__" not in p.parts:
                    candidates.append(p)

    for p in candidates:
        rp = p.resolve()
        if rp in seen_paths:
            continue
        seen_paths.add(rp)
        try:
            text = p.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        rel_p = rp.relative_to(root.resolve()).as_posix()
        for uid in dada_check.collect_ids(text, "UNIT"):
            unit_to_files.setdefault(uid, set()).add(rel_p)
        for tid in dada_check.collect_ids(text, "TC"):
            tc_to_files.setdefault(tid, set()).add(rel_p)

    return unit_to_files, tc_to_files


def analyze_impact(root: Path, start_ids: List[str]) -> Dict[str, Any]:
    """
    関数名：analyze_impact
    戻り値：Dict[str, Any] - 影響UNIT・直接依存先・上位依存元・関連TC/EV・許可ファイル・循環警告の辞書
    引数：root (Path), start_ids (List[str])
    関数の概要：起点REQ/UNITからSW105・SW205・SWP6とコードコメントを走査し影響範囲一式を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    if not start_ids:
        raise ImpactError("起点 --ids を 1 つ以上指定してください")

    docs = dada_check.load_docs(root)
    sw105 = docs.get("SW105")
    sw205 = docs.get("SW205")
    swp6 = docs.get("SWP6")
    if sw105 is None or sw205 is None:
        missing = [k for k in ("SW105", "SW205") if k not in docs]
        raise ImpactError(f"必須開発文書が見つかりません: {', '.join(missing)}")

    known_reqs = {b["id"] for b in sw105.id_blocks("REQ") if not b["id"].endswith("-EX")}
    graph = _parse_sw205_graph(sw205)
    known_units: Set[str] = graph["units"]

    invalid_ids = []
    seed_units: Set[str] = set()
    seed_reqs: Set[str] = set()
    for sid in start_ids:
        if sid.startswith("REQ-"):
            if sid not in known_reqs:
                invalid_ids.append(sid)
            else:
                seed_reqs.add(sid)
                seed_units.update(graph["req_to_units"].get(sid, set()))
        elif sid.startswith("UNIT-"):
            if sid not in known_units:
                invalid_ids.append(sid)
            else:
                seed_units.add(sid)
        else:
            invalid_ids.append(sid)

    if invalid_ids:
        raise ImpactError(f"起点IDが対象文書に存在しません: {', '.join(invalid_ids)}")

    # 順方向（依存先推移閉包 + 循環検知）
    direct_deps: Set[str] = set()
    for su in seed_units:
        direct_deps.update(graph["deps"].get(su, []))

    forward_closure: Set[str] = set()
    cycle_warnings: List[str] = []
    visited: Set[str] = set()
    visiting: List[str] = []

    def _dfs_forward(u: str) -> None:
        if u in visiting:
            idx = visiting.index(u)
            cycle_path = " -> ".join(visiting[idx:] + [u])
            msg = f"循環依存を検出しました: {cycle_path}"
            if msg not in cycle_warnings:
                cycle_warnings.append(msg)
            return
        if u in visited:
            return
        visited.add(u)
        visiting.append(u)
        for nxt in graph["deps"].get(u, []):
            forward_closure.add(nxt)
            _dfs_forward(nxt)
        visiting.pop()

    for su in sorted(seed_units):
        _dfs_forward(su)

    # 逆方向（上位依存元推移閉包）
    reverse_closure: Set[str] = set()
    rev_queue = sorted(seed_units)
    rev_seen = set(seed_units)
    while rev_queue:
        curr = rev_queue.pop(0)
        for parent in sorted(graph["rev_deps"].get(curr, set())):
            if parent in reverse_closure or parent == curr:
                if parent in seed_units and parent != curr:
                    msg = f"循環依存を検出しました: {curr} <-> {parent}"
                    if msg not in cycle_warnings:
                        cycle_warnings.append(msg)
                continue
            reverse_closure.add(parent)
            if parent not in rev_seen:
                rev_seen.add(parent)
                rev_queue.append(parent)

    impacted_units = sorted(seed_units | forward_closure | reverse_closure)

    # 関連REQ / TC / EV 抽出
    impacted_reqs = set(seed_reqs)
    for uid in seed_units | reverse_closure:
        impacted_reqs.update(graph["unit_reqs"].get(uid, set()))

    impacted_tcs: Set[str] = set()
    impacted_evs: Set[str] = set()
    if swp6 is not None:
        tc_header, tc_rows = swp6.tc_table()
        col_req = swp6.column(tc_header, "対象要件")
        col_unit = swp6.column(tc_header, "対象ユニット")
        for _ln, cells in tc_rows:
            tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
            if not tids or tids[0].endswith("-EX"):
                continue
            tid = tids[0]
            row_reqs = set(dada_check.collect_ids(cells[col_req] if 0 <= col_req < len(cells) else "", "REQ"))
            row_units = set(
                dada_check.collect_ids(cells[col_unit] if 0 <= col_unit < len(cells) else " ".join(cells), "UNIT")
            )
            if (row_reqs & impacted_reqs) or (row_units & set(impacted_units)):
                impacted_tcs.add(tid)

        _ev_h, ev_rows = swp6.ev_table(result=False)
        for _ln, cells in ev_rows:
            if not cells:
                continue
            m_ev = EV_TOKEN_RE.search(cells[0])
            if not m_ev:
                continue
            row_tcs = set(dada_check.collect_ids(" ".join(cells[1:3]), "TC"))
            if row_tcs & impacted_tcs:
                impacted_evs.add(m_ev.group(0))

    # 影響ファイル収集（SW205宣言欄 + コード/テスト内コメント）
    unit_files, tc_files = _scan_repo_id_files(root)
    impacted_files: Set[str] = set()
    for uid in impacted_units:
        for p in graph["declared_paths"].get(uid, set()):
            impacted_files.add(_norm_rel(p, root))
        for p in unit_files.get(uid, set()):
            impacted_files.add(_norm_rel(p, root))
    for tid in impacted_tcs:
        for p in tc_files.get(tid, set()):
            impacted_files.add(_norm_rel(p, root))

    return {
        "start_ids": list(start_ids),
        "seed_units": sorted(seed_units),
        "direct_dependencies": sorted(direct_deps),
        "transitive_dependencies": sorted(forward_closure),
        "upstream_dependents": sorted(reverse_closure),
        "impacted_units": impacted_units,
        "impacted_reqs": sorted(impacted_reqs),
        "impacted_tcs": sorted(impacted_tcs),
        "impacted_evs": sorted(impacted_evs),
        "impacted_files": sorted(impacted_files),
        "cycle_warnings": cycle_warnings,
    }


def _git_changed_files(root: Path) -> List[str]:
    """
    関数名：_git_changed_files
    戻り値：List[str] - git diff 変更ファイル相対パス一覧
    引数：root (Path)
    関数の概要：ワークスペース内で git diff --name-only HEAD（および未ステージ）を取得する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    try:
        proc = subprocess.run(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            proc = subprocess.run(
                ["git", "diff", "--name-only"],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        if proc.returncode != 0:
            raise ImpactError(f"git diff の実行に失敗しました: {proc.stderr.strip()}")
    except OSError as exc:
        raise ImpactError(f"git diff を実行できません: {exc}") from exc

    return [_norm_rel(line, root) for line in proc.stdout.splitlines() if line.strip()]


def check_frozen_violations(root: Path, analysis: Dict[str, Any], changed_files: List[str]) -> List[str]:
    """
    関数名：check_frozen_violations
    戻り値：List[str] - 凍結範囲違反（High）となったファイルパス一覧
    引数：root (Path), analysis (Dict[str, Any]), changed_files (List[str])
    関数の概要：実変更ファイル群を影響ファイル＋共有管理ファイル許可集合と照合し範囲外を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    allowed = set(analysis["impacted_files"])
    violations: List[str] = []
    for raw in changed_files:
        rel_p = _norm_rel(raw, root)
        if not rel_p:
            continue
        if rel_p in allowed or is_shared_governance_file(rel_p):
            continue
        violations.append(rel_p)
    return sorted(set(violations))


def _render_markdown(analysis: Dict[str, Any], violations: Optional[List[str]] = None) -> str:
    lines = [
        "# DADA 変更影響範囲解析レポート (dada_impact.py)",
        "",
        f"- 起点ID: {', '.join(analysis['start_ids'])}",
        f"- 影響UNIT: {', '.join(analysis['impacted_units']) or 'なし'}",
        f"- 直接依存先UNIT: {', '.join(analysis['direct_dependencies']) or 'なし'}",
        f"- 上位依存元UNIT（推移閉包）: {', '.join(analysis['upstream_dependents']) or 'なし'}",
        f"- 関連REQ: {', '.join(analysis['impacted_reqs']) or 'なし'}",
        f"- 関連TC: {', '.join(analysis['impacted_tcs']) or 'なし'}",
        f"- 関連EV: {', '.join(analysis['impacted_evs']) or 'なし'}",
        "",
        "## 影響・許可ファイル一覧",
    ]
    if analysis["impacted_files"]:
        lines.extend(f"- `{p}`" for p in analysis["impacted_files"])
    else:
        lines.append("- なし")

    if analysis["cycle_warnings"]:
        lines.extend(["", "## 循環依存警告"])
        lines.extend(f"- [WARN] {w}" for w in analysis["cycle_warnings"])

    if violations is not None:
        lines.extend(["", "## 凍結範囲違反検査結果"])
        if violations:
            lines.extend(f"- [High] 変更セット・影響範囲外の編集: `{v}`" for v in violations)
        else:
            lines.append("- 違反なし（変更ファイルはすべて影響範囲または共有管理ファイル内）")

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：ArgumentParser
    引数：なし
    関数の概要：SW205 5.2節 表6の ACI 仕様に準拠した引数パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    parser = argparse.ArgumentParser(description="DADAプロセス 変更影響範囲解析・凍結違反検知 CLI (dada_impact.py)")
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name in ("analyze", "check"):
        p = sub.add_parser(cmd_name)
        p.add_argument("--ids", nargs="+", required=True, help="起点 REQ-ID または UNIT-ID（複数指定可）")
        p.add_argument("--root", default=".", help="リポジトリルート（既定: .）")
        p.add_argument("--format", dest="out_format", default="markdown", choices=["markdown", "json"])
        p.add_argument("--summary", action="store_true")
        if cmd_name == "check":
            p.add_argument("--changed-files", nargs="+", default=None, help="変更済みファイル一覧")
            p.add_argument("--git-diff", action="store_true", help="git diff --name-only から変更一覧を取得する")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：終了コード (0=違反なし, 1=凍結範囲違反あり, 2=エラー)
    引数：argv (Optional[List[str]])
    関数の概要：analyze / check を実行し結果出力・終了コードを返す。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[ERROR] 指定されたルートディレクトリが存在しません: {root}", file=sys.stderr)
        return 2

    try:
        if args.command == "check" and not args.changed_files and not args.git_diff:
            raise ImpactError("check では --changed-files または --git-diff の少なくとも一方を指定してください")
        analysis = analyze_impact(root, args.ids)
        violations: Optional[List[str]] = None
        if args.command == "check":
            changed = list(args.changed_files or [])
            if args.git_diff:
                changed.extend(_git_changed_files(root))
            violations = check_frozen_violations(root, analysis, changed)
    except ImpactError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    v_count = len(violations) if violations is not None else 0
    status_label = "VIOLATION" if v_count > 0 else "OK"
    summary_line = (
        f"DADA-IMPACT: {status_label} | units={len(analysis['impacted_units'])} | "
        f"tcs={len(analysis['impacted_tcs'])} | files={len(analysis['impacted_files'])} | "
        f"violations={v_count} | cycles={len(analysis['cycle_warnings'])}"
    )

    if args.summary:
        print(summary_line)
    elif args.out_format == "json":
        payload = dict(analysis)
        if violations is not None:
            payload["violations"] = violations
        payload["summary_line"] = summary_line
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(_render_markdown(analysis, violations))
        print("\n" + summary_line)

    return 1 if v_count > 0 else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
