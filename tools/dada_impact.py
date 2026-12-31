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
    UNIT-002 (REQ-003, REQ-004) / 互換: UNIT-007 (REQ-006) / v7.3.6: UNIT-013 (REQ-012), UNIT-019 (REQ-018)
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
import dada_regression  # noqa: E402


ID_TOKEN_RE = re.compile(r"\b(?:REQ|UNIT)-\d{1,4}\b")
EXTRACT_ID_RE = re.compile(r"^(?:REQ|UNIT|TC|EV)-\d{1,4}$")
EV_TOKEN_RE = re.compile(r"\bEV-\d{1,4}\b")
PATH_LIKE_RE = re.compile(r"[A-Za-z0-9_.\-/\\]+\.[A-Za-z0-9]{1,8}")
SHARED_GOV_EXACT_PREFIXES = (
    "docs/process/",
)
SHARED_GOV_PATTERNS = (
    re.compile(r"^docs/artifacts/(?:SW105|SWP6|SW205).*\.md$"),
    re.compile(r"^docs/artifacts/TM101.*\.md$"),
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
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003, REQ-004)
    """
    norm_start_ids = dada_regression._normalize_id_tokens(start_ids)
    if not norm_start_ids:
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
    for sid in norm_start_ids:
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

    # 順方向（依存先推移閉包）
    direct_deps: Set[str] = set()
    for su in seed_units:
        direct_deps.update(graph["deps"].get(su, []))

    forward_closure: Set[str] = set()
    fwd_queue = sorted(seed_units)
    fwd_seen = set(seed_units)
    while fwd_queue:
        curr = fwd_queue.pop(0)
        for nxt in graph["deps"].get(curr, []):
            forward_closure.add(nxt)
            if nxt not in fwd_seen:
                fwd_seen.add(nxt)
                fwd_queue.append(nxt)

    # 逆方向（上位依存元推移閉包: DAG合流を循環誤検知しない純粋到達探索）
    reverse_closure: Set[str] = set()
    rev_queue = sorted(seed_units)
    rev_seen = set(seed_units)
    while rev_queue:
        curr = rev_queue.pop(0)
        for parent in sorted(graph["rev_deps"].get(curr, set())):
            if parent not in seed_units:
                reverse_closure.add(parent)
            if parent not in rev_seen:
                rev_seen.add(parent)
                rev_queue.append(parent)

    impacted_units = sorted(seed_units | forward_closure | reverse_closure)

    # 影響サブグラフ上の 3 色 DFS による真の有向閉路検知（0=未訪問, 1=訪問中/GRAY, 2=訪問済/BLACK）
    cycle_warnings: List[str] = []
    color: Dict[str, int] = {u: 0 for u in impacted_units}
    stack: List[str] = []

    def _dfs_cycle(u: str) -> None:
        color[u] = 1
        stack.append(u)
        for nxt in graph["deps"].get(u, []):
            if nxt not in color:
                continue
            st = color[nxt]
            if st == 1:
                idx = stack.index(nxt)
                cycle_path = " -> ".join(stack[idx:] + [nxt])
                msg = f"循環依存を検出しました: {cycle_path}"
                if msg not in cycle_warnings:
                    cycle_warnings.append(msg)
            elif st == 0:
                _dfs_cycle(nxt)
        stack.pop()
        color[u] = 2

    for u in impacted_units:
        if color[u] == 0:
            _dfs_cycle(u)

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
        "start_ids": norm_start_ids,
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


def _baseline_changed_files(root: Path, baseline_arg: Optional[str] = None) -> Tuple[List[str], str]:
    """
    関数名：_baseline_changed_files
    戻り値：(変更ファイル相対パス一覧, フォールバック注記)
    引数：root (Path), baseline_arg (Optional[str])
    関数の概要：git diff 失敗時に .regression_baseline.json の files（旧版は docs）ハッシュ比較で変更ファイルを特定する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-004)
    """
    try:
        bpath, baseline = dada_regression._load_baseline(root, baseline_arg)
    except dada_regression.RegressionError as exc:
        raise ImpactError(f"git diff 失敗かつベースライン比較も利用できません: {exc}") from exc

    rel_bpath = _norm_rel(str(bpath), root)
    base_files = baseline.get("files")
    if isinstance(base_files, dict):
        cur_files = dada_regression._collect_workspace_file_hashes(root, extra_excluded_rel={rel_bpath})
        all_paths = set(base_files.keys()) | set(cur_files.keys())
        changed = sorted(p for p in all_paths if base_files.get(p) != cur_files.get(p))
        return changed, f"[フォールバック] git diff 不可のためベースライン ({rel_bpath}) の files ハッシュ比較を使用"

    # 旧形式ベースライン互換フォールバック（docs の SHA-256 比較）
    cur_docs = dada_check.load_docs(root)
    cur_doc_hashes: Dict[str, str] = {}
    for doc_id in ("SW105", "SWP6", "SW205"):
        d = cur_docs.get(doc_id)
        if d is not None:
            cur_doc_hashes[d.rel] = dada_regression._extract_doc_snapshot(d, doc_id)["sha256"]
    base_docs = baseline.get("docs", {})
    changed_docs: List[str] = []
    for rel_p, snap in base_docs.items():
        if cur_doc_hashes.get(rel_p) != snap.get("sha256"):
            changed_docs.append(rel_p)
    for rel_p in cur_doc_hashes:
        if rel_p not in base_docs:
            changed_docs.append(rel_p)
    return sorted(set(changed_docs)), f"[フォールバック] git diff 不可かつ files 未記録のため docs ハッシュ比較を使用 ({rel_bpath})"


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


def _render_markdown(
    analysis: Dict[str, Any],
    violations: Optional[List[str]] = None,
    fallback_note: Optional[str] = None,
) -> str:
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
    ]
    if fallback_note:
        lines.append(f"- 差分取得方式: {fallback_note}")
    lines.extend([
        "",
        "## 影響・許可ファイル一覧",
    ])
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


def _extract_sw205_aci_sections(sw205: dada_check.Document, unit_ids: Set[str]) -> List[Dict[str, Any]]:
    """
    関数名：_extract_sw205_aci_sections
    戻り値：List[Dict[str, Any]] - 該当 UNIT-ID を参照する SW205 5章 ACI 節ブロック一覧
    引数：sw205 (dada_check.Document), unit_ids (Set[str])
    関数の概要：SW205 の `## 5.` 配下の `###` サブセクションから、指定 UNIT-ID を含む節を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-006)
    """
    if not unit_ids:
        return []
    in_sec5 = False
    current_title = ""
    current_start = 0
    current_lines: List[str] = []
    sections: List[Tuple[str, int, int, str]] = []

    for idx, ln in enumerate(sw205.lines, start=1):
        if sw205.kinds[idx - 1] == "text" and re.match(r"^##\s+5\.", ln):
            in_sec5 = True
            continue
        if in_sec5 and sw205.kinds[idx - 1] == "text" and re.match(r"^##\s+(?!5\.)\d+\.", ln):
            if current_title:
                sections.append((current_title, current_start, idx - 1, "\n".join(current_lines).strip()))
                current_title = ""
                current_lines = []
            in_sec5 = False
            continue
        if not in_sec5:
            continue
        if sw205.kinds[idx - 1] == "text" and ln.startswith("### "):
            if current_title:
                sections.append((current_title, current_start, idx - 1, "\n".join(current_lines).strip()))
            current_title = ln.strip()
            current_start = idx
            current_lines = [ln]
        elif current_title:
            current_lines.append(ln)

    if in_sec5 and current_title:
        sections.append((current_title, current_start, len(sw205.lines), "\n".join(current_lines).strip()))

    matched: List[Dict[str, Any]] = []
    for _title, s_ln, e_ln, body in sections:
        found_uids = sorted(dada_check.collect_ids(body, "UNIT") & unit_ids)
        for uid in found_uids:
            matched.append({
                "id": uid,
                "doc": "SW205",
                "kind": "ACI",
                "start_line": s_ln,
                "end_line": e_ln,
                "content": body,
            })
    return matched


def extract_id_blocks(
    root: Path,
    target_ids: List[str],
    doc_filter: Optional[List[str]] = None,
    with_impact: bool = False,
) -> Dict[str, Any]:
    """
    関数名：extract_id_blocks
    戻り値：Dict[str, Any] - 抽出ブロック一覧・解決済みID一覧・Markdown文字列・バイト数
    引数：root (Path), target_ids (List[str]), doc_filter (Optional[List[str]]), with_impact (bool)
    関数の概要：SW105 / SW205 / SWP6 の全体を読まず、指定された REQ/UNIT/TC/EV ブロックのみを抽出する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-006) / UNIT-002 (REQ-004)
    """
    norm_ids = dada_regression._normalize_id_tokens(target_ids)
    if not norm_ids:
        raise ImpactError("extract では --ids を 1 つ以上指定してください")
    for raw_id in norm_ids:
        if not EXTRACT_ID_RE.match(raw_id):
            raise ImpactError(f"不正な ID 書式です（REQ/UNIT/TC/EV-NNN 形式で指定してください）: {raw_id}")

    docs = dada_check.load_docs(root)
    if not docs:
        raise ImpactError("docs/artifacts 配下に開発文書（SW105 / SW205 / SWP6）が見つかりません")

    active_docs = set(doc_filter) if doc_filter else {"SW105", "SW205", "SWP6"}
    expanded_ids: Set[str] = set(norm_ids)
    if with_impact:
        seed_for_impact = [tid for tid in norm_ids if tid.startswith(("REQ-", "UNIT-"))]
        if seed_for_impact:
            imp = analyze_impact(root, seed_for_impact)
            expanded_ids.update(imp.get("impacted_reqs", []))
            expanded_ids.update(imp.get("impacted_units", []))
            expanded_ids.update(imp.get("impacted_tcs", []))
            expanded_ids.update(imp.get("impacted_evs", []))

    blocks: List[Dict[str, Any]] = []
    found_ids: Set[str] = set()

    # 1. SW105 から REQ ブロック抽出
    sw105 = docs.get("SW105")
    if sw105 is not None and "SW105" in active_docs:
        req_targets = {tid for tid in expanded_ids if tid.startswith("REQ-")}
        for blk in sw105.id_blocks("REQ"):
            rid = blk["id"]
            if rid not in req_targets:
                continue
            start_ln = int(blk["lineno"])
            raw_lines = [sw105.lines[start_ln - 1]] + [ln for _, ln in blk["lines"]]
            end_ln = blk["lines"][-1][0] if blk["lines"] else start_ln
            blocks.append({
                "id": rid,
                "doc": "SW105",
                "kind": "REQ",
                "start_line": start_ln,
                "end_line": end_ln,
                "content": "\n".join(raw_lines).strip(),
            })
            found_ids.add(rid)

    # 2. SW205 から UNIT ブロックおよび 5章 ACI 仕様節を抽出
    sw205 = docs.get("SW205")
    if sw205 is not None and "SW205" in active_docs:
        unit_targets = {tid for tid in expanded_ids if tid.startswith("UNIT-")}
        for blk in sw205.id_blocks("UNIT"):
            uid = blk["id"]
            if uid not in unit_targets:
                continue
            start_ln = int(blk["lineno"])
            raw_lines = [sw205.lines[start_ln - 1]] + [ln for _, ln in blk["lines"]]
            end_ln = blk["lines"][-1][0] if blk["lines"] else start_ln
            blocks.append({
                "id": uid,
                "doc": "SW205",
                "kind": "UNIT",
                "start_line": start_ln,
                "end_line": end_ln,
                "content": "\n".join(raw_lines).strip(),
            })
            found_ids.add(uid)
        for aci_blk in _extract_sw205_aci_sections(sw205, unit_targets):
            blocks.append(aci_blk)

    # 3. SWP6 から TC / EV の計画表・結果表行を抽出
    swp6 = docs.get("SWP6")
    if swp6 is not None and "SWP6" in active_docs:
        tc_targets = {tid for tid in expanded_ids if tid.startswith("TC-")}
        if tc_targets:
            for kind_label, tbl_fn in (("TC-PLAN", swp6.tc_table), ("TC-RESULT", swp6.result_tc_table)):
                header, rows = tbl_fn()
                if not header or not rows:
                    continue
                matched_rows = []
                for ln, cells in rows:
                    tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
                    if tids and tids[0] in tc_targets:
                        matched_rows.append((tids[0], ln, swp6.lines[ln - 1]))
                if matched_rows:
                    hdr_line = "| " + " | ".join(header) + " |"
                    sep_line = "| " + " | ".join(":---" for _ in header) + " |"
                    for tid, ln, raw_row in matched_rows:
                        blocks.append({
                            "id": tid,
                            "doc": "SWP6",
                            "kind": kind_label,
                            "start_line": ln,
                            "end_line": ln,
                            "content": "\n".join([hdr_line, sep_line, raw_row]),
                        })
                        found_ids.add(tid)

        ev_targets = {tid for tid in expanded_ids if tid.startswith("EV-")}
        if ev_targets:
            for kind_label, is_res in (("EV-PLAN", False), ("EV-RESULT", True)):
                header, rows = swp6.ev_table(result=is_res)
                if not header or not rows:
                    continue
                matched_rows = []
                for ln, cells in rows:
                    m_ev = EV_TOKEN_RE.search(cells[0]) if cells else None
                    if m_ev and m_ev.group(0) in ev_targets:
                        matched_rows.append((m_ev.group(0), ln, swp6.lines[ln - 1]))
                if matched_rows:
                    hdr_line = "| " + " | ".join(header) + " |"
                    sep_line = "| " + " | ".join(":---" for _ in header) + " |"
                    for evid, ln, raw_row in matched_rows:
                        blocks.append({
                            "id": evid,
                            "doc": "SWP6",
                            "kind": kind_label,
                            "start_line": ln,
                            "end_line": ln,
                            "content": "\n".join([hdr_line, sep_line, raw_row]),
                        })
                        found_ids.add(evid)

    missing_requested = [tid for tid in norm_ids if tid not in found_ids]
    if missing_requested:
        raise ImpactError(f"指定された ID が対象文書に見つかりません: {', '.join(missing_requested)}")

    resolved_ids = sorted(found_ids)
    md_lines = [
        "# DADA ID ブロック抽出結果 (dada_impact.py extract)",
        "",
        f"- 要求 ID: {', '.join(norm_ids)}",
        f"- 抽出 ID ({len(resolved_ids)} 件): {', '.join(resolved_ids)}",
        "",
    ]
    for blk in blocks:
        md_lines.append(f"### [{blk['doc']}:{blk['start_line']}-{blk['end_line']}] {blk['id']} ({blk['kind']})")
        md_lines.append(blk["content"])
        md_lines.append("")
    rendered_md = "\n".join(md_lines).rstrip() + "\n"

    return {
        "requested_ids": list(norm_ids),
        "resolved_ids": resolved_ids,
        "with_impact": bool(with_impact),
        "blocks": blocks,
        "markdown": rendered_md,
        "bytes": len(rendered_md.encode("utf-8")),
    }


def _detect_hub_units(
    graph: Dict[str, Any],
    total_reqs: int,
    hub_threshold: Optional[int] = None,
) -> Set[str]:
    """接続 REQ がしきい値以上のハブユニットを検知する（v7.3.6 UNIT-019）。"""
    hubs: Set[str] = set()
    unit_reqs: Dict[str, Set[str]] = graph.get("unit_reqs", {})
    for uid, reqs in unit_reqs.items():
        cnt = len(reqs)
        if hub_threshold is not None:
            if cnt >= hub_threshold:
                hubs.add(uid)
        elif total_reqs > 0 and cnt >= 4 and (cnt / total_reqs) >= 0.5:
            hubs.add(uid)
    return hubs


def _summarize_block_line(blk: Dict[str, Any]) -> str:
    """抽出ブロックから 1 行要約文字列を生成する（v7.3.6 UNIT-019）。"""
    content = blk.get("content", "")
    lines = [ln.strip() for ln in content.splitlines() if ln.strip() and not ln.strip().startswith("| :---")]
    if blk.get("doc") == "SWP6" and len(lines) >= 3:
        candidate = lines[2]
    elif lines:
        candidate = lines[0]
    else:
        candidate = ""
    candidate = re.sub(r"\s+", " ", candidate.replace("|", "\\|")).strip()
    if len(candidate) > 90:
        candidate = candidate[:87] + "..."
    return candidate


def _build_index_table(blocks: List[Dict[str, Any]], heading: str = "### 圧縮インデックス（ID・1 行要約）") -> str:
    """ブロック一覧を ID と 1 行要約の Markdown 表へ変換する（v7.3.6 UNIT-019）。"""
    if not blocks:
        return ""
    rows = [
        heading,
        "",
        "| ID | 文書 | 種別 | 行範囲 | 1 行要約 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for blk in blocks:
        rows.append(
            f"| `{blk['id']}` | {blk['doc']} | {blk['kind']} | {blk['start_line']}-{blk['end_line']} | {_summarize_block_line(blk)} |"
        )
    return "\n".join(rows) + "\n"


def build_change_packet(
    root: Path,
    target_ids: List[str],
    output_path: Optional[Path] = None,
    doc_filter: Optional[List[str]] = None,
    depth: str = "1",
    max_bytes: int = 40960,
    hub_threshold: Optional[int] = None,
) -> Dict[str, Any]:
    """変更セットの抽出スライスと凍結範囲ダイジェストをまとめた change_packet.md を生成する（v7.3.6 UNIT-013, UNIT-019）。"""
    import hashlib

    if depth not in ("1", "all"):
        raise ImpactError(f"--depth は 1 または all を指定してください: {depth}")
    if max_bytes <= 0:
        raise ImpactError(f"--max-bytes は正の整数を指定してください: {max_bytes}")
    if hub_threshold is not None and hub_threshold <= 0:
        raise ImpactError(f"--hub-threshold は正の整数を指定してください: {hub_threshold}")

    ext_res = extract_id_blocks(root=root, target_ids=target_ids, doc_filter=doc_filter, with_impact=True)
    docs = dada_check.load_docs(root)
    resolved_set = set(ext_res["resolved_ids"])
    sw105 = docs.get("SW105")
    sw205 = docs.get("SW205")
    total_reqs = len([b for b in sw105.id_blocks("REQ") if not b["id"].endswith("-EX")]) if sw105 is not None else 0
    hub_units: Set[str] = set()
    if sw205 is not None:
        graph = _parse_sw205_graph(sw205)
        hub_units = _detect_hub_units(graph, total_reqs, hub_threshold=hub_threshold)

    digest_rows: List[str] = []
    for doc_id, prefix in (("SW105", "REQ"), ("SWP6", "TC"), ("SW205", "UNIT")):
        doc = docs.get(doc_id)
        if doc is None:
            continue
        raw_bytes = doc.path.read_bytes()
        sha12 = hashlib.sha256(raw_bytes).hexdigest()[:12]
        line_cnt = len(doc.lines)
        if prefix == "TC":
            _ph, rows = doc.tc_table()
            all_ids = {
                dada_check.normalize_id_list(cells[0], "TC")[0]
                for _ln, cells in rows
                if dada_check.normalize_id_list(cells[0], "TC")
                and not dada_check.normalize_id_list(cells[0], "TC")[0].endswith("-EX")
            }
        else:
            all_ids = {b["id"] for b in doc.id_blocks(prefix) if not b["id"].endswith("-EX")}
        frozen_cnt = len(all_ids - resolved_set)
        digest_rows.append(f"| `{doc.rel}` | {line_cnt} 行 | {frozen_cnt} 件 | `{sha12}` |")

    out_file = output_path if output_path is not None else (root / "docs" / "process" / "change_packet.md")
    if not out_file.is_absolute():
        out_file = root / out_file

    allowed_files: List[str] = []
    direct_ids: Set[str] = set(ext_res["requested_ids"])
    seed_ru = [tid for tid in target_ids if tid.startswith(("REQ-", "UNIT-"))]
    if seed_ru:
        try:
            imp = analyze_impact(root, seed_ru)
            allowed_files = sorted(imp.get("impacted_files", []))
            direct_ids.update(imp.get("seed_units", []))
            direct_ids.update(imp.get("direct_dependencies", []))
        except ImpactError:
            allowed_files = []

    # depth=="1" かつハブユニットが存在する場合は、直接対象外のハブ経由波及先をインデックス表へ圧縮する
    all_blocks = list(ext_res["blocks"])
    hub_compressed = False
    if depth == "1" and hub_units and (set(ext_res["resolved_ids"]) & hub_units):
        full_blocks: List[Dict[str, Any]] = []
        comp_blocks: List[Dict[str, Any]] = []
        for blk in all_blocks:
            if blk["id"] in direct_ids or blk["id"] in hub_units:
                full_blocks.append(blk)
            else:
                comp_blocks.append(blk)
        if comp_blocks:
            hub_compressed = True
            slice_parts = [
                "# DADA ID ブロック抽出結果 (dada_impact.py extract)",
                "",
                f"- 要求 ID: {', '.join(ext_res['requested_ids'])}",
                f"- 抽出 ID ({len(ext_res['resolved_ids'])} 件): {', '.join(ext_res['resolved_ids'])}",
                f"- ハブユニット検知（圧縮対象）: {', '.join(sorted(hub_units & set(ext_res['resolved_ids'])))}",
                "",
            ]
            for blk in full_blocks:
                slice_parts.append(f"### [{blk['doc']}:{blk['start_line']}-{blk['end_line']}] {blk['id']} ({blk['kind']})")
                slice_parts.append(blk["content"])
                slice_parts.append("")
            slice_parts.append(_build_index_table(comp_blocks, heading="### ハブ経由波及先インデックス（depth=1 圧縮）"))
            slice_md = "\n".join(slice_parts).rstrip() + "\n"
        else:
            slice_md = ext_res["markdown"]
    else:
        slice_md = ext_res["markdown"]

    def _assemble(body_md: str, truncated: bool, orig_bytes: int, red_pct: float) -> str:
        meta_lines = [
            "# 差分変更パケット (Change Packet / UNIT-013, UNIT-019)",
            "",
            f"- **起点 ID**: {', '.join(ext_res['requested_ids'])}",
            f"- **展開済み変更セット ID**: {', '.join(ext_res['resolved_ids'])}",
            f"- **depth**: `{depth}` / **max-bytes**: `{max_bytes}` / **truncated**: `truncated={truncated}`"
            + (f" / **元サイズ**: `{orig_bytes} B` / **削減率**: `{red_pct:.1f}%`" if truncated or hub_compressed else ""),
            f"- **ハブユニット**: {', '.join(sorted(hub_units & set(ext_res['resolved_ids']))) or 'なし'}",
            f"- **許可ファイル一覧**: {', '.join(f'`{f}`' for f in allowed_files) if allowed_files else '（なし / 共有管理文書のみ）'}",
            "",
            "## 凍結範囲ダイジェスト",
            "",
            "| 文書パス | 行数 | 凍結 ID 件数 | SHA-256（先頭 12 桁） |",
            "| :--- | :--- | :--- | :--- |",
            *digest_rows,
            "",
            "## 抽出仕様スライス",
            "",
            body_md,
            "",
        ]
        return "\n".join(meta_lines)

    full_uncompressed_bytes = len(_assemble(ext_res["markdown"], False, 0, 0.0).encode("utf-8"))
    packet_md = _assemble(slice_md, False, full_uncompressed_bytes, 0.0)
    cur_bytes = len(packet_md.encode("utf-8"))
    truncated = False
    reduction_pct = (
        ((full_uncompressed_bytes - cur_bytes) / full_uncompressed_bytes) * 100.0
        if full_uncompressed_bytes > 0 else 0.0
    )

    if cur_bytes > max_bytes:
        truncated = True
        digest_body = _build_index_table(all_blocks, heading="### 上限超過ダイジェスト（ID・1 行要約）")
        draft_md = _assemble(digest_body, True, full_uncompressed_bytes, 0.0)
        draft_bytes = len(draft_md.encode("utf-8"))
        reduction_pct = (
            ((full_uncompressed_bytes - draft_bytes) / full_uncompressed_bytes) * 100.0
            if full_uncompressed_bytes > 0 else 0.0
        )
        packet_md = _assemble(digest_body, True, full_uncompressed_bytes, reduction_pct)
        cur_bytes = len(packet_md.encode("utf-8"))
    elif hub_compressed:
        packet_md = _assemble(slice_md, False, full_uncompressed_bytes, reduction_pct)
        cur_bytes = len(packet_md.encode("utf-8"))

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(packet_md, encoding="utf-8", newline="\n")
    try:
        rel_p = out_file.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel_p = out_file.name
    return {
        "packet_path": rel_p,
        "requested_ids": ext_res["requested_ids"],
        "resolved_ids": ext_res["resolved_ids"],
        "blocks": len(all_blocks),
        "bytes": cur_bytes,
        "original_bytes": full_uncompressed_bytes,
        "reduction_pct": round(reduction_pct, 1),
        "depth": depth,
        "max_bytes": max_bytes,
        "truncated": truncated,
        "hub_units": sorted(hub_units & set(ext_res["resolved_ids"])),
        "markdown": packet_md,
    }


def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：ArgumentParser
    引数：なし
    関数の概要：SW205 5.2節・5.3節の ACI 仕様に準拠した引数パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-006) / 互換: UNIT-002
    """
    parser = argparse.ArgumentParser(description="DADAプロセス 変更影響範囲解析・凍結違反検知・ID抽出 CLI (dada_impact.py)")
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name in ("analyze", "check"):
        p = sub.add_parser(cmd_name)
        p.add_argument("--ids", nargs="+", required=True, help="起点 REQ-ID または UNIT-ID（複数指定可）")
        p.add_argument("--root", default=".", help="リポジトリルート（既定: .）")
        p.add_argument("--format", dest="out_format", default="markdown", choices=["markdown", "json"])
        p.add_argument("--summary", action="store_true")
        if cmd_name == "check":
            p.add_argument("--changed-files", nargs="+", default=None, help="変更済みファイル一覧")
            p.add_argument("--git-diff", action="store_true", help="git diff --name-only（失敗時はベースラインハッシュ比較）から変更一覧を取得する")
            p.add_argument("--baseline", default=None, help="git diff 失敗時フォールバック用のベースラインJSONパス")

    p_ext = sub.add_parser("extract")
    p_ext.add_argument("--ids", nargs="+", required=True, help="抽出対象 REQ-ID / UNIT-ID / TC-ID / EV-ID（複数指定可）")
    p_ext.add_argument("--root", default=".", help="リポジトリルート（既定: .）")
    p_ext.add_argument("--docs", nargs="+", default=None, choices=["SW105", "SW205", "SWP6"], help="抽出対象文書を限定する")
    p_ext.add_argument("--with-impact", action="store_true", help="影響推移閉包上の関連 ID も併せて抽出する")
    p_ext.add_argument("--packet", nargs="?", const="docs/process/change_packet.md", default=None,
                       help="変更スライスと凍結範囲ダイジェストをまとめた変更パケットを出力する（既定: docs/process/change_packet.md）")
    p_ext.add_argument("--depth", choices=["1", "all"], default="1",
                       help="change_packet 展開深度（既定: 1=ハブ経由圧縮, all=全展開）")
    p_ext.add_argument("--max-bytes", dest="max_bytes", type=int, default=40960,
                       help="change_packet 上限バイト数（既定: 40960）")
    p_ext.add_argument("--hub-threshold", dest="hub_threshold", type=int, default=None,
                       help="ハブユニット判定の接続 REQ 件数しきい値（未指定時は全体の50%%以上かつ4件以上）")
    p_ext.add_argument("--format", dest="out_format", default="markdown", choices=["markdown", "json"])
    p_ext.add_argument("--summary", action="store_true")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：終了コード (0=違反なし/成功, 1=凍結範囲違反あり, 2=エラー)
    引数：argv (Optional[List[str]])
    関数の概要：analyze / check / extract を実行し結果出力・終了コードを返す。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-006) / 互換: UNIT-002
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

    if args.command == "extract":
        if args.packet is not None:
            try:
                pkt = build_change_packet(
                    root=root,
                    target_ids=args.ids,
                    output_path=Path(args.packet),
                    doc_filter=args.docs,
                    depth=args.depth,
                    max_bytes=args.max_bytes,
                    hub_threshold=args.hub_threshold,
                )
            except ImpactError as exc:
                print(f"[ERROR] {exc}", file=sys.stderr)
                return 2
            summary_line = (
                f"DADA-IMPACT-PACKET: OK | path={pkt['packet_path']} | "
                f"ids={len(pkt['resolved_ids'])} | blocks={pkt['blocks']} | bytes={pkt['bytes']} | "
                f"depth={pkt['depth']} | truncated={pkt['truncated']} | reduction={pkt['reduction_pct']}%"
            )
            if args.summary:
                print(summary_line)
            elif args.out_format == "json":
                payload = dict(pkt)
                payload["summary_line"] = summary_line
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                print(summary_line)
            return 0
        try:
            ext_res = extract_id_blocks(
                root=root,
                target_ids=args.ids,
                doc_filter=args.docs,
                with_impact=args.with_impact,
            )
        except ImpactError as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 2

        summary_line = (
            f"DADA-IMPACT-EXTRACT: OK | ids={len(ext_res['resolved_ids'])} | "
            f"blocks={len(ext_res['blocks'])} | bytes={ext_res['bytes']}"
        )
        if args.summary:
            print(summary_line)
        elif args.out_format == "json":
            payload = dict(ext_res)
            payload["summary_line"] = summary_line
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(ext_res["markdown"])
            print(summary_line)
        return 0

    try:
        if args.command == "check" and not args.changed_files and not args.git_diff:
            raise ImpactError("check では --changed-files または --git-diff の少なくとも一方を指定してください")
        analysis = analyze_impact(root, args.ids)
        violations: Optional[List[str]] = None
        fallback_note: Optional[str] = None
        if args.command == "check":
            changed = list(args.changed_files or [])
            if args.git_diff:
                try:
                    changed.extend(_git_changed_files(root))
                except ImpactError:
                    fb_changed, fallback_note = _baseline_changed_files(root, args.baseline)
                    changed.extend(fb_changed)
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
        + (" | fallback=baseline" if fallback_note else "")
    )

    if args.summary:
        print(summary_line)
    elif args.out_format == "json":
        payload = dict(analysis)
        if violations is not None:
            payload["violations"] = violations
        if fallback_note:
            payload["fallback_note"] = fallback_note
        payload["summary_line"] = summary_line
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(_render_markdown(analysis, violations, fallback_note=fallback_note))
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
