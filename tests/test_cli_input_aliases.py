#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_cli_input_aliases.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    UNIT-002 (REQ-002 / TC-008 前半) に対応する単体テストスイート。
    tools/style_check.py（lint / snapshot / verify）および
    tools/office_io.py（import / export / patch / inspect）において、
    --input・--file・--target の3指定が完全同一の標準出力および終了コードを返すこと、
    ならびに未指定・重複指定・不在パスが終了コード 2 で拒否されることを
    直接 import 呼び出しにより検証する。
対応機能ID（トレーサビリティ）：
    UNIT-002 (REQ-002) / TC-008
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Callable, List, Tuple
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import office_io  # noqa: E402
import style_check  # noqa: E402


def _run_cli(main_fn: Callable[[List[str]], int], argv: List[str]) -> Tuple[int, str, str]:
    """
    関数名：_run_cli
    戻り値：Tuple[int, str, str]（終了コード, 標準出力, 標準エラー）
    引数：main_fn - 対象の main(argv) 関数, argv - CLI引数リスト
    関数の概要：標準出力・標準エラーを捕捉して main(argv) をインプロセス実行する補助関数。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-002) / TC-008
    """
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with redirect_stdout(out_buf), redirect_stderr(err_buf):
        rc = main_fn(argv)
    return rc, out_buf.getvalue(), err_buf.getvalue()


