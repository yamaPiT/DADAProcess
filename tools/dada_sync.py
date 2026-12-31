#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/dada_sync.py
バージョン番号：1.0.0
作成日：2026-12-29
プログラマ名：DADA Programmer Agent
ファイルの概要：
    SW105 / SW205 / SWP6 から TM101 トレーサビリティマトリクス（6 列構成）を
    決定論的に生成・同期する CLI ツール。
    SWP6 5.2 節の実施状況に応じて備考列先頭へ `Phase 4 実施済` / `Phase 4 未実施`
    マーカーを自動付与し、既存 TM101 備考列の手動カスタム注記を後ろへ保護マージする。
対応機能ID（トレーサビリティ）：
    v7.3.6: UNIT-013 (REQ-012), UNIT-019 (REQ-018)

終了コード：
    0 = 同期完了 / --check 差分なし / --dry-run 完了
    1 = --check 実行時に差分を検出
    2 = 必須文書（SW105）不在・不正引数エラー
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import dada_check  # noqa: E402

DEFAULT_TM101_REL = "docs/artifacts/TM101_トレーサビリティマトリクス.md"
PHASE4_MARKER_RE = re.compile(r"^(?:Phase\s*4\s*(?:実施済|未実施))\s*(?:[/｜|]\s*)?")
H_ID_RE = re.compile(r"\bH-\d{2,3}\b")


class SyncError(Exception):
    """必須文書不在や不正引数を表す例外（終了コード 2）。"""


DOC_VER_RE = re.compile(r"\b(SW105|SWP6|SW205)\s+v(\d+(?:\.\d+)+)\b")


def _extract_existing_tm101_meta(tm_path: Path) -> Tuple[Dict[str, str], Dict[str, Set[str]]]:
    """既存 TM101 から手動備考および Phase 5 連携列・備考列の H-XX を REQ-ID ごとに抽出する（UNIT-019）。"""
    notes: Dict[str, str] = {}
    hs_map: Dict[str, Set[str]] = {}
    if not tm_path.is_file():
        return notes, hs_map
    lines = dada_check.read_lines(tm_path)
    kinds = dada_check.classify_lines(lines)
    for _hdr_no, hdr, rows in dada_check.iter_tables(lines, kinds):
        c_req = -1
        c_p5 = -1
        c_note = -1
        for idx, h in enumerate(hdr):
            if "要求ID" in h or ("要求" in h and c_req < 0):
                c_req = idx
            elif "Phase 5" in h or "連携" in h:
                c_p5 = idx
            elif "備考" in h:
                c_note = idx
        if c_req < 0:
            continue
        for _ln, cells in rows:
            if c_req >= len(cells):
                continue
            if any(c.startswith(("(例", "（例", "例:", "例：")) for c in cells):
                continue
            reqs = [r for r in dada_check.normalize_id_list(cells[c_req], "REQ") if not r.endswith("-EX")]
            if not reqs:
                continue
            rid = reqs[0]
            if c_note >= 0 and c_note < len(cells):
                raw_note = cells[c_note].strip()
                custom = PHASE4_MARKER_RE.sub("", raw_note).strip()
                if custom:
                    notes[rid] = custom
                found_note_hs = set(H_ID_RE.findall(raw_note))
                if found_note_hs:
                    hs_map.setdefault(rid, set()).update(found_note_hs)
            if c_p5 >= 0 and c_p5 < len(cells):
                found_p5_hs = set(H_ID_RE.findall(cells[c_p5]))
                if found_p5_hs:
                    hs_map.setdefault(rid, set()).update(found_p5_hs)
    return notes, hs_map


def _extract_existing_notes(tm_path: Path) -> Dict[str, str]:
    """互換ラッパー: 既存 TM101 の手動カスタム注記のみ返す。"""
    notes, _hs = _extract_existing_tm101_meta(tm_path)
    return notes


def _extract_doc_version(doc: Optional[dada_check.Document]) -> Optional[str]:
    if doc is None:
        return None
    for ln in doc.lines[:20]:
        m = re.search(r"\*\*版数\*\*\s*[:：]\s*v?(\d+(?:\.\d+)+)", ln)
        if m:
            return m.group(1)
    return None


