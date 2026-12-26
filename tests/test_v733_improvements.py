#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v733_improvements.py
バージョン番号：1.0.0
作成日：2026-12-25
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.3.3 マイナ改訂（UNIT-001〜UNIT-010 / REQ-001〜REQ-010）の
    改善項目（案件独立化、バイトコード抑止、Phase 4 SWP6文章品質包含、
    --changed-ids auto 補完、.agents/DADA_VERSION、中水準5パターン、
    eval_harness 未達記録非破壊保持、自壊防止・並列禁止ガード、
    方式R2版アップ・軽量版数同期警告、Worktree補足）を検証する自動テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-010 (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010)
    / TC-001, TC-002, TC-003, TC-004, TC-005, TC-006, TC-007, TC-008, TC-009, TC-010,
      TC-012, TC-013, TC-014, TC-016, TC-017, TC-018, TC-020, TC-023
    / v7.3.4: UNIT-009 (REQ-007)
"""

from __future__ import annotations

import io
import json
import os
import re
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

import dada_regression  # noqa: E402
import dada_verify  # noqa: E402
import eval_harness  # noqa: E402
import package_release  # noqa: E402
import release_audit  # noqa: E402

# 禁止モデル世代名・愛称検出パターン（gemini-decision-2 / -1 は非該当）
FORBIDDEN_MODEL_RE = re.compile(
    r"\b(?:gemini-[234]|gpt-[345]|o1-|o3-|claude-[234]|sonnet|opus|haiku)\b",
    re.IGNORECASE,
)

# 実ホーム絶対パス検出パターン
REAL_HOME_ABS_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]Users[/\\](?!<|sample_)[A-Za-z0-9._-]+|/(?:Users|home)/(?!<|sample_|\.\.\.)[A-Za-z0-9._-]+)"
)


def _make_clean_dist_repo(root: Path) -> None:
    """配布・監査テスト用の最小クリーン模擬リポジトリを作成する。"""
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "app.py").write_text("print('ok')\n", encoding="utf-8")
    (root / "docs" / "dist").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "dist" / "README_DIST.md").write_text("# App v2.3.0\n", encoding="utf-8")
    (root / "docs" / "dist" / "LICENSE_DIST.txt").write_text("MIT\n", encoding="utf-8")
    (root / ".agents").mkdir(parents=True, exist_ok=True)
    (root / ".agents" / "DADA_VERSION").write_text("7.3.3\n", encoding="utf-8")
    (root / ".gitignore").write_text("/dist/\n", encoding="utf-8")


def _make_minor_revision_repo(root: Path, include_swp6_style_issue: bool = False) -> None:
    """マイナ改訂・Phase 4 検証用の最小模擬開発文書リポジトリを作成する。"""
    art = root / "docs" / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    proc = root / "docs" / "process"
    proc.mkdir(parents=True, exist_ok=True)
    (art / "SW105_ソフトウェア要求仕様書.md").write_text(
        "\n".join([
            "# SW105 ソフトウェア要求仕様書",
            "",
            "## 4. 機能要求",
            "#### REQ-001: 初期機能A",
            "- **概要**: 初期機能Aを提供する（10秒以内）。",
            "- **入力 / 処理 / 出力**: 入力を処理し出力する。",
            "- **異常系**: 不正入力時は終了コード1を返す。",
            "- **検証条件 (Acceptance Criteria)**: 10秒以内に終了コード0となること。",
            "- **優先度**: Must",
            "",
            "#### REQ-002: 凍結機能B",
            "- **概要**: 凍結機能Bを維持する（5秒以内）。",
            "- **入力 / 処理 / 出力**: 固定値を返す。",
            "- **異常系**: 不正入力時は終了コード1を返す。",
            "- **検証条件 (Acceptance Criteria)**: 5秒以内に終了コード0となること。",
            "- **優先度**: Must",
        ]) + "\n",
        encoding="utf-8",
    )
    extra_para = ""
    if include_swp6_style_issue:
        extra_para = (
            "辞書ファイルを構文検証を実行する。"
            "あいうえおかきくけこさしすせそたちつてとなにぬねの"
            "あいうえおかきくけこさしすせそたちつてとなにぬねの"
            "あいうえおかきくけこさしすせそたちつてとなにぬねの"
            "あいうえおかきくけこさしすせそたちつてとなにぬねの"
        )
    (art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").write_text(
        "\n".join([
            "# SWP6 ソフトウェア総合テスト仕様書・報告書",
            "",
            "## 4. テストシナリオと項目詳細（計画）",
            "| テストID | 対象要件 | 対象ユニット | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 | 回帰区分 |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            "| TC-001 | REQ-001 | UNIT-001 | 正常確認 | なし | ok | 終了0 | 自動 | 全自動回帰 |",
            "| TC-002 | REQ-002 | UNIT-002 | 凍結確認 | なし | ok | 終了0 | 自動 | 全自動回帰 |",
            "",
            "## 5. テスト実行結果",
            "| テストID | 検査結果 | 実行日時 | 証跡 |",
            "| :--- | :--- | :--- | :--- |",
            "| TC-001 | Pass | 2026-12-25 | ok |",
            "| TC-002 | Pass | 2026-12-25 | ok |",
            "",
            "## 6. 総合判定",
            "### 6.1 所見",
            extra_para or "全件合格を確認した。",
            "### 6.2 判定",
            "**判定: Pass**",
        ]) + "\n",
        encoding="utf-8",
    )
    (art / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
        "\n".join([
            "# SW205 ソフトウェアアーキテクチャ設計書",
            "",
            "## 3. ソフトウェア構成（静的構造）",
            "#### UNIT-001: 機能Aユニット",
            "- **責務**: 機能Aを提供する。",
            "- **対応要求**: REQ-001",
            "- **公開インターフェース**: run_a() -> int（終了0）",
            "- **依存先**: なし",
            "- **検証条件**: 終了0を返すこと。",
            "",
            "#### UNIT-002: 機能Bユニット",
            "- **責務**: 機能Bを提供する。",
            "- **対応要求**: REQ-002",
            "- **公開インターフェース**: run_b() -> int（終了0）",
            "- **依存先**: なし",
            "- **検証条件**: 終了0を返すこと。",
        ]) + "\n",
        encoding="utf-8",
    )


def _make_sample_eval_cases(path: Path, trials: int = 1, threshold: float = 0.0) -> None:
    """評価ハーネステスト用の最小ケース定義 JSON を作成する。"""
    payload = {
        "cases": [
            {
                "ev_id": "EV-901",
                "tc_id": "TC-901",
                "importance": "Could",
                "trials": max(trials, 3),
                "pass_rate_threshold": max(threshold, 0.6),
                "prompt": "テスト入力プロンプト",
                "required_elements": ["ok"],
                "forbidden_elements": ["ng"],
                "rubric": [
                    {
                        "id": "R1",
                        "criterion": "ok を含む",
                        "pass_rule": "ok が含まれる",
                        "fail_rule": "ok が含まれない",
                    }
                ],
            }
        ]
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


class _StubJudgeBackend:
    """eval_harness テスト用の決定論的スタブバックエンド。"""

    def __init__(self, response_text: str) -> None:
        self.response_text = response_text

    def generate(self, case: dict, trial_index: int) -> str:
        return self.response_text

    def evaluate(self, payload: dict) -> dict:
        passed = "ok" in self.response_text and "ng" not in self.response_text
        return {
            "status": "PASS" if passed else "FAIL",
            "judge_source": "deterministic",
            "score": 1.0 if passed else 0.0,
            "needs_llm_judge": False,
            "rubric_results": [{"id": "R1", "passed": 1 if passed else 0, "reason": "" if passed else "missing ok"}],
            "error_summary": "",
        }


class TestV733Improvements(unittest.TestCase):
    """DADA v7.3.3 マイナ改訂の自動テストスイート（UNIT-010）。"""

    def test_tc001_and_tc002_tests_independent_and_no_fixed_username(self) -> None:
        """TC-001, TC-002 (UNIT-001, UNIT-010 / REQ-001): 実リポジトリ依存・固定ユーザー名断片 0 件を確認する。"""
        # Arrange (準備): 対象テストソースと模擬クリーン/違反リポジトリを用意
        v732_text = (REPO_ROOT / "tests" / "test_v732_improvements.py").read_text(encoding="utf-8")
        home_name = Path.home().name
        dummy_phone = "090-" + "1111-2222"

        # Act (実行): 模擬クリーン案件と PII 混入案件を監査
        with tempfile.TemporaryDirectory() as tmpdir:
            clean_root = Path(tmpdir) / "clean"
            _make_clean_dist_repo(clean_root)
            res_clean = release_audit.audit_repository(clean_root, scope="all")

            dirty_root = Path(tmpdir) / "dirty"
            _make_clean_dist_repo(dirty_root)
            (dirty_root / "src" / "leak.txt").write_text(f"tel={dummy_phone}\n", encoding="utf-8")
            res_dirty = release_audit.audit_repository(dirty_root, scope="all")

        # Assert (検証): 実リポジトリ依存なし・違反検知正常・固定ユーザー名断片 0 件
        self.assertNotIn("audit_repository(REPO_ROOT", v732_text)
        self.assertEqual(res_clean["exit_code"], 0, msg=res_clean["findings"])
        self.assertEqual(res_clean["root"], "<repo-root>")
        self.assertEqual(res_dirty["exit_code"], 1)
        if home_name and len(home_name) >= 3:
            for tf in sorted((REPO_ROOT / "tests").glob("test_*.py")):
                txt = tf.read_text(encoding="utf-8")
                self.assertNotIn(f"Users/{home_name}", txt, msg=tf.name)
                self.assertNotIn(f"Users\\{home_name}", txt, msg=tf.name)

    def test_tc003_and_tc004_bytecode_suppression_and_cache_detection(self) -> None:
        """TC-003, TC-004 (UNIT-003, UNIT-010 / REQ-002): バイトコード抑止記載・子プロセスenv補完・__pycache__厳格検知。"""
        # Arrange (準備): 対象文書パスと模擬リポジトリを用意
        doc_paths = (
            REPO_ROOT / "docs/guidelines/upgrade_guide.md",
            REPO_ROOT / "docs/guidelines/coding_guidelines.md",
            REPO_ROOT / ".agents/skills/programmer/SKILL.md",
            REPO_ROOT / ".agents/skills/code-reviewer/SKILL.md",
            REPO_ROOT / ".agents/skills/test-reviewer/SKILL.md",
        )
        upgrade_text = (REPO_ROOT / "docs/guidelines/upgrade_guide.md").read_text(encoding="utf-8")

        # Act (実行): _run_local_test_cmd の env 補完をモック検証し、__pycache__ 検知を確認
        captured_env: dict = {}

        def _fake_run(cmd, **kwargs):
            captured_env.update(kwargs.get("env") or {})
            return mock.Mock(returncode=0, stdout="Ran 1 test in 0.01s\nOK\n", stderr="")

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "repo"
            _make_clean_dist_repo(root)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
                with mock.patch.object(dada_regression.subprocess, "run", side_effect=_fake_run):
                    dada_regression._run_local_test_cmd(root, "python -m unittest")

            # TC-004: 既存 __pycache__ 残存時は cache_artifact 違反（終了コード 1）
            cache_dir = root / "src" / "__pycache__"
            cache_dir.mkdir(parents=True)
            (cache_dir / "a.pyc").write_bytes(b"\x00\x01")
            res_cache = release_audit.audit_repository(root, scope="all")

        # Assert (検証): 全文書記載・PII対処2案・env自動補完・cache_artifact終了1
        for dp in doc_paths:
            txt = dp.read_text(encoding="utf-8")
            self.assertIn("PYTHONDONTWRITEBYTECODE", txt, msg=str(dp))
            self.assertIn("python -B", txt, msg=str(dp))
        self.assertIn("文字列連結化", upgrade_text)
        self.assertIn("docs/dist/audit_config.json", upgrade_text)
        self.assertEqual(captured_env.get("PYTHONDONTWRITEBYTECODE"), "1")
        self.assertEqual(res_cache["exit_code"], 1)
        self.assertTrue(any(f.get("category") == "cache_artifact" for f in res_cache["findings"]))

    def test_tc005_and_tc006_phase4_includes_swp6_style_and_skip_report(self) -> None:
        """TC-005, TC-006 (UNIT-002 / REQ-003): --phase 4 単独での SWP6 文章品質検出と --skip-report 除外。"""
        # Arrange (準備): 二重ヲ格・長文入り SWP6 と SWP6 なし環境を用意
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            _make_minor_revision_repo(root, include_swp6_style_issue=True)
            swp6_path = root / "docs" / "artifacts" / "SWP6_ソフトウェア総合テスト仕様書・報告書.md"

            empty_root = Path(tmpdir) / "no_swp6"
            _make_minor_revision_repo(empty_root, include_swp6_style_issue=False)
            (empty_root / "docs" / "artifacts" / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").unlink()

            # Act (実行): --phase 4 単独 / --input SWP6 / --skip-report / SWP6 不在
            res_p4 = dada_verify.run_verification(root, phase="4", decision1="off", reuse_cache=False, no_report=True)
            res_in = dada_verify.run_verification(
                root, phase="4", input_path=swp6_path, profile="swp6", decision1="off", reuse_cache=False, no_report=True
            )
            res_skip = dada_verify.run_verification(
                root, phase="4", skip_report=True, decision1="off", reuse_cache=False, no_report=True
            )
            res_no_swp6 = dada_verify.run_verification(
                empty_root, phase="4", decision1="off", reuse_cache=False, no_report=True
            )
            res_no_swp6_skip = dada_verify.run_verification(
                empty_root, phase="4", skip_report=True, decision1="off", reuse_cache=False, no_report=True
            )

        # Assert (検証): 該当指摘数が一致し、--skip-report では除外、SWP6 不在でも文章品質例外停止しない
        p4_style = [f for f in res_p4["findings"] if f.get("source") in ("asdoq_lint", "style_check")]
        in_style = [f for f in res_in["findings"] if f.get("source") in ("asdoq_lint", "style_check")]
        skip_style = [f for f in res_skip["findings"] if f.get("source") in ("asdoq_lint", "style_check")]
        no_swp6_style = [f for f in res_no_swp6["findings"] if f.get("source") in ("asdoq_lint", "style_check")]
        self.assertGreaterEqual(len(p4_style), 1)
        self.assertEqual(len(p4_style), len(in_style))
        self.assertEqual(len(skip_style), 0)
        self.assertEqual(len(no_swp6_style), 0)
        self.assertEqual(res_skip["exit_code"], 0)
        self.assertEqual(res_no_swp6_skip["exit_code"], 0)
        prog_txt = (REPO_ROOT / ".agents/skills/programmer/SKILL.md").read_text(encoding="utf-8")
        tr_txt = (REPO_ROOT / ".agents/skills/test-reviewer/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("--phase 4 --decision auto", prog_txt)
        self.assertIn("--phase 4 --decision auto", tr_txt)

    def test_tc007_and_tc008_changed_ids_auto_and_errors(self) -> None:
        """TC-007, TC-008 (UNIT-002 / REQ-004): --changed-ids auto の抽出・併用マージ・凍結外検知・エラー停止。"""
        # Arrange (準備): ベースライン付き模擬案件で REQ-001 + UNIT-001 を更新
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "minor"
            _make_minor_revision_repo(root)
            dada_regression.create_snapshot(root, version="1.0")

            sw105 = root / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md"
            sw105.write_text(
                sw105.read_text(encoding="utf-8").replace("10秒以内", "8秒以内"),
                encoding="utf-8",
            )
            sw205 = root / "docs" / "artifacts" / "SW205_ソフトウェアアーキテクチャ設計書.md"
            sw205.write_text(
                sw205.read_text(encoding="utf-8").replace("機能Aを提供する。", "高速機能Aを提供する（8秒以内）。"),
                encoding="utf-8",
            )
            summary = root / "docs" / "process" / "last_phase_summary.md"
            summary.write_text("- **変更セット**: `REQ-001`（参考範囲: REQ-002〜REQ-009 は非展開）\n", encoding="utf-8")

            # Act (実行): (1) 明示 REQ-001、(2) auto、(3) auto+明示併用、(4) 未指定DOC-DEGRADEヒント
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_req = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--changed-ids", "REQ-001",
                    "--decision", "off", "--no-cache", "--no-report",
                ])
                rc_auto = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--changed-ids", "auto",
                    "--decision", "off", "--no-cache", "--no-report",
                ])
                rc_merge = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--changed-ids", "auto", "REQ-001",
                    "--decision", "off", "--no-cache", "--no-report",
                ])
            # ヒント確認（未指定時は High=1 で終了 1 かつ notes にヒント出力）
            res_hint = dada_verify.run_verification(
                root, phase="4", decision1="off", reuse_cache=False, no_report=True
            )

            # 範囲表記非展開の直接検証: REQ-002〜REQ-009 を含む行のまま凍結対象 REQ-002 を改変すると終了コード 1
            orig_sw105 = sw105.read_text(encoding="utf-8")
            sw105.write_text(
                orig_sw105.replace("凍結機能Bを維持する（5秒以内）。", "凍結機能Bを無断改変（5秒以内）。"),
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_range_no_expand = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--changed-ids", "auto",
                    "--decision", "off", "--no-cache", "--no-report",
                ])
            sw105.write_text(orig_sw105, encoding="utf-8")

            # 凍結外 UNIT-002 改変でも終了コード 1
            summary.write_text("- **変更セット**: `REQ-001`（対象外）\n", encoding="utf-8")
            sw205.write_text(
                sw205.read_text(encoding="utf-8").replace("機能Bを提供する。", "凍結違反改変B。"),
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_freeze = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--changed-ids", "auto",
                    "--decision", "off", "--no-cache", "--no-report",
                ])

            # サマリー不在・有効 ID 0 件時は終了コード 2
            summary.write_text("- **変更セット**: 対象外\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_empty = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--changed-ids", "auto",
                    "--decision", "off", "--no-cache", "--no-report",
                ])
            summary.unlink()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_missing = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--changed-ids", "auto",
                    "--decision", "off", "--no-cache", "--no-report",
                ])

        # Assert (検証): 全ケースの終了コードとヒント・ガイド記載を確認
        self.assertEqual(rc_req, 0)
        self.assertEqual(rc_auto, 0)
        self.assertEqual(rc_merge, 0)
        self.assertEqual(res_hint["exit_code"], 1)
        self.assertIn("--changed-ids auto", res_hint["report_markdown"])
        self.assertEqual(rc_range_no_expand, 1)
        self.assertEqual(rc_freeze, 1)
        self.assertEqual(rc_empty, 2)
        self.assertEqual(rc_missing, 2)
        rev_txt = (REPO_ROOT / "docs/guidelines/revision_guide.md").read_text(encoding="utf-8")
        self.assertIn("--changed-ids auto", rev_txt)

    def test_tc009_and_tc010_dada_version_and_release_exclusion(self) -> None:
        """TC-009, TC-010 (UNIT-002, UNIT-005 / REQ-005): --version 表示・不在/空時 unknown・配布ZIP除外。"""
        # Arrange (準備): 正常ルート・不在ルート・空ファイルルートを用意
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            clean_root = base / "proj"
            _make_clean_dist_repo(clean_root)
            out_zip = base / "app_v1.0.0.zip"

            missing_root = base / "missing_ver"
            missing_root.mkdir()
            empty_root = base / "empty_ver"
            (empty_root / ".agents").mkdir(parents=True)
            (empty_root / ".agents" / "DADA_VERSION").write_text("\n", encoding="utf-8")

            # Act (実行): --version 各ケースと package_release.py 実行
            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                rc_ok = dada_verify.main(["--root", str(REPO_ROOT), "--version"])
            buf_miss = io.StringIO()
            with redirect_stdout(buf_miss):
                rc_miss = dada_verify.main(["--root", str(missing_root), "--version"])
            buf_empty = io.StringIO()
            with redirect_stdout(buf_empty):
                rc_empty = dada_verify.main(["--root", str(empty_root), "--version"])

            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_pkg = package_release.main(["--root", str(clean_root), "--output", str(out_zip)])
            with zipfile.ZipFile(out_zip, "r") as zf:
                names = zf.namelist()

        # Assert (検証): 版数表示・unknown安全応答・ZIP非混入
        self.assertEqual(rc_ok, 0)
        self.assertRegex(buf_ok.getvalue().strip(), r"^DADAProcess v\d+\.\d+\.\d+$")
        self.assertEqual(rc_miss, 0)
        self.assertEqual(buf_miss.getvalue().strip(), "DADAProcess vunknown")
        self.assertEqual(rc_empty, 0)
        self.assertEqual(buf_empty.getvalue().strip(), "DADAProcess vunknown")
        self.assertEqual(rc_pkg, 0)
        self.assertNotIn(".agents/DADA_VERSION", names)

    def test_tc012_mid_model_patterns_and_manual_template(self) -> None:
        """TC-012 (UNIT-008 / REQ-006): 中水準5パターン・マニュアル第2章推奨目安・禁止モデル名0件。"""
        # Arrange / Act (準備・実行): 対象3文書を読込
        adp = (REPO_ROOT / "docs/guidelines/agent_design_principles.md").read_text(encoding="utf-8")
        addon = (REPO_ROOT / "docs/guidelines/agent_def_phase_addon.md").read_text(encoding="utf-8")
        manual = (REPO_ROOT / "docs/templates/dist/USER_MANUAL_TEMPLATE.md").read_text(encoding="utf-8")

        # Assert (検証): 5パターン要点・推奨目安・禁止モデル名0件
        for kw in ("直書き", "中間 JSON", "SHA-256", "座標グリッド", "入口自動補完"):
            self.assertIn(kw, adp)
        self.assertIn("第 5.1 節の 5 パターン", addon)
        self.assertIn("AI モデル・思考水準の推奨目安", manual)
        for txt in (adp, addon, manual):
            self.assertIsNone(FORBIDDEN_MODEL_RE.search(txt))

    def test_tc013_and_tc014_eval_harness_preserves_remediation_rows(self) -> None:
        """TC-013, TC-014 (UNIT-004 / REQ-007): 未達履歴の非破壊保持・重複抑止・不在/節欠落時継続。"""
        # Arrange (準備): 既存履歴行を持つ eval_report.md とケース定義を作成
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            cases_file = base / "eval_cases.json"
            _make_sample_eval_cases(cases_file)
            logs_dir = base / "eval_logs"
            work_dir = base / "eval_work"
            report_file = base / "eval_report.md"

            old_row = "| EV-009 | 指示不足 | ①指示の具体化 | 100% |"
            report_file.write_text(
                "# 評価セット実行結果\n\n## 未達への対応記録\n\n"
                "| 評価ID | 未達の原因 | 対応 | 再実行後の合格率 |\n"
                "| :--- | :--- | :--- | :--- |\n"
                f"{old_row}\n",
                encoding="utf-8",
            )

            # Act (実行): (1) 全Pass再実行、(2) 未達発生再実行（重複なし）、(3) 節欠落ファイル
            res_pass = eval_harness.run_eval(
                cases_path=cases_file, logs_dir=logs_dir, work_dir=work_dir,
                report_path=report_file, judge_backend=_StubJudgeBackend("ok result"),
            )
            after_pass = report_file.read_text(encoding="utf-8")

            res_fail = eval_harness.run_eval(
                cases_path=cases_file, logs_dir=logs_dir, work_dir=work_dir,
                report_path=report_file, judge_backend=_StubJudgeBackend("ng result"),
            )
            after_fail_1 = report_file.read_text(encoding="utf-8")
            eval_harness.run_eval(
                cases_path=cases_file, logs_dir=logs_dir, work_dir=work_dir,
                report_path=report_file, judge_backend=_StubJudgeBackend("ng result"),
            )
            after_fail_2 = report_file.read_text(encoding="utf-8")

            # 不在・節欠落時
            fresh_report = base / "fresh_report.md"
            res_fresh = eval_harness.run_eval(
                cases_path=cases_file, logs_dir=base / "l2", work_dir=base / "w2",
                report_path=fresh_report, judge_backend=_StubJudgeBackend("ok result"),
            )
            nosec_report = base / "nosec.md"
            nosec_report.write_text("# 古いレポート\n", encoding="utf-8")
            res_nosec = eval_harness.run_eval(
                cases_path=cases_file, logs_dir=base / "l3", work_dir=base / "w3",
                report_path=nosec_report, judge_backend=_StubJudgeBackend("ok result"),
            )

        # Assert (検証): 履歴保持・新規未達重複なし・（なし）除外・不在/節欠落継続
        rem_section = after_pass.split("## 未達への対応記録", 1)[1]
        self.assertEqual(res_pass["exit_code"], 0)
        self.assertIn(old_row, rem_section)
        self.assertNotIn("| （なし） |", rem_section)
        self.assertEqual(res_fail["exit_code"], 1)
        self.assertIn(old_row, after_fail_1)
        self.assertEqual(after_fail_1.count("| EV-901 |"), after_fail_2.count("| EV-901 |"))
        self.assertEqual(res_fresh["exit_code"], 0)
        self.assertEqual(res_nosec["exit_code"], 0)
        addon_txt = (REPO_ROOT / "docs/guidelines/agent_def_phase_addon.md").read_text(encoding="utf-8")
        self.assertIn("永続保存義務", addon_txt)
        self.assertIn("同義表現", addon_txt)

    def test_tc016_version_hardcode_and_parallel_review_guards(self) -> None:
        """TC-016 (UNIT-006, UNIT-007 / REQ-008): 版数固定自壊防止と確定前並列禁止ガードの文書記載確認。"""
        # Arrange / Act / Assert: AC1(2文書)とAC2(4文書)を検証
        for rel in ("docs/guidelines/coding_guidelines.md", "docs/guidelines/revision_guide.md"):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("版数固定テスト自壊防止", txt, msg=rel)
        for rel in (
            ".agents/skills/dada-process/SKILL.md",
            ".agents/skills/code-reviewer/SKILL.md",
            "docs/guidelines/model_allocation_guide.md",
            "docs/guidelines/antigravity_adapter.md",
        ):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("check_report.md", txt, msg=rel)
            self.assertIn("並列", txt, msg=rel)

    def test_tc017_and_tc018_package_release_version_sync_warnings(self) -> None:
        """TC-017, TC-018 (UNIT-005 / REQ-009): 旧版数残留[WARN]・履歴共存無警告・cfg.output・読込不能スキップ。"""
        # Arrange (準備): 模擬配布リポジトリを用意
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            r_old = base / "old"
            _make_clean_dist_repo(r_old)
            (r_old / "docs" / "dist" / "README_DIST.md").write_text("# App v2.2.0\n", encoding="utf-8")
            (r_old / "site").mkdir()
            (r_old / "site" / "index.html").write_text("<h1>App v2.3.0 (prev v2.2.0)</h1>\n", encoding="utf-8")

            r_bad_utf8 = base / "bad_utf8"
            _make_clean_dist_repo(r_bad_utf8)
            (r_bad_utf8 / "docs" / "dist" / "README_DIST.md").write_bytes(b"\xff\xfe\x00bad")

            # Act (実行): (1) 旧版のみ、(2) 版数なしZIP、(3) cfg.output抽出、(4) 不正UTF-8
            t0 = time.perf_counter()
            warns_old = package_release._check_version_sync_warnings(r_old, base / "app_v2.3.0.zip", {})
            elapsed = time.perf_counter() - t0
            warns_no_ver = package_release._check_version_sync_warnings(r_old, base / "app_latest.zip", {})
            warns_cfg = package_release._check_version_sync_warnings(
                r_old, base / "app_latest.zip", {"output": "dist/app_v2.3.0.zip"}
            )
            warns_bad = package_release._check_version_sync_warnings(r_bad_utf8, base / "app_v2.3.0.zip", {})

        # Assert (検証): 旧版のみ1件警告・履歴共存無警告・0.1秒未満・読込不能スキップ
        self.assertEqual(len(warns_old), 1, msg=warns_old)
        self.assertIn("docs/dist/README_DIST.md", warns_old[0])
        self.assertLess(elapsed, 0.1)
        self.assertEqual(warns_no_ver, [])
        self.assertEqual(len(warns_cfg), 1)
        self.assertEqual(warns_bad, [])
        dg_txt = (REPO_ROOT / "docs/guidelines/agent_distribution_guide.md").read_text(encoding="utf-8")
        self.assertIn("最小 5 ファイル転送チェックリスト", dg_txt)
        self.assertIn("office_io.py inspect", dg_txt)

    def test_tc020_and_tc023_worktree_notes_and_no_real_home_path(self) -> None:
        """TC-020, TC-023 (UNIT-007, UNIT-009 / REQ-010): Worktree補足記載と個人ホーム絶対パス0件。"""
        # Arrange / Act / Assert: 2ガイドを検証
        for rel in ("docs/guidelines/upgrade_guide.md", "docs/guidelines/agent_distribution_guide.md"):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("warning_unavailable", txt, msg=rel)
            self.assertIn("git -C", txt, msg=rel)
            self.assertIn("スクラッチ領域", txt, msg=rel)
            self.assertIsNone(REAL_HOME_ABS_RE.search(txt), msg=rel)


if __name__ == "__main__":
    unittest.main()
