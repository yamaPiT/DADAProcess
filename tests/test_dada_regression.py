#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_dada_regression.py
バージョン番号：1.0.0
作成日：2026-11-30
プログラマ名：DADA Programmer Agent
ファイルの概要：
    文書デグレード・回帰ベースライン検証 CLI（tools/dada_regression.py / UNIT-003）の
    凍結ブロック保護・1文字改変・省略マーカー・廃止と別名義再登録・変更ID数値/否定語減少警告・
    不在ベースライン・自動テスト全件/skip・Carry-over資格・5,000行性能・UTF-8 BOM・外部通信不在を
    検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-003 (REQ-004, REQ-005, REQ-008) / TC-013, TC-014, TC-015, TC-016, TC-017, TC-018, TC-019, TC-020, TC-021, TC-022, TC-036, TC-037, TC-038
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

import dada_regression  # noqa: E402


def _build_full_regression_repo(root: Path, req_001_body: str = "- **概要**: タイムアウト 5秒以内に失敗を出力する。エラーを隠蔽しない。") -> None:
    """
    関数名：_build_full_regression_repo
    戻り値：なし
    引数：root (Path), req_001_body (str)
    関数の概要：SW105・SWP6（自動/手動/スモーク/EV）・eval_report.md を備えたベースライン用リポジトリを構築する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-004, REQ-005)
    """
    art = root / "docs" / "artifacts"
    proc = root / "docs" / "process"
    art.mkdir(parents=True, exist_ok=True)
    proc.mkdir(parents=True, exist_ok=True)

    (art / "SW105_仕様.md").write_text(
        "# SW105\n"
        f"#### REQ-001: 安定基盤出力\n{req_001_body}\n"
        "#### REQ-002: 集計処理\n- **概要**: 10秒以内に結果を返す。不正入力を拒否しない変更は不可。\n",
        encoding="utf-8",
    )

    tc_rows = [f"| TC-{i:03d} | REQ-001 | 自動試験{i} | なし | a | ok | 自動 |" for i in range(1, 21)]
    tc_rows.append("| TC-021 | REQ-001 | 非影響手動試験 | なし | b | ok | 手動 |")
    tc_rows.append("| TC-022 | REQ-001 | スモーク必須手動試験 | なし | c | ok | 手動（スモーク必須） |")

    res_rows = [f"| TC-{i:03d} | 2026-11-30 | Pass | ok | なし |" for i in range(1, 23)]
    (art / "SWP6_テスト.md").write_text(
        "# SWP6\n## 4. 計画\n"
        "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        + "\n".join(tc_rows)
        + "\n\n### 4.3 評価セット\n| 評価ID | 対応TC | 試行回数 |\n| :--- | :--- | :--- |\n"
        "| EV-001 | TC-021 | 10回 |\n| EV-002 | TC-022 | 10回 |\n\n"
        "## 5. テスト実行結果\n### 5.2 結果詳細\n"
        "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        + "\n".join(res_rows)
        + "\n\n### 5.3 評価セット実行結果\n| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        "| EV-001 | TC-021 | 10回 | 10回 | 100% | 90%以上 | 合格 |\n"
        "| EV-002 | TC-022 | 10回 | 10回 | 100% | 90%以上 | 合格 |\n",
        encoding="utf-8",
    )
    (proc / "eval_report.md").write_text(
        "# Eval\n| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        "| EV-001 | TC-021 | 10回 | 10回 | 100% | 90%以上 | 合格 |\n"
        "| EV-002 | TC-022 | 10回 | 10回 | 100% | 90%以上 | 合格 |\n",
        encoding="utf-8",
    )


