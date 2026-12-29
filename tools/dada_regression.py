#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/dada_regression.py
バージョン番号：1.0.0
作成日：2026-11-30
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.0 の文書デグレード・回帰ベースライン検証 CLI（旧v7.1 UNIT-003）。
    snapshot で SW105 / SWP6 / SW205 の ID ブロック署名および前版テスト・評価ベースラインを保存し、
    verify-docs で凍結ブロック改変・無断削除・省略マーカー・廃止済みID別名義再登録・
    変更ID内数値/否定語減少を検出する。verify-tests で自動テスト件数非減少・skip排除・
    Carry-over 厳格資格を検証する。UTF-8 BOM 読込許容／BOM なし書込・外部通信なし。
対応機能ID（トレーサビリティ）：
    UNIT-001 (REQ-004, REQ-006) / 互換: UNIT-003 (REQ-004, REQ-005) / v7.3.2: UNIT-005 (REQ-006) / v7.3.3: UNIT-003 (REQ-002) / v7.3.6: UNIT-012 (REQ-011), UNIT-014 (REQ-013)
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import dada_check  # noqa: E402


DEFAULT_BASELINE_REL = "docs/process/.regression_baseline.json"
VALID_SCALES: Tuple[str, ...] = ("minor", "major")
HASH_EXCLUDED_DIRS = frozenset({
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", ".style_snapshots", ".pytest_cache", ".mypy_cache", ".ruff_cache",
})
HASH_EXCLUDED_FILES = frozenset({".env", ".env.local", ".DS_Store"})
HASH_EXCLUDED_SUFFIXES = frozenset({".pyc", ".pyo"})
HASH_EXCLUDED_REL_PATHS = frozenset({
    "docs/process/.verify_cache.json",
    "docs/process/check_report.md",
    "docs/process/agent_def_check_report.md",
    "docs/process/phase4_evidence.json",
    "docs/process/change_packet.md",
    DEFAULT_BASELINE_REL,
})
DEPRECATED_TAG_RE = re.compile(r"[（(\[]\s*廃止[^\])）]*[\])）]|\[廃止[^\]]*\]")
OMISSION_PATTERNS = (
    re.compile(r"\.\.\.\s*省略\s*\.\.\."),
    re.compile(r"…\s*省略\s*…"),
    re.compile(r"以下同文"),
    re.compile(r"変更なし（中略）"),
    re.compile(r"（中略）|\(中略\)"),
    re.compile(r"省略のため記載せず"),
)
NUMBER_TOKEN_RE = re.compile(
    r"(?<![0-9A-Fa-f])\d+(?:[.,]\d+)?(?:\s*(?:%|秒|ms|bytes|B|件|回|文字|個|行|点))?(?![0-9A-Fa-f])"
)
NEGATION_TOKEN_RE = re.compile(
    r"しない|できない|禁止|不可|ではない|ないこと|なく|0件|0回|ゼロ|含まない|行わない|変更しない|返さない|認めない"
)
EV_LINE_RE = re.compile(r"\bEV-\d{1,4}\b")
UNITTEST_RAN_RE = re.compile(r"Ran\s+(\d+)\s+tests?\b")
UNITTEST_SKIP_RE = re.compile(r"\bskipped=(\d+)")
UNITTEST_FAIL_RE = re.compile(r"\b(?:failures|errors)=(\d+)")
UNITTEST_CASE_LINE_RE = re.compile(r"^(test_[A-Za-z0-9_]+)\s*\([^)]+\).*?\.\.\.\s*(ok|FAIL|ERROR|skipped.*)\s*$", re.IGNORECASE)


class RegressionError(Exception):
    """ベースライン・SWP6・eval_report 不在や構文不正（終了コード2）を表す例外。"""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    """ファイルの SHA-256 ハッシュを算出する（UNIT-001 / REQ-004）。"""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _normalize_id_tokens(raw_ids: Optional[Sequence[str]]) -> List[str]:
    """カンマ・スペース混在の ID トークン列を分割・重複排除（順序保持）して返す（UNIT-001 / REQ-004）。"""
    normalized: List[str] = []
    seen: Set[str] = set()
    for raw in raw_ids or []:
        for part in re.split(r"[,\s]+", str(raw).strip()):
            tok = part.strip()
            if tok and tok not in seen:
                seen.add(tok)
                normalized.append(tok)
    return normalized


def _collect_workspace_file_hashes(
    root: Path,
    extra_excluded_rel: Optional[Set[str]] = None,
) -> Dict[str, str]:
    """除外対象を省いたワークスペース内ファイルの相対パス→SHA-256辞書を返す（UNIT-001 / REQ-004）。"""
    resolved_root = root.resolve()
    excluded_rels = set(HASH_EXCLUDED_REL_PATHS)
    if extra_excluded_rel:
        excluded_rels.update(extra_excluded_rel)

    file_hashes: Dict[str, str] = {}
    for cur_dir, dirnames, filenames in os.walk(resolved_root):
        dirnames[:] = sorted(d for d in dirnames if d not in HASH_EXCLUDED_DIRS)
        cur_path = Path(cur_dir)
        for fname in sorted(filenames):
            if fname in HASH_EXCLUDED_FILES or Path(fname).suffix.lower() in HASH_EXCLUDED_SUFFIXES:
                continue
            fpath = cur_path / fname
            try:
                rel_p = fpath.relative_to(resolved_root).as_posix()
            except ValueError:
                continue
            if rel_p in excluded_rels:
                continue
            try:
                file_hashes[rel_p] = _sha256_file(fpath)
            except OSError:
                continue
    return file_hashes


