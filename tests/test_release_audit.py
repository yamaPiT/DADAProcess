#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_release_audit.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    安全・個人情報・機密監査ツール（tools/release_audit.py / UNIT-007）の
    クリーン環境監査・標準ライブラリ単独動作（TC-019）、個人ホームパス3種・
    個人情報候補・機密不要物混入検知・マスク出力・ADR-003抑止リスト・--config（TC-020）、
    および不在--root/不正引数/破損JSON終了コード2・Git不在時1行警告フォールバック・
    cp932端末耐性（TC-021）を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-007 (REQ-005) / TC-019, TC-020, TC-021 / v7.3.3: UNIT-001 (REQ-002)
"""

from __future__ import annotations

import ast
import io
import json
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

import release_audit  # noqa: E402


def _create_clean_workspace(root: Path) -> None:
    """
    関数名：_create_clean_workspace
    戻り値：None
    引数：root - 模擬リポジトリルートパス
    関数の概要：機密情報や個人情報を含まないクリーンな模擬リポジトリ構成を作成する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005) / TC-019
    """
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")
    (root / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "artifacts" / "spec.md").write_text("# Spec\nClean specification.\n", encoding="utf-8")
    (root / "docs" / "dist").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "dist" / "README_DIST.md").write_text("# User Guide\n", encoding="utf-8")
    (root / ".env.example").write_text('GEMINI_API_KEY=""\n', encoding="utf-8")


class TestReleaseAuditUnit007(unittest.TestCase):
    """UNIT-007 (REQ-005): tools/release_audit.py の単体テスト（TC-019〜TC-021）。"""

    def test_tc019_clean_workspace_and_stdlib_only(self) -> None:
        """TC-019 (UNIT-007 / REQ-005): クリーン模擬リポジトリで終了コード0を返し標準ライブラリのみで動作することを検証する。"""
        # Arrange (準備): クリーンな模擬リポジトリを構築し、release_audit.py の AST から import を抽出する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _create_clean_workspace(root)
            source_path = TOOLS_DIR / "release_audit.py"
            tree = ast.parse(source_path.read_text(encoding="utf-8"))
            imported_roots = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported_roots.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported_roots.add(node.module.split(".")[0])

            # Act (実行): artifacts スコープおよび all スコープ（Direct import）で監査を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc_artifacts = release_audit.main(["--root", str(root), "--scope", "artifacts", "--summary"])
            res_all = release_audit.audit_repository(root, scope="all")

        # Assert (検証): 違反0件・終了コード0であり、外部サードパーティ依存を含まないこと
        self.assertEqual(rc_artifacts, 0)
        self.assertIn("RELEASE-AUDIT: OK", out_buf.getvalue())
        self.assertTrue(res_all["passed"])
        self.assertEqual(res_all["exit_code"], 0)
        self.assertEqual(res_all["violation_count"], 0)
        if hasattr(sys, "stdlib_module_names"):
            non_stdlib = imported_roots - sys.stdlib_module_names - {"__future__"}
            self.assertEqual(non_stdlib, set())

    def test_tc020_detect_all_home_paths_pii_and_artifacts_with_masking(self) -> None:
        """TC-020 (UNIT-007 / REQ-005): 全混入種（ホームパス3種・個人情報・機密不要物）を終了コード1で検知し生値をマスクする。"""
        # Arrange (準備): 各種模擬混入ファイルと機密・キャッシュ・未署名ファイルを一時ディレクトリに配置する
        raw_win_user = "tanaka_real"
        raw_mac_user = "alice_real"
        raw_lin_user = "bob_real"
        raw_phone = "090-" + "9876-5432"
        raw_landline = "03-" + "5555-1234"
        raw_email = "taro.leak@" + "real-company.co.jp"
        raw_num12 = "123456" + "789012"
        raw_num13 = "987654" + "3210987"
        raw_api_key = "AIza" + "RealLeakSecretKey1234567890"

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _create_clean_workspace(root)

            leak_doc = root / "docs" / "artifacts" / "leak_sample.md"
            leak_doc.write_text(
                "\n".join([
                    "win=C:\\Users\\" + raw_win_user + "\\Documents\\memo.txt",
                    "mac=/Users/" + raw_mac_user + "/Desktop/key.txt",
                    "lin=/home/" + raw_lin_user + "/workspace/app",
                    f"mobile={raw_phone}",
                    f"tel={raw_landline}",
                    f"mail={raw_email}",
                    f"id12={raw_num12}",
                    f"id13={raw_num13}",
                    f"key={raw_api_key}",
                ]) + "\n",
                encoding="utf-8",
            )

            # 機密・不要物ファイル名 / ディレクトリ / 拡張子全種を配置する
            (root / ".env").write_text(f"GEMINI_API_KEY={raw_api_key}\n", encoding="utf-8")
            (root / ".env.local").write_text(f"SECRET={raw_api_key}\n", encoding="utf-8")
            (root / "cert.pem").write_text("-----BEGIN PRIVATE KEY-----\n", encoding="utf-8")
            (root / "src" / "__pycache__").mkdir(parents=True, exist_ok=True)
            (root / "src" / "__pycache__" / "app.cpython-311.pyc").write_bytes(b"\x00\x01")
            (root / "loose.pyc").write_bytes(b"\x00\x02")
            (root / "install.bat").write_text("@echo off\n", encoding="utf-8")
            (root / "setup.ps1").write_text("Write-Host 'hi'\n", encoding="utf-8")
            (root / "runner.exe").write_bytes(b"MZ\x00\x00")

            report_json_path = root / "out" / "audit.json"
            out_buf = io.StringIO()

            # Act (実行): JSON 出力付きで release_audit.main を実行する
            with redirect_stdout(out_buf), redirect_stderr(io.StringIO()):
                rc = release_audit.main([
                    "--root", str(root),
                    "--scope", "all",
                    "--format", "json",
                    "--output", str(report_json_path),
                ])

            stdout_text = out_buf.getvalue()
            saved_json = json.loads(report_json_path.read_text(encoding="utf-8"))

        # Assert (検証): 終了コード1、全種検知、かつ生値・生APIキーが出力へ一切露出しないこと
        self.assertEqual(rc, 1)
        categories = {item["category"] for item in saved_json["findings"]}
        paths_found = {item["path"] for item in saved_json["findings"]}
        self.assertTrue({"home_path", "phone_number", "email", "number_12_13", "sensitive_file", "cache_artifact", "unsigned_script"}.issubset(categories))
        for expected_path in (".env", ".env.local", "cert.pem", "src/__pycache__", "loose.pyc", "install.bat", "setup.ps1", "runner.exe"):
            self.assertIn(expected_path, paths_found)

        # ホームパス3種（Windows / macOS / Linux）の検出を明細から確認する
        details = " ".join(item["detail"] for item in saved_json["findings"])
        self.assertIn("Windows", details)
        self.assertIn("macOS", details)
        self.assertIn("Linux", details)

        # マスク検証：生機密値と生APIキー全文が出力・保存JSONに含まれないこと
        for raw_secret in (
            raw_win_user,
            raw_mac_user,
            raw_lin_user,
            raw_phone,
            raw_landline,
            raw_email,
            raw_num12,
            raw_num13,
            raw_api_key,
        ):
            self.assertNotIn(raw_secret, stdout_text)
            self.assertNotIn(raw_secret, report_json_path.read_text(encoding="utf-8") if report_json_path.exists() else json.dumps(saved_json))
        self.assertIn("***REDACTED***", stdout_text)

    def test_tc020_adr003_suppression_list_and_non_pii_pass(self) -> None:
        """TC-020 (UNIT-007 / REQ-005): ADR-003誤検知抑止リスト・抽象パス・ISO日付・既知SHAが誤検知されないことを検証する。"""
        # Arrange (準備): ADR-003 抑止リスト該当値および非個人数値を含むファイルを作成する
        known_sha256 = "a" * 24 + ("123456" + "789012") + "b" * 28  # 中央に12桁数字を含む64桁SHA-256
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _create_clean_workspace(root)
            sample_doc = root / "docs" / "artifacts" / "adr003_samples.md"
            sample_doc.write_text(
                "\n".join([
                    "win_placeholder=C:\\Users\\<user>\\docs",
                    "win_placeholder_jp=C:\\Users\\<実名>\\docs",
                    "win_placeholder_jp2=C:\\Users\\<ユーザー名>\\docs",
                    "mac_placeholder=/Users/.../project",
                    "lin_placeholder=/home/<user>/work",
                    "mail1=user@example.com",
                    "mail2=user@example.org",
                    "mail3=user@example.net",
                    "mail4=dev@test.local",
                    "mail5=admin@localhost",
                    "tel1=03-0000-0000",
                    "tel2=090-0000-0000",
                    "tel3=0120-000-000",
                    "tel4=000-0000-0000",
                    "addr1=東京都千代田区テスト町",
                    "addr2=架空県架空市",
                    "addr3=サンプル市サンプル町",
                    "name1=山田太郎 / 山田花子 / テスト太郎",
                    "placeholders=<氏名> <電話番号> <住所>",
                    "iso1=2026-12-20",
                    "iso2=2026-12-20T01:47:07",
                    f"sha256={known_sha256}",
                    "short_sha=commit 123456789012",
                    "short_sha2=sha: 987654321098",
                ]) + "\n",
                encoding="utf-8",
            )

            # Act (実行): 監査を実行する
            result = release_audit.audit_repository(root, scope="artifacts")

        # Assert (検証): 誤検知0件で終了コード0となること
        self.assertEqual(result["exit_code"], 0, msg=f"Unexpected findings: {result['findings']}")
        self.assertEqual(result["violation_count"], 0)

    def test_tc020_config_custom_exclusions_and_forbidden_patterns(self) -> None:
        """TC-020 (UNIT-007 / REQ-005): --config JSON による追加除外とカスタム禁止パターン検知を検証する。"""
        # Arrange (準備): exclude_domains / exclude_paths と forbidden_patterns を定義した設定JSONを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _create_clean_workspace(root)
            (root / "docs" / "fixtures").mkdir(parents=True, exist_ok=True)
            (root / "docs" / "fixtures" / "ignored.txt").write_text("090-" + "1111-2222\n", encoding="utf-8")
            (root / "src" / "allowed_domain.txt").write_text("info@" + "internal.corp.example\n", encoding="utf-8")
            (root / "src" / "secret_token.txt").write_text("CUSTOM_SECRET_TOKEN_XYZ999\n", encoding="utf-8")

            cfg_path = root / "audit_config.json"
            cfg_path.write_text(
                json.dumps({
                    "exclude_paths": ["docs/fixtures/*"],
                    "exclude_domains": ["internal.corp.example"],
                    "forbidden_patterns": [r"CUSTOM_SECRET_TOKEN_[A-Z0-9]+"],
                }),
                encoding="utf-8",
            )

            # Act (実行): --config 指定で監査を実行する
            result = release_audit.audit_repository(root, scope="all", config_path=cfg_path)

        # Assert (検証): 除外対象は通しつつカスタム禁止パターンのみ1件検知しマスクすること
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["violation_count"], 1)
        finding = result["findings"][0]
        self.assertEqual(finding["path"], "src/secret_token.txt")
        self.assertEqual(finding["category"], "forbidden_pattern")
        self.assertNotIn("CUSTOM_SECRET_TOKEN_XYZ999", finding["masked_excerpt"])
        self.assertIn("***REDACTED***", finding["masked_excerpt"])

    def test_tc021_invalid_inputs_return_exit_code_two(self) -> None:
        """TC-021 (UNIT-007 / REQ-005): 不在--root・不正--scope・破損--configが終了コード2で停止することを検証する。"""
        # Arrange (準備): 破損JSONファイルと存在しないルートパスを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _create_clean_workspace(root)
            broken_cfg = root / "broken.json"
            broken_cfg.write_text("{broken json", encoding="utf-8")
            missing_root = root / "no_such_dir"

            # Act (実行): 3種の不正入力で main() を実行する
            err1, err2, err3 = io.StringIO(), io.StringIO(), io.StringIO()
            with redirect_stderr(err1):
                rc_missing_root = release_audit.main(["--root", str(missing_root)])
            with redirect_stderr(err2):
                rc_invalid_scope = release_audit.main(["--root", str(root), "--scope", "invalid-scope"])
            with redirect_stderr(err3):
                rc_broken_cfg = release_audit.main(["--root", str(root), "--config", str(broken_cfg)])

        # Assert (検証): いずれも終了コード2であり標準エラーにメッセージが出力されること
        self.assertEqual(rc_missing_root, 2)
        self.assertTrue(err1.getvalue().strip())
        self.assertEqual(rc_invalid_scope, 2)
        self.assertTrue(err2.getvalue().strip())
        self.assertEqual(rc_broken_cfg, 2)
        self.assertTrue(err3.getvalue().strip())

    def test_tc021_git_unavailable_and_worktree_restriction_fallback(self) -> None:
        """TC-021 (UNIT-007 / REQ-005): Git不在またはWorktree制限時に実ファイル走査を継続し警告1行を出力する。"""
        # Arrange (準備): Git 非存在環境と Worktree エラー模擬環境の2パターンを準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            root = base / "repo"
            root.mkdir()
            _create_clean_workspace(root)

            # パターン1: Git 不在模擬（クリーンリポジトリ -> 警告1行 + 終了コード0）
            out_clean = io.StringIO()
            report_md = base / "audit_report.md"
            with mock.patch("shutil.which", return_value=None):
                with redirect_stdout(out_clean):
                    rc_clean = release_audit.main([
                        "--root", str(root),
                        "--scope", "git-history",
                        "--summary",
                        "--output", str(report_md),
                    ])
            clean_stdout = out_clean.getvalue()
            clean_report = report_md.read_text(encoding="utf-8")

            # パターン2: Worktree 制限模擬（.git 存在だが rev-parse 失敗）+ 実ファイル違反混入 -> 警告1行 + 終了コード1
            (root / ".git").write_text("gitdir: /restricted/worktree\n", encoding="utf-8")
            (root / "leak.bat").write_text("@echo leak\n", encoding="utf-8")
            fake_proc = subprocess.CompletedProcess(args=["git"], returncode=128, stdout="", stderr="fatal: not a git repository")
            out_leak = io.StringIO()
            with mock.patch("shutil.which", return_value="git"), mock.patch("subprocess.run", return_value=fake_proc):
                with redirect_stdout(out_leak):
                    rc_leak = release_audit.main([
                        "--root", str(root),
                        "--scope", "git-history",
                        "--summary",
                    ])
            leak_stdout = out_leak.getvalue()

        # Assert (検証): クリーン時は0・混入時は1で終了し、双方に履歴走査未実施の警告1行が含まれること
        self.assertEqual(rc_clean, 0)
        self.assertIn("WARNING:", clean_stdout)
        self.assertIn("Git履歴走査は未実施", clean_stdout)
        self.assertIn("Git履歴走査は未実施", clean_report)

        self.assertEqual(rc_leak, 1)
        self.assertIn("WARNING:", leak_stdout)
        self.assertIn("Git履歴走査は未実施", leak_stdout)
        self.assertIn("violations=1", leak_stdout)

    def test_tc021_cp932_stream_resilience(self) -> None:
        """TC-021 (UNIT-007 / REQ-005): Windows cp932 標準出力環境でも例外なく印字完了することを検証する。"""
        # Arrange (準備): cp932 エンコードの TextIOWrapper を用意する
        raw_bytes = io.BytesIO()
        cp932_stream = io.TextIOWrapper(raw_bytes, encoding="cp932", errors="strict")

        # Act (実行): cp932 非対応文字を含む出力文字列を _safe_print へ渡す
        release_audit._safe_print("監査完了: ✓ 警告なし ①", cp932_stream)
        cp932_stream.flush()
        decoded = raw_bytes.getvalue().decode("cp932")

        # Assert (検証): 例外を投げず置換文字付きで印字されること
        self.assertIn("監査完了", decoded)

    def test_cli_subprocess_smoke(self) -> None:
        """TC-019/TC-021 スモーク: サブプロセス経由で CLI 終了コード 0 および 2 を最小確認する。"""
        # Arrange (準備): クリーン一時ディレクトリと不在パスを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _create_clean_workspace(root)
            script = str(TOOLS_DIR / "release_audit.py")

            # Act (実行): 正常系と不在--root異常系をバイトコード抑止付きで CLI 実行する
            child_env = {**__import__("os").environ, "PYTHONDONTWRITEBYTECODE": "1"}
            ok_proc = subprocess.run(
                [sys.executable, "-B", script, "--root", str(root), "--scope", "artifacts", "--summary"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                env=child_env,
            )
            err_proc = subprocess.run(
                [sys.executable, "-B", script, "--root", str(root / "nonexistent")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                env=child_env,
            )

        # Assert (検証): 終了コードがそれぞれ 0 と 2 であること
        self.assertEqual(ok_proc.returncode, 0, msg=ok_proc.stderr)
        self.assertEqual(err_proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
