#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_dada_check.py
バージョン番号：1.0.0
作成日：2026-11-30
プログラマ名：DADA Programmer Agent
ファイルの概要：
    基礎機械チェッカ（tools/dada_check.py / UNIT-005）の
    SWP6 5.2節 Carry-over 正規書式許容・書式欠落/自動区分禁止検知、
    および従来型 SW205 の実装・テストファイルパス欄互換解析を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-005 (REQ-005)
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import dada_check  # noqa: E402


def _build_swp6_fixture(
    root: Path,
    tc_001_res: str,
    tc_002_res: str,
    judge: str = "Pass",
) -> None:
    """
    関数名：_build_swp6_fixture
    戻り値：なし
    引数：root (Path), tc_001_res (str), tc_002_res (str), judge (str)
    関数の概要：4章計画表（自動・手動各1件）と5章結果表・6章総合判定を持つテスト用 SWP6 を構築する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-005)
    """
    art = root / "docs" / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    (art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").write_text(
        "# SWP6 テスト仕様書・報告書\n\n"
        "## 4. テストシナリオと項目詳細（計画）\n"
        "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        "| TC-001 | REQ-001 | 自動計算 | なし | a | 1 | 自動 |\n"
        "| TC-002 | REQ-001 | 手動確認 | なし | b | 2 | 手動 |\n\n"
        "## 5. テスト実行結果\n"
        "### 5.2 結果詳細\n"
        "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        f"| TC-001 | 2026-11-30 | {tc_001_res} | 1 | なし |\n"
        f"| TC-002 | 2026-11-30 | {tc_002_res} | 前版確認済 | なし |\n\n"
        "## 6. 総合判定と不具合報告\n"
        "### 6.2 総合判定\n"
        f"**判定: {judge}**\n",
        encoding="utf-8",
    )


class TestDadaCheckUnit005(unittest.TestCase):
    """UNIT-005 dada_check.py 拡張検証の単体テスト。"""

    def test_valid_carryover_for_manual_tc_returns_zero(self) -> None:
        """UNIT-005 (REQ-005): SWP6 5.2節の正規 Carry-over（v1.0 Pass / 影響なし）を合格扱いとすることを検証する。"""
        # Arrange (準備): 自動TCがPass・手動TCが正規Carry-over・判定Passの SWP6 を作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_swp6_fixture(root, tc_001_res="Pass", tc_002_res="Carry-over（v1.0 Pass / 影響なし）", judge="Pass")

            # Act (実行): dada_check.py report を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_check.main(["report", "--root", str(root), "--no-report"])

        # Assert (検証): High 0 件で終了コード 0 となること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertIn("High 0", out_buf.getvalue())

    def test_invalid_carryover_format_and_auto_tc_carryover_return_one(self) -> None:
        """UNIT-005 (REQ-005): 書式欠落および自動区分 TC の Carry-over 記載を High（終了コード1）とすることを検証する。"""
        # Arrange (準備): (1) 書式欠落 Carry-over、(2) 自動区分への正規 Carry-over の2パターンを準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_bad_fmt = Path(tmpdir) / "bad_fmt"
            _build_swp6_fixture(root_bad_fmt, tc_001_res="Pass", tc_002_res="Carry-over", judge="Pass")

            root_auto_co = Path(tmpdir) / "auto_co"
            _build_swp6_fixture(root_auto_co, tc_001_res="Carry-over（v1.0 Pass / 影響なし）", tc_002_res="Pass", judge="Pass")

            # Act (実行): 両ケースで dada_check.py report を実行する
            out_bad = io.StringIO()
            with redirect_stdout(out_bad):
                rc_bad = dada_check.main(["report", "--root", str(root_bad_fmt), "--no-report"])

            out_auto = io.StringIO()
            with redirect_stdout(out_auto):
                rc_auto = dada_check.main(["report", "--root", str(root_auto_co), "--no-report"])

        # Assert (検証): いずれも High 指摘となり終了コード 1 を返すこと
        self.assertEqual(rc_bad, 1, msg=out_bad.getvalue())
        self.assertIn("Carry-over", out_bad.getvalue())
        self.assertEqual(rc_auto, 1, msg=out_auto.getvalue())
        self.assertIn("自動", out_auto.getvalue())

    def test_conventional_sw205_impl_test_path_fields_are_compatible(self) -> None:
        """UNIT-005 (REQ-005): 従来型 SW205 の実装ファイルパス・テストファイルパス欄記載を誤検出しないことを検証する。"""
        # Arrange (準備): 従来型 SW105 / SWP6 / SW205（実装ファイルパス・テストファイルパス欄あり）とコードを構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art = root / "docs" / "artifacts"
            src = root / "src"
            tst = root / "tests"
            art.mkdir(parents=True, exist_ok=True)
            src.mkdir(parents=True, exist_ok=True)
            tst.mkdir(parents=True, exist_ok=True)
            (art / "SW105_ソフトウェア要求仕様書.md").write_text(
                "# SW105\n#### REQ-001: 集計\n- **概要**: CSV合計を計算する。\n", encoding="utf-8"
            )
            (art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").write_text(
                "# SWP6\n## 4. 計画\n| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | 集計 | なし | a.csv | 10 | 自動 |\n",
                encoding="utf-8",
            )
            (art / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
                "# SW205\n#### UNIT-001: 集計器\n"
                "- **責務**: 集計する。\n- **対応要求**: REQ-001\n"
                "- **実装ファイルパス**: `src/calc.py`\n"
                "- **テストファイルパス**: `tests/test_calc.py`\n"
                "- **後方互換方針**: 既存引数を維持する。\n",
                encoding="utf-8",
            )
            (src / "calc.py").write_text("# UNIT-001 / REQ-001\ndef calc():\n    return 10\n", encoding="utf-8")
            (tst / "test_calc.py").write_text("# UNIT-001 / TC-001\ndef test_ok():\n    assert True\n", encoding="utf-8")

            # Act (実行): dada_check.py code を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_check.main(["code", "--root", str(root), "--no-report"])

        # Assert (検証): declared_artifact_units に誤認されず終了コード 0 となること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertIn("High 0", out_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