def _normalize_title(heading_or_cell: str) -> Tuple[str, bool]:
    """
    関数名：_normalize_title
    戻り値：(正規化タイトル, 廃止表記有無)
    引数：heading_or_cell (str)
    関数の概要：見出しや表セルから番号・廃止タグを除いたタイトル名と [廃止 ...] 有無を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004)
    """
    raw = re.sub(r"^#{2,6}\s*", "", heading_or_cell or "").strip()
    is_dep = bool(DEPRECATED_TAG_RE.search(raw))
    no_dep = DEPRECATED_TAG_RE.sub("", raw).strip()
    # 先頭 ID-xxx: 部分を取り除く
    m = re.match(r"^(?:REQ|TC|EV|UNIT)-(?:\d{1,4})\s*[:：]?\s*(.*)$", no_dep)
    title = m.group(1).strip() if m else no_dep
    title = re.sub(r"\s+", " ", title)
    return title, is_dep


def _signature_features(text: str) -> Tuple[List[str], int]:
    """
    関数名：_signature_features
    戻り値：(正規化数値トークン一覧, 否定表現出現数)
    引数：text (str)
    関数の概要：数値・単位および否定表現の出現を抽出し、変更ID内の削除・弱化警告に用いる。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004)
    """
    nums = [re.sub(r"\s+", "", n) for n in NUMBER_TOKEN_RE.findall(text)]
    # ID番号そのもの (REQ-001 -> 001 等) を除く
    id_nums: Set[str] = set()
    for m in re.finditer(r"\b(?:REQ|TC|EV|UNIT)-(\d{1,4})\b", text):
        id_nums.add(m.group(1))
    filtered_nums = [n for n in nums if n not in id_nums]
    neg_count = len(NEGATION_TOKEN_RE.findall(text))
    return filtered_nums, neg_count


def _extract_doc_snapshot(doc: dada_check.Document, doc_id: str) -> Dict[str, Any]:
    """
    関数名：_extract_doc_snapshot
    戻り値：Dict[str, Any] - sha256, ids, deleted_ids を持つスナップショット辞書
    引数：doc (dada_check.Document), doc_id (str)
    関数の概要：SW105 / SWP6 / SW205 から ID ブロック／表行を抽出し署名と特徴量を計算する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004)
    """
    ids: Dict[str, Dict[str, Any]] = {}
    deleted_ids: List[str] = []

    if doc_id in ("SW105", "SW205"):
        kind = "REQ" if doc_id == "SW105" else "UNIT"
        for blk in doc.id_blocks(kind):
            bid = blk["id"]
            if bid.endswith("-EX"):
                continue
            heading_line = doc.lines[blk["lineno"] - 1].strip() if blk.get("lineno") else bid
            body_lines = [heading_line] + [ln.rstrip() for _no, ln in blk["lines"]]
            body_text = "\n".join(body_lines).strip()
            title, head_dep = _normalize_title(heading_line)
            is_dep = head_dep or bool(DEPRECATED_TAG_RE.search(body_text))
            nums, negs = _signature_features(body_text)
            ids[bid] = {
                "sha256": _sha256(body_text),
                "heading": title,
                "numbers": nums,
                "negations": negs,
                "text": body_text,
                "deprecated": is_dep,
            }
            if is_dep and bid not in deleted_ids:
                deleted_ids.append(bid)
    elif doc_id == "SWP6":
        _h, tc_rows = doc.tc_table()
        for _ln, cells in tc_rows:
            tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
            if not tids or tids[0].endswith("-EX"):
                continue
            tid = tids[0]
            norm_row = " | ".join(c.strip() for c in cells)
            title, row_dep = _normalize_title(cells[2] if len(cells) > 2 else norm_row)
            is_dep = row_dep or bool(DEPRECATED_TAG_RE.search(norm_row))
            nums, negs = _signature_features(norm_row)
            ids[tid] = {
                "sha256": _sha256(norm_row),
                "heading": title,
                "numbers": nums,
                "negations": negs,
                "text": norm_row,
                "deprecated": is_dep,
            }
            if is_dep and tid not in deleted_ids:
                deleted_ids.append(tid)

        _eh, ev_rows = doc.ev_table(result=False)
        for _ln, cells in ev_rows:
            if not cells:
                continue
            m = EV_LINE_RE.search(cells[0])
            if not m or cells[0].endswith("-EX"):
                continue
            eid = m.group(0)
            norm_row = " | ".join(c.strip() for c in cells)
            title, row_dep = _normalize_title(cells[1] if len(cells) > 1 else norm_row)
            is_dep = row_dep or bool(DEPRECATED_TAG_RE.search(norm_row))
            nums, negs = _signature_features(norm_row)
            ids[eid] = {
                "sha256": _sha256(norm_row),
                "heading": title,
                "numbers": nums,
                "negations": negs,
                "text": norm_row,
                "deprecated": is_dep,
            }
            if is_dep and eid not in deleted_ids:
                deleted_ids.append(eid)

    full_norm = "\n".join(ln.rstrip() for ln in doc.lines).strip()
    return {
        "sha256": _sha256(full_norm),
        "ids": ids,
        "deleted_ids": deleted_ids,
    }


