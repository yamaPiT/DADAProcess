#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_setup_adapter.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    UNIT-009 (tools/setup_adapter.py) の単体テストスイート。
    薄い入口ファイル生成（all / auto / 個別4指定・スキル本文非複製）、
    既存入口ファイルの上書き保護と --force 上書き、必須環境3項目欠落時の終了コード1、
    推奨環境未導入警告の終了コード0、GEMINI_API_KEY 生値非露出（env / .env.local / .env / 未設定）、
    不正 --client / 不在 --root 時の終了コード2、および cp932 端末耐性を検証する。
対応機能ID（トレーサビリティ）：
    UNIT-009 (REQ-007) / TC-026, TC-027 / v7.3.3: UNIT-001 (REQ-002)
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import setup_adapter  # noqa: E402


# テスト用の必須4項目を含む .gitignore 内容
FULL_REQUIRED_GITIGNORE = "\n".join([
    "docs/process/.verify_cache.json",
    "docs/process/check_report.md",
    "docs/process/agent_def_check_report.md",
    "docs/process/.style_snapshots/",
]) + "\n"


def _create_valid_root(root: Path) -> None:
    """
    関数名：_create_valid_root
    戻り値：None
    引数：root (Path) - 模擬プロジェクトルート
    関数の概要：必須除外4項目を含む .gitignore を備えた模擬プロジェクトルートを作成する。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
    """
    (root / ".gitignore").write_text(FULL_REQUIRED_GITIGNORE, encoding="utf-8", newline="\n")


