#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_eval_harness.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    UNIT-005（tools/eval_harness.py）の単体テストスイート（TC-015〜TC-017）。
    --skip-existing によるレジュームと既存正常ログ非消去保持、FAIL (harness_error) と
    定義ハッシュ不一致の再実行、局所リトライとバッチ完走（9/10=90% 終了0 / 8/10=80% 終了1）、
    6,660文字・16,000文字インライン連携と16,001文字ファイル参照自動切替、
    eval_logs/ と eval_work/ 同一パス拒否、範囲外引数拒否、eval_logs/ 混入検知、
    最低基準・ベースライン緩和違反拒否、および ADR-002 decision2_first 境界判定と
    観点優先規則（passed==0 即 FAIL）を直接 import 方式で高速検証する。
対応機能ID（トレーサビリティ）：
    UNIT-005 (REQ-004, TC-015, TC-016, TC-017)
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Dict, List
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import asdoq_lint  # noqa: E402
import eval_harness  # noqa: E402


def _make_sample_case(
    ev_id: str = "EV-001",
    importance: str = "Must",
    trials: int = 10,
    threshold: float = 0.90,
    responses: Any = None,
) -> Dict[str, Any]:
    """テスト用の標準評価ケース定義辞書を生成する補助関数。"""
    case: Dict[str, Any] = {
        "ev_id": ev_id,
        "tc_id": "TC-004",
        "importance": importance,
        "trials": trials,
        "pass_rate_threshold": threshold,
        "prompt": "仕様の説明と終了コード・必須項目を出力してください。",
        "required_elements": ["終了コード", "必須要素"],
        "forbidden_elements": ["架空仕様"],
        "rubric": [
            {
                "id": "R1",
                "criterion": "必須要素の網羅",
                "pass_rule": "必須要素をすべて含むこと",
                "fail_rule": "1件でも欠落していること",
            },
            {
                "id": "R2",
                "criterion": "禁止要素の非混入",
                "pass_rule": "禁止要素を含まないこと",
                "fail_rule": "1件でも混入していること",
            },
        ],
    }
    if responses is not None:
        case["responses"] = responses
    return case


def _make_valid_log(
    ev_id: str,
    trial_index: int,
    definition_sha256: str,
    status: str = "PASS",
    score: float = 0.95,
    error_summary: str = "",
) -> Dict[str, Any]:
    """ADR-002 必須12キーを満たす採点ログ辞書を生成する補助関数。"""
    return {
        "ev_id": ev_id,
        "trial_index": trial_index,
        "definition_sha256": definition_sha256,
        "status": status,
        "judge_source": "decision2",
        "score": score,
        "needs_llm_judge": False,
        "rubric_results": [
            {"id": "R1", "passed": 1 if status == "PASS" else 0, "reason": ""},
            {"id": "R2", "passed": 1, "reason": ""},
        ],
        "retries_used": 0,
        "output_chars": 120,
        "full_file_ref": None,
        "error_summary": error_summary,
    }