def _parse_test_output_text(output_text: str) -> Dict[str, Any]:
    """
    関数名：_parse_test_output_text
    戻り値：Dict[str, Any] - total, skipped, failed, passed_ids を含む辞書
    引数：output_text (str) - JSON または unittest -v 標準出力テキスト
    関数の概要：単体テスト実行結果テキスト（JSON または unittest -v）から件数と個別合否を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-005)
    """
    stripped = (output_text or "").strip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(stripped)
            return {
                "total": int(obj.get("total", 0)),
                "skipped": int(obj.get("skipped", 0)),
                "failed": int(obj.get("failed", 0)),
                "passed_ids": list(obj.get("passed_ids", [])),
            }
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            raise RegressionError(f"テスト結果 JSON の解析に失敗しました: {exc}") from exc

    ran_matches = UNITTEST_RAN_RE.findall(output_text)
    total = int(ran_matches[-1]) if ran_matches else 0
    skipped = sum(int(x) for x in UNITTEST_SKIP_RE.findall(output_text))
    failed = sum(int(x) for x in UNITTEST_FAIL_RE.findall(output_text))
    passed_ids: List[str] = []
    for line in output_text.splitlines():
        m = UNITTEST_CASE_LINE_RE.match(line.strip())
        if m:
            tname, status = m.group(1), m.group(2).lower()
            if status == "ok":
                passed_ids.append(tname)
            elif status.startswith("skipped"):
                if not UNITTEST_SKIP_RE.search(output_text):
                    skipped += 1
            else:
                if not UNITTEST_FAIL_RE.search(output_text):
                    failed += 1
    if total == 0 and passed_ids:
        total = len(passed_ids) + skipped + failed
    return {"total": total, "skipped": skipped, "failed": failed, "passed_ids": passed_ids}


def _run_local_test_cmd(root: Path, test_cmd: str) -> Dict[str, Any]:
    """
    関数名：_run_local_test_cmd
    戻り値：Dict[str, Any] - _parse_test_output_text の解析結果辞書
    引数：root (Path), test_cmd (str)
    関数の概要：指定されたテストコマンドをローカル実行し標準出力・標準エラーを結合して解析する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-005)
    """
    try:
        cmd_parts = shlex.split(test_cmd)
    except ValueError as exc:
        raise RegressionError(f"テストコマンドの解析に失敗しました: {test_cmd!r} ({exc})") from exc
    if not cmd_parts:
        raise RegressionError("テストコマンドが空です")
    try:
        # 子プロセスでの __pycache__ / .pyc 生成を抑止するため PYTHONDONTWRITEBYTECODE=1 を自動補完する
        child_env = dict(os.environ)
        child_env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
        proc = subprocess.run(
            cmd_parts,
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            env=child_env,
        )
    except OSError as exc:
        raise RegressionError(f"テストコマンドを実行できません: {test_cmd!r} ({exc})") from exc

    parsed = _parse_test_output_text(proc.stdout + "\n" + proc.stderr)
    if proc.returncode != 0 and parsed["failed"] == 0 and parsed["skipped"] == 0:
        parsed["failed"] = 1
    return parsed


