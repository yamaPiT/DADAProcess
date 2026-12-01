#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_dada_metrics.py
バージョン番号：1.0.0
作成日：2026-11-30
プログラマ名：DADA Programmer Agent
ファイルの概要：
    フェーズ計測・比較集計 CLI（tools/dada_metrics.py / UNIT-001）の
    start/end 記録・区分間削減率比較・閾値未達・開始記録欠落/終了記録欠落・不在ログ・
    5,000行性能・外部通信不在を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-001 (REQ-001, REQ-008) / TC-001, TC-002, TC-003, TC-004, TC-005, TC-036, TC-038
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import dada_metrics  # noqa: E402


class TestDadaMetricsUnit001(unittest.TestCase):
    """UNIT-001 dada_metrics.py の単体テスト（TC-001〜TC-005, TC-036, TC-038）。"""

    def test_tc001_start_and_end_record_appends_jsonl_returns_zero(self) -> None:
        """TC-001 (UNIT-001 / REQ-001): フェーズ開始・終了記録で JSONL へ追記し終了コード0を返すことを検証する。"""
        # Arrange (準備): 一時ログファイルパスを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics_file = Path(tmpdir) / "phase_metrics.jsonl"

            # Act (実行): start と end を各1回実行する
            out_s, out_e = io.StringIO(), io.StringIO()
            with redirect_stdout(out_s):
                rc_start = dada_metrics.main([
                    "start", "--phase", "1", "--dev-type", "minor_no_design",
                    "--metrics-file", str(metrics_file), "--run-id", "r1",
                    "--timestamp", "2026-11-30T10:00:00Z",
                ])
            with redirect_stdout(out_e):
                rc_end = dada_metrics.main([
                    "end", "--phase", "1", "--status", "done",
                    "--elapsed-seconds", "120.5", "--cli-calls", "2", "--review-rounds", "0",
                    "--metrics-file", str(metrics_file), "--run-id", "r1",
                    "--timestamp", "2026-11-30T10:02:00Z",
                ])

            lines = [json.loads(ln) for ln in metrics_file.read_text(encoding="utf-8").splitlines() if ln.strip()]

        # Assert (検証): 終了コード0かつ必須キーが正しく記録されていること
        self.assertEqual(rc_start, 0, msg=out_s.getvalue())
        self.assertEqual(rc_end, 0, msg=out_e.getvalue())
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["event"], "start")
        self.assertEqual(lines[1]["event"], "end")
        self.assertEqual(lines[1]["dev_type"], "minor_no_design")
        self.assertEqual(lines[1]["elapsed_seconds"], 120.5)
        self.assertEqual(lines[1]["cli_calls"], 2)

    def test_tc002_compare_initial_vs_minor_returns_zero(self) -> None:
        """TC-002 (UNIT-001 / REQ-001): 初回600秒と Minor 300秒の比較で短縮300.0秒・削減率50.0%・終了コード0を検証する。"""
        # Arrange (準備): initial(600秒) と minor_no_design(300秒) の start/end ペアを構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics_file = Path(tmpdir) / "phase_metrics.jsonl"
            for dtype, t_end in (("initial", "2026-11-30T10:10:00Z"), ("minor_no_design", "2026-11-30T10:05:00Z")):
                dada_metrics.main([
                    "start", "--phase", "1", "--dev-type", dtype,
                    "--metrics-file", str(metrics_file), "--run-id", dtype,
                    "--timestamp", "2026-11-30T10:00:00Z",
                ])
                dada_metrics.main([
                    "end", "--phase", "1", "--status", "done",
                    "--metrics-file", str(metrics_file), "--run-id", dtype,
                    "--timestamp", t_end,
                ])

            # Act (実行): report を実行する
            out_md = io.StringIO()
            with redirect_stdout(out_md):
                rc = dada_metrics.main([
                    "report", "--metrics-file", str(metrics_file),
                    "--baseline-type", "initial", "--target-type", "minor_no_design",
                    "--min-reduction", "40.0",
                ])

        # Assert (検証): 300.0秒短縮・50.0%削減・終了コード0であること
        self.assertEqual(rc, 0, msg=out_md.getvalue())
        self.assertIn("300.0秒", out_md.getvalue())
        self.assertIn("50.0%", out_md.getvalue())

    def test_tc003_reduction_below_threshold_returns_one(self) -> None:
        """TC-003 (UNIT-001 / REQ-001): 削減率閾値40.0%に対し20.0%のログで未達項目出力・終了コード1を検証する。"""
        # Arrange (準備): initial 500秒と minor 400秒（削減率20.0%）を作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics_file = Path(tmpdir) / "phase_metrics.jsonl"
            for dtype, sec in (("initial", "500.0"), ("minor_no_design", "400.0")):
                dada_metrics.main(["start", "--phase", "1", "--dev-type", dtype, "--metrics-file", str(metrics_file), "--run-id", dtype])
                dada_metrics.main(["end", "--phase", "1", "--status", "done", "--elapsed-seconds", sec, "--metrics-file", str(metrics_file), "--run-id", dtype])

            # Act (実行): --min-reduction 40.0 で report を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_metrics.main([
                    "report", "--metrics-file", str(metrics_file),
                    "--min-reduction", "40.0",
                ])

        # Assert (検証): 20.0% と 40.0% 未達が示され終了コード1となること
        self.assertEqual(rc, 1, msg=out_buf.getvalue())
        self.assertIn("20.0%", out_buf.getvalue())
        self.assertIn("40.0%", out_buf.getvalue())

    def test_tc004_unpaired_start_record_returns_one(self) -> None:
        """TC-004 (UNIT-001 / REQ-001): 終了記録が欠落した start レコードのみで不整合行・欠落種別出力と終了コード1を検証する。"""
        # Arrange (準備): start のみ 1 件のログを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics_file = Path(tmpdir) / "unpaired.jsonl"
            dada_metrics.main(["start", "--phase", "2", "--dev-type", "initial", "--metrics-file", str(metrics_file)])

            # Act (実行): report を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_metrics.main(["report", "--metrics-file", str(metrics_file)])

        # Assert (検証): L1 と 終了記録欠落 が示され終了コード1となること
        self.assertEqual(rc, 1, msg=out_buf.getvalue())
        self.assertIn("L1", out_buf.getvalue())
        self.assertIn("終了記録欠落", out_buf.getvalue())

    def test_tc005_missing_metrics_file_returns_two(self) -> None:
        """TC-005 (UNIT-001 / REQ-001): 存在しないログファイルパスで標準エラー出力・終了コード2を検証する。"""
        # Arrange (準備): 不在ログパスを指定する
        with tempfile.TemporaryDirectory() as tmpdir:
            missing = Path(tmpdir) / "nonexistent_metrics.jsonl"

            # Act (実行): report を実行する
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = dada_metrics.main(["report", "--metrics-file", str(missing)])

        # Assert (検証): 標準エラー出力があり終了コード2となること
        self.assertEqual(rc, 2)
        self.assertIn("nonexistent_metrics.jsonl", err_buf.getvalue())

    def test_tc036_5000_lines_performance_and_tc038_no_network(self) -> None:
        """TC-036 / TC-038 (UNIT-001 / REQ-001, REQ-008): 5,000行計測ログの5秒以内処理と外部通信0回を検証する。"""
        # Arrange (準備): 2,500ペア (= 5,000行) の JSONL ログを生成する
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics_file = Path(tmpdir) / "large_metrics.jsonl"
            rows = []
            for i in range(1250):
                rows.append(json.dumps({"event": "start", "run_id": f"b{i}", "timestamp": "2026-11-30T10:00:00Z", "phase": "1", "dev_type": "initial"}))
                rows.append(json.dumps({"event": "end", "run_id": f"b{i}", "timestamp": "2026-11-30T10:01:00Z", "phase": "1", "dev_type": "initial", "status": "done", "elapsed_seconds": 10.0, "subagent_count": 4, "read_bytes": 1000, "gate_waits": 2}))
                rows.append(json.dumps({"event": "start", "run_id": f"t{i}", "timestamp": "2026-11-30T10:00:00Z", "phase": "1", "dev_type": "minor_no_design"}))
                rows.append(json.dumps({"event": "end", "run_id": f"t{i}", "timestamp": "2026-11-30T10:00:20Z", "phase": "1", "dev_type": "minor_no_design", "status": "done", "elapsed_seconds": 5.0, "subagent_count": 2, "read_bytes": 500, "gate_waits": 1}))
            metrics_file.write_text("\n".join(rows) + "\n", encoding="utf-8")

            # Act (実行): 通信API呼び出しを監視しつつ 5,000行集計を実行する
            out_buf = io.StringIO()
            t0 = time.monotonic()
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network call forbidden")), \
                 mock.patch("socket.create_connection", side_effect=AssertionError("network call forbidden")):
                with redirect_stdout(out_buf):
                    rc = dada_metrics.main(["report", "--metrics-file", str(metrics_file), "--min-reduction", "40.0", "--summary"])
            elapsed = time.monotonic() - t0

        # Assert (検証): 5.0秒以内・終了コード0・外部通信0回であること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertLess(elapsed, 5.0)
        self.assertIn("DADA-METRICS: PASS", out_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
