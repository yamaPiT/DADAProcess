#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/dada_verify.py
バージョン番号：1.1.0
作成日：2026-11-24
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.3.0 の統合機械検証CLI（UNIT-004 / 旧v7.1 UNIT-004, v7.2 UNIT-002）。
    単一プロセス内で既存の4検証モジュール（dada_check, asdoq_lint, style_check, agent_def_check）に加え、
    --changed-ids / --focus-changed による変更範囲優先表示、およびベースライン実在時の
    変更影響解析（dada_impact）・文書デグレード/回帰検証（dada_regression）を統合実行する。
    さらに --phase 4 時の report 既定包含（--skip-report で除外）、--decision auto / --decision-model 透過連携、
    --input / --file 共通化、--target ファイル誤指定案内、docs/process/.verify_cache.json 統合キャッシュ、
    および docs/process/check_report.md 出力を行う。
対応機能ID（トレーサビリティ）：
    UNIT-004 (REQ-001, REQ-002) / 互換: UNIT-002, UNIT-003 (REQ-003), UNIT-005 (REQ-006), UNIT-008 / v7.3.2: UNIT-006 (REQ-006) / v7.3.3: UNIT-002 (REQ-003, REQ-004, REQ-005) / v7.3.4: UNIT-003 (REQ-002, REQ-003, REQ-004) / v7.3.5: UNIT-002 (REQ-003) / v7.3.6: UNIT-010 (REQ-009), UNIT-011 (REQ-010), UNIT-014 (REQ-013), UNIT-018 (REQ-017), UNIT-020 (REQ-019)
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# 同一ディレクトリ（tools/）からのモジュール直接インポートを可能にする
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import agent_def_check  # noqa: E402
import asdoq_lint  # noqa: E402
import dada_check  # noqa: E402
import dada_impact  # noqa: E402
import dada_regression  # noqa: E402
import style_check  # noqa: E402


# ---------------------------------------------------------------------------
# 定数定義（データ定義コメント付き）
# ---------------------------------------------------------------------------

# 重要度ラベル定数（既存4CLIと同一基準）
HIGH = "High"
MID = "Mid"
CHECK = "要確認"

# 重要度の優先順位マップ（重複排除時に上位重要度を優先保持する）
SEVERITY_RANK: Dict[str, int] = {HIGH: 0, MID: 1, CHECK: 2}

# 有効な --phase 引数一覧（SW205 5.1節 表7準拠）
VALID_PHASES: Tuple[str, ...] = ("1", "2", "3", "4", "all")

# 有効な --profile 引数一覧（SW205 5.1節 表7準拠）
VALID_PROFILES: Tuple[str, ...] = ("sw105", "swp6", "sw205", "general")

# 有効な --decision / --decision1 引数一覧（既定 auto / UNIT-004）
VALID_DECISION1_MODES: Tuple[str, ...] = ("auto", "on", "off")

# 有効な --decision-model 引数一覧および既定モデル（UNIT-001 / UNIT-004）
VALID_DECISION_MODELS: Tuple[str, ...] = asdoq_lint.VALID_DECISION_MODELS
DEFAULT_DECISION_MODEL: str = asdoq_lint.DECISIONS_MODEL_ID

# 有効な --target 引数一覧（既定 auto / UNIT-003 REQ-003）
VALID_TARGETS: Tuple[str, ...] = ("auto", "program", "agent")

# 有効な --scale 引数一覧（既定 minor / v7.3.2 UNIT-006 REQ-006）
VALID_SCALES: Tuple[str, ...] = ("minor", "major")

# DADA 標準スキル 17 本（--target auto で独自エージェントスキル有無を判別するため）
DEFAULT_DADA_SKILLS: frozenset[str] = frozenset({
    "architect", "architecture-reviewer", "asdoq-reviewer", "code-reviewer",
    "context-reset", "context7-mcp", "dada-check", "dada-process",
    "document-writer", "JP-Humanizer", "office-document", "programmer",
    "requirements-engineer", "requirements-reviewer", "test-engineer",
    "test-reviewer", "unit-test-generator",
})

# 統合レポート・キャッシュ・版数正本・証拠バンドルファイルの相対パス（ルート固定パス）
CHECK_REPORT_REL = Path("docs/process/check_report.md")
VERIFY_CACHE_REL = Path("docs/process/.verify_cache.json")
EVIDENCE_BUNDLE_REL = Path("docs/process/phase4_evidence.json")
DADA_VERSION_REL = Path(".agents/DADA_VERSION")
LAST_PHASE_SUMMARY_REL = Path("docs/process/last_phase_summary.md")

# decision_fallback 短期 TTL キャッシュ既定秒数（v7.3.6 UNIT-011 / ADR-005）
DEFAULT_DECISION_FALLBACK_TTL_SEC = 3600

# 表キャプション不要空白揺れ検出正規表現（例: `**表 1：...**` / `**表1 ：...**` / v7.3.6 UNIT-011）
TABLE_CAPTION_SPACE_RE = re.compile(r"^\s*\*\*(?:表\s+\d+\s*[：:]|表\d+\s+[：:]|表\d+[：:]\s{2,})[^*\n]*\*\*\s*$")

# 変更セット行抽出用正規表現（太字接頭辞許容・単一行対象）
CHANGESET_LINE_RE = re.compile(r"^\s*[-*+]\s*\*{0,2}変更セット\*{0,2}\s*[:：]\s*(.+)$", re.MULTILINE)
CHANGESET_ID_RE = re.compile(r"\b(?:REQ|UNIT)-\d{1,4}\b")

# 1カテゴリあたりの最大表示件数（トークン節約上限）
MAX_RENDER_ITEMS = 50

# 直交正規化用のルールIDマッピング（asdoq_lint と dada_check / style_check の重複排除用）
ASDOQ_AMBIGUOUS_RULE_IDS = {
    "RULE-101", "RULE-102", "RULE-103", "RULE-104", "RULE-105", "RULE-106", "RULE-107",
}
ASDOQ_DEIXIS_RULE_IDS = {"RULE-108"}
ASDOQ_LONG_SENTENCE_RULE_IDS = {"RULE-610"}
ASDOQ_AI_METAPHOR_RULE_IDS = {"RULE-303", "RULE-304", "RULE-305", "RULE-307", "RULE-308"}
ASDOQ_AI_JARGON_RULE_IDS = {"RULE-309", "RULE-310"}
ASDOQ_CONTRAST_RULE_IDS = {"RULE-306"}
ASDOQ_DASH_RULE_IDS = {"RULE-505"}
ASDOQ_VERBOSE_RULE_IDS = {"RULE-404", "RULE-405", "RULE-406", "RULE-408", "RULE-409"}
ASDOQ_TBD_RULE_IDS = {"RULE-702"}
ASDOQ_SKELETON_RULE_IDS = {"RULE-803"}


# ---------------------------------------------------------------------------
# 汎用ヘルパ関数
# ---------------------------------------------------------------------------

def read_dada_version(root: Path) -> str:
    """
    関数名：read_dada_version
    戻り値：導入済み DADA バージョン文字列（不在・空ファイル時は 'unknown'）
    引数：root (Path) - リポジトリルート
    関数の概要：root/.agents/DADA_VERSION から 1 行版数文字列を読み取る。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-005)
    """
    ver_file = root / DADA_VERSION_REL
    if not ver_file.is_file():
        return "unknown"
    try:
        first_line = ver_file.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return "unknown"
    cleaned = first_line[0].strip() if first_line else ""
    return cleaned if cleaned else "unknown"


def _extract_changed_ids_from_summary(root: Path) -> List[str]:
    """
    関数名：_extract_changed_ids_from_summary
    戻り値：単一行「変更セット:」から抽出した重複排除済み REQ-ID / UNIT-ID リスト
    引数：root (Path) - リポジトリルート
    関数の概要：
        docs/process/last_phase_summary.md の単一行「変更セット:」（太字 **変更セット**: 許容）から
        明記された REQ-ID / UNIT-ID を抽出する（範囲表記は展開しない）。
        サマリー不在または有効 ID 0 件時は ValueError を送出する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-004)
    """
    summary_file = root / LAST_PHASE_SUMMARY_REL
    if not summary_file.is_file():
        raise ValueError(
            f"--changed-ids auto が指定されましたが {LAST_PHASE_SUMMARY_REL.as_posix()} が存在しません。"
        )
    try:
        text = summary_file.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        raise ValueError(
            f"--changed-ids auto の読込に失敗しました ({LAST_PHASE_SUMMARY_REL.as_posix()}): {exc}"
        ) from exc

    m = CHANGESET_LINE_RE.search(text)
    if not m:
        raise ValueError(
            f"--changed-ids auto が指定されましたが {LAST_PHASE_SUMMARY_REL.as_posix()} に '変更セット:' 行がありません。"
        )
    line_val = m.group(1)
    # 範囲表記（例: REQ-001〜REQ-005 / UNIT-001〜UNIT-003）は展開せず、明記された単独 ID トークンのみ抽出する
    line_without_ranges = re.sub(
        r"\b(?:REQ|UNIT)-\d{1,4}\s*[〜～~]\s*(?:(?:REQ|UNIT)-)?\d{1,4}\b",
        " ",
        line_val,
    )
    extracted: List[str] = []
    for tok in CHANGESET_ID_RE.findall(line_without_ranges):
        if tok not in extracted:
            extracted.append(tok)
    if not extracted:
        raise ValueError(
            f"--changed-ids auto が指定されましたが {LAST_PHASE_SUMMARY_REL.as_posix()} の '変更セット:' 行から有効 ID が 0 件でした。"
        )
    return extracted


def _rel_path(root: Path, path: Path) -> str:
    """
    関数名：_rel_path
    戻り値：ルート基準のPOSIX形式相対パス（ルート外の場合はPOSIX絶対パス）
    引数：root (Path) - リポジトリルート, path (Path) - 対象ファイルパス
    関数の概要：パス表記をOS非依存のPOSIX形式へ正規化する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-004)
    """
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _sha256_file(path: Path) -> str:
    """
    関数名：_sha256_file
    戻り値：ファイルのSHA-256 16進ダイジェスト文字列
    引数：path (Path) - 対象ファイルパス
    関数の概要：キャッシュ一致判定のため対象ファイルのSHA-256ハッシュを計算する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-004, REQ-008)
    """
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_location(loc_str: str) -> Tuple[str, int]:
    """
    関数名：_parse_location
    戻り値：(ファイルパス部, 先頭行番号) のタプル（行番号なし時は0）
    引数：loc_str (str) - 既存ツールが出力したlocation文字列
    関数の概要：`path:line` や `path:line / ID` 形式の位置表記をファイルと行番号に分解する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-004)
    """
    head = loc_str.split(" / ", 1)[0].strip()
    m = re.match(r"^(.*?):(\d+)(?:,\d+)*$", head)
    if m:
        return m.group(1).strip(), int(m.group(2))
    return head, 0