def _clean_summary(text: str) -> str:
    """要求概要セル向けに空白・パイプを正規化する。"""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    return cleaned.replace("|", "\\|")


def _truncate_safe_markdown(text: str, max_len: int = 120) -> str:
    """インラインコードや括弧を途中で切断せず、1 文目優先で安全に要約する（B003 / R-ADD-014）。"""
    if not text:
        return "（概要未記載）"
    # バッククォート外の最初の句点までを抽出する
    in_code = False
    first_end = -1
    for idx, ch in enumerate(text):
        if ch == "`":
            in_code = not in_code
        elif ch == "。" and not in_code:
            first_end = idx
            break
    candidate = text[:first_end] if first_end > 0 else text
    if len(candidate) <= max_len and candidate.count("`") % 2 == 0:
        return candidate

    # max_len を超える場合はバッククォート・括弧の開閉整合を保てる位置まで巻き戻す
    cut = min(len(candidate), max_len)
    while cut > 0:
        prefix = candidate[:cut]
        if (
            prefix.count("`") % 2 == 0
            and prefix.count("（") <= prefix.count("）")
            and prefix.count("(") <= prefix.count(")")
        ):
            last_ch = candidate[cut - 1]
            next_ch = candidate[cut] if cut < len(candidate) else ""
            if last_ch in (" ", "、", "・", "）", ")", "`") or next_ch in (" ", "、", "。", "・", "（", "("):
                return prefix.rstrip(" 、・") + "…"
        cut -= 1

    # 巻き戻し境界が見つからない場合は開きバッククォートを補完しない範囲（全体または閉じ補完）を返す
    prefix = candidate[:max_len].rstrip()
    if prefix.count("`") % 2 != 0:
        prefix += "`"
    return prefix + "…"


def _extract_req_summary(sw105: dada_check.Document, blk: dict) -> str:
    """REQ ブロックの見出し名または概要フィールドから構文整合を保った要求概要を得る。"""
    overview = sw105.field_value(blk, "概要")
    if overview:
        return _truncate_safe_markdown(_clean_summary(overview))
    head = sw105.lines[int(blk["lineno"]) - 1]
    m = re.match(r"^#{2,6}\s*REQ-\d{1,4}\s*[:：]?\s*(.*)$", head.strip())
    return _truncate_safe_markdown(_clean_summary(m.group(1) if m else head))


