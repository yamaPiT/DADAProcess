#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_dada_verify.py
バージョン番号：1.1.0
作成日：2026-11-24
プログラマ名：DADA Programmer Agent
ファイルの概要：
    統合機械検証CLI（tools/dada_verify.py / UNIT-004, UNIT-008）および意味保持検証（style_check.py）・
    既存4CLI後方互換性・Phase 4 報告書既定包含（TC-006）・オプション統一と誤指定案内（TC-008）・
    Decision 2 / キャッシュ透過連携を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-004 (REQ-001, REQ-002) / UNIT-005, UNIT-008 (REQ-003, REQ-004, REQ-006, REQ-008)
    / TC-006, TC-008, TC-009, TC-010, TC-012, TC-013, TC-014
"""

from __future__ import annotations

import io
import json
import os
import subprocess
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

import agent_def_check  # noqa: E402
import asdoq_lint  # noqa: E402
import dada_check  # noqa: E402
import dada_verify  # noqa: E402
import style_check  # noqa: E402


class TestDadaVerifyUnit008(unittest.TestCase):
    """UNIT-008 統合機械検証CLIと意味保持検証の単体テスト（TC-008, TC-009, TC-012, TC-013, TC-014）。"""

    def test_tc008_style_verify_preserves_meaning_returns_zero(self) -> None:
        """TC-008 (UNIT-008 / REQ-003): ID・数値・単位・否定極性を維持した推敲で終了コード0を検証する。"""
        # Arrange (準備): 一時ディレクトリに元のMarkdown文書と意味スナップショットを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc_path = root / "sample.md"
            original_text = (
                "# 1. 要求定義\n\n"
                "#### REQ-001: 憲法圧縮\n"
                "- **検証条件**: `.agents/AGENTS.md` は 12,288 bytes 以下とし、無断で実装を開始しない。\n"
            )
            doc_path.write_text(original_text, encoding="utf-8")
            snap_dir = root / "docs" / "process" / ".style_snapshots"

            with mock.patch.object(style_check, "SNAPSHOT_DIR", snap_dir):
                snap_rc = style_check.main(["snapshot", "--input", str(doc_path), "--summary"])
                self.assertEqual(snap_rc, 0)

                # 表現のみ自然化し、REQ-001・12,288 bytes・否定極性（しない）を保持して更新する
                naturalized_text = (
                    "# 1. 要求定義\n\n"
                    "#### REQ-001: 憲法圧縮\n"
                    "- **検証条件**: `.agents/AGENTS.md` の容量は 12,288 bytes 以下に抑え、承認前に実装しない。\n"
                )
                doc_path.write_text(naturalized_text, encoding="utf-8")

                # Act (実行): style_check.py verify および dada_verify.py を実行する
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    verify_rc = style_check.main(["verify", "--input", str(doc_path)])
                dv_buf = io.StringIO()
                with redirect_stdout(dv_buf):
                    dv_rc = dada_verify.main([
                        "--root", str(root),
                        "--input", str(doc_path),
                        "--summary",
                    ])

        # Assert (検証): 意味保持検証が差分異常なし（終了コード0）を返すこと
        self.assertEqual(verify_rc, 0)
        self.assertIn("STYLE-VERIFY: OK", out_buf.getvalue())
        self.assertEqual(dv_rc, 0)
        self.assertIn("DADA-VERIFY: OK", dv_buf.getvalue())

    def test_tc009_style_verify_detects_number_or_negation_loss_returns_one(self) -> None:
        """TC-009 (UNIT-008 / REQ-003): 数値削除と否定極性反転を検出し終了コード1を返すことを検証する。"""
        # Arrange (準備): 数値 12,288 と否定表現を含む文書のスナップショットを保存後、数値を削除・否定反転する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc_path = root / "broken.md"
            doc_path.write_text(
                "# 1. 仕様\n\n"
                "#### REQ-001: 容量制約\n"
                "- **検証条件**: サイズは 12,288 bytes 以下とし、失敗時は再試行しない。\n",
                encoding="utf-8",
            )
            snap_dir = root / "docs" / "process" / ".style_snapshots"

            with mock.patch.object(style_check, "SNAPSHOT_DIR", snap_dir):
                style_check.main(["snapshot", "--input", str(doc_path)])
                doc_path.write_text(
                    "# 1. 仕様\n\n"
                    "#### REQ-001: 容量制約\n"
                    "- **検証条件**: サイズは規定値以下とし、失敗時は再試行する。\n",
                    encoding="utf-8",
                )

                # Act (実行): verify と dada_verify を実行して変化検出結果を取得する
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    verify_rc = style_check.main(["verify", "--input", str(doc_path)])
                dv_buf = io.StringIO()
                with redirect_stdout(dv_buf):
                    dv_rc = dada_verify.main([
                        "--root", str(root),
                        "--input", str(doc_path),
                        "--summary",
                    ])

        # Assert (検証): 数値消失で終了コード1、否定減少の警告も標準出力へ出力されること
        self.assertEqual(verify_rc, 1)
        output_text = out_buf.getvalue()
        self.assertIn("12,288", output_text)
        self.assertIn("しない", output_text)
        self.assertEqual(dv_rc, 1)
        self.assertIn("DADA-VERIFY: NG", dv_buf.getvalue())

    def test_tc012_1000_lines_under_3s_default_off_and_orthogonal_dedup(self) -> None:
        """TC-012 (UNIT-008 / REQ-004): 1,000行文書の3秒以内処理・既定off・直交重複排除・キャッシュを検証する。"""
        # Arrange (準備): 1,000行規模の開発文書ダミー（曖昧語・指示語・長文を含む）を作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art_dir = root / "docs" / "artifacts"
            art_dir.mkdir(parents=True, exist_ok=True)
            sw105_path = art_dir / "SW105_ソフトウェア要求仕様書.md"

            long_sentence = (
                "この処理は利用者の入力データを受け取ってから内部の検証処理と変換処理を順番に実行したうえで"
                "出力ディレクトリへ結果を書き出し、さらに後続工程へ通知を行うための一連の長大な処理手順である。"
            )
            lines = [
                "# 1. 概要",
                "読み手は開発者とする。目的は性能検証である。適用範囲は対象内と対象外とする。",
                "",
                "## 2. 機能要求",
                "#### REQ-001: 高速応答",
                "- **概要**: 適切に処理する。上記の手順を用いる。",
                "- **異常系**: エラー時は停止する。",
                "- **検証条件 (Acceptance Criteria)**: 適切に動作すること。",
                "- **優先度**: Must",
                f"- {long_sentence}",
            ]
            for i in range(990):
                lines.append(f"- 項目{i + 1}: 入力値{i + 1}に対して応答コード{i % 5}を返す。")
            sw105_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            # Act (実行): --decision1 省略（既定 auto、APIキー未設定環境）で1,000行文書を実行し、所要時間・キャッシュHIT/MISSを計測する
            env_without_key = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            with mock.patch.dict(os.environ, env_without_key, clear=True):
                with mock.patch.object(asdoq_lint.RestDecision1Client, "evaluate_decisions") as mock_api:
                    out_first = io.StringIO()
                    t0 = time.perf_counter()
                    with redirect_stdout(out_first):
                        rc1 = dada_verify.main([
                            "--root", str(root),
                            "--phase", "1",
                            "--input", str(sw105_path),
                            "--profile", "sw105",
                        ])
                    elapsed1 = time.perf_counter() - t0

                    # キャッシュ再利用（未編集 -> HIT、1文字追記 -> MISS）を検証する
                    out_hit = io.StringIO()
                    with redirect_stdout(out_hit):
                        rc_hit = dada_verify.main([
                            "--root", str(root),
                            "--phase", "1",
                            "--input", str(sw105_path),
                            "--profile", "sw105",
                            "--reuse-cache",
                            "--summary",
                        ])

                    with sw105_path.open("a", encoding="utf-8") as fp:
                        fp.write("- 追記行: 追加条件は 10 件以下とする。\n")

                    out_miss = io.StringIO()
                    with redirect_stdout(out_miss):
                        rc_miss = dada_verify.main([
                            "--root", str(root),
                            "--phase", "1",
                            "--input", str(sw105_path),
                            "--profile", "sw105",
                            "--reuse-cache",
                            "--summary",
                        ])

            report_file = root / "docs" / "process" / "check_report.md"
            cache_file = root / "docs" / "process" / ".verify_cache.json"
            report_exists = report_file.is_file()
            cache_exists = cache_file.is_file()
            report_text = report_file.read_text(encoding="utf-8") if report_exists else ""

            # --no-report 時はレポート出力を抑止することを確認する
            report_file.unlink()
            with redirect_stdout(io.StringIO()):
                dada_verify.main([
                    "--root", str(root),
                    "--phase", "1",
                    "--input", str(sw105_path),
                    "--profile", "sw105",
                    "--no-report",
                    "--summary",
                ])
            report_after_no_report = report_file.exists()

        # Assert (検証): 3.0秒以内・外部API未呼び出し・統合レポート生成・重複統合・キャッシュ動作を確認する
        self.assertLess(elapsed1, 3.0)
        self.assertIn(rc1, (0, 1))
        self.assertEqual(mock_api.call_count, 0)
        self.assertTrue(report_exists)
        self.assertTrue(cache_exists)
        self.assertIn("DADA-VERIFY:", out_first.getvalue())
        self.assertIn("decision1=off", out_first.getvalue())
        self.assertIn("重複統合", report_text)
        self.assertIn("cache=HIT", out_hit.getvalue())
        self.assertEqual(rc_hit, rc1)
        self.assertIn("cache=MISS", out_miss.getvalue())
        self.assertEqual(rc_miss, rc1)
        self.assertFalse(report_after_no_report)

    def test_tc013_existing_four_clis_backward_compatibility(self) -> None:
        """TC-013 (UNIT-008 / REQ-004): 既存4CLIのサブコマンドと終了コード0/1/2の後方互換を検証する。"""
        # Arrange (準備): 既存4CLIの最小正常入力・エラー入力を準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            clean_md = root / "clean.md"
            clean_md.write_text("# 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n", encoding="utf-8")

            # Act (実行): 既存4CLIの既存インターフェースを呼び出す
            with redirect_stdout(io.StringIO()):
                rc_dada_ok = dada_check.main(["all", "--root", str(root), "--no-report", "--summary"])
            with redirect_stderr(io.StringIO()):
                rc_dada_err = dada_check.main(["all", "--root", str(root / "missing")])

            with redirect_stdout(io.StringIO()):
                rc_asdoq_ok = asdoq_lint.main(["--input", str(clean_md), "--profile", "general", "--summary"])
            with redirect_stderr(io.StringIO()):
                rc_asdoq_err = asdoq_lint.main(["--input", str(root / "missing.md")])

            with redirect_stdout(io.StringIO()):
                rc_style_ok = style_check.main(["lint", "--input", str(clean_md), "--summary"])
            with redirect_stderr(io.StringIO()):
                rc_style_err = style_check.main(["lint", "--input", str(root / "missing.md")])

            with redirect_stdout(io.StringIO()):
                rc_adc_ok = agent_def_check.main(["all", "--root", str(root), "--no-report", "--summary"])
            with redirect_stderr(io.StringIO()):
                rc_adc_err = agent_def_check.main(["all", "--root", str(root / "missing")])

        # Assert (検証): 既存4CLIが変更前と同じ終了コード（正常0・エラー2）を返すこと
        self.assertEqual(rc_dada_ok, 0)
        self.assertEqual(rc_dada_err, 2)
        self.assertEqual(rc_asdoq_ok, 0)
        self.assertEqual(rc_asdoq_err, 2)
        self.assertEqual(rc_style_ok, 0)
        self.assertEqual(rc_style_err, 2)
        self.assertEqual(rc_adc_ok, 0)
        self.assertEqual(rc_adc_err, 2)

    def test_tc014_error_cases_return_exit_code_2_without_network(self) -> None:
        """TC-014 (UNIT-008 / REQ-004): 不在ファイル・不正引数・APIキー未設定--decision1 onで終了コード2を検証する。"""
        # Arrange (準備): 空の一時ルートとテスト用入力ファイルを用意し、GEMINI_API_KEYを除外した環境を作る
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            sample = root / "doc.md"
            sample.write_text("# 概要\n本文。\n", encoding="utf-8")

            env_without_key = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            with mock.patch.dict(os.environ, env_without_key, clear=True):
                with mock.patch("urllib.request.urlopen") as mock_urlopen:
                    # Act (実行): 3種類の異常条件をそれぞれ実行する
                    err_missing = io.StringIO()
                    with redirect_stderr(err_missing):
                        rc_missing = dada_verify.main(["--root", str(root), "--input", str(root / "no_file.md")])

                    err_opt = io.StringIO()
                    with redirect_stderr(err_opt):
                        rc_opt = dada_verify.main(["--root", str(root), "--unknown-flag"])

                    err_key = io.StringIO()
                    with redirect_stderr(err_key):
                        rc_key = dada_verify.main([
                            "--root", str(root),
                            "--input", str(sample),
                            "--decision1", "on",
                        ])

        # Assert (検証): すべて外部通信せず標準エラーへ原因を出力し終了コード2で終了すること
        self.assertEqual(mock_urlopen.call_count, 0)
        self.assertEqual(rc_missing, 2)
        self.assertTrue(len(err_missing.getvalue()) > 0)
        self.assertEqual(rc_opt, 2)
        self.assertTrue(len(err_opt.getvalue()) > 0)
        self.assertEqual(rc_key, 2)
        self.assertIn("GEMINI_API_KEY", err_key.getvalue())

    def test_unit004_focus_changed_baseline_boundary_and_regression_integration(self) -> None:
        """UNIT-004 (REQ-003, REQ-004, REQ-005, REQ-007): 変更ID優先表示・ベースライン境界・文書デグレード統合検証を行う。"""
        # Arrange (準備): REQ-001/REQ-002 入り開発文書を用意し、スナップショット前後を比較する
        import dada_regression

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True, exist_ok=True)
            sw105 = art / "SW105_仕様.md"
            sw105.write_text(
                "# 1. 概要\n目的は検証である。読み手は開発者とする。適用範囲は対象内とする。\n"
                "#### REQ-001: 凍結機能\n- **概要**: 適切に動作する。10秒以内。\n"
                "#### REQ-002: 改訂対象\n- **概要**: 適切に判定する。20件以内。\n",
                encoding="utf-8",
            )
            (art / "SW205_設計.md").write_text(
                "# SW205\n#### UNIT-001: 凍結\n- **対応要求**: REQ-001\n- **依存先**: なし\n"
                "#### UNIT-002: 改訂\n- **対応要求**: REQ-002\n- **依存先**: なし\n",
                encoding="utf-8",
            )
            (art / "SWP6_テスト.md").write_text(
                "# SWP6\n| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | test1 | なし | a | 10秒 | 自動 |\n"
                "| TC-002 | REQ-002 | test2 | なし | b | 20件 | 自動 |\n",
                encoding="utf-8",
            )

            # Act 1: 明示 --baseline 不在時は終了コード 2
            err_b = io.StringIO()
            with redirect_stderr(err_b):
                rc_missing_b = dada_verify.main(["--root", str(root), "--phase", "1", "--baseline", "missing_b.json"])

            # Act 2: スナップショット後に凍結 REQ-001 を無断改変 + REQ-002 優先表示
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])
            sw105.write_text(
                "# 1. 概要\n目的は検証である。読み手は開発者とする。適用範囲は対象内とする。\n"
                "#### REQ-001: 凍結機能\n- **概要**: 適切に動作する。99秒以内。\n"
                "#### REQ-002: 改訂対象\n- **概要**: 適切に判定する。20件以内。\n",
                encoding="utf-8",
            )
            out_focus = io.StringIO()
            t0 = time.perf_counter()
            with redirect_stdout(out_focus):
                rc_deg = dada_verify.main([
                    "--root", str(root), "--phase", "1", "--input", str(sw105), "--profile", "sw105",
                    "--changed-ids", "REQ-002", "--focus-changed",
                ])
            elapsed = time.perf_counter() - t0

        # Assert (検証): 明示不在は2、凍結改変統合検出は1、REQ-002優先表示かつ5秒以内であること
        self.assertEqual(rc_missing_b, 2)
        self.assertEqual(rc_deg, 1, msg=out_focus.getvalue())
        self.assertLess(elapsed, 5.0)
        self.assertIn("変更ID優先表示: REQ-002", out_focus.getvalue())
        self.assertIn("文書デグレード検証", out_focus.getvalue())
        self.assertIn("[優先:変更範囲]", out_focus.getvalue())

    def test_tc010_default_cache_on_no_cache_and_include_report(self) -> None:
        """TC-010 (UNIT-005 / REQ-006): キャッシュ既定ON・--no-cache・--reuse-cache互換・--include-report統合検証を検証する。"""
        # Arrange (準備): SW105 / SWP6(1〜4章のみ) / SW205 の最小リポジトリを構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True, exist_ok=True)
            (art / "SW105_仕様.md").write_text(
                "# 1. 概要\n目的は検証である。読み手は開発者とする。適用範囲は対象内とする。\n"
                "#### REQ-001: 機能A\n- **概要**: 10件を出力する。\n"
                "- **入力 / 処理 / 出力**: 入力を受け取り出力する。\n- **異常系**: 停止する。\n"
                "- **検証条件 (Acceptance Criteria)**: 終了コード0。\n- **優先度**: Must\n",
                encoding="utf-8",
            )
            swp6 = art / "SWP6_テスト.md"
            swp6.write_text(
                "# SWP6\n## 4. 計画\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | normal | なし | a | 0 | 手動 |\n",
                encoding="utf-8",
            )
            (art / "SW205_設計.md").write_text(
                "# SW205\n#### UNIT-001: モジュールA\n"
                "- **責務**: 処理する。\n- **対応要求**: REQ-001\n"
                "- **公開インターフェース**: 関数 `run()` を提供し、エラー時は 1 を返す。\n"
                "- **依存先**: なし\n- **検証条件**: 終了コード 0 を返すこと。\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "a.py").write_text("# UNIT-001\n", encoding="utf-8")

            # Act (実行): (1) 既定実行1回目(MISS) -> (2) 2回目(HIT) -> (3) --no-cache(OFF) -> (4) --reuse-cache(HIT)
            # (5) --phase 4 --include-report（5〜6章未作成でNG=1、記入後OK=0、キャッシュキー分離確認）
            outs = []
            for argv in (
                ["--root", str(root), "--phase", "1", "--input", str(art / "SW105_仕様.md"), "--profile", "sw105", "--decision1", "off", "--summary"],
                ["--root", str(root), "--phase", "1", "--input", str(art / "SW105_仕様.md"), "--profile", "sw105", "--decision1", "off", "--summary"],
                ["--root", str(root), "--phase", "1", "--input", str(art / "SW105_仕様.md"), "--profile", "sw105", "--decision1", "off", "--no-cache", "--summary"],
                ["--root", str(root), "--phase", "1", "--input", str(art / "SW105_仕様.md"), "--profile", "sw105", "--decision1", "off", "--reuse-cache", "--summary"],
            ):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = dada_verify.main(argv)
                outs.append((rc, buf.getvalue()))

            # Phase 4 報告書除外検証（--skip-report -> 0）と --include-report（報告書未記入 -> 1）
            buf_no_rep = io.StringIO()
            with redirect_stdout(buf_no_rep):
                rc_no_rep = dada_verify.main(["--root", str(root), "--phase", "4", "--skip-report", "--decision1", "off", "--summary"])

            buf_rep_ng = io.StringIO()
            with redirect_stdout(buf_rep_ng):
                rc_rep_ng = dada_verify.main(["--root", str(root), "--phase", "4", "--include-report", "--decision1", "off", "--summary"])

            # 5〜6章を追記して --include-report 再実行 -> MISS かつ 0
            swp6.write_text(
                swp6.read_text(encoding="utf-8")
                + "\n## 5. テスト実行結果\n### 5.2 結果詳細\n"
                "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | 2026-12-08 | Pass | 0 | なし |\n"
                "\n## 6. 総合判定と不具合報告\n### 6.2 総合判定\n**判定: Pass**\n",
                encoding="utf-8",
            )
            buf_rep_ok = io.StringIO()
            with redirect_stdout(buf_rep_ok):
                rc_rep_ok = dada_verify.main(["--root", str(root), "--phase", "4", "--include-report", "--decision1", "off", "--summary"])

        # Assert (検証): 既定キャッシュHIT/MISS/OFFおよび --include-report のキャッシュ分離と報告書検証を確認
        self.assertIn("cache=MISS", outs[0][1])
        self.assertIn("cache=HIT", outs[1][1])
        self.assertIn("cache=OFF", outs[2][1])
        self.assertIn("cache=HIT", outs[3][1])
        self.assertEqual(rc_no_rep, 0, msg=buf_no_rep.getvalue())
        self.assertEqual(rc_rep_ng, 1, msg=buf_rep_ng.getvalue())
        self.assertIn("cache=MISS", buf_rep_ng.getvalue())
        self.assertEqual(rc_rep_ok, 0, msg=buf_rep_ok.getvalue())
        self.assertIn("cache=MISS", buf_rep_ok.getvalue())


class TestDadaVerifyUnit004(unittest.TestCase):
    """UNIT-004 (REQ-001, REQ-002): Phase 4 報告書既定包含・CLI拡張・--target 誤指定案内・Decision 2 透過連携。"""

    def test_tc006_phase4_default_includes_report_compat_and_skip_report(self) -> None:
        """TC-006 (UNIT-004 / REQ-002): --phase 4 の report 既定包含・--include-report 互換・--skip-report 除外とキャッシュ分離を検証する。"""
        # Arrange (準備): 6.2節総合判定が欠落したSWP6（1〜4章のみ）を含む最小リポジトリを構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True, exist_ok=True)
            (art / "SW105_仕様.md").write_text(
                "# 1. 概要\n目的は検証である。読み手は開発者とする。適用範囲は対象内とする。\n"
                "#### REQ-001: 機能A\n- **概要**: 10件を出力する。\n"
                "- **入力 / 処理 / 出力**: 入力を受け取り出力する。\n- **異常系**: 停止する。\n"
                "- **検証条件 (Acceptance Criteria)**: 終了コード0。\n- **優先度**: Must\n",
                encoding="utf-8",
            )
            swp6 = art / "SWP6_テスト.md"
            swp6.write_text(
                "# SWP6\n## 4. 計画\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | normal | なし | a | 0 | 手動 |\n",
                encoding="utf-8",
            )
            (art / "SW205_設計.md").write_text(
                "# SW205\n#### UNIT-001: モジュールA\n"
                "- **責務**: 処理する。\n- **対応要求**: REQ-001\n"
                "- **公開インターフェース**: 関数 `run()` を提供し、エラー時は 1 を返す。\n"
                "- **依存先**: なし\n- **検証条件**: 終了コード 0 を返すこと。\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "a.py").write_text("# UNIT-001\n", encoding="utf-8")

            # Act (実行): (1) --phase 4 既定, (2) --phase 4 --include-report, (3) --phase 4 --skip-report, (4) --phase 1, (5) SWP6 5〜6章追記後 --phase 4
            out_def = io.StringIO()
            with redirect_stdout(out_def):
                rc_def = dada_verify.main(["--root", str(root), "--phase", "4", "--decision", "off"])

            out_inc = io.StringIO()
            with redirect_stdout(out_inc):
                rc_inc = dada_verify.main(["--root", str(root), "--phase", "4", "--include-report", "--decision", "off", "--summary"])

            out_skip = io.StringIO()
            with redirect_stdout(out_skip):
                rc_skip = dada_verify.main(["--root", str(root), "--phase", "4", "--skip-report", "--decision", "off", "--summary"])

            out_p1 = io.StringIO()
            with redirect_stdout(out_p1):
                rc_p1 = dada_verify.main(["--root", str(root), "--phase", "1", "--decision", "off", "--summary"])

            swp6.write_text(
                swp6.read_text(encoding="utf-8")
                + "\n## 5. テスト実行結果\n### 5.2 結果詳細\n"
                "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | 2026-12-20 | Pass | 0 | なし |\n"
                "\n## 6. 総合判定と不具合報告\n### 6.2 総合判定\n**判定: Pass**\n",
                encoding="utf-8",
            )
            out_pass = io.StringIO()
            with redirect_stdout(out_pass):
                rc_pass = dada_verify.main(["--root", str(root), "--phase", "4", "--decision", "off", "--summary"])

        # Assert (検証): 既定・互換はHigh検出(1)、--skip-report除外(0)かつキャッシュ分離、非Phase4は除外(0)、5〜6章記入後Pass(0)
        self.assertEqual(rc_def, 1, msg=out_def.getvalue())
        self.assertIn("総合テスト報告書の完成", out_def.getvalue())
        self.assertEqual(rc_inc, 1, msg=out_inc.getvalue())
        self.assertEqual(rc_skip, 0, msg=out_skip.getvalue())
        self.assertIn("cache=MISS", out_skip.getvalue())
        self.assertEqual(rc_p1, 0, msg=out_p1.getvalue())
        self.assertEqual(rc_pass, 0, msg=out_pass.getvalue())
        self.assertIn("cache=MISS", out_pass.getvalue())

    def test_tc008_input_file_alias_and_target_file_misuse_guidance(self) -> None:
        """TC-008 (UNIT-004 / REQ-002): --input/--file 同一結果と --target path.md 誤指定時の案内・終了コード2を検証する。"""
        # Arrange (準備): 検査対象Markdownファイルと拡張子なし実在ファイルを準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "sample.md"
            doc.write_text(
                "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n",
                encoding="utf-8",
            )
            plain_file = root / "plain_doc"
            plain_file.write_text("plain", encoding="utf-8")

            # Act (実行): --input と --file の同一性、排他エラー、および --target 各種誤指定を実行する
            out_in = io.StringIO()
            with redirect_stdout(out_in):
                rc_in = dada_verify.main([
                    "--root", str(root), "--input", str(doc), "--decision", "off", "--no-cache", "--summary",
                ])

            out_file = io.StringIO()
            with redirect_stdout(out_file):
                rc_file = dada_verify.main([
                    "--root", str(root), "--file", str(doc), "--decision", "off", "--no-cache", "--summary",
                ])

            err_both = io.StringIO()
            with redirect_stderr(err_both):
                rc_both = dada_verify.main([
                    "--root", str(root), "--input", str(doc), "--file", str(doc),
                ])

            misuse_outputs = []
            for bad_target in ("path/to/sample.md", "sample.md", "docs\\sample.md", "plain_doc"):
                err_t = io.StringIO()
                with redirect_stderr(err_t):
                    rc_t = dada_verify.main(["--root", str(root), "--target", bad_target])
                misuse_outputs.append((bad_target, rc_t, err_t.getvalue()))

            err_invalid = io.StringIO()
            with redirect_stderr(err_invalid):
                rc_invalid = dada_verify.main(["--root", str(root), "--target", "unknown_mode"])

        # Assert (検証): --input/--file 一致、排他指定は2、--target誤指定は案内文出力＋終了コード2
        self.assertEqual(rc_in, 0, msg=out_in.getvalue())
        self.assertEqual(rc_file, 0, msg=out_file.getvalue())
        self.assertIn("DADA-VERIFY: OK", out_in.getvalue())
        self.assertIn("DADA-VERIFY: OK", out_file.getvalue())
        self.assertEqual(rc_both, 2)
        for bad_target, rc_t, err_msg in misuse_outputs:
            self.assertEqual(rc_t, 2, msg=bad_target)
            self.assertIn("ファイル指定は --input を使用してください", err_msg, msg=bad_target)
        self.assertEqual(rc_invalid, 2)
        self.assertNotIn("ファイル指定は --input を使用してください", err_invalid.getvalue())

    def test_unit004_decision_and_decision_model_transparent_passthrough_and_cache(self) -> None:
        """UNIT-004 (REQ-001, REQ-002): --decision/--decision-model と slice_decision_cache の透過連携・モデル別キャッシュ分離を検証する。"""
        # Arrange (準備): 疑義スライスを含む文書と、送信payloadのmodelを記録するurllibモックを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "req.md"
            doc.write_text(
                "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n"
                "- 処理は条件に応じて実行される場合がある。\n",
                encoding="utf-8",
            )
            sent_models = []

            class _FakeResp:
                def __init__(self, payload_bytes: bytes) -> None:
                    req = json.loads(payload_bytes.decode("utf-8"))
                    sent_models.append(req.get("model"))
                    answers = {}
                    for q_key, q_spec in req.get("questions", {}).items():
                        q_type = q_spec.get("type", "noul")
                        if q_type == "noul":
                            answers[q_key] = {"type": "noul", "noul": 0.65, "confidence": 0.9}
                        elif q_type == "choice":
                            answers[q_key] = {
                                "type": "choice", "choice": "C4_1",
                                "probabilities": {"C4_1": 0.65, "other": 0.35}, "confidence": 0.85,
                            }
                        else:
                            answers[q_key] = {
                                "type": "score", "score": 1.8,
                                "probabilities": [0.2, 0.6, 0.2], "confidence": 0.88,
                            }
                    self._raw = json.dumps(
                        {"answers": answers, "usage": {"total_input_tokens": 50, "total_output_tokens": 0}},
                        ensure_ascii=False,
                    ).encode("utf-8")

                def read(self) -> bytes:
                    return self._raw

                def __enter__(self) -> "_FakeResp":
                    return self

                def __exit__(self, exc_type, exc, tb) -> bool:
                    return False

            env_clean = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            env_with_key = {**env_clean, "GEMINI_API_KEY": "AIzaUnit004TestKey0000000"}

            # Act (実行): (1) gemini-decision-1 初回 -> (2) 同設定再実行(HIT) -> (3) gemini-decision-2 切替(MISS) -> (4) --decision off -> (5) 不正モデル
            with mock.patch.dict(os.environ, env_with_key, clear=True):
                with mock.patch("urllib.request.urlopen", side_effect=lambda req, timeout=30.0: _FakeResp(req.data)) as mock_open:
                    out_m1 = io.StringIO()
                    with redirect_stdout(out_m1):
                        rc_m1 = dada_verify.main([
                            "--root", str(root), "--input", str(doc),
                            "--decision", "auto", "--decision-model", "gemini-decision-1", "--summary",
                        ])

                    out_m1_hit = io.StringIO()
                    with redirect_stdout(out_m1_hit):
                        rc_m1_hit = dada_verify.main([
                            "--root", str(root), "--input", str(doc),
                            "--decision", "auto", "--decision-model", "gemini-decision-1", "--summary",
                        ])

                    out_m2 = io.StringIO()
                    with redirect_stdout(out_m2):
                        rc_m2 = dada_verify.main([
                            "--root", str(root), "--input", str(doc),
                            "--decision", "auto", "--decision-model", "gemini-decision-2", "--summary",
                        ])

                    out_off = io.StringIO()
                    with redirect_stdout(out_off):
                        rc_off = dada_verify.main([
                            "--root", str(root), "--input", str(doc),
                            "--decision", "off", "--decision-model", "gemini-decision-1", "--summary",
                        ])

                    err_bad_model = io.StringIO()
                    with redirect_stderr(err_bad_model):
                        rc_bad_model = dada_verify.main([
                            "--root", str(root), "--input", str(doc), "--decision-model", "gemini-invalid",
                        ])

            cache_file = root / "docs" / "process" / ".verify_cache.json"
            cache_json = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.is_file() else {}

        # Assert (検証): モデル透過・API呼出回数・スライスキャッシュ共存・モデル別キャッシュ分離を確認
        self.assertIn(rc_m1, (0, 1))
        self.assertIn(rc_m1_hit, (0, 1))
        self.assertIn(rc_m2, (0, 1))
        self.assertIn(rc_off, (0, 1))
        self.assertEqual(rc_bad_model, 2)
        self.assertEqual(mock_open.call_count, 2)
        self.assertEqual(sent_models, ["gemini-decision-1", "gemini-decision-2"])
        self.assertIn("cache=MISS", out_m1.getvalue())
        self.assertIn("model=gemini-decision-1", out_m1.getvalue())
        self.assertIn("cache=HIT", out_m1_hit.getvalue())
        self.assertIn("model=gemini-decision-1", out_m1_hit.getvalue())
        self.assertIn("cache=MISS", out_m2.getvalue())
        self.assertIn("model=gemini-decision-2", out_m2.getvalue())
        self.assertIn("cache=MISS", out_off.getvalue())
        self.assertIn("decision1=off (local_rule_fallback)", out_off.getvalue())
        self.assertIn("entries", cache_json)
        self.assertIn("slice_decision_cache", cache_json)
        self.assertGreaterEqual(len(cache_json["slice_decision_cache"]), 1)


if __name__ == "__main__":
    unittest.main()
