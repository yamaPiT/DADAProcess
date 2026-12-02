#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v720_enhancements.py
バージョン番号：1.0.0
作成日：2026-12-02
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.0 改訂で追加・改善した機能群（項目1・5・6・7・8・9）を網羅的に検証する
    統合回帰テストスイート。長大段落・1行詰め込み記述の境界値検出と重複統合、
    asdoq_lint 頻出偽陽性5パターンの抑止と真陽性維持、style_check スナップショット運用、
    環境事前棚卸し手順、context-reset フェーズ限定指定、および同期表テンプレートを検証する。
対応機能ID（トレーサビリティ）：
    UNIT-001, UNIT-002, UNIT-003, UNIT-004, UNIT-007, UNIT-008, UNIT-009, UNIT-010, UNIT-012
    (REQ-001, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009) / TC-001, TC-002, TC-010, TC-011, TC-012, TC-014, TC-015, TC-018
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import asdoq_lint  # noqa: E402
import dada_verify  # noqa: E402
import style_check  # noqa: E402


class TestV720Enhancements(unittest.TestCase):
    """DADA Process v7.2.0 機能改善回帰テストクラス。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")

    def test_tc001_long_paragraph_boundaries_and_exclusions(self) -> None:
        """TC-001 (UNIT-001, UNIT-002 / REQ-001): 長大段落の文数/文字数OR境界と除外要素（コード/表/見出し/引用）を検証する。"""
        # Arrange (準備): 4文180字・6文180字・3文260字・9文350字・3文410字および除外要素を含む文書を作成する
        p_ok = ("あ" * 44 + "。") * 4  # 4文180字
        p_warn_sent = ("あ" * 29 + "。") * 6  # 6文180字
        p_warn_char = ("あ" * 86 + "。") * 3  # 3文261字
        p_mid_sent = ("あ" * 38 + "。") * 9  # 9文351字
        p_mid_char = ("あ" * 136 + "。") * 3  # 3文411字
        long_code = "\n".join([("x" * 100 + "。") * 5 for _ in range(2)])
        doc = (
            f"# テスト文書\n\n{p_ok}\n\n{p_warn_sent}\n\n{p_warn_char}\n\n"
            f"{p_mid_sent}\n\n{p_mid_char}\n\n"
            f"```python\n{long_code}\n```\n\n"
            f"| 列1 | 列2 |\n| :--- | :--- |\n| {'い' * 450} | 値 |\n\n"
            f"> {'う' * 450}。\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "sample.md"
            md_path.write_text(doc, encoding="utf-8")
            style_findings, _ = style_check.lint_markdown_style(md_path)

        # Act (実行): asdoq_lint 側の構造検出を実行する
        l0 = asdoq_lint.analyze_document_layer0(doc, self.ruleset, profile="general")
        para_lint = [f for f in l0["confirmed_findings"] if f["rule_id"] == "STRUCT-LONG-PARA"]
        para_style = [f for f in style_findings if "長大段落" in f["category"]]

        # Assert (検証): 要確認2件・Mid2件が両ツールで正確に一致し、4文180字と除外要素は0件となること
        self.assertEqual([f["severity"] for f in para_lint], ["要確認", "要確認", "Mid", "Mid"])
        self.assertEqual([f["severity"] for f in para_style], ["要確認", "要確認", "Mid", "Mid"])

    def test_tc002_dense_field_detection_and_deduplication(self) -> None:
        """TC-002 (UNIT-001, UNIT-002, UNIT-003 / REQ-001): 1行詰め込み境界・展開免除・直交重複排除を検証する。"""
        # Arrange (準備): 230字/330字の詰め込み行と、サブ箇条書き展開済みフィールドを含む文書を用意する
        v_warn = "あ" * 230
        v_mid = "い" * 330
        doc = (
            "#### REQ-001: テスト\n"
            f"- **入力 / 処理 / 出力**: {v_warn}\n"
            f"- **異常系**: {v_mid}\n"
            "- **検証条件**: 展開済みであるため検出されない。\n"
            + ("  - 条件1: " + ("う" * 240) + "\n")
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "dense.md"
            md_path.write_text(doc, encoding="utf-8")
            style_findings, _ = style_check.lint_markdown_style(md_path)

        # Act (実行): asdoq_lint の抽出結果と style_check 結果を dada_verify.deduplicate_findings で統合する
        l0 = asdoq_lint.analyze_document_layer0(doc, self.ruleset, profile="sw105")
        dense_lint = [f for f in l0["confirmed_findings"] if f["rule_id"] == "STRUCT-DENSE-FIELD"]
        dense_style = [f for f in style_findings if "1行詰め込み" in f["category"]]

        combined = []
        for f in dense_lint:
            combined.append({
                "source": "asdoq_lint",
                "file": "dense.md",
                "line": f["line"],
                "severity": f["severity"],
                "rule_id": f["rule_id"],
                "category": "C5_readability",
                "message": f["matched"],
                "hint": f["hint"],
            })
        for f in dense_style:
            combined.append({
                "source": "style_check",
                "file": "dense.md",
                "line": f["line"],
                "severity": f["severity"],
                "rule_id": "",
                "category": f["category"],
                "message": f["message"],
                "hint": f["hint"],
            })
        deduped, removed = dada_verify.deduplicate_findings(combined)

        # Assert (検証): 230字=要確認・330字=Mid・展開済=0件で、統合時に2件重複排除されること
        self.assertEqual([f["severity"] for f in dense_lint], ["要確認", "Mid"])
        self.assertEqual([f["severity"] for f in dense_style], ["要確認", "Mid"])
        self.assertEqual(removed, 2)
        self.assertEqual(len(deduped), 2)

    def test_tc010_five_false_positive_patterns_suppressed(self) -> None:
        """TC-010 (UNIT-001, UNIT-004 / REQ-005): 頻出偽陽性5パターンの正当文が0件になることを検証する。"""
        # Arrange (準備): 5パターンすべての正当な日本語表現を含む文書を作成する
        doc = (
            "# 正常文チェック\n\n"
            "**①現在地**: Phase 3。**②判断の根拠**: 設計済み。**③次の一手**: 実装へ進む。\n\n"
            "端数を切り捨てる。在庫を引き当てる。計画を立てる。新規条件を充てる。\n\n"
            "同時実行および入力時や完了時、検出時、実行日時の欠落時、未指定時は安全に中断する。\n\n"
            "システムは設定を読み込む。利用者は「起動方法を教えてください。」と質問する。\n\n"
            "| 対象 | 役割 |\n| :--- | :--- |\n| 入力と検証 | 処理と結果の整合 |\n"
        )

        # Act (実行): Layer 0 解析を実行する
        l0 = asdoq_lint.analyze_document_layer0(doc, self.ruleset, profile="general")
        hit_ids = {f["rule_id"] for f in l0["confirmed_findings"]}

        # Assert (検証): 対象5ルールが1件も誤検出されないこと
        for rid in ("RULE-809", "RULE-609", "RULE-504", "RULE-506", "RULE-206"):
            self.assertNotIn(rid, hit_ids, msg=f"{rid} false positive in: {l0['confirmed_findings']}")

    def test_tc011_true_positives_and_validate_dict_still_work(self) -> None:
        """TC-011 (UNIT-001, UNIT-004 / REQ-005): 5パターンの真陽性違反検出と辞書検証終了コード0を確認する。"""
        # Arrange (準備): 5パターンそれぞれの真陽性違反文を含むテスト文書を作成する
        doc = (
            "# 違反文チェック\n\n"
            "④手順を確認する。\n\n"
            "対象データが存在してる。\n\n"
            "エラーの時は待機する。\n\n"
            "手順を実行します。条件は固定である。\n\n"
            "管理者と一般ユーザーおよび監査人の権限の初期値を変える。\n"
        )

        # Act (実行): Layer 0 解析および --validate-dict CLI を実行する
        l0 = asdoq_lint.analyze_document_layer0(doc, self.ruleset, profile="general")
        hit_ids = {f["rule_id"] for f in l0["confirmed_findings"]}
        out_buf = io.StringIO()
        with redirect_stdout(out_buf):
            rc_dict = asdoq_lint.main(["--validate-dict", "--summary"])

        # Assert (検証): 全5ルールの真陽性を検出し、辞書検証は終了コード0であること
        self.assertEqual(rc_dict, 0, msg=out_buf.getvalue())
        for rid in ("RULE-809", "RULE-609", "RULE-504", "RULE-506", "RULE-206"):
            self.assertIn(rid, hit_ids, msg=f"{rid} missed in: {l0['confirmed_findings']}")

    def test_tc012_style_verify_mismatch_prints_snapshot_guidance_and_skills_document_it(self) -> None:
        """TC-012 (UNIT-002, UNIT-008, UNIT-012 / REQ-006): verify差分時の再取得案内と3スキルの運用明文化を検証する。"""
        # Arrange (準備): 一時スナップショットディレクトリ隔離下で数値変更前後のMarkdownファイルを準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            doc_path = tmp_root / "spec.md"
            snap_dir = tmp_root / ".style_snapshots"
            doc_path.write_text("# 仕様\n\n上限は 10 件とする。\n", encoding="utf-8")
            with mock.patch.object(style_check, "SNAPSHOT_DIR", snap_dir):
                with redirect_stdout(io.StringIO()):
                    style_check.main(["snapshot", "--input", str(doc_path), "--summary"])
                doc_path.write_text("# 仕様\n\n上限は 20 件とする。\n", encoding="utf-8")

                # Act (実行): verify を実行し、作成スキル3本の記述も読み取る
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = style_check.main(["verify", "--input", str(doc_path)])

        skills = [
            ".agents/skills/requirements-engineer/SKILL.md",
            ".agents/skills/test-engineer/SKILL.md",
            ".agents/skills/architect/SKILL.md",
        ]

        # Assert (検証): 終了コード1と snapshot 再取得案内が出力され、3スキルに運用手順が存在すること
        self.assertEqual(rc, 1, msg=out_buf.getvalue())
        self.assertIn("style_check.py snapshot --input", out_buf.getvalue())
        for rel in skills:
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("snapshot", txt, msg=rel)
            self.assertIn("verify", txt, msg=rel)
            self.assertIn("表現推敲時", txt, msg=rel)

    def test_tc014_tc015_tc018_process_skills_and_templates_updated(self) -> None:
        """TC-014 / TC-015 / TC-018 (UNIT-007, UNIT-008, UNIT-009, UNIT-010 / REQ-007, REQ-008, REQ-009): 環境棚卸し・--phase指定・同期表・段落分割ルール配置を検証する。"""
        # Arrange (準備): 検証対象のスキル・テンプレート・ガイドラインのパスを定義する
        rev_paths = (
            ".agents/skills/requirements-reviewer/SKILL.md",
            ".agents/skills/test-reviewer/SKILL.md",
            ".agents/skills/architecture-reviewer/SKILL.md",
        )

        # Act (実行): 改訂された自然言語ファイル一式を読み込む
        architect_txt = (REPO_ROOT / ".agents/skills/architect/SKILL.md").read_text(encoding="utf-8")
        ctx_txt = (REPO_ROOT / ".agents/skills/context-reset/SKILL.md").read_text(encoding="utf-8")
        p2_tmpl = (REPO_ROOT / "docs/templates/agent/phase2_agent_eval_spec_template.md").read_text(encoding="utf-8")
        p3_tmpl = (REPO_ROOT / "docs/templates/agent/phase3_agent_design_template.md").read_text(encoding="utf-8")
        rules_txt = (REPO_ROOT / "docs/guidelines/asdoq_writing_rules.md").read_text(encoding="utf-8")
        rev_texts = {rel: (REPO_ROOT / rel).read_text(encoding="utf-8") for rel in rev_paths}

        # Assert (検証): 環境棚卸し・--phase指定・同期表・段落分割ルールおよび助詞保持記載が存在すること
        self.assertIn("事前棚卸し", architect_txt)
        self.assertIn("ランタイム版数", architect_txt)
        self.assertIn("テストランナー", architect_txt)
        self.assertIn("python tools/dada_verify.py --phase <完了Phase番号> --summary", ctx_txt)
        self.assertIn("Phase 3確定パスとの実行前同期方針", p2_tmpl)
        self.assertIn("表9：模擬ファイルパス同期表", p3_tmpl)
        self.assertIn("表10：トレーサビリティ表", p3_tmpl)
        self.assertIn("表11：ポカヨケ適用状況一覧", p3_tmpl)
        self.assertIn("1段落1トピック", rules_txt)
        self.assertIn("欠落したとき", rules_txt)
        for rev_rel, rev_txt in rev_texts.items():
            self.assertIn("段落分割", rev_txt, msg=rev_rel)


if __name__ == "__main__":
    unittest.main()
