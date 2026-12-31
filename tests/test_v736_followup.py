#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v736_followup.py
バージョン番号：1.0.0
作成日：2026-12-31
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAProcess v7.3.6 追補開発（GitHub Issue #18〜#27 および提案 A〜D）の
    全自動テストスイート（TC-036〜TC-046）。
    安全アップグレード CLI、証拠バンドル tests/app/ 自動探索・厳格判定、
    TM101 引き継ぎ保護・実突合、ハブユニット自動圧縮・上限ダイジェスト切替、
    Phase 2 TM101 スキップ・解決済 TBD 除外・未完了時制 8 語・5 除外ガード・状態ファイル検査、
    RULE-606 マスキング、コアスキル軽量化、大型ガイド冒頭目次、文書同期を決定論的に検証する。
対応機能ID（トレーサビリティ）：
    v7.3.6: UNIT-017〜UNIT-022 (REQ-016〜REQ-021) / TC-036〜TC-046
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import asdoq_lint  # noqa: E402
import dada_check  # noqa: E402
import dada_impact  # noqa: E402
import dada_sync  # noqa: E402
import dada_upgrade  # noqa: E402
import dada_verify  # noqa: E402
import export_skillset  # noqa: E402
import setup_adapter  # noqa: E402

FORBIDDEN_MODEL_ID_PATTERN = re.compile(
    r"\b(?:gemini-[234]|gpt-[345]|o1-|o3-|claude-[234]|sonnet|opus|haiku)\b",
    re.IGNORECASE,
)


