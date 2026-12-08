#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_dada_impact.py
バージョン番号：1.0.0
作成日：2026-11-30
プログラマ名：DADA Programmer Agent
ファイルの概要：
    変更影響範囲解析・凍結違反検知 CLI（tools/dada_impact.py / UNIT-002）の
    推移閉包抽出・凍結違反検知・不在起点IDエラー・循環依存停止・5,000行/200ファイル性能・
    外部通信不在を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-002, UNIT-007 (REQ-003, REQ-006, REQ-008) / TC-009, TC-010, TC-011, TC-012, TC-036, TC-038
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

import dada_impact  # noqa: E402


def _build_impact_repo(root: Path, cyclic: bool = False) -> None:
    """
    関数名：_build_impact_repo
    戻り値：なし
    引数：root (Path), cyclic (bool)
    関数の概要：REQ-001〜REQ-003、UNIT-001〜UNIT-004（順依存・逆依存・凍結ユニット）を持つテスト用文書とコードを構築する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-003)
    """
    art = root / "docs" / "artifacts"
    src = root / "src"
    tst = root / "tests"
    art.mkdir(parents=True, exist_ok=True)
    src.mkdir(parents=True, exist_ok=True)
    tst.mkdir(parents=True, exist_ok=True)

    (art / "SW105_仕様.md").write_text(
        "# SW105\n"
        "#### REQ-001: 凍結要件\n- **概要**: 変更されない基盤。\n"
        "#### REQ-002: 変更対象要件\n- **概要**: delimiterオプションを追加する。\n"
        "#### REQ-003: 上位出力要件\n- **概要**: 解析結果を表示する。\n",
        encoding="utf-8",
    )
    (art / "SWP6_テスト.md").write_text(
        "# SWP6\n## 4. 計画\n"
        "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        "| TC-001 | REQ-001 | 凍結単体 | なし | a | 1 | 自動 |\n"
        "| TC-002 | REQ-002 | 区切り追加 | なし | b | 2 | 自動 |\n"
        "| TC-003 | REQ-003 | 上位表示 | なし | c | 3 | 自動 |\n",
        encoding="utf-8",
    )
    u1_dep = "UNIT-002" if cyclic else "なし"
    (art / "SW205_設計.md").write_text(
        "# SW205\n"
        "#### UNIT-001: 基盤パーサ\n"
        f"- **責務**: 基盤処理。\n- **対応要求**: REQ-001\n- **依存先**: {u1_dep}\n"
        "- **実装ファイルパス**: `src/base_parser.py`\n- **テストファイルパス**: `tests/test_base.py`\n\n"
        "#### UNIT-002: 区切りオプション処理\n"
        "- **責務**: オプション解析。\n- **対応要求**: REQ-002\n- **依存先**: UNIT-001\n"
        "- **実装ファイルパス**: `src/delim_opt.py`\n- **テストファイルパス**: `tests/test_delim.py`\n\n"
        "#### UNIT-003: 上位出力コントローラ\n"
        "- **責務**: 出力整形。\n- **対応要求**: REQ-003\n- **依存先**: UNIT-002\n"
        "- **実装ファイルパス**: `src/controller.py`\n- **テストファイルパス**: `tests/test_controller.py`\n\n"
        "#### UNIT-004: 無関係凍結モジュール\n"
        "- **責務**: 独立監査ログ。\n- **対応要求**: REQ-001\n- **依存先**: なし\n"
        "- **実装ファイルパス**: `src/frozen_audit.py`\n- **テストファイルパス**: `tests/test_frozen_audit.py`\n",
        encoding="utf-8",
    )
    (src / "base_parser.py").write_text("# UNIT-001\n", encoding="utf-8")
    (src / "delim_opt.py").write_text("# UNIT-002\n", encoding="utf-8")
    (src / "controller.py").write_text("# UNIT-003\n", encoding="utf-8")
    (src / "frozen_audit.py").write_text("# UNIT-004\n", encoding="utf-8")
    (tst / "test_base.py").write_text("# TC-001 / UNIT-001\n", encoding="utf-8")
    (tst / "test_delim.py").write_text("# TC-002 / UNIT-002\n", encoding="utf-8")
    (tst / "test_controller.py").write_text("# TC-003 / UNIT-003\n", encoding="utf-8")
    (tst / "test_frozen_audit.py").write_text("# TC-001 / UNIT-004\n", encoding="utf-8")