class TestEvalHarnessTC015Resume(unittest.TestCase):
    """TC-015: --skip-existing レジューム・既存ログ非消去・再実行制御の検証。"""

    def test_tc015_skip_existing_preserves_valid_and_reruns_error_and_mismatch(self) -> None:
        """
        正常完了(PASS/FAIL)かつ定義ハッシュ一致の2件のみスキップして既存ファイルを保持し、
        FAIL (harness_error)・ハッシュ不一致・未完了の8件のみ再実行することを検証する。
        """
        # Arrange (準備): 10試行ケースと既存 eval_logs/ (正常2件・harness_error1件・ハッシュ不一致1件) を配置
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_file = tmp_path / "cases.json"
            logs_dir = tmp_path / "eval_logs"
            work_dir = tmp_path / "eval_work"
            report_file = tmp_path / "eval_report.md"
            logs_dir.mkdir(parents=True, exist_ok=True)

            case = _make_sample_case(trials=10, threshold=0.90)
            cases_file.write_text(json.dumps([case], ensure_ascii=False), encoding="utf-8")
            sha = eval_harness.compute_definition_sha256(case)

            # Trial 1 (PASS・ハッシュ一致) と Trial 2 (FAIL・ハッシュ一致) は保持対象
            log1_path = logs_dir / "EV-001_trial_01.json"
            log2_path = logs_dir / "EV-001_trial_02.json"
            log1_raw = json.dumps(
                _make_valid_log("EV-001", 1, sha, status="PASS", score=0.99, error_summary="PRESERVED_1"),
                ensure_ascii=False,
                indent=2,
            )
            log2_raw = json.dumps(
                _make_valid_log("EV-001", 2, sha, status="FAIL", score=0.10, error_summary="PRESERVED_2"),
                ensure_ascii=False,
                indent=2,
            )
            log1_path.write_text(log1_raw, encoding="utf-8")
            log2_path.write_text(log2_raw, encoding="utf-8")

            # Trial 3 (FAIL (harness_error)・ハッシュ一致) は再実行対象
            (logs_dir / "EV-001_trial_03.json").write_text(
                json.dumps(
                    _make_valid_log("EV-001", 3, sha, status="FAIL (harness_error)", score=0.0, error_summary="old timeout"),
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            # Trial 4 (PASS・ハッシュ不一致) は再実行対象
            (logs_dir / "EV-001_trial_04.json").write_text(
                json.dumps(
                    _make_valid_log("EV-001", 4, "stale_hash_0000", status="PASS", score=0.95),
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            executed_indices: List[int] = []

            def mock_judge(payload: Dict[str, Any]) -> Dict[str, Any]:
                executed_indices.append(int(payload["trial_index"]))
                return {
                    "score": 0.92,
                    "judge_source": "decision2",
                    "rubric_results": [
                        {"id": "R1", "passed": 1, "reason": ""},
                        {"id": "R2", "passed": 1, "reason": ""},
                    ],
                }

            # Act (実行): --skip-existing でハーネスを実行
            result = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=logs_dir,
                work_dir=work_dir,
                report_path=report_file,
                skip_existing=True,
                judge_backend=mock_judge,
            )

            # Assert (検証): 2件スキップ・8件再実行・既存正常ログ非消去・9/10合格(exit_code=0)を確認
            self.assertEqual(result["exit_code"], 0)
            self.assertEqual(result["skipped_count"], 2)
            self.assertEqual(result["executed_count"], 8)
            self.assertEqual(executed_indices, [3, 4, 5, 6, 7, 8, 9, 10])
            self.assertEqual(log1_path.read_text(encoding="utf-8"), log1_raw)
            self.assertEqual(log2_path.read_text(encoding="utf-8"), log2_raw)
            self.assertEqual(result["results"][0]["passed_count"], 9)
            self.assertTrue(report_file.is_file())
            # 全10ファイルの必須12キー存在を確認
            for idx in range(1, 11):
                parsed = json.loads((logs_dir / f"EV-001_trial_{idx:02d}.json").read_text(encoding="utf-8"))
                for key in eval_harness.LOG_REQUIRED_12_KEYS:
                    self.assertIn(key, parsed)


class TestEvalHarnessTC016RetryAndLength(unittest.TestCase):
    """TC-016: 局所リトライ完走・長文参照切替境界・範囲外引数拒否の検証。"""

    def test_tc016_local_retry_recovers_on_second_attempt(self) -> None:
        """
        初回例外発生後、max_retries=1 による再試行で成功した場合、
        retries_used=1 かつ PASS として集計されることを検証する。
        """
        # Arrange (準備): Trial 1 の初回のみ TimeoutError を送出するモックを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([_make_sample_case(trials=10, threshold=0.90)]), encoding="utf-8")
            attempts: Dict[int, int] = {}

            def mock_judge(payload: Dict[str, Any]) -> Dict[str, Any]:
                idx = int(payload["trial_index"])
                attempts[idx] = attempts.get(idx, 0) + 1
                if idx == 1 and attempts[idx] == 1:
                    raise TimeoutError("transient timeout")
                return {
                    "score": 0.90,
                    "rubric_results": [
                        {"id": "R1", "passed": 1, "reason": ""},
                        {"id": "R2", "passed": 1, "reason": ""},
                    ],
                }

            # Act (実行): max_retries=1 で実行
            res = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs",
                work_dir=tmp_path / "work",
                report_path=tmp_path / "report.md",
                max_retries=1,
                judge_backend=mock_judge,
            )

            # Assert (検証): 10/10 合格、Trial 1 の retries_used=1 を確認
            self.assertEqual(res["exit_code"], 0)
            self.assertEqual(res["harness_error_count"], 0)
            self.assertEqual(res["results"][0]["passed_count"], 10)
            self.assertEqual(res["results"][0]["trial_logs"][0]["retries_used"], 1)

    def test_tc016_nine_of_ten_passes_and_eight_of_ten_fails_with_batch_completion(self) -> None:
        """
        1試行連続失敗(9/10=90%)は該当試行のみ FAIL (harness_error) 記録後にバッチ完走し終了コード0、
        2試行連続失敗(8/10=80%)は全10試行完走後に基準未達で終了コード1となることを検証する。
        """
        # Arrange (準備): 1試行のみ常時失敗するモックと、2試行常時失敗するモックを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([_make_sample_case(trials=10, threshold=0.90)]), encoding="utf-8")

            def fail_one_judge(payload: Dict[str, Any]) -> Dict[str, Any]:
                if int(payload["trial_index"]) == 1:
                    raise TimeoutError("mock timeout on trial 1")
                return {
                    "score": 0.91,
                    "rubric_results": [
                        {"id": "R1", "passed": 1, "reason": ""},
                        {"id": "R2", "passed": 1, "reason": ""},
                    ],
                }

            def fail_two_judge(payload: Dict[str, Any]) -> Dict[str, Any]:
                if int(payload["trial_index"]) in (1, 2):
                    raise TimeoutError("mock timeout on trial 1/2")
                return {
                    "score": 0.91,
                    "rubric_results": [
                        {"id": "R1", "passed": 1, "reason": ""},
                        {"id": "R2", "passed": 1, "reason": ""},
                    ],
                }

            # Act (実行): 9/10 パターンと 8/10 パターンを実行
            res_9 = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs9",
                work_dir=tmp_path / "work9",
                report_path=tmp_path / "report9.md",
                max_retries=1,
                judge_backend=fail_one_judge,
            )
            res_8 = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs8",
                work_dir=tmp_path / "work8",
                report_path=tmp_path / "report8.md",
                max_retries=1,
                judge_backend=fail_two_judge,
            )

            # Assert (検証): 9/10=0, 8/10=1, いずれも全10試行が記録されていること
            self.assertEqual(res_9["exit_code"], 0)
            self.assertEqual(res_9["executed_count"], 10)
            self.assertEqual(res_9["harness_error_count"], 1)
            self.assertEqual(res_9["results"][0]["trial_logs"][0]["status"], "FAIL (harness_error)")
            self.assertEqual(res_9["results"][0]["trial_logs"][0]["retries_used"], 1)

            self.assertEqual(res_8["exit_code"], 1)
            self.assertEqual(res_8["executed_count"], 10)
            self.assertEqual(res_8["harness_error_count"], 2)
            self.assertEqual(res_8["results"][0]["passed_count"], 8)

    def test_tc016_max_retries_zero_does_not_retry(self) -> None:
        """--max-retries 0 指定時はリトライせず即座に FAIL (harness_error) を記録することを検証する。"""
        # Arrange (準備): 呼び出し回数を記録する失敗モックを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([_make_sample_case(trials=10, threshold=0.90)]), encoding="utf-8")
            t1_calls = 0

            def mock_judge(payload: Dict[str, Any]) -> Dict[str, Any]:
                nonlocal t1_calls
                if int(payload["trial_index"]) == 1:
                    t1_calls += 1
                    raise RuntimeError("boom")
                return {
                    "score": 0.90,
                    "rubric_results": [
                        {"id": "R1", "passed": 1, "reason": ""},
                        {"id": "R2", "passed": 1, "reason": ""},
                    ],
                }

            # Act (実行): max_retries=0 で実行
            res = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs",
                work_dir=tmp_path / "work",
                report_path=tmp_path / "report.md",
                max_retries=0,
                judge_backend=mock_judge,
            )

            # Assert (検証): Trial 1 の呼び出しが1回のみで retries_used=0 であること
            self.assertEqual(res["exit_code"], 0)
            self.assertEqual(t1_calls, 1)
            self.assertEqual(res["results"][0]["trial_logs"][0]["retries_used"], 0)
            self.assertEqual(res["results"][0]["trial_logs"][0]["status"], "FAIL (harness_error)")

    def test_tc016_long_output_boundaries_6660_16000_inline_and_16001_file_ref(self) -> None:
        """
        6,660文字(2ターン)および16,000文字ちょうどはインライン全文を judge_backend へ渡し、
        16,001文字は full_file_ref=False 指定でも強制的に eval_work/ へ全文保存してファイル参照切替することを検証する。
        """
        # Arrange (準備): 6660文字(2ターン合計)・16000文字・16001文字の模擬応答を設定
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            turn1 = "A" * 3329
            turn2 = "B" * 3329
            # "\n\n" で連結すると 3329 + 2 + 3329 = 6660 文字
            resp_6660_turns = [turn1, turn2]
            resp_16000 = "C" * 16000
            resp_16001 = "D" * 16001
            responses = [resp_6660_turns, resp_16000, resp_16001]

            case = _make_sample_case(
                ev_id="EV-LONG",
                importance="Could",
                trials=3,
                threshold=0.60,
                responses=responses,
            )
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([case], ensure_ascii=False), encoding="utf-8")

            observed_payloads: Dict[int, Dict[str, Any]] = {}

            def inspect_judge(payload: Dict[str, Any]) -> Dict[str, Any]:
                observed_payloads[int(payload["trial_index"])] = dict(payload)
                return {
                    "score": 0.95,
                    "rubric_results": [
                        {"id": "R1", "passed": 1, "reason": ""},
                        {"id": "R2", "passed": 1, "reason": ""},
                    ],
                }

            # Act (実行): full_file_ref=False を渡しても16,001文字超時は自動切替が無効化されないことを検証
            res = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs",
                work_dir=tmp_path / "work",
                report_path=tmp_path / "report.md",
                max_output_chars=16000,
                full_file_ref=False,
                judge_backend=inspect_judge,
            )

            # Assert (検証): 6,660と16,000はインライン全文、16,001は eval_work ファイル全文参照
            self.assertEqual(res["exit_code"], 0)
            p1 = observed_payloads[1]
            self.assertEqual(p1["output_chars"], 6660)
            self.assertIsNone(p1["full_file_ref"])
            self.assertEqual(len(p1["inline_output"]), 6660)
            self.assertEqual(p1["response_text"], f"{turn1}\n\n{turn2}")

            p2 = observed_payloads[2]
            self.assertEqual(p2["output_chars"], 16000)
            self.assertIsNone(p2["full_file_ref"])
            self.assertEqual(p2["inline_output"], resp_16000)

            p3 = observed_payloads[3]
            self.assertEqual(p3["output_chars"], 16001)
            self.assertIsNone(p3["inline_output"])
            self.assertIsNotNone(p3["full_file_ref"])
            ref_path = Path(p3["full_file_ref"])
            self.assertTrue(ref_path.is_file())
            self.assertEqual(ref_path.read_text(encoding="utf-8"), resp_16001)

    def test_tc016_out_of_range_cli_args_return_exit_code_2(self) -> None:
        """
        --max-output-chars 8000 および --max-retries 2 が終了コード 2 で拒否されることを検証する。
        """
        # Arrange (準備): 正常ケース定義JSONを作成
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([_make_sample_case()]), encoding="utf-8")

            # Act (実行): 範囲外引数で run_eval および main() を呼び出す
            r_chars = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs1",
                work_dir=tmp_path / "work1",
                report_path=tmp_path / "r1.md",
                max_output_chars=8000,
            )
            r_retries = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs2",
                work_dir=tmp_path / "work2",
                report_path=tmp_path / "r2.md",
                max_retries=2,
            )
            err_buf = io.StringIO()
            out_buf = io.StringIO()
            with redirect_stdout(out_buf), redirect_stderr(err_buf):
                cli_code = eval_harness.main([
                    "--cases", str(cases_file),
                    "--logs-dir", str(tmp_path / "logs3"),
                    "--work-dir", str(tmp_path / "work3"),
                    "--max-output-chars", "8000",
                    "--summary",
                ])

            # Assert (検証): すべて終了コード 2 となることを確認
            self.assertEqual(r_chars["exit_code"], 2)
            self.assertEqual(r_retries["exit_code"], 2)
            self.assertEqual(cli_code, 2)
            self.assertIn("8001", err_buf.getvalue())