def normalize_category(finding: Dict[str, Any]) -> str:
    """
    関数名：normalize_category
    戻り値：直交正規化後のカテゴリ識別子文字列
    引数：finding (Dict[str, Any]) - 正規化対象の指摘辞書
    関数の概要：
        既存ツール間で重複する曖昧語・指示語・長文・AI-Slop・TBD・スケルトン残骸の
        指摘カテゴリを共通キーへ正規化し、重複排除を可能にする。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-004)
    """
    source = finding.get("source", "")
    rule_id = finding.get("rule_id", "")
    category = finding.get("category", "")
    message = finding.get("message", "")

    # 1. 曖昧語の正規化
    if source == "dada_check" and "曖昧語" in message:
        return "ambiguous_word"
    if source == "asdoq_lint" and rule_id in ASDOQ_AMBIGUOUS_RULE_IDS:
        return "ambiguous_word"

    # 2. 指示語の正規化
    if source == "dada_check" and "指示語" in message:
        return "deixis"
    if source == "asdoq_lint" and rule_id in ASDOQ_DEIXIS_RULE_IDS:
        return "deixis"

    # 3. 長文・長大段落・1行詰め込み指摘の正規化（UNIT-003 / REQ-001）
    if source == "style_check" and "長大段落" in category:
        return "long_paragraph"
    if source == "asdoq_lint" and rule_id == "STRUCT-LONG-PARA":
        return "long_paragraph"

    if source == "style_check" and ("1行詰め込み" in category or "詰め込み" in category):
        return "dense_field"
    if source == "asdoq_lint" and rule_id == "STRUCT-DENSE-FIELD":
        return "dense_field"

    if source == "style_check" and "長文" in category:
        return "long_sentence"
    if source == "asdoq_lint" and rule_id in ASDOQ_LONG_SENTENCE_RULE_IDS:
        return "long_sentence"

    # 4. AI-Slop / 冗長表現 / ダッシュ記号の正規化
    if source == "style_check" and "AI比喩" in category:
        return "ai_metaphor_slop"
    if source == "asdoq_lint" and rule_id in ASDOQ_AI_METAPHOR_RULE_IDS:
        return "ai_metaphor_slop"

    if source == "style_check" and "AI頻出語彙" in category:
        return "ai_jargon_slop"
    if source == "asdoq_lint" and rule_id in ASDOQ_AI_JARGON_RULE_IDS:
        return "ai_jargon_slop"

    if source == "style_check" and "過剰な否定対比" in category:
        return "contrast_slop"
    if source == "asdoq_lint" and rule_id in ASDOQ_CONTRAST_RULE_IDS:
        return "contrast_slop"

    if source == "style_check" and "ダッシュ記号" in category:
        return "dash_slop"
    if source == "asdoq_lint" and rule_id in ASDOQ_DASH_RULE_IDS:
        return "dash_slop"

    if source == "style_check" and "冗長表現" in category:
        return "verbose_slop"
    if source == "asdoq_lint" and rule_id in ASDOQ_VERBOSE_RULE_IDS:
        return "verbose_slop"

    # 5. TBD・スケルトン残骸の正規化
    if source == "dada_check" and "TBD" in message:
        return "tbd_unresolved"
    if source == "asdoq_lint" and rule_id in ASDOQ_TBD_RULE_IDS:
        return "tbd_unresolved"

    if source == "dada_check" and "スケルトン" in message:
        return "skeleton_leftover"
    if source == "asdoq_lint" and rule_id in ASDOQ_SKELETON_RULE_IDS:
        return "skeleton_leftover"

    # 6. check_status と check_report で重複計上される未解決 High / 再確認待ち High を1件へ集約 (IMP-029 / v7.3.4 UNIT-003)
    if source == "dada_check" and "未解決の重要度 High 項目" in message:
        return "tracker_high_open"
    if source == "dada_check" and "レビュー再確認待ちの重要度 High 項目" in message:
        return "tracker_pre_review_wait"

    # 非重複カテゴリの個別キー生成
    tag = rule_id or category or "general"
    return f"{source}:{tag}:{message[:40]}"


def deduplicate_findings(findings: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], int]:
    """
    関数名：deduplicate_findings
    戻り値：(重複排除後の指摘リスト, 排除された重複件数)
    引数：findings (List[Dict[str, Any]]) - 統合前の全指摘リスト
    関数の概要：
        (file, line, normalized_category) を直交キーとして重複指摘を統合する。
        同一ファイル対象時は (line, normalized_category) で重複を1件へ集約し、
        より高い重要度と詳細な改善ヒントを保持する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-004)
    """
    dedup_map: Dict[Tuple[str, int, str], Dict[str, Any]] = {}
    ordered_keys: List[Tuple[str, int, str]] = []
    removed_count = 0

    for item in findings:
        norm_cat = normalize_category(item)
        item_file = item.get("file", "")
        item_line = int(item.get("line", 0))
        key = (item_file, item_line, norm_cat)

        if key not in dedup_map:
            enriched = dict(item)
            enriched["normalized_category"] = norm_cat
            enriched["sources"] = [item["source"]]
            dedup_map[key] = enriched
            ordered_keys.append(key)
        else:
            removed_count += 1
            existing = dedup_map[key]
            if item["source"] not in existing["sources"]:
                existing["sources"].append(item["source"])
            # 上位の重要度を優先保持する
            new_rank = SEVERITY_RANK.get(item["severity"], 9)
            old_rank = SEVERITY_RANK.get(existing["severity"], 9)
            if new_rank < old_rank:
                existing["severity"] = item["severity"]
            if len(item.get("hint", "")) > len(existing.get("hint", "")):
                existing["hint"] = item["hint"]

    result = [dedup_map[k] for k in ordered_keys]
    result.sort(key=lambda x: (SEVERITY_RANK.get(x["severity"], 9), x.get("file", ""), int(x.get("line", 0))))
    return result, removed_count


# ---------------------------------------------------------------------------
# スナップショット・ターゲット解決・キャッシュ管理
# ---------------------------------------------------------------------------

def _find_style_snapshot(root: Path, target_file: Path, raw_input: Optional[str]) -> Optional[Tuple[Path, Path]]:
    """
    関数名：_find_style_snapshot
    戻り値：(snapshotファイルパス, style_checkへ渡すパス表記) または None
    引数：root (Path) - リポジトリルート, target_file (Path) - 検査対象ファイル, raw_input (Optional[str]) - --input指定文字列
    関数の概要：root/docs/process/.style_snapshots 配下に存在する対象ファイルの意味スナップショットを探索する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-003, REQ-004)
    """
    snap_dir = root / "docs" / "process" / ".style_snapshots"
    if not snap_dir.is_dir():
        return None

    candidates: List[Path] = []
    if raw_input:
        candidates.append(Path(raw_input))
    try:
        candidates.append(target_file.resolve().relative_to(root.resolve()))
    except ValueError:
        pass
    candidates.append(target_file)
    candidates.append(target_file.resolve())

    for cand in candidates:
        safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", cand.as_posix())
        snap_path = snap_dir / f"{safe_name}.json"
        if snap_path.is_file():
            return snap_path, cand
    return None


def _collect_scope_files(
    root: Path,
    phase: str,
    input_path: Optional[Path],
    baseline_path: Optional[Path] = None,
) -> List[Path]:
    """
    関数名：_collect_scope_files
    戻り値：ハッシュ計算対象となるファイルパスのソート済みリスト
    引数：root (Path), phase (str), input_path (Optional[Path]), baseline_path (Optional[Path])
    関数の概要：SHA-256 キャッシュ判定に用いる全入力ファイルを漏れなく収集する。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-004, REQ-007)
    """
    tracked: set[Path] = set()

    if baseline_path is not None and baseline_path.is_file():
        tracked.add(baseline_path.resolve())

    if input_path is not None and input_path.is_file():
        tracked.add(input_path.resolve())
        snap_dir = root / "docs" / "process" / ".style_snapshots"
        if snap_dir.is_dir():
            for sp in snap_dir.glob("*.json"):
                tracked.add(sp.resolve())

    art_dir = root / "docs" / "artifacts"
    if art_dir.is_dir():
        for p in art_dir.glob("*.md"):
            if p.name.startswith(("SW105", "SWP6", "SW205", "REV101", "BUG101")):
                tracked.add(p.resolve())
            elif p.name.startswith("TM101") and phase in ("3", "4", "all") and dada_check.is_filled_tm101(p):
                tracked.add(p.resolve())

    # --changed-ids auto のキャッシュキー整合のため last_phase_summary.md を常時追跡する
    summary_file = root / LAST_PHASE_SUMMARY_REL
    if summary_file.is_file():
        tracked.add(summary_file.resolve())

    if phase in ("3", "4", "all"):
        agents_dir = root / ".agents"
        if agents_dir.is_dir():
            for p in agents_dir.rglob("*.md"):
                tracked.add(p.resolve())
        guide_dir = root / "docs" / "guidelines"
        if guide_dir.is_dir():
            for p in guide_dir.glob("*.md"):
                tracked.add(p.resolve())
        eval_rep = root / "docs" / "process" / "eval_report.md"
        if eval_rep.is_file():
            tracked.add(eval_rep.resolve())

    if phase in ("4", "all"):
        for sub in ("tools", "tests"):
            sub_dir = root / sub
            if sub_dir.is_dir():
                for p in sub_dir.glob("*.py"):
                    tracked.add(p.resolve())

    return sorted(tracked)


def _compute_file_hashes(root: Path, files: List[Path]) -> Dict[str, str]:
    """
    関数名：_compute_file_hashes
    戻り値：{相対パス: SHA-256} の辞書
    引数：root (Path) - リポジトリルート, files (List[Path]) - ハッシュ対象ファイル一覧
    関数の概要：各ファイルのSHA-256ダイジェストを計算して辞書化する。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-004)
    """
    hashes: Dict[str, str] = {}
    for fpath in files:
        if fpath.is_file():
            hashes[_rel_path(root, fpath)] = _sha256_file(fpath)
    return hashes


def _build_cache_key(
    phase: str,
    input_path: Optional[Path],
    root: Path,
    profile: str,
    decision1: str,
    changed_ids: Optional[List[str]] = None,
    focus_changed: bool = False,
    baseline: Optional[str] = None,
    skip_regression: bool = False,
    api_key_configured: bool = False,
    include_report: bool = False,
    target: str = "auto",
    resolved_target: str = "agent",
    decision_model: str = DEFAULT_DECISION_MODEL,
    skip_report: bool = False,
    scale: str = "minor",
    pre_review: bool = False,
) -> str:
    """
    関数名：_build_cache_key
    戻り値：正規化されたJSON文字列のキャッシュキー
    引数：phase, input_path, root, profile, decision1, changed_ids, focus_changed, baseline, skip_regression, api_key_configured, include_report, target, resolved_target, decision_model, skip_report, scale, pre_review
    関数の概要：CLI引数一式とAPIキー有無フラグから一意なキャッシュキー文字列を構築する（キー値は含めない）。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-001, REQ-002) / v7.3.4: UNIT-003 (REQ-002)
    """
    input_key = _rel_path(root, input_path) if input_path is not None else ""
    return json.dumps(
        {
            "phase": phase,
            "input": input_key,
            "profile": profile,
            "decision1": decision1,
            "decision_model": decision_model,
            "api_key_configured": bool(api_key_configured),
            "changed_ids": list(changed_ids or []),
            "focus_changed": bool(focus_changed),
            "baseline": baseline or "",
            "skip_regression": bool(skip_regression),
            "include_report": bool(include_report),
            "skip_report": bool(skip_report),
            "target": target,
            "resolved_target": resolved_target,
            "scale": scale,
            "pre_review": bool(pre_review),
        },
        ensure_ascii=False,
        sort_keys=True,
    )


