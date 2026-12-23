#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_package_release.py
バージョン番号：1.1.0
作成日：2026-12-06
更新日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.3 / v7.3.0 改訂における UNIT-001 / UNIT-003 / UNIT-008 (tools/package_release.py) の
    汎用配布 ZIP 生成機能（既定除外確定集合、README_DIST/LICENSE_DIST リネーム格納、
    自己巻き込み防止、ドライラン・追加同梱/除外、異常系終了コード 1/2・原子的置換、
    500 ファイル 5 秒以内性能、BOM/cp932/UTF-8 互換、および固定名ZIP同時出力・
    直下マニュアルPDF必須検証・未署名スクリプト阻止・release_audit 連携）を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-001, UNIT-003, UNIT-008 (REQ-001, REQ-002, REQ-003, REQ-006) / TC-001, TC-002, TC-003, TC-008, TC-009, TC-010, TC-014, TC-022, TC-023
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import package_release  # noqa: E402


def _create_mock_project(root: Path) -> None:
    """疑似案件リポジトリ（DADA資産＋案件独自資産＋配布用2文書）を構築する。"""
    # 案件独自成果物
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (root / ".agents" / "skills" / "landvalue-calc").mkdir(parents=True, exist_ok=True)
    (root / ".agents" / "skills" / "landvalue-calc" / "SKILL.md").write_text("# LandValue\n", encoding="utf-8")
    (root / "tools").mkdir(parents=True, exist_ok=True)
    (root / "tools" / "custom_helper.py").write_text("# custom\n", encoding="utf-8")
    (root / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "artifacts" / "manual.pdf").write_bytes(b"%PDF-1.4\n")
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "test_custom.py").write_text("import unittest\n", encoding="utf-8")

    # 配布用2文書
    (root / "docs" / "dist").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "dist" / "README_DIST.md").write_text(
        "# 配布用マニュアル\n利用者向け説明。\n", encoding="utf-8", newline="\n"
    )
    (root / "docs" / "dist" / "LICENSE_DIST.txt").write_text(
        "MIT License (End User)\n", encoding="utf-8", newline="\n"
    )

    # 開発用ルート文書
    (root / "README.md").write_text("# 開発者向けリポジトリREADME\n", encoding="utf-8")
    (root / "LICENSE").write_text("Dev License\n", encoding="utf-8")

    # 既定除外対象の DADA 開発用資産
    (root / ".agents" / "AGENTS.md").write_text("# Constitution\n", encoding="utf-8")
    (root / ".agents" / "skills" / "dada-process").mkdir(parents=True, exist_ok=True)
    (root / ".agents" / "skills" / "dada-process" / "SKILL.md").write_text("# DADA\n", encoding="utf-8")
    (root / ".agents" / "skills" / "office-document").mkdir(parents=True, exist_ok=True)
    (root / ".agents" / "skills" / "office-document" / "SKILL.md").write_text("# Office\n", encoding="utf-8")
    (root / "tools" / "dada_verify.py").write_text("# verify\n", encoding="utf-8")
    (root / "tools" / "office_io.py").write_text("# office_io\n", encoding="utf-8")
    (root / "tools" / "package_release.py").write_text("# self\n", encoding="utf-8")
    (root / "docs" / "guidelines").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "guidelines" / "revision_guide.md").write_text("# guide\n", encoding="utf-8")
    (root / "docs" / "templates").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "templates" / "sample.md").write_text("# tpl\n", encoding="utf-8")
    (root / "docs" / "examples").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "examples" / "ex.md").write_text("# ex\n", encoding="utf-8")
    (root / "docs" / "process").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "process" / "impl_progress.md").write_text("# prog\n", encoding="utf-8")
    (root / "tests_template").mkdir(parents=True, exist_ok=True)
    (root / "tests_template" / "test_tpl.py").write_text("# tpl test\n", encoding="utf-8")
    (root / "scratch").mkdir(parents=True, exist_ok=True)
    (root / "scratch" / "memo.txt").write_text("memo\n", encoding="utf-8")
    (root / ".env.local").write_text("GEMINI_API_KEY=SECRET\n", encoding="utf-8")
    (root / ".env").write_text("SECRET=1\n", encoding="utf-8")
    (root / ".git").mkdir(parents=True, exist_ok=True)
    (root / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    (root / "src" / "__pycache__").mkdir(parents=True, exist_ok=True)
    (root / "src" / "__pycache__" / "main.cpython-315.pyc").write_bytes(b"\x00\x01")
    (root / "src" / "temp.pyc").write_bytes(b"\x00")
    (root / "src" / ".DS_Store").write_bytes(b"\x00")


class TestPackageReleaseUnit003(unittest.TestCase):
    """UNIT-003 (REQ-003): tools/package_release.py 汎用配布 ZIP 生成 CLI テスト。"""

    def test_tc008_build_clean_zip_self_exclusion_and_performance(self) -> None:
        """TC-008 (UNIT-003 / REQ-003): クリーンZIP生成・リネーム配置・自己巻き込み防止・500ファイル5秒以内を検証する。"""
        # Arrange (準備): 疑似案件リポジトリに500個の成果物ファイルを追加し、ルート内へ出力ZIPを指定する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "landvalue_proj"
            root.mkdir()
            _create_mock_project(root)
            bulk_dir = root / "data"
            bulk_dir.mkdir()
            for idx in range(500):
                (bulk_dir / f"item_{idx:03d}.txt").write_text(f"data-{idx}\n", encoding="utf-8")
            out_zip = root / "dist" / "release.zip"

            # Act (実行): package_release.main を通常実行し経過時間を計測する
            out_buf = io.StringIO()
            t0 = time.perf_counter()
            with redirect_stdout(out_buf):
                rc = package_release.main(["--root", str(root), "--output", str(out_zip)])
            elapsed = time.perf_counter() - t0

            # Assert (検証): 終了コード0、5秒以内、1行要約、ZIP直下リネーム同梱、除外対象0件、自己巻き込みなし
            self.assertEqual(rc, 0)
            self.assertLess(elapsed, 5.0)
            self.assertIn("PACKAGE-RELEASE: OK | mode=build |", out_buf.getvalue())
            self.assertTrue(out_zip.is_file())

            with zipfile.ZipFile(str(out_zip), "r") as zf:
                names = set(zf.namelist())
                self.assertIn("README.md", names)
                self.assertIn("LICENSE", names)
                self.assertEqual(zf.read("README.md").decode("utf-8"), "# 配布用マニュアル\n利用者向け説明。\n")
                self.assertEqual(zf.read("LICENSE").decode("utf-8"), "MIT License (End User)\n")
                self.assertIn("src/main.py", names)
                self.assertIn(".agents/skills/landvalue-calc/SKILL.md", names)
                self.assertIn("tools/custom_helper.py", names)
                self.assertIn("docs/artifacts/manual.pdf", names)
                self.assertIn("tests/test_custom.py", names)
                self.assertNotIn("dist/release.zip", names)

                forbidden_entries = (
                    ".agents/AGENTS.md",
                    ".agents/skills/dada-process/SKILL.md",
                    ".agents/skills/office-document/SKILL.md",
                    "tools/dada_verify.py",
                    "tools/office_io.py",
                    "tools/package_release.py",
                    "docs/guidelines/revision_guide.md",
                    "docs/templates/sample.md",
                    "docs/examples/ex.md",
                    "docs/process/impl_progress.md",
                    "docs/dist/README_DIST.md",
                    "docs/dist/LICENSE_DIST.txt",
                    "tests_template/test_tpl.py",
                    "scratch/memo.txt",
                    ".env.local",
                    ".env",
                    ".git/config",
                    "src/__pycache__/main.cpython-315.pyc",
                    "src/temp.pyc",
                    "src/.DS_Store",
                )
                for bad in forbidden_entries:
                    self.assertNotIn(bad, names, msg=f"除外対象が混入しました: {bad}")

    def test_tc009_dry_run_summary_include_and_exclude_options(self) -> None:
        """TC-009 (UNIT-003 / REQ-003): --dry-run、--summary、--include、--exclude の動作を検証する。"""
        # Arrange (準備): 疑似案件リポジトリを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            root.mkdir()
            _create_mock_project(root)
            (root / "src" / "local_debug.log").write_text("debug\n", encoding="utf-8")
            dry_zip = Path(tmpdir) / "dry.zip"
            real_zip = Path(tmpdir) / "custom.zip"

            # Act (実行): --dry-run（詳細あり）と --dry-run --summary、および --include/--exclude 付きビルドを実行
            dry_out = io.StringIO()
            with redirect_stdout(dry_out):
                rc_dry = package_release.main(["--root", str(root), "--output", str(dry_zip), "--dry-run"])

            sum_out = io.StringIO()
            with redirect_stdout(sum_out):
                rc_sum = package_release.main(["--root", str(root), "--output", str(dry_zip), "--dry-run", "--summary"])

            build_out = io.StringIO()
            with redirect_stdout(build_out):
                rc_build = package_release.main([
                    "--root", str(root),
                    "--output", str(real_zip),
                    "--include", "tools/office_io.py",
                    "--include", ".agents/skills/office-document",
                    "--exclude", "*.log",
                ])

            # Assert (検証): ドライランでZIP未生成・出力差異確認、ビルドで指定どおりエントリが増減すること
            self.assertEqual(rc_dry, 0)
            self.assertFalse(dry_zip.exists())
            self.assertIn("INCLUDE: src/main.py", dry_out.getvalue())
            self.assertIn("PACKAGE-RELEASE: OK | mode=dry-run |", dry_out.getvalue())

            self.assertEqual(rc_sum, 0)
            self.assertNotIn("INCLUDE:", sum_out.getvalue())
            self.assertIn("PACKAGE-RELEASE: OK | mode=dry-run |", sum_out.getvalue())

            self.assertEqual(rc_build, 0)
            with zipfile.ZipFile(str(real_zip), "r") as zf:
                names = set(zf.namelist())
                self.assertIn("tools/office_io.py", names)
                self.assertIn(".agents/skills/office-document/SKILL.md", names)
                self.assertNotIn("src/local_debug.log", names)

    def test_tc010_abnormal_validation_and_io_errors_leave_no_artifacts(self) -> None:
        """TC-010 (UNIT-003 / REQ-003): 異常系（欠損/0件/機密/パストラバーサル/外リンク/不在ルート/引数不正/書込失敗）を検証する。"""
        # Arrange (準備): 各種異常系シナリオ用のディレクトリを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            outside = base / "outside_secret.txt"
            outside.write_text("TOP SECRET\n", encoding="utf-8")

            # ケース1: README_DIST.md 欠損 -> 終了コード 1
            r_no_readme = base / "no_readme"
            r_no_readme.mkdir()
            _create_mock_project(r_no_readme)
            (r_no_readme / "docs" / "dist" / "README_DIST.md").unlink()
            zip_1 = base / "out1.zip"

            # ケース2: LICENSE_DIST.txt 欠損 -> 終了コード 1
            r_no_lic = base / "no_lic"
            r_no_lic.mkdir()
            _create_mock_project(r_no_lic)
            (r_no_lic / "docs" / "dist" / "LICENSE_DIST.txt").unlink()

            # ケース3: 成果物 0 件（dist 2文書のみ存在するプロジェクト） -> 終了コード 1
            r_empty = base / "empty_proj"
            (r_empty / "docs" / "dist").mkdir(parents=True)
            (r_empty / "docs" / "dist" / "README_DIST.md").write_text("# R\n", encoding="utf-8")
            (r_empty / "docs" / "dist" / "LICENSE_DIST.txt").write_text("L\n", encoding="utf-8")

            # ケース4: 正常プロジェクトに対する .env / .env.local / .git / .. / ルート外symlink / 書込失敗
            r_ok = base / "ok_proj"
            r_ok.mkdir()
            _create_mock_project(r_ok)

            # Act / Assert (実行・検証): 終了コード 1 系の全ケースでZIP未生成・標準エラー出力を確認
            for label, argv in (
                ("no_readme", ["--root", str(r_no_readme), "--output", str(zip_1)]),
                ("no_lic", ["--root", str(r_no_lic), "--output", str(zip_1)]),
                ("empty_proj", ["--root", str(r_empty), "--output", str(zip_1)]),
                ("inc_env", ["--root", str(r_ok), "--output", str(zip_1), "--include", ".env"]),
                ("inc_env_local", ["--root", str(r_ok), "--output", str(zip_1), "--include", ".env.local"]),
                ("inc_git", ["--root", str(r_ok), "--output", str(zip_1), "--include", ".git"]),
                ("traversal", ["--root", str(r_ok), "--output", str(zip_1), "--include", "../outside_secret.txt"]),
            ):
                err = io.StringIO()
                with redirect_stderr(err), redirect_stdout(io.StringIO()):
                    rc = package_release.main(argv)
                self.assertEqual(rc, 1, msg=f"{label}: err={err.getvalue()}")
                self.assertTrue(err.getvalue().strip(), msg=f"{label}: stderr empty")
                self.assertFalse(zip_1.exists(), msg=f"{label}: zip created")

            # ルート外シンボリックリンク検査（OS権限に依存せず _is_within 境界経由で必ず実行・検証する）
            with mock.patch.object(package_release, "_is_within", return_value=False):
                err_sym = io.StringIO()
                with redirect_stderr(err_sym), redirect_stdout(io.StringIO()):
                    rc_sym = package_release.main(["--root", str(r_ok), "--output", str(zip_1), "--include", "src/main.py"])
                self.assertEqual(rc_sym, 1)
                self.assertIn("シンボリックリンク", err_sym.getvalue())
                self.assertFalse(zip_1.exists())

            # Act / Assert (実行・検証): 不在ルート / 不正CLI引数 / 書込失敗 -> 終了コード 2・一時ファイル非残存
            err_missing = io.StringIO()
            with redirect_stderr(err_missing), redirect_stdout(io.StringIO()):
                rc_missing = package_release.main(["--root", str(base / "no_such_root"), "--output", str(zip_1)])
            self.assertEqual(rc_missing, 2)
            self.assertTrue(err_missing.getvalue().strip())

            err_arg = io.StringIO()
            with redirect_stderr(err_arg), redirect_stdout(io.StringIO()):
                rc_arg = package_release.main(["--unknown-flag"])
            self.assertEqual(rc_arg, 2)

            # 書込失敗シミュレーション（ZIP書込中の OSError 後も出力先と .tmp_release_* が残らない）
            fail_dir = base / "fail_out"
            fail_dir.mkdir()
            fail_zip = fail_dir / "broken.zip"
            with mock.patch("zipfile.ZipFile.write", side_effect=OSError("disk full")):
                err_io = io.StringIO()
                with redirect_stderr(err_io), redirect_stdout(io.StringIO()):
                    rc_io = package_release.main(["--root", str(r_ok), "--output", str(fail_zip)])
            self.assertEqual(rc_io, 2)
            self.assertIn("disk full", err_io.getvalue())
            self.assertFalse(fail_zip.exists())
            self.assertEqual(list(fail_dir.glob(f"{package_release.TEMP_ZIP_PREFIX}*")), [])

    def test_tc014_bom_utf8_dist_docs_and_cp932_utf8_console_safety(self) -> None:
        """TC-014 (UNIT-003 / REQ-003): BOM 付き配布文書読込および cp932/UTF-8 安全出力互換を検証する。"""
        # Arrange (準備): UTF-8 BOM 付きの配布文書と cp932 / utf-8 ラップ出力ストリームを準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "bom_proj"
            root.mkdir()
            _create_mock_project(root)
            (root / "docs" / "dist" / "README_DIST.md").write_bytes(
                "\ufeff# 配布タイトル\n絵文字テスト: 🚀\n".encode("utf-8")
            )
            (root / "docs" / "dist" / "LICENSE_DIST.txt").write_bytes(
                "\ufeffMIT License\n".encode("utf-8")
            )
            out_zip = Path(tmpdir) / "bom_out.zip"

            cp932_raw = io.BytesIO()
            cp932_stream = io.TextIOWrapper(cp932_raw, encoding="cp932", write_through=True)
            utf8_raw = io.BytesIO()
            utf8_stream = io.TextIOWrapper(utf8_raw, encoding="utf-8", write_through=True)

            # Act (実行): cp932 出力環境と UTF-8 出力環境でそれぞれ CLI を実行する
            with mock.patch("sys.stdout", cp932_stream):
                rc_cp932 = package_release.main(["--root", str(root), "--output", str(out_zip), "--dry-run"])
            package_release._safe_print("配布完了テスト: 日本語 🚀", cp932_stream)

            with mock.patch("sys.stdout", utf8_stream):
                rc_utf8 = package_release.main(["--root", str(root), "--output", str(out_zip)])

            # Assert (検証): 両環境で終了コード0、cp932でも例外なし、UTF-8パイプでは文字化けなし
            self.assertEqual(rc_cp932, 0)
            self.assertEqual(rc_utf8, 0)
            cp932_decoded = cp932_raw.getvalue().decode("cp932")
            self.assertIn("PACKAGE-RELEASE: OK", cp932_decoded)
            self.assertIn("配布完了テスト", cp932_decoded)

            utf8_decoded = utf8_raw.getvalue().decode("utf-8")
            self.assertIn("PACKAGE-RELEASE: OK | mode=build |", utf8_decoded)
            with zipfile.ZipFile(str(out_zip), "r") as zf:
                self.assertIn("# 配布タイトル", zf.read("README.md").decode("utf-8-sig"))

    def test_tc001_worktree_git_file_excluded_and_forbidden(self) -> None:
        """TC-001 (UNIT-001 / REQ-001): Worktree .git ファイル（ルート/サブフォルダ）除外と強制拒否を検証する。"""
        # Arrange (準備): .git ディレクトリを消してルートおよび submod 配下に .git ポインタファイルを配置する
        import shutil
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "wt_proj"
            root.mkdir()
            _create_mock_project(root)
            shutil.rmtree(root / ".git")
            (root / ".git").write_text("gitdir: C:/main/.git/worktrees/wt_proj\n", encoding="utf-8")
            (root / "submod").mkdir()
            (root / "submod" / "lib.py").write_text("x = 1\n", encoding="utf-8")
            (root / "submod" / ".git").write_text("gitdir: ../../.git/modules/submod\n", encoding="utf-8")
            out_zip = Path(tmpdir) / "wt.zip"

            # Act (実行): --dry-run および通常ビルド、ならびに禁止指定 4 ケースを実行する
            dry_out = io.StringIO()
            with redirect_stdout(dry_out):
                rc_dry = package_release.main(["--root", str(root), "--output", str(out_zip), "--dry-run"])
            build_out = io.StringIO()
            with redirect_stdout(build_out):
                rc_build = package_release.main(["--root", str(root), "--output", str(out_zip)])

            bad_results = []
            bad_zip = Path(tmpdir) / "bad.zip"
            for argv in (
                ["--root", str(root), "--output", str(bad_zip), "--include", ".git"],
                ["--root", str(root), "--output", str(bad_zip), "--include", "submod/.git"],
                ["--root", str(root), "--output", str(bad_zip), "--map", ".git:git_copy.txt"],
                ["--root", str(root), "--output", str(bad_zip), "--map", "submod/.git:sub_git.txt"],
            ):
                err = io.StringIO()
                with redirect_stderr(err), redirect_stdout(io.StringIO()):
                    rc_bad = package_release.main(argv)
                bad_results.append((rc_bad, err.getvalue()))

            # Assert (検証): 通常時は .git が完全除外され、明示指定時はすべて終了コード 1 で拒否されること
            self.assertEqual(rc_dry, 0)
            self.assertNotIn("INCLUDE: .git", dry_out.getvalue())
            self.assertNotIn("submod/.git", dry_out.getvalue())
            self.assertEqual(rc_build, 0)
            with zipfile.ZipFile(str(out_zip), "r") as zf:
                names = set(zf.namelist())
                self.assertIn("submod/lib.py", names)
                self.assertNotIn(".git", names)
                self.assertNotIn("submod/.git", names)
            for rc_bad, err_txt in bad_results:
                self.assertEqual(rc_bad, 1, msg=err_txt)
                self.assertTrue(err_txt.strip())
            self.assertFalse(bad_zip.exists())

    def test_tc002_map_rename_and_collision_validation(self) -> None:
        """TC-002 (UNIT-001 / REQ-002): --map 複数リネーム配置と書式不正/衝突/トラバーサル拒否を検証する。"""
        # Arrange (準備): 配布用マルチクライアント入口文書を持つ模擬プロジェクトを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "map_proj"
            root.mkdir()
            _create_mock_project(root)
            (root / "docs" / "dist" / "AGENTS_DIST.md").write_text("# Agents\n", encoding="utf-8")
            (root / "docs" / "dist" / "cursor_rules.mdc").write_text("---\nalwaysApply: true\n---\n", encoding="utf-8")
            ok_zip = Path(tmpdir) / "mapped.zip"
            bad_zip = Path(tmpdir) / "bad_map.zip"

            # Act (実行): 正常複数 --map 実行と、異常系 9 ケースを実行する
            out_ok = io.StringIO()
            with redirect_stdout(out_ok):
                rc_ok = package_release.main([
                    "--root", str(root),
                    "--output", str(ok_zip),
                    "--map", "docs/dist/AGENTS_DIST.md:AGENTS.md",
                    "--map", "docs/dist/cursor_rules.mdc:.cursor/rules/app.mdc",
                ])

            bad_cases = [
                (["--map", "invalid_no_colon"], "no_colon"),
                (["--map", ":AGENTS.md"], "empty_src"),
                (["--map", "docs/dist/AGENTS_DIST.md:"], "empty_dst"),
                (["--map", "../secret.txt:AGENTS.md"], "src_traversal"),
                (["--map", "docs/dist/AGENTS_DIST.md:../AGENTS.md"], "dst_traversal"),
                (["--map", "docs/dist/AGENTS_DIST.md:README.md"], "readme_collision"),
                (["--map", "docs/dist/AGENTS_DIST.md:AGENTS.md", "--map", "docs/dist/cursor_rules.mdc:AGENTS.md"], "dup_dst"),
                (["--map", "docs/dist/AGENTS_DIST.md:src/main.py"], "existing_collision"),
                (["--map", "docs/dist/missing.md:AGENTS.md"], "missing_src"),
            ]
            bad_outcomes = []
            for extra_args, label in bad_cases:
                err = io.StringIO()
                with redirect_stderr(err), redirect_stdout(io.StringIO()):
                    rc_b = package_release.main(["--root", str(root), "--output", str(bad_zip), *extra_args])
                bad_outcomes.append((label, rc_b, err.getvalue()))

            # Assert (検証): 正常時は配置先パスのみ格納・元パス非混入、異常時はすべて終了コード 1・ZIP 未生成
            self.assertEqual(rc_ok, 0)
            with zipfile.ZipFile(str(ok_zip), "r") as zf:
                names = set(zf.namelist())
                self.assertIn("AGENTS.md", names)
                self.assertIn(".cursor/rules/app.mdc", names)
                self.assertNotIn("docs/dist/AGENTS_DIST.md", names)
                self.assertNotIn("docs/dist/cursor_rules.mdc", names)
            for label, rc_b, err_txt in bad_outcomes:
                self.assertEqual(rc_b, 1, msg=f"{label}: err={err_txt}")
                self.assertTrue(err_txt.strip(), msg=label)
            self.assertFalse(bad_zip.exists())

    def test_tc003_config_autoload_override_no_config_and_end_user_preset(self) -> None:
        """TC-003 (UNIT-001 / REQ-002): release_config.json 自動読込・--no-config・--preset end-user を検証する。"""
        # Arrange (準備): docs/dist/release_config.json、.gitignore、.env.example 等を持つ模擬案件を用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "cfg_proj"
            root.mkdir()
            _create_mock_project(root)
            (root / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
            (root / ".env.example").write_text("GEMINI_API_KEY=\n", encoding="utf-8")
            (root / "docs" / "dist" / "AGENTS_DIST.md").write_text("# Agents\n", encoding="utf-8")
            cfg_path = root / "docs" / "dist" / "release_config.json"
            cfg_path.write_text(
                json.dumps({
                    "preset": "end-user",
                    "output": "dist/from_config.zip",
                    "include": ["docs/artifacts/manual.pdf"],
                    "map": {"docs/dist/AGENTS_DIST.md": "AGENTS.md"},
                }, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            broken_cfg = Path(tmpdir) / "broken.json"
            broken_cfg.write_text("{bad json", encoding="utf-8")
            unknown_cfg = Path(tmpdir) / "unknown_key.json"
            unknown_cfg.write_text(json.dumps({"unknown_field": 1}), encoding="utf-8")

            # Act (実行): (1) 自動読込 (2) CLI上書き (3) --no-config (4) 破損/不在/未知キー設定
            with redirect_stdout(io.StringIO()):
                rc_auto = package_release.main(["--root", str(root)])
            override_zip = Path(tmpdir) / "override.zip"
            with redirect_stdout(io.StringIO()):
                rc_ovr = package_release.main(["--root", str(root), "--output", str(override_zip), "--preset", "standard"])
            nocfg_zip = Path(tmpdir) / "nocfg.zip"
            with redirect_stdout(io.StringIO()):
                rc_nocfg = package_release.main(["--root", str(root), "--output", str(nocfg_zip), "--no-config"])

            err_codes = []
            for c_arg in (str(Path(tmpdir) / "missing.json"), str(broken_cfg), str(unknown_cfg)):
                with redirect_stderr(io.StringIO()):
                    err_codes.append(package_release.main(["--root", str(root), "--config", c_arg]))

            # Assert (検証): 自動読込+end-user除外+include復帰、上書き、--no-config無効化、設定エラー終了コード2を確認
            self.assertEqual(rc_auto, 0)
            auto_zip = root / "dist" / "from_config.zip"
            self.assertTrue(auto_zip.is_file())
            with zipfile.ZipFile(str(auto_zip), "r") as zf:
                names = set(zf.namelist())
                self.assertIn("AGENTS.md", names)
                self.assertIn("docs/artifacts/manual.pdf", names)
                self.assertNotIn(".gitignore", names)
                self.assertNotIn(".env.example", names)
                self.assertNotIn("tests/test_custom.py", names)

            self.assertEqual(rc_ovr, 0)
            with zipfile.ZipFile(str(override_zip), "r") as zf:
                names_ovr = set(zf.namelist())
                self.assertIn("tests/test_custom.py", names_ovr)
                self.assertIn(".gitignore", names_ovr)

            self.assertEqual(rc_nocfg, 0)
            with zipfile.ZipFile(str(nocfg_zip), "r") as zf:
                names_nc = set(zf.namelist())
                self.assertNotIn("AGENTS.md", names_nc)
                self.assertIn("tests/test_custom.py", names_nc)

            self.assertEqual(err_codes, [2, 2, 2])


class TestPackageReleaseUnit008(unittest.TestCase):
    """UNIT-008 (REQ-006): 固定名ZIP同時出力・直下PDF検証・未署名スクリプト阻止・audit連携テスト。"""

    @staticmethod
    def _sha256(path: Path) -> str:
        """テスト検証用にファイルの SHA-256 hex digest を計算する。"""
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def _create_clean_audit_project(root: Path) -> None:
        """release_audit の違反対象（.env / __pycache__ / .pyc 等）を含まないクリーンな模擬案件を構築する。"""
        (root / "src").mkdir(parents=True, exist_ok=True)
        (root / "src" / "main.py").write_text("print('clean')\n", encoding="utf-8")
        (root / "docs" / "dist").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "dist" / "README_DIST.md").write_text("# Dist README\n", encoding="utf-8")
        (root / "docs" / "dist" / "LICENSE_DIST.txt").write_text("MIT License\n", encoding="utf-8")
        (root / "manual.pdf").write_bytes(b"%PDF-1.4\n%clean manual\n")

    def test_tc022_new_config_keys_cli_override_fixed_output_manual_pdf_and_tool_exclusions(self) -> None:
        """TC-022 (UNIT-008 / REQ-006): 新規3キー設定読込・CLI優先・固定名ZIP同一SHA-256・直下PDF検証・新規3ツール除外を検証する。"""
        # Arrange (準備): 新規ツール3本・直下PDF・新規3キー設定JSONを持つ模擬リポジトリと不正型JSONを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            root = base / "proj_tc022"
            root.mkdir()
            _create_mock_project(root)
            for new_tool in ("eval_harness.py", "release_audit.py", "setup_adapter.py"):
                (root / "tools" / new_tool).write_text(f"# {new_tool}\n", encoding="utf-8")
            (root / "USER_MANUAL.pdf").write_bytes(b"%PDF-1.4\n%manual\n")

            cfg_path = root / "docs" / "dist" / "release_config.json"
            cfg_path.write_text(
                json.dumps(
                    {
                        "output": "dist/v1.0.0_release.zip",
                        "fixed_output": "dist/cfg_latest.zip",
                        "require_manual": True,
                        "forbid_unsigned_scripts": False,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            # 不正型設定JSON 4パターン（fixed_output不正型/空文字、require_manual不正型、forbid_unsigned_scripts不正型）
            bad_cfg_paths = []
            for idx, payload in enumerate(
                [
                    {"fixed_output": 123},
                    {"fixed_output": "   "},
                    {"require_manual": "true"},
                    {"forbid_unsigned_scripts": 1},
                ]
            ):
                p = base / f"bad_cfg_{idx}.json"
                p.write_text(json.dumps(payload), encoding="utf-8")
                bad_cfg_paths.append(p)

            # 直下PDF不在プロジェクト（docs/artifacts/manual.pdf のみ存在）
            root_no_pdf = base / "proj_no_pdf"
            root_no_pdf.mkdir()
            _create_mock_project(root_no_pdf)
            no_pdf_out = base / "no_pdf_v1.zip"
            no_pdf_fixed = base / "no_pdf_latest.zip"

            cli_fixed = base / "cli_override_latest.zip"
            dry_out_zip = base / "dry_v1.zip"
            dry_fixed_zip = base / "dry_latest.zip"

            # Act (実行): (1) 設定JSON自動読込ビルドの実行・検証
            out_cfg = io.StringIO()
            with redirect_stdout(out_cfg):
                rc_cfg = package_release.main(["--root", str(root)])

            # Assert (検証): 同一SHA-256・サマリ必須項目・新規3ツール除外を確認
            self.assertEqual(rc_cfg, 0)
            ver_zip = root / "dist" / "v1.0.0_release.zip"
            cfg_fixed_zip = root / "dist" / "cfg_latest.zip"
            self.assertTrue(ver_zip.is_file())
            self.assertTrue(cfg_fixed_zip.is_file())
            expected_sha = self._sha256(ver_zip)
            self.assertEqual(self._sha256(cfg_fixed_zip), expected_sha)
            self.assertIn(f"sha256={expected_sha}", out_cfg.getvalue())
            self.assertIn(f"fixed_output={cfg_fixed_zip.as_posix()}", out_cfg.getvalue())

            with zipfile.ZipFile(str(ver_zip), "r") as zf:
                names = set(zf.namelist())
                self.assertIn("USER_MANUAL.pdf", names)
                self.assertNotIn("tools/eval_harness.py", names)
                self.assertNotIn("tools/release_audit.py", names)
                self.assertNotIn("tools/setup_adapter.py", names)
                self.assertIn("tools/custom_helper.py", names)

            # Act (実行): (2) CLI --fixed-output 優先上書き (3) --dry-run (4) PDF不在拒否 (5) 不正型設定JSON
            cfg_fixed_zip.unlink()
            out_cli = io.StringIO()
            with redirect_stdout(out_cli):
                rc_cli = package_release.main([
                    "--root", str(root),
                    "--fixed-output", str(cli_fixed),
                    "--require-manual",
                ])

            out_dry = io.StringIO()
            with redirect_stdout(out_dry):
                rc_dry = package_release.main([
                    "--root", str(root),
                    "--output", str(dry_out_zip),
                    "--fixed-output", str(dry_fixed_zip),
                    "--dry-run",
                ])

            err_no_pdf = io.StringIO()
            with redirect_stderr(err_no_pdf), redirect_stdout(io.StringIO()):
                rc_no_pdf = package_release.main([
                    "--root", str(root_no_pdf),
                    "--output", str(no_pdf_out),
                    "--fixed-output", str(no_pdf_fixed),
                    "--require-manual",
                ])

            bad_cfg_codes = []
            for p in bad_cfg_paths:
                with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                    bad_cfg_codes.append(
                        package_release.main(["--root", str(root), "--config", str(p)])
                    )

            # Assert (検証): CLI優先上書き・dry-run未生成・PDF不在1・不正型2を確認
            self.assertEqual(rc_cli, 0)
            self.assertTrue(cli_fixed.is_file())
            self.assertFalse(cfg_fixed_zip.exists())
            self.assertEqual(self._sha256(cli_fixed), self._sha256(ver_zip))
            self.assertIn(f"fixed_output={cli_fixed.as_posix()}", out_cli.getvalue())

            # --dry-run 時は固定名ZIPも生成されないこと
            self.assertEqual(rc_dry, 0)
            self.assertFalse(dry_out_zip.exists())
            self.assertFalse(dry_fixed_zip.exists())
            self.assertIn(f"fixed_output={dry_fixed_zip.as_posix()}", out_dry.getvalue())

            # --require-manual で直下 PDF 不在時は終了コード 1 かつ ZIP 未生成
            self.assertEqual(rc_no_pdf, 1)
            self.assertTrue(err_no_pdf.getvalue().strip())
            self.assertFalse(no_pdf_out.exists())
            self.assertFalse(no_pdf_fixed.exists())

            # 不正型JSONはすべて終了コード 2
            self.assertEqual(bad_cfg_codes, [2, 2, 2, 2])

    def test_tc023_forbid_unsigned_scripts_and_audit_stop_on_violation(self) -> None:
        """TC-023 (UNIT-008 / REQ-006): --forbid-unsigned-scripts (.bat/.ps1/.exe) 阻止と --audit 違反時 ZIP 出力抑止を検証する。"""
        # Arrange (準備): 未署名スクリプト3種ケース用ルートおよび --audit 正常/違反用クリーンルートを構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)

            # (1) .bat / .ps1 / .exe の3パターン準備
            script_results = []
            for ext, fname in ((".bat", "install.bat"), (".ps1", "setup.ps1"), (".exe", "launcher.exe")):
                r_scr = base / f"proj_{ext[1:]}"
                r_scr.mkdir()
                _create_mock_project(r_scr)
                (r_scr / "scripts").mkdir()
                (r_scr / "scripts" / fname).write_bytes(b"echo test\n")
                out_z = base / f"out_{ext[1:]}.zip"
                fix_z = base / f"fix_{ext[1:]}.zip"

                # Act (実行): --forbid-unsigned-scripts あり（拒否）と なし（警告のみ）を実行
                err_forbid = io.StringIO()
                with redirect_stderr(err_forbid), redirect_stdout(io.StringIO()):
                    rc_forbid = package_release.main([
                        "--root", str(r_scr),
                        "--output", str(out_z),
                        "--fixed-output", str(fix_z),
                        "--forbid-unsigned-scripts",
                    ])
                forbid_out_exists = out_z.exists()
                forbid_fix_exists = fix_z.exists()

                err_warn = io.StringIO()
                with redirect_stderr(err_warn), redirect_stdout(io.StringIO()):
                    rc_warn = package_release.main([
                        "--root", str(r_scr),
                        "--output", str(out_z),
                    ])

                script_results.append((
                    fname, rc_forbid, err_forbid.getvalue(), forbid_out_exists, forbid_fix_exists,
                    rc_warn, err_warn.getvalue(), out_z,
                ))

            # (2) --audit 正常ケースと違反混入ケース（個人情報・個人ホームパス・.env）
            r_audit_ok = base / "audit_ok"
            r_audit_ok.mkdir()
            self._create_clean_audit_project(r_audit_ok)
            audit_ok_zip = base / "audit_ok.zip"

            r_audit_bad = base / "audit_bad"
            r_audit_bad.mkdir()
            self._create_clean_audit_project(r_audit_bad)
            raw_win_path = "C:\\Users\\" + "tanaka" + "\\work"
            raw_phone = "090-" + "1234-5678"
            raw_mail = "tanaka@" + "corp.co.jp"
            (r_audit_bad / "src" / "leak.txt").write_text(
                f"local={raw_win_path}\nphone={raw_phone}\nmail={raw_mail}\n",
                encoding="utf-8",
            )
            audit_bad_zip = base / "audit_bad.zip"
            audit_bad_fixed = base / "audit_bad_latest.zip"

            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_audit_ok = package_release.main([
                    "--root", str(r_audit_ok),
                    "--output", str(audit_ok_zip),
                    "--audit",
                ])

            err_audit_bad = io.StringIO()
            with redirect_stderr(err_audit_bad), redirect_stdout(io.StringIO()):
                rc_audit_bad = package_release.main([
                    "--root", str(r_audit_bad),
                    "--output", str(audit_bad_zip),
                    "--fixed-output", str(audit_bad_fixed),
                    "--audit",
                ])

            # Assert (検証): .bat/.ps1/.exe は --forbid-unsigned-scripts で 1・ファイル名列挙・ZIP抑止、未指定時は警告のみ 0
            for fname, rc_f, err_f, f_out_exists, f_fix_exists, rc_w, err_w, out_z in script_results:
                self.assertEqual(rc_f, 1, msg=f"{fname}: {err_f}")
                self.assertIn(fname, err_f)
                self.assertFalse(f_out_exists, msg=f"{fname}: versioned zip must not exist")
                self.assertFalse(f_fix_exists, msg=f"{fname}: fixed zip must not exist")
                self.assertEqual(rc_w, 0, msg=f"{fname}: warn err={err_w}")
                self.assertIn(fname, err_w)
                self.assertTrue(out_z.is_file())

            # --audit クリーン時は 0、違反混入時は 1・ZIP出力抑止・生機密値非露出
            self.assertEqual(rc_audit_ok, 0)
            self.assertTrue(audit_ok_zip.is_file())

            self.assertEqual(rc_audit_bad, 1)
            self.assertFalse(audit_bad_zip.exists())
            self.assertFalse(audit_bad_fixed.exists())
            self.assertIn("release_audit", err_audit_bad.getvalue())
            self.assertNotIn("090-" + "1234-5678", err_audit_bad.getvalue())
            self.assertNotIn("tanaka@" + "corp.co.jp", err_audit_bad.getvalue())

    def test_v731_other_ai_tool_dev_entrypoints_excluded_and_z2_map_no_collision(self) -> None:
        """v7.3.1 (UNIT-001/UNIT-008): 他AI開発ツール開発用入口ファイルの自動除外と構成Z2の--map無衝突を検証する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "codex_dev_proj"
            root.mkdir()
            _create_mock_project(root)

            # setup_adapter.py が生成する DADA 開発用入口ファイル 4 本を配置する
            (root / "AGENTS.md").write_text("# DEV AGENTS\n", encoding="utf-8")
            (root / "CLAUDE.md").write_text("# DEV CLAUDE\n", encoding="utf-8")
            (root / ".cursor" / "rules").mkdir(parents=True, exist_ok=True)
            (root / ".cursor" / "rules" / "dada.mdc").write_text("# DEV DADA MDC\n", encoding="utf-8")
            (root / ".github").mkdir(parents=True, exist_ok=True)
            (root / ".github" / "copilot-instructions.md").write_text("# DEV COPILOT\n", encoding="utf-8")

            # 配布用入口ファイル（docs/dist/）を配置する
            (root / "docs" / "dist" / "AGENTS_DIST.md").write_text("# DIST AGENTS\n", encoding="utf-8", newline="\n")
            (root / "docs" / "dist" / "CLAUDE_DIST.md").write_text("# DIST CLAUDE\n", encoding="utf-8", newline="\n")

            z1_zip = Path(tmpdir) / "z1.zip"
            z2_zip = Path(tmpdir) / "z2.zip"

            with redirect_stdout(io.StringIO()):
                rc_z1 = package_release.main(["--root", str(root), "--output", str(z1_zip)])
            with redirect_stdout(io.StringIO()):
                rc_z2 = package_release.main([
                    "--root", str(root),
                    "--output", str(z2_zip),
                    "--map", "docs/dist/AGENTS_DIST.md:AGENTS.md",
                    "--map", "docs/dist/CLAUDE_DIST.md:CLAUDE.md",
                ])

            self.assertEqual(rc_z1, 0)
            with zipfile.ZipFile(str(z1_zip), "r") as zf:
                z1_names = set(zf.namelist())
                for dev_entry in (
                    "AGENTS.md",
                    "CLAUDE.md",
                    ".cursor/rules/dada.mdc",
                    ".github/copilot-instructions.md",
                ):
                    self.assertNotIn(dev_entry, z1_names)

            self.assertEqual(rc_z2, 0)
            with zipfile.ZipFile(str(z2_zip), "r") as zf:
                z2_names = set(zf.namelist())
                self.assertIn("AGENTS.md", z2_names)
                self.assertIn("CLAUDE.md", z2_names)
                self.assertNotIn(".cursor/rules/dada.mdc", z2_names)
                self.assertNotIn(".github/copilot-instructions.md", z2_names)
                self.assertEqual(zf.read("AGENTS.md").decode("utf-8"), "# DIST AGENTS\n")
                self.assertEqual(zf.read("CLAUDE.md").decode("utf-8"), "# DIST CLAUDE\n")

            # 同一 (src, dst) の --map を config と CLI の双方で指定した場合は冪等重複として許容し、
            # 異なる元ファイルを同一配置先へ指定した場合は終了コード 1 で拒否することを検証する
            (root / "docs" / "dist" / "manual.pdf").write_bytes(b"%PDF-1.4\n%manual\n")
            (root / "docs" / "dist" / "release_config.json").write_text(
                json.dumps(
                    {
                        "require_manual": True,
                        "map": {
                            "docs/dist/AGENTS_DIST.md": "AGENTS.md",
                            "docs/dist/manual.pdf": "manual.pdf",
                        },
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
                newline="\n",
            )
            idemp_zip = Path(tmpdir) / "idemp.zip"
            conflict_zip = Path(tmpdir) / "conflict.zip"
            with redirect_stdout(io.StringIO()):
                rc_idemp = package_release.main([
                    "--root", str(root),
                    "--output", str(idemp_zip),
                    "--map", "docs/dist/manual.pdf:manual.pdf",
                ])
            err_conflict = io.StringIO()
            with redirect_stderr(err_conflict), redirect_stdout(io.StringIO()):
                rc_conflict = package_release.main([
                    "--root", str(root),
                    "--output", str(conflict_zip),
                    "--no-config",
                    "--map", "docs/dist/AGENTS_DIST.md:AGENTS.md",
                    "--map", "docs/dist/CLAUDE_DIST.md:AGENTS.md",
                ])
            self.assertEqual(rc_idemp, 0)
            with zipfile.ZipFile(str(idemp_zip), "r") as zf:
                idemp_names = set(zf.namelist())
                self.assertIn("manual.pdf", idemp_names)
                self.assertIn("AGENTS.md", idemp_names)
            self.assertEqual(rc_conflict, 1)
            self.assertIn("重複", err_conflict.getvalue())
            self.assertFalse(conflict_zip.exists())


if __name__ == "__main__":
    unittest.main()