def create_snapshot(
    root: Path,
    version: str,
    baseline_out: Optional[Path] = None,
    test_ids: Optional[List[str]] = None,
    test_cmd: Optional[str] = None,
) -> Dict[str, Any]:
    """
    関数名：create_snapshot
    戻り値：Dict[str, Any] - 作成されたベースライン辞書
    引数：root (Path), version (str), baseline_out (Optional[Path]), test_ids, test_cmd
    関数の概要：SW105・SWP6・SW205 と SWP6 5.2節・eval_report.md・単体テストからベースラインを構築し保存する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004, REQ-005)
    """
    docs = dada_check.load_docs(root)
    if not docs:
        raise RegressionError(f"開発文書 (SW105 / SWP6 / SW205) が見つかりません: {root / 'docs' / 'artifacts'}")

    doc_snapshots: Dict[str, Any] = {}
    for doc_id in ("SW105", "SWP6", "SW205"):
        doc = docs.get(doc_id)
        if doc is not None:
            doc_snapshots[doc.rel] = _extract_doc_snapshot(doc, doc_id)

    auto_tc_ids: List[str] = []
    manual_tc_ids: List[str] = []
    smoke_tc_ids: List[str] = []
    ev_ids: List[str] = []
    passed_tc_ids: List[str] = []
    passed_ev_ids: List[str] = []

    swp6 = docs.get("SWP6")
    if swp6 is not None:
        tc_h, tc_rows = swp6.tc_table()
        col_kind = swp6.column(tc_h, "実行区分")
        for _ln, cells in tc_rows:
            tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
            if not tids or tids[0].endswith("-EX"):
                continue
            tid = tids[0]
            kind = cells[col_kind] if 0 <= col_kind < len(cells) else ""
            row_joined = " ".join(cells)
            if "自動" in kind:
                auto_tc_ids.append(tid)
            elif "手動" in kind:
                manual_tc_ids.append(tid)
            if "スモーク必須" in row_joined:
                smoke_tc_ids.append(tid)

        _ev_h, ev_rows = swp6.ev_table(result=False)
        for _ln, cells in ev_rows:
            if not cells:
                continue
            m = EV_LINE_RE.search(cells[0])
            if m and not cells[0].endswith("-EX"):
                ev_ids.append(m.group(0))

        res_h, res_rows = swp6.result_tc_table()
        res_col = swp6.column(res_h, "検査結果") if res_h else -1
        for _ln, cells in res_rows:
            tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
            if not tids:
                continue
            tid = tids[0]
            cell = cells[res_col] if 0 <= res_col < len(cells) else ""
            if "Carry-over" in cell and dada_check.CARRYOVER_RE.match(cell.strip()):
                passed_tc_ids.append(tid)
            elif dada_check._cell_pass_fail(cell) == "Pass":
                passed_tc_ids.append(tid)

    eval_report = root / "docs" / "process" / "eval_report.md"
    if eval_report.is_file():
        for ln in eval_report.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            stripped = ln.strip()
            if not stripped.startswith("|") or "| :---" in stripped:
                continue
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if not cells:
                continue
            m = EV_LINE_RE.search(cells[0])
            if not m or cells[0].endswith("-EX"):
                continue
            eid = m.group(0)
            last_cell = cells[-1]
            if ("合格" in last_cell and "不合格" not in last_cell) or dada_check.CARRYOVER_RE.match(last_cell):
                if eid not in passed_ev_ids:
                    passed_ev_ids.append(eid)

    unit_test_ids: List[str] = _normalize_id_tokens(test_ids)
    unit_test_count = len(unit_test_ids)
    if test_cmd:
        cmd_res = _run_local_test_cmd(root, test_cmd)
        if not unit_test_ids:
            unit_test_ids = list(cmd_res["passed_ids"])
        if cmd_res["total"] > 0:
            unit_test_count = cmd_res["total"]
    elif unit_test_count == 0:
        unit_test_count = len(auto_tc_ids)

    out_path = baseline_out or (root / DEFAULT_BASELINE_REL)
    extra_excl: Set[str] = set()
    try:
        extra_excl.add(out_path.resolve().relative_to(root.resolve()).as_posix())
    except ValueError:
        pass
    workspace_files = _collect_workspace_file_hashes(root, extra_excluded_rel=extra_excl)

    payload: Dict[str, Any] = {
        "version": version,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        "docs": doc_snapshots,
        "files": workspace_files,
        "tests": {
            "auto_tc_ids": auto_tc_ids,
            "auto_tc_count": len(auto_tc_ids),
            "manual_tc_ids": manual_tc_ids,
            "smoke_tc_ids": smoke_tc_ids,
            "ev_ids": ev_ids,
            "unit_test_cmd": test_cmd or "",
            "unit_test_ids": unit_test_ids,
            "unit_test_count": unit_test_count,
            "passed_tc_ids": passed_tc_ids,
            "passed_ev_ids": passed_ev_ids,
        },
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # UTF-8 BOM なしで保存
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def _load_baseline(root: Path, baseline_arg: Optional[str]) -> Tuple[Path, Dict[str, Any]]:
    path = Path(baseline_arg) if baseline_arg else (root / DEFAULT_BASELINE_REL)
    if not path.is_absolute() and not path.is_file() and (root / path).is_file():
        path = root / path
    if not path.is_file():
        raise RegressionError(f"ベースラインファイルが存在しません: {baseline_arg or DEFAULT_BASELINE_REL}")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RegressionError(f"ベースラインファイルの読み込みに失敗しました: {path} ({exc})") from exc
    if not isinstance(data, dict) or "docs" not in data or "tests" not in data:
        raise RegressionError(f"ベースラインの必須キー (docs / tests) が不足しています: {path}")
    return path, data


def _extract_changed_ids_from_summary(root: Path) -> List[str]:
    """`docs/process/last_phase_summary.md` の単一行 `変更セット:` から明記 ID を抽出する（v7.3.6 UNIT-012）。"""
    summary_path = root / "docs" / "process" / "last_phase_summary.md"
    if not summary_path.is_file():
        return []
    text = summary_path.read_text(encoding="utf-8-sig", errors="replace")
    found: List[str] = []
    seen: Set[str] = set()
    for line in text.splitlines():
        if "変更セット" not in line or ":" not in line and "：" not in line:
            continue
        payload = re.split(r"[:：]", line, maxsplit=1)[1]
        for tok in re.findall(r"\b(?:REQ|UNIT|TC|EV)-\d{1,4}\b", payload):
            if tok not in seen:
                seen.add(tok)
                found.append(tok)
        # 範囲表記 `REQ-009〜REQ-015` 等の明示レンジも展開する
        for m_rng in re.finditer(r"\b(REQ|UNIT|TC|EV)-(\d{1,4})\s*[〜~-]\s*(?:(REQ|UNIT|TC|EV)-)?(\d{1,4})\b", payload):
            pfx = m_rng.group(1)
            pfx2 = m_rng.group(3) or pfx
            if pfx != pfx2:
                continue
            start_n, end_n = int(m_rng.group(2)), int(m_rng.group(4))
            width = max(len(m_rng.group(2)), len(m_rng.group(4)), 3)
            if 0 <= start_n <= end_n and (end_n - start_n) <= 200:
                for n in range(start_n, end_n + 1):
                    item = f"{pfx}-{n:0{width}d}"
                    if item not in seen:
                        seen.add(item)
                        found.append(item)
    return found


def verify_docs(
    root: Path,
    baseline_arg: Optional[str],
    changed_ids: Optional[List[str]] = None,
    scale: str = "minor",
    expand_impact: bool = True,
) -> Dict[str, Any]:
    """
    関数名：verify_docs
    戻り値：Dict[str, Any] - findings(High), warnings(要確認), summary_line, exit_code を含む辞書
    引数：root (Path), baseline_arg (Optional[str]), changed_ids (Optional[List[str]]), scale (str), expand_impact (bool)
    関数の概要：前版スナップショットと現在文書を ID ブロック単位で照合し文書デグレードを検知する。
    scale='major' または changed_ids に 'all' を含む場合は凍結改変 High を抑止し、欠落・再利用・省略のみ厳格検査する。
    expand_impact=True 時は遅延 import dada_impact により起点 REQ/UNIT から影響 ID を自動展開する（v7.3.6 UNIT-012）。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004) / v7.3.2: UNIT-005 (REQ-006) / v7.3.6: UNIT-012 (REQ-011)
    """
    if scale not in VALID_SCALES:
        raise RegressionError(f"不正な --scale 指定です: {scale}（許可値: {', '.join(VALID_SCALES)}）")
    _bpath, baseline = _load_baseline(root, baseline_arg)
    docs = dada_check.load_docs(root)
    if not docs:
        raise RegressionError("改訂後の開発文書が見つかりません")

    norm_changed = _normalize_id_tokens(changed_ids)
    # `--changed-ids auto` 時は last_phase_summary.md の変更セット行から抽出してマージする
    if any(tok.lower() == "auto" for tok in norm_changed):
        auto_ids = _extract_changed_ids_from_summary(root)
        merged: List[str] = []
        seen_m: Set[str] = set()
        for tok in [t for t in norm_changed if t.lower() != "auto"] + auto_ids:
            if tok not in seen_m:
                seen_m.add(tok)
                merged.append(tok)
        norm_changed = merged
    is_major_rebase = (scale == "major") or any(tok.lower() == "all" for tok in norm_changed)
    allowed_ids = {tok for tok in norm_changed if tok.lower() != "all"}
    # 循環 import 回避のため関数内で遅延 import dada_impact する（ADR-004 / v7.3.6 UNIT-012）
    if not is_major_rebase and expand_impact and allowed_ids:
        seed_ids = sorted(tid for tid in allowed_ids if tid.startswith(("REQ-", "UNIT-")))
        if seed_ids:
            try:
                import dada_impact  # noqa: E402
                imp = dada_impact.analyze_impact(root, seed_ids)
                allowed_ids.update(imp.get("impacted_reqs", []))
                allowed_ids.update(imp.get("impacted_units", []))
                allowed_ids.update(imp.get("impacted_tcs", []))
                allowed_ids.update(imp.get("impacted_evs", []))
            except Exception:
                # SW205 不在等の場合は指定 ID のみへ安全フォールバックする
                pass
    findings: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []

    current_by_rel: Dict[str, Dict[str, Any]] = {}
    for doc_id in ("SW105", "SWP6", "SW205"):
        doc = docs.get(doc_id)
        if doc is not None:
            current_by_rel[doc.rel] = _extract_doc_snapshot(doc, doc_id)

    for base_rel, base_snap in baseline.get("docs", {}).items():
        cur_snap = current_by_rel.get(base_rel)
        if cur_snap is None:
            # prefix (SW105 / SWP6 / SW205) でフォールバック照合
            prefix = Path(base_rel).name.split("_")[0]
            for c_rel, c_val in current_by_rel.items():
                if Path(c_rel).name.startswith(prefix):
                    cur_snap = c_val
                    break
        if cur_snap is None:
            findings.append({
                "severity": "High",
                "location": base_rel,
                "message": f"前版ベースラインに存在した開発文書が欠落しています: {base_rel}",
            })
            continue

        base_ids: Dict[str, Dict[str, Any]] = base_snap.get("ids", {})
        cur_ids: Dict[str, Dict[str, Any]] = cur_snap.get("ids", {})
        deleted_set = set(base_snap.get("deleted_ids", []))

        for oid, oinfo in base_ids.items():
            cinfo = cur_ids.get(oid)
            if cinfo is None:
                findings.append({
                    "severity": "High",
                    "location": f"{base_rel} / {oid}",
                    "message": f"`[廃止 vX.Y]` 明記なしで既存ID `{oid}` が削除されています",
                })
                continue

            # 廃止済み ID の別名義再登録禁止
            if oid in deleted_set or oinfo.get("deprecated"):
                if not cinfo.get("deprecated"):
                    findings.append({
                        "severity": "High",
                        "location": f"{base_rel} / {oid}",
                        "message": f"廃止済みID `{oid}` が廃止表記なしで別名義再登録されています",
                    })
                    continue
                if oinfo.get("heading") and cinfo.get("heading") and oinfo["heading"] != cinfo["heading"]:
                    findings.append({
                        "severity": "High",
                        "location": f"{base_rel} / {oid}",
                        "message": f"廃止済みID `{oid}` へ別の要求名（{cinfo['heading']}）が再割り当てされています",
                    })
                    continue

            # 省略マーカー検知
            cur_text = cinfo.get("text", "")
            for pat in OMISSION_PATTERNS:
                if pat.search(cur_text):
                    if is_major_rebase or oid not in allowed_ids or cinfo.get("sha256") != oinfo.get("sha256"):
                        findings.append({
                            "severity": "High",
                            "location": f"{base_rel} / {oid}",
                            "message": f"ブロック内に省略マーカー（`{pat.pattern}`）が混入しています",
                        })
                        break

            # 凍結 ID 改変検知（Major リベースモード時は抑止）
            if not is_major_rebase and oid not in allowed_ids:
                if cinfo.get("sha256") != oinfo.get("sha256"):
                    # `[廃止 vX.Y]` の明記だけで要求名が同じなら許容
                    if cinfo.get("deprecated") and (oinfo.get("heading") == cinfo.get("heading")):
                        pass
                    else:
                        findings.append({
                            "severity": "High",
                            "location": f"{base_rel} / {oid}",
                            "message": f"凍結対象ID `{oid}` の記述が変更セット外で改変されています",
                        })
            elif not is_major_rebase:
                # 変更 ID 内の数値・否定語減少は「要確認」警告
                b_nums = list(oinfo.get("numbers", []))
                c_nums = list(cinfo.get("numbers", []))
                missing_nums = [n for n in b_nums if n not in c_nums]
                b_neg = int(oinfo.get("negations", 0))
                c_neg = int(cinfo.get("negations", 0))
                if missing_nums or c_neg < b_neg:
                    details = []
                    if missing_nums:
                        details.append(f"数値・単位減少({', '.join(missing_nums[:5])})")
                    if c_neg < b_neg:
                        details.append(f"否定表現減少({b_neg}->{c_neg})")
                    warnings.append({
                        "severity": "要確認",
                        "location": f"{base_rel} / {oid}",
                        "message": f"変更対象ID `{oid}` で {' / '.join(details)} が検出されました",
                    })

    exit_code = 1 if findings else 0
    verdict = "NG" if findings else "OK"
    summary_line = (
        f"DADA-REGRESSION: {verdict} | mode=verify-docs | High={len(findings)} | 要確認={len(warnings)}"
    )
    return {
        "mode": "verify-docs",
        "findings": findings,
        "warnings": warnings,
        "passed": len(findings) == 0,
        "exit_code": exit_code,
        "summary_line": summary_line,
    }


def verify_tests(
    root: Path,
    baseline_arg: Optional[str],
    impact_tcs: Optional[List[str]] = None,
    impact_evs: Optional[List[str]] = None,
    test_result_path: Optional[str] = None,
    test_cmd: Optional[str] = None,
) -> Dict[str, Any]:
    """
    関数名：verify_tests
    戻り値：Dict[str, Any] - findings(High), warnings(要確認), summary_line, exit_code を含む辞書
    引数：root (Path), baseline_arg, impact_tcs, impact_evs, test_result_path, test_cmd
    関数の概要：回帰ベースライン・テスト実行結果・SWP6 5.2節・eval_report.md・TAMPER_PATTERNSを照合する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-005)
    """
    _bpath, baseline = _load_baseline(root, baseline_arg)
    docs = dada_check.load_docs(root)
    swp6 = docs.get("SWP6")
    if swp6 is None:
        raise RegressionError("SWP6_ソフトウェア総合テスト仕様書・報告書.md が見つかりません")

    tests_meta = baseline.get("tests", {})
    ev_ids_base = list(tests_meta.get("ev_ids", []))
    _ev_h, swp6_ev_rows = swp6.ev_table(result=False)
    has_evs = bool(ev_ids_base or swp6_ev_rows)
    eval_report_path = root / "docs" / "process" / "eval_report.md"
    if has_evs and not eval_report_path.is_file():
        raise RegressionError("評価項目が存在しますが docs/process/eval_report.md が見つかりません")

    findings: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []
    imp_tcs = set(_normalize_id_tokens(impact_tcs))
    imp_evs = set(_normalize_id_tokens(impact_evs))
    smoke_tcs = set(tests_meta.get("smoke_tc_ids", []))
    passed_tcs_base = set(tests_meta.get("passed_tc_ids", []))
    passed_evs_base = set(tests_meta.get("passed_ev_ids", []))

    # 1. 単体テスト実行結果の検証
    parsed_result: Optional[Dict[str, Any]] = None
    if test_result_path:
        rp = Path(test_result_path)
        if not rp.is_absolute() and not rp.is_file() and (root / rp).is_file():
            rp = root / rp
        if not rp.is_file():
            raise RegressionError(f"テスト結果ファイルが見つかりません: {test_result_path}")
        parsed_result = _parse_test_output_text(rp.read_text(encoding="utf-8-sig", errors="replace"))
    elif test_cmd:
        parsed_result = _run_local_test_cmd(root, test_cmd)
    elif tests_meta.get("unit_test_cmd"):
        parsed_result = _run_local_test_cmd(root, str(tests_meta["unit_test_cmd"]))

    base_unit_count = int(tests_meta.get("unit_test_count", 0))
    if parsed_result is not None:
        if parsed_result["total"] < base_unit_count:
            findings.append({
                "severity": "High",
                "location": "unit_tests",
                "message": f"自動テスト総数が前版より減少しています（{base_unit_count}件 -> {parsed_result['total']}件）",
            })
        if parsed_result["skipped"] > 0:
            findings.append({
                "severity": "High",
                "location": "unit_tests",
                "message": f"テスト結果に skip が {parsed_result['skipped']} 件含まれています",
            })
        if parsed_result["failed"] > 0:
            findings.append({
                "severity": "High",
                "location": "unit_tests",
                "message": f"テスト結果に失敗が {parsed_result['failed']} 件含まれています",
            })
        base_unit_ids = set(tests_meta.get("unit_test_ids", []))
        if base_unit_ids and parsed_result["passed_ids"]:
            missing_u = sorted(base_unit_ids - set(parsed_result["passed_ids"]))
            for mu in missing_u:
                findings.append({
                    "severity": "High",
                    "location": "unit_tests",
                    "message": f"前版に存在した自動テストID `{mu}` が消失・未合格です",
                })

    # 2. テストコード内の skip / tamper マーカー走査
    scan_paths: List[Path] = list(dada_check.iter_source_files(root))
    tests_dir = root / "tests"
    if tests_dir.is_dir():
        scan_paths.extend(p for p in tests_dir.rglob("*.py") if "__pycache__" not in p.parts)
    seen_files: Set[Path] = set()
    for path in scan_paths:
        rp = path.resolve()
        if rp in seen_files or not path.is_file():
            continue
        seen_files.add(rp)
        # skip 検知文字列を扱うツールテスト以外の実テスト・実装コードでの TAMPER_PATTERNS 禁止
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        for lineno, ln in enumerate(text.splitlines(), start=1):
            for pat, label in dada_check.TAMPER_PATTERNS:
                if pat.search(ln):
                    rel_f = rp.relative_to(root.resolve()).as_posix()
                    findings.append({
                        "severity": "High",
                        "location": f"{rel_f}:{lineno}",
                        "message": f"自動テスト無効化マーカー（{label}）を検出しました",
                    })
                    break

    # 3. SWP6 5.2節の自動全Pass & Carry-over 資格照合
    plan_h, plan_rows = swp6.tc_table()
    col_kind = swp6.column(plan_h, "実行区分")
    kind_map: Dict[str, str] = {}
    for _ln, cells in plan_rows:
        tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
        if not tids or tids[0].endswith("-EX"):
            continue
        tid = tids[0]
        kind_map[tid] = cells[col_kind] if 0 <= col_kind < len(cells) else ""
        if "スモーク必須" in " ".join(cells):
            smoke_tcs.add(tid)

    res_h, res_rows = swp6.result_tc_table()
    res_col = swp6.column(res_h, "検査結果") if res_h else -1
    for lineno, cells in res_rows:
        tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
        if not tids:
            continue
        tid = tids[0]
        kind = kind_map.get(tid, "")
        cell = (cells[res_col] if 0 <= res_col < len(cells) else "").strip()
        if "carry-over" in cell.lower():
            if "自動" in kind:
                findings.append({
                    "severity": "High",
                    "location": f"{swp6.rel}:{lineno} / {tid}",
                    "message": f"自動区分TC `{tid}` への Carry-over 適用は禁止されています",
                })
            elif tid in imp_tcs:
                findings.append({
                    "severity": "High",
                    "location": f"{swp6.rel}:{lineno} / {tid}",
                    "message": f"影響範囲内TC `{tid}` は再実施必須であり Carry-over にできません",
                })
            elif tid in smoke_tcs:
                findings.append({
                    "severity": "High",
                    "location": f"{swp6.rel}:{lineno} / {tid}",
                    "message": f"スモーク必須TC `{tid}` は再実施必須であり Carry-over にできません",
                })
            elif not dada_check.CARRYOVER_RE.match(cell):
                findings.append({
                    "severity": "High",
                    "location": f"{swp6.rel}:{lineno} / {tid}",
                    "message": f"Carry-over 書式が不正です: `{cell}`（必須: Carry-over（vX.Y Pass / 影響なし））",
                })
            elif passed_tcs_base and tid not in passed_tcs_base:
                findings.append({
                    "severity": "High",
                    "location": f"{swp6.rel}:{lineno} / {tid}",
                    "message": f"`{tid}` に前版 Pass 記録がないため Carry-over にできません",
                })
        elif "自動" in kind:
            pf = dada_check._cell_pass_fail(cell)
            if pf != "Pass":
                findings.append({
                    "severity": "High",
                    "location": f"{swp6.rel}:{lineno} / {tid}",
                    "message": f"自動区分TC `{tid}` の検査結果が Pass ではありません（現在: {cell or '空欄'}）",
                })

    # 4. eval_report.md および SWP6 5.3節の Carry-over 資格照合
    def _check_ev_carryover(source_label: str, rows: List[Tuple[int, List[str]]]) -> None:
        for lineno, cells in rows:
            if not cells:
                continue
            m = EV_LINE_RE.search(cells[0])
            if not m or cells[0].endswith("-EX"):
                continue
            eid = m.group(0)
            co_cells = [c.strip() for c in cells if "carry-over" in c.lower()]
            if not co_cells:
                continue
            if eid in imp_evs:
                findings.append({
                    "severity": "High",
                    "location": f"{source_label}:{lineno} / {eid}",
                    "message": f"影響範囲内の評価項目 `{eid}` は再評価必須であり Carry-over にできません",
                })
                continue
            if not any(dada_check.CARRYOVER_RE.match(c) for c in co_cells):
                findings.append({
                    "severity": "High",
                    "location": f"{source_label}:{lineno} / {eid}",
                    "message": f"`{eid}` の Carry-over 書式が不正です（必須: Carry-over（vX.Y Pass / 影響なし））",
                })
                continue
            if passed_evs_base and eid not in passed_evs_base:
                findings.append({
                    "severity": "High",
                    "location": f"{source_label}:{lineno} / {eid}",
                    "message": f"`{eid}` に前版合格記録がないため Carry-over にできません",
                })

    _ev_res_h, swp6_ev_res_rows = swp6.ev_table(result=True)
    _check_ev_carryover(swp6.rel, swp6_ev_res_rows)

    if eval_report_path.is_file():
        ev_rep_rows: List[Tuple[int, List[str]]] = []
        for idx, ln in enumerate(eval_report_path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), start=1):
            st = ln.strip()
            if st.startswith("|") and "| :---" not in st:
                ev_rep_rows.append((idx, [c.strip() for c in st.strip("|").split("|")]))
        _check_ev_carryover("docs/process/eval_report.md", ev_rep_rows)

    exit_code = 1 if findings else 0
    verdict = "NG" if findings else "OK"
    summary_line = (
        f"DADA-REGRESSION: {verdict} | mode=verify-tests | High={len(findings)} | 要確認={len(warnings)}"
    )
    return {
        "mode": "verify-tests",
        "findings": findings,
        "warnings": warnings,
        "passed": len(findings) == 0,
        "exit_code": exit_code,
        "summary_line": summary_line,
    }