def _is_target_file_misuse(raw_target: str, root: Path) -> bool:
    """
    関数名：_is_target_file_misuse
    戻り値：--target へ誤ってファイルパスが指定された疑いがある場合 True
    引数：raw_target (str) - --target へ渡された文字列, root (Path) - リポジトリルート
    関数の概要：許可値（auto/program/agent）以外で .md・パス区切り・実在ファイルに該当するか判定する。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-002)
    """
    if raw_target in VALID_TARGETS:
        return False
    lowered = raw_target.lower()
    if ".md" in lowered or "/" in raw_target or "\\" in raw_target:
        return True
    try:
        if Path(raw_target).is_file():
            return True
        if root.is_dir() and (root / raw_target).is_file():
            return True
    except OSError:
        return False
    return False


def _resolve_verification_target(
    root: Path,
    target: str,
    docs: Dict[str, Any],
) -> Tuple[str, str]:
    """
    関数名：_resolve_verification_target
    戻り値：("program" | "agent", 判定理由)
    引数：root (Path), target (str), docs (Dict[str, Any])
    関数の概要：--target auto 時にサマリー・独自スキル/EV行・SW105開発対象欄の順で検証対象を確定する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    if target in ("program", "agent"):
        return target, "CLI明示指定"

    # (1) last_phase_summary.md の確定値（未記入プレースホルダ除外）
    summary_file = root / "docs" / "process" / "last_phase_summary.md"
    if summary_file.is_file():
        try:
            summary_text = summary_file.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            summary_text = ""
        m_sum = re.search(r"^\s*-\s*\*\*開発対象\*\*\s*[:：]\s*(.+)$", summary_text, re.MULTILINE)
        if m_sum:
            raw_val = m_sum.group(1).strip()
            # テンプレート未記入例（括弧囲み・スラッシュ併記）を除外
            is_placeholder = ("/" in raw_val) or raw_val.startswith(("（", "("))
            if not is_placeholder:
                has_prog = "従来型プログラム" in raw_val
                has_agent = "エージェント定義" in raw_val
                if has_prog and not has_agent:
                    return "program", "last_phase_summary.md 確定値"
                if has_agent and not has_prog:
                    return "agent", "last_phase_summary.md 確定値"

    # (2) 独自スキルディレクトリ有無、または SWP6 の EV-* 実評価行有無
    skills_dir = root / ".agents" / "skills"
    if skills_dir.is_dir():
        for child in skills_dir.iterdir():
            if child.is_dir() and child.name not in DEFAULT_DADA_SKILLS:
                return "agent", f"独自スキルディレクトリ検出 ({child.name})"
    swp6_doc = docs.get("SWP6")
    if swp6_doc is not None:
        _ev_h, ev_rows = swp6_doc.ev_table(result=False)
        for _ln, cells in ev_rows:
            if cells and re.search(r"\bEV-\d{1,4}\b", cells[0]) and not cells[0].endswith("-EX"):
                return "agent", "SWP6 評価セット実定義行を検出"

    # (3) SW105 開発対象欄
    sw105_doc = docs.get("SW105")
    if sw105_doc is not None:
        sw105_head = "\n".join(sw105_doc.lines[:30])
        m_105 = re.search(r"^\s*-\s*\*\*開発対象\*\*\s*[:：]\s*(.+)$", sw105_head, re.MULTILINE)
        if m_105:
            val105 = m_105.group(1).strip()
            if "/" not in val105 and not val105.startswith(("（", "(")):
                if "従来型プログラム" in val105 and "エージェント定義" not in val105:
                    return "program", "SW105 開発対象欄"
                if "エージェント定義" in val105 and "従来型プログラム" not in val105:
                    return "agent", "SW105 開発対象欄"

    # (4) 判定不能時は既存互換（.agents/ 存在時は検査継続）
    return "agent", "判定材料未確定のため既存互換モードを維持"


def _resolve_effective_decision1(
    decision1: str,
    api_key_configured: bool,
    observed_modes: List[str],
) -> str:
    """複数文書検証結果または0件対象時の実効 decision1 モード文字列を決定する（UNIT-002 / REQ-001, REQ-002）。"""
    if observed_modes:
        if "off (local_fallback_after_error)" in observed_modes:
            return "off (local_fallback_after_error)"
        for api_mode in ("on (api)", "on (mock)"):
            if api_mode in observed_modes:
                return api_mode
        return observed_modes[0]
    if decision1 == "off":
        return "off (local_rule_fallback)"
    if decision1 == "on":
        return "on (api)"
    return "on (api)" if api_key_configured else "off (local_rule_fallback)"


# ---------------------------------------------------------------------------
# 統合検証実行エンジン
# ---------------------------------------------------------------------------

def _resolve_asdoq_targets(
    root: Path,
    phase: str,
    input_path: Optional[Path],
    profile: str,
    docs: Dict[str, Any],
    skip_report: bool = False,
) -> List[Tuple[Path, str]]:
    """
    関数名：_resolve_asdoq_targets
    戻り値：(検査対象ファイルPath, プロファイル名) のリスト
    引数：root, phase, input_path, profile, docs, skip_report
    関数の概要：
        --input または --phase に応じて ASDoQ / Style 検査の対象ファイル群を決定する。
        Phase 4 かつ --input 省略かつ --skip-report 未指定時は SWP6 を自動包含する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-003, REQ-004) / v7.3.3: UNIT-002 (REQ-003)
    """
    if input_path is not None:
        return [(input_path, profile)]

    targets: List[Tuple[Path, str]] = []
    phase_doc_map = {
        "1": [("SW105", "sw105")],
        "2": [("SWP6", "swp6")],
        "3": [("SW205", "sw205")],
        "4": [] if skip_report else [("SWP6", "swp6")],
        "all": [("SW105", "sw105"), ("SWP6", "swp6"), ("SW205", "sw205")],
    }
    for doc_id, default_prof in phase_doc_map.get(phase, []):
        if doc_id in docs:
            chosen_prof = profile if profile != "general" else default_prof
            targets.append((docs[doc_id].path, chosen_prof))
    # 記入済みの TM101 が実在する場合のみ phase 3/4/all の検査対象へ自動包含（--phase 2 は未同期ノイズ抑止 / v7.3.6 UNIT-020）
    if phase in ("3", "4", "all"):
        tm_path = dada_check.find_artifact(root, "TM101")
        if tm_path is not None and dada_check.is_filled_tm101(tm_path):
            targets.append((tm_path, "general"))
    return targets


def _collect_focus_line_ranges(docs: Dict[str, Any], focus_ids: set[str]) -> List[Tuple[str, int, int]]:
    """変更対象および影響ID群に対応する文書内行範囲一覧を収集する（UNIT-004 / REQ-007）。"""
    ranges: List[Tuple[str, int, int]] = []
    for doc_id, kind in (("SW105", "REQ"), ("SW205", "UNIT")):
        doc = docs.get(doc_id)
        if doc is None:
            continue
        for blk in doc.id_blocks(kind):
            if blk["id"] in focus_ids:
                start_ln = int(blk["lineno"])
                end_ln = blk["lines"][-1][0] if blk["lines"] else start_ln
                ranges.append((doc.rel, start_ln, end_ln))
    swp6 = docs.get("SWP6")
    if swp6 is not None:
        _h, rows = swp6.tc_table()
        for ln, cells in rows:
            tids = dada_check.normalize_id_list(cells[0], "TC") if cells else []
            if tids and tids[0] in focus_ids:
                ranges.append((swp6.rel, ln, ln))
    return ranges


def _is_focus_finding(
    finding: Dict[str, Any],
    focus_ids: set[str],
    focus_files: set[str],
    focus_ranges: Optional[List[Tuple[str, int, int]]] = None,
) -> bool:
    """指摘が変更ID群・行範囲・影響ファイル群に関連するか判定する（UNIT-004 / REQ-007）。"""
    f_path = str(finding.get("file", "")).replace("\\", "/")
    f_line = int(finding.get("line", 0) or 0)
    if focus_ranges and f_line > 0:
        for r_rel, s_ln, e_ln in focus_ranges:
            if f_path == r_rel and s_ln <= f_line <= e_ln:
                return True
    haystack = " ".join([
        f_path,
        str(finding.get("message", "")),
        str(finding.get("section", "")),
        str(finding.get("category", "")),
    ])
    for fid in focus_ids:
        if re.search(rf"\b{re.escape(fid)}\b", haystack):
            return True
    return any(ff in f_path or f_path in ff for ff in focus_files if ff)


def run_verification(
    root: Path,
    phase: str = "all",
    input_path: Optional[Path] = None,
    raw_input: Optional[str] = None,
    profile: str = "general",
    decision1: str = "auto",
    reuse_cache: bool = True,
    no_report: bool = False,
    changed_ids: Optional[List[str]] = None,
    focus_changed: bool = False,
    baseline: Optional[str] = None,
    skip_regression: bool = False,
    include_report: bool = False,
    target: str = "auto",
    decision_model: str = DEFAULT_DECISION_MODEL,
    skip_report: bool = False,
    scale: str = "minor",
    pre_review: bool = False,
    auto_snapshot: bool = False,
    refresh_snapshot: bool = False,
    retry_decision: bool = False,
    forbid_terms: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    関数名：run_verification
    戻り値：検証結果辞書（findings, counts, verdict, cache_status, report_markdown, summary_line, exit_code, decision_model）
    引数：
        root (Path), phase (str), input_path (Optional[Path]), raw_input (Optional[str]),
        profile (str), decision1 (str), reuse_cache (bool), no_report (bool),
        changed_ids (Optional[List[str]]), focus_changed (bool), baseline (Optional[str]),
        skip_regression (bool), include_report (bool), target (str),
        decision_model (str), skip_report (bool)
    関数の概要：
        既存4検査エンジン・変更影響解析・文書/回帰ベースライン検証を単一プロセスで実行し、
        Phase 4 報告書既定包含・Decision 2/キャッシュ透過連携・直交重複排除・変更範囲優先表示・
        対象自動スキップ・統合レポート出力を行う。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-001, REQ-002) / 互換: UNIT-002, UNIT-003
    """
    if decision1 not in VALID_DECISION1_MODES:
        raise ValueError(f"不正な --decision / --decision1 モードです: {decision1}")
    if decision_model not in VALID_DECISION_MODELS:
        raise ValueError(
            f"不正な --decision-model 指定です: {decision_model}（許可値: {', '.join(VALID_DECISION_MODELS)}）"
        )
    if scale not in VALID_SCALES:
        raise ValueError(
            f"不正な --scale 指定です: {scale}（許可値: {', '.join(VALID_SCALES)}）"
        )
    if target not in VALID_TARGETS:
        if _is_target_file_misuse(target, root):
            raise ValueError(
                f"--target にはファイルパスを指定できません（指定値: {target}）。"
                "ファイル指定は --input を使用してください"
            )
        raise ValueError(f"不正な --target 指定です: {target}")
    start_ts = time.perf_counter()

    raw_changed_tokens = dada_regression._normalize_id_tokens(changed_ids)
    # --changed-ids auto 指定時は last_phase_summary.md の「変更セット:」行から ID を抽出・重複排除マージする
    norm_changed_ids: List[str] = []
    for tok in raw_changed_tokens:
        if tok.lower() == "auto":
            for auto_id in _extract_changed_ids_from_summary(root):
                if auto_id not in norm_changed_ids:
                    norm_changed_ids.append(auto_id)
        elif tok not in norm_changed_ids:
            norm_changed_ids.append(tok)
    has_all_changed = any(tok.lower() == "all" for tok in norm_changed_ids)
    effective_scale = "major" if (scale == "major" or has_all_changed) else "minor"
    docs = dada_check.load_docs(root)
    resolved_target, target_reason = _resolve_verification_target(root, target, docs)

    resolved_api_key, _key_source = asdoq_lint.resolve_gemini_api_key(base_dir=root)
    api_key_configured = bool(resolved_api_key)

    resolved_baseline: Optional[Path] = None
    if not skip_regression:
        if baseline is not None:
            cand_b = Path(baseline)
            if not cand_b.is_absolute() and not cand_b.is_file() and (root / cand_b).is_file():
                cand_b = root / cand_b
            if not cand_b.is_file():
                raise ValueError(f"指定されたベースラインファイルが存在しません: {baseline}")
            resolved_baseline = cand_b.resolve()
        else:
            def_b = root / dada_regression.DEFAULT_BASELINE_REL
            if def_b.is_file():
                resolved_baseline = def_b.resolve()

    # 1. キャッシュキーおよび対象ファイル群のSHA-256ハッシュを計算する
    scope_files = _collect_scope_files(root, phase, input_path, resolved_baseline)
    file_hashes = _compute_file_hashes(root, scope_files)
    cache_key = _build_cache_key(
        phase, input_path, root, profile, decision1,
        changed_ids=norm_changed_ids, focus_changed=focus_changed,
        baseline=baseline, skip_regression=skip_regression,
        api_key_configured=api_key_configured,
        include_report=include_report,
        target=target,
        resolved_target=resolved_target,
        decision_model=decision_model,
        skip_report=skip_report,
        scale=effective_scale,
        pre_review=pre_review,
    )
    cache_file = root / VERIFY_CACHE_REL
    scope_label = f"phase={phase}" + (f",input={_rel_path(root, input_path)}" if input_path else "")

    cache_data: Dict[str, Any] = {"entries": {}}
    if cache_file.is_file():
        try:
            loaded = json.loads(cache_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("entries"), dict):
                cache_data = loaded
        except Exception:
            cache_data = {"entries": {}}

    # 2. キャッシュ有効時にSHA-256ハッシュと引数キーを照合し、一致時は解析を省略する
    if reuse_cache:
        entry = cache_data["entries"].get(cache_key)
        if isinstance(entry, dict) and entry.get("file_hashes") == file_hashes:
            elapsed = round(time.perf_counter() - start_ts, 4)
            high_c = int(entry.get("high", 0))
            mid_c = int(entry.get("mid", 0))
            chk_c = int(entry.get("check", 0))
            verdict = "NG" if high_c > 0 else ("WARN" if mid_c > 0 else "OK")
            cached_eff_d1 = str(
                entry.get("effective_decision1")
                or _resolve_effective_decision1(decision1, api_key_configured, [])
            )
            cached_model = str(entry.get("decision_model") or decision_model)
            mode_tag = " | mode=pre-review" if pre_review else ""
            summary_line = (
                f"DADA-VERIFY: {verdict} | scope={scope_label} | "
                f"High={high_c} / Mid={mid_c} / 要確認={chk_c}{mode_tag} | "
                f"cache=HIT | decision1={cached_eff_d1} | model={cached_model} | elapsed={elapsed}s"
            )
            report_md = str(entry.get("report_markdown", ""))
            if not report_md:
                report_md = f"# DADA 統合機械検証レポート\n\n- {summary_line}\n"
            elif "DADA-VERIFY:" in report_md:
                report_md = re.sub(r"DADA-VERIFY:[^\n]*", summary_line, report_md)

            if not no_report:
                out_report = root / CHECK_REPORT_REL
                out_report.parent.mkdir(parents=True, exist_ok=True)
                out_report.write_text(report_md, encoding="utf-8")

            return {
                "exit_code": 1 if high_c > 0 else 0,
                "verdict": verdict,
                "cache_status": "HIT",
                "counts": {HIGH: high_c, MID: mid_c, CHECK: chk_c},
                "summary_line": summary_line,
                "report_markdown": report_md,
                "findings": entry.get("findings", []),
                "deduplicated_count": int(entry.get("deduplicated_count", 0)),
                "decision_model": cached_model,
            }

    cache_status = "MISS" if reuse_cache else "OFF"
    raw_findings: List[Dict[str, Any]] = []
    notes: List[str] = []

    # 2.5 変更影響解析（--changed-ids 指定時 / UNIT-002, UNIT-003 連動）
    focus_id_set: set[str] = {x for x in norm_changed_ids if x.lower() != "all"}
    focus_file_set: set[str] = set()
    impact_tcs: List[str] = []
    impact_evs: List[str] = []
    verify_docs_allowed_ids: Optional[List[str]] = (
        list(norm_changed_ids) if norm_changed_ids else None
    )
    if norm_changed_ids:
        impact_seed_ids = [
            x for x in norm_changed_ids
            if x.lower() != "all" and x.startswith(("REQ-", "UNIT-"))
        ]
        if impact_seed_ids:
            try:
                imp = dada_impact.analyze_impact(root, impact_seed_ids)
            except dada_impact.ImpactError as exc:
                raise ValueError(str(exc)) from exc
            impact_tcs = list(imp.get("impacted_tcs", []))
            impact_evs = list(imp.get("impacted_evs", []))
            focus_id_set.update(imp.get("impacted_units", []))
            focus_id_set.update(imp.get("impacted_reqs", []))
            focus_id_set.update(impact_tcs)
            focus_id_set.update(impact_evs)
            focus_file_set.update(imp.get("impacted_files", []))
            verify_docs_allowed_ids = sorted(focus_id_set)
            notes.append(
                f"[dada_impact] 起点={','.join(impact_seed_ids)} / 影響UNIT={len(imp['impacted_units'])}件 / "
                f"影響TC={len(impact_tcs)}件 / 展開許可ID={len(verify_docs_allowed_ids)}件"
            )
            for cw in imp.get("cycle_warnings", []):
                raw_findings.append({
                    "source": "dada_impact",
                    "section": "変更影響範囲解析",
                    "severity": CHECK,
                    "file": "docs/artifacts/SW205",
                    "line": 0,
                    "rule_id": "",
                    "category": "循環依存警告",
                    "message": cw,
                    "hint": "設計ユニットの依存循環を確認する",
                })
        else:
            notes.append(f"[dada_impact] 起点に REQ/UNIT がないため展開をスキップし指定IDのみ許可 ({','.join(norm_changed_ids)})")

    # 2.6 文書デグレード・回帰ベースライン検証（ベースライン存在時 / UNIT-001, UNIT-003 連動）
    if not skip_regression and resolved_baseline is not None:
        try:
            doc_reg = dada_regression.verify_docs(
                root,
                str(resolved_baseline),
                verify_docs_allowed_ids,
                scale=effective_scale,
            )
            notes.append(f"[dada_regression] 文書デグレード検証実行 (scale={effective_scale}, High={len(doc_reg['findings'])})")
            if not norm_changed_ids and doc_reg["findings"]:
                notes.append(
                    "[dada_regression] ヒント: マイナ改訂のベースライン更新前は "
                    "--changed-ids <起点REQ-ID> または --changed-ids auto を指定してください"
                )
            for df in doc_reg["findings"]:
                d_file, d_line = _parse_location(df["location"])
                raw_findings.append({
                    "source": "dada_regression",
                    "section": "文書デグレード検証",
                    "severity": HIGH,
                    "file": d_file,
                    "line": d_line,
                    "rule_id": "DOC-DEGRADE",
                    "category": "文書デグレード",
                    "message": df["message"],
                    "hint": "変更セット外の凍結記述または廃止IDを前版へ復元する",
                })
            for dw in doc_reg["warnings"]:
                d_file, d_line = _parse_location(dw["location"])
                raw_findings.append({
                    "source": "dada_regression",
                    "section": "文書デグレード検証",
                    "severity": CHECK,
                    "file": d_file,
                    "line": d_line,
                    "rule_id": "DOC-SIG-WARN",
                    "category": "意味極性・数値減少疑義",
                    "message": dw["message"],
                    "hint": "数値・否定表現の削除が意図通りか確認する",
                })

            swp6_doc = docs.get("SWP6")
            if phase in ("4", "all") and swp6_doc is not None and swp6_doc.result_tc_table()[1]:
                tst_reg = dada_regression.verify_tests(
                    root, str(resolved_baseline),
                    impact_tcs=impact_tcs, impact_evs=impact_evs,
                )
                notes.append(f"[dada_regression] 回帰ベースライン検証実行 (High={len(tst_reg['findings'])})")
                for tf in tst_reg["findings"]:
                    t_file, t_line = _parse_location(tf["location"])
                    raw_findings.append({
                        "source": "dada_regression",
                        "section": "回帰ベースライン検証",
                        "severity": HIGH,
                        "file": t_file,
                        "line": t_line,
                        "rule_id": "TEST-REGRESS",
                        "category": "回帰・Carry-over違反",
                        "message": tf["message"],
                        "hint": "全自動テスト実行と正規 Carry-over 書式・対象範囲を確認する",
                    })
        except dada_regression.RegressionError as exc:
            raise ValueError(str(exc)) from exc
    elif not skip_regression and baseline is None:
        notes.append("[dada_regression] 既定ベースライン未作成のため初回開発として回帰比較をスキップした")

    # 3. dada_check の各検査を実行する（v7.3.6 UNIT-010: phase を各検査へ受け渡す）
    dada_sections: List[dada_check.Section] = [
        dada_check.check_trace(root, docs, phase=phase),
        dada_check.check_lint(root, docs, phase=phase),
    ]
    if phase in ("4", "all"):
        dada_sections.append(dada_check.check_code(root, docs))
    dada_sections.append(dada_check.check_status(root, pre_review=pre_review))
    # Phase 4 は --skip-report 指定時を除き自動で report 検査を包含し、他フェーズは --include-report 時のみ実行する（UNIT-004）
    run_report = (not skip_report) if phase == "4" else bool(include_report)
    if run_report:
        dada_sections.append(dada_check.check_report(root, docs, pre_review=pre_review, phase=phase))

    for sec in dada_sections:
        for n in sec.notes:
            notes.append(f"[dada_check] {n}")
        for f in sec.findings:
            f_path, f_line = _parse_location(f.location)
            raw_findings.append({
                "source": "dada_check",
                "section": sec.title,
                "severity": f.severity,
                "file": f_path,
                "line": f_line,
                "rule_id": "",
                "category": sec.title,
                "message": f.message,
                "hint": f.hint,
            })

    # 3.5 --refresh-snapshot: verify_against_snapshot 実行前にスナップショットを更新する（v7.3.6 UNIT-011）
    if refresh_snapshot:
        if input_path is None:
            notes.append("[refresh_snapshot] 複数文書検証（--input 未指定）のためスナップショット事前更新をスキップした")
        else:
            orig_snap_dir = style_check.SNAPSHOT_DIR
            try:
                style_check.SNAPSHOT_DIR = root / "docs" / "process" / ".style_snapshots"
                refreshed_p = style_check.save_snapshot(input_path)
            finally:
                style_check.SNAPSHOT_DIR = orig_snap_dir
            notes.append(f"[refresh_snapshot] 事前更新完了: {_rel_path(root, refreshed_p)}")

    # 3.6 decision_fallback 短期 TTL キャッシュ判定（--no-cache 時も透過有効 / ADR-005 / v7.3.6 UNIT-011）
    api_key_hash16 = hashlib.sha256(resolved_api_key.encode("utf-8")).hexdigest()[:16] if resolved_api_key else ""
    fallback_entry = cache_data.get("decision_fallback") if isinstance(cache_data.get("decision_fallback"), dict) else None
    using_cached_fallback = False
    clear_fallback_on_success = False
    if decision1 == "auto" and not retry_decision and resolved_api_key and fallback_entry:
        try:
            rec_at = float(fallback_entry.get("recorded_at", 0.0))
            ttl_sec = float(fallback_entry.get("ttl_sec", DEFAULT_DECISION_FALLBACK_TTL_SEC))
            same_key = str(fallback_entry.get("api_key_hash", "")) == api_key_hash16
            if same_key and (time.time() - rec_at) < ttl_sec:
                using_cached_fallback = True
        except (TypeError, ValueError):
            using_cached_fallback = False
    new_decision_fallback: Optional[Dict[str, Any]] = None

    # 4. asdoq_lint と style_check を対象文書に対して単一パスで実行する（v7.3.5 UNIT-002 文書単位部分キャッシュ・変更範囲APIスキップ）
    asdoq_targets = _resolve_asdoq_targets(root, phase, input_path, profile, docs, skip_report=skip_report)
    observed_d1_modes: List[str] = []
    doc_verify_cache_read: Dict[str, Any] = {}
    if reuse_cache and isinstance(cache_data.get("doc_verify_cache"), dict):
        doc_verify_cache_read = cache_data["doc_verify_cache"]
    new_doc_verify_entries: Dict[str, Any] = {}
    doc_cache_hits = 0
    total_skipped_l1_slices = 0

    focus_line_ranges: List[Tuple[str, int, int]] = []
    filter_l1_by_focus = bool(focus_changed and norm_changed_ids)
    if filter_l1_by_focus:
        focus_line_ranges = _collect_focus_line_ranges(docs, focus_id_set)

    if asdoq_targets:
        local_dict = root / "tools" / "asdoq_dictionary.json"
        dict_path = local_dict if local_dict.is_file() else (TOOLS_DIR / "asdoq_dictionary.json")
        ruleset = asdoq_lint.load_dictionary(dict_path)
        l1_client = None
        if decision1 in ("auto", "on") and resolved_api_key and not using_cached_fallback:
            l1_client = asdoq_lint.RestDecision1Client(api_key=resolved_api_key)
        l1_fell_back = False

        for target_file, target_prof in asdoq_targets:
            rel_target = _rel_path(root, target_file)
            doc_sha = _sha256_file(target_file)
            focus_ids_sig = ",".join(sorted(norm_changed_ids)) if filter_l1_by_focus else ""
            doc_cache_key = (
                f"{rel_target}|{target_prof}|{phase}|{decision1}|{decision_model}|"
                f"{int(api_key_configured)}|{int(filter_l1_by_focus)}|{focus_ids_sig}"
            )
            cached_doc = doc_verify_cache_read.get(doc_cache_key) if reuse_cache else None
            if (
                reuse_cache
                and isinstance(cached_doc, dict)
                and cached_doc.get("sha256") == doc_sha
                and isinstance(cached_doc.get("confirmed_findings"), list)
                and isinstance(cached_doc.get("style_findings"), list)
            ):
                doc_cache_hits += 1
                cached_d1_mode = str(cached_doc.get("d1_mode") or _resolve_effective_decision1(decision1, api_key_configured, []))
                observed_d1_modes.append(cached_d1_mode)
                skipped_cnt = int(cached_doc.get("skipped_outside_slices", 0))
                total_skipped_l1_slices += skipped_cnt
                notes.append(
                    f"[asdoq_lint] {rel_target} (profile={target_prof}, doc_cache=HIT, "
                    f"decision1={cached_d1_mode}, skipped_l1_slices={skipped_cnt})"
                )
                for f in cached_doc["confirmed_findings"]:
                    raw_findings.append({
                        "source": "asdoq_lint",
                        "section": "ASDoQ 違反例辞書・構造検査",
                        "severity": f["severity"],
                        "file": rel_target,
                        "line": int(f.get("line", 0)),
                        "rule_id": f.get("rule_id", ""),
                        "category": f.get("asdoq_label", ""),
                        "message": f"該当=`{f.get('matched', '')}`",
                        "hint": f.get("hint", ""),
                    })
                for f in cached_doc["style_findings"]:
                    raw_findings.append({
                        "source": "style_check",
                        "section": "日本語推敲・AI-Slop検査",
                        "severity": f["severity"],
                        "file": rel_target,
                        "line": int(f.get("line", 0)),
                        "rule_id": "",
                        "category": f.get("category", ""),
                        "message": f"{f.get('message', '')}（該当: `{f.get('matched', '')}`）",
                        "hint": f.get("hint", ""),
                    })
            else:
                raw_doc = target_file.read_text(encoding="utf-8-sig", errors="replace")

                # 4a. Layer 0 検査と Layer 1 選別（--changed-ids + --focus-changed 時は変更行外スライスを除外）
                layer0 = asdoq_lint.analyze_document_layer0(
                    text=raw_doc,
                    ruleset=ruleset,
                    profile=target_prof,
                    characteristic="all",
                    max_items=25,
                    phase=phase,
                )
                l1_slices = list(layer0["candidate_slices"])
                skipped_outside_slices = 0
                if filter_l1_by_focus and focus_line_ranges:
                    doc_ranges = [(s_ln, e_ln) for r_rel, s_ln, e_ln in focus_line_ranges if r_rel == rel_target]
                    if doc_ranges:
                        filtered_slices = []
                        for sl in l1_slices:
                            sl_line = int(sl.get("line", 0))
                            if sl_line > 0 and any(s_ln <= sl_line <= e_ln for s_ln, e_ln in doc_ranges):
                                filtered_slices.append(sl)
                            else:
                                skipped_outside_slices += 1
                        l1_slices = filtered_slices
                        total_skipped_l1_slices += skipped_outside_slices

                if using_cached_fallback:
                    layer1 = asdoq_lint.evaluate_layer1_decision1(
                        candidate_slices=l1_slices,
                        decision1_mode="off",
                        threshold=0.30,
                        client=None,
                        document_excerpt=raw_doc[:120000],
                        base_dir=root,
                        decision_model=decision_model,
                        profile=target_prof,
                        cache_path=cache_file,
                        use_cache=reuse_cache,
                        tokenizer_mode=layer0.get("tokenizer_mode"),
                    )
                    layer1["decision1_mode"] = "off (cached_local_fallback)"
                elif l1_fell_back:
                    # 先行文書で課金切れ・通信障害が発生済みのため後続文書へもローカル判定を引き継ぐ
                    layer1 = asdoq_lint.evaluate_layer1_decision1(
                        candidate_slices=l1_slices,
                        decision1_mode="off",
                        threshold=0.30,
                        client=None,
                        document_excerpt=raw_doc[:120000],
                        base_dir=root,
                        decision_model=decision_model,
                        profile=target_prof,
                        cache_path=cache_file,
                        use_cache=reuse_cache,
                        tokenizer_mode=layer0.get("tokenizer_mode"),
                    )
                    layer1["decision1_mode"] = "off (local_fallback_after_error)"
                else:
                    layer1 = asdoq_lint.evaluate_layer1_decision1(
                        candidate_slices=l1_slices,
                        decision1_mode=decision1,
                        threshold=0.30,
                        client=l1_client,
                        document_excerpt=raw_doc[:120000],
                        base_dir=root,
                        decision_model=decision_model,
                        profile=target_prof,
                        cache_path=cache_file,
                        use_cache=reuse_cache,
                        tokenizer_mode=layer0.get("tokenizer_mode"),
                    )
                    if layer1["decision1_mode"] == "off (local_fallback_after_error)":
                        l1_fell_back = True
                        if api_key_hash16:
                            new_decision_fallback = {
                                "reason": str(layer1.get("error") or "communication_or_auth_error")[:200],
                                "recorded_at": time.time(),
                                "ttl_sec": DEFAULT_DECISION_FALLBACK_TTL_SEC,
                                "api_key_hash": api_key_hash16,
                            }
                    elif (retry_decision or decision1 == "on") and fallback_entry:
                        clear_fallback_on_success = True
                observed_d1_modes.append(str(layer1["decision1_mode"]))
                notes.append(
                    f"[asdoq_lint] {rel_target} (profile={target_prof}, "
                    f"decision1={layer1['decision1_mode']}, model={layer1.get('model', decision_model)}, "
                    f"slices={len(l1_slices)}, skipped_l1_slices={skipped_outside_slices}, "
                    f"cache_hits={layer1.get('cache_hits', 0)}, doc_cache=MISS)"
                )
                for f in layer0["confirmed_findings"]:
                    raw_findings.append({
                        "source": "asdoq_lint",
                        "section": "ASDoQ 違反例辞書・構造検査",
                        "severity": f["severity"],
                        "file": rel_target,
                        "line": int(f.get("line", 0)),
                        "rule_id": f.get("rule_id", ""),
                        "category": f.get("asdoq_label", ""),
                        "message": f"該当=`{f.get('matched', '')}`",
                        "hint": f.get("hint", ""),
                    })

                # 4b. style_check (AI-Slop)
                style_findings, _style_sum = style_check.lint_markdown_style(target_file)
                for f in style_findings:
                    raw_findings.append({
                        "source": "style_check",
                        "section": "日本語推敲・AI-Slop検査",
                        "severity": f["severity"],
                        "file": rel_target,
                        "line": int(f.get("line", 0)),
                        "rule_id": "",
                        "category": f.get("category", ""),
                        "message": f"{f.get('message', '')}（該当: `{f.get('matched', '')}`）",
                        "hint": f.get("hint", ""),
                    })

                new_doc_verify_entries[doc_cache_key] = {
                    "sha256": doc_sha,
                    "d1_mode": str(layer1["decision1_mode"]),
                    "confirmed_findings": layer0["confirmed_findings"],
                    "style_findings": style_findings,
                    "skipped_outside_slices": skipped_outside_slices,
                }

            # スナップショット意味保持検証 (verify) は常に最新スナップショットへ照合する
            snap_info = _find_style_snapshot(root, target_file, raw_input)
            if snap_info is not None:
                _snap_path, snap_target_arg = snap_info
                orig_snap_dir = style_check.SNAPSHOT_DIR
                try:
                    style_check.SNAPSHOT_DIR = root / "docs" / "process" / ".style_snapshots"
                    high_issues, chk_issues, _v_sum = style_check.verify_against_snapshot(snap_target_arg)
                finally:
                    style_check.SNAPSHOT_DIR = orig_snap_dir
                for hi in high_issues:
                    raw_findings.append({
                        "source": "style_check",
                        "section": "推敲意味保持検証 (verify)",
                        "severity": HIGH,
                        "file": rel_target,
                        "line": 0,
                        "rule_id": "STYLE-VERIFY-HIGH",
                        "category": "意味保持違反",
                        "message": hi,
                        "hint": "推敲前のID・数値・見出し・表構造を復元する",
                    })
                for ci in chk_issues:
                    raw_findings.append({
                        "source": "style_check",
                        "section": "推敲意味保持検証 (verify)",
                        "severity": CHECK,
                        "file": rel_target,
                        "line": 0,
                        "rule_id": "STYLE-VERIFY-CHECK",
                        "category": "意味極性変化疑義",
                        "message": ci,
                        "hint": "否定・義務表現の意図を確認する",
                    })

    # 4.5 プリフライト追加検査（--forbid-terms・表キャプション不要空白揺れ / v7.3.6 UNIT-011）
    norm_forbid_terms: List[str] = []
    if forbid_terms:
        seen_ft = set()
        for raw_ft in forbid_terms:
            for part in re.split(r"[,、]+", str(raw_ft)):
                tok = part.strip()
                if tok and tok not in seen_ft:
                    seen_ft.add(tok)
                    norm_forbid_terms.append(tok)

    preflight_files: List[Path] = [tf for tf, _prof in asdoq_targets]
    if phase in ("4", "all") and norm_forbid_terms:
        for src_p in dada_check.iter_source_files(root):
            if src_p not in preflight_files:
                preflight_files.append(src_p)

    for pf in preflight_files:
        if not pf.is_file():
            continue
        rel_pf = _rel_path(root, pf)
        pf_lines = pf.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        in_fence = False
        is_md = pf.suffix.lower() == ".md"
        for lno, pline in enumerate(pf_lines, start=1):
            if is_md and re.match(r"^\s*```", pline):
                in_fence = not in_fence
                continue
            if norm_forbid_terms:
                for term in norm_forbid_terms:
                    if term in pline:
                        raw_findings.append({
                            "source": "dada_verify",
                            "section": "プリフライト禁止語検査",
                            "severity": HIGH,
                            "file": rel_pf,
                            "line": lno,
                            "rule_id": "FORBID-TERM",
                            "category": "禁止語残存",
                            "message": f"指定禁止語 `{term}` が残存しています",
                            "hint": f"`--forbid-terms` の対象語句 `{term}` を新用語へ置換または削除する",
                        })
            if is_md and not in_fence and pf in [t for t, _ in asdoq_targets]:
                if TABLE_CAPTION_SPACE_RE.match(pline):
                    raw_findings.append({
                        "source": "dada_verify",
                        "section": "プリフライト表キャプション検査",
                        "severity": MID,
                        "file": rel_pf,
                        "line": lno,
                        "rule_id": "TABLE-CAPTION-SPACE",
                        "category": "表キャプション空白揺れ",
                        "message": f"表キャプション行に不要な空白揺れがあります: `{pline.strip()}`",
                        "hint": "正規形 `**表1：タイトル**` のように不要な空白を除去する",
                    })

    # 5. agent_def_check の実行（Phase 3 / 4 / all かつ .agents 存在時、従来型プログラム時は自動スキップ）
    if phase in ("3", "4", "all") and (root / ".agents").is_dir():
        if resolved_target == "program":
            notes.append(f"[agent_def_check] 開発対象=program のため自動スキップした（理由: {target_reason}）")
        else:
            def_files = agent_def_check.iter_definition_files(root, list(agent_def_check.DEFAULT_SCAN_DIRS))
            adc_sections = [
                agent_def_check.check_skill(root, def_files),
                agent_def_check.check_command(root, def_files),
                agent_def_check.check_pokayoke(root, def_files),
            ]
            if phase in ("4", "all"):
                adc_sections.append(agent_def_check.check_unit(root))
                adc_sections.append(agent_def_check.check_eval(root))

            for sec in adc_sections:
                for n in sec.notes:
                    notes.append(f"[agent_def_check] {n}")
                for f in sec.findings:
                    f_path, f_line = _parse_location(f.location)
                    raw_findings.append({
                        "source": "agent_def_check",
                        "section": sec.title,
                        "severity": f.severity,
                        "file": f_path,
                        "line": f_line,
                        "rule_id": "",
                        "category": sec.title,
                        "message": f.message,
                        "hint": f.hint,
                    })

    # 6. 直交正規化による重複排除と集計
    deduped, removed_count = deduplicate_findings(raw_findings)
    if focus_changed and norm_changed_ids:
        focus_ranges = _collect_focus_line_ranges(docs, focus_id_set)
        for item in deduped:
            item["priority_changed"] = _is_focus_finding(item, focus_id_set, focus_file_set, focus_ranges)
        deduped.sort(
            key=lambda x: (
                0 if x.get("priority_changed") else 1,
                SEVERITY_RANK.get(x["severity"], 9),
                x.get("file", ""),
                x.get("line", 0),
            )
        )
    counts = {
        HIGH: sum(1 for x in deduped if x["severity"] == HIGH),
        MID: sum(1 for x in deduped if x["severity"] == MID),
        CHECK: sum(1 for x in deduped if x["severity"] == CHECK),
    }
    # 6.5 --auto-snapshot 処理（単一文書かつ High=0 のときのみ更新 / v7.3.5 UNIT-002）
    auto_snapshot_updated = False
    if auto_snapshot:
        if input_path is None:
            notes.append("[auto_snapshot] 複数文書検証（--input 未指定）のためスナップショット更新をスキップした")
        elif counts[HIGH] > 0:
            notes.append(f"[auto_snapshot] High={counts[HIGH]} のためスナップショット更新をスキップした")
        else:
            orig_snap_dir = style_check.SNAPSHOT_DIR
            try:
                style_check.SNAPSHOT_DIR = root / "docs" / "process" / ".style_snapshots"
                snap_saved = style_check.save_snapshot(input_path)
            finally:
                style_check.SNAPSHOT_DIR = orig_snap_dir
            auto_snapshot_updated = True
            notes.append(f"[auto_snapshot] 更新完了: {_rel_path(root, snap_saved)}")

    notes.append(
        f"[v7.3.5_opt] doc_cache_hits={doc_cache_hits} | skipped_l1_slices={total_skipped_l1_slices}"
    )

    verdict = "NG" if counts[HIGH] > 0 else ("WARN" if counts[MID] > 0 else "OK")
    elapsed = round(time.perf_counter() - start_ts, 4)

    effective_decision1 = _resolve_effective_decision1(decision1, api_key_configured, observed_d1_modes)
    mode_tag = " | mode=pre-review" if pre_review else ""
    summary_line = (
        f"DADA-VERIFY: {verdict} | scope={scope_label} | "
        f"High={counts[HIGH]} / Mid={counts[MID]} / 要確認={counts[CHECK]}{mode_tag} | "
        f"cache={cache_status} | decision1={effective_decision1} | model={decision_model} | elapsed={elapsed}s"
    )

    report_md = render_verify_report(
        summary_line=summary_line,
        verdict=verdict,
        counts=counts,
        findings=deduped,
        notes=notes,
        removed_count=removed_count,
        phase=phase,
        profile=profile,
        decision1=effective_decision1,
        cache_status=cache_status,
        changed_ids=norm_changed_ids if focus_changed else None,
        decision_model=decision_model,
        pre_review=pre_review,
    )

    # 7. レポート出力およびキャッシュ保存（--no-report 時はファイル出力を抑止）
    if not no_report:
        out_report = root / CHECK_REPORT_REL
        out_report.parent.mkdir(parents=True, exist_ok=True)
        out_report.write_text(report_md, encoding="utf-8")

        # ステップ4で asdoq_lint が更新した slice_decision_cache を上書き消去しないよう再読込して追記する
        latest_cache_data: Dict[str, Any] = {"entries": {}}
        if cache_file.is_file():
            try:
                loaded_latest = json.loads(cache_file.read_text(encoding="utf-8"))
                if isinstance(loaded_latest, dict):
                    latest_cache_data = loaded_latest
            except Exception:
                latest_cache_data = {"entries": {}}
        if not isinstance(latest_cache_data.get("entries"), dict):
            latest_cache_data["entries"] = {}
        if reuse_cache and new_doc_verify_entries:
            existing_doc_cache = latest_cache_data.get("doc_verify_cache")
            if not isinstance(existing_doc_cache, dict):
                existing_doc_cache = {}
            existing_doc_cache.update(new_doc_verify_entries)
            latest_cache_data["doc_verify_cache"] = existing_doc_cache
        if new_decision_fallback is not None:
            latest_cache_data["decision_fallback"] = new_decision_fallback
        elif clear_fallback_on_success and "decision_fallback" in latest_cache_data:
            del latest_cache_data["decision_fallback"]

        latest_cache_data["entries"][cache_key] = {
            "file_hashes": file_hashes,
            "high": counts[HIGH],
            "mid": counts[MID],
            "check": counts[CHECK],
            "verdict": verdict,
            "scope": scope_label,
            "effective_decision1": effective_decision1,
            "decision_model": decision_model,
            "deduplicated_count": removed_count,
            "findings": deduped[:MAX_RENDER_ITEMS],
            "report_markdown": report_md,
            "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(latest_cache_data, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "exit_code": 1 if counts[HIGH] > 0 else 0,
        "verdict": verdict,
        "cache_status": cache_status,
        "counts": counts,
        "summary_line": summary_line,
        "report_markdown": report_md,
        "findings": deduped,
        "deduplicated_count": removed_count,
        "decision_model": decision_model,
        "doc_cache_hits": doc_cache_hits,
        "skipped_l1_slices": total_skipped_l1_slices,
        "auto_snapshot_updated": auto_snapshot_updated,
    }


