#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v736_improvements.py
バージョン番号：1.0.0
作成日：2026-12-29
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAProcess v7.3.6 改訂開発の全自動テストケース（TC-020〜TC-032, TC-035）。
    GitHub Issue #1〜#17 に対する不具合修正・機能拡張・スキル軽量化・導入先互換・
    版数 7.3.6 同期を決定論的に検証する。
対応機能ID（トレーサビリティ）：
    v7.3.6: UNIT-010〜UNIT-016 (REQ-009〜REQ-015) / TC-020〜TC-032, TC-035
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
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
import dada_regression  # noqa: E402
import dada_sync  # noqa: E402
import dada_verify  # noqa: E402
import release_audit  # noqa: E402


def _make_minimal_docs(root: Path, include_swp6: bool = True, include_sw205: bool = True,
                       req2: bool = False, swp6_p4_filled: bool = False,
                       stale_phrase: bool = False, tm101_text: str | None = None) -> None:
    """テスト用の最小 SW105 / SWP6 / SW205 / TM101 を一時ディレクトリへ生成する。"""
    art = root / "docs" / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    extra_req = (
        "\n#### REQ-002: 新規追加要求\n"
        "- **概要**: 新規要求である。\n"
        "- **入力 / 処理 / 出力**: 入力 A を処理して出力 B を返す。\n"
        "- **異常系**: 不正入力時は終了コード 2 を返す。\n"
        "- **検証条件 (Acceptance Criteria)**: 終了コード 0 を返す。\n"
        "- **優先度**: Must\n"
    ) if req2 else ""
    (art / "SW105_ソフトウェア要求仕様書.md").write_text(
        "# SW105 ソフトウェア要求仕様書\n\n"
        "## 4. 機能要求\n\n"
        "#### REQ-001: 基本要求\n"
        "- **概要**: 基本機能を提供する。\n"
        "- **入力 / 処理 / 出力**: 入力 X を処理して出力 Y を返す。\n"
        "- **異常系**: 不正入力時は終了コード 2 を返す。\n"
        "- **検証条件 (Acceptance Criteria)**: 終了コード 0 を返す。\n"
        "- **優先度**: Must\n"
        + extra_req,
        encoding="utf-8",
    )
    if include_swp6:
        stale_line = "\n本計画の結果は Phase 4 で 5〜6 章へ反映します。\n" if stale_phrase else "\n"
        p4_row = (
            "| TC-001 | 2026-12-29 | Pass | OK | エラー 0 件 |"
            if swp6_p4_filled
            else "| TC-001 | | | | |"
        )
        p4_judge = "**判定: Pass**" if swp6_p4_filled else "判定: （3.1の合否判定基準に基づく。AIが記入する）"
        (art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").write_text(
            "# SWP6 ソフトウェア総合テスト仕様書・報告書\n\n"
            "## 1. テストの概要と目的\n" + stale_line +
            "## 3. テスト方針\n\n"
            "| 項目 | 確認内容（主観・実機・承認観点） |\n"
            "| :--- | :--- |\n"
            "| H-01 | 画面確認 |\n\n"
            "## 4. テストシナリオと項目詳細\n\n"
            "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
            "| TC-001 | REQ-001 | 正常系 | 起動済 | X | Y | 自動 |\n\n"
            "## 5. テスト実行結果\n\n"
            "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            f"{p4_row}\n\n"
            "## 6. 総合判定と不具合報告\n\n"
            f"{p4_judge}\n",
            encoding="utf-8",
        )
    if include_sw205:
        (art / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
            "# SW205 ソフトウェアアーキテクチャ設計書\n\n"
            "## 3. 機能ユニット\n\n"
            "#### UNIT-001: 基本ユニット\n"
            "- **責務**: 基本処理を担う。\n"
            "- **対応要求**: REQ-001\n"
            "- **公開インターフェース**: run() -> int\n"
            "- **依存先**: なし\n"
            "- **検証条件**: 0 を返す。\n\n"
            "## 8. トレーサビリティ\n\n"
            "| 要求ID | 設計ユニットID |\n"
            "| :--- | :--- |\n"
            "| REQ-001 | UNIT-001 |\n",
            encoding="utf-8",
        )
    if tm101_text is not None:
        (art / "TM101_トレーサビリティマトリクス.md").write_text(tm101_text, encoding="utf-8")