def _write_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _make_source_dada_tree(src: Path) -> None:
    """dada_upgrade.py テスト用の最小新版 DADA 構成を作成する。"""
    _write_text(src / ".agents" / "AGENTS.md", "# AGENTS vNew\n")
    _write_text(src / ".agents" / "DADA_VERSION", "7.3.6\n")
    _write_text(src / "docs" / "process" / "phase5_evaluation_guide.md", "# Phase 5 vNew\n")
    _write_text(src / "docs" / "process" / "last_phase_summary.md", "# Should NOT overwrite\n")
    _write_text(src / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md", "# Should NOT overwrite\n")
    _write_text(src / "tools" / "dada_upgrade.py", "# upgrade tool vNew\n")
    _write_text(src / "tools" / "README.md", "# tools README vNew\n")
    _write_text(src / "tools" / "__pycache__" / "dada_upgrade.cpython-315.pyc", "bin")
    _write_text(src / "tools" / "junk.pyc", "bin")
    _write_text(src / ".agents" / "skills" / "dada-process" / "SKILL.md", "# dada-process vNew\n")
    _write_text(src / ".agents" / "skills" / "dada-process" / "__pycache__" / "a.pyc", "bin")
    _write_text(src / "docs" / "guidelines" / "coding_guidelines.md", "# coding vNew\n")
    _write_text(src / "docs" / "guidelines" / "upgrade_guide.md", "# upgrade vNew\n")
    _write_text(src / "docs" / "templates" / "TM101_トレーサビリティマトリクス.md", "# TM101 vNew\n")
    _write_text(src / "docs" / "examples" / "prompts_usage.md", "# prompts vNew\n")
    _write_text(src / "README.md", "# Template README\n")
    _write_text(src / "LICENSE", "Template LICENSE\n")
    _write_text(src / "src" / "main.py", "# template src\n")
    _write_text(src / "tests" / "test_tpl.py", "# template test\n")


def _make_target_project(dst: Path) -> None:
    """dada_upgrade.py テスト用の既存案件ディレクトリを作成する。"""
    _write_text(dst / "README.md", "# My App README\n")
    _write_text(dst / "LICENSE", "My App LICENSE\n")
    _write_text(dst / "src" / "main.py", "# My App src\n")
    _write_text(dst / "tests" / "app" / "test_app.py", "# My App test\n")
    _write_text(dst / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md", "# My App SW105\n")
    _write_text(dst / "docs" / "process" / "last_phase_summary.md", "# My App summary\n")
    _write_text(dst / "docs" / "process" / "phase5_evaluation_guide.md", "# Phase 5 vOld\n")
    _write_text(dst / "docs" / "guidelines" / "coding_guidelines.md", "# coding vOld + custom\n")
    _write_text(dst / "docs" / "guidelines" / "old_obsolete.md", "# stale file\n")
    _write_text(
        dst / ".gitignore",
        "docs/process/.verify_cache.json\n"
        "docs/process/check_report.md\n"
        "docs/process/agent_def_check_report.md\n"
        "docs/process/.style_snapshots/\n",
    )


def _make_minimal_project_docs(
    root: Path,
    *,
    swp6_extra_po_hs: str = "| H-01 | 画面確認 |\n",
    tm101_text: str | None = None,
    swp6_p4_filled: bool = True,
    swp6_header_status: str = "報告書承認済（v2.5）",
    swp6_body_inject: str = "",
) -> None:
    """テスト用の最小 SW105 / SWP6 / SW205 / TM101 を一時ディレクトリへ作成する。"""
    art = root / "docs" / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    _write_text(
        art / "SW105_ソフトウェア要求仕様書.md",
        "# SW105 ソフトウェア要求仕様書\n\n"
        "- **版数**: 1.5\n\n"
        "## 4. 機能要求\n\n"
        "#### REQ-001: 基本要求\n"
        "- **概要**: 基本機能を提供する。\n"
        "- **入力 / 処理 / 出力**: 入力 X を処理して出力 Y を返す。\n"
        "- **異常系**: 不正入力時は終了コード 2 を返す。\n"
        "- **検証条件 (Acceptance Criteria)**: 終了コード 0 を返す。\n"
        "- **優先度**: Must\n",
    )
    p4_row = "| TC-001 | 2026-12-31 | Pass | OK | エラー 0 件 |" if swp6_p4_filled else "| TC-001 | | | | |"
    p4_judge = "**判定: Pass**" if swp6_p4_filled else "判定: （3.1の合否判定基準に基づく。AIが記入する）"
    _write_text(
        art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md",
        "# SWP6 ソフトウェア総合テスト仕様書・報告書\n\n"
        "- **版数**: 2.5\n"
        f"- **承認状態**: {swp6_header_status}\n\n"
        "## 1. テストの概要と目的\n\n"
        f"{swp6_body_inject}\n"
        "## 3. テスト方針\n\n"
        "### 3.3 評価方針と PO 連携\n\n"
        "| 項目 | 確認内容（主観・実機・承認観点） |\n"
        "| :--- | :--- |\n"
        f"{swp6_extra_po_hs}\n"
        "## 4. テストシナリオと項目詳細\n\n"
        "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        "| TC-001 | REQ-001 | 正常系 | 起動済 | X | Y | 自動 |\n\n"
        "## 5. テスト実行結果\n\n"
        "### 5.1 実行環境の記録\n\n- OS: Test\n\n"
        "### 5.2 結果詳細\n\n"
        "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        f"{p4_row}\n\n"
        "## 6. 総合判定と不具合報告\n\n"
        "### 6.2 総合判定\n\n"
        f"{p4_judge}\n",
    )
    _write_text(
        art / "SW205_ソフトウェアアーキテクチャ設計書.md",
        "# SW205 ソフトウェアアーキテクチャ設計書\n\n"
        "- **版数**: 1.5\n\n"
        "## 3. 機能ユニット\n\n"
        "#### UNIT-001: 基本ユニット\n"
        "- **責務**: 基本処理。\n"
        "- **レイヤー**: プログラム\n"
        "- **成果物パス**: `src/main.py`\n"
        "- **対応要求**: `REQ-001`\n"
        "- **公開インターフェース**: 関数 `run()`。\n"
        "- **依存先**: なし\n"
        "- **検証条件**: 終了コード 0。\n",
    )
    if tm101_text is not None:
        _write_text(art / "TM101_トレーサビリティマトリクス.md", tm101_text)


class TestV736Followup(unittest.TestCase):
    """v7.3.6 追補（UNIT-017〜UNIT-022 / TC-036〜TC-046）の統合テスト。"""

    def test_tc036_tc037_dada_upgrade_setup_adapter_and_guide_sync(self) -> None:
        """TC-036 / TC-037: dada_upgrade.py 安全ガード・setup_adapter 推奨警告・ガイド/配布同期。"""
        # Arrange (準備)
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = base / "src_dada"
            dst = base / "dst_proj"
            _make_source_dada_tree(src)
            _make_target_project(dst)

            # Act (実行) - 既定実行は非破壊ドライラン（保護対象拒否・独自追記スキップありのため exit 1）
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_default = dada_upgrade.main(["--from", str(src), "--to", str(dst), "--summary"])
            # Assert (検証)
            self.assertEqual(rc_default, 1)
            self.assertIn("DRY-RUN" if "DRY-RUN" in buf.getvalue() else "WARN", buf.getvalue())
            # 非破壊確認: phase5_evaluation_guide.md はまだ vOld
            self.assertEqual(
                (dst / "docs" / "process" / "phase5_evaluation_guide.md").read_text(encoding="utf-8"),
                "# Phase 5 vOld\n",
            )
            # --dry-run 明示でも非破壊
            with contextlib.redirect_stdout(io.StringIO()):
                rc_dry = dada_upgrade.main(["--from", str(src), "--to", str(dst), "--apply", "--dry-run", "--summary"])
            self.assertEqual(rc_dry, 1)
            self.assertEqual(
                (dst / "docs" / "process" / "phase5_evaluation_guide.md").read_text(encoding="utf-8"),
                "# Phase 5 vOld\n",
            )

            # --apply --sync-gitignore: 非保護更新・phase5 例外更新・保護対象不変・キャッシュ除外・stale 非削除
            res_apply = dada_upgrade.run_upgrade(src, dst, apply=True, sync_gitignore=True)
            self.assertEqual(res_apply["exit_code"], 1)  # 保護拒否 + coding_guidelines スキップ警告
            self.assertEqual(
                (dst / "docs" / "process" / "phase5_evaluation_guide.md").read_text(encoding="utf-8"),
                "# Phase 5 vNew\n",
            )
            self.assertEqual((dst / "README.md").read_text(encoding="utf-8"), "# My App README\n")
            self.assertEqual((dst / "LICENSE").read_text(encoding="utf-8"), "My App LICENSE\n")
            self.assertEqual((dst / "src" / "main.py").read_text(encoding="utf-8"), "# My App src\n")
            self.assertEqual(
                (dst / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md").read_text(encoding="utf-8"),
                "# My App SW105\n",
            )
            self.assertEqual(
                (dst / "docs" / "process" / "last_phase_summary.md").read_text(encoding="utf-8"),
                "# My App summary\n",
            )
            # __pycache__ / *.pyc はコピーしない
            self.assertFalse((dst / "tools" / "__pycache__").exists())
            self.assertFalse((dst / "tools" / "junk.pyc").exists())
            self.assertFalse((dst / ".agents" / "skills" / "dada-process" / "__pycache__").exists())
            # 独自追記ガード: --force なしはスキップ
            self.assertIn("docs/guidelines/coding_guidelines.md", res_apply["skipped_custom"])
            self.assertEqual(
                (dst / "docs" / "guidelines" / "coding_guidelines.md").read_text(encoding="utf-8"),
                "# coding vOld + custom\n",
            )
            # stale file は自動削除せずレポート提示のみ
            self.assertIn("docs/guidelines/old_obsolete.md", res_apply["stale_files"])
            self.assertTrue((dst / "docs" / "guidelines" / "old_obsolete.md").is_file())
            # .gitignore 既存行を保ち不足項目のみ追記
            gi_txt = (dst / ".gitignore").read_text(encoding="utf-8")
            self.assertIn("docs/process/phase4_evidence.json", gi_txt)
            self.assertIn("docs/process/change_packet.md", gi_txt)
            self.assertIn("/dist/", gi_txt)
            self.assertIn("docs/process/.verify_cache.json", gi_txt)

            # --force 指定時は coding_guidelines.md を上書き
            res_force = dada_upgrade.run_upgrade(src, dst, apply=True, force=True, sync_gitignore=True)
            self.assertEqual(
                (dst / "docs" / "guidelines" / "coding_guidelines.md").read_text(encoding="utf-8"),
                "# coding vNew\n",
            )
            self.assertEqual(res_force["skipped_custom"], [])
            # 保護対象を含まない extra_targets なし、かつ独自追記なしなら exit 0（stale file ありでも 0）
            self.assertTrue(dada_upgrade.is_protected_path("docs/artifacts/SW105_ソフトウェア要求仕様書.md"))
            self.assertFalse(dada_upgrade.is_protected_path("docs/process/phase5_evaluation_guide.md"))
            # B-ADD-001 回帰: .env 系・./ 接頭辞・.. 相対脱出・絶対パスを確実に物理拒否する
            for must_protect in (
                ".env",
                ".env.local",
                ".env.production",
                "./.env",
                "a/../docs/artifacts/SW105.md",
                "../outside.txt",
                "/etc/passwd",
            ):
                self.assertTrue(dada_upgrade.is_protected_path(must_protect), msg=must_protect)
            self.assertFalse(dada_upgrade.is_protected_path(".env.example"))

            # コピー元が純粋非保護のみなら stale file があっても exit 0
            pure_src = base / "pure_src"
            _write_text(pure_src / "docs" / "guidelines" / "upgrade_guide.md", "# up\n")
            res_pure = dada_upgrade.run_upgrade(pure_src, dst, apply=False)
            self.assertEqual(res_pure["exit_code"], 0)
            self.assertIn("docs/guidelines/old_obsolete.md", res_pure["stale_files"])

            # --from 不在 -> exit 2
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(dada_upgrade.main(["--from", str(base / "missing"), "--to", str(dst)]), 2)

            # setup_adapter.py check: 推奨 2 項目欠落時は既定 WARN (exit 0)、--strict-gitignore は exit 1
            dst_sa = base / "dst_sa"
            _write_text(
                dst_sa / ".gitignore",
                "docs/process/.verify_cache.json\n"
                "docs/process/check_report.md\n"
                "docs/process/agent_def_check_report.md\n"
                "docs/process/.style_snapshots/\n",
            )
            out_warn = io.StringIO()
            with contextlib.redirect_stdout(out_warn):
                rc_sa_warn = setup_adapter.main(["check", "--root", str(dst_sa)])
            self.assertEqual(rc_sa_warn, 0)
            self.assertIn("[WARN]", out_warn.getvalue())
            out_strict = io.StringIO()
            with contextlib.redirect_stdout(out_strict):
                rc_sa_strict = setup_adapter.main(["check", "--root", str(dst_sa), "--strict-gitignore"])
            self.assertEqual(rc_sa_strict, 1)

        # upgrade_guide.md & export_skillset.py & test_export_skillset.py 同期確認
        ug = (REPO_ROOT / "docs/guidelines/upgrade_guide.md").read_text(encoding="utf-8")
        self.assertIn("10 項目（機械生成物 6＋隔離・作業 3＋配布 ZIP 1）", ug)
        self.assertIn("DADA 標準ツール 19 ファイル", ug)
        self.assertIn("導入先案件向け検証", ug)
        self.assertIn("DADA 本体保守向け検証", ug)
        self.assertIn("tests/ → tests/app/", ug)
        self.assertIn("dada_sync.py tm101 --root . --check", ug)
        self.assertIn("tools/dada_upgrade.py", export_skillset.SKILLSETS["dada-core"]["paths"])
        self.assertIn(
            "tools/dada_upgrade.py",
            (REPO_ROOT / "tests/test_export_skillset.py").read_text(encoding="utf-8"),
        )

    def test_tc038_tc039_evidence_auto_discover_pythonpath_and_strict_verify(self) -> None:
        """TC-038 / TC-039: tests/app/ 自動探索・src/ PYTHONPATH 前置・失敗/0件 WARN & NG。"""
        # Arrange (準備)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_minimal_project_docs(root, swp6_p4_filled=True)
            _write_text(root / "src" / "my_helper.py", "VALUE = 42\n")
            _write_text(
                root / "tests" / "app" / "test_app.py",
                "import os, unittest\n"
                "import my_helper\n"
                "class T(unittest.TestCase):\n"
                "    def test_ok(self):\n"
                "        self.assertEqual(my_helper.VALUE, 42)\n"
                "        self.assertIn('existing_pp_marker', os.environ.get('PYTHONPATH', ''))\n",
            )
            # Act (実行)
            with mock.patch.dict(os.environ, {"PYTHONPATH": "existing_pp_marker"}):
                payload = dada_verify.emit_evidence_bundle(root)
            # Assert (検証)
            self.assertIn("tests/app", payload["test_cmd"])
            self.assertEqual(payload["test_result"]["exit_code"], 0)
            self.assertEqual(payload["test_result"]["ran"], 1)
            self.assertNotIn("warning", payload["test_result"])
            rc_ok, _msg_ok = dada_verify.verify_evidence_bundle(root)
            self.assertEqual(rc_ok, 0)

            # tests/test_*.py が存在する場合は既定 tests が維持される
            _write_text(root / "tests" / "test_root_dummy.py", "import unittest\n")
            self.assertEqual(dada_verify._detect_default_test_cmd(root), "python -B -m unittest discover -s tests")

            # 0 件実行 -> test_result.warning & verify_evidence_bundle exit 1
            empty_root = Path(td) / "empty"
            _make_minimal_project_docs(empty_root, swp6_p4_filled=True)
            payload_zero = dada_verify.emit_evidence_bundle(
                empty_root, test_cmd=f"{sys.executable} -B -c \"print('no tests')\""
            )
            self.assertEqual(payload_zero["test_result"]["ran"], 0)
            self.assertIn("warning", payload_zero["test_result"])
            rc_zero, msg_zero = dada_verify.verify_evidence_bundle(empty_root)
            self.assertEqual(rc_zero, 1)
            self.assertIn("ran=0", msg_zero)

            # テスト失敗 -> exit_code != 0, warning, verify_evidence_bundle exit 1
            fail_root = Path(td) / "fail"
            _make_minimal_project_docs(fail_root, swp6_p4_filled=True)
            payload_fail = dada_verify.emit_evidence_bundle(
                fail_root, test_cmd=f"{sys.executable} -B -c \"import sys; sys.exit(1)\""
            )
            self.assertNotEqual(payload_fail["test_result"]["exit_code"], 0)
            self.assertIn("warning", payload_fail["test_result"])
            rc_fail, msg_fail = dada_verify.verify_evidence_bundle(fail_root)
            self.assertEqual(rc_fail, 1)
            self.assertIn("test_exit=1", msg_fail)

    def test_tc040_tc041_tm101_preserve_match_and_hub_compression(self) -> None:
        """TC-040 / TC-041: TM101 Phase 5連携/H-XX保護・実突合・旧版数警告・ハブ圧縮/上限切替。"""
        # Arrange (準備)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tm_existing = (
                "# TM101\n\n"
                "| 要求ID (SW105) | 要求概要 | 設計ユニットID (SW205) | テストID (SWP6) | Phase 5連携 | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| REQ-001 | 基本 | UNIT-001 | TC-001 | H-01 | Phase 4 実施済 / 関連 H-02 / SW105 v1.0 参照 |\n"
            )
            _make_minimal_project_docs(
                root,
                swp6_extra_po_hs="| H-01 | 画面 |\n| H-02 | 音 |\n",
                tm101_text=tm_existing,
            )
            # Act (実行)
            res_match = dada_sync.sync_tm101(root, changed_ids={"REQ-001"})
            # Assert (検証)
            self.assertEqual(res_match["exit_code"], 0)
            txt = str(res_match["content"])
            self.assertIn("H-01, H-02", txt)
            self.assertIn("- [x] すべての Phase 5 連携ID（`H-XX`）が `SWP6` 3.3節 PO連携サブ表と一致している", txt)
            self.assertIn("SW105 v1.0 参照", txt)  # 非破壊保持
            self.assertTrue(any("旧版数" in w for w in res_match["warnings"]))

            # H-XX 不一致時は [ ]
            _write_text(
                root / "docs" / "artifacts" / "SWP6_ソフトウェア総合テスト仕様書・報告書.md",
                (root / "docs" / "artifacts" / "SWP6_ソフトウェア総合テスト仕様書・報告書.md")
                .read_text(encoding="utf-8")
                .replace("| H-02 | 音 |\n", "| H-02 | 音 |\n| H-03 | 未紐付 |\n"),
            )
            res_miss = dada_sync.sync_tm101(root)
            self.assertIn("- [ ] すべての Phase 5 連携ID（`H-XX`）が `SWP6` 3.3節 PO連携サブ表と一致している", str(res_miss["content"]))

        # SHARED_GOV_PATTERNS の TM101 一致
        self.assertTrue(dada_impact.is_shared_governance_file("docs/artifacts/TM101_トレーサビリティマトリクス.md"))

        # ハブユニット圧縮 & --depth all & --hub-threshold & --max-bytes
        with tempfile.TemporaryDirectory() as td:
            hroot = Path(td)
            art = hroot / "docs" / "artifacts"
            reqs_md = []
            units_md = []
            tcs_md = []
            for i in range(1, 6):
                reqs_md.append(
                    f"#### REQ-00{i}: 要求 {i}\n"
                    f"- **概要**: 要求 {i} の詳細説明。" + ("あ" * 80) + "\n"
                    f"- **優先度**: Must\n"
                )
                tcs_md.append(f"| TC-00{i} | REQ-00{i} | 正常系 {i} | 前提 | 入力 | 出力 | 自動 |")
            units_md.append(
                "#### UNIT-001: ハブ共通ユニット\n"
                "- **責務**: 全要求に共通の基盤。\n"
                "- **成果物パス**: `tools/hub.py`\n"
                "- **対応要求**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`\n"
                "- **依存先**: なし\n"
            )
            for i in range(2, 6):
                units_md.append(
                    f"#### UNIT-00{i}: 個別ユニット {i}\n"
                    f"- **責務**: 個別処理 {i}。\n"
                    f"- **成果物パス**: `tools/u{i}.py`\n"
                    f"- **対応要求**: `REQ-00{i}`\n"
                    "- **依存先**: `UNIT-001`\n"
                )
            _write_text(art / "SW105_ソフトウェア要求仕様書.md", "# SW105\n\n## 4. 機能要求\n\n" + "\n".join(reqs_md))
            _write_text(art / "SW205_ソフトウェアアーキテクチャ設計書.md", "# SW205\n\n## 3. ユニット\n\n" + "\n".join(units_md))
            _write_text(
                art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md",
                "# SWP6\n\n## 4. テスト\n\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                + "\n".join(tcs_md)
                + "\n",
            )
            pkt_d1 = dada_impact.build_change_packet(hroot, ["REQ-001"], depth="1")
            self.assertIn("UNIT-001", pkt_d1["hub_units"])
            self.assertIn("ハブ経由波及先インデックス（depth=1 圧縮）", pkt_d1["markdown"])

            pkt_all = dada_impact.build_change_packet(hroot, ["REQ-001"], depth="all")
            self.assertNotIn("ハブ経由波及先インデックス（depth=1 圧縮）", pkt_all["markdown"])

            # --hub-threshold 10 ならハブ非該当
            pkt_no_hub = dada_impact.build_change_packet(hroot, ["REQ-001"], depth="1", hub_threshold=10)
            self.assertEqual(pkt_no_hub["hub_units"], [])

            # --max-bytes を極小にすると truncated=True & 削減率表示
            pkt_trunc = dada_impact.build_change_packet(hroot, ["REQ-001"], max_bytes=300)
            self.assertTrue(pkt_trunc["truncated"])
            self.assertIn("truncated=True", pkt_trunc["markdown"])
            self.assertIn("削減率", pkt_trunc["markdown"])

    def test_tc042_tc043_phase2_tm101_tbd_stale8_guards_state_and_rule606(self) -> None:
        """TC-042 / TC-043: Phase 2 スキップ・TBD 解決済除外・8 語/5 ガード・状態ファイル・RULE-606。"""
        # Arrange (準備)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            unsynced_tm = (
                "# TM101\n\n"
                "| 要求ID (SW105) | 要求概要 | 設計ユニットID (SW205) | テストID (SWP6) | Phase 5連携 | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| REQ-999 | 未同期 | UNIT-999 | TC-999 | なし | Phase 4 未実施 |\n"
            )
            _make_minimal_project_docs(root, tm101_text=unsynced_tm)
            docs = dada_check.load_docs(root)
            # Act (実行)
            s_t2 = dada_check.check_trace(root, docs, phase="2")
            # Assert (検証)
            self.assertFalse(any("TM101" in f.message for f in s_t2.findings))

            # 解決済 TBD-001 参照は除外、未解決 TBD は検出維持
            sw105_p = root / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md"
            sw105_p.write_text(
                sw105_p.read_text(encoding="utf-8")
                + "\n## 9. 補記\n\n| ID | 内容 | 状態 |\n| :--- | :--- | :--- |\n"
                "| TBD-001 | 仕様項目 | 解消済 |\n\n"
                "参照: TBD-001 を参照する。\n"
                "未処理: TBD のまま残す。\n",
                encoding="utf-8",
            )
            docs = dada_check.load_docs(root)
            s_lint = dada_check.check_lint(root, docs, phase="1")
            tbd_hits = [f for f in s_lint.findings if "TBD" in f.message]
            self.assertEqual(len(tbd_hits), 1)

            # SWP6 全体 8 語検出（ヘッダ・1〜4章・5.1/5.2）＆ 5 除外ガード
            swp6_p = root / "docs" / "artifacts" / "SWP6_ソフトウェア総合テスト仕様書・報告書.md"
            _write_text(
                swp6_p,
                "# SWP6\n\n"
                "- **承認状態**: 検証待ち\n\n"
                "## 1. テストの概要と目的\n\n"
                "最終記入を行う。\n"
                "インラインコード `Phase 4 未実施` は除外。\n"
                "> 引用行の 検証後に確定 は除外。\n"
                "```\n記入予定\n```\n"
                "運用ルール: 必須形式のマーカー `未実施` は残存させない。\n\n"
                "## 3. テスト方針\n\n"
                "### 3.3 評価方針と PO 連携\n\n"
                "| H-01 | 実機確認待ち・レビュー待ち |\n\n"
                "## 4. テストシナリオと項目詳細\n\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | 正常系 | 起動済 | X | Y | 自動 |\n\n"
                "## 5. テスト実行結果\n\n"
                "### 5.1 実行環境の記録\n\n"
                "反映予定の内容あり。\n\n"
                "### 5.2 結果詳細\n\n"
                "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | 2026-12-31 | Pass | OK | 記入予定 |\n\n"
                "## 6. 総合判定と不具合報告\n\n"
                "### 6.2 総合判定\n\n"
                "**判定: Conditional Pass**\n"
                "- 残る条件: 実機検証待ち\n\n"
                "### 6.3 追補改訂記録\n\n"
                "過去の 未実施 記載は確定記録として除外。\n",
            )
            docs = dada_check.load_docs(root)
            s_rep = dada_check.check_report(root, docs, phase="4")
            stale_swp6 = [f.message for f in s_rep.findings if f.severity == dada_check.MID and "未完了時制" in f.message and f.location.startswith("docs/artifacts/SWP6")]
            stale_tm = [f.message for f in s_rep.findings if f.severity == dada_check.MID and "未完了時制" in f.message and f.location.startswith("docs/artifacts/TM101")]
            self.assertEqual(len(stale_swp6), 4, msg=repr(stale_swp6))  # ヘッダ検証待ち・1章最終記入・5.1反映予定・5.2記入予定
            self.assertEqual(len(stale_tm), 1, msg=repr(stale_tm))  # 未同期 TM101 の Phase 4 未実施

            # 状態ファイル検査（レビュー待ちの --pre-review 境界 + 非実在 tests/ src/ パス）
            _write_text(
                root / "docs" / "process" / "impl_progress.md",
                "# 進捗\n\n"
                "- 状態: レビュー待ち\n"
                "- テスト: `tests/no_such_test.py`\n"
                "- ソース: `src/no_such_src.py`\n",
            )
            s_norm = dada_check.Section("test")
            dada_check._scan_process_state_files(root, s_norm, pre_review=False)
            self.assertTrue(any("レビュー待ち" in f.message for f in s_norm.findings))
            self.assertTrue(any("tests/no_such_test.py" in f.message for f in s_norm.findings))
            self.assertTrue(any("src/no_such_src.py" in f.message for f in s_norm.findings))

            s_pre = dada_check.Section("test")
            dada_check._scan_process_state_files(root, s_pre, pre_review=True)
            self.assertFalse(any("レビュー待ち" in f.message for f in s_pre.findings))

        # asdoq_lint.py RULE-606 引用符・インラインコード内マスキング & 地の文検出維持
        dic = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")
        masked_txt = "# 仕様\n\n例示として「A を B を比較する」および `X を Y を検査` を記す。\n"
        plain_txt = "# 仕様\n\n処理が A を B を検証する。\n"
        r1 = asdoq_lint.analyze_document_layer0(masked_txt, dic)
        r2 = asdoq_lint.analyze_document_layer0(plain_txt, dic)
        all1 = list(r1.get("confirmed_findings", [])) + list(r1.get("candidate_slices", []))
        all2 = list(r2.get("confirmed_findings", [])) + list(r2.get("candidate_slices", []))
        c1 = [s for s in all1 if s.get("rule_id") == "RULE-606"]
        c2 = [s for s in all2 if s.get("rule_id") == "RULE-606"]
        self.assertEqual(len(c1), 0)
        self.assertGreaterEqual(len(c2), 1)

    def test_tc044_tc045_tc046_guides_core_skills_toc_and_docs_sync(self) -> None:
        """TC-044 / TC-045 / TC-046: 同版追補 4 条件・7.4 節・コアスキル圧縮・冒頭目次・文書同期。"""
        # Arrange (準備) & Act (実行) & Assert (検証) - 憲法上限維持（10,500 B 以下）
        self.assertLessEqual((REPO_ROOT / ".agents/AGENTS.md").stat().st_size, 10500)

        # コアスキル 2 本圧縮（基準 18,356 B → -25%〜 目標: <= 13,767 B）
        s_dp = REPO_ROOT / ".agents/skills/dada-process/SKILL.md"
        s_cr = REPO_ROOT / ".agents/skills/context-reset/SKILL.md"
        total_core = s_dp.stat().st_size + s_cr.stat().st_size
        self.assertLessEqual(total_core, 13767)
        dp_txt = s_dp.read_text(encoding="utf-8")
        cr_txt = s_cr.read_text(encoding="utf-8")
        for kw in ("毎回再判定", "上流 2 エージェント統合モード", "--pre-review", "--no-cache", "--decision1 off", "auto"):
            self.assertIn(kw, dp_txt)
        self.assertIn("python tools/dada_verify.py --phase <完了Phase番号> --summary", cr_txt)

        # programmer / test-engineer 1 行追記
        self.assertIn("未完了時制 8 語", (REPO_ROOT / ".agents/skills/programmer/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("未完了時制残存", (REPO_ROOT / ".agents/skills/test-engineer/SKILL.md").read_text(encoding="utf-8"))

        # Phase 5 同版追補 4 条件・revision_guide 7.4 節・model_allocation_guide 第 2 節
        p5 = (REPO_ROOT / "docs/process/phase5_evaluation_guide.md").read_text(encoding="utf-8")
        self.assertIn("厳格 4 条件", p5)
        rev = (REPO_ROOT / "docs/guidelines/revision_guide.md").read_text(encoding="utf-8")
        for kw in ("autoloop_log.md", "context-reset", "R-ADD", "change_packet.md"):
            self.assertIn(kw, rev)
        ma = (REPO_ROOT / "docs/guidelines/model_allocation_guide.md").read_text(encoding="utf-8")
        self.assertIn("上流 2 エージェント統合モード", ma)
        self.assertIn("Upstream Auditor", ma)

        # 大型ガイド 5 本の冒頭 40 行以内に「目的別ジャンプ目次」
        toc_guides = (
            "docs/guidelines/revision_guide.md",
            "docs/guidelines/upgrade_guide.md",
            "docs/guidelines/agent_design_principles.md",
            "docs/guidelines/model_allocation_guide.md",
            "docs/guidelines/antigravity_adapter.md",
        )
        for rel in toc_guides:
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            head40 = "\n".join(txt.splitlines()[:40])
            self.assertIn("目的別ジャンプ目次", head40, msg=rel)
            self.assertIsNone(FORBIDDEN_MODEL_ID_PATTERN.search(txt), msg=rel)

        # 公開・解説文書同期（tests_template project_copy 互換ガード付き）
        readme_p = REPO_ROOT / "README.md"
        if readme_p.is_file():
            rtxt = readme_p.read_text(encoding="utf-8")
            self.assertLessEqual(len(rtxt.splitlines()), 500)
            if "DADA Process" in rtxt:
                self.assertIn("dada_upgrade.py", rtxt)
                self.assertIn("docs/process/.verify_cache.json", rtxt)
        tools_readme_p = REPO_ROOT / "tools/README.md"
        if tools_readme_p.is_file():
            self.assertIn("dada_upgrade.py", tools_readme_p.read_text(encoding="utf-8"))
        arch_p = REPO_ROOT / "docs/guidelines/dada_architecture_overview.md"
        if arch_p.is_file():
            self.assertIn("dada_upgrade.py", arch_p.read_text(encoding="utf-8"))
        lic_p = REPO_ROOT / "LICENSE"
        if lic_p.is_file():
            ltxt = lic_p.read_text(encoding="utf-8")
            if "DADAProcess" in ltxt:
                self.assertIn("dada_upgrade.py", ltxt)


if __name__ == "__main__":
    unittest.main()
