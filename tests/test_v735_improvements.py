#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v735_improvements.py
バージョン番号：1.0.0
作成日：2026-12-28
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAProcess v7.3.5 改訂開発（REQ-001〜REQ-008 / UNIT-001〜UNIT-009 / TC-001〜TC-019）の
    全プログラム機能および自然言語規約・テンプレート・ワークフローを検証する高速自動テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-009 (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008)
    / TC-001, TC-002, TC-004, TC-005, TC-006, TC-007, TC-008, TC-009, TC-010, TC-012, TC-013, TC-014, TC-015, TC-017, TC-018, TC-019
    / v7.3.6: UNIT-016 (REQ-015)
"""

from __future__ import annotations

import json
import re
import subprocess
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
import dada_verify  # noqa: E402
import eval_harness  # noqa: E402
import office_io  # noqa: E402
import release_audit  # noqa: E402

# 配布公開ページ禁止開発用語・禁止モデル世代名パターン（独立定義・配布テスト分離規約準拠）
_SITE_DEV_PATTERNS = [
    ("GitHub", re.compile(r"GitHub", re.IGNORECASE)),
    ("リポジトリ", re.compile(r"リポジトリ")),
    ("クローン", re.compile(r"クローン")),
    ("ブランチ", re.compile(r"ブランチ")),
    ("PR", re.compile(r"(?<![A-Za-z])PR(?![A-Za-z])")),
    ("コミット", re.compile(r"コミット")),
    ("マージ", re.compile(r"マージ")),
    ("Actions", re.compile(r"(?<![A-Za-z])Actions(?![A-Za-z])")),
]
_MODEL_ID_PATTERN = re.compile(
    r"\b(?:gemini|claude|gpt|o[134])[-_ ]?\d(?:\.\d+)?(?:[-_ ](?:pro|flash|opus|sonnet|haiku|mini|nano|turbo))?\b",
    re.IGNORECASE,
)


class TestV735Improvements(unittest.TestCase):
    """UNIT-009: v7.3.5 改訂の全自動テストケース（TC-001〜TC-019）。"""

    def test_tc001_and_tc002_missing_intro_detection_and_exclusions(self) -> None:
        """TC-001, TC-002 (UNIT-001, UNIT-006 / REQ-001): 3分野統合認知フロー規約9文書と親見出し導入欠落ヒント検知・過剰警告抑止。"""
        # Arrange / Act: 3分野統合規約9文書を確認
        required_keywords = {
            "docs/guidelines/asdoq_writing_rules.md": [
                "先行オーガナイザー", "認知負荷", "近接の原理", "段階的開示", "熟達化の逆転効果",
                "旧情報", "修飾語順", "多義的接続表現", "ために", "ので", "により", "ながら",
                "Concept", "Task", "Reference", "タスク指向", "ミニマリズム",
                "肯定手順", "影響→回避行動", "システムの反応", "82079-1",
            ],
            "docs/guidelines/asdoq_checklist.md": [
                "先行オーガナイザー", "旧情報", "修飾語順", "多義的接続表現", "Concept", "ミニマリズム",
            ],
            ".agents/skills/asdoq-reviewer/references/C1_purpose_reviewer.md": ["熟達化の逆転効果"],
            ".agents/skills/asdoq-reviewer/references/C3_consistency_reviewer.md": [
                "先行オーガナイザー", "近接の原理", "Concept", "手順直前",
            ],
            ".agents/skills/asdoq-reviewer/references/C4_understandability_reviewer.md": [
                "旧情報", "修飾語順", "多義的接続表現", "ために", "により",
            ],
            ".agents/skills/asdoq-reviewer/references/C5_readability_reviewer.md": [
                "ミニマリズム", "タスク指向", "システムの反応", "肯定手順",
            ],
            ".agents/skills/asdoq-reviewer/references/C6_conformance_reviewer.md": ["修飾語順"],
            ".agents/skills/JP-Humanizer/SKILL.md": ["修飾語順", "旧情報", "多義的接続表現", "ために"],
            "docs/templates/dist/USER_MANUAL_TEMPLATE.md": [
                "Concept", "タスク指向", "ミニマリズム", "段階的開示", "近接の原理",
                "多義的接続表現", "82079-1", "影響→回避行動", "システムの反応",
            ],
        }
        for rel, kws in required_keywords.items():
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            for kw in kws:
                self.assertIn(kw, txt, msg=f"3分野統合キーワード欠落 ({kw}): {rel}")

        ruleset = asdoq_lint.load_dictionary(TOOLS_DIR / "asdoq_dictionary.json")

        # TC-001: 親見出し ## 直下に導入要素0行で ### が2個連続
        bad_md = "# 文書\n\n## 保存方式\n\n### 方式 A-1\n詳細1です。\n\n### 方式 A-2\n詳細2です。\n"
        res_bad = asdoq_lint.analyze_document_layer0(text=bad_md, ruleset=ruleset, profile="general")
        mi_bad = res_bad["cross_reference"]["heading_figure_table_check"]["missing_intro_sections"]
        self.assertGreaterEqual(len(mi_bad), 1)
        struct_hits = [f for f in res_bad["confirmed_findings"] if f.get("rule_id") == "STRUCT-MISSING-INTRO"]
        self.assertGreaterEqual(len(struct_hits), 1)
        self.assertEqual(struct_hits[0]["severity"], "要確認")
        self.assertEqual(struct_hits[0]["asdoq_label"], "[ASDoQ:整合性-一貫性]")

        # TC-002: 導入文あり・箇条書きあり・表のみ・目次節・### 1個・Phase 2 SWP6 第5〜6章は0件
        ok_cases = [
            "# 文書\n\n## 保存方式\n概要説明です。\n\n### A-1\n詳細1。\n\n### A-2\n詳細2。\n",
            "# 文書\n\n## 保存方式\n- 方式1\n\n### A-1\n詳細1。\n\n### A-2\n詳細2。\n",
            "# 文書\n\n## 保存方式\n| 項目 | 値 |\n| :--- | :--- |\n| A | 1 |\n\n### A-1\n詳細1。\n\n### A-2\n詳細2。\n",
            "# 文書\n\n## 目次\n\n### 第1章\n詳細1。\n\n### 第2章\n詳細2。\n",
            "# 文書\n\n## 保存方式\n\n### A-1 のみ\n詳細1。\n",
        ]
        for md in ok_cases:
            res_ok = asdoq_lint.analyze_document_layer0(text=md, ruleset=ruleset, profile="general")
            mi_ok = res_ok["cross_reference"]["heading_figure_table_check"]["missing_intro_sections"]
            self.assertEqual(len(mi_ok), 0, msg=f"過剰警告: {md}")

        swp6_p2 = "# SWP6\n\n## 5. テスト実行結果\n\n### 5.1 環境\nなし。\n\n### 5.2 結果\nなし。\n\n## 6. 総合判定\n\n### 6.1 不具合\nなし。\n\n### 6.2 判定\nなし。\n"
        res_p2 = asdoq_lint.analyze_document_layer0(text=swp6_p2, ruleset=ruleset, profile="swp6", phase="2")
        self.assertEqual(len(res_p2["cross_reference"]["heading_figure_table_check"]["missing_intro_sections"]), 0)

    def test_tc017_asdoq_lint_missing_file_returns_exit_2(self) -> None:
        """TC-017 (UNIT-001 / REQ-001): 参照欠損（不在ファイルパス）時は推測補完せず終了コード2と欠損パスを返す。"""
        missing = REPO_ROOT / "docs" / "artifacts" / "__does_not_exist_v735__.md"
        rc = asdoq_lint.main(["--input", str(missing), "--profile", "general", "--decision", "off"])
        self.assertEqual(rc, 2)

    def test_tc004_ssot_compression_jump_toc_and_constitution_size(self) -> None:
        """TC-004 (UNIT-007 / REQ-002): 評価ハーネス5原則圧縮・冒頭ジャンプ目次・バッチ指針・憲法上限。"""
        ma = (REPO_ROOT / "docs/guidelines/model_allocation_guide.md").read_text(encoding="utf-8")
        ad = (REPO_ROOT / "docs/guidelines/antigravity_adapter.md").read_text(encoding="utf-8")
        s1 = ma.split("## 7. ", 1)[1]
        s2 = ad.split("### 4.1 ", 1)[1].split("## 5.", 1)[0]
        lf_bytes = len(s1.encode("utf-8")) + len(s2.encode("utf-8"))
        crlf_bytes = len(s1.replace("\n", "\r\n").encode("utf-8")) + len(s2.replace("\n", "\r\n").encode("utf-8"))
        self.assertLess(lf_bytes, 4571)
        self.assertLess(crlf_bytes, 4595)
        self.assertIn("agent_def_phase_addon.md", s1)
        self.assertIn("agent_def_phase_addon.md", s2)
        self.assertIn("1 ターンバッチ実行指針", ma)

        for rel in (
            "docs/guidelines/agent_distribution_guide.md",
            "docs/guidelines/multi_tool_setup_guide.md",
            "docs/guidelines/dada_architecture_overview.md",
        ):
            head_60 = "\n".join((REPO_ROOT / rel).read_text(encoding="utf-8").splitlines()[:60])
            self.assertIn("目的別ジャンプ目次", head_60, msg=rel)
            self.assertIn("| :--- |", head_60, msg=rel)

        agents_len = (REPO_ROOT / ".agents/AGENTS.md").stat().st_size
        self.assertLessEqual(agents_len, 10500)

    def test_tc006_and_tc007_dada_verify_doc_cache_l1_skip_and_auto_snapshot(self) -> None:
        """TC-006, TC-007 (UNIT-002 / REQ-003): 文書単位部分キャッシュ・L1送信スキップ・破損回復・auto-snapshot境界。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True)
            sw105 = art / "SW105_ソフトウェア要求仕様書.md"
            swp6 = art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md"
            sw105.write_text(
                "# SW105\n- **文書ID**: SW105\n\n## 4. 機能要求\n\n#### REQ-001: サンプル\n"
                "- **概要**: 結果を保存する。\n- **異常系**: 不正入力時に終了コード1を返す。\n"
                "- **検証条件 (Acceptance Criteria)**: 1秒以内に終了コード0を返す。\n- **優先度**: Must\n",
                encoding="utf-8",
            )
            swp6.write_text(
                "# SWP6\n- **文書ID**: SWP6\n\n## 4. テストシナリオと項目詳細（計画）\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | 保存確認 | なし | valid | 終了コード0 | 自動 |\n"
                "### 網羅性の確認\n- 全REQ-ID数: 1件 / 対応TC作成済み: 1件 / 差し戻し中: 0件\n",
                encoding="utf-8",
            )

            # 1回目: 2文書キャッシュ保存（phase="all" で SW105 と SWP6 の双方を検証）
            r1 = dada_verify.run_verification(root=root, phase="all", decision1="off", skip_regression=True)
            self.assertEqual(r1["doc_cache_hits"], 0)

            # 2回目: SWP6 のみ変更 → SW105 は doc_verify_cache HIT で asdoq_lint/style_check 再計算0回
            swp6.write_text(swp6.read_text(encoding="utf-8") + "\n<!-- changed -->\n", encoding="utf-8")
            with mock.patch.object(
                dada_verify.asdoq_lint, "analyze_document_layer0", wraps=dada_verify.asdoq_lint.analyze_document_layer0
            ) as m_l0, mock.patch.object(
                dada_verify.style_check, "lint_markdown_style", wraps=dada_verify.style_check.lint_markdown_style
            ) as m_st:
                r2 = dada_verify.run_verification(root=root, phase="all", decision1="off", skip_regression=True)
            self.assertGreaterEqual(r2["doc_cache_hits"], 1)
            self.assertEqual(m_l0.call_count, 1)
            self.assertEqual(m_st.call_count, 1)

            # --no-cache 時は全文書再走査
            r_nc = dada_verify.run_verification(root=root, phase="all", decision1="off", reuse_cache=False, skip_regression=True)
            self.assertEqual(r_nc["doc_cache_hits"], 0)

            # 破損 JSON でも継続
            cache_file = root / "docs" / "process" / ".verify_cache.json"
            cache_file.write_text("{broken json", encoding="utf-8")
            r_brk = dada_verify.run_verification(root=root, phase="2", decision1="off", skip_regression=True)
            self.assertIn(r_brk["exit_code"], (0, 1))

            # --changed-ids + --focus-changed 時の L1 スライス除外（影響解析用に最小 SW205 を配置）
            (art / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
                "# SW205\n- **文書ID**: SW205\n\n## 3. ソフトウェア構成\n\n"
                "#### UNIT-001: 変更ユニット\n- **責務**: 処理する。\n- **対応要求**: REQ-001\n"
                "- **公開インターフェース**: なし。\n- **依存先**: なし。\n- **検証条件**: 終了コード0。\n"
                "#### UNIT-002: 範囲外ユニット\n- **責務**: 処理する。\n- **対応要求**: REQ-002\n"
                "- **公開インターフェース**: なし。\n- **依存先**: なし。\n- **検証条件**: 終了コード0。\n",
                encoding="utf-8",
            )
            sw105_big = art / "SW105_ソフトウェア要求仕様書.md"
            sw105_big.write_text(
                "# SW105\n- **文書ID**: SW105\n\n## 4. 機能要求\n\n#### REQ-001: 変更対象\n"
                "- **概要**: 結果を保存する場合、必ず検証を実行する。\n"
                "- **異常系**: 不正入力時に終了コード1を返す。\n"
                "- **検証条件 (Acceptance Criteria)**: 1秒以内に終了コード0を返す。\n- **優先度**: Must\n\n"
                "#### REQ-002: 範囲外\n"
                "- **概要**: 変更範囲外の処理を行う場合、ログを残すこととする。\n"
                "- **異常系**: 異常時は終了コード1を返す。\n"
                "- **検証条件 (Acceptance Criteria)**: 2秒以内に終了コード0を返す。\n- **優先度**: Should\n",
                encoding="utf-8",
            )
            seen_slice_counts = []
            orig_eval = dada_verify.asdoq_lint.evaluate_layer1_decision1

            def _capture_eval(*args, **kwargs):
                seen_slice_counts.append(len(kwargs.get("candidate_slices", [])))
                return orig_eval(*args, **kwargs)

            with mock.patch.object(dada_verify.asdoq_lint, "evaluate_layer1_decision1", side_effect=_capture_eval):
                r_focus = dada_verify.run_verification(
                    root=root,
                    phase="1",
                    input_path=sw105_big,
                    profile="sw105",
                    decision1="off",
                    changed_ids=["REQ-001"],
                    focus_changed=True,
                    reuse_cache=False,
                    skip_regression=True,
                )
            self.assertGreater(r_focus["skipped_l1_slices"], 0)
            self.assertTrue(seen_slice_counts)

            # --auto-snapshot: 複数文書（--input 未指定）は非更新
            r_multi = dada_verify.run_verification(
                root=root, phase="2", decision1="off", skip_regression=True, auto_snapshot=True
            )
            self.assertFalse(r_multi["auto_snapshot_updated"])

            # --auto-snapshot: 単一文書 High=0 は更新（トレース整合のため REQ-001 のみの SW105 へ戻す）、High>=1 は非更新
            (art / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
                "# SW205\n- **文書ID**: SW205\n\n## 3. ソフトウェア構成\n\n"
                "#### UNIT-001: 変更ユニット\n- **責務**: 処理する。\n- **対応要求**: REQ-001\n"
                "- **公開インターフェース**: なし。\n- **依存先**: なし。\n- **検証条件**: 終了コード0。\n",
                encoding="utf-8",
            )
            sw105_big.write_text(
                "# SW105\n- **文書ID**: SW105\n\n## 4. 機能要求\n\n#### REQ-001: サンプル\n"
                "- **概要**: 結果を保存する。\n- **異常系**: 不正入力時に終了コード1を返す。\n"
                "- **検証条件 (Acceptance Criteria)**: 1秒以内に終了コード0を返す。\n- **優先度**: Must\n",
                encoding="utf-8",
            )
            clean_doc = art / "clean.md"
            clean_doc.write_text("# 文書\n\nテスト本文です。\n", encoding="utf-8")
            r_snap_ok = dada_verify.run_verification(
                root=root, phase="1", input_path=clean_doc, profile="general",
                decision1="off", reuse_cache=False, skip_regression=True, auto_snapshot=True,
            )
            self.assertTrue(r_snap_ok["auto_snapshot_updated"])

            dirty_doc = art / "dirty.md"
            dirty_doc.write_text("# 文書\n\n適切に処理する。\n", encoding="utf-8")
            r_snap_ng = dada_verify.run_verification(
                root=root, phase="1", input_path=dirty_doc, profile="general",
                decision1="off", reuse_cache=False, skip_regression=True, auto_snapshot=True,
            )
            self.assertFalse(r_snap_ng["auto_snapshot_updated"])

    def test_tc008_and_tc009_pdf_code_trailing_space_and_manual_rules(self) -> None:
        """TC-008, TC-009 (UNIT-003, UNIT-008 / REQ-004): PDFコード枠末尾半角空白・行継続保護・使い分け規約。"""
        self.assertEqual(office_io._append_pdf_code_trailing_space("python --version"), "python --version ")
        self.assertEqual(office_io._append_pdf_code_trailing_space(""), " ")
        self.assertEqual(office_io._append_pdf_code_trailing_space("python a.py `"), "python a.py `")
        self.assertEqual(office_io._append_pdf_code_trailing_space("python a.py \\"), "python a.py \\")
        self.assertEqual(office_io._append_pdf_code_trailing_space("already "), "already ")
        self.assertEqual(office_io._append_pdf_code_trailing_space("python --version", enabled=False), "python --version")

        # export_md_to_pdf で pdf_code_trailing_space=True / False の両経路が正常終了すること
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            md_p = base / "sample.md"
            md_p.write_text("# 手順\n\n```powershell\npython --version\npython a.py `\n  --flag\n```\n", encoding="utf-8")
            pdf_on = base / "on.pdf"
            pdf_off = base / "off.pdf"
            office_io.export_md_to_pdf(md_p, pdf_on, pdf_code_trailing_space=True)
            office_io.export_md_to_pdf(md_p, pdf_off, pdf_code_trailing_space=False)
            self.assertTrue(pdf_on.is_file() and pdf_on.stat().st_size > 0)
            self.assertTrue(pdf_off.is_file() and pdf_off.stat().st_size > 0)

        parser = office_io.build_parser()
        args = parser.parse_args(["export", "--input", "a.md", "--output", "a.pdf", "--no-pdf-code-trailing-space"])
        self.assertTrue(args.no_pdf_code_trailing_space)

        manual = (REPO_ROOT / "docs/templates/dist/USER_MANUAL_TEMPLATE.md").read_text(encoding="utf-8")
        dist_guide = (REPO_ROOT / "docs/guidelines/agent_distribution_guide.md").read_text(encoding="utf-8")
        self.assertIn("コピー＆ペースト対象のみに限定", manual)
        self.assertIn("コピー＆ペースト対象（コマンドやチャット例文）のみ", dist_guide)
        self.assertIn("表A-2", dist_guide)

    def test_tc010_r2_workflow_separation_node24_and_zip_replace(self) -> None:
        """TC-010 (UNIT-008 / REQ-005): 方式R2隔離保管・FIXED_ZIP_NAME置換・Node.js 24版数・禁止語0件。"""
        dist_guide = (REPO_ROOT / "docs/guidelines/agent_distribution_guide.md").read_text(encoding="utf-8")
        pages_yml = (REPO_ROOT / "docs/templates/dist/workflows/pages.yml").read_text(encoding="utf-8")
        release_yml = (REPO_ROOT / "docs/templates/dist/workflows/release.yml").read_text(encoding="utf-8")
        site_html = (REPO_ROOT / "docs/templates/dist/site/index.html").read_text(encoding="utf-8")

        self.assertIn("docs/dist/workflows/pages.yml", dist_guide)
        self.assertIn("FIXED_ZIP_NAME", pages_yml)
        self.assertIn("_site/index.html", pages_yml)
        for new_act in (
            "actions/checkout@v5",
            "actions/configure-pages@v6",
            "actions/upload-pages-artifact@v5",
            "actions/deploy-pages@v5",
        ):
            self.assertIn(new_act, pages_yml)
        for new_act in ("actions/checkout@v5", "actions/setup-python@v7"):
            self.assertIn(new_act, release_yml)
        for old_act in (
            "actions/checkout@v4",
            "actions/setup-python@v5",
            "actions/configure-pages@v5",
            "actions/upload-pages-artifact@v3",
            "actions/deploy-pages@v4",
        ):
            self.assertNotIn(old_act, pages_yml)
            self.assertNotIn(old_act, release_yml)
        for term, pat in _SITE_DEV_PATTERNS:
            self.assertIsNone(pat.search(site_html), msg=f"禁止語混入: {term}")

    def test_tc012_model_four_tiers_and_deterministic_separation_rule(self) -> None:
        """TC-012 (UNIT-008 / REQ-006): 4区分推奨テンプレート・必須見出し・20pt/2回分離基準・禁止モデル名0件。"""
        manual = (REPO_ROOT / "docs/templates/dist/USER_MANUAL_TEMPLATE.md").read_text(encoding="utf-8")
        adp = (REPO_ROOT / "docs/guidelines/agent_design_principles.md").read_text(encoding="utf-8")
        self.assertIn("AI モデル・思考水準の推奨目安", manual)
        self.assertIn("eval_report.md", manual)
        for tier in ("標準推奨", "軽量・節約版", "上位推奨", "非推奨"):
            self.assertIn(tier, manual)
        self.assertIn("20 ポイント", adp)
        self.assertIn("2 回", adp)
        self.assertIsNone(_MODEL_ID_PATTERN.search(manual))
        self.assertIsNone(_MODEL_ID_PATTERN.search(adp))

    def test_tc013_and_tc014_release_audit_deleted_detection_and_guides(self) -> None:
        """TC-013, TC-014 (UNIT-004, UNIT-008 / REQ-007): Git削除ファイル検知・フォールバック・第5節/追補様式。"""
        p5 = (REPO_ROOT / "docs/process/phase5_evaluation_guide.md").read_text(encoding="utf-8")
        rev = (REPO_ROOT / "docs/guidelines/revision_guide.md").read_text(encoding="utf-8")
        self.assertIn("検収承認〜リリース直前チェックリスト", p5)
        self.assertIn("git status --short", p5)
        self.assertIn("R-ADD-001", rev)
        self.assertIn("phase5_evaluation_guide.md", rev)

        # TC-013: 一時 git init リポジトリで追跡済みファイルを削除 → exit_code=1 & 相対パス報告
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            (repo / "keep.txt").write_text("ok\n", encoding="utf-8")
            (repo / "victim.txt").write_text("delete me\n", encoding="utf-8")
            subprocess.run(["git", "init"], cwd=str(repo), check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo), check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo), check=True)
            subprocess.run(["git", "add", "."], cwd=str(repo), check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=str(repo), check=True, capture_output=True)
            (repo / "victim.txt").unlink()

            res_del = release_audit.audit_repository(repo, scope="git-tracked")
            self.assertEqual(res_del["exit_code"], 1)
            self.assertEqual(res_del["deleted_scan_status"], "executed")
            del_files = [f["file"] for f in res_del["findings"] if f.get("rule") == "git_deleted_file"]
            self.assertIn("victim.txt", del_files)

        # TC-014: git status 失敗時は終了コード2にせず warning_unavailable で継続
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            (repo / "hello.txt").write_text("clean\n", encoding="utf-8")
            with mock.patch.object(release_audit, "_run_git_command", return_value=(128, "", "fatal")):
                res_fb = release_audit.audit_repository(repo, scope="git-tracked")
            self.assertEqual(res_fb["exit_code"], 0)
            self.assertEqual(res_fb["deleted_scan_status"], "warning_unavailable")

    def test_tc015_eval_harness_strip_markdown_and_version_sync(self) -> None:
        """TC-015 (UNIT-005, UNIT-008, UNIT-009 / REQ-008): アサーション2原則・strip_markdown境界・版数7.3.5。"""
        addon = (REPO_ROOT / "docs/guidelines/agent_def_phase_addon.md").read_text(encoding="utf-8")
        self.assertIn("Markdown 装飾を許容する設計", addon)
        self.assertIn("メタ引用禁止", addon)

        case_strict = {
            "ev_id": "EV-T1",
            "required_elements": ["決定論的補助ツール"],
            "forbidden_elements": [],
            "rubric": [{"id": "r1", "criterion": "ok"}],
        }
        decorated = "方針は **`決定論的補助ツール`** へ分離します。"
        res_off = eval_harness._deterministic_evaluate_text(case_strict, decorated, strip_markdown=False)
        res_on = eval_harness._deterministic_evaluate_text(case_strict, decorated, strip_markdown=True)
        self.assertEqual(res_off["status"], "PASS")

        case_space = {
            "ev_id": "EV-T2",
            "required_elements": ["決定論的補助ツールへ分離"],
            "forbidden_elements": [],
            "rubric": [{"id": "r1", "criterion": "ok"}],
        }
        decorated_split = "**`決定論的補助ツール`**へ分離します。"
        self.assertEqual(
            eval_harness._deterministic_evaluate_text(case_space, decorated_split, strip_markdown=False)["status"],
            "FAIL",
        )
        self.assertEqual(
            eval_harness._deterministic_evaluate_text(case_space, decorated_split, strip_markdown=True)["status"],
            "PASS",
        )

        # CLI --strip-markdown パース確認
        args = eval_harness.build_arg_parser().parse_args(["--cases", "x.json", "--strip-markdown"])
        self.assertTrue(args.strip_markdown)

        # 版数・LICENSE 同期確認（連続マイナ改訂互換の semver 判定。README.md / LICENSE 不在の導入先案件では安全にスキップ）
        ver_str = (REPO_ROOT / ".agents/DADA_VERSION").read_text(encoding="utf-8").strip()
        m_ver = re.match(r"^(\d+)\.(\d+)\.(\d+)$", ver_str)
        self.assertIsNotNone(m_ver, msg=f"DADA_VERSION が semver 形式ではありません: {ver_str}")
        ver_tuple = tuple(int(g) for g in m_ver.groups())
        self.assertGreaterEqual(ver_tuple, (7, 3, 5))

        readme_path = REPO_ROOT / "README.md"
        if readme_path.is_file():
            readme_txt = readme_path.read_text(encoding="utf-8")
            if "DADA Process" in readme_txt:
                self.assertRegex(readme_txt, r"v7\.3\.[5-9]\d*|v[89]\.\d+\.\d+")
                self.assertIn("多義的接続表現", readme_txt)
                self.assertIn("ISO/IEC/IEEE 26514", readme_txt)
                self.assertIn("82079-1", readme_txt)
        upgrade_txt = (REPO_ROOT / "docs/guidelines/upgrade_guide.md").read_text(encoding="utf-8")
        self.assertRegex(upgrade_txt, r"v7\.3\.[5-9]\d*|v[89]\.\d+\.\d+")
        license_path = REPO_ROOT / "LICENSE"
        if license_path.is_file():
            license_txt = license_path.read_text(encoding="utf-8")
            if "DADAProcess" in license_txt:
                for kw in (
                    "MIT License", "ADL 1.1", "yomiyasu", "v7.3.5",
                    "ISO/IEC/IEEE 26514", "82079-1", "DITA", "Ausubel", "Sweller", "Carroll", "多義的接続表現",
                ):
                    self.assertIn(kw, license_txt, msg=f"LICENSE 記載欠落: {kw}")


if __name__ == "__main__":
    unittest.main()
