#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/eval_harness.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    エージェント定義の複数回試行評価ハーネス（v7.3.0 / UNIT-005対応）。
    Python 3.8+ 標準ライブラリのみで動作し、eval_logs/ と eval_work/ の物理分離、
    skip_existing によるレジューム実行、局所リトライと FAIL (harness_error) 記録によるバッチ完走、
    16,000文字境界でのインライン/ファイル参照自動切替、ADR-002 準拠の decision2_first 1次採点閾値判定、
    最低基準・ベースライン緩和違反および eval_logs/ 混入検知、
    ならびに docs/process/eval_report.md 形式への集計表書き出しを提供する。
対応機能ID（トレーサビリティ）：
    UNIT-005 (REQ-004) / v7.3.3: UNIT-004 (REQ-007) / v7.3.5: UNIT-005 (REQ-008)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from tools.asdoq_lint import (
        DECISIONS_MODEL_ID,
        MockDecision1Client,
        RestDecision1Client,
        redact_api_key_text,
        resolve_gemini_api_key,
    )
except ImportError:
    _TOOLS_DIR = Path(__file__).resolve().parent
    if str(_TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(_TOOLS_DIR))
    from asdoq_lint import (
        DECISIONS_MODEL_ID,
        MockDecision1Client,
        RestDecision1Client,
        redact_api_key_text,
        resolve_gemini_api_key,
    )


# ---------------------------------------------------------------------------
# 定数定義（データ定義コメント付き）
# ---------------------------------------------------------------------------

# 既定のディレクトリ・レポート出力先パス
DEFAULT_LOGS_DIR = "eval_logs"
DEFAULT_WORK_DIR = "eval_work"
DEFAULT_REPORT_PATH = "docs/process/eval_report.md"

# 許可される採点モード一覧（SW205 表5-5 準拠）
VALID_JUDGE_MODES: Tuple[str, ...] = ("ev_batch", "decision2_first", "per_trial")

# 長文応答インライン/ファイル参照切替上限の既定値および最小許容値
DEFAULT_MAX_OUTPUT_CHARS = 16000
MIN_MAX_OUTPUT_CHARS = 8001

# 局所リトライ回数の既定値および許容範囲（0〜1）
DEFAULT_MAX_RETRIES = 1
VALID_MAX_RETRIES: Tuple[int, ...] = (0, 1)

# ADR-002 に基づく decision2_first 1次採点閾値（>=0.85 合格, <=0.15 不合格, 中間は上位Judge委譲）
DECISION2_PASS_THRESHOLD = 0.85
DECISION2_FAIL_THRESHOLD = 0.15

# 重要度別の最低評価基準（試行回数, 合格率閾値）
IMPORTANCE_MIN_STANDARDS: Dict[str, Tuple[int, float]] = {
    "Must": (10, 0.90),
    "Should": (5, 0.80),
    "Could": (3, 0.60),
}

# 評価ケース定義JSONに必須となる8つのキー（SW205 ADR-002）
CASE_REQUIRED_KEYS: Tuple[str, ...] = (
    "ev_id",
    "importance",
    "trials",
    "pass_rate_threshold",
    "prompt",
    "required_elements",
    "forbidden_elements",
    "rubric",
)

# 評価ケース内 rubric 配列の各要素に必須となる4つのキー（SW205 ADR-002）
RUBRIC_REQUIRED_KEYS: Tuple[str, ...] = (
    "id",
    "criterion",
    "pass_rule",
    "fail_rule",
)

# 採点ログ eval_logs/<ev_id>_trial_<nn>.json に必須となる12項目（SW205 ADR-002）
LOG_REQUIRED_12_KEYS: Tuple[str, ...] = (
    "ev_id",
    "trial_index",
    "definition_sha256",
    "status",
    "judge_source",
    "score",
    "needs_llm_judge",
    "rubric_results",
    "retries_used",
    "output_chars",
    "full_file_ref",
    "error_summary",
)

# 採点ログ status フィールドの許可値
VALID_STATUSES: Tuple[str, ...] = ("PASS", "FAIL", "FAIL (harness_error)")

# 採点ログ judge_source フィールドの許可値
VALID_JUDGE_SOURCES: Tuple[str, ...] = ("decision2", "llm_judge", "deterministic")