def render_verify_report(
    summary_line: str,
    verdict: str,
    counts: Dict[str, int],
    findings: List[Dict[str, Any]],
    notes: List[str],
    removed_count: int,
    phase: str,
    profile: str,
    decision1: str,
    cache_status: str,
    changed_ids: Optional[List[str]] = None,
    decision_model: str = DEFAULT_DECISION_MODEL,
    pre_review: bool = False,
) -> str:
    """
    関数名：render_verify_report
    戻り値：Markdown形式の統合検証レポート文字列
    引数：summary_line, verdict, counts, findings, notes, removed_count, phase, profile, decision1, cache_status, changed_ids, decision_model, pre_review
    関数の概要：統合機械検証の全指摘と直交重複排除結果を人間・AIが読みやすいMarkdownに整形する。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-007) / v7.3.4: UNIT-003 (REQ-002)
    """
    mode_suffix = " / mode=`pre-review`" if pre_review else ""
    lines = [
        "# DADA 統合機械検証レポート (dada_verify.py)",
        "",
        f"- 実行日時: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 対象フェーズ: `{phase}` / プロファイル: `{profile}` / `--decision`: `{decision1}` / `--decision-model`: `{decision_model}` / キャッシュ: `{cache_status}`{mode_suffix}",
        f"- 判定: **{verdict}**（High {counts[HIGH]} / Mid {counts[MID]} / 要確認 {counts[CHECK]} / 重複統合 {removed_count} 件）",
        "",
        "## 1. 検査サマリ情報",
    ]
    if notes:
        for n in notes:
            lines.append(f"- {n}")
    else:
        lines.append("- 特記事項なし")

    focus_suffix = f"（変更ID優先表示: {', '.join(changed_ids)}）" if changed_ids else ""
    lines.extend(["", f"## 2. 検出された指摘一覧（直交重複排除済み）{focus_suffix}"])
    if not findings:
        lines.append("- 指摘なし")
    else:
        for f in findings[:MAX_RENDER_ITEMS]:
            loc = f"{f['file']}:{f['line']}" if f.get("line", 0) > 0 else (f.get("file") or "-")
            srcs = ",".join(f.get("sources", [f.get("source", "")]))
            hint_part = f"（対応: {f['hint']}）" if f.get("hint") else ""
            prio_tag = "[優先:変更範囲] " if f.get("priority_changed") else ""
            lines.append(
                f"- {prio_tag}[{f['severity']}] {loc} ({f['normalized_category']} / {srcs}): "
                f"{f['message']}{hint_part}"
            )
        if len(findings) > MAX_RENDER_ITEMS:
            lines.append(f"- ...他 {len(findings) - MAX_RENDER_ITEMS} 件省略（上位 {MAX_RENDER_ITEMS} 件を表示）")

    lines.extend(["", summary_line, ""])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI エントリポイント
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：設定済み ArgumentParser インスタンス
    引数：なし
    関数の概要：SW205 表5-4のACI仕様に準拠したCLI引数パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-001, REQ-002) / 互換: UNIT-008
    """
    parser = argparse.ArgumentParser(
        description="DADAプロセス v7.3.0 統合機械検証CLI (dada_verify.py)"
    )
    parser.add_argument(
        "--phase",
        default="all",
        choices=list(VALID_PHASES),
        help="検証対象フェーズ (1, 2, 3, 4, all / 既定: all)",
    )
    # --target はファイル誤指定時の案内メッセージを出力するため choices を外し main() で検証する（UNIT-004）
    parser.add_argument(
        "--target",
        default="auto",
        help="開発対象の種別判定モード (auto, program, agent / 既定: auto。ファイルパス指定不可)",
    )
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument(
        "--input",
        dest="input",
        default=None,
        help="検査対象の個別Markdownファイルパス (.md / 任意)",
    )
    input_group.add_argument(
        "--file",
        dest="input",
        default=None,
        help="検査対象の個別Markdownファイルパス (.md / --input エイリアス)",
    )
    parser.add_argument(
        "--profile",
        default="general",
        choices=list(VALID_PROFILES),
        help="ASDoQ文書種別プロファイル (sw105, swp6, sw205, general / 既定: general)",
    )
    parser.add_argument(
        "--decision",
        "--decision1",
        dest="decision1",
        default="auto",
        choices=list(VALID_DECISION1_MODES),
        help="Google Decisions 連携モード (auto, on, off / 既定: auto、--decision1 後方互換)",
    )
    parser.add_argument(
        "--decision-model",
        dest="decision_model",
        default=DEFAULT_DECISION_MODEL,
        choices=list(VALID_DECISION_MODELS),
        help="Google Decisions 使用モデル (gemini-decision-2, gemini-decision-1 / 既定: gemini-decision-2)",
    )
    parser.add_argument(
        "--reuse-cache",
        action="store_true",
        help="docs/process/.verify_cache.json のSHA-256キャッシュを再利用する（既定有効、後方互換維持）",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="SHA-256キャッシュを利用せず強制的に全検証を再実行する（cache=OFF）",
    )
    parser.add_argument(
        "--auto-snapshot",
        action="store_true",
        help="単一文書検証（--input 指定）かつ High=0 時に style_check スナップショットを自動更新する",
    )
    parser.add_argument(
        "--refresh-snapshot",
        action="store_true",
        help="仕様・指摘修正時に、verify_against_snapshot 実行前にスナップショットを更新する",
    )
    parser.add_argument(
        "--retry-decision",
        action="store_true",
        help="decision_fallback 短期 TTL キャッシュを無視して外部判定 API を強制再試行する",
    )
    parser.add_argument(
        "--forbid-terms",
        nargs="+",
        default=None,
        help="残存を禁止する旧用語（カンマ区切りまたは複数指定可。検出時は High/FORBID-TERM）",
    )
    parser.add_argument(
        "--emit-evidence",
        action="store_true",
        help="Phase 4 証拠バンドル JSON（docs/process/phase4_evidence.json）を出力する",
    )
    parser.add_argument(
        "--test-cmd",
        default=None,
        help="--emit-evidence 時に実行する単体テストコマンド",
    )
    parser.add_argument(
        "--verify-evidence",
        action="store_true",
        help="docs/process/phase4_evidence.json の全ファイル SHA-256 と SWP6 突合整合を検証する",
    )
    parser.add_argument(
        "--skip-report",
        action="store_true",
        help="Phase 4 検証時に SWP6 5〜6章（dada_check.py report 相当）の報告書検証を除外する",
    )
    parser.add_argument(
        "--include-report",
        action="store_true",
        help="Phase 4 以外で SWP6 5〜6章（dada_check.py report 相当）の総合テスト報告書検証を実行する（後方互換）",
    )
    parser.add_argument(
        "--pre-review",
        action="store_true",
        help="独立レビュー前モード（解決済（再確認待ち）の High のみ要確認扱いとし mode=pre-review を明記）",
    )
    parser.add_argument(
        "--changed-ids",
        nargs="+",
        default=None,
        help="改訂変更対象の REQ-ID または UNIT-ID 一覧（全面リベース時は all 指定可）",
    )
    parser.add_argument(
        "--scale",
        default="minor",
        choices=list(VALID_SCALES),
        help="改訂検証スケール (minor / major、既定: minor。major 時は凍結改変 High を抑止)",
    )
    parser.add_argument(
        "--focus-changed",
        action="store_true",
        help="--changed-ids に関連する指摘を先頭セクションへ優先表示する",
    )
    parser.add_argument(
        "--baseline",
        default=None,
        help="回帰・文書ベースラインJSONパス（既定: docs/process/.regression_baseline.json）",
    )
    parser.add_argument(
        "--skip-regression",
        action="store_true",
        help="ベースライン比較（UNIT-003 連動）を明示的にスキップする",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="DADA-VERIFY 1行要約のみを標準出力へ表示する",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="docs/process/check_report.md への出力を抑止する",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="導入済み DADA プロセスの版数（.agents/DADA_VERSION）を表示して終了する",
    )
    parser.add_argument(
        "--root",
        default=None,
        help="リポジトリルートパス（既定: 本ツールの親の親）",
    )
    return parser


def _collect_evidence_hashes(root: Path) -> Dict[str, str]:
    """証拠バンドル検証対象の文書・ツール・テストファイルの SHA-256 マニフェストを作成する（v7.3.6 UNIT-014）。"""
    hashes: Dict[str, str] = {}
    candidates: List[Path] = []
    art = root / "docs" / "artifacts"
    if art.is_dir():
        for p in sorted(art.glob("*.md")):
            candidates.append(p)
    for dname in ("tools", "tests", "src"):
        dp = root / dname
        if dp.is_dir():
            for p in sorted(dp.rglob("*.py")):
                if "__pycache__" in p.parts:
                    continue
                candidates.append(p)
    for p in candidates:
        hashes[_rel_path(root, p)] = _sha256_file(p)
    return hashes


def _reconcile_swp6_results(root: Path) -> Dict[str, Any]:
    """SWP6 4 章 TC-ID と 5.2 節結果表の突合要約を返す（v7.3.6 UNIT-014）。"""
    docs = dada_check.load_docs(root)
    swp6 = docs.get("SWP6")
    if swp6 is None:
        return {"ok": False, "matched": 0, "mismatched": 0, "missing": ["SWP6_NOT_FOUND"]}
    _ph, p_rows = swp6.tc_table()
    r_hdr, r_rows = swp6.result_tc_table()
    col_res = swp6.column(r_hdr, "検査結果") if r_hdr else -1
    plan_ids = [
        dada_check.normalize_id_list(cells[0], "TC")[0]
        for _ln, cells in p_rows
        if dada_check.normalize_id_list(cells[0], "TC")
        and not dada_check.normalize_id_list(cells[0], "TC")[0].endswith("-EX")
    ]
    res_map: Dict[str, str] = {}
    for _ln, cells in r_rows:
        ids = dada_check.normalize_id_list(cells[0], "TC")
        if ids and not ids[0].endswith("-EX"):
            res_map[ids[0]] = cells[col_res].strip() if 0 <= col_res < len(cells) else ""
    matched = 0
    mismatched = 0
    missing: List[str] = []
    for tid in plan_ids:
        if tid not in res_map:
            missing.append(tid)
        else:
            val = res_map[tid]
            if val and ("Pass" in val or "Carry-over" in val) and "Fail" not in val:
                matched += 1
            else:
                mismatched += 1
    return {
        "ok": (len(missing) == 0 and mismatched == 0),
        "matched": matched,
        "mismatched": mismatched,
        "missing": missing,
    }


def _detect_default_test_cmd(root: Path) -> str:
    """テスト構成（tests/ 直下 vs tests/app/ 分離）に応じた既定テストコマンドを選択する（v7.3.6 UNIT-018）。"""
    tests_dir = root / "tests"
    app_dir = tests_dir / "app"
    has_root_tests = tests_dir.is_dir() and any(tests_dir.glob("test_*.py"))
    if not has_root_tests and app_dir.is_dir():
        return "python -B -m unittest discover -s tests/app"
    return "python -B -m unittest discover -s tests"


def emit_evidence_bundle(
    root: Path,
    test_cmd: Optional[str] = None,
    verify_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """docs/process/phase4_evidence.json（証拠バンドル）を生成・保存する（v7.3.6 UNIT-014, UNIT-018）。"""
    import shlex
    import subprocess

    cmd_str = test_cmd or _detect_default_test_cmd(root)
    test_result: Dict[str, Any] = {
        "ran": 0,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "elapsed_sec": 0.0,
        "exit_code": 0,
    }
    t0 = time.perf_counter()
    try:
        tokens = [
            t[1:-1] if len(t) >= 2 and t[0] == '"' and t[-1] == '"' else t
            for t in shlex.split(cmd_str, posix=False)
        ]
        child_env = dict(os.environ)
        child_env["PYTHONDONTWRITEBYTECODE"] = "1"
        src_dir = root / "src"
        if src_dir.is_dir():
            existing_pp = child_env.get("PYTHONPATH", "")
            src_str = str(src_dir.resolve())
            child_env["PYTHONPATH"] = f"{src_str}{os.pathsep}{existing_pp}" if existing_pp else src_str
        proc = subprocess.run(
            tokens,
            cwd=str(root),
            env=child_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
        out_all = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m_ran = re.search(r"Ran\s+(\d+)\s+tests?\s+in\s+([\d.]+)s", out_all)
        if m_ran:
            test_result["ran"] = int(m_ran.group(1))
            test_result["elapsed_sec"] = float(m_ran.group(2))
        else:
            test_result["elapsed_sec"] = round(time.perf_counter() - t0, 4)
        m_fail = re.search(r"failures=(\d+)", out_all)
        m_err = re.search(r"errors=(\d+)", out_all)
        m_skip = re.search(r"skipped=(\d+)", out_all)
        test_result["failures"] = int(m_fail.group(1)) if m_fail else 0
        test_result["errors"] = int(m_err.group(1)) if m_err else 0
        test_result["skipped"] = int(m_skip.group(1)) if m_skip else 0
        test_result["exit_code"] = int(proc.returncode)
        if test_result["exit_code"] != 0:
            test_result["warning"] = f"test command exited with {test_result['exit_code']}"
        elif test_result["ran"] == 0:
            test_result["warning"] = "no tests discovered (ran=0)"
    except Exception as exc:
        test_result["exit_code"] = 2
        test_result["errors"] = 1
        test_result["error_detail"] = str(exc)[:200]
        test_result["warning"] = f"test execution error: {str(exc)[:120]}"

    file_hashes = _collect_evidence_hashes(root)
    counts = (verify_result or {}).get("counts", {})
    skip_violations = sum(
        1 for f in (verify_result or {}).get("findings", [])
        if "Skip" in str(f.get("message", "")) or "skipTest" in str(f.get("message", ""))
    )
    swp6_rec = _reconcile_swp6_results(root)
    payload: Dict[str, Any] = {
        "schema_version": "1.0",
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "test_cmd": cmd_str,
        "test_result": test_result,
        "file_hashes": file_hashes,
        "frozen_diff_summary": {
            "checked": bool(verify_result is not None),
            "high_count": int(counts.get(HIGH, 0)) if isinstance(counts, dict) else 0,
        },
        "static_audit": {
            "skip_violations": skip_violations,
            "high_count": int(counts.get(HIGH, 0)) if isinstance(counts, dict) else 0,
            "mid_count": int(counts.get(MID, 0)) if isinstance(counts, dict) else 0,
        },
        "swp6_reconcile": swp6_rec,
    }
    ev_path = root / EVIDENCE_BUNDLE_REL
    ev_path.parent.mkdir(parents=True, exist_ok=True)
    ev_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def verify_evidence_bundle(root: Path) -> Tuple[int, str]:
    """docs/process/phase4_evidence.json のハッシュ整合と SWP6 突合を決定論検証する（v7.3.6 UNIT-014）。"""
    ev_path = root / EVIDENCE_BUNDLE_REL
    if not ev_path.is_file():
        return 1, f"EVIDENCE-VERIFY: NG | reason=missing ({EVIDENCE_BUNDLE_REL.as_posix()})"
    try:
        data = json.loads(ev_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return 2, f"EVIDENCE-VERIFY: ERROR | reason=corrupt_json ({exc})"
    if not isinstance(data, dict) or not isinstance(data.get("file_hashes"), dict):
        return 2, "EVIDENCE-VERIFY: ERROR | reason=invalid_schema"

    mismatched_files: List[str] = []
    for rel_p, expected_sha in sorted(data["file_hashes"].items()):
        fp = root / rel_p
        if not fp.is_file() or _sha256_file(fp) != expected_sha:
            mismatched_files.append(rel_p)
    swp6_rec = _reconcile_swp6_results(root)
    if mismatched_files:
        return 1, f"EVIDENCE-VERIFY: NG | hash_mismatch={len(mismatched_files)} | sample={','.join(mismatched_files[:5])}"
    if not swp6_rec.get("ok"):
        return 1, f"EVIDENCE-VERIFY: NG | swp6_reconcile=NG | mismatched={swp6_rec.get('mismatched')} | missing={len(swp6_rec.get('missing', []))}"
    tr = data.get("test_result")
    if isinstance(tr, dict):
        tr_exit = int(tr.get("exit_code", 0))
        tr_ran = int(tr.get("ran", 0))
        if tr_exit != 0 or tr_ran == 0:
            reason = f"test_exit={tr_exit}" if tr_exit != 0 else "ran=0"
            return 1, f"EVIDENCE-VERIFY: NG | test_result={reason}"
    return 0, f"EVIDENCE-VERIFY: OK | files={len(data['file_hashes'])} | swp6_matched={swp6_rec.get('matched')}"


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：終了コード (0=Highなし, 1=Highあり, 2=実行エラー)
    引数：argv (Optional[List[str]]) - コマンドライン引数（None時はsys.argv[1:]）
    関数の概要：引数の事前検証、APIキー確認、統合検証実行、および出力と終了コード返却を行う。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-003, REQ-004, REQ-008)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    # 1. ルートディレクトリの検証
    root = Path(args.root).resolve() if args.root else TOOLS_DIR.parent.resolve()
    if not root.is_dir():
        print(f"[ERROR] 指定されたルートディレクトリが存在しません: {root}", file=sys.stderr)
        return 2

    # 1.2 --version 指定時は .agents/DADA_VERSION を表示して終了コード 0 を返す（UNIT-002 / REQ-005）
    if args.version:
        print(f"DADAProcess v{read_dada_version(root)}")
        return 0

    # 1.3 --verify-evidence 単独実行時は証拠バンドル整合検証のみ実行する（v7.3.6 UNIT-014）
    if args.verify_evidence and not args.emit_evidence:
        ev_code, ev_msg = verify_evidence_bundle(root)
        print(ev_msg)
        return ev_code

    # 1.5 --target 指定値の検証（ファイルパス誤指定時は --input 案内を出して終了コード 2）
    raw_target = str(args.target)
    if raw_target not in VALID_TARGETS:
        if _is_target_file_misuse(raw_target, root):
            print(
                f"[ERROR] --target にはファイルパスを指定できません（指定値: {raw_target}）。"
                "ファイル指定は --input を使用してください。",
                file=sys.stderr,
            )
            return 2
        print(
            f"[ERROR] 不正な --target 指定です: {raw_target}（有効値: {', '.join(VALID_TARGETS)}）",
            file=sys.stderr,
        )
        return 2

    # 2. --input / --file ファイルの存在検証
    resolved_input: Optional[Path] = None
    if args.input is not None:
        cand = Path(args.input)
        if not cand.is_absolute() and not cand.is_file() and (root / cand).is_file():
            cand = root / cand
        if not cand.is_file():
            print(f"[ERROR] 指定された入力ファイルが存在しません: {args.input}", file=sys.stderr)
            return 2
        resolved_input = cand.resolve()

    # 3. --decision on / --decision1 on 時の GEMINI_API_KEY 事前検証（未設定時は外部通信・推測補完なしで終了コード2）
    if args.decision1 == "on":
        api_key, _source = asdoq_lint.resolve_gemini_api_key(base_dir=root)
        if not api_key:
            print(
                "[ERROR] --decision on / --decision1 on が指定されましたが、GEMINI_API_KEY（環境変数 / .env.local / .env）"
                "が設定されていません。既定の --decision auto または --decision off を使用するか APIキーを設定してください。",
                file=sys.stderr,
            )
            return 2

    # 4. 統合検証の実行（既定でキャッシュ有効、--no-cache 指定時のみ無効）
    use_cache = not bool(args.no_cache)
    norm_changed = dada_regression._normalize_id_tokens(args.changed_ids) if args.changed_ids else None
    try:
        result = run_verification(
            root=root,
            phase=args.phase,
            input_path=resolved_input,
            raw_input=args.input,
            profile=args.profile,
            decision1=args.decision1,
            reuse_cache=use_cache,
            no_report=args.no_report,
            changed_ids=norm_changed,
            focus_changed=args.focus_changed,
            baseline=args.baseline,
            skip_regression=args.skip_regression,
            include_report=args.include_report,
            target=args.target,
            decision_model=args.decision_model,
            skip_report=args.skip_report,
            scale=args.scale,
            pre_review=bool(args.pre_review),
            auto_snapshot=bool(args.auto_snapshot),
            refresh_snapshot=bool(args.refresh_snapshot),
            retry_decision=bool(args.retry_decision),
            forbid_terms=args.forbid_terms,
        )
    except (asdoq_lint.InputDocumentError, asdoq_lint.DictionaryValidationError, ValueError, RuntimeError) as exc:
        print(f"[ERROR] 検証実行エラー: {exc}", file=sys.stderr)
        return 2

    # 4.5 --emit-evidence 指定時は証拠バンドル JSON を出力する（v7.3.6 UNIT-014, UNIT-018）
    if args.emit_evidence:
        ev_payload = emit_evidence_bundle(root, test_cmd=args.test_cmd, verify_result=result)
        ev_tr = ev_payload["test_result"]
        ev_ok = (
            int(ev_tr.get("exit_code", 0)) == 0
            and int(ev_tr.get("ran", 0)) > 0
            and bool(ev_payload["swp6_reconcile"]["ok"])
        )
        ev_label = "OK" if ev_ok else "WARN"
        warn_suffix = f" | warning={ev_tr['warning']}" if ev_tr.get("warning") else ""
        ev_line = (
            f"EVIDENCE-EMIT: {ev_label} | path={EVIDENCE_BUNDLE_REL.as_posix()} | "
            f"files={len(ev_payload['file_hashes'])} | "
            f"ran={ev_tr.get('ran', 0)} | "
            f"test_exit={ev_tr['exit_code']} | "
            f"swp6_ok={ev_payload['swp6_reconcile']['ok']}{warn_suffix}"
        )
        print(ev_line)

    # 5. 出力と終了コード返却
    if args.summary:
        print(result["summary_line"])
    else:
        print(result["report_markdown"])
    return int(result["exit_code"])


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
