#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v732_improvements.py
バージョン番号：1.0.0
作成日：2026-12-23
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.3.2 マイナ改訂（UNIT-001〜UNIT-009 / REQ-001〜REQ-008 / TC-001〜TC-015）の
    改善項目を検証する自動テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-001, UNIT-002, UNIT-003, UNIT-004, UNIT-005, UNIT-006, UNIT-007, UNIT-008, UNIT-009
    / TC-001, TC-002, TC-003, TC-004, TC-005, TC-006, TC-007, TC-008, TC-009, TC-010, TC-011, TC-012, TC-013, TC-014, TC-015
    / v7.3.3: UNIT-001 (REQ-001)
    / v7.3.4: UNIT-009 (REQ-007)
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import asdoq_lint  # noqa: E402
import dada_benchmark  # noqa: E402
import dada_regression  # noqa: E402
import dada_verify  # noqa: E402
import package_release  # noqa: E402
import release_audit  # noqa: E402
import setup_adapter  # noqa: E402


def _make_minimal_dist_project(root: Path) -> None:
    """配布・監査テスト用の最小クリーンリポジトリを作成する。"""
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "app.py").write_text("print('ok')\n", encoding="utf-8")
    (root / "docs" / "dist").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "dist" / "README_DIST.md").write_text("# Dist README\n", encoding="utf-8")
    (root / "docs" / "dist" / "LICENSE_DIST.txt").write_text("MIT\n", encoding="utf-8")
    (root / ".gitignore").write_text(
        "\n".join([
            "docs/process/.verify_cache.json",
            "docs/process/check_report.md",
            "docs/process/agent_def_check_report.md",
            "docs/process/.style_snapshots/",
            "/dist/",
        ]) + "\n",
        encoding="utf-8",
    )


def _make_revision_project(root: Path) -> None:
    """Major リベース検証用の最小開発文書（SW105 / SWP6 / SW205）を作成する。"""
    art = root / "docs" / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    (art / "SW105_ソフトウェア要求仕様書.md").write_text(
        "\n".join([
            "# SW105 ソフトウェア要求仕様書",
            "",
            "## 4. 機能要求",
            "#### REQ-001: 初期要求A",
            "- **概要**: 初期要求Aの説明（10秒以内）。",
            "- **入力 / 処理 / 出力**: 入力を受け処理し出力する。",
            "- **異常系**: 不正入力時は終了コード1を返す。",
            "- **検証条件 (Acceptance Criteria)**: 10秒以内に完了すること。",
            "- **優先度**: Must",
            "",
            "#### REQ-002: [廃止 v1.0] 旧要求B",
            "- **概要**: 廃止された旧要求B。",
            "- **入力 / 処理 / 出力**: なし。",
            "- **異常系**: 廃止済みのため対象外。",
            "- **検証条件 (Acceptance Criteria)**: 廃止済みのため対象外（0件）。",
            "- **優先度**: Could",
        ]) + "\n",
        encoding="utf-8",
    )
    (art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").write_text(
        "\n".join([
            "# SWP6 ソフトウェア総合テスト仕様書・報告書",
            "",
            "## 4. テストシナリオと項目詳細（計画）",
            "| テストID | 対象要件 | 対象ユニット | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 | 回帰区分 |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            "| TC-001 | REQ-001 | UNIT-001 | 正常確認 | なし | sample | 10秒以内 | 自動 | 全自動回帰 |",
            "| TC-002 | REQ-002 | UNIT-001 | 廃止確認 | なし | sample | 廃止維持 | 自動 | 全自動回帰 |",
        ]) + "\n",
        encoding="utf-8",
    )
    (art / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
        "\n".join([
            "# SW205 ソフトウェアアーキテクチャ設計書",
            "",
            "## 3. ソフトウェア構成（静的構造）",
            "#### UNIT-001: 初期ユニット",
            "- **責務**: 初期要求Aを実現する。",
            "- **対応要求**: REQ-001, REQ-002",
            "- **公開インターフェース**: run() -> int（終了コード0）",
            "- **依存先**: なし",
            "- **検証条件**: 10秒以内に終了コード0を返すこと。",
        ]) + "\n",
        encoding="utf-8",
    )