class TestEvalHarnessTC017ValidationAndADR002(unittest.TestCase):
    """TC-017: 物理分離・混入検知・閾値緩和違反・ADR-002 境界採点の検証。"""

    def test_tc017_same_logs_and_work_dir_returns_exit_code_2(self) -> None:
        """eval_logs/ と eval_work/ に同一パスを指定すると実行前に終了コード 2 となることを検証する。"""
        # Arrange (準備): 同一ディレクトリパス（相対表現差あり）を用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([_make_sample_case()]), encoding="utf-8")
            same_dir = tmp_path / "shared_dir"
            same_dir_alt = tmp_path / "sub" / ".." / "shared_dir"

            # Act (実行): 同一パスで run_eval を実行
            res = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=same_dir,
                work_dir=same_dir_alt,
                report_path=tmp_path / "report.md",
            )

            # Assert (検証): 実行前に終了コード 2 が返り、ディレクトリは作成されないこと
            self.assertEqual(res["exit_code"], 2)
            self.assertFalse(same_dir.exists())

    def test_tc017_eval_logs_contamination_detection_returns_exit_code_1(self) -> None:
        """
        eval_logs/ 配下の中間ファイル(*.raw.txt, *.tmp.json, prompt_*)・不正JSON・
        必須12キー欠落JSONを終了コード 1 で検知することを検証する。
        """
        # Arrange (準備): 5種類の混入パターンを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([_make_sample_case()]), encoding="utf-8")

            bad_files = [
                ("EV-001.raw.txt", "raw output"),
                ("EV-001_trial_01.tmp.json", "{}"),
                ("prompt_EV-001.json", "{}"),
                ("broken.json", "{not valid json"),
                ("incomplete.json", json.dumps({"ev_id": "EV-001", "status": "PASS"})),
            ]

            for idx, (fname, content) in enumerate(bad_files):
                with self.subTest(contaminated_file=fname):
                    logs_dir = tmp_path / f"logs_{idx}"
                    logs_dir.mkdir(parents=True, exist_ok=True)
                    (logs_dir / fname).write_text(content, encoding="utf-8")

                    # Act (実行): 混入した eval_logs で実行
                    res = eval_harness.run_eval(
                        cases_path=cases_file,
                        logs_dir=logs_dir,
                        work_dir=tmp_path / f"work_{idx}",
                        report_path=tmp_path / f"report_{idx}.md",
                    )

                    # Assert (検証): 終了コード 1 となること
                    self.assertEqual(res["exit_code"], 1)

    def test_tc017_broken_cases_json_returns_exit_code_2(self) -> None:
        """破損または必須キー欠落の評価ケース定義JSONに対して終了コード 2 を返すことを検証する。"""
        # Arrange (準備): 破損JSONと必須キー欠落JSONを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            broken_file = tmp_path / "broken.json"
            broken_file.write_text("{broken", encoding="utf-8")
            missing_key_file = tmp_path / "missing.json"
            bad_case = _make_sample_case()
            del bad_case["rubric"]
            missing_key_file.write_text(json.dumps([bad_case]), encoding="utf-8")

            # Act (実行): 両定義で run_eval を実行
            r1 = eval_harness.run_eval(
                cases_path=broken_file,
                logs_dir=tmp_path / "l1",
                work_dir=tmp_path / "w1",
                report_path=tmp_path / "r1.md",
            )
            r2 = eval_harness.run_eval(
                cases_path=missing_key_file,
                logs_dir=tmp_path / "l2",
                work_dir=tmp_path / "w2",
                report_path=tmp_path / "r2.md",
            )

            # Assert (検証): 終了コード 2 を確認
            self.assertEqual(r1["exit_code"], 2)
            self.assertEqual(r2["exit_code"], 2)

    def test_tc017_threshold_relaxation_and_baseline_violations_return_exit_code_1(self) -> None:
        """
        重要度別最低基準（Must: 10回/0.90, Should: 5回/0.80, Could: 3回/0.60）および
        --baseline を下回る定義を閾値緩和違反として終了コード 1 で拒否することを検証する。
        """
        # Arrange (準備): 各種緩和違反ケースとベースラインファイルを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            violations = [
                ("must_trials_9", _make_sample_case(importance="Must", trials=9, threshold=0.90)),
                ("must_thr_080", _make_sample_case(importance="Must", trials=10, threshold=0.80)),
                ("should_trials_4", _make_sample_case(importance="Should", trials=4, threshold=0.80)),
                ("should_thr_079", _make_sample_case(importance="Should", trials=5, threshold=0.79)),
                ("could_trials_2", _make_sample_case(importance="Could", trials=2, threshold=0.60)),
                ("could_thr_059", _make_sample_case(importance="Could", trials=3, threshold=0.59)),
            ]

            for label, bad_case in violations:
                with self.subTest(case=label):
                    c_file = tmp_path / f"{label}.json"
                    c_file.write_text(json.dumps([bad_case]), encoding="utf-8")

                    # Act (実行)
                    res = eval_harness.run_eval(
                        cases_path=c_file,
                        logs_dir=tmp_path / f"l_{label}",
                        work_dir=tmp_path / f"w_{label}",
                        report_path=tmp_path / f"r_{label}.md",
                    )

                    # Assert (検証): 最低基準違反は終了コード 1
                    self.assertEqual(res["exit_code"], 1)

            # ベースライン比較（ベースライン 0.95 に対して 0.90 を指定）
            valid_must = _make_sample_case(importance="Must", trials=10, threshold=0.90)
            c_file = tmp_path / "must_ok.json"
            c_file.write_text(json.dumps([valid_must]), encoding="utf-8")
            baseline_file = tmp_path / "baseline.json"
            baseline_file.write_text(
                json.dumps({"EV-001": {"trials": 10, "pass_rate_threshold": 0.95}}),
                encoding="utf-8",
            )
            res_base = eval_harness.run_eval(
                cases_path=c_file,
                logs_dir=tmp_path / "l_base",
                work_dir=tmp_path / "w_base",
                report_path=tmp_path / "r_base.md",
                baseline_path=baseline_file,
            )
            self.assertEqual(res_base["exit_code"], 1)

    def test_tc017_adr002_decision2_first_boundaries_and_rubric_priority(self) -> None:
        """
        ADR-002 の decision2_first 境界値（0.85=PASS / 0.84,0.16=needs_llm_judge / 0.15=FAIL）と
        rubric_results に passed==0 が1件以上ある場合の即 FAIL 優先規則を検証する。
        """
        # Arrange (準備): 5種類の境界スコアを試行1〜5に割り当てるモックバックエンドを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            case = _make_sample_case(importance="Should", trials=5, threshold=0.80)
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([case]), encoding="utf-8")

            class BoundaryMockJudge:
                def __init__(self) -> None:
                    self.llm_calls: List[int] = []

                def judge(self, payload: Dict[str, Any]) -> Dict[str, Any]:
                    idx = int(payload["trial_index"])
                    all_ok = [
                        {"id": "R1", "passed": 1, "reason": ""},
                        {"id": "R2", "passed": 1, "reason": ""},
                    ]
                    if idx == 1:
                        # 境界 0.85: 即 PASS, needs_llm_judge=False
                        return {"score": 0.85, "rubric_results": all_ok}
                    if idx == 2:
                        # 境界 0.84: 中間帯 -> needs_llm_judge=True かつ llm_judge 委譲
                        return {"score": 0.84, "rubric_results": all_ok}
                    if idx == 3:
                        # 境界 0.16: 中間帯 -> needs_llm_judge=True かつ llm_judge 委譲
                        return {"score": 0.16, "rubric_results": all_ok}
                    if idx == 4:
                        # 境界 0.15: 即 FAIL, needs_llm_judge=False
                        return {"score": 0.15, "rubric_results": all_ok}
                    # 観点優先規則: score=0.99 でも R2 passed==0 なら即 FAIL, needs_llm_judge=False
                    return {
                        "score": 0.99,
                        "rubric_results": [
                            {"id": "R1", "passed": 1, "reason": ""},
                            {"id": "R2", "passed": 0, "reason": "禁止要素混入"},
                        ],
                    }

                def llm_judge(self, payload: Dict[str, Any], first_result: Dict[str, Any]) -> Dict[str, Any]:
                    idx = int(payload["trial_index"])
                    self.llm_calls.append(idx)
                    return {
                        "status": "PASS" if idx == 2 else "FAIL",
                        "score": first_result["score"],
                        "rubric_results": first_result["rubric_results"],
                    }

            backend = BoundaryMockJudge()

            # Act (実行): decision2_first モードで実行
            res = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs",
                work_dir=tmp_path / "work",
                report_path=tmp_path / "report.md",
                judge_mode="decision2_first",
                judge_backend=backend,
            )

            # Assert (検証): 各試行の status / needs_llm_judge / judge_source / llm_calls を確認
            logs = res["results"][0]["trial_logs"]
            self.assertEqual(logs[0]["status"], "PASS")
            self.assertFalse(logs[0]["needs_llm_judge"])
            self.assertEqual(logs[0]["judge_source"], "decision2")

            self.assertEqual(logs[1]["status"], "PASS")
            self.assertTrue(logs[1]["needs_llm_judge"])
            self.assertEqual(logs[1]["judge_source"], "llm_judge")

            self.assertEqual(logs[2]["status"], "FAIL")
            self.assertTrue(logs[2]["needs_llm_judge"])
            self.assertEqual(logs[2]["judge_source"], "llm_judge")

            self.assertEqual(logs[3]["status"], "FAIL")
            self.assertFalse(logs[3]["needs_llm_judge"])
            self.assertEqual(logs[3]["judge_source"], "decision2")

            self.assertEqual(logs[4]["status"], "FAIL")
            self.assertFalse(logs[4]["needs_llm_judge"])
            self.assertEqual(backend.llm_calls, [2, 3])

    def test_tc017_cli_summary_default_deterministic_and_api_key_redaction(self) -> None:
        """
        CLI --summary 実行時の1行サマリ出力・eval_report.md 出力・APIキー無設定時の決定論的採点、
        および例外内 API キー生値の ***REDACTED*** マスクを検証する。
        """
        # Arrange (準備): 必須要素を含む応答を持つ Could ケースと、生APIキーを含む例外モックを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            case = _make_sample_case(
                ev_id="EV-CLI",
                importance="Could",
                trials=3,
                threshold=0.60,
                responses=["終了コード と 必須要素 を正しく説明します。"] * 3,
            )
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([case], ensure_ascii=False), encoding="utf-8")
            report_file = tmp_path / "eval_report.md"

            out_buf = io.StringIO()
            err_buf = io.StringIO()

            # Act (実行): main() を --summary 付きで実行（オフライン決定論的評価）
            with mock.patch.dict("os.environ", {"GEMINI_API_KEY": ""}, clear=False):
                with mock.patch.object(
                    eval_harness, "resolve_gemini_api_key", return_value=(None, "unset")
                ):
                    with redirect_stdout(out_buf), redirect_stderr(err_buf):
                        exit_code = eval_harness.main([
                            "--cases", str(cases_file),
                            "--logs-dir", str(tmp_path / "logs"),
                            "--work-dir", str(tmp_path / "work"),
                            "--report", str(report_file),
                            "--summary",
                        ])

            # 例外内の APIキー文字列マスク確認
            def leaking_judge(payload: Dict[str, Any]) -> Dict[str, Any]:
                raise RuntimeError("API failure with AIzaSyDummySecretKey1234567890")

            res_redact = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs_redact",
                work_dir=tmp_path / "work_redact",
                report_path=tmp_path / "report_redact.md",
                max_retries=0,
                judge_backend=leaking_judge,
            )

            # Assert (検証): 1行サマリ・レポート書式・APIキーマスクを確認
            self.assertEqual(exit_code, 0)
            lines = [ln for ln in out_buf.getvalue().strip().splitlines() if ln.strip()]
            self.assertEqual(len(lines), 1)
            self.assertTrue(lines[0].startswith("EVAL-HARNESS:"))
            report_text = report_file.read_text(encoding="utf-8")
            self.assertIn("| EV-CLI | TC-004 | 3回 | 3回 | 100% | 60%以上 | 合格 |", report_text)
            self.assertNotRegex(report_text, r"\|\s*1\s*回\s*\|")

            err_summary = res_redact["results"][0]["trial_logs"][0]["error_summary"]
            self.assertNotIn("AIzaSyDummySecretKey", err_summary)
            self.assertIn("***REDACTED***", err_summary)

    def test_tc017_mock_decision1_client_integration_and_retry(self) -> None:
        """
        UNIT-001 の MockDecision1Client を judge_backend として注入したとき、
        1回通信失敗後のリトライ回復と必須12キーの生成が動作することを検証する。
        """
        # Arrange (準備): 初回失敗する MockDecision1Client と Could ケースを用意
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            case = _make_sample_case(
                ev_id="EV-MOCKD1",
                importance="Could",
                trials=3,
                threshold=0.60,
                responses=["応答テキスト"] * 3,
            )
            cases_file = tmp_path / "cases.json"
            cases_file.write_text(json.dumps([case], ensure_ascii=False), encoding="utf-8")
            client = asdoq_lint.MockDecision1Client(fail_times=1)

            # Act (実行): MockDecision1Client を注入して実行
            res = eval_harness.run_eval(
                cases_path=cases_file,
                logs_dir=tmp_path / "logs",
                work_dir=tmp_path / "work",
                report_path=tmp_path / "report.md",
                max_retries=1,
                judge_backend=client,
            )

            # Assert (検証): 1回目試行がリトライ回復し、evaluate_decisions が呼ばれたこと
            self.assertEqual(client.call_count, 4)
            self.assertEqual(res["harness_error_count"], 0)
            self.assertEqual(res["results"][0]["trial_logs"][0]["retries_used"], 1)
            self.assertEqual(res["results"][0]["trial_logs"][0]["judge_source"], "decision2")


if __name__ == "__main__":
    unittest.main()