def _render_verify_markdown(res: Dict[str, Any]) -> str:
    lines = [
        f"# DADA 文書・回帰検証レポート ({res['mode']})",
        "",
        f"- 判定: **{'OK' if res['passed'] else 'NG'}**（High={len(res['findings'])} / 要確認={len(res['warnings'])}）",
        "",
        "## 検出された指摘",
    ]
    if not res["findings"] and not res["warnings"]:
        lines.append("- 指摘なし")
    else:
        for f in res["findings"]:
            lines.append(f"- [High] {f['location']}: {f['message']}")
        for w in res["warnings"]:
            lines.append(f"- [要確認] {w['location']}: {w['message']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：ArgumentParser
    引数：なし
    関数の概要：SW205 5.3節 表7の ACI 仕様に準拠した引数パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004, REQ-005)
    """
    parser = argparse.ArgumentParser(description="DADAプロセス 文書デグレード・回帰ベースライン検証 CLI (dada_regression.py)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_snap = sub.add_parser("snapshot")
    p_snap.add_argument("--version", required=True)
    p_snap.add_argument("--root", default=".")
    p_snap.add_argument("--baseline-out", default=None)
    p_snap.add_argument("--test-ids", nargs="+", default=None)
    p_snap.add_argument("--test-cmd", default=None)
    p_snap.add_argument("--format", dest="out_format", default="markdown", choices=["markdown", "json"])
    p_snap.add_argument("--summary", action="store_true")

    p_vdoc = sub.add_parser("verify-docs")
    p_vdoc.add_argument("--root", default=".")
    p_vdoc.add_argument("--baseline", default=None)
    p_vdoc.add_argument("--changed-ids", nargs="+", default=None)
    p_vdoc.add_argument("--scale", default="minor", choices=list(VALID_SCALES))
    p_vdoc.add_argument("--no-expand-impact", action="store_true",
                        help="起点 REQ/UNIT からの影響 ID 自動展開を抑止する")
    p_vdoc.add_argument("--format", dest="out_format", default="markdown", choices=["markdown", "json"])
    p_vdoc.add_argument("--summary", action="store_true")

    p_vtst = sub.add_parser("verify-tests")
    p_vtst.add_argument("--root", default=".")
    p_vtst.add_argument("--baseline", default=None)
    p_vtst.add_argument("--impact-tcs", nargs="+", default=None)
    p_vtst.add_argument("--impact-evs", nargs="+", default=None)
    p_vtst.add_argument("--test-result", default=None)
    p_vtst.add_argument("--test-cmd", default=None)
    p_vtst.add_argument("--format", dest="out_format", default="markdown", choices=["markdown", "json"])
    p_vtst.add_argument("--summary", action="store_true")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：終了コード (0=デグレードなし, 1=デグレード・不正Carry-over検出, 2=実行エラー)
    引数：argv (Optional[List[str]])
    関数の概要：snapshot / verify-docs / verify-tests を実行する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004, REQ-005)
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
        if args.command == "snapshot":
            out_path = Path(args.baseline_out) if args.baseline_out else None
            if out_path and not out_path.is_absolute():
                out_path = root / out_path
            snap = create_snapshot(root, args.version, out_path, args.test_ids, args.test_cmd)
            summary_line = (
                f"DADA-REGRESSION: OK | mode=snapshot | version={snap['version']} | "
                f"docs={len(snap['docs'])} | auto_tcs={snap['tests']['auto_tc_count']}"
            )
            if args.summary:
                print(summary_line)
            elif args.out_format == "json":
                print(json.dumps(snap, ensure_ascii=False, indent=2))
            else:
                print(f"# ベースラインスナップショット作成完了 (v{snap['version']})\n\n{summary_line}")
            return 0

        if args.command == "verify-docs":
            res = verify_docs(
                root,
                args.baseline,
                args.changed_ids,
                scale=args.scale,
                expand_impact=not args.no_expand_impact,
            )
        else:
            res = verify_tests(root, args.baseline, args.impact_tcs, args.impact_evs, args.test_result, args.test_cmd)
    except RegressionError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if args.summary:
        print(res["summary_line"])
    elif args.out_format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(_render_verify_markdown(res))
        print("\n" + res["summary_line"])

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