class TestCliInputAliasesUnit002(unittest.TestCase):
    """UNIT-002 (REQ-002) / TC-008: style_check.py / office_io.py の入力オプション統一検証。"""

    def test_tc008_style_check_all_subcommands_return_identical_output_for_aliases(self) -> None:
        """TC-008 (UNIT-002 / REQ-002): style_check 全3サブコマンドで --input/--file/--target が完全同一結果を返す。"""
        # Arrange (準備): 正常文書・AI-Slop含有文書・改変後文書および隔離スナップショット領域を用意する
        clean_md_text = "# テスト文書\n\n- REQ-001: 処理を 10 秒以内に完了する。\n"
        slop_md_text = "# テスト文書\n\nこれは静かに壊れていく仕様である。\n"
        altered_md_text = "# テスト文書\n\n- REQ-999: 処理を 20 秒以内に完了する。\n"
        flags = ("--input", "--file", "--target")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            clean_md = tmp / "clean.md"
            slop_md = tmp / "slop.md"
            snap_dir = tmp / "snapshots"
            clean_md.write_text(clean_md_text, encoding="utf-8")
            slop_md.write_text(slop_md_text, encoding="utf-8")

            # Act (実行): lint（正常・Mid指摘あり）、snapshot、verify（一致・不一致）を3フラグで実行する
            with mock.patch.object(style_check, "SNAPSHOT_DIR", snap_dir):
                lint_clean_results = [
                    _run_cli(style_check.main, ["lint", flag, str(clean_md), "--summary"])
                    for flag in flags
                ]
                lint_slop_results = [
                    _run_cli(style_check.main, ["lint", flag, str(slop_md)])
                    for flag in flags
                ]
                snap_results = [
                    _run_cli(style_check.main, ["snapshot", flag, str(clean_md), "--summary"])
                    for flag in flags
                ]
                verify_ok_results = [
                    _run_cli(style_check.main, ["verify", flag, str(clean_md), "--summary"])
                    for flag in flags
                ]
                clean_md.write_text(altered_md_text, encoding="utf-8")
                verify_ng_results = [
                    _run_cli(style_check.main, ["verify", flag, str(clean_md), "--summary"])
                    for flag in flags
                ]

        # Assert (検証): 全サブコマンドで3指定の終了コードと標準出力が完全一致すること
        for name, res_list, expected_rc in (
            ("lint_clean", lint_clean_results, 0),
            ("lint_slop", lint_slop_results, 1),
            ("snapshot", snap_results, 0),
            ("verify_ok", verify_ok_results, 0),
            ("verify_ng", verify_ng_results, 1),
        ):
            rcs = [r[0] for r in res_list]
            outs = [r[1] for r in res_list]
            self.assertEqual(rcs, [expected_rc, expected_rc, expected_rc], msg=f"{name} rc mismatch: {rcs}")
            self.assertEqual(outs[0], outs[1], msg=f"{name} --input vs --file stdout mismatch")
            self.assertEqual(outs[0], outs[2], msg=f"{name} --input vs --target stdout mismatch")
            self.assertTrue(outs[0].strip(), msg=f"{name} stdout is empty")

    def test_tc008_style_check_rejects_missing_duplicate_and_nonexistent_with_code_2(self) -> None:
        """TC-008 (UNIT-002 / REQ-002): style_check 全3サブコマンドで未指定・重複・不在パスが終了コード 2 になる。"""
        # Arrange (準備): 実在ファイルと不在ファイルのパス、および重複フラグの組み合わせを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            valid_md = tmp / "sample.md"
            missing_md = tmp / "missing.md"
            valid_md.write_text("# 検証\n\n本文。\n", encoding="utf-8")

            duplicate_pairs = (
                ["--input", str(valid_md), "--file", str(valid_md)],
                ["--file", str(valid_md), "--target", str(valid_md)],
                ["--input", str(valid_md), "--target", str(valid_md)],
            )
            missing_flags = ("--input", "--file", "--target")

            # Act & Assert (実行と検証): lint / snapshot / verify すべてで終了コード 2 を返すこと
            for subcmd in ("lint", "snapshot", "verify"):
                rc_omitted, _, _ = _run_cli(style_check.main, [subcmd])
                self.assertEqual(rc_omitted, 2, msg=f"{subcmd}: 未指定が終了コード2でない")

                for dup_args in duplicate_pairs:
                    rc_dup, _, _ = _run_cli(style_check.main, [subcmd] + dup_args)
                    self.assertEqual(rc_dup, 2, msg=f"{subcmd}: 重複指定 {dup_args} が終了コード2でない")

                for flag in missing_flags:
                    rc_nf, _, err_nf = _run_cli(style_check.main, [subcmd, flag, str(missing_md)])
                    self.assertEqual(rc_nf, 2, msg=f"{subcmd}: 不在パス ({flag}) が終了コード2でない")
                    self.assertIn("存在しません", err_nf)

    def test_tc008_office_io_input_subcommands_return_identical_output_for_aliases(self) -> None:
        """TC-008 (UNIT-002 / REQ-002): office_io 入力対象サブコマンドで --input/--file/--target が完全同一結果を返す。"""
        # Arrange (準備): 変換用・改訂用 Markdown と出力先ディレクトリを準備する
        base_md_text = "# 変換仕様\n\n## 第1章\n初期テキストです。\n"
        revised_md_text = "# 変換仕様\n\n## 第1章\n改訂後テキストです。\n"
        flags = ("--input", "--file", "--target")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_path = tmp / "doc.md"
            rev_md_path = tmp / "revised.md"
            md_path.write_text(base_md_text, encoding="utf-8")
            rev_md_path.write_text(revised_md_text, encoding="utf-8")

            export_results = []
            inspect_results = []
            import_results = []
            patch_results = []

            # Act (実行): export / inspect / import / patch を --input / --file / --target の3指定で実行する
            for flag in flags:
                # 同一パス比較のため出力名は固定パスを使い、各回上書きして標準出力を比較する
                fixed_docx = tmp / "common_out.docx"
                fixed_base_docx = tmp / "common_base.docx"
                fixed_imp_md = tmp / "common_imp.md"
                fixed_pat_docx = tmp / "common_patched.docx"

                export_results.append(
                    _run_cli(office_io.main, ["export", flag, str(md_path), "--output", str(fixed_docx), "--summary"])
                )
                fixed_base_docx.write_bytes(fixed_docx.read_bytes())
                inspect_results.append(
                    _run_cli(office_io.main, ["inspect", flag, str(fixed_docx), "--summary"])
                )
                import_results.append(
                    _run_cli(office_io.main, ["import", flag, str(fixed_docx), "--output", str(fixed_imp_md), "--summary"])
                )
                patch_results.append(
                    _run_cli(
                        office_io.main,
                        ["patch", "--base", str(fixed_base_docx), flag, str(rev_md_path), "--output", str(fixed_pat_docx), "--summary"],
                    )
                )

        # Assert (検証): export / inspect / import / patch 全てで3指定の終了コード=0 と標準出力が完全一致すること
        for name, res_list in (
            ("export", export_results),
            ("inspect", inspect_results),
            ("import", import_results),
            ("patch", patch_results),
        ):
            rcs = [r[0] for r in res_list]
            outs = [r[1] for r in res_list]
            self.assertEqual(rcs, [0, 0, 0], msg=f"office_io {name} rc mismatch: {rcs}, errs={[r[2] for r in res_list]}")
            self.assertEqual(outs[0], outs[1], msg=f"office_io {name} --input vs --file stdout mismatch")
            self.assertEqual(outs[0], outs[2], msg=f"office_io {name} --input vs --target stdout mismatch")
            self.assertTrue(outs[0].strip(), msg=f"office_io {name} stdout is empty")

    def test_tc008_office_io_rejects_missing_duplicate_and_nonexistent_with_code_2(self) -> None:
        """TC-008 (UNIT-002 / REQ-002): office_io 入力対象サブコマンドで未指定・重複・不在パスが終了コード 2 になる。"""
        # Arrange (準備): 実在 Markdown / DOCX と不在パス、およびサブコマンド別必須周辺引数を用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            valid_md = tmp / "valid.md"
            valid_docx = tmp / "valid.docx"
            out_file = tmp / "out.docx"
            out_md = tmp / "out.md"
            missing_md = tmp / "missing.md"
            missing_docx = tmp / "missing.docx"

            valid_md.write_text("# タイトル\n\n本文。\n", encoding="utf-8")
            office_io.export_md_to_docx(valid_md, valid_docx)

            subcommand_specs = [
                ("export", valid_md, missing_md, ["--output", str(out_file)]),
                ("import", valid_docx, missing_docx, ["--output", str(out_md)]),
                ("patch", valid_md, missing_md, ["--base", str(valid_docx), "--output", str(out_file)]),
                ("inspect", valid_docx, missing_docx, []),
            ]

            # Act & Assert (実行と検証): 未指定・重複指定・不在パスすべてで終了コード 2 を返すこと
            for subcmd, valid_in, missing_in, extra_args in subcommand_specs:
                rc_omitted, _, _ = _run_cli(office_io.main, [subcmd] + extra_args)
                self.assertEqual(rc_omitted, 2, msg=f"office_io {subcmd}: 未指定が終了コード2でない")

                for f1, f2 in (("--input", "--file"), ("--file", "--target"), ("--input", "--target")):
                    rc_dup, _, _ = _run_cli(
                        office_io.main, [subcmd, f1, str(valid_in), f2, str(valid_in)] + extra_args
                    )
                    self.assertEqual(rc_dup, 2, msg=f"office_io {subcmd}: 重複 ({f1},{f2}) が終了コード2でない")

                for flag in ("--input", "--file", "--target"):
                    rc_nf, _, err_nf = _run_cli(
                        office_io.main, [subcmd, flag, str(missing_in)] + extra_args
                    )
                    self.assertEqual(rc_nf, 2, msg=f"office_io {subcmd}: 不在パス ({flag}) が終了コード2でない")
                    self.assertIn("存在しません", err_nf)


if __name__ == "__main__":
    unittest.main()
