#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/dada_metrics.py
バージョン番号：1.0.0
作成日：2026-11-30
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.0 の開発フェーズ所要時間・コスト指標計測および比較集計 CLI（旧v7.1 UNIT-001）。
    start / end でローカル JSON Lines（phase_metrics.jsonl）へ記録し、
    report で開発区分間（初回 vs マイナ改訂等）の経過時間削減率および
    プロセスオーバーヘッド 3 要素（subagent_count, read_bytes, gate_waits）の削減率・整合性を判定する。
    外部通信は一切行わない（Python 3.8+ 標準ライブラリのみ）。
対応機能ID（トレーサビリティ）：
    UNIT-001 (REQ-001, REQ-008)
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_METRICS_FILE = "docs/process/phase_metrics.jsonl"
VALID_PHASES = ("0", "1", "2", "3", "4", "5", "1+2")
VALID_DEV_TYPES = ("initial", "major", "minor_no_design", "minor_design", "hotfix")
VALID_STATUSES = ("done", "halted", "rejected")
OVERHEAD_KEYS = ("subagent_count", "read_bytes", "gate_waits")


class MetricsError(Exception):
    """計測ログの不在・JSON不正・日時不正など実行エラー（終了コード2）を表す例外。"""


def parse_iso_timestamp(value: Optional[str]) -> datetime.datetime:
    """
    関数名：parse_iso_timestamp
    戻り値：UTC タイムゾーン付き datetime オブジェクト
    引数：value (Optional[str]) - ISO-8601 日時文字列（None時は現在UTC時刻）
    関数の概要：ISO-8601 日時文字列を検証・解析する。不正書式の場合は MetricsError を送出する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    if value is None:
        return datetime.datetime.now(datetime.timezone.utc)
    raw = str(value).strip()
    if not raw or ("T" not in raw and " " not in raw):
        raise MetricsError(f"不正なISO-8601日時形式です: {value!r}")
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        dt = datetime.datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise MetricsError(f"不正なISO-8601日時形式です: {value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


def format_iso_timestamp(dt: datetime.datetime) -> str:
    """
    関数名：format_iso_timestamp
    戻り値：UTC ISO-8601 文字列
    引数：dt (datetime.datetime) - 日時オブジェクト
    関数の概要：datetime を UTC ISO-8601 形式へ正規化する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    return dt.astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _append_jsonl_record(metrics_path: Path, record: Dict[str, Any]) -> None:
    """
    関数名：_append_jsonl_record
    戻り値：なし
    引数：metrics_path (Path), record (Dict[str, Any])
    関数の概要：UTF-8 BOM なしで 1 行 JSON レコードを追記する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with metrics_path.open("a", encoding="utf-8") as fh:
        fh.write(line)


def _read_jsonl_records(metrics_path: Path) -> List[Tuple[int, Dict[str, Any]]]:
    """
    関数名：_read_jsonl_records
    戻り値：List[Tuple[int, Dict[str, Any]]] - (1始まりの行番号, レコード辞書)
    引数：metrics_path (Path)
    関数の概要：JSON Lines ファイルを UTF-8 BOM 有無両対応で読み込み構文・必須キーを検証する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    if not metrics_path.is_file():
        raise MetricsError(f"計測ログファイルが存在しません: {metrics_path}")
    try:
        raw_text = metrics_path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise MetricsError(f"計測ログファイルを読み込めません: {metrics_path} ({exc})") from exc

    records: List[Tuple[int, Dict[str, Any]]] = []
    for lineno, line in enumerate(raw_text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise MetricsError(f"{metrics_path}:{lineno}: JSON解析エラー ({exc})") from exc
        if not isinstance(obj, dict):
            raise MetricsError(f"{metrics_path}:{lineno}: レコードはJSONオブジェクトである必要があります")
        event = obj.get("event")
        if event not in ("start", "end"):
            raise MetricsError(f"{metrics_path}:{lineno}: 不正なevent種別です: {event!r}")
        if "timestamp" not in obj or "phase" not in obj:
            raise MetricsError(f"{metrics_path}:{lineno}: 必須キー (timestamp / phase) が欠落しています")
        parse_iso_timestamp(str(obj["timestamp"]))
        records.append((lineno, obj))
    return records


def load_and_validate_metrics(metrics_path: Path) -> Dict[str, Any]:
    """
    関数名：load_and_validate_metrics
    戻り値：Dict[str, Any] - 検証結果・不整合行一覧・dev_type別集計・全体集計辞書
    引数：metrics_path (Path)
    関数の概要：JSONL を解析し、start/end のペア照合・未終了start検出・区分別集計を実行する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-008)
    """
    records = _read_jsonl_records(metrics_path)
    open_by_key: Dict[Tuple[Optional[str], str], List[Tuple[int, Dict[str, Any]]]] = {}
    unpaired_ends: List[Dict[str, Any]] = []
    by_dev_type: Dict[str, Dict[str, Any]] = {}
    overall: Dict[str, Any] = _empty_bucket()

    def _ensure_bucket(dtype: str) -> Dict[str, Any]:
        if dtype not in by_dev_type:
            by_dev_type[dtype] = _empty_bucket()
        return by_dev_type[dtype]

    for lineno, rec in records:
        event = rec["event"]
        phase = str(rec["phase"])
        run_id = rec.get("run_id")
        if event == "start":
            key = (run_id, phase)
            open_by_key.setdefault(key, []).append((lineno, rec))
        else:
            matched_tuple = _pop_matching_start(open_by_key, run_id, phase)
            if matched_tuple is None:
                # end 単体でも dev_type と elapsed_seconds が明示されていれば区分集計のみ許可するかチェック
                unpaired_ends.append({
                    "line": lineno,
                    "kind": "開始記録欠落",
                    "phase": phase,
                    "run_id": run_id,
                })
                continue
            _start_lineno, start_rec = matched_tuple
            dtype = str(rec.get("dev_type") or start_rec.get("dev_type") or "unknown")
            elapsed_val = rec.get("elapsed_seconds")
            if elapsed_val is None:
                start_dt = parse_iso_timestamp(str(start_rec["timestamp"]))
                end_dt = parse_iso_timestamp(str(rec["timestamp"]))
                elapsed = max(0.0, (end_dt - start_dt).total_seconds())
            else:
                try:
                    elapsed = float(elapsed_val)
                except (TypeError, ValueError) as exc:
                    raise MetricsError(f"{metrics_path}:{lineno}: 不正なelapsed_seconds値: {elapsed_val!r}") from exc
                if elapsed < 0:
                    raise MetricsError(f"{metrics_path}:{lineno}: elapsed_secondsが負値です: {elapsed}")

            bucket = _ensure_bucket(dtype)
            for target_b in (bucket, overall):
                target_b["count"] += 1
                target_b["elapsed_seconds"] += elapsed
                target_b["regression_seconds"] += float(rec.get("regression_seconds", 0.0) or 0.0)
                target_b["changed_ids_count"] += int(rec.get("changed_ids_count", 0) or 0)
                target_b["review_rounds"] += int(rec.get("review_rounds", 0) or 0)
                target_b["cli_calls"] += int(rec.get("cli_calls", 0) or 0)
                target_b["subagent_count"] += int(rec.get("subagent_count", 0) or 0)
                target_b["read_bytes"] += int(rec.get("read_bytes", 0) or 0)
                target_b["gate_waits"] += int(rec.get("gate_waits", 0) or 0)

    unpaired_starts: List[Dict[str, Any]] = []
    for (_rid, _ph), stack in open_by_key.items():
        for lineno, rec in stack:
            unpaired_starts.append({
                "line": lineno,
                "kind": "終了記録欠落",
                "phase": str(rec.get("phase")),
                "dev_type": str(rec.get("dev_type", "unknown")),
                "run_id": rec.get("run_id"),
            })
    unpaired_starts.sort(key=lambda item: item["line"])

    return {
        "metrics_file": metrics_path.as_posix(),
        "total_records": len(records),
        "unpaired_starts": unpaired_starts,
        "unpaired_ends": unpaired_ends,
        "by_dev_type": by_dev_type,
        "overall": overall,
    }


def _empty_bucket() -> Dict[str, Any]:
    return {
        "count": 0,
        "elapsed_seconds": 0.0,
        "regression_seconds": 0.0,
        "changed_ids_count": 0,
        "review_rounds": 0,
        "cli_calls": 0,
        "subagent_count": 0,
        "read_bytes": 0,
        "gate_waits": 0,
    }


def _pop_matching_start(
    open_by_key: Dict[Tuple[Optional[str], str], List[Tuple[int, Dict[str, Any]]]],
    run_id: Optional[str],
    phase: str,
) -> Optional[Tuple[int, Dict[str, Any]]]:
    """
    関数名：_pop_matching_start
    戻り値：一致した最新未終了 start の (行番号, レコード) または None
    引数：open_by_key (Dict), run_id (Optional[str]), phase (str)
    関数の概要：同一組 (run_id, phase) の最新未終了 start を取り出す。run_id 省略時は同一 phase で照合する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    if run_id is not None:
        stack = open_by_key.get((run_id, phase))
        if stack:
            return stack.pop()
        return None
    best_key = None
    best_lineno = -1
    for key, stack in open_by_key.items():
        if key[1] == phase and stack:
            if stack[-1][0] > best_lineno:
                best_lineno = stack[-1][0]
                best_key = key
    if best_key is not None:
        return open_by_key[best_key].pop()
    return None


def compare_metric_summaries(
    baseline: Dict[str, Any],
    target: Dict[str, Any],
    min_reduction: Optional[float] = None,
) -> Dict[str, Any]:
    """
    関数名：compare_metric_summaries
    戻り値：Dict[str, Any] - 経過時間削減率、オーバーヘッド総合/個別削減率、合否判定を含む比較結果
    引数：baseline (Dict[str, Any]), target (Dict[str, Any]), min_reduction (Optional[float])
    関数の概要：SW205 5.1節に準拠し、経過時間とオーバーヘッド3要素の削減率および閾値合否を算出する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-008)
    """
    base_elapsed = float(baseline.get("elapsed_seconds", 0.0))
    targ_elapsed = float(target.get("elapsed_seconds", 0.0))
    saved_elapsed = base_elapsed - targ_elapsed
    elapsed_reduction_pct = (saved_elapsed / base_elapsed * 100.0) if base_elapsed > 0 else 0.0

    overhead_details: Dict[str, Dict[str, Any]] = {}
    valid_rates: List[float] = []
    worsened: List[str] = []

    for key in OVERHEAD_KEYS:
        b_val = int(baseline.get(key, 0))
        t_val = int(target.get(key, 0))
        if b_val > 0:
            rate = (b_val - t_val) / b_val * 100.0
            valid_rates.append(rate)
            if t_val > b_val:
                worsened.append(key)
            overhead_details[key] = {"baseline": b_val, "target": t_val, "reduction_pct": rate}
        else:
            overhead_details[key] = {"baseline": b_val, "target": t_val, "reduction_pct": None}

    overhead_total_reduction_pct: Optional[float] = (
        sum(valid_rates) / len(valid_rates) if valid_rates else None
    )

    failures: List[str] = []
    if int(baseline.get("count", 0)) == 0 or int(target.get("count", 0)) == 0:
        failures.append("比較対象の完了レコードが不足しています")
    elif base_elapsed <= 0:
        failures.append(f"ベースライン経過秒数が0以下です ({base_elapsed:.1f}s)")

    if min_reduction is not None:
        if elapsed_reduction_pct < min_reduction:
            failures.append(
                f"実測合計経過時間削減率 {elapsed_reduction_pct:.1f}% が閾値 {min_reduction:.1f}% 未満です"
            )
        if worsened:
            failures.append(f"オーバーヘッド要素が悪化しています: {', '.join(worsened)}")
        if overhead_total_reduction_pct is not None and overhead_total_reduction_pct < min_reduction:
            failures.append(
                f"プロセスオーバーヘッド総合削減率 {overhead_total_reduction_pct:.1f}% が閾値 {min_reduction:.1f}% 未満です"
            )

    return {
        "baseline_elapsed_seconds": base_elapsed,
        "target_elapsed_seconds": targ_elapsed,
        "saved_elapsed_seconds": saved_elapsed,
        "elapsed_reduction_pct": elapsed_reduction_pct,
        "overhead_details": overhead_details,
        "overhead_total_reduction_pct": overhead_total_reduction_pct,
        "worsened_overhead_keys": worsened,
        "min_reduction": min_reduction,
        "failures": failures,
        "passed": len(failures) == 0,
    }


def _cmd_start(args: argparse.Namespace) -> int:
    dt = parse_iso_timestamp(args.timestamp)
    record = {
        "event": "start",
        "run_id": args.run_id or "run-default",
        "timestamp": format_iso_timestamp(dt),
        "phase": args.phase,
        "dev_type": args.dev_type,
        "exec_mode": args.exec_mode,
    }
    _append_jsonl_record(Path(args.metrics_file), record)
    print(f"DADA-METRICS: START | phase={record['phase']} | dev_type={record['dev_type']} | run_id={record['run_id']}")
    return 0


def _cmd_end(args: argparse.Namespace) -> int:
    metrics_path = Path(args.metrics_file)
    dt = parse_iso_timestamp(args.timestamp)

    matched_start: Optional[Dict[str, Any]] = None
    if metrics_path.is_file():
        records = _read_jsonl_records(metrics_path)
        open_by_key: Dict[Tuple[Optional[str], str], List[Tuple[int, Dict[str, Any]]]] = {}
        for lineno, rec in records:
            key = (rec.get("run_id"), str(rec["phase"]))
            if rec["event"] == "start":
                open_by_key.setdefault(key, []).append((lineno, rec))
            else:
                _pop_matching_start(open_by_key, rec.get("run_id"), str(rec["phase"]))
        found = _pop_matching_start(open_by_key, args.run_id, args.phase)
        if found is not None:
            matched_start = found[1]

    if args.elapsed_seconds is not None:
        if args.elapsed_seconds < 0:
            raise MetricsError(f"--elapsed-seconds に負値は指定できません: {args.elapsed_seconds}")
        elapsed = float(args.elapsed_seconds)
    else:
        if matched_start is None:
            raise MetricsError(
                f"対応する未終了 start レコードが見つからず経過秒数を算出できません (phase={args.phase}, run_id={args.run_id})"
            )
        start_dt = parse_iso_timestamp(str(matched_start["timestamp"]))
        elapsed = max(0.0, (dt - start_dt).total_seconds())

    record = {
        "event": "end",
        "run_id": args.run_id or (matched_start["run_id"] if matched_start else "run-default"),
        "timestamp": format_iso_timestamp(dt),
        "phase": args.phase,
        "dev_type": matched_start["dev_type"] if matched_start else "unknown",
        "exec_mode": matched_start["exec_mode"] if matched_start else "gate",
        "status": args.status,
        "elapsed_seconds": round(elapsed, 4),
        "regression_seconds": float(args.regression_seconds),
        "changed_ids_count": int(args.changed_ids_count),
        "review_rounds": int(args.review_rounds),
        "cli_calls": int(args.cli_calls),
        "subagent_count": int(args.subagent_count),
        "read_bytes": int(args.read_bytes),
        "gate_waits": int(args.gate_waits),
    }
    _append_jsonl_record(metrics_path, record)
    print(
        f"DADA-METRICS: END | phase={record['phase']} | dev_type={record['dev_type']} "
        f"| status={record['status']} | elapsed={record['elapsed_seconds']:.2f}s"
    )
    return 0


def _render_report_markdown(
    parsed: Dict[str, Any],
    comparison: Dict[str, Any],
    baseline_type: str,
    target_type: str,
) -> str:
    b_bucket = parsed["by_dev_type"].get(baseline_type, _empty_bucket())
    t_bucket = parsed["by_dev_type"].get(target_type, _empty_bucket())
    lines = [
        "# DADA フェーズ計測比較集計レポート (dada_metrics.py)",
        "",
        f"- 計測ログ: `{parsed['metrics_file']}`",
        f"- 比較対象: `{baseline_type}` vs `{target_type}`",
        f"- 総合判定: **{'PASS' if comparison['passed'] and not parsed['unpaired_starts'] and not parsed['unpaired_ends'] else 'FAIL'}**",
        "",
        "| 指標 | " + baseline_type + " | " + target_type + " | 短縮量 / 削減率 |",
        "| :--- | :---: | :---: | :---: |",
        f"| 合計経過秒数 | {comparison['baseline_elapsed_seconds']:.1f}秒 | {comparison['target_elapsed_seconds']:.1f}秒 | {comparison['saved_elapsed_seconds']:.1f}秒 ({comparison['elapsed_reduction_pct']:.1f}%) |",
        f"| CLI 実行回数合計 | {b_bucket['cli_calls']} | {t_bucket['cli_calls']} | {b_bucket['cli_calls'] - t_bucket['cli_calls']} |",
        f"| 自己校正周回数合計 | {b_bucket['review_rounds']} | {t_bucket['review_rounds']} | {b_bucket['review_rounds'] - t_bucket['review_rounds']} |",
    ]
    for key in OVERHEAD_KEYS:
        d = comparison["overhead_details"][key]
        rate_str = f"{d['reduction_pct']:.1f}%" if d["reduction_pct"] is not None else "N/A"
        lines.append(f"| オーバーヘッド ({key}) | {d['baseline']} | {d['target']} | {rate_str} |")

    if comparison["overhead_total_reduction_pct"] is not None:
        lines.append(
            f"| オーバーヘッド総合削減率（算術平均） | - | - | {comparison['overhead_total_reduction_pct']:.1f}% |"
        )

    if parsed["unpaired_starts"] or parsed["unpaired_ends"]:
        lines.extend(["", "## レコード不整合一覧"])
        for u in parsed["unpaired_starts"]:
            lines.append(f"- L{u['line']}: {u['kind']} (phase={u['phase']}, dev_type={u['dev_type']})")
        for u in parsed["unpaired_ends"]:
            lines.append(f"- L{u['line']}: {u['kind']} (phase={u['phase']})")

    if comparison["failures"]:
        lines.extend(["", "## 未達・エラー項目"])
        for msg in comparison["failures"]:
            lines.append(f"- {msg}")

    return "\n".join(lines)


def _cmd_report(args: argparse.Namespace) -> int:
    parsed = load_and_validate_metrics(Path(args.metrics_file))
    b_bucket = parsed["by_dev_type"].get(args.baseline_type, _empty_bucket())
    t_bucket = parsed["by_dev_type"].get(args.target_type, _empty_bucket())
    comparison = compare_metric_summaries(b_bucket, t_bucket, min_reduction=args.min_reduction)

    has_integrity_err = bool(parsed["unpaired_starts"] or parsed["unpaired_ends"])
    overall_passed = (not has_integrity_err) and comparison["passed"]
    ov_str = (
        f"{comparison['overhead_total_reduction_pct']:.1f}%"
        if comparison["overhead_total_reduction_pct"] is not None
        else "N/A"
    )
    summary_line = (
        f"DADA-METRICS: {'PASS' if overall_passed else 'FAIL'} | "
        f"elapsed={comparison['baseline_elapsed_seconds']:.1f}s->{comparison['target_elapsed_seconds']:.1f}s "
        f"(saved={comparison['saved_elapsed_seconds']:.1f}s, reduction={comparison['elapsed_reduction_pct']:.1f}%) | "
        f"overhead_reduction={ov_str} | unpaired={len(parsed['unpaired_starts']) + len(parsed['unpaired_ends'])}"
    )

    if args.summary:
        print(summary_line)
    elif args.out_format == "json":
        payload = {
            "passed": overall_passed,
            "baseline_type": args.baseline_type,
            "target_type": args.target_type,
            "parsed": parsed,
            "comparison": comparison,
            "summary_line": summary_line,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(_render_report_markdown(parsed, comparison, args.baseline_type, args.target_type))
        print("\n" + summary_line)

    return 0 if overall_passed else 1


def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：ArgumentParser
    引数：なし
    関数の概要：SW205 5.1節 表5の ACI 仕様に準拠した引数パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-008)
    """
    parser = argparse.ArgumentParser(description="DADAプロセス フェーズ計測・比較集計 CLI (dada_metrics.py)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="フェーズ開始を記録する")
    p_start.add_argument("--phase", required=True, choices=list(VALID_PHASES))
    p_start.add_argument("--dev-type", required=True, choices=list(VALID_DEV_TYPES))
    p_start.add_argument("--exec-mode", default="gate")
    p_start.add_argument("--metrics-file", default=DEFAULT_METRICS_FILE)
    p_start.add_argument("--run-id", default=None)
    p_start.add_argument("--timestamp", default=None)

    p_end = sub.add_parser("end", help="フェーズ終了を記録する")
    p_end.add_argument("--phase", required=True, choices=list(VALID_PHASES))
    p_end.add_argument("--status", required=True, choices=list(VALID_STATUSES))
    p_end.add_argument("--changed-ids-count", type=int, default=0)
    p_end.add_argument("--review-rounds", type=int, default=0)
    p_end.add_argument("--cli-calls", type=int, default=0)
    p_end.add_argument("--regression-seconds", type=float, default=0.0)
    p_end.add_argument("--elapsed-seconds", type=float, default=None)
    p_end.add_argument("--subagent-count", type=int, default=0)
    p_end.add_argument("--read-bytes", type=int, default=0)
    p_end.add_argument("--gate-waits", type=int, default=0)
    p_end.add_argument("--metrics-file", default=DEFAULT_METRICS_FILE)
    p_end.add_argument("--run-id", default=None)
    p_end.add_argument("--timestamp", default=None)

    p_rep = sub.add_parser("report", help="区分間比較レポートを出力する")
    p_rep.add_argument("--metrics-file", default=DEFAULT_METRICS_FILE)
    p_rep.add_argument("--baseline-type", default="initial")
    p_rep.add_argument("--target-type", default="minor_no_design")
    p_rep.add_argument("--min-reduction", type=float, default=None)
    p_rep.add_argument("--format", dest="out_format", default="markdown", choices=["markdown", "json"])
    p_rep.add_argument("--summary", action="store_true")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：終了コード (0=成功, 1=未達または不整合, 2=実行エラー)
    引数：argv (Optional[List[str]])
    関数の概要：引数解析、サブコマンド実行、エラーハンドリングを行う。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-008)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    try:
        if args.command == "start":
            return _cmd_start(args)
        if args.command == "end":
            return _cmd_end(args)
        if args.command == "report":
            return _cmd_report(args)
    except MetricsError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2
    return 2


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