# eval_logs/ 配下への混入を禁止する作業中間ファイルパターン（UNIT-005 / UNIT-006）
INTERMEDIATE_FILE_RE = re.compile(
    r"(^prompt_|\.raw\.txt$|\.tmp\.json$|\.tmp\.|\.bak$|^work_)",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# 公開・補助関数群
# ---------------------------------------------------------------------------

def compute_definition_sha256(case_def: Dict[str, Any]) -> str:
    """
    関数名：compute_definition_sha256
    戻り値：評価ケース定義の正規化 JSON に対する SHA-256 16進文字列（str）
    引数：case_def (Dict[str, Any]) - 単一評価ケース定義辞書
    関数の概要：
        skip_existing 時の定義一致判定用に、ケース定義辞書を決定論的 JSON へ直列化して
        SHA-256 ハッシュを算出する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-015)
    """
    canonical_payload = {key: case_def.get(key) for key in CASE_REQUIRED_KEYS}
    raw = json.dumps(
        canonical_payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _build_trial_log_filename(ev_id: str, trial_index: int) -> str:
    """
    関数名：_build_trial_log_filename
    戻り値：採点ログファイル名文字列（<ev_id>_trial_<nn>.json）
    引数：ev_id (str) - 評価ID, trial_index (int) - 1始まりの試行番号
    関数の概要：ADR-002 準拠の採点ログファイル名を生成する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    safe_ev = re.sub(r"[^A-Za-z0-9_-]", "_", ev_id.strip())
    return f"{safe_ev}_trial_{trial_index:02d}.json"


def _validate_eval_logs_dir(logs_dir: Path) -> Optional[str]:
    """
    関数名：_validate_eval_logs_dir
    戻り値：混入・破損検知時はエラーメッセージ（str）、正常時は None
    引数：logs_dir (Path) - 検査対象の eval_logs ディレクトリパス
    関数の概要：
        eval_logs/ 配下に作業中間ファイル（*.raw.txt, *.tmp.json, prompt_* 等）、
        非 JSON ファイル、構文破損 JSON、または必須12キー欠落 JSON が混在していないか検査する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-017)
    """
    if not logs_dir.exists():
        return None
    if not logs_dir.is_dir():
        return f"logs_dir はディレクトリではありません: {logs_dir}"

    for entry in sorted(logs_dir.rglob("*")):
        if entry.is_dir():
            continue
        name = entry.name
        # 作業中間ファイルおよび非JSON拡張子の混入を検知する
        if INTERMEDIATE_FILE_RE.search(name) or not name.lower().endswith(".json"):
            return f"eval_logs/ に作業中間ファイルまたは非JSONファイルが混在しています: {entry}"

        # JSON構文および必須12キーの存在を検証する
        try:
            raw_text = entry.read_text(encoding="utf-8")
            parsed = json.loads(raw_text)
        except Exception as exc:
            return f"eval_logs/ に不正JSONが含まれています ({entry}): {exc}"

        if not isinstance(parsed, dict):
            return f"eval_logs/ のJSONルートがオブジェクトではありません: {entry}"

        missing = [k for k in LOG_REQUIRED_12_KEYS if k not in parsed]
        if missing:
            return f"eval_logs/ のJSONに必須キーが欠落しています ({entry}): {', '.join(missing)}"

        if parsed.get("status") not in VALID_STATUSES:
            return f"eval_logs/ のJSONの status が不正です ({entry}): {parsed.get('status')}"

    return None


def _load_and_validate_cases(cases_path: Path) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    """
    関数名：_load_and_validate_cases
    戻り値：(検証済みケース定義リストまたはNone, エラーメッセージまたはNone)
    引数：cases_path (Path) - 評価ケース定義JSONファイルパス
    関数の概要：
        評価ケース定義JSONを読み込み、必須8キーおよび各フィールドの型・範囲を検証する。
        破損JSONや必須キー欠落時はエラーメッセージを返し、呼び出し元が終了コード2で停止する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-017)
    """
    if not cases_path.is_file():
        return None, f"評価ケース定義ファイルが見つかりません: {cases_path}"

    try:
        raw_text = cases_path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except Exception as exc:
        return None, f"評価ケース定義JSONが破損しています ({cases_path}): {exc}"

    if isinstance(data, list):
        cases_list = data
    elif isinstance(data, dict) and isinstance(data.get("cases"), list):
        cases_list = data["cases"]
    else:
        return None, "評価ケース定義JSONは配列または 'cases' 配列を含むオブジェクトである必要があります。"

    if not cases_list:
        return None, "評価ケース定義JSONのケース一覧が空です。"

    validated: List[Dict[str, Any]] = []
    for idx, item in enumerate(cases_list):
        if not isinstance(item, dict):
            return None, f"ケース[{idx}] がオブジェクトではありません。"

        missing = [k for k in CASE_REQUIRED_KEYS if k not in item]
        if missing:
            return None, f"ケース[{idx}] に必須キーが欠落しています: {', '.join(missing)}"

        ev_id = item["ev_id"]
        if not isinstance(ev_id, str) or not ev_id.strip():
            return None, f"ケース[{idx}] の ev_id が不正です。"

        importance = item["importance"]
        if importance not in IMPORTANCE_MIN_STANDARDS:
            return None, f"ケース {ev_id} の importance が不正です: {importance}"

        trials = item["trials"]
        if isinstance(trials, bool) or not isinstance(trials, int) or trials < 1:
            return None, f"ケース {ev_id} の trials が不正です: {trials}"

        threshold = item["pass_rate_threshold"]
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
            return None, f"ケース {ev_id} の pass_rate_threshold が数値ではありません。"
        if threshold < 0.0 or threshold > 1.0:
            return None, f"ケース {ev_id} の pass_rate_threshold が 0.0〜1.0 の範囲外です: {threshold}"

        if not isinstance(item["prompt"], str) or not item["prompt"].strip():
            return None, f"ケース {ev_id} の prompt が不正です。"

        if not isinstance(item["required_elements"], list):
            return None, f"ケース {ev_id} の required_elements が配列ではありません。"

        if not isinstance(item["forbidden_elements"], list):
            return None, f"ケース {ev_id} の forbidden_elements が配列ではありません。"

        rubric = item["rubric"]
        if not isinstance(rubric, list):
            return None, f"ケース {ev_id} の rubric が配列ではありません。"
        for r_idx, r_item in enumerate(rubric):
            if not isinstance(r_item, dict):
                return None, f"ケース {ev_id} の rubric[{r_idx}] がオブジェクトではありません。"
            r_missing = [k for k in RUBRIC_REQUIRED_KEYS if k not in r_item]
            if r_missing:
                return None, f"ケース {ev_id} の rubric[{r_idx}] に必須キーが欠落しています: {', '.join(r_missing)}"

        validated.append(item)

    return validated, None


def _load_baseline(baseline_path: Optional[Path]) -> Tuple[Optional[Dict[str, Dict[str, Any]]], Optional[str]]:
    """
    関数名：_load_baseline
    戻り値：(ev_id -> {trials, pass_rate_threshold} マップまたはNone, エラーメッセージまたはNone)
    引数：baseline_path (Optional[Path]) - ベースラインJSONファイルパス
    関数の概要：
        --baseline 指定時にベースラインJSONを読み込み、EV-ID 別の基準マップへ正規化する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-017)
    """
    if baseline_path is None:
        return {}, None
    if not baseline_path.is_file():
        return None, f"ベースラインファイルが見つかりません: {baseline_path}"

    try:
        parsed = json.loads(baseline_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return None, f"ベースラインJSONが破損しています ({baseline_path}): {exc}"

    normalized: Dict[str, Dict[str, Any]] = {}
    if isinstance(parsed, dict) and "cases" in parsed and isinstance(parsed["cases"], list):
        items = parsed["cases"]
    elif isinstance(parsed, list):
        items = parsed
    elif isinstance(parsed, dict):
        for ev_id, spec in parsed.items():
            if isinstance(spec, dict):
                normalized[str(ev_id)] = spec
        return normalized, None
    else:
        return None, "ベースラインJSONの形式が不正です。"

    for item in items:
        if isinstance(item, dict) and "ev_id" in item:
            normalized[str(item["ev_id"])] = item
    return normalized, None


def _check_threshold_relaxation(
    cases: List[Dict[str, Any]],
    baseline_map: Dict[str, Dict[str, Any]],
) -> Optional[str]:
    """
    関数名：_check_threshold_relaxation
    戻り値：違反検出時はエラーメッセージ（str）、問題なければ None
    引数：
        cases (List[Dict[str, Any]]) - 検証済みケース一覧
        baseline_map (Dict[str, Dict[str, Any]]) - ベースライン基準マップ
    関数の概要：
        重要度別の最低基準（Must: 10回/0.90, Should: 5回/0.80, Could: 3回/0.60）および
        指定ベースラインを下回る閾値緩和・試行回数削減を検出する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-017)
    """
    for case in cases:
        ev_id = case["ev_id"]
        importance = case["importance"]
        trials = int(case["trials"])
        threshold = float(case["pass_rate_threshold"])
        min_trials, min_threshold = IMPORTANCE_MIN_STANDARDS[importance]

        if trials < min_trials:
            return (
                f"閾値緩和違反: {ev_id} ({importance}) の試行回数 {trials} 回が"
                f"最低基準 {min_trials} 回を下回っています。"
            )
        if threshold + 1e-9 < min_threshold:
            return (
                f"閾値緩和違反: {ev_id} ({importance}) の合格率閾値 {threshold:.2f} が"
                f"最低基準 {min_threshold:.2f} を下回っています。"
            )

        if ev_id in baseline_map:
            base = baseline_map[ev_id]
            if "trials" in base and not isinstance(base["trials"], bool) and isinstance(base["trials"], (int, float)):
                if trials < int(base["trials"]):
                    return (
                        f"ベースライン緩和違反: {ev_id} の試行回数 {trials} 回が"
                        f"ベースライン {int(base['trials'])} 回を下回っています。"
                    )
            base_thr = base.get("pass_rate_threshold", base.get("threshold", base.get("pass_rate")))
            if not isinstance(base_thr, bool) and isinstance(base_thr, (int, float)) and threshold + 1e-9 < float(base_thr):
                return (
                    f"ベースライン緩和違反: {ev_id} の合格率閾値 {threshold:.2f} が"
                    f"ベースライン {float(base_thr):.2f} を下回っています。"
                )

    return None


def _extract_trial_output_text(
    case: Dict[str, Any],
    trial_index: int,
    judge_backend: Any,
) -> str:
    """
    関数名：_extract_trial_output_text
    戻り値：試行応答の全文文字列（str）
    引数：
        case (Dict[str, Any]) - 評価ケース定義
        trial_index (int) - 1始まりの試行番号
        judge_backend (Any) - 任意で generate_response メソッドを持つバックエンド
    関数の概要：
        バックエンドの generate_response またはケース定義内の模擬応答（単一文字列または
        マルチターン配列）から途中切断なしの応答全文を取得する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-016)
    """
    if judge_backend is not None and callable(getattr(judge_backend, "generate_response", None)):
        generated = judge_backend.generate_response(case, trial_index)
        return _normalize_response_value(generated)

    if "responses" in case:
        responses = case["responses"]
        if isinstance(responses, list) and responses:
            idx = trial_index - 1
            raw_val = responses[idx] if idx < len(responses) else responses[-1]
            return _normalize_response_value(raw_val)
        if isinstance(responses, dict):
            raw_val = responses.get(str(trial_index), responses.get("default", ""))
            return _normalize_response_value(raw_val)

    if "simulated_responses" in case:
        sim = case["simulated_responses"]
        if isinstance(sim, list) and sim:
            idx = trial_index - 1
            raw_val = sim[idx] if idx < len(sim) else sim[-1]
            return _normalize_response_value(raw_val)

    if "response" in case:
        return _normalize_response_value(case["response"])

    return ""


def _normalize_response_value(val: Any) -> str:
    """
    関数名：_normalize_response_value
    戻り値：連結済みの応答文字列（str）
    引数：val (Any) - 文字列またはターン文字列リスト/辞書
    関数の概要：マルチターン応答リスト等を結合し、途中切断しない単一文字列へ正規化する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-016)
    """
    if val is None:
        return ""
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        return "\n\n".join(str(turn) for turn in val)
    if isinstance(val, dict) and "turns" in val and isinstance(val["turns"], list):
        return "\n\n".join(str(turn) for turn in val["turns"])
    return str(val)


def _normalize_rubric_results(
    raw_results: Any,
    rubric: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    関数名：_normalize_rubric_results
    戻り値：ADR-002 準拠の {id, passed, reason} 辞書配列
    引数：
        raw_results (Any) - バックエンドが返したルーブリック結果
        rubric (List[Dict[str, Any]]) - ケース定義のルーブリック配列
    関数の概要：
        ルーブリック採点結果を `{id, passed: 0|1, reason}` 形式へ正規化する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    if not isinstance(raw_results, list):
        return []
    normalized: List[Dict[str, Any]] = []
    for idx, entry in enumerate(raw_results):
        if not isinstance(entry, dict):
            continue
        fallback_id = rubric[idx]["id"] if idx < len(rubric) else f"R{idx + 1}"
        r_id = str(entry.get("id", fallback_id))
        raw_passed = entry.get("passed", 0)
        passed_val = 1 if raw_passed in (1, True, "1") else 0
        reason = redact_api_key_text(str(entry.get("reason", "")))
        normalized.append({"id": r_id, "passed": passed_val, "reason": reason})
    return normalized


def _strip_inline_markdown(text: str) -> str:
    """
    関数名：_strip_inline_markdown
    戻り値：インライン Markdown 装飾記号を除去したテキスト（str）
    引数：text (str) - 対象文字列
    関数の概要：
        バッククォート（`）・太字（** / __）・斜体（* / _）のインライン装飾を除去し、
        決定論的アサーション照合での装飾ゆれ誤 Fail を防ぐ。
    対応機能ID（トレーサビリティ）：v7.3.5 UNIT-005 (REQ-008)
    """
    out = re.sub(r"`([^`]+)`", r"\1", text)
    out = re.sub(r"\*\*([^*]+)\*\*", r"\1", out)
    out = re.sub(r"__([^_]+)__", r"\1", out)
    out = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", out)
    out = re.sub(r"(?<![A-Za-z0-9_])_([^_]+)_(?![A-Za-z0-9_])", r"\1", out)
    return out


def _deterministic_evaluate_text(
    case: Dict[str, Any],
    output_text: str,
    strip_markdown: bool = False,
) -> Dict[str, Any]:
    """
    関数名：_deterministic_evaluate_text
    戻り値：決定論的採点結果辞書（score, rubric_results, judge_source, status）
    引数：
        case (Dict[str, Any]) - 評価ケース定義
        output_text (str) - 対象試行の全文テキスト
        strip_markdown (bool) - True のときインライン Markdown 装飾を除去して照合する
    関数の概要：
        required_elements の網羅と forbidden_elements の非混入を文字列照合で検証し、
        APIキー未設定時やローカルフォールバック時の決定論的採点結果を返す。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, REQ-008)
    """
    use_strip = bool(strip_markdown or case.get("strip_markdown", False))
    haystack = _strip_inline_markdown(output_text) if use_strip else output_text
    missing_req = []
    for elem in case.get("required_elements", []):
        needle = _strip_inline_markdown(str(elem)) if use_strip else str(elem)
        if needle not in haystack:
            missing_req.append(str(elem))
    found_forb = []
    for elem in case.get("forbidden_elements", []):
        needle = _strip_inline_markdown(str(elem)) if use_strip else str(elem)
        if needle in haystack:
            found_forb.append(str(elem))

    rubric = case.get("rubric", [])
    rubric_results: List[Dict[str, Any]] = []
    all_ok = (len(missing_req) == 0) and (len(found_forb) == 0)
    reason_parts: List[str] = []
    if missing_req:
        reason_parts.append(f"必須要素欠落: {', '.join(missing_req)}")
    if found_forb:
        reason_parts.append(f"禁止要素混入: {', '.join(found_forb)}")
    fail_reason = "; ".join(reason_parts)

    for item in rubric:
        rubric_results.append({
            "id": str(item["id"]),
            "passed": 1 if all_ok else 0,
            "reason": "" if all_ok else fail_reason,
        })

    req_total = max(1, len(case.get("required_elements", [])))
    req_hit = req_total - len(missing_req)
    if found_forb:
        score = 0.0
    elif missing_req:
        score = round(max(0.0, (req_hit / req_total) * 0.5), 4)
    else:
        score = 1.0

    return {
        "judge_source": "deterministic",
        "score": score,
        "rubric_results": rubric_results,
        "status": "PASS" if all_ok else "FAIL",
        "error_summary": "",
    }


def _evaluate_with_decisions_client(
    client: Any,
    payload: Dict[str, Any],
    output_text: str,
) -> Dict[str, Any]:
    """
    関数名：_evaluate_with_decisions_client
    戻り値：Decisions API 応答から変換した採点結果辞書
    引数：
        client (Any) - RestDecision1Client または MockDecision1Client 互換オブジェクト
        payload (Dict[str, Any]) - 試行ペイロード
        output_text (str) - 採点対象テキスト（file ref 時は読み込み済み）
    関数の概要：
        UNIT-001 の RestDecision1Client / MockDecision1Client を再利用して
        ルーブリックごとの noul 判定を実行し、score と rubric_results を構築する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    rubric = payload.get("rubric", [])
    questions: Dict[str, Dict[str, Any]] = {}
    for idx, item in enumerate(rubric):
        q_key = re.sub(r"[^A-Za-z0-9_-]", "_", str(item["id"])).strip("_")[:48] or f"R{idx + 1}"
        questions[q_key] = {
            "type": "noul",
            "instructions": (
                f"観点 {item['id']} ({item['criterion']}): "
                f"合格基準={item['pass_rule']} / 不合格基準={item['fail_rule']}"
            ),
        }

    if not questions:
        questions["overall"] = {
            "type": "noul",
            "instructions": f"プロンプト要件の充足度判定: {payload.get('prompt', '')}",
        }

    api_payload = {
        "model": DECISIONS_MODEL_ID,
        "input": output_text,
        "questions": questions,
    }
    resp = client.evaluate_decisions(api_payload)
    answers = resp.get("answers", {})

    rubric_results: List[Dict[str, Any]] = []
    probs: List[float] = []
    for idx, item in enumerate(rubric):
        q_key = re.sub(r"[^A-Za-z0-9_-]", "_", str(item["id"])).strip("_")[:48] or f"R{idx + 1}"
        ans = answers.get(q_key, {})
        p_val = float(ans.get("noul", 0.5))
        probs.append(p_val)
        passed_flag = 1 if p_val >= DECISION2_PASS_THRESHOLD else 0
        rubric_results.append({
            "id": str(item["id"]),
            "passed": passed_flag,
            "reason": "" if passed_flag == 1 else f"Decision2 score={p_val:.2f}",
        })

    if not probs and "overall" in answers:
        probs.append(float(answers["overall"].get("noul", 0.5)))

    avg_score = round(sum(probs) / len(probs), 4) if probs else 0.0
    return {
        "judge_source": "decision2",
        "score": avg_score,
        "rubric_results": rubric_results,
    }


def _invoke_judge_backend(
    judge_backend: Any,
    payload: Dict[str, Any],
    case: Dict[str, Any],
    full_text: str,
) -> Dict[str, Any]:
    """
    関数名：_invoke_judge_backend
    戻り値：生採点結果辞書
    引数：
        judge_backend (Any) - 注入されたモック/実採点バックエンドまたは None
        payload (Dict[str, Any]) - 長文参照切替済みの試行ペイロード
        case (Dict[str, Any]) - 評価ケース定義
        full_text (str) - 全文テキスト（デフォルト採点器での参照用）
    関数の概要：
        注入された judge_backend の種別（callable / judge / evaluate_trial / evaluate_decisions）
        に応じて呼び出しを振り分ける。None 時は UNIT-001 の API キー解決および
        RestDecision1Client または決定論的採点器へフォールバックする。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    if judge_backend is not None:
        if callable(judge_backend):
            raw = judge_backend(payload)
        elif callable(getattr(judge_backend, "judge", None)):
            raw = judge_backend.judge(payload)
        elif callable(getattr(judge_backend, "evaluate_trial", None)):
            raw = judge_backend.evaluate_trial(payload)
        elif callable(getattr(judge_backend, "evaluate", None)):
            raw = judge_backend.evaluate(payload)
        elif callable(getattr(judge_backend, "evaluate_decisions", None)):
            raw = _evaluate_with_decisions_client(judge_backend, payload, full_text)
        else:
            raise TypeError("judge_backend は呼び出し可能オブジェクトまたは judge/evaluate_decisions メソッドを持つ必要があります。")

        if not isinstance(raw, dict):
            raise TypeError("judge_backend の戻り値は辞書である必要があります。")
        return raw

    # judge_backend 未指定時: APIキーがあれば RestDecision1Client、なければ決定論的採点を使用
    api_key, _ = resolve_gemini_api_key()
    if api_key and payload.get("judge_mode") in ("decision2_first", "ev_batch"):
        client = RestDecision1Client(api_key=api_key)
        return _evaluate_with_decisions_client(client, payload, full_text)

    return _deterministic_evaluate_text(case, full_text, strip_markdown=bool(payload.get("strip_markdown", False)))


def _apply_scoring_rules(
    raw_result: Dict[str, Any],
    judge_mode: str,
    rubric: List[Dict[str, Any]],
    payload: Dict[str, Any],
    judge_backend: Any,
) -> Dict[str, Any]:
    """
    関数名：_apply_scoring_rules
    戻り値：ADR-002 規則適用済みの採点フィールド辞書
    引数：
        raw_result (Dict[str, Any]) - バックエンドが返した生採点辞書
        judge_mode (str) - 採点モード
        rubric (List[Dict[str, Any]]) - ケース定義のルーブリック配列
        payload (Dict[str, Any]) - 試行ペイロード
        judge_backend (Any) - 上位 Judge 委譲フック確認用バックエンド
    関数の概要：
        ADR-002 の観点判定優先規則（rubric_results に passed==0 が1件以上なら即 FAIL）と
        decision2_first 3区分閾値（>=0.85 PASS, <=0.15 FAIL, 0.15<score<0.85 で needs_llm_judge=True）
        を適用し、必要に応じて上位 Judge フックを呼び出す。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-017)
    """
    rubric_results = _normalize_rubric_results(raw_result.get("rubric_results", []), rubric)
    raw_score = raw_result.get("score", 1.0 if raw_result.get("status") == "PASS" else 0.0)
    score = float(raw_score)
    has_failed_rubric = any(item["passed"] == 0 for item in rubric_results)

    raw_source = str(raw_result.get("judge_source", ""))
    if raw_source in VALID_JUDGE_SOURCES:
        judge_source = raw_source
    elif judge_mode == "decision2_first":
        judge_source = "decision2"
    else:
        judge_source = "llm_judge"

    needs_llm_judge = False

    if judge_mode == "decision2_first":
        # 観点判定優先規則: passed==0 が1件以上あれば score に関わらず即 FAIL とする
        if has_failed_rubric:
            status = "FAIL"
            needs_llm_judge = False
        elif score >= DECISION2_PASS_THRESHOLD:
            status = "PASS"
            needs_llm_judge = False
        elif score <= DECISION2_FAIL_THRESHOLD:
            status = "FAIL"
            needs_llm_judge = False
        else:
            # 境界ケース (0.15 < score < 0.85): 上位 Judge へ委譲する
            needs_llm_judge = True
            llm_hook = (
                getattr(judge_backend, "llm_judge", None)
                or getattr(judge_backend, "escalate_judge", None)
            )
            if callable(llm_hook):
                llm_raw = llm_hook(payload, raw_result)
                if not isinstance(llm_raw, dict):
                    raise TypeError("上位 Judge フックの戻り値は辞書である必要があります。")
                llm_rubric = _normalize_rubric_results(
                    llm_raw.get("rubric_results", rubric_results),
                    rubric,
                )
                rubric_results = llm_rubric
                score = float(llm_raw.get("score", score))
                judge_source = "llm_judge"
                if any(item["passed"] == 0 for item in rubric_results):
                    status = "FAIL"
                else:
                    llm_status = llm_raw.get("status")
                    status = llm_status if llm_status in ("PASS", "FAIL") else ("PASS" if score >= 0.5 else "FAIL")
            else:
                explicit = raw_result.get("llm_status")
                status = explicit if explicit in ("PASS", "FAIL") else "FAIL"
    else:
        # per_trial / ev_batch モードでも観点判定優先規則を適用する
        if has_failed_rubric:
            status = "FAIL"
        else:
            explicit_status = raw_result.get("status")
            if explicit_status in ("PASS", "FAIL"):
                status = explicit_status
            else:
                status = "PASS" if score >= 0.5 else "FAIL"
        needs_llm_judge = bool(raw_result.get("needs_llm_judge", False))

    error_summary = redact_api_key_text(str(raw_result.get("error_summary", "")))
    return {
        "status": status,
        "judge_source": judge_source,
        "score": round(score, 6),
        "needs_llm_judge": needs_llm_judge,
        "rubric_results": rubric_results,
        "error_summary": error_summary,
    }


def _execute_single_trial(
    case: Dict[str, Any],
    trial_index: int,
    definition_sha256: str,
    work_dir: Path,
    judge_mode: str,
    max_output_chars: int,
    max_retries: int,
    judge_backend: Any,
    strip_markdown: bool = False,
) -> Dict[str, Any]:
    """
    関数名：_execute_single_trial
    戻り値：必須12キーを満たす採点ログ辞書
    引数：
        case (Dict[str, Any]) - 評価ケース定義
        trial_index (int) - 1始まりの試行番号
        definition_sha256 (str) - ケース定義ハッシュ
        work_dir (Path) - 生応答・中間ファイル保存先
        judge_mode (str) - 採点モード
        max_output_chars (int) - インライン出力文字数上限
        max_retries (int) - 最大リトライ回数（0または1）
        judge_backend (Any) - 採点バックエンド
    関数の概要：
        1試行の応答取得・長文ファイル参照切替・採点実行を行い、
        例外発生時は最大 max_retries 回まで再試行する。全試行失敗時は
        該当試行のみ FAIL (harness_error) を返す。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004, TC-016)
    """
    ev_id = case["ev_id"]
    retries_used = 0
    last_error = ""
    output_text = ""
    output_chars = 0
    full_file_ref: Optional[str] = None

    for attempt in range(max_retries + 1):
        retries_used = attempt
        try:
            # 応答全文を取得し、max_output_chars 超過時は eval_work/ へ全文保存して参照切替する
            output_text = _extract_trial_output_text(case, trial_index, judge_backend)
            output_chars = len(output_text)
            use_file_ref = output_chars > max_output_chars

            if use_file_ref:
                work_dir.mkdir(parents=True, exist_ok=True)
                raw_filename = f"{re.sub(r'[^A-Za-z0-9_-]', '_', ev_id)}_trial_{trial_index:02d}.raw.txt"
                raw_path = work_dir / raw_filename
                raw_path.write_text(output_text, encoding="utf-8")
                full_file_ref = str(raw_path)
            else:
                full_file_ref = None

            payload: Dict[str, Any] = {
                "ev_id": ev_id,
                "trial_index": trial_index,
                "judge_mode": judge_mode,
                "prompt": case["prompt"],
                "required_elements": case["required_elements"],
                "forbidden_elements": case["forbidden_elements"],
                "rubric": case["rubric"],
                "output_chars": output_chars,
                "inline_output": None if use_file_ref else output_text,
                "response_text": None if use_file_ref else output_text,
                "full_file_ref": full_file_ref,
                "strip_markdown": bool(strip_markdown or case.get("strip_markdown", False)),
            }

            raw_result = _invoke_judge_backend(judge_backend, payload, case, output_text)
            scored = _apply_scoring_rules(
                raw_result=raw_result,
                judge_mode=judge_mode,
                rubric=case["rubric"],
                payload=payload,
                judge_backend=judge_backend,
            )

            return {
                "ev_id": ev_id,
                "trial_index": trial_index,
                "definition_sha256": definition_sha256,
                "status": scored["status"],
                "judge_source": scored["judge_source"],
                "score": scored["score"],
                "needs_llm_judge": scored["needs_llm_judge"],
                "rubric_results": scored["rubric_results"],
                "retries_used": retries_used,
                "output_chars": output_chars,
                "full_file_ref": full_file_ref,
                "error_summary": scored["error_summary"],
            }
        except Exception as exc:
            last_error = redact_api_key_text(f"{type(exc).__name__}: {exc}")

    # リトライ上限超過時は該当試行のみ FAIL (harness_error) を記録する
    fallback_source = "decision2" if judge_mode == "decision2_first" else "llm_judge"
    return {
        "ev_id": ev_id,
        "trial_index": trial_index,
        "definition_sha256": definition_sha256,
        "status": "FAIL (harness_error)",
        "judge_source": fallback_source,
        "score": 0.0,
        "needs_llm_judge": False,
        "rubric_results": [],
        "retries_used": retries_used,
        "output_chars": output_chars,
        "full_file_ref": full_file_ref,
        "error_summary": last_error,
    }


def _extract_existing_remediation_rows(report_path: Path) -> List[str]:
    """
    関数名：_extract_existing_remediation_rows
    戻り値：既存 eval_report.md の「## 未達への対応記録」から抽出した非空データ行リスト
    引数：report_path (Path) - 既存集計レポートパス
    関数の概要：
        再集計時の履歴消失を防ぐため、「## 未達への対応記録」テーブルの既存行を読み取る。
        ファイル不在・節欠落・「（なし）」行は例外を出さず除外する。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-007)
    """
    if not report_path.is_file():
        return []
    try:
        text = report_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return []

    section_match = re.search(
        r"^##\s+未達への対応記録\s*$(.*?)(?=^##\s+|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if not section_match:
        return []

    preserved: List[str] = []
    for raw_line in section_match.group(1).splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        # ヘッダ行・区切り線・「（なし）」プレースホルダ行を除外する
        if cells[0] in ("評価ID", "") or all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        if cells[0] in ("（なし）", "(なし)"):
            continue
        if line not in preserved:
            preserved.append(line)
    return preserved


def _render_eval_report(
    cases_path: Path,
    results: List[Dict[str, Any]],
    all_passed: bool,
    existing_remediation_rows: Optional[List[str]] = None,
) -> str:
    """
    関数名：_render_eval_report
    戻り値：docs/process/eval_report.md 形式の Markdown 本文（str）
    引数：
        cases_path (Path) - 評価ケース定義JSONパス
        results (List[Dict[str, Any]]) - EV別集計結果リスト
        all_passed (bool) - 全ケース基準達成フラグ
    関数の概要：
        agent_def_check.py 互換の docs/process/eval_report.md 形式レポートを生成する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    failed_ids = [r["ev_id"] for r in results if not r["passed"]]
    overall_str = (
        "全評価IDが閾値を満たす"
        if all_passed
        else f"未達の評価IDあり（未達: {', '.join(failed_ids)}）"
    )

    lines: List[str] = [
        "# 評価セット実行結果 (Eval Report)",
        "",
        "> 本ファイルは、`tools/eval_harness.py`（UNIT-005）により自動生成された多試行評価の集計証跡です。",
        "",
        f"- **対象ケース定義**: `{cases_path.as_posix()}`",
        f"- **実行日時**: {now_str}",
        "",
        "## 集計結果",
        "",
        "| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for r in results:
        pct = round(r["pass_rate"] * 100.0, 1)
        pct_str = f"{int(pct)}%" if pct.is_integer() else f"{pct:.1f}%"
        thr_pct = round(r["pass_rate_threshold"] * 100.0, 1)
        thr_str = f"{int(thr_pct)}%以上" if thr_pct.is_integer() else f"{thr_pct:.1f}%以上"
        verdict = "合格" if r["passed"] else "不合格"
        tc_id = r.get("tc_id") or "-"
        lines.append(
            f"| {r['ev_id']} | {tc_id} | {r['trials']}回 | {r['passed_count']}回 | {pct_str} | {thr_str} | {verdict} |"
        )

    lines.extend([
        "",
        f"**総合判定**: {overall_str}",
        "",
        "## 試行ごとの記録",
        "",
        "| 評価ID | 試行# | 結果 | 不合格の理由（欠けた必須要素 / 現れた禁止要素） |",
        "| :--- | :--- | :--- | :--- |",
    ])

    for r in results:
        for log in r["trial_logs"]:
            st = log["status"]
            res_label = "合格" if st == "PASS" else ("不合格 (harness_error)" if st == "FAIL (harness_error)" else "不合格")
            reasons: List[str] = []
            if log.get("error_summary"):
                reasons.append(str(log["error_summary"]))
            for rr in log.get("rubric_results", []):
                if rr.get("passed") == 0:
                    msg = rr.get("reason") or f"{rr.get('id')} 不合格"
                    reasons.append(str(msg))
            reason_text = redact_api_key_text("; ".join(reasons) if reasons else "（なし）").replace("|", "\\|")
            lines.append(f"| {log['ev_id']} | {log['trial_index']} | {res_label} | {reason_text} |")

    lines.extend([
        "",
        "## 未達への対応記録",
        "",
        "| 評価ID | 未達の原因 | 対応（①指示の具体化 / ②プログラムレイヤーへ移行 / ③許容範囲の再合意） | 再実行後の合格率 |",
        "| :--- | :--- | :--- | :--- |",
    ])
    # 既存履歴行を先頭に非破壊保持し、今回新規の未達行を重複なく追記する
    remediation_rows: List[str] = list(existing_remediation_rows or [])
    if failed_ids:
        for r in results:
            if not r["passed"]:
                pct = round(r["pass_rate"] * 100.0, 1)
                new_row = (
                    f"| {r['ev_id']} | 合格率 {pct:.1f}%（基準 {r['pass_rate_threshold'] * 100:.1f}% 未満） | 要対応 | - |"
                )
                if new_row not in remediation_rows:
                    remediation_rows.append(new_row)
    if remediation_rows:
        lines.extend(remediation_rows)
    else:
        lines.append("| （なし） | （なし） | （なし） | （なし） |")

    lines.append("")
    return "\n".join(lines)


def _error_result(
    exit_code: int,
    message: str,
) -> Dict[str, Any]:
    """
    関数名：_error_result
    戻り値：エラー時の run_eval 戻り値辞書
    引数：exit_code (int) - 終了コード（1 または 2）, message (str) - エラー内容
    関数の概要：検証エラー・混入エラー・閾値違反時に統一構造の戻り値辞書を生成する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    safe_msg = redact_api_key_text(message)
    return {
        "exit_code": exit_code,
        "summary_line": f"EVAL-HARNESS: cases=0 skipped=0 executed=0 harness_errors=0 verdict=ERROR({exit_code}) detail={safe_msg}",
        "results": [],
        "skipped_count": 0,
        "executed_count": 0,
        "harness_error_count": 0,
        "error": safe_msg,
    }


def run_eval(
    cases_path: Any,
    logs_dir: Any = DEFAULT_LOGS_DIR,
    work_dir: Any = DEFAULT_WORK_DIR,
    report_path: Any = DEFAULT_REPORT_PATH,
    skip_existing: bool = False,
    judge_mode: str = "decision2_first",
    max_output_chars: int = DEFAULT_MAX_OUTPUT_CHARS,
    max_retries: int = DEFAULT_MAX_RETRIES,
    full_file_ref: bool = True,
    baseline_path: Any = None,
    judge_backend: Any = None,
    strip_markdown: bool = False,
) -> Dict[str, Any]:
    """
    関数名：run_eval
    戻り値：exit_code, summary_line, results, skipped_count, executed_count, harness_error_count を含む辞書
    引数：
        cases_path (str | Path) - 評価ケース定義JSONファイルパス
        logs_dir (str | Path) - 採点済みログ格納ディレクトリ（既定 'eval_logs'）
        work_dir (str | Path) - 生応答・作業中間物格納ディレクトリ（既定 'eval_work'）
        report_path (str | Path) - 集計レポート出力先（既定 'docs/process/eval_report.md'）
        skip_existing (bool) - 正常かつ定義ハッシュ一致の既存試行をスキップするか
        judge_mode (str) - 採点モード（ev_batch / decision2_first / per_trial）
        max_output_chars (int) - インライン連携最大文字数（既定 16000、最小 8001）
        max_retries (int) - 局所エラー時最大リトライ回数（既定 1、範囲 0〜1）
        full_file_ref (bool) - 既定 True（max_output_chars 超過時は常に自動切替）
        baseline_path (Optional[str | Path]) - ベースラインJSONファイルパス
        judge_backend (Optional[Any]) - テスト・評価用モック/実バックエンド
    関数の概要：
        多試行評価ハーネスの全フロー（引数・分離検査 → 定義検証 → logs混入検査 →
        最低基準/ベースライン検査 → レジューム/試行実行・局所リトライ → レポート出力）を実行する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    _ = full_file_ref  # max_output_chars 超過時は常に自動切替で無効化不可（ADR-002 / 表5-5）

    # 1. 引数範囲・採点モード検証（不正は終了コード 2）
    if judge_mode not in VALID_JUDGE_MODES:
        return _error_result(2, f"不正な judge_mode です: {judge_mode}")

    if isinstance(max_output_chars, bool) or not isinstance(max_output_chars, int) or max_output_chars < MIN_MAX_OUTPUT_CHARS:
        return _error_result(
            2,
            f"--max-output-chars は {MIN_MAX_OUTPUT_CHARS} 以上である必要があります: {max_output_chars}",
        )

    if isinstance(max_retries, bool) or not isinstance(max_retries, int) or max_retries not in VALID_MAX_RETRIES:
        return _error_result(
            2,
            f"--max-retries は 0 または 1 である必要があります: {max_retries}",
        )

    logs_path = Path(logs_dir)
    work_path = Path(work_dir)

    # 2. eval_logs/ と eval_work/ の物理分離検証（同一パスなら実行前終了コード 2）
    if logs_path.resolve() == work_path.resolve():
        return _error_result(
            2,
            f"eval_logs と eval_work に同一パスを指定できません: {logs_path.resolve()}",
        )

    # 3. 評価ケース定義JSON・ベースラインJSON読み込みと構造検証（不正は終了コード 2）
    cases_file = Path(cases_path)
    cases, case_err = _load_and_validate_cases(cases_file)
    if case_err or cases is None:
        return _error_result(2, case_err or "評価ケース定義の読み込みに失敗しました。")

    baseline_file = Path(baseline_path) if baseline_path is not None else None
    baseline_map, base_err = _load_baseline(baseline_file)
    if base_err or baseline_map is None:
        return _error_result(2, base_err or "ベースライン定義の読み込みに失敗しました。")

    # 4. eval_logs/ 混入・不正JSON検査（検知時は終了コード 1）
    contamination_err = _validate_eval_logs_dir(logs_path)
    if contamination_err:
        return _error_result(1, contamination_err)

    # 5. 最低基準およびベースライン緩和違反検査（違反時は終了コード 1）
    relax_err = _check_threshold_relaxation(cases, baseline_map)
    if relax_err:
        return _error_result(1, relax_err)

    # 6. 各ケース・各試行の実行（skip_existing / 局所リトライ / 長文参照切替）
    logs_path.mkdir(parents=True, exist_ok=True)
    work_path.mkdir(parents=True, exist_ok=True)

    results: List[Dict[str, Any]] = []
    skipped_count = 0
    executed_count = 0
    harness_error_count = 0
    all_passed = True

    for case in cases:
        ev_id = case["ev_id"]
        trials = int(case["trials"])
        threshold = float(case["pass_rate_threshold"])
        def_sha = compute_definition_sha256(case)
        trial_logs: List[Dict[str, Any]] = []
        case_skipped = 0
        case_executed = 0
        case_harness_errors = 0

        for trial_idx in range(1, trials + 1):
            log_file = logs_path / _build_trial_log_filename(ev_id, trial_idx)

            # skip_existing 時: 正常採点済みかつ定義ハッシュ一致のログのみスキップして保持する
            if skip_existing and log_file.is_file():
                existing = json.loads(log_file.read_text(encoding="utf-8"))
                is_normal_status = existing.get("status") in ("PASS", "FAIL")
                is_hash_match = existing.get("definition_sha256") == def_sha
                if is_normal_status and is_hash_match:
                    trial_logs.append(existing)
                    skipped_count += 1
                    case_skipped += 1
                    continue

            # 未完了・FAIL (harness_error)・ハッシュ不一致・skip_existing=False は実行する
            log_entry = _execute_single_trial(
                case=case,
                trial_index=trial_idx,
                definition_sha256=def_sha,
                work_dir=work_path,
                judge_mode=judge_mode,
                max_output_chars=max_output_chars,
                max_retries=max_retries,
                judge_backend=judge_backend,
                strip_markdown=strip_markdown,
            )

            # 採点済みJSONを eval_logs/ に直接書き出す（作業中間ファイルは作成しない）
            log_file.write_text(
                json.dumps(log_entry, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

            trial_logs.append(log_entry)
            executed_count += 1
            case_executed += 1
            if log_entry["status"] == "FAIL (harness_error)":
                harness_error_count += 1
                case_harness_errors += 1

        passed_count = sum(1 for item in trial_logs if item["status"] == "PASS")
        pass_rate = passed_count / trials if trials > 0 else 0.0
        case_passed = (pass_rate + 1e-9) >= threshold
        if not case_passed:
            all_passed = False

        results.append({
            "ev_id": ev_id,
            "tc_id": case.get("tc_id", "-"),
            "importance": case["importance"],
            "trials": trials,
            "passed_count": passed_count,
            "pass_rate": round(pass_rate, 6),
            "pass_rate_threshold": threshold,
            "passed": case_passed,
            "skipped_count": case_skipped,
            "executed_count": case_executed,
            "harness_error_count": case_harness_errors,
            "definition_sha256": def_sha,
            "trial_logs": trial_logs,
        })

    # 7. eval_report.md 集計表の書き出し（既存「未達への対応記録」を非破壊保持）
    out_report = Path(report_path)
    existing_remediation_rows = _extract_existing_remediation_rows(out_report)
    out_report.parent.mkdir(parents=True, exist_ok=True)
    report_md = _render_eval_report(
        cases_file,
        results,
        all_passed,
        existing_remediation_rows=existing_remediation_rows,
    )
    out_report.write_text(report_md, encoding="utf-8")

    exit_code = 0 if all_passed else 1
    verdict = "PASS" if all_passed else "FAIL"
    summary_line = (
        f"EVAL-HARNESS: cases={len(results)} skipped={skipped_count} "
        f"executed={executed_count} harness_errors={harness_error_count} verdict={verdict}"
    )

    return {
        "exit_code": exit_code,
        "summary_line": summary_line,
        "results": results,
        "skipped_count": skipped_count,
        "executed_count": executed_count,
        "harness_error_count": harness_error_count,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    """
    関数名：build_arg_parser
    戻り値：構成済み argparse.ArgumentParser
    引数：なし
    関数の概要：SW205 表5-5 に準拠した eval_harness.py の CLI パーサーを構築する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    parser = argparse.ArgumentParser(
        prog="eval_harness.py",
        description="多試行評価ハーネス（UNIT-005 / ADR-002準拠）",
    )
    parser.add_argument("--cases", required=True, help="評価ケース定義JSONファイルパス")
    parser.add_argument("--logs-dir", default=DEFAULT_LOGS_DIR, help="採点済みログ格納ディレクトリ")
    parser.add_argument("--work-dir", default=DEFAULT_WORK_DIR, help="生応答・中間物格納ディレクトリ")
    parser.add_argument("--report", default=DEFAULT_REPORT_PATH, help="集計レポート出力先Markdown")
    parser.add_argument("--baseline", default=None, help="ベースラインJSONファイルパス")
    parser.add_argument("--skip-existing", action="store_true", help="正常かつ定義ハッシュ一致の既存試行をスキップ")
    parser.add_argument(
        "--judge-mode",
        default="decision2_first",
        choices=list(VALID_JUDGE_MODES),
        help="採点モード（ev_batch / decision2_first / per_trial）",
    )
    parser.add_argument(
        "--max-output-chars",
        type=int,
        default=DEFAULT_MAX_OUTPUT_CHARS,
        help="インライン出力文字数上限（既定 16000、最小 8001）",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=DEFAULT_MAX_RETRIES,
        help="局所エラー時の最大リトライ回数（既定 1、範囲 0〜1）",
    )
    parser.add_argument(
        "--full-file-ref",
        action="store_true",
        default=True,
        help="長文時のファイル全文参照自動切替（既定 True、16000文字超時は無効化不可）",
    )
    parser.add_argument(
        "--strip-markdown",
        action="store_true",
        default=False,
        help="決定論的アサーション照合時にインライン Markdown 装飾（バッククォート・太字・斜体）を除去して照合する",
    )
    parser.add_argument("--summary", action="store_true", help="1行サマリのみ標準出力へ表示")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：終了コード（0=達成, 1=未達/違反/混入, 2=引数・分離・定義JSON不正）
    引数：argv (Optional[List[str]]) - CLI引数リスト（None時は sys.argv[1:]）
    関数の概要：CLI引数を解析して run_eval を実行し、標準出力・標準エラーへ結果を出力する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    parser = build_arg_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code not in (0, None) else 0

    result = run_eval(
        cases_path=args.cases,
        logs_dir=args.logs_dir,
        work_dir=args.work_dir,
        report_path=args.report,
        skip_existing=args.skip_existing,
        judge_mode=args.judge_mode,
        max_output_chars=args.max_output_chars,
        max_retries=args.max_retries,
        full_file_ref=args.full_file_ref,
        baseline_path=args.baseline,
        strip_markdown=args.strip_markdown,
    )

    if result.get("error"):
        print(f"ERROR: {result['error']}", file=sys.stderr)

    print(result["summary_line"])
    if not args.summary and result.get("results"):
        for r in result["results"]:
            verdict = "PASS" if r["passed"] else "FAIL"
            print(
                f"  - {r['ev_id']}: {r['passed_count']}/{r['trials']} "
                f"({r['pass_rate'] * 100:.1f}% / threshold={r['pass_rate_threshold'] * 100:.1f}%) -> {verdict}"
            )

    return int(result["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