class TestDadaImpactUnit002(unittest.TestCase):
    """UNIT-002 dada_impact.py の単体テスト（TC-009〜TC-012, TC-036, TC-038）。"""

    def test_tc009_analyze_req002_extracts_transitive_closure_files_and_tcs(self) -> None:
        """TC-009 (UNIT-002 / REQ-003): REQ-002起点で依存先・上位依存元推移閉包・関連ファイル・TCを抽出し終了コード0を検証する。"""
        # Arrange (準備): UNIT-003 -> UNIT-002 -> UNIT-001 の依存連鎖リポジトリを構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_impact_repo(root)

            # Act (実行): dada_impact.py analyze --ids REQ-002 --format json を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_impact.main(["analyze", "--ids", "REQ-002", "--root", str(root), "--format", "json"])
            data = json.loads(out_buf.getvalue())

        # Assert (検証): UNIT-001(依存先)・UNIT-002(起点)・UNIT-003(上位依存元)、ファイル、TC が揃い UNIT-004 は含まない
        self.assertEqual(rc, 0)
        self.assertEqual(data["impacted_units"], ["UNIT-001", "UNIT-002", "UNIT-003"])
        self.assertEqual(data["direct_dependencies"], ["UNIT-001"])
        self.assertEqual(data["upstream_dependents"], ["UNIT-003"])
        self.assertIn("src/delim_opt.py", data["impacted_files"])
        self.assertIn("tests/test_delim.py", data["impacted_files"])
        self.assertIn("TC-002", data["impacted_tcs"])
        self.assertIn("TC-003", data["impacted_tcs"])
        self.assertNotIn("src/frozen_audit.py", data["impacted_files"])

    def test_tc010_check_frozen_file_violation_returns_one(self) -> None:
        """TC-010 (UNIT-002 / REQ-003): 凍結ユニットファイル変更を High 検出し終了コード1を返すことを検証する。"""
        # Arrange (準備): 影響外 src/frozen_audit.py と許可ファイル docs/artifacts/SW105_仕様.md を用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_impact_repo(root)

            # Act (実行): check を (A) 許可のみ と (B) 凍結違反混入 で実行する
            out_ok = io.StringIO()
            with redirect_stdout(out_ok):
                rc_ok = dada_impact.main([
                    "check", "--ids", "REQ-002", "--root", str(root),
                    "--changed-files", "src/delim_opt.py", "docs/artifacts/SW105_仕様.md",
                ])

            out_ng = io.StringIO()
            with redirect_stdout(out_ng):
                rc_ng = dada_impact.main([
                    "check", "--ids", "REQ-002", "--root", str(root),
                    "--changed-files", "src/delim_opt.py", "src/frozen_audit.py",
                ])

        # Assert (検証): (A) は 0、(B) は High 違反検出で 1 を返すこと
        self.assertEqual(rc_ok, 0, msg=out_ok.getvalue())
        self.assertEqual(rc_ng, 1, msg=out_ng.getvalue())
        self.assertIn("src/frozen_audit.py", out_ng.getvalue())

    def test_tc011_missing_start_id_req999_returns_two(self) -> None:
        """TC-011 (UNIT-002 / REQ-003): 不在起点ID REQ-999 で標準エラー出力と終了コード2を返すことを検証する。"""
        # Arrange (準備): テスト用リポジトリを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_impact_repo(root)

            # Act (実行): REQ-999 を指定して analyze を実行する
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = dada_impact.main(["analyze", "--ids", "REQ-999", "--root", str(root)])

        # Assert (検証): 欠落IDが標準エラーへ出力され終了コード2となること
        self.assertEqual(rc, 2)
        self.assertIn("REQ-999", err_buf.getvalue())

    def test_tc012_cyclic_dependency_terminates_under_5s_with_warning(self) -> None:
        """TC-012 (UNIT-002 / REQ-003): UNIT-001 <-> UNIT-002 循環依存でハングせず警告付き終了コード0を検証する。"""
        # Arrange (準備): UNIT-001 と UNIT-002 が相互依存するリポジトリを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_impact_repo(root, cyclic=True)

            # Act (実行): REQ-001 起点で analyze を実行し時間を測る
            out_buf = io.StringIO()
            t0 = time.monotonic()
            with redirect_stdout(out_buf):
                rc = dada_impact.main(["analyze", "--ids", "REQ-001", "--root", str(root)])
            elapsed = time.monotonic() - t0

        # Assert (検証): 5.0秒以内・終了コード0・循環依存警告が出力されること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertLess(elapsed, 5.0)
        self.assertIn("循環依存", out_buf.getvalue())

    def test_tc036_large_200_files_5000_lines_under_5s_and_tc038_no_network(self) -> None:
        """TC-036 / TC-038 (UNIT-002 / REQ-003, REQ-008): 5,000行・200ファイル規模の5秒以内解析と外部通信0回を検証する。"""
        # Arrange (準備): 200個のモジュールファイルと5,000行規模の SW105/SW205 を構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art = root / "docs" / "artifacts"
            src = root / "src"
            art.mkdir(parents=True, exist_ok=True)
            src.mkdir(parents=True, exist_ok=True)

            req_lines = ["# SW105"]
            unit_lines = ["# SW205"]
            for i in range(1, 201):
                req_lines.append(f"#### REQ-{i:03d}: 機能{i}\n- **概要**: 要件{i}を処理する。" + ("\n  補足行" * 10))
                dep = f"UNIT-{i-1:03d}" if 1 < i <= 5 else "なし"
                unit_lines.append(
                    f"#### UNIT-{i:03d}: ユニット{i}\n- **責務**: 処理{i}。\n"
                    f"- **対応要求**: REQ-{i:03d}\n- **依存先**: {dep}\n"
                    f"- **実装ファイルパス**: `src/mod_{i:03d}.py`"
                )
                (src / f"mod_{i:03d}.py").write_text(f"# UNIT-{i:03d}\nx = {i}\n" * 15, encoding="utf-8")

            (art / "SW105_大規模.md").write_text("\n".join(req_lines), encoding="utf-8")
            (art / "SW205_大規模.md").write_text("\n".join(unit_lines), encoding="utf-8")

            # Act (実行): 通信遮断モック下で REQ-001 の影響範囲解析を実行する
            out_buf = io.StringIO()
            t0 = time.monotonic()
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network call forbidden")), \
                 mock.patch("socket.create_connection", side_effect=AssertionError("network call forbidden")):
                with redirect_stdout(out_buf):
                    rc = dada_impact.main(["analyze", "--ids", "REQ-001", "--root", str(root), "--summary"])
            elapsed = time.monotonic() - t0

        # Assert (検証): 5.0秒以内・終了コード0であること
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertLess(elapsed, 5.0)
        self.assertIn("DADA-IMPACT: OK", out_buf.getvalue())

    def test_tc011_extract_ids_with_impact_docs_filter_and_errors(self) -> None:
        """TC-011 (UNIT-007 / REQ-006): dada_impact extract --ids 抽出・--with-impact・不在ID終了コード2・性能を検証する。"""
        # Arrange (準備): REQ-001〜REQ-003, UNIT-001〜UNIT-004, TC-001〜TC-003, EV-001 入り文書を構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_impact_repo(root)
            swp6 = root / "docs" / "artifacts" / "SWP6_テスト.md"
            swp6.write_text(
                swp6.read_text(encoding="utf-8")
                + "\n### 4.3 評価セット定義\n"
                "| 評価ID | 対応TC | 入力プロンプト | 必須要素 | 禁止要素 | 判定方法 | 試行回数 | 合格基準 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| EV-001 | TC-002 | test | a | b | check | 5回 | 4回 |\n",
                encoding="utf-8",
            )
            sw205 = root / "docs" / "artifacts" / "SW205_設計.md"
            sw205.write_text(
                sw205.read_text(encoding="utf-8")
                + "\n## 5. 機能ユニット詳細\n### 5.1 UNIT-002 のACI\n| 項目 | 内容 |\n| :--- | :--- |\n| 対応UNIT-ID | UNIT-002 |\n",
                encoding="utf-8",
            )

            # Act (実行): (1) REQ-002 のみ抽出 (2) --with-impact JSON抽出 (3) --docs 限定 (4) 不在ID/不正ID
            out_single = io.StringIO()
            with redirect_stdout(out_single):
                rc_single = dada_impact.main(["extract", "--ids", "REQ-002", "--root", str(root)])

            out_imp = io.StringIO()
            with redirect_stdout(out_imp):
                rc_imp = dada_impact.main(["extract", "--ids", "REQ-002", "--root", str(root), "--with-impact", "--format", "json"])
            imp_data = json.loads(out_imp.getvalue())

            out_sum = io.StringIO()
            with redirect_stdout(out_sum):
                rc_sum = dada_impact.main(["extract", "--ids", "REQ-002", "--root", str(root), "--docs", "SW105", "--summary"])

            err_missing = io.StringIO()
            with redirect_stderr(err_missing):
                rc_missing = dada_impact.main(["extract", "--ids", "REQ-999", "--root", str(root)])

            err_bad = io.StringIO()
            with redirect_stderr(err_bad):
                rc_bad = dada_impact.main(["extract", "--ids", "BAD-ID", "--root", str(root)])

        # Assert (検証): 単体抽出では凍結REQ-001を含まず、--with-impactで関連IDを展開し、不在/不正IDは終了コード2
        self.assertEqual(rc_single, 0)
        self.assertIn("REQ-002", out_single.getvalue())
        self.assertNotIn("REQ-001", out_single.getvalue())
        self.assertEqual(rc_imp, 0)
        self.assertIn("UNIT-002", imp_data["resolved_ids"])
        self.assertIn("TC-002", imp_data["resolved_ids"])
        self.assertIn("EV-001", imp_data["resolved_ids"])
        self.assertEqual(rc_sum, 0)
        self.assertIn("DADA-IMPACT-EXTRACT: OK", out_sum.getvalue())
        self.assertEqual(rc_missing, 2)
        self.assertIn("REQ-999", err_missing.getvalue())
        self.assertEqual(rc_bad, 2)


if __name__ == "__main__":
    unittest.main()