class TestSetupAdapterGenerate(unittest.TestCase):
    """
    クラス名：TestSetupAdapterGenerate
    概要：setup_adapter.py generate の薄い入口生成と上書き保護を検証するテストクラス。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026, TC-027)
    """

    def test_generate_all_creates_four_thin_entries_without_duplicating_skill_bodies(self) -> None:
        """
        関数名：test_generate_all_creates_four_thin_entries_without_duplicating_skill_bodies
        戻り値：None
        引数：なし
        関数の概要：--client all で4クライアントの薄い入口が1対1生成され、スキル本文を複製しないことを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
        """
        # Arrange: 空の模擬ルートとstdoutバッファを準備
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            buf = io.StringIO()

            # Act: generate --client all を実行
            with redirect_stdout(buf):
                rc = setup_adapter.main(["generate", "--root", str(root), "--client", "all"])

            # Assert: 終了コード0で4ファイルが生成され、正本参照のみかつ本文非複製であること
            self.assertEqual(rc, 0)
            expected_paths = [
                "AGENTS.md",
                "CLAUDE.md",
                ".cursor/rules/dada.mdc",
                ".github/copilot-instructions.md",
            ]
            for rel in expected_paths:
                fp = root / rel
                self.assertTrue(fp.is_file(), f"{rel} が生成されていません")
                text = fp.read_text(encoding="utf-8")
                self.assertIn(".agents/AGENTS.md", text)
                self.assertIn(".agents/skills/", text)
                self.assertIn("docs/guidelines/model_allocation_guide.md", text)
                self.assertLessEqual(len(text.splitlines()), 20)
                self.assertNotIn("## 1. 作業手順", text)
                self.assertNotIn("DADAプロセスの4原則（絶対不変条件）", text)
                self.assertNotIn("開発対象判定（2問）", text)

    def test_generate_individual_clients_one_to_one_mapping(self) -> None:
        """
        関数名：test_generate_individual_clients_one_to_one_mapping
        戻り値：None
        引数：なし
        関数の概要：個別4指定（codex/claude/grok/copilot）がそれぞれ対応ファイル1つのみを生成することを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
        """
        # Arrange: クライアントと期待ファイルのマッピングを準備
        mapping = {
            "codex": "AGENTS.md",
            "claude": "CLAUDE.md",
            "grok": ".cursor/rules/dada.mdc",
            "copilot": ".github/copilot-instructions.md",
        }
        for client, expected_rel in mapping.items():
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                buf = io.StringIO()

                # Act: 個別クライアント指定で generate を実行
                with redirect_stdout(buf):
                    rc = setup_adapter.main(["generate", "--root", str(root), "--client", client])

                # Assert: 該当ファイルのみ存在し、他クライアント用ファイルは生成されないこと
                self.assertEqual(rc, 0)
                self.assertTrue((root / expected_rel).is_file())
                for other_client, other_rel in mapping.items():
                    if other_client != client:
                        self.assertFalse((root / other_rel).exists())

    def test_generate_auto_detection_and_deterministic_fallback(self) -> None:
        """
        関数名：test_generate_auto_detection_and_deterministic_fallback
        戻り値：None
        引数：なし
        関数の概要：--client auto がディレクトリ・環境ヒントを検出し、未検出時は決定論的に4入口を生成することを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
        """
        # Arrange: (1) .cursor 存在ルート、(2) 環境変数ヒント、(3) ヒントなし空ルートを検証
        with tempfile.TemporaryDirectory() as tmp_cursor:
            root = Path(tmp_cursor)
            (root / ".cursor").mkdir()

            # Act: パスヒント検出
            res = setup_adapter.generate_entries(root=root, client="auto", env={})

            # Assert: grok のみが検出・生成されること
            self.assertEqual(res["exit_code"], 0)
            self.assertFalse(res["auto_fallback"])
            self.assertEqual([e["client"] for e in res["entries"]], ["grok"])
            self.assertTrue((root / ".cursor/rules/dada.mdc").is_file())
            self.assertFalse((root / "AGENTS.md").exists())

        with tempfile.TemporaryDirectory() as tmp_env:
            root = Path(tmp_env)

            # Act: 環境変数ヒント検出
            res_env = setup_adapter.generate_entries(
                root=root,
                client="auto",
                env={"CLAUDECODE": "1"},
            )

            # Assert: claude のみが検出・生成されること
            self.assertEqual([e["client"] for e in res_env["entries"]], ["claude"])
            self.assertTrue((root / "CLAUDE.md").is_file())

        with tempfile.TemporaryDirectory() as tmp_empty:
            root = Path(tmp_empty)
            buf = io.StringIO()

            # Act: ヒントなし空ルートで --client auto 実行
            with mock.patch.dict(os.environ, {}, clear=True), redirect_stdout(buf):
                rc = setup_adapter.main(["generate", "--root", str(root), "--client", "auto"])

            # Assert: フォールバック案内付きで全4入口が生成されること
            self.assertEqual(rc, 0)
            self.assertIn("全4クライアント", buf.getvalue())
            self.assertTrue((root / "AGENTS.md").is_file())
            self.assertTrue((root / "CLAUDE.md").is_file())
            self.assertTrue((root / ".cursor/rules/dada.mdc").is_file())
            self.assertTrue((root / ".github/copilot-instructions.md").is_file())

    def test_generate_overwrite_protection_and_force(self) -> None:
        """
        関数名：test_generate_overwrite_protection_and_force
        戻り値：None
        引数：なし
        関数の概要：既存 CLAUDE.md が --force なしで保護スキップ（差分警告・終了0）、--force ありで上書きされることを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-027)
        """
        # Arrange: 独自の既存 CLAUDE.md を配置した模擬ルートを準備
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            claude_md = root / "CLAUDE.md"
            original_text = "# Custom CLAUDE Rules\nDo not lose this line.\n"
            claude_md.write_text(original_text, encoding="utf-8", newline="\n")
            buf_skip = io.StringIO()

            # Act 1: --force なしで generate --client claude を実行
            with redirect_stdout(buf_skip):
                rc_skip = setup_adapter.main(["generate", "--root", str(root), "--client", "claude"])

            # Assert 1: 終了コード0で上書きされず、スキップ通知と差分警告が出力されること
            self.assertEqual(rc_skip, 0)
            self.assertEqual(claude_md.read_text(encoding="utf-8"), original_text)
            out_skip = buf_skip.getvalue()
            self.assertIn("[SKIP]", out_skip)
            self.assertIn("差分あり", out_skip)

            # Act 2: --force ありで generate --client claude --force を実行
            buf_force = io.StringIO()
            with redirect_stdout(buf_force):
                rc_force = setup_adapter.main(
                    ["generate", "--root", str(root), "--client", "claude", "--force"]
                )

            # Assert 2: 終了コード0で薄い入口へ上書きされること
            self.assertEqual(rc_force, 0)
            new_text = claude_md.read_text(encoding="utf-8")
            self.assertNotEqual(new_text, original_text)
            self.assertIn(".agents/AGENTS.md", new_text)
            self.assertIn("[OVERWRITTEN]", buf_force.getvalue())