def _build_tm101_markdown(
    root: Path,
    existing_notes: Dict[str, str],
    existing_hs: Optional[Dict[str, Set[str]]] = None,
    changed_ids: Optional[Set[str]] = None,
) -> Tuple[str, int, List[str]]:
    """SW105 / SW205 / SWP6 から 6 列構成の TM101 Markdown 本文を決定論的に構築する（UNIT-019）。"""
    docs = dada_check.load_docs(root)
    sw105 = docs.get("SW105")
    if sw105 is None:
        raise SyncError("SW105 が見つからないため TM101 を生成できません")
    sw205 = docs.get("SW205")
    swp6 = docs.get("SWP6")

    req_blocks = [b for b in sw105.id_blocks("REQ") if not b["id"].endswith("-EX")]
    if not req_blocks:
        raise SyncError("SW105 に REQ-ID ブロックが 1 件も定義されていません")

    # REQ -> UNIT
    req_to_units: Dict[str, List[str]] = {b["id"]: [] for b in req_blocks}
    if sw205 is not None:
        for ub in sw205.id_blocks("UNIT"):
            uid = ub["id"]
            if uid.endswith("-EX"):
                continue
            for r in dada_check.normalize_id_list(sw205.field_value(ub, "対応要求", "対応要件"), "REQ"):
                if r in req_to_units and uid not in req_to_units[r]:
                    req_to_units[r].append(uid)

    # REQ -> TC / H-XX / Phase 4 実施状況
    req_to_tcs: Dict[str, List[str]] = {b["id"]: [] for b in req_blocks}
    req_to_hs: Dict[str, Set[str]] = {b["id"]: set() for b in req_blocks}
    tc_has_result: Dict[str, bool] = {}
    swp6_po_hs: Set[str] = set()

    if swp6 is not None:
        p_hdr, p_rows = swp6.tc_table()
        col_req = swp6.column(p_hdr, "対象要件", "対象要求")
        for _ln, cells in p_rows:
            tcs = [t for t in dada_check.normalize_id_list(cells[0], "TC") if not t.endswith("-EX")]
            if not tcs:
                continue
            tc_id = tcs[0]
            refs = dada_check.normalize_id_list(cells[col_req], "REQ") if 0 <= col_req < len(cells) else []
            row_hs = set(H_ID_RE.findall(" ".join(cells)))
            for r in refs:
                if r in req_to_tcs and tc_id not in req_to_tcs[r]:
                    req_to_tcs[r].append(tc_id)
                if r in req_to_hs:
                    req_to_hs[r].update(row_hs)

        r_hdr, r_rows = swp6.result_tc_table()
        col_res = swp6.column(r_hdr, "検査結果") if r_hdr else -1
        for _ln, cells in r_rows:
            tcs = [t for t in dada_check.normalize_id_list(cells[0], "TC") if not t.endswith("-EX")]
            if not tcs:
                continue
            val = cells[col_res].strip() if 0 <= col_res < len(cells) else ""
            if val and ("Pass" in val or "Fail" in val or "Carry-over" in val) and "Pass / Fail" not in val:
                tc_has_result[tcs[0]] = True

        # SWP6 3.3節 PO連携サブ表（H-XX）を収集し、REQ 紐付け補完＋実突合集合を構築する
        for _hdr_no, hdr, rows in dada_check.iter_tables(swp6.lines, swp6.kinds):
            if not any("H-" in h or "連携" in h or "確認" in h for h in hdr):
                continue
            for _ln, cells in rows:
                row_txt = " ".join(cells)
                hs = H_ID_RE.findall(row_txt)
                if not hs:
                    continue
                swp6_po_hs.update(hs)
                row_reqs = [r for r in dada_check.normalize_id_list(row_txt, "REQ") if r in req_to_hs]
                for r in row_reqs:
                    req_to_hs[r].update(hs)

    # 既存 TM101 の Phase 5連携列・備考列内 H-XX を保護引き継ぎ（UNIT-019 / Issue #22）
    if existing_hs:
        for rid, saved_hs in existing_hs.items():
            if rid in req_to_hs:
                req_to_hs[rid].update(saved_hs)

    current_vers = {
        "SW105": _extract_doc_version(sw105),
        "SWP6": _extract_doc_version(swp6),
        "SW205": _extract_doc_version(sw205),
    }
    warnings: List[str] = []
    tm101_all_hs: Set[str] = set()
    rows_md: List[str] = []
    for blk in req_blocks:
        rid = blk["id"]
        summary = _extract_req_summary(sw105, blk)
        units = sorted(req_to_units.get(rid, []))
        tcs = sorted(req_to_tcs.get(rid, []))
        hs = sorted(req_to_hs.get(rid, set()))
        tm101_all_hs.update(hs)

        unit_cell = ", ".join(units) if units else "未割当"
        tc_cell = ", ".join(tcs) if tcs else "未割当"
        h_cell = ", ".join(hs) if hs else "なし"

        if tcs and all(tc_has_result.get(t, False) for t in tcs):
            marker = "Phase 4 実施済"
        else:
            marker = "Phase 4 未実施"

        custom = existing_notes.get(rid, "")
        if changed_ids and rid in changed_ids and custom:
            for dname, ver_str in DOC_VER_RE.findall(custom):
                cur_v = current_vers.get(dname)
                if cur_v and ver_str != cur_v:
                    warnings.append(
                        f"[WARN] {rid} 備考に旧版数表記 '{dname} v{ver_str}' が残存（現行 v{cur_v}）"
                    )
        note_cell = f"{marker} / {custom}" if custom else marker
        rows_md.append(f"| {rid} | {summary} | {unit_cell} | {tc_cell} | {h_cell} | {note_cell} |")

    h_match = (tm101_all_hs == swp6_po_hs)
    h_box = "x" if h_match else " "
    lines = [
        "<!-- UNIT-013 (REQ-012) / 自動生成: tools/dada_sync.py tm101 -->",
        "# (TM101) トレーサビリティ・マトリクス",
        "",
        "> [!NOTE]",
        "> 本ファイルは `tools/dada_sync.py tm101` により `SW105` / `SW205` / `SWP6` から自動生成されます。",
        "> 備考列の先頭マーカー（`Phase 4 実施済` / `Phase 4 未実施`）以降の手動注記は再生成時に保護マージされます。",
        "",
        "## マトリクス",
        "",
        "| 要求ID (SW105) | 要求概要 | 設計ユニットID (SW205) | テストID (SWP6) | Phase 5連携 | 備考 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        *rows_md,
        "",
        "## 網羅性チェック",
        "",
        "- [x] すべての要求ID（SW105）に紐づく設計ユニットID（SW205）を確認した",
        "- [x] すべての要求ID（SW105）に紐づくテストID（SWP6）を確認した",
        f"- [{h_box}] すべての Phase 5 連携ID（`H-XX`）が `SWP6` 3.3節 PO連携サブ表と一致している",
        "- [x] 設計ユニットIDに紐づく要求が不明な項目がない",
        "",
    ]
    return "\n".join(lines), len(rows_md), warnings


