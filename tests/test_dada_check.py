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
    UNIT-005, UNIT-008 (REQ-005, REQ-006) / TC-012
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

    def test_tc004_tc005_sub_bullets_and_orphan_indent_handling(self) -> None:
        """TC-004 / TC-005 (UNIT-005 / REQ-002): 太字/非太字サブ箇条書き結合、曖昧語検出、親フィールド前インデント無視を検証する。"""
        # Arrange (準備): 親フィールド値空・サブ箇条書きありの SW105/SW205 と曖昧語入りの異常系ケースを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_ok = Path(tmpdir) / "ok"
            art_ok = root_ok / "docs" / "artifacts"
            art_ok.mkdir(parents=True, exist_ok=True)
            (art_ok / "SW105_ソフトウェア要求仕様書.md").write_text(
                "# SW105\n"
                "#### REQ-001: サブ箇条書き展開要求\n"
                "  - 親フィールドより前の孤立インデント行\n"
                "- **概要**: 展開例を確認する。\n"
                "- **入力 / 処理 / 出力**:\n"
                "  - **入力**: CSVファイル（UTF-8）\n"
                "  - 処理: 列数を検査する\n"
                "  - **出力**: 件数を返す\n"
                "- **異常系**: 列数不正時に中断する。\n"
                "- **検証条件 (Acceptance Criteria)**: 100件入力で0件失敗。\n"
                "- **優先度**: Must\n",
                encoding="utf-8",
            )
            (art_ok / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").write_text(
                "# SWP6\n## 4. 計画\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | 正常系 | なし | a.csv | 100件登録 | 手動 |\n",
                encoding="utf-8",
            )
            (art_ok / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
                "# SW205\n#### UNIT-001: 処理ユニット\n"
                "- **責務**: 処理する。\n- **対応要求**: REQ-001\n"
                "- **公開インターフェース**:\n"
                "  - **入力**: CSVファイル\n"
                "  - 出力: 件数\n"
                "- **依存先**: なし\n"
                "- **検証条件**:\n"
                "  - 100件登録時に終了コード0を返すこと。\n",
                encoding="utf-8",
            )

            # Act (実行): trace / lint および曖昧語異常系 lint を実行する
            out_ok = io.StringIO()
            with redirect_stdout(out_ok):
                rc_ok = dada_check.main(["trace", "--root", str(root_ok), "--no-report"])

            out_lint_ok = io.StringIO()
            with redirect_stdout(out_lint_ok):
                rc_lint_ok = dada_check.main(["lint", "--root", str(root_ok), "--no-report"])

            root_bad = Path(tmpdir) / "bad"
            (root_bad / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
            (root_bad / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md").write_text(
                "# SW105\n#### REQ-001: 曖昧サブ箇条書き\n"
                "- **入力 / 処理 / 出力**:\n"
                "  - 処理: 適切に変換する\n"
                "- **検証条件**:\n"
                "  - 10件で動くこと。\n",
                encoding="utf-8",
            )
            out_bad = io.StringIO()
            with redirect_stdout(out_bad):
                rc_bad = dada_check.main(["lint", "--root", str(root_bad), "--no-report"])

        # Assert (検証): 正常時はHigh 0 / Mid 0で例外なく終了し、曖昧語入りは終了コード1となること
        self.assertEqual(rc_ok, 0, msg=out_ok.getvalue())
        self.assertEqual(rc_lint_ok, 0, msg=out_lint_ok.getvalue())
        self.assertIn("High 0 / Mid 0", out_ok.getvalue())
        self.assertEqual(rc_bad, 1, msg=out_bad.getvalue())
        self.assertIn("適切に", out_bad.getvalue())

    def test_tc006_tc007_split_row_escaped_pipe_and_abnormal_inputs(self) -> None:
        """TC-006 / TC-007 (UNIT-005 / REQ-003): 表内 \\| / バッククォート内 | 保護と未閉・行末異常入力耐性を検証する。"""
        # Arrange (準備): \\| や `a|b` を含む REV101 / SWP6 および異常行を用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True, exist_ok=True)
            (art / "REV101_Requirements.md").write_text(
                "# REV101\n"
                "| 指摘ID | 発生日 | 箇所 | 指摘内容 | 対応結果 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| R001 | 2026-12-02 | SW105 | `a|b` および c\\|d の修正 | 対応完了 | 解決済 |\n",
                encoding="utf-8",
            )
            (art / "SWP6_テスト.md").write_text(
                "# SWP6\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | パイプ入力 | なし | `--opt a\\|b` と `c|d` | 正常処理 | 手動 |\n",
                encoding="utf-8",
            )

            # Act (実行): status / lint および split_row 異常入力を評価する
            out_status = io.StringIO()
            with redirect_stdout(out_status):
                rc_status = dada_check.main(["status", "--root", str(root), "--no-report"])

            out_lint = io.StringIO()
            with redirect_stdout(out_lint):
                rc_lint = dada_check.main(["lint", "--root", str(root), "--no-report"])

        # Assert (検証): status未解決0・列ズレMid 0、かつsplit_row異常入力が無限ループ/例外なく完了すること
        self.assertEqual(rc_status, 0, msg=out_status.getvalue())
        self.assertIn("未解決なし", out_status.getvalue())
        self.assertEqual(rc_lint, 0, msg=out_lint.getvalue())
        self.assertIn("Mid 0", out_lint.getvalue())
        self.assertEqual(dada_check.split_row("| A | `unclosed |"), ["A", "`unclosed"])
        self.assertEqual(dada_check.split_row("| A | trail \\|"), ["A", "trail |"])

    def test_tc008_tc009_agent_design_headings_and_skeleton_leftovers(self) -> None:
        """TC-008 / TC-009 (UNIT-005 / REQ-004): エージェント定義版SW205偽陽性ゼロと仮値残存検出を検証する。"""
        # Arrange (準備): テンプレート準拠 SW205/SWP6 と、記入例残骸あり SW205 の2環境を作成する
        import shutil
        with tempfile.TemporaryDirectory() as tmpdir:
            root_ok = Path(tmpdir) / "agent_ok"
            (root_ok / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
            (root_ok / "docs" / "templates" / "agent").mkdir(parents=True, exist_ok=True)
            (root_ok / ".agents" / "skills" / "architect" / "references").mkdir(parents=True, exist_ok=True)
            shutil.copy2(
                REPO_ROOT / "docs" / "templates" / "agent" / "phase3_agent_design_template.md",
                root_ok / "docs" / "templates" / "agent" / "phase3_agent_design_template.md",
            )
            shutil.copy2(
                REPO_ROOT / ".agents" / "skills" / "architect" / "references" / "SW205_skeleton.md",
                root_ok / ".agents" / "skills" / "architect" / "references" / "SW205_skeleton.md",
            )
            (root_ok / "docs" / "artifacts" / "SW205_設計書.md").write_text(
                "# SW205 ソフトウェアアーキテクチャ設計書（エージェント定義版）\n\n"
                "- **開発対象**: エージェント定義\n\n"
                "## 1. 概要\n本文。\n"
                "## 2. システム構成\n本文。\n"
                "## 3. ソフトウェア構成（静的構造）\n本文。\n"
                "## 4. 制御方式（動的振る舞いとリソース割り当て）\n本文。\n"
                "## 5. 機能ユニット詳細（ACI仕様）\n本文。\n"
                "## 6. システムで扱うデータ\n本文。\n"
                "## 7. 例外・異常処理一覧\n本文。\n"
                "## 8. その他・特記事項\n"
                "### 8.3 トレーサビリティ表（REQ ↔ UNIT）\n"
                "**表1：トレーサビリティ表（REQ ↔ UNIT）**\n"
                "| 要求ID | ユニット |\n| :--- | :--- |\n| REQ-001 | UNIT-001 |\n",
                encoding="utf-8",
            )

            # Act (実行): 準拠 SW205 および残骸あり SW205 に対して dada_check.py lint を実行する
            out_ok = io.StringIO()
            with redirect_stdout(out_ok):
                rc_ok = dada_check.main(["lint", "--root", str(root_ok), "--no-report"])

            root_bad = Path(tmpdir) / "agent_bad"
            (root_bad / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
            (root_bad / ".agents" / "skills" / "architect" / "references").mkdir(parents=True, exist_ok=True)
            shutil.copy2(
                REPO_ROOT / ".agents" / "skills" / "architect" / "references" / "SW205_skeleton.md",
                root_bad / ".agents" / "skills" / "architect" / "references" / "SW205_skeleton.md",
            )
            (root_bad / "docs" / "artifacts" / "SW205_設計書.md").write_text(
                "# SW205\n#### UNIT-EX: CSV\n- **責務**: 仮（対象システムの境界）\n",
                encoding="utf-8",
            )
            out_bad = io.StringIO()
            with redirect_stdout(out_bad):
                rc_bad = dada_check.main(["lint", "--root", str(root_bad), "--no-report"])

        # Assert (検証): 準拠文書は High 0 / Mid 0 / 要確認 0、残骸ありは High + 要確認が出ること
        self.assertEqual(rc_ok, 0, msg=out_ok.getvalue())
        self.assertIn("High 0 / Mid 0 / 要確認 0", out_ok.getvalue())
        self.assertEqual(rc_bad, 1, msg=out_bad.getvalue())
        self.assertIn("UNIT-EX", out_bad.getvalue())
        self.assertIn("スケルトンのプレースホルダ", out_bad.getvalue())

    def test_tc015_tc016_check_code_unstarted_note_vs_started_mid(self) -> None:
        """TC-015 / TC-016 (UNIT-005 / REQ-008): Phase 2完了時は未実装TCをNOTE扱い、Phase 4着手後はMidとすることを検証する。"""
        # Arrange (準備): SW205なし(Phase 2)環境と、SW205+一部テストあり(Phase 4)環境を構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_p2 = Path(tmpdir) / "p2"
            (root_p2 / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
            (root_p2 / "tests").mkdir(parents=True, exist_ok=True)
            (root_p2 / "docs" / "artifacts" / "SWP6_テスト.md").write_text(
                "# SWP6\n| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | 検証 | なし | a | 0 | 自動 |\n",
                encoding="utf-8",
            )
            (root_p2 / "tests" / "dummy.py").write_text("# placeholder\n", encoding="utf-8")

            root_p4 = Path(tmpdir) / "p4"
            (root_p4 / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
            (root_p4 / "tests").mkdir(parents=True, exist_ok=True)
            (root_p4 / "docs" / "artifacts" / "SWP6_テスト.md").write_text(
                "# SWP6\n| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | 検証1 | なし | a | 0 | 自動 |\n"
                "| TC-002 | REQ-001 | 検証2 | なし | b | 0 | 自動 |\n",
                encoding="utf-8",
            )
            (root_p4 / "docs" / "artifacts" / "SW205_設計.md").write_text(
                "# SW205\n#### UNIT-001: u\n- **対応要求**: REQ-001\n", encoding="utf-8"
            )
            (root_p4 / "tests" / "test_app.py").write_text("# TC-001 / UNIT-001\n", encoding="utf-8")

            # Act (実行): Phase 2 と Phase 4 それぞれの check_code を呼び出す
            sec_p2 = dada_check.check_code(root_p2, dada_check.load_docs(root_p2))
            sec_p4 = dada_check.check_code(root_p4, dada_check.load_docs(root_p4))

        # Assert (検証): Phase 2 では Mid 0 かつ NOTE 出力、Phase 4 着手後は TC-002 が Mid となること
        self.assertEqual(sec_p2.counts().get(dada_check.MID, 0), 0)
        self.assertTrue(any("NOTE 扱い" in n for n in sec_p2.notes))
        self.assertEqual(sec_p4.counts().get(dada_check.MID, 0), 1)
        self.assertTrue(any("TC-002" in f.location for f in sec_p4.findings))

    def test_tc012_status_open_only_compact_and_zero_open(self) -> None:
        """TC-012 (UNIT-008 / REQ-006): status --open-only で解決済み長文を除外し未解決行のみ抽出することを検証する。"""
        # Arrange (準備): 解決済み長文行と Open/未対応行が混在する環境と、未解決 0 件環境を作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_mix = Path(tmpdir) / "mix"
            art_mix = root_mix / "docs" / "artifacts"
            art_mix.mkdir(parents=True, exist_ok=True)
            (art_mix / "REV101_Requirements.md").write_text(
                "# REV101\n"
                "| 指摘ID | 発生日 | 箇所 | 指摘内容 | 対応結果 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| R001 | 2026-12-01 | SW105 | RESOLVED_LONG_SECRET_MARKER_TEXT | 修正済 | 解決済 |\n"
                "| R002 | 2026-12-08 | SW105 4.2節 | REQ-002 境界条件追記 | 未対応 | Open |\n",
                encoding="utf-8",
            )
            (art_mix / "BUG101_バグ管理表.md").write_text(
                "# BUG101\n"
                "| バグID | 発生日 | 発生機能 | 期待値と実際の結果 | 原因と修正内容 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| B001 | 2026-12-08 | package_release | .git ファイルが混入する | 調査中 | 未解決 |\n",
                encoding="utf-8",
            )

            root_zero = Path(tmpdir) / "zero"
            art_zero = root_zero / "docs" / "artifacts"
            art_zero.mkdir(parents=True, exist_ok=True)
            (art_zero / "REV101_Requirements.md").write_text(
                "# REV101\n"
                "| 指摘ID | 発生日 | 箇所 | 指摘内容 | 対応結果 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| R001 | 2026-12-01 | SW105 | CLOSED_ROW_TEXT | 完了 | Closed |\n",
                encoding="utf-8",
            )

            # Act (実行): 両環境で status --open-only --no-report を実行する
            out_mix = io.StringIO()
            with redirect_stdout(out_mix):
                rc_mix = dada_check.main(["status", "--open-only", "--root", str(root_mix), "--no-report"])

            out_zero = io.StringIO()
            with redirect_stdout(out_zero):
                rc_zero = dada_check.main(["status", "--open-only", "--root", str(root_zero), "--no-report"])

        # Assert (検証): 未解決行 R002/B001 のみ抽出され解決済み行を含まず、0 件時は終了コード 0 であること
        self.assertEqual(rc_mix, 0)
        self.assertIn("R002", out_mix.getvalue())
        self.assertIn("B001", out_mix.getvalue())
        self.assertNotIn("RESOLVED_LONG_SECRET_MARKER_TEXT", out_mix.getvalue())
        self.assertEqual(rc_zero, 0)
        self.assertIn("未解決なし (open=0)", out_zero.getvalue())
        self.assertNotIn("CLOSED_ROW_TEXT", out_zero.getvalue())


if __name__ == "__main__":
    unittest.main()