class TestV732Improvements(unittest.TestCase):
    """DADA v7.3.2 マイナ改訂の単体・総合テスト（TC-001〜TC-015）。"""

    def test_tc001_repo_release_audit_clean_without_config(self) -> None:
        """TC-001 (UNIT-002 / REQ-001, v7.3.3 UNIT-001): 模擬クリーンリポジトリで release_audit.py --scope all が設定なしで違反0件になる。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "clean_proj"
            _make_minimal_dist_project(root)
            res = release_audit.audit_repository(root, scope="all")
        self.assertEqual(res["exit_code"], 0, msg=res["findings"])
        self.assertEqual(res["violation_count"], 0)
        # 実ホーム絶対パスおよびユーザー名が出力ルートに露出しないことを汎用検証する
        self.assertEqual(res["root"], "<repo-root>")
        home_name = Path.home().name
        if home_name:
            self.assertNotIn(home_name, res["root"])

    def test_tc002_package_release_audit_config_three_paths_and_errors(self) -> None:
        """TC-002 (UNIT-001, UNIT-002, UNIT-008 / REQ-001): --audit-config 3経路・異常系終了コード2・__pycache__検知。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            raw_phone = "090-" + "2222-3333"

            # (1) --audit-config 明示指定
            r1 = base / "proj_cli"
            _make_minimal_dist_project(r1)
            (r1 / "docs" / "fixtures").mkdir(parents=True)
            (r1 / "docs" / "fixtures" / "dummy.txt").write_text(f"tel={raw_phone}\n", encoding="utf-8")
            cfg1 = r1 / "custom_audit.json"
            cfg1.write_text(json.dumps({"exclude_paths": ["docs/fixtures/*"]}), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_cli = package_release.main([
                    "--root", str(r1), "--output", str(base / "r1.zip"),
                    "--audit", "--audit-config", str(cfg1),
                ])
            self.assertEqual(rc_cli, 0)

            # (2) docs/dist/audit_config.json 自動読込
            r2 = base / "proj_auto"
            _make_minimal_dist_project(r2)
            (r2 / "docs" / "fixtures").mkdir(parents=True)
            (r2 / "docs" / "fixtures" / "dummy.txt").write_text(f"tel={raw_phone}\n", encoding="utf-8")
            (r2 / "docs" / "dist" / "audit_config.json").write_text(
                json.dumps({"exclude_paths": ["docs/fixtures/*"]}), encoding="utf-8"
            )
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_auto = package_release.main(["--root", str(r2), "--output", str(base / "r2.zip"), "--audit"])
            self.assertEqual(rc_auto, 0)

            # (3) release_config.json の audit_config キー
            r3 = base / "proj_relcfg"
            _make_minimal_dist_project(r3)
            (r3 / "docs" / "fixtures").mkdir(parents=True)
            (r3 / "docs" / "fixtures" / "dummy.txt").write_text(f"tel={raw_phone}\n", encoding="utf-8")
            (r3 / "alt_audit.json").write_text(json.dumps({"exclude_paths": ["docs/fixtures/*"]}), encoding="utf-8")
            (r3 / "docs" / "dist" / "release_config.json").write_text(
                json.dumps({"audit_config": "alt_audit.json"}), encoding="utf-8"
            )
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_relcfg = package_release.main(["--root", str(r3), "--output", str(base / "r3.zip"), "--audit"])
            self.assertEqual(rc_relcfg, 0)

            # (4) 不在/破損 audit_config は終了コード 2
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_missing = package_release.main([
                    "--root", str(r1), "--output", str(base / "m.zip"),
                    "--audit", "--audit-config", str(base / "no_such_audit.json"),
                ])
            bad_json = r1 / "bad_audit.json"
            bad_json.write_text("{broken", encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_broken = package_release.main([
                    "--root", str(r1), "--output", str(base / "b.zip"),
                    "--audit", "--audit-config", str(bad_json),
                ])
            self.assertEqual(rc_missing, 2)
            self.assertEqual(rc_broken, 2)

            # (5) __pycache__ 混入は引き続き終了コード 1 で停止する
            r4 = base / "proj_pycache"
            _make_minimal_dist_project(r4)
            (r4 / "src" / "__pycache__").mkdir(parents=True)
            (r4 / "src" / "__pycache__" / "app.cpython-311.pyc").write_bytes(b"\x00\x01")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_cache = package_release.main(["--root", str(r4), "--output", str(base / "c.zip"), "--audit"])
            self.assertEqual(rc_cache, 1)
            self.assertFalse((base / "c.zip").exists())

        # ひな形 JSON が有効であること
        ex_cfg = json.loads((REPO_ROOT / "docs/templates/dist/audit_config.example.json").read_text(encoding="utf-8"))
        self.assertIn("exclude_paths", ex_cfg)

    def test_tc003_release_yml_and_guide_bytecode_and_unittest_patterns(self) -> None:
        """TC-003 (UNIT-008, UNIT-009 / REQ-002): release.yml の python -B と Office 依存導入例を検証する。"""
        yml = (REPO_ROOT / "docs/templates/dist/workflows/release.yml").read_text(encoding="utf-8")
        self.assertIn('PYTHONDONTWRITEBYTECODE: "1"', yml)
        self.assertIn("python -B tools/agent_def_check.py", yml)
        self.assertIn("python -B tools/package_release.py", yml)
        self.assertIn('test_<project>*.py', yml)
        for pkg in ("python-docx", "openpyxl", "python-pptx", "pypdf", "pdfplumber", "reportlab", "pillow"):
            self.assertIn(pkg, yml)

    def test_tc004_gitignore_dist_check_in_setup_adapter(self) -> None:
        """TC-004 (UNIT-003, UNIT-009 / REQ-003): setup_adapter.py check が dist/ 誤除外を FAIL 検知する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            r_ok = Path(tmpdir) / "ok"
            _make_minimal_dist_project(r_ok)
            r_bad = Path(tmpdir) / "bad"
            _make_minimal_dist_project(r_bad)
            (r_bad / ".gitignore").write_text(
                (r_bad / ".gitignore").read_text(encoding="utf-8").replace("/dist/", "dist/"),
                encoding="utf-8",
            )
            r_neg = Path(tmpdir) / "neg"
            _make_minimal_dist_project(r_neg)
            (r_neg / ".gitignore").write_text(
                (r_neg / ".gitignore").read_text(encoding="utf-8").replace("/dist/", "dist/\n!docs/dist/"),
                encoding="utf-8",
            )

            res_ok = setup_adapter.check_environment(r_ok, git_runner=lambda: (True, "git ok"))
            res_bad = setup_adapter.check_environment(r_bad, git_runner=lambda: (True, "git ok"))
            res_neg = setup_adapter.check_environment(r_neg, git_runner=lambda: (True, "git ok"))

        self.assertEqual(res_ok["exit_code"], 0)
        self.assertEqual(res_bad["exit_code"], 1)
        self.assertTrue(any("/dist/" in it["detail"] for it in res_bad["required"]))
        self.assertEqual(res_neg["exit_code"], 0)

    def test_tc005_package_release_gitignore_dist_warn_and_audit_stop(self) -> None:
        """TC-005 (UNIT-001 / REQ-003): package_release.py は通常 WARN・--audit 時は終了コード1で停止する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            _make_minimal_dist_project(root)
            (root / ".gitignore").write_text(
                (root / ".gitignore").read_text(encoding="utf-8").replace("/dist/", "dist/"),
                encoding="utf-8",
            )
            out_ok = Path(tmpdir) / "warn.zip"
            err_warn = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err_warn):
                rc_warn = package_release.main(["--root", str(root), "--output", str(out_ok)])
            self.assertEqual(rc_warn, 0)
            self.assertIn("[WARN]", err_warn.getvalue())
            self.assertTrue(out_ok.is_file())

            out_stop = Path(tmpdir) / "stop.zip"
            err_stop = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err_stop):
                rc_stop = package_release.main(["--root", str(root), "--output", str(out_stop), "--audit"])
            self.assertEqual(rc_stop, 1)
            self.assertFalse(out_stop.exists())
            self.assertIn("/dist/", err_stop.getvalue())

    def test_tc006_and_tc007_release_audit_short_sha256_vs_pure_digits(self) -> None:
        """TC-006, TC-007 (UNIT-002 / REQ-004): 短縮 SHA-256 誤検知抑止と純数字 12〜13 桁検知維持。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            r_sha = Path(tmpdir) / "sha_ok"
            _make_minimal_dist_project(r_sha)
            (r_sha / "src" / "manual.md").write_text(
                "hash1=419e376568562242\nhash2=18f1686633183163\nSHA-256: 1234567890123456\n",
                encoding="utf-8",
            )
            res_sha = release_audit.audit_repository(r_sha, scope="all")
            self.assertEqual(res_sha["exit_code"], 0, msg=res_sha["findings"])

            r_num = Path(tmpdir) / "num_ng"
            _make_minimal_dist_project(r_num)
            raw12 = "123456" + "789012"
            raw13 = "987654" + "3210987"
            (r_num / "src" / "pii.txt").write_text(f"my={raw12}\ncorp={raw13}\n", encoding="utf-8")
            res_num = release_audit.audit_repository(r_num, scope="all")
            self.assertEqual(res_num["exit_code"], 1)
            rendered = release_audit.render_markdown_report(res_num)
            self.assertNotIn(raw12, rendered)
            self.assertNotIn(raw13, rendered)
            self.assertIn("***REDACTED***", rendered)

    def test_tc008_and_tc009_asdoq_lint_rule606_clause_crossing(self) -> None:
        """TC-008, TC-009 (UNIT-004 / REQ-005): RULE-606 節跨ぎ抑止と単節二重ヲ格検知維持。"""
        ruleset = asdoq_lint.load_dictionary_ruleset()

        ok_doc = (
            "# テスト文書\n\n"
            "プログラムを作成した後から要求を出し直しても仕様整合は維持される。\n\n"
            "仕様を確認した場合に結果を記録する。\n"
        )
        res_ok = asdoq_lint.analyze_document_layer0(ok_doc, ruleset, profile="general", force_stdlib=True)
        r606_ok = [f for f in res_ok["confirmed_findings"] if f["rule_id"] == "RULE-606"]
        self.assertEqual(r606_ok, [], msg=r606_ok)

        ng_doc = (
            "# テスト文書\n\n"
            "辞書ファイルを構文検証を実行する。\n\n"
            "プログラムを作成した後で辞書ファイルを構文検証を実行する。\n"
        )
        res_ng = asdoq_lint.analyze_document_layer0(ng_doc, ruleset, profile="general", force_stdlib=True)
        r606_ng = [f for f in res_ng["confirmed_findings"] if f["rule_id"] == "RULE-606"]
        self.assertEqual(len(r606_ng), 2, msg=r606_ng)
        self.assertTrue(all(f["severity"] == "Mid" for f in r606_ng))

    def test_tc010_and_tc011_major_rebase_mode(self) -> None:
        """TC-010, TC-011 (UNIT-005, UNIT-006 / REQ-006): --scale major / --changed-ids all の抑止と必須検査維持。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "rebase"
            _make_revision_project(root)
            dada_regression.create_snapshot(root, version="1.0")

            # 全 REQ 本文を刷新（ID は維持）
            sw105 = root / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md"
            sw105.write_text(
                sw105.read_text(encoding="utf-8").replace("初期要求Aの説明（10秒以内）。", "全面刷新後の要求Aの説明（5秒以内）。"),
                encoding="utf-8",
            )

            # 通常 minor では凍結改変 High (exit 1)、major / all では exit 0
            res_minor = dada_regression.verify_docs(root, None, changed_ids=None, scale="minor")
            res_major = dada_regression.verify_docs(root, None, changed_ids=None, scale="major")
            res_all = dada_regression.verify_docs(root, None, changed_ids=["all"], scale="minor")
            self.assertEqual(res_minor["exit_code"], 1)
            self.assertEqual(res_major["exit_code"], 0, msg=res_major["findings"])
            self.assertEqual(res_all["exit_code"], 0, msg=res_all["findings"])

            # dada_verify.py 経由の --scale major / --changed-ids all
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_v_major = dada_verify.main([
                    "--root", str(root), "--phase", "1", "--scale", "major",
                    "--no-cache", "--no-report", "--decision", "off",
                ])
                rc_v_all = dada_verify.main([
                    "--root", str(root), "--phase", "1", "--changed-ids", "all",
                    "--no-cache", "--no-report", "--decision", "off",
                ])
                rc_v_bad = dada_verify.main([
                    "--root", str(root), "--phase", "1", "--scale", "invalid_scale",
                    "--no-cache", "--no-report", "--decision", "off",
                ])
            self.assertEqual(rc_v_major, 0)
            self.assertEqual(rc_v_all, 0)
            self.assertEqual(rc_v_bad, 2)

            # major モードでも省略マーカー混入・廃止ID別名義再利用・ID無断削除は終了コード 1
            orig_sw105 = sw105.read_text(encoding="utf-8")
            sw105.write_text(orig_sw105.replace("全面刷新後の要求Aの説明（5秒以内）。", "...省略..."), encoding="utf-8")
            self.assertEqual(dada_regression.verify_docs(root, None, scale="major")["exit_code"], 1)

            sw105.write_text(orig_sw105.replace("[廃止 v1.0] 旧要求B", "別名義の新要求B"), encoding="utf-8")
            self.assertEqual(dada_regression.verify_docs(root, None, scale="major")["exit_code"], 1)

            sw105.write_text(orig_sw105.split("#### REQ-002:")[0], encoding="utf-8")
            self.assertEqual(dada_regression.verify_docs(root, None, scale="major")["exit_code"], 1)

            # 不正 scale は RegressionError
            with self.assertRaises(dada_regression.RegressionError):
                dada_regression.verify_docs(root, None, scale="invalid")

    def test_tc012_benchmark_and_audit_sanitize_home_path(self) -> None:
        """TC-012 (UNIT-002, UNIT-007 / REQ-007): レポート出力で実ホーム絶対パスを露出しない。"""
        fake_home = Path("C:/" + "Users" + "/sample_real_user/workspace/demo")
        self.assertEqual(dada_benchmark._sanitize_root_display(fake_home), "<repo-root>")
        self.assertEqual(release_audit._sanitize_root_display(fake_home), "<repo-root>")

        fake_unix = Path("/" + "home" + "/sample_real_user/demo")
        self.assertEqual(dada_benchmark._sanitize_root_display(fake_unix), "<repo-root>")
        self.assertEqual(release_audit._sanitize_root_display(fake_unix), "<repo-root>")

    def test_tc013_and_tc014_and_tc015_templates_and_guides_v732(self) -> None:
        """TC-013, TC-014, TC-015 (UNIT-008, UNIT-009 / REQ-007, REQ-008): テンプレート中立文言とガイド改善確認。"""
        site_html = (REPO_ROOT / "docs/templates/dist/site/index.html").read_text(encoding="utf-8")
        self.assertIn("配布窓口", site_html)
        self.assertIn("配布案内ページ", site_html)
        self.assertNotIn("公式窓口", site_html)
        self.assertNotIn("公式配布案内ページ", site_html)

        guide = (REPO_ROOT / "docs/guidelines/agent_distribution_guide.md").read_text(encoding="utf-8")
        self.assertIn("操作 A → 続けて操作 B の順", guide)
        self.assertIn("操作 A に続けて初回 1 回のみ", guide)
        self.assertIn("Deploy Download Page", guide)
        self.assertIn("workflow_dispatch", guide)
        self.assertIn("docs/guidelines/agent_distribution_guide.md に沿って、この案件の開発成果を公開したいです。", guide)
        self.assertIn("/dist/", guide)

        rev = (REPO_ROOT / "docs/guidelines/revision_guide.md").read_text(encoding="utf-8")
        self.assertIn("個人ホーム絶対パス転記禁止", rev)

        tools_readme = (REPO_ROOT / "tools/README.md").read_text(encoding="utf-8")
        self.assertIn("--audit-config", tools_readme)
        self.assertIn("--scale major", tools_readme)


if __name__ == "__main__":
    unittest.main()