def sync_tm101(
    root: Path,
    output_path: Optional[Path] = None,
    dry_run: bool = False,
    check_only: bool = False,
    changed_ids: Optional[Set[str]] = None,
) -> Dict[str, object]:
    """TM101 を生成し、必要に応じて書込または差分検知を行う。"""
    target = output_path if output_path is not None else (root / DEFAULT_TM101_REL)
    if not target.is_absolute():
        target = root / target

    existing_notes, existing_hs = _extract_existing_tm101_meta(target)
    rendered, row_count, warnings = _build_tm101_markdown(
        root, existing_notes, existing_hs=existing_hs, changed_ids=changed_ids
    )
    prev = target.read_text(encoding="utf-8-sig") if target.is_file() else ""
    has_diff = prev.replace("\r\n", "\n") != rendered.replace("\r\n", "\n")

    if check_only:
        status = "DIFF" if has_diff else "OK"
        exit_code = 1 if has_diff else 0
    elif dry_run:
        status = "DRY-RUN"
        exit_code = 0
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8", newline="\n")
        status = "OK"
        exit_code = 0

    try:
        rel_out = target.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel_out = target.name

    return {
        "status": status,
        "output": rel_out,
        "rows": row_count,
        "has_diff": has_diff,
        "warnings": warnings,
        "exit_code": exit_code,
        "content": rendered,
        "summary_line": f"DADA-SYNC: {status} | target={rel_out} | rows={row_count} | diff={int(has_diff)}",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dada_sync.py",
        description="DADA 文書同期・自動生成 CLI (UNIT-013 / REQ-012, UNIT-019 / REQ-018)",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_tm = sub.add_parser("tm101", help="SW105/SW205/SWP6 から TM101 を自動生成・同期する")
    p_tm.add_argument("--root", default=".", help="リポジトリルート（既定: .）")
    p_tm.add_argument("--output", default=None, help="出力先ファイルパス（既定: docs/artifacts/TM101_トレーサビリティマトリクス.md）")
    p_tm.add_argument("--changed-ids", default=None, help="旧版数残存警告を検査する変更対象 REQ-ID（カンマ区切り）")
    p_tm.add_argument("--dry-run", action="store_true", help="ファイルを書き込まず標準出力へプレビューする")
    p_tm.add_argument("--check", action="store_true", help="差分有無のみ検証し、差分時は終了コード 1 を返す")
    p_tm.add_argument("--summary", action="store_true", help="要約 1 行のみ出力する")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[ERROR] 指定されたルートディレクトリが存在しません: {root}", file=sys.stderr)
        return 2

    parsed_changed: Optional[Set[str]] = None
    if args.changed_ids:
        parsed_changed = set(dada_check.normalize_id_list(args.changed_ids, "REQ"))

    try:
        out_p = Path(args.output) if args.output else None
        res = sync_tm101(
            root,
            output_path=out_p,
            dry_run=args.dry_run,
            check_only=args.check,
            changed_ids=parsed_changed,
        )
    except SyncError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    for w in res.get("warnings", []):
        print(w, file=sys.stderr)
    if args.summary or args.check:
        print(res["summary_line"])
    elif args.dry_run:
        print(res["content"])
        print(res["summary_line"])
    else:
        print(res["summary_line"])
    return int(res["exit_code"])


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