class TestSetupAdapterCheckAndErrors(unittest.TestCase):
    """
    クラス名：TestSetupAdapterCheckAndErrors
    概要：setup_adapter.py check の区分診断・APIキー生値非露出・異常系終了コードを検証するテストクラス。
    対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026, TC-027)
    """

    def test_check_api_key_states_and_never_exposes_raw_key(self) -> None:
        """
        関数名：test_check_api_key_states_and_never_exposes_raw_key
        戻り値：None
        引数：なし
        関数の概要：env / .env.local / .env / 未設定の各状態で正しいラベルのみ表示し生キーを露出しないことを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026)
        """
        # Arrange: 各状態のシークレット値とモック環境を用意
        secret_env = "AIzaSy-SECRET-ENV-TOKEN-99999"
        secret_local = "AIzaSy-SECRET-LOCAL-TOKEN-88888"
        secret_dotenv = "AIzaSy-SECRET-DOTENV-TOKEN-77777"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_root(root)
            (root / ".env.local").write_text(f'GEMINI_API_KEY="{secret_local}"\n', encoding="utf-8")
            (root / ".env").write_text(f"GEMINI_API_KEY={secret_dotenv}\n", encoding="utf-8")

            # Act 1: 環境変数設定時（最優先）
            res_env = setup_adapter.check_environment(
                root,
                python_version=(3, 11, 0),
                git_runner=lambda: (True, "git version 2.45.0"),
                janome_checker=lambda: (True, "installed"),
                env={"GEMINI_API_KEY": secret_env},
            )
            out_env = setup_adapter.format_check_output(res_env)
            sum_env = setup_adapter.format_check_output(res_env, summary=True)

            # Assert 1: configured (env) のみ表示され、生値が一切含まれないこと
            self.assertEqual(res_env["exit_code"], 0)
            self.assertEqual(res_env["gemini_api_key_status"], "configured (env)")
            self.assertIn("configured (env)", out_env)
            self.assertIn("configured (env)", sum_env)
            self.assertNotIn(secret_env, out_env)
            self.assertNotIn(secret_env, sum_env)

            # Act 2: 環境変数なし・.env.local あり
            res_local = setup_adapter.check_environment(
                root,
                python_version=(3, 11, 0),
                git_runner=lambda: (True, "git version 2.45.0"),
                janome_checker=lambda: (False, "not installed"),
                env={},
            )
            out_local = setup_adapter.format_check_output(res_local)

            # Assert 2: configured (.env.local) のみ表示、janome 未導入は警告のみで終了0
            self.assertEqual(res_local["exit_code"], 0)
            self.assertIn("configured (.env.local)", out_local)
            self.assertIn("WARN", out_local)
            self.assertNotIn(secret_local, out_local)

            # Act 3: .env.local を削除して .env のみ残す
            (root / ".env.local").unlink()
            res_dotenv = setup_adapter.check_environment(
                root,
                python_version=(3, 11, 0),
                git_runner=lambda: (True, "git version 2.45.0"),
                janome_checker=lambda: (False, "not installed"),
                env={},
            )
            out_dotenv = setup_adapter.format_check_output(res_dotenv)

            # Assert 3: configured (.env) のみ表示され生値非露出
            self.assertEqual(res_dotenv["exit_code"], 0)
            self.assertIn("configured (.env)", out_dotenv)
            self.assertNotIn(secret_dotenv, out_dotenv)

            # Act 4: .env も削除して未設定状態
            (root / ".env").unlink()
            res_unset = setup_adapter.check_environment(
                root,
                python_version=(3, 11, 0),
                git_runner=lambda: (True, "git version 2.45.0"),
                janome_checker=lambda: (False, "not installed"),
                env={},
            )
            out_unset = setup_adapter.format_check_output(res_unset)

            # Assert 4: 推奨未設定は警告のみ・終了コード0、区分出力が含まれること
            self.assertEqual(res_unset["exit_code"], 0)
            self.assertIn("not configured", out_unset)
            self.assertIn("必須", out_unset)
            self.assertIn("推奨", out_unset)

    def test_check_missing_required_three_cases_return_exit_code_1(self) -> None:
        """
        関数名：test_check_missing_required_three_cases_return_exit_code_1
        戻り値：None
        引数：なし
        関数の概要：必須項目欠落3ケース（.gitignore欠落/不足・Git不在・Python 3.8未満）が終了コード1を返すことを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-027)
        """
        # Arrange & Act & Assert 1: .gitignore 欠落
        with tempfile.TemporaryDirectory() as tmp_no_gi:
            res_no_gi = setup_adapter.check_environment(
                Path(tmp_no_gi),
                python_version=(3, 11, 0),
                git_runner=lambda: (True, "git version 2.45.0"),
                janome_checker=lambda: (True, "installed"),
                env={},
            )
            self.assertEqual(res_no_gi["exit_code"], 1)

        # Arrange & Act & Assert 1b: .gitignore は存在するが必須除外の1つが欠落
        with tempfile.TemporaryDirectory() as tmp_partial_gi:
            root_partial = Path(tmp_partial_gi)
            (root_partial / ".gitignore").write_text(
                "docs/process/.verify_cache.json\ndocs/process/check_report.md\n",
                encoding="utf-8",
            )
            res_partial_gi = setup_adapter.check_environment(
                root_partial,
                python_version=(3, 11, 0),
                git_runner=lambda: (True, "git version 2.45.0"),
                janome_checker=lambda: (True, "installed"),
                env={},
            )
            self.assertEqual(res_partial_gi["exit_code"], 1)

        # Arrange & Act & Assert 2: Git 不在
        with tempfile.TemporaryDirectory() as tmp_no_git:
            root_no_git = Path(tmp_no_git)
            _create_valid_root(root_no_git)
            res_no_git = setup_adapter.check_environment(
                root_no_git,
                python_version=(3, 11, 0),
                git_runner=lambda: (False, "git unavailable"),
                janome_checker=lambda: (True, "installed"),
                env={},
            )
            self.assertEqual(res_no_git["exit_code"], 1)

        # Arrange & Act & Assert 3: Python 3.8 未満模擬
        with tempfile.TemporaryDirectory() as tmp_old_py:
            root_old_py = Path(tmp_old_py)
            _create_valid_root(root_old_py)
            res_old_py = setup_adapter.check_environment(
                root_old_py,
                python_version=(3, 7, 9),
                git_runner=lambda: (True, "git version 2.45.0"),
                janome_checker=lambda: (True, "installed"),
                env={},
            )
            self.assertEqual(res_old_py["exit_code"], 1)

    def test_invalid_client_and_missing_root_return_exit_code_2(self) -> None:
        """
        関数名：test_invalid_client_and_missing_root_return_exit_code_2
        戻り値：None
        引数：なし
        関数の概要：不正 --client 指定時に許可値一覧を出力して終了コード2、不在 --root 指定時に終了コード2を返すことを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-027)
        """
        # Arrange: 不正 --client 用バッファと不在ルートパスを準備
        with tempfile.TemporaryDirectory() as tmp:
            err_client = io.StringIO()

            # Act 1: 不正 --client unknown
            with redirect_stderr(err_client):
                rc_client = setup_adapter.main(
                    ["check", "--root", tmp, "--client", "unknown"]
                )

            # Assert 1: 終了コード2かつ許可値一覧が stderr に表示されること
            self.assertEqual(rc_client, 2)
            err_text = err_client.getvalue()
            for allowed in ("auto", "codex", "claude", "grok", "copilot", "all"):
                self.assertIn(allowed, err_text)

            # Act 2: 不在 --root
            missing_root = Path(tmp) / "nonexistent_dir"
            err_root = io.StringIO()
            with redirect_stderr(err_root):
                rc_root = setup_adapter.main(["check", "--root", str(missing_root)])

            # Assert 2: 終了コード2が返ること
            self.assertEqual(rc_root, 2)

            # Act 3: 不正コマンド
            err_cmd = io.StringIO()
            with redirect_stderr(err_cmd):
                rc_cmd = setup_adapter.main(["invalid_cmd", "--root", tmp])

            # Assert 3: 終了コード2が返ること
            self.assertEqual(rc_cmd, 2)

    def test_cp932_terminal_output_resilience(self) -> None:
        """
        関数名：test_cp932_terminal_output_resilience
        戻り値：None
        引数：なし
        関数の概要：Windows cp932 エンコーディングの stdout でも UnicodeEncodeError なしで実行できることを確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007)
        """
        # Arrange: 厳格な cp932 (errors="strict") の TextIOWrapper を準備
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_root(root)
            raw_bytes = io.BytesIO()
            cp932_stream = io.TextIOWrapper(raw_bytes, encoding="cp932", errors="strict")

            # Act: generate と check を cp932 stdout で実行
            with redirect_stdout(cp932_stream):
                rc_gen = setup_adapter.main(["generate", "--root", str(root), "--client", "all"])
                rc_chk = setup_adapter.main(["check", "--root", str(root)])
                cp932_stream.flush()

            # Assert: 例外なく完了し終了コード0を返すこと
            self.assertEqual(rc_gen, 0)
            self.assertEqual(rc_chk, 0)
            decoded = raw_bytes.getvalue().decode("cp932")
            self.assertIn("DADA setup_adapter generate", decoded)
            self.assertIn("DADA setup_adapter check", decoded)

    def test_cli_subprocess_smoke(self) -> None:
        """
        関数名：test_cli_subprocess_smoke
        戻り値：None
        引数：なし
        関数の概要：CLI サブプロセス起動で check --summary が正常動作し、不正引数で終了2となることを最小確認する。
        対応機能ID（トレーサビリティ）：UNIT-009 (REQ-007, TC-026, TC-027)
        """
        # Arrange: 模擬プロジェクトルートを準備
        script = str(TOOLS_DIR / "setup_adapter.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_valid_root(root)

            # Act: subprocess 経由でバイトコード抑止付きの check --summary と不正 --client を最小実行
            child_env = {**__import__("os").environ, "PYTHONDONTWRITEBYTECODE": "1"}
            proc_ok = subprocess.run(
                [sys.executable, "-B", script, "check", "--root", str(root), "--summary"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                env=child_env,
            )
            proc_bad = subprocess.run(
                [sys.executable, "-B", script, "check", "--root", str(root), "--client", "unknown"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                env=child_env,
            )

            # Assert: 正常系は0（git利用可能環境）または1、不正クライアントは2であること
            self.assertIn(proc_ok.returncode, (0, 1))
            self.assertIn("SETUP-CHECK", proc_ok.stdout)
            self.assertEqual(proc_bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