class TestDadaRegressionUnit003(unittest.TestCase):
    """UNIT-003 dada_regression.py の単体テスト（TC-013〜TC-022, TC-036〜TC-038）。"""

    def test_tc013_verify_docs_allows_changed_and_new_req_with_frozen_intact(self) -> None:
        """TC-013 (UNIT-003 / REQ-004): 変更REQ-002更新・新規REQ-003追加・凍結REQ-001不変で終了コード0を検証する。"""
        # Arrange (準備): スナップショット取得後、REQ-002 を更新し REQ-003 を追加する（REQ-001 は不変）
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])
            (root / "docs" / "artifacts" / "SW105_仕様.md").write_text(
                "# SW105\n"
                "#### REQ-001: 安定基盤出力\n- **概要**: タイムアウト 5秒以内に失敗を出力する。エラーを隠蔽しない。\n"
                "#### REQ-002: 集計処理（改訂）\n- **概要**: 10秒以内に区切り集計結果を返す。不正入力を拒否しない変更は不可。\n"
                "#### REQ-003: 新規追加\n- **概要**: CSV平均を出力する。\n",
                encoding="utf-8",
            )

            # Act (実行): verify-docs を --changed-ids REQ-002 REQ-003 で実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_regression.main(["verify-docs", "--root", str(root), "--changed-ids", "REQ-002", "REQ-003"])

        # Assert (検証): デグレード指摘 0 件で終了コード 0 となること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertIn("High=0", out_buf.getvalue())

    def test_tc014_one_char_change_in_frozen_req001_returns_one(self) -> None:
        """TC-014 (UNIT-003 / REQ-004): 凍結対象 REQ-001 の数値文言 1 文字欠落で High 検出・終了コード1を検証する。"""
        # Arrange (準備): 5秒以内 -> 秒以内 へ 1 文字削除した改変文書を作る
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])
            (root / "docs" / "artifacts" / "SW105_仕様.md").write_text(
                "# SW105\n"
                "#### REQ-001: 安定基盤出力\n- **概要**: タイムアウト 秒以内に失敗を出力する。エラーを隠蔽しない。\n"
                "#### REQ-002: 集計処理\n- **概要**: 10秒以内に結果を返す。不正入力を拒否しない変更は不可。\n",
                encoding="utf-8",
            )

            # Act (実行): verify-docs を --changed-ids REQ-002 で実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_regression.main(["verify-docs", "--root", str(root), "--changed-ids", "REQ-002"])

        # Assert (検証): REQ-001 改変が High で検出され終了コード 1 となること
        self.assertEqual(rc, 1, msg=out_buf.getvalue())
        self.assertIn("REQ-001", out_buf.getvalue())

    def test_tc015_omission_marker_in_frozen_block_returns_one(self) -> None:
        """TC-015 (UNIT-003 / REQ-004): 凍結ブロック内への `...省略...` 混入で High 検出・終了コード1を検証する。"""
        # Arrange (準備): REQ-001 に `...省略...` を混入させる
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])
            (root / "docs" / "artifacts" / "SW105_仕様.md").write_text(
                "# SW105\n"
                "#### REQ-001: 安定基盤出力\n- **概要**: ...省略...\n"
                "#### REQ-002: 集計処理\n- **概要**: 10秒以内に結果を返す。不正入力を拒否しない変更は不可。\n",
                encoding="utf-8",
            )

            # Act (実行): verify-docs を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_regression.main(["verify-docs", "--root", str(root), "--changed-ids", "REQ-002"])

        # Assert (検証): 省略記述が High 検出され終了コード 1 となること
        self.assertEqual(rc, 1, msg=out_buf.getvalue())
        self.assertIn("省略", out_buf.getvalue())

    def test_tc016_deprecation_allowed_but_id_reuse_rejected(self) -> None:
        """TC-016 (UNIT-003 / REQ-004): `[廃止 v1.1]` 明記行のみは終了コード0、別名義再登録は High・終了コード1を検証する。"""
        # Arrange (準備): REQ-001 [廃止 v1.1]: 安定基盤出力 のスナップショットを用意し、(A)維持 と (B)別名義再割り当て を準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            (root / "docs" / "artifacts" / "SW105_仕様.md").write_text(
                "# SW105\n"
                "#### REQ-001 [廃止 v1.1]: 安定基盤出力\n- **概要**: 廃止済み。\n"
                "#### REQ-002: 集計処理\n- **概要**: 10秒以内に結果を返す。\n",
                encoding="utf-8",
            )
            dada_regression.main(["snapshot", "--version", "1.1", "--root", str(root)])

            # Act (A): [廃止 v1.1] 明記のまま
            out_a = io.StringIO()
            with redirect_stdout(out_a):
                rc_a = dada_regression.main(["verify-docs", "--root", str(root)])

            # Act (B): 廃止済み REQ-001 へ別要求名「TSV出力」を再登録
            (root / "docs" / "artifacts" / "SW105_仕様.md").write_text(
                "# SW105\n"
                "#### REQ-001: TSV出力\n- **概要**: 別要求名で再利用。\n"
                "#### REQ-002: 集計処理\n- **概要**: 10秒以内に結果を返す。\n",
                encoding="utf-8",
            )
            out_b = io.StringIO()
            with redirect_stdout(out_b):
                rc_b = dada_regression.main(["verify-docs", "--root", str(root), "--changed-ids", "REQ-001"])

        # Assert (検証): (A) は 0、(B) は High 検出で 1 を返すこと
        self.assertEqual(rc_a, 0, msg=out_a.getvalue())
        self.assertEqual(rc_b, 1, msg=out_b.getvalue())
        self.assertIn("再登録", out_b.getvalue())

    def test_tc017_changed_id_number_or_negation_drop_warns_but_returns_zero(self) -> None:
        """TC-017 (UNIT-003 / REQ-004): 変更対象 REQ-002 内の数値・否定語減少で要確認警告・終了コード0を検証する。"""
        # Arrange (準備): スナップショット取得後、REQ-002 から 10秒 と 否定語 を削除する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])
            (root / "docs" / "artifacts" / "SW105_仕様.md").write_text(
                "# SW105\n"
                "#### REQ-001: 安定基盤出力\n- **概要**: タイムアウト 5秒以内に失敗を出力する。エラーを隠蔽しない。\n"
                "#### REQ-002: 集計処理\n- **概要**: 結果を返す。\n",
                encoding="utf-8",
            )

            # Act (実行): verify-docs --changed-ids REQ-002 を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_regression.main(["verify-docs", "--root", str(root), "--changed-ids", "REQ-002"])

        # Assert (検証): High=0 のため終了コード 0、かつ 要確認=1 以上で数値/否定減少を警告すること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertIn("要確認", out_buf.getvalue())
        self.assertIn("REQ-002", out_buf.getvalue())

    def test_tc018_missing_baseline_verify_docs_returns_two(self) -> None:
        """TC-018 (UNIT-003 / REQ-004): 前版ベースライン不在時の verify-docs で標準エラー出力・終了コード2を検証する。"""
        # Arrange (準備): ベースラインを作らないリポジトリを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)

            # Act (実行): 不在ベースラインを指定して verify-docs を実行する
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = dada_regression.main(["verify-docs", "--root", str(root), "--baseline", "missing_baseline.json"])

        # Assert (検証): 不足パス出力＋終了コード2となること
        self.assertEqual(rc, 2)
        self.assertIn("missing_baseline.json", err_buf.getvalue())

    def test_tc019_valid_carryover_for_unaffected_non_smoke_manual_and_ev_returns_zero(self) -> None:
        """TC-019 (UNIT-003 / REQ-005): 全自動20件Pass＋非影響非スモーク手動・非影響EVのみ正規Carry-overで終了コード0を検証する。"""
        # Arrange (準備): 自動20件・TC-021(非スモーク手動)・TC-022(スモーク必須)・EV-001/EV-002 でスナップショット取得
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            test_ids = [f"test_case_{i:02d}" for i in range(1, 21)]
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root), "--test-ids", *test_ids])

            # 改訂後: TC-021 と EV-001 を正規 Carry-over（影響外）、スモーク TC-022 と EV-002 は再実施 Pass
            swp6_text = (root / "docs" / "artifacts" / "SWP6_テスト.md").read_text(encoding="utf-8")
            swp6_text = swp6_text.replace("| TC-021 | 2026-11-30 | Pass |", "| TC-021 | 2026-11-30 | Carry-over（v1.0 Pass / 影響なし） |")
            swp6_text = swp6_text.replace("| EV-001 | TC-021 | 10回 | 10回 | 100% | 90%以上 | 合格 |", "| EV-001 | TC-021 | 10回 | - | - | 90%以上 | Carry-over（v1.0 Pass / 影響なし） |")
            (root / "docs" / "artifacts" / "SWP6_テスト.md").write_text(swp6_text, encoding="utf-8")

            eval_text = (root / "docs" / "process" / "eval_report.md").read_text(encoding="utf-8")
            eval_text = eval_text.replace("| EV-001 | TC-021 | 10回 | 10回 | 100% | 90%以上 | 合格 |", "| EV-001 | TC-021 | 10回 | - | - | 90%以上 | Carry-over（v1.0 Pass / 影響なし） |")
            (root / "docs" / "process" / "eval_report.md").write_text(eval_text, encoding="utf-8")

            res_json = root / "test_result.json"
            res_json.write_text(json.dumps({"total": 20, "passed_ids": test_ids, "skipped": 0, "failed": 0}), encoding="utf-8")

            # Act (実行): verify-tests を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_regression.main([
                    "verify-tests", "--root", str(root),
                    "--impact-tcs", "TC-022", "--impact-evs", "EV-002",
                    "--test-result", str(res_json),
                ])

        # Assert (検証): 回帰検証に合格し終了コード 0 となること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertIn("DADA-REGRESSION: OK", out_buf.getvalue())

    def test_tc020_auto_test_count_drop_and_skip_marker_return_one(self) -> None:
        """TC-020 (UNIT-003 / REQ-005): 自動テスト件数減少(20->19)および skip マーカー混入で High・終了コード1を検証する。"""
        # Arrange (準備): 20件のベースラインと (A) 19件結果 / (B) skip マーカー入りテストファイルを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            test_ids = [f"test_case_{i:02d}" for i in range(1, 21)]
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root), "--test-ids", *test_ids])

            res_drop = root / "drop.json"
            res_drop.write_text(json.dumps({"total": 19, "passed_ids": test_ids[:19], "skipped": 0, "failed": 0}), encoding="utf-8")

            # Act (A): 20 -> 19 減少
            out_a = io.StringIO()
            with redirect_stdout(out_a):
                rc_a = dada_regression.main(["verify-tests", "--root", str(root), "--test-result", str(res_drop)])

            # Act (B): 20件でも skip マーカーがコードに混入
            (root / "tests").mkdir(parents=True, exist_ok=True)
            skip_line = "@unittest." + "skip('later')"
            (root / "tests" / "test_app.py").write_text(f"{skip_line}\ndef test_x():\n    pass\n", encoding="utf-8")
            res_ok = root / "ok.json"
            res_ok.write_text(json.dumps({"total": 20, "passed_ids": test_ids, "skipped": 0, "failed": 0}), encoding="utf-8")
            out_b = io.StringIO()
            with redirect_stdout(out_b):
                rc_b = dada_regression.main(["verify-tests", "--root", str(root), "--test-result", str(res_ok)])

        # Assert (検証): いずれも High 検出で終了コード 1 を返すこと
        self.assertEqual(rc_a, 1, msg=out_a.getvalue())
        self.assertIn("減少", out_a.getvalue())
        self.assertEqual(rc_b, 1, msg=out_b.getvalue())
        self.assertIn("無効化", out_b.getvalue())

    def test_tc021_invalid_carryover_for_auto_impacted_smoke_or_ev_returns_one(self) -> None:
        """TC-021 (UNIT-003 / REQ-005): 自動TC・影響内手動TC・スモーク必須TC・影響内EVの Carry-over で全4件終了コード1を検証する。"""
        # Arrange / Act / Assert: 4ケースを独立ディレクトリで検証する
        co = "Carry-over（v1.0 Pass / 影響なし）"
        cases = [
            ("auto_tc", "| TC-001 | 2026-11-30 | Pass |", f"| TC-001 | 2026-11-30 | {co} |", [], []),
            ("impact_manual", "| TC-021 | 2026-11-30 | Pass |", f"| TC-021 | 2026-11-30 | {co} |", ["TC-021"], []),
            ("smoke_tc", "| TC-022 | 2026-11-30 | Pass |", f"| TC-022 | 2026-11-30 | {co} |", [], []),
            ("impact_ev", "| EV-001 | TC-021 | 10回 | 10回 | 100% | 90%以上 | 合格 |", f"| EV-001 | TC-021 | 10回 | - | - | 90%以上 | {co} |", [], ["EV-001"]),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            for name, old_row, new_row, imp_tcs, imp_evs in cases:
                root = Path(tmpdir) / name
                _build_full_regression_repo(root)
                dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])
                if name == "impact_ev":
                    txt = (root / "docs" / "process" / "eval_report.md").read_text(encoding="utf-8").replace(old_row, new_row)
                    (root / "docs" / "process" / "eval_report.md").write_text(txt, encoding="utf-8")
                else:
                    txt = (root / "docs" / "artifacts" / "SWP6_テスト.md").read_text(encoding="utf-8").replace(old_row, new_row)
                    (root / "docs" / "artifacts" / "SWP6_テスト.md").write_text(txt, encoding="utf-8")
                argv = ["verify-tests", "--root", str(root)]
                if imp_tcs:
                    argv.extend(["--impact-tcs", *imp_tcs])
                if imp_evs:
                    argv.extend(["--impact-evs", *imp_evs])
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = dada_regression.main(argv)
                self.assertEqual(rc, 1, msg=f"{name}: {out_buf.getvalue()}")

    def test_tc022_missing_baseline_or_swp6_in_verify_tests_returns_two(self) -> None:
        """TC-022 (UNIT-003 / REQ-005): 前版ベースラインまたは SWP6 不在の verify-tests で終了コード2を検証する。"""
        # Arrange (準備): ベースライン欠落ディレクトリと SWP6 欠落ディレクトリを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_no_base = Path(tmpdir) / "no_base"
            _build_full_regression_repo(root_no_base)

            root_no_swp6 = Path(tmpdir) / "no_swp6"
            _build_full_regression_repo(root_no_swp6)
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root_no_swp6)])
            (root_no_swp6 / "docs" / "artifacts" / "SWP6_テスト.md").unlink()

            # Act (実行): verify-tests を実行する
            err1, err2 = io.StringIO(), io.StringIO()
            with redirect_stderr(err1):
                rc1 = dada_regression.main(["verify-tests", "--root", str(root_no_base)])
            with redirect_stderr(err2):
                rc2 = dada_regression.main(["verify-tests", "--root", str(root_no_swp6)])

        # Assert (検証): 両方とも欠損メッセージ出力＋終了コード2となること
        self.assertEqual(rc1, 2)
        self.assertTrue(len(err1.getvalue()) > 0)
        self.assertEqual(rc2, 2)
        self.assertIn("SWP6", err2.getvalue())

    def test_tc036_tc037_tc038_large_scale_utf8_bom_and_no_network(self) -> None:
        """TC-036 / TC-037 / TC-038 (UNIT-003): 5,000行5秒以内・UTF-8 BOM読込/BOMなし出力・外部通信0回を検証する。"""
        # Arrange (準備): UTF-8 BOM 付きで 5,000 行規模の SW105 を構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_full_regression_repo(root)
            big_reqs = ["# SW105"]
            for i in range(1, 501):
                big_reqs.append(f"#### REQ-{i:03d}: 要求{i}\n- **概要**: {i}秒以内に処理する。\n" + ("\n  説明行\n" * 4))
            (root / "docs" / "artifacts" / "SW105_仕様.md").write_text("\n".join(big_reqs), encoding="utf-8-sig")

            # Act (実行): 通信遮断モック下で snapshot と verify-docs を実行し時間を測る
            out_snap, out_ver = io.StringIO(), io.StringIO()
            t0 = time.monotonic()
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network call forbidden")), \
                 mock.patch("socket.create_connection", side_effect=AssertionError("network call forbidden")):
                with redirect_stdout(out_snap):
                    rc_s = dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root), "--summary"])
                with redirect_stdout(out_ver):
                    rc_v = dada_regression.main(["verify-docs", "--root", str(root), "--summary"])
            elapsed = time.monotonic() - t0
            raw_bytes = (root / "docs" / "process" / ".regression_baseline.json").read_bytes()

        # Assert (検証): 終了コード0・BOMなし出力(先頭非\xef\xbb\xbf)・5秒以内・外部通信0回であること
        self.assertEqual(rc_s, 0, msg=out_snap.getvalue())
        self.assertEqual(rc_v, 0, msg=out_ver.getvalue())
        self.assertFalse(raw_bytes.startswith(b"\xef\xbb\xbf"))
        self.assertLess(elapsed, 5.0)


if __name__ == "__main__":
    unittest.main()