class TestV736Improvements(unittest.TestCase):
    """UNIT-016: v7.3.6 改訂の全自動テストケース（TC-020〜TC-032, TC-035）。"""

    def test_tc020_tc021_dada_check_phase_radd_and_stale(self) -> None:
        """TC-020 / TC-021: R-ADD集計・Phase 1〜3スキップ・5〜6章除外・未実施文言検知。"""
        # Arrange (準備)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            art = root / "docs" / "artifacts"
            proc = root / "docs" / "process"
            art.mkdir(parents=True)
            proc.mkdir(parents=True)
            # 新 7 列表＋旧 6 列表＋REV-ADD/B-ADD/BUG-ADD
            (art / "REV101_Test.md").write_text(
                "# REV101\n\n"
                "| 指摘ID | 発生日 | 箇所 | 重要度 | 指摘内容 | 対応結果 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| R-ADD-001 | 2026-12-29 | SWP6 | High | 指摘1 | 未対応 | Open |\n"
                "| R-ADD-002 | 2026-12-29 | SWP6 | High | 指摘2 | 修正済 | 解決済（再確認待ち） |\n"
                "| REV-ADD-003 | 2026-12-29 | SWP6 | High | 指摘3 | 未対応 | Open |\n"
                "| R-ADD-009 | 2026-12-29 | SWP6 | High | 完了指摘 | 修正済 | Closed |\n\n"
                "| 指摘ID | 発生日 | 箇所 | 指摘内容 | 対応結果 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| B-ADD-001 | 2026-12-29 | src | **High** 旧6列表指摘 | 未対応 | Open |\n"
                "| BUG-ADD-002 | 2026-12-29 | src | High 旧6列表指摘2 | 未対応 | Open |\n",
                encoding="utf-8",
            )
            # Act & Assert (実行・検証): status は Open High で exit 1
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_open = dada_check.main(["status", "--root", str(root), "--no-report"])
            self.assertEqual(rc_open, 1)
            out_txt = buf.getvalue()
            for tok in ("R-ADD-001", "R-ADD-002", "REV-ADD-003", "B-ADD-001", "BUG-ADD-002"):
                self.assertIn(tok, out_txt)
            self.assertNotIn("R-ADD-009", out_txt)

            # Open High は --pre-review 時も停止維持
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                rc_pre = dada_check.main(["status", "--root", str(root), "--pre-review", "--no-report"])
            self.assertEqual(rc_pre, 1)

            # 解決済（再確認待ち）のみなら --pre-review で exit 0
            (art / "REV101_Test.md").write_text(
                "# REV101\n\n"
                "| 指摘ID | 発生日 | 箇所 | 重要度 | 指摘内容 | 対応結果 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| R-ADD-002 | 2026-12-29 | SWP6 | High | 指摘2 | 修正済 | 解決済（再確認待ち） |\n",
                encoding="utf-8",
            )
            buf3 = io.StringIO()
            with contextlib.redirect_stdout(buf3):
                rc_wait = dada_check.main(["status", "--root", str(root), "--pre-review", "--no-report"])
            self.assertEqual(rc_wait, 0)

        # check_report: Phase 1〜3 サマリー時は High 0、不在時は High 1
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_minimal_docs(root, include_swp6=False, include_sw205=False)
            # サマリー不在 -> High 1
            rc_no_sum = dada_check.main(["report", "--root", str(root), "--no-report", "--summary"])
            self.assertEqual(rc_no_sum, 1)
            # Phase 1〜3 サマリー -> High 0
            (root / "docs" / "process").mkdir(parents=True, exist_ok=True)
            for p_num in ("1", "2", "3"):
                (root / "docs" / "process" / "last_phase_summary.md").write_text(
                    f"## 完了フェーズ\n- **Phase**: Phase 0\n\n## 次フェーズ\n- **Phase**: Phase {p_num} 作成\n",
                    encoding="utf-8",
                )
                self.assertEqual(dada_check.main(["report", "--root", str(root), "--no-report", "--summary"]), 0)

        # check_trace Phase 1/2 制限 & check_lint SWP6 5〜6 章除外 & Phase 4 未実施文言 Mid 検知
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_minimal_docs(root, include_swp6=True, include_sw205=True, req2=True, swp6_p4_filled=False)
            docs = dada_check.load_docs(root)
            s_t1 = dada_check.check_trace(root, docs, phase="1")
            s_t2 = dada_check.check_trace(root, docs, phase="2")
            s_t3 = dada_check.check_trace(root, docs, phase="3")
            self.assertEqual(s_t1.counts()[dada_check.HIGH], 0)
            # Phase 2 では REQ-002 の TC 不足が High だが SW205 照合はスキップされる
            self.assertFalse(any("UNIT-ID" in f.message for f in s_t2.findings))
            self.assertTrue(any("UNIT-ID" in f.message for f in s_t3.findings))

            s_l2 = dada_check.check_lint(root, docs, phase="2")
            s_l4 = dada_check.check_lint(root, docs, phase="4")
            self.assertEqual(s_l2.counts()[dada_check.MID], 0)
            self.assertGreaterEqual(s_l4.counts()[dada_check.MID], 1)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tm_txt = (
                "# TM101\n\n"
                "> 引用行の Phase 4 未実施 は除外\n\n"
                "| 要求ID (SW105) | 要求概要 | 設計ユニットID (SW205) | テストID (SWP6) | Phase 5連携 | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| REQ-001 | 基本 | UNIT-001 | TC-001 | なし | Phase 4 未実施 |\n"
            )
            _make_minimal_docs(root, swp6_p4_filled=True, stale_phrase=True, tm101_text=tm_txt)
            docs = dada_check.load_docs(root)
            s_rep = dada_check.check_report(root, docs, phase="4")
            stale_hits = [f for f in s_rep.findings if f.severity == dada_check.MID and "未実施" in f.message]
            self.assertGreaterEqual(len(stale_hits), 2)

        # revision_guide.md 7.3 節の重要度列・dada-check/programmer 同期確認
        rev_txt = (REPO_ROOT / "docs/guidelines/revision_guide.md").read_text(encoding="utf-8")
        self.assertIn("| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 重要度 |", rev_txt)
        self.assertIn("Phase 4 専用", (REPO_ROOT / ".agents/skills/dada-check/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("Phase 4 未実施", (REPO_ROOT / ".agents/skills/programmer/SKILL.md").read_text(encoding="utf-8"))

    def test_tc022_tc023_dada_verify_preflight_refresh_and_ttl(self) -> None:
        """TC-022 / TC-023: --refresh-snapshot・403 TTL キャッシュ・--forbid-terms・表キャプション空白。"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_minimal_docs(root, swp6_p4_filled=True)
            doc_p = root / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md"
            # 初期スナップショット保存後に数値を意図的に変更
            orig_dir = dada_verify.style_check.SNAPSHOT_DIR
            try:
                dada_verify.style_check.SNAPSHOT_DIR = root / "docs" / "process" / ".style_snapshots"
                dada_verify.style_check.save_snapshot(doc_p)
            finally:
                dada_verify.style_check.SNAPSHOT_DIR = orig_dir

            changed = doc_p.read_text(encoding="utf-8").replace("終了コード 2", "終了コード 3").replace("終了コード 0", "終了コード 0")
            changed += "\n**表 1：不要空白キャプション**\n\n旧用語 kPa が残存しています。\n"
            doc_p.write_text(changed, encoding="utf-8")

            # 未指定時: STYLE-VERIFY-HIGH + FORBID-TERM + TABLE-CAPTION-SPACE
            res_strict = dada_verify.run_verification(
                root=root, phase="1", input_path=doc_p, profile="sw105",
                decision1="off", reuse_cache=False, no_report=True,
                forbid_terms=["kPa"],
            )
            rules_strict = {f.get("rule_id") for f in res_strict["findings"]}
            self.assertIn("STYLE-VERIFY-HIGH", rules_strict)
            self.assertIn("FORBID-TERM", rules_strict)
            self.assertIn("TABLE-CAPTION-SPACE", rules_strict)
            self.assertEqual(res_strict["exit_code"], 1)

            # --refresh-snapshot 指定時: STYLE-VERIFY-HIGH が出ない
            clean_txt = changed.replace("**表 1：不要空白キャプション**", "**表1：整形済みキャプション**").replace("kPa", "bar")
            doc_p.write_text(clean_txt, encoding="utf-8")
            res_ref = dada_verify.run_verification(
                root=root, phase="1", input_path=doc_p, profile="sw105",
                decision1="off", reuse_cache=False, no_report=True,
                refresh_snapshot=True, forbid_terms=["kPa"],
            )
            rules_ref = {f.get("rule_id") for f in res_ref["findings"]}
            self.assertNotIn("STYLE-VERIFY-HIGH", rules_ref)
            self.assertNotIn("FORBID-TERM", rules_ref)
            self.assertNotIn("TABLE-CAPTION-SPACE", rules_ref)

            # 403 短期 TTL キャッシュ: --no-cache 時も通信 0 回で cached_local_fallback
            fake_key = "test-dummy-key-123456"
            import hashlib
            key_hash = hashlib.sha256(fake_key.encode("utf-8")).hexdigest()[:16]
            cache_p = root / "docs" / "process" / ".verify_cache.json"
            cache_p.parent.mkdir(parents=True, exist_ok=True)
            cache_p.write_text(
                json.dumps({
                    "entries": {},
                    "decision_fallback": {
                        "reason": "HTTP 403",
                        "recorded_at": time.time(),
                        "ttl_sec": 3600,
                        "api_key_hash": key_hash,
                    },
                }),
                encoding="utf-8",
            )
            with mock.patch.object(asdoq_lint, "resolve_gemini_api_key", return_value=(fake_key, "env")), \
                 mock.patch.object(asdoq_lint, "RestDecision1Client") as mock_client:
                res_cached = dada_verify.run_verification(
                    root=root, phase="1", input_path=doc_p, profile="sw105",
                    decision1="auto", reuse_cache=False, no_report=True,
                )
            mock_client.assert_not_called()
            self.assertIn("cached_local_fallback", res_cached["summary_line"])

            # --retry-decision 指定時はキャッシュを無視して再試行クライアントを生成する
            with mock.patch.object(asdoq_lint, "resolve_gemini_api_key", return_value=(fake_key, "env")), \
                 mock.patch.object(asdoq_lint, "RestDecision1Client") as mock_client, \
                 mock.patch.object(asdoq_lint, "evaluate_layer1_decision1", return_value={
                     "decision1_mode": "on", "confirmed_findings": [], "model": "gemini-decision-2", "cache_hits": 0
                 }):
                dada_verify.run_verification(
                    root=root, phase="1", input_path=doc_p, profile="sw105",
                    decision1="auto", reuse_cache=False, no_report=False,
                    retry_decision=True,
                )
            mock_client.assert_called()
            after_cache = json.loads(cache_p.read_text(encoding="utf-8"))
            self.assertNotIn("decision_fallback", after_cache)

            # --input 未指定時の --refresh-snapshot スキップ注記
            res_multi = dada_verify.run_verification(
                root=root, phase="1", input_path=None, profile="sw105",
                decision1="off", reuse_cache=False, no_report=True,
                refresh_snapshot=True,
            )
            self.assertIn("refresh_snapshot", res_multi["report_markdown"])

    def test_tc024_tc025_regression_expand_and_release_audit(self) -> None:
        """TC-024 / TC-025: verify-docs 影響自動展開・auto・release_audit 安全分離。"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_minimal_docs(root, swp6_p4_filled=True)
            # UNIT-002 を凍結用に追加
            sw205_p = root / "docs" / "artifacts" / "SW205_ソフトウェアアーキテクチャ設計書.md"
            sw205_txt = sw205_p.read_text(encoding="utf-8") + (
                "\n#### UNIT-002: 凍結ユニット\n"
                "- **責務**: 凍結処理。\n"
                "- **対応要求**: REQ-002\n"
                "- **公開インターフェース**: freeze() -> int\n"
                "- **依存先**: なし\n"
                "- **検証条件**: 0 を返す。\n"
            )
            sw205_p.write_text(sw205_txt, encoding="utf-8")
            dada_regression.create_snapshot(root, "1.0")
            # UNIT-001 (REQ-001 紐付) を変更
            sw205_p.write_text(sw205_txt.replace("基本処理を担う。", "基本処理を強化する。"), encoding="utf-8")
            res_exp = dada_regression.verify_docs(root, None, ["REQ-001"], expand_impact=True)
            self.assertEqual(res_exp["exit_code"], 0)
            res_no_exp = dada_regression.verify_docs(root, None, ["REQ-001"], expand_impact=False)
            self.assertEqual(res_no_exp["exit_code"], 1)

            # --changed-ids auto
            (root / "docs" / "process" / "last_phase_summary.md").write_text(
                "- **変更セット**: REQ-001\n", encoding="utf-8"
            )
            res_auto = dada_regression.verify_docs(root, None, ["auto"], expand_impact=True)
            self.assertEqual(res_auto["exit_code"], 0)

            # 無関係凍結 UNIT-002 改変は展開後も High
            sw205_p.write_text(sw205_p.read_text(encoding="utf-8").replace("凍結処理。", "無断改変。"), encoding="utf-8")
            res_bad = dada_regression.verify_docs(root, None, ["REQ-001"], expand_impact=True)
            self.assertEqual(res_bad["exit_code"], 1)

        # release_audit: .gitignore 済み未追跡 .env と @example.invalid / .invalid / scope="dist"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init", "-q"], cwd=str(root), check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(root), check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=str(root), check=True)
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")
            (root / ".env").write_text("DUMMY=1\n", encoding="utf-8")
            (root / "app.py").write_text("a = 'demo@example.invalid'\nb = 'u@sub.invalid'\n", encoding="utf-8")
            subprocess.run(["git", "add", ".gitignore", "app.py"], cwd=str(root), check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(root), check=True)

            r_all = release_audit.audit_repository(root, scope="all", strict_emails=False)
            self.assertTrue(r_all["passed"], msg=str(r_all["findings"]))
            self.assertEqual(len(r_all["ignored_sensitive_files"]), 1)

            r_strict = release_audit.audit_repository(root, scope="all", strict_emails=True)
            self.assertFalse(r_strict["passed"])

            # scope="dist" では .env を FAIL 維持
            (root / "dist").mkdir()
            (root / "dist" / ".env").write_text("DUMMY=1\n", encoding="utf-8")
            r_dist = release_audit.audit_repository(root, scope="dist")
            self.assertFalse(r_dist["passed"])

            # Git 判定不能時は安全側 FAIL
            with mock.patch.object(release_audit, "_is_git_ignored_untracked", return_value=False):
                r_fb = release_audit.audit_repository(root, scope="all")
            self.assertFalse(r_fb["passed"])

    def test_tc026_tc027_tm101_dada_sync_and_change_packet(self) -> None:
        """TC-026 / TC-027: TM101 RULE-209 0件・dada_sync.py 自動生成/保護マージ・change_packet。"""
        ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")
        for rel in (
            "docs/templates/TM101_トレーサビリティマトリクス.md",
            "docs/artifacts/TM101_トレーサビリティマトリクス.md",
        ):
            target_p = REPO_ROOT / rel
            if not target_p.is_file():
                continue
            txt = target_p.read_text(encoding="utf-8")
            self.assertNotIn("対応する", txt)
            self.assertIn("紐づく", txt)
            l0 = asdoq_lint.analyze_document_layer0(txt, ruleset, profile="general")
            r209 = [f for f in l0["confirmed_findings"] if f.get("rule_id") == "RULE-209"]
            self.assertEqual(r209, [], msg=f"RULE-209 が残存: {rel}")

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            existing_tm = (
                "# TM101\n\n"
                "| 要求ID (SW105) | 要求概要 | 設計ユニットID (SW205) | テストID (SWP6) | Phase 5連携 | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| REQ-001 | 基本 | UNIT-001 | TC-001 | なし | Phase 4 未実施 / 手動メモABC |\n"
            )
            _make_minimal_docs(root, swp6_p4_filled=True, tm101_text=existing_tm)
            # --check は差分ありで exit 1（未書込）
            self.assertEqual(dada_sync.main(["tm101", "--root", str(root), "--check", "--summary"]), 1)
            self.assertIn("Phase 4 未実施", (root / dada_sync.DEFAULT_TM101_REL).read_text(encoding="utf-8"))
            # 実行で Phase 4 実施済 + 手動メモ保持
            self.assertEqual(dada_sync.main(["tm101", "--root", str(root), "--summary"]), 0)
            gen_txt = (root / dada_sync.DEFAULT_TM101_REL).read_text(encoding="utf-8")
            self.assertIn("Phase 4 実施済 / 手動メモABC", gen_txt)
            # --check 再実行で exit 0
            self.assertEqual(dada_sync.main(["tm101", "--root", str(root), "--check", "--summary"]), 0)
            # 出力に RULE-209 がない
            l0_gen = asdoq_lint.analyze_document_layer0(gen_txt, ruleset, profile="general")
            self.assertEqual([f for f in l0_gen["confirmed_findings"] if f.get("rule_id") == "RULE-209"], [])

            # B003 / R-ADD-014 回帰: 80 文字超かつインラインコードを含む概要でもバッククォート偶数・6 列維持
            sw105_p = root / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md"
            long_overview = (
                "ああああああああああああああああああああああああああああああああああああああああ"
                "あああああああああああああああああああああああああああああ `very_long_flag_name_here` および `second_flag` を処理する。"
            )
            sw105_txt = sw105_p.read_text(encoding="utf-8").replace("基本機能を提供する。", long_overview)
            sw105_p.write_text(sw105_txt, encoding="utf-8")
            self.assertEqual(dada_sync.main(["tm101", "--root", str(root), "--summary"]), 0)
            gen_long = (root / dada_sync.DEFAULT_TM101_REL).read_text(encoding="utf-8")
            for ln in gen_long.splitlines():
                if ln.startswith("| REQ-"):
                    self.assertEqual(ln.count("`") % 2, 0, msg=f"未閉鎖バッククォート検出: {ln}")
            gen_lines = gen_long.splitlines()
            gen_tables = list(dada_check.iter_tables(gen_lines, dada_check.classify_lines(gen_lines)))
            self.assertEqual(len(gen_tables), 1)
            for _lno, cells in gen_tables[0][2]:
                self.assertEqual(len(cells), 6, msg=f"6 列崩壊検出: {cells}")

            # change_packet 生成
            pkt = dada_impact.build_change_packet(root, ["REQ-001"])
            self.assertTrue((root / "docs" / "process" / "change_packet.md").is_file())
            self.assertIn("凍結範囲ダイジェスト", pkt["markdown"])
            self.assertRegex(pkt["markdown"], r"`[0-9a-f]{12}`")

        # SW105 不在時は exit 2
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(dada_sync.main(["tm101", "--root", td]), 2)

    def test_tc028_tc029_evidence_bundle_and_exclusions(self) -> None:
        """TC-028 / TC-029: --emit-evidence / --verify-evidence と一時生成物 4 箇所同期。"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_minimal_docs(root, swp6_p4_filled=True)
            # 未作成は exit 1
            rc_miss, _ = dada_verify.verify_evidence_bundle(root)
            self.assertEqual(rc_miss, 1)

            # 生成 & 整合 OK
            payload = dada_verify.emit_evidence_bundle(
                root, test_cmd=f"{sys.executable} -B -c \"print('Ran 1 test in 0.01s')\""
            )
            self.assertEqual(payload["schema_version"], "1.0")
            self.assertTrue(payload["swp6_reconcile"]["ok"])
            rc_ok, _ = dada_verify.verify_evidence_bundle(root)
            self.assertEqual(rc_ok, 0)

            # 1 バイト改変検知 -> exit 1
            sw105_p = root / "docs" / "artifacts" / "SW105_ソフトウェア要求仕様書.md"
            sw105_p.write_text(sw105_p.read_text(encoding="utf-8") + " ", encoding="utf-8")
            rc_tamper, msg_tamper = dada_verify.verify_evidence_bundle(root)
            self.assertEqual(rc_tamper, 1)
            self.assertIn("hash_mismatch", msg_tamper)

            # 破損 JSON -> exit 2
            (root / "docs" / "process" / "phase4_evidence.json").write_text("{broken", encoding="utf-8")
            rc_bad, _ = dada_verify.verify_evidence_bundle(root)
            self.assertEqual(rc_bad, 2)

        # 一時生成物 4 箇所同期
        for rel in (".gitignore", "docs/guidelines/upgrade_guide.md"):
            target_p = REPO_ROOT / rel
            if not target_p.is_file():
                continue
            txt = target_p.read_text(encoding="utf-8")
            self.assertIn("docs/process/phase4_evidence.json", txt)
            self.assertIn("docs/process/change_packet.md", txt)
        self.assertIn("docs/process/phase4_evidence.json", release_audit.DEFAULT_DADA_TEMP_PATHS)
        self.assertIn("docs/process/change_packet.md", release_audit.DEFAULT_DADA_TEMP_PATHS)
        self.assertIn("docs/process/phase4_evidence.json", dada_regression.HASH_EXCLUDED_REL_PATHS)
        self.assertIn("docs/process/change_packet.md", dada_regression.HASH_EXCLUDED_REL_PATHS)

    def test_tc030_tc031_tc035_skills_version_and_compat(self) -> None:
        """TC-030 / TC-031 / TC-035: スキル軽量化・統合モード 4 安全弁・tests/app/ 再帰・版数 7.3.6。"""
        # 憲法上限
        self.assertLessEqual((REPO_ROOT / ".agents/AGENTS.md").stat().st_size, 10500)
        # 9 スキル合計バイト数削減（SW205 表12 基準: 58,432 bytes）
        target_skills = [
            "requirements-engineer", "requirements-reviewer",
            "test-engineer", "test-reviewer",
            "architect", "architecture-reviewer",
            "programmer", "code-reviewer", "dada-check",
        ]
        total_bytes = sum((REPO_ROOT / ".agents/skills" / s / "SKILL.md").stat().st_size for s in target_skills)
        self.assertLess(total_bytes, 58432, msg=f"スキル合計が未削減: {total_bytes}")

        # 統合モード 4 安全弁・send_message 再利用・動作モード再判定
        rev_txt = (REPO_ROOT / "docs/guidelines/revision_guide.md").read_text(encoding="utf-8")
        self.assertIn("上流 2 エージェント統合モード", rev_txt)
        self.assertIn("4 つの安全弁", rev_txt)
        dp_txt = (REPO_ROOT / ".agents/skills/dada-process/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("毎回再判定", dp_txt)
        self.assertIn("上流 2 エージェント統合モード", dp_txt)
        self.assertIn("send_message", (REPO_ROOT / "docs/guidelines/model_allocation_guide.md").read_text(encoding="utf-8"))

        # 版数 7.3.6 同期（案件独自 README へ差し替えたテストコピー環境にも対応）
        self.assertEqual((REPO_ROOT / ".agents/DADA_VERSION").read_text(encoding="utf-8").strip(), "7.3.6")
        readme_p = REPO_ROOT / "README.md"
        if readme_p.is_file():
            readme_txt = readme_p.read_text(encoding="utf-8")
            self.assertLessEqual(len(readme_txt.splitlines()), 500)
            if "DADAProcess" in readme_txt:
                self.assertIn("v7.3.6", readme_txt)
        license_p = REPO_ROOT / "LICENSE"
        if license_p.is_file():
            license_txt = license_p.read_text(encoding="utf-8")
            if "DADA" in license_txt:
                self.assertIn("v7.3.6", license_txt)
        self.assertIn("v7.3.6", (REPO_ROOT / "docs/guidelines/upgrade_guide.md").read_text(encoding="utf-8"))

        # tests/app/ サブディレクトリ配下の TC-ID 再帰検出
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _make_minimal_docs(root, swp6_p4_filled=True)
            app_test = root / "tests" / "app" / "test_sample.py"
            app_test.parent.mkdir(parents=True)
            app_test.write_text("# TC-001 UNIT-001\ndef test_ok(): assert True\n", encoding="utf-8")
            docs = dada_check.load_docs(root)
            sec = dada_check.check_code(root, docs)
            self.assertEqual(sec.counts()[dada_check.HIGH], 0)
            self.assertFalse(any("TC-001" in f.message for f in sec.findings))

        # SW105 不在時の extract --packet 終了コード 2
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(dada_impact.main(["extract", "--ids", "REQ-001", "--packet", "--root", td]), 2)


if __name__ == "__main__":
    unittest.main()
