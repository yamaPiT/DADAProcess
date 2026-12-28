#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v734_improvements.py
バージョン番号：1.0.0
作成日：2026-12-26
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.3.4 改善改訂（REQ-001〜REQ-007 / UNIT-001〜UNIT-009 / TC-001〜TC-011）の
    全プログラム機能および自然言語規約・テンプレートの決定論的検証を行う高速自動テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-009 (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007)
    / TC-001, TC-002, TC-003, TC-004, TC-005, TC-006, TC-007, TC-008, TC-009, TC-010, TC-011
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

# リポジトリルートおよび tools/ を検索パスへ追加する
REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import agent_def_check  # noqa: E402
import asdoq_lint  # noqa: E402
import dada_benchmark  # noqa: E402
import dada_check  # noqa: E402
import dada_verify  # noqa: E402
import release_audit  # noqa: E402
import setup_adapter  # noqa: E402
import style_check  # noqa: E402


def _make_minimal_sw_docs(root: Path, swp6_judge: str = "**判定: Pass**（全1件 Pass、Fail 0件・Skip 0件）") -> Path:
    """模擬リポジトリに最小の SW105 / SWP6 / SW205 を配置する。"""
    art = root / "docs" / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    (art / "SW105_ソフトウェア要求仕様書.md").write_text(
        "# SW105\n"
        "- **文書ID**: SW105\n"
        "## 4. 機能要求\n"
        "#### REQ-001: サンプル要求\n"
        "- **概要**: 正常に保存する。\n"
        "- **異常系**: 不正入力時に終了コード1を返す。\n"
        "- **検証条件 (Acceptance Criteria)**: 1秒以内に終了コード0を返す。\n"
        "- **優先度**: Must\n",
        encoding="utf-8",
    )
    (art / "SWP6_ソフトウェア総合テスト仕様書・報告書.md").write_text(
        "# SWP6\n"
        "- **文書ID**: SWP6\n"
        "## 4. テストシナリオと項目詳細（計画）\n"
        "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        "| TC-001 | REQ-001 | 保存確認 | なし | valid | 終了コード0 | 手動 |\n"
        "### 網羅性の確認\n"
        "- 全REQ-ID数: 1件 / 対応TC作成済み: 1件 / 差し戻し中: 0件\n"
        "## 5. テスト実行結果\n"
        "### 5.2 結果詳細\n"
        "| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        "| TC-001 | 2026-12-26 | Pass | 終了コード0 | なし |\n"
        "## 6. 総合判定と不具合報告\n"
        "### 6.2 総合判定\n"
        f"{swp6_judge}\n",
        encoding="utf-8",
    )
    (art / "SW205_ソフトウェアアーキテクチャ設計書.md").write_text(
        "# SW205\n"
        "- **文書ID**: SW205\n"
        "## 3. ソフトウェア構成（静的構造）\n"
        "#### UNIT-001: サンプルユニット\n"
        "- **責務**: 保存する。\n"
        "- **対応要求**: REQ-001\n"
        "- **公開インターフェース**: save() -> int\n"
        "- **依存先**: なし\n"
        "- **検証条件**: 1秒以内に0を返す。\n"
        "## 8. その他・特記事項\n"
        "### 8.3 トレーサビリティ表\n"
        "| 要求ID (SW105) | 対応設計ユニットID |\n"
        "| :--- | :--- |\n"
        "| REQ-001 | UNIT-001 |\n",
        encoding="utf-8",
    )
    return art


def _make_http_error(code: int, body: str) -> urllib.error.HTTPError:
    """テスト用の HTTPError インスタンスを作成する。"""
    return urllib.error.HTTPError(
        url="https://generativelanguage.googleapis.com/v1beta/decisions",
        code=code,
        msg=f"HTTP {code}",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(body.encode("utf-8")),
    )


class TestV734Improvements(unittest.TestCase):
    """DADA v7.3.4 改善改訂の単体・総合テスト（TC-001〜TC-011）。"""

    def test_tc001_sanitize_root_display_all_platforms_and_missing_root(self) -> None:
        """TC-001 (UNIT-001 / REQ-001): 4環境パスが常に <repo-root> へ正規化され、不存在ルートで終了2を返す。"""
        # Arrange (準備): 4種の模擬ルートパスと不存在ルートを用意する
        sample_paths = [
            Path("C:\\" + "Users\\" + "alice" + "\\proj"),
            Path("/" + "home/" + "alice" + "/proj"),
            Path("/tmp/ci_proj"),
            Path("/var/folders/x/y/proj"),
        ]
        missing = REPO_ROOT / "__definitely_missing_root_v734__"

        # Act / Assert (実行・検証): 両ツールが常に <repo-root> を返し、不存在ルートで終了2を返す
        for p in sample_paths:
            self.assertEqual(release_audit._sanitize_root_display(p), "<repo-root>")
            self.assertEqual(dada_benchmark._sanitize_root_display(p), "<repo-root>")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc_audit = release_audit.main(["--root", str(missing), "--summary"])
            rc_bench = dada_benchmark.main(["--root", str(missing), "--summary"])
        self.assertEqual(rc_audit, 2)
        self.assertEqual(rc_bench, 2)

    def test_tc002_js_ts_and_python_skip_detection_and_allow_comments(self) -> None:
        """TC-002 (UNIT-002 / REQ-001): JS/TS Skip 6種・Python 7種・許可コメント（// と #）・空理由を検証する。"""
        # Arrange (準備): リテラル誤検知を避けて各 Skip 構文を動的に組み立てる
        js_calls = [
            "test." + "skip('a', () => {});",
            "test." + "fixme('b', () => {});",
            "it." + "skip('c', () => {});",
            "describe." + "skip('d', () => {});",
            "test.describe." + "skip('e', () => {});",
            "test.describe." + "fixme('f', () => {});",
        ]
        py_calls = [
            "self." + "skipTest('r')",
            "unittest." + "skip('r')",
            "unittest." + "skipIf(True, 'r')",
            "unittest." + "skipUnless(False, 'r')",
            "pytest." + "skip('r')",
            "pytest.mark." + "skip",
            "pytest.mark." + "skipif(True)",
        ]
        allow_js = "// " + "dada:allow-optional-skip "
        allow_py = "# " + "dada:allow-optional-skip "

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "tests").mkdir()
            docs = dada_check.load_docs(root)

            # Act / Assert (実行・検証): JS/TS 無許可6種すべて High、// 理由ありで0件、理由空でHigh
            for idx, call in enumerate(js_calls):
                f = root / "tests" / f"sample_{idx}.spec.ts"
                f.write_text(call + "\n", encoding="utf-8")
                sec_ng = dada_check.check_code(root, docs)
                self.assertGreaterEqual(sec_ng.counts()[dada_check.HIGH], 1, msg=call)

                f.write_text(f"{allow_js}optional-dep\n{call}\n", encoding="utf-8")
                sec_ok = dada_check.check_code(root, docs)
                self.assertEqual(sec_ok.counts()[dada_check.HIGH], 0, msg=call)

                f.write_text(f"{allow_js}   \n{call}\n", encoding="utf-8")
                sec_empty = dada_check.check_code(root, docs)
                self.assertGreaterEqual(sec_empty.counts()[dada_check.HIGH], 1, msg=call)
                f.unlink()

            # Act / Assert (実行・検証): Python 7種無許可 High、# 理由ありで0件
            for idx, call in enumerate(py_calls):
                f = root / "tests" / f"test_py_{idx}.py"
                f.write_text(call + "\n", encoding="utf-8")
                sec_ng = dada_check.check_code(root, docs)
                self.assertGreaterEqual(sec_ng.counts()[dada_check.HIGH], 1, msg=call)

                f.write_text(f"{allow_py}optional-dep\n{call}\n", encoding="utf-8")
                sec_ok = dada_check.check_code(root, docs)
                self.assertEqual(sec_ok.counts()[dada_check.HIGH], 0, msg=call)
                f.unlink()

    def test_tc003_pre_review_mode_and_deduplication(self) -> None:
        """TC-003 (UNIT-002, UNIT-003 / REQ-002): --pre-review 判定・二重計上排除・未解消High維持・キャッシュ分離。"""
        # Arrange (準備): ケースA（再確認待ちHigh 1件のみ）とケースB（対応中/未対応/Open High 1件）を用意
        with tempfile.TemporaryDirectory() as tmpdir:
            root_a = Path(tmpdir) / "case_a"
            art_a = _make_minimal_sw_docs(root_a)
            (art_a / "BUG101_バグ管理表.md").write_text(
                "# BUG101\n"
                "| バグID | 発生日 | 発生機能 | 重要度 | 期待値 | 原因 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| B001 | 2026-12-26 | f1 | High | d1 | fix1 | 解決済（再確認待ち） |\n",
                encoding="utf-8",
            )

            # Act (実行): ケースAを通常モードと --pre-review モードで実行
            res_default = dada_verify.run_verification(
                root=root_a, phase="4", decision1="off", reuse_cache=True, no_report=False, pre_review=False
            )
            res_pre = dada_verify.run_verification(
                root=root_a, phase="4", decision1="off", reuse_cache=True, no_report=False, pre_review=True
            )

            # Assert (検証): 通常は High=1（二重計上なし）・終了1、pre-review は High=0・終了0・mode=pre-review
            self.assertEqual(res_default["counts"][dada_verify.HIGH], 1, msg=res_default["findings"])
            self.assertEqual(res_default["exit_code"], 1)
            self.assertEqual(res_pre["counts"][dada_verify.HIGH], 0, msg=res_pre["findings"])
            self.assertGreaterEqual(res_pre["counts"][dada_verify.CHECK], 1)
            self.assertEqual(res_pre["exit_code"], 0)
            self.assertIn("mode=pre-review", res_pre["summary_line"])
            self.assertIn("mode=`pre-review`", res_pre["report_markdown"])
            # キャッシュが混用されないことを確認する
            res_default_again = dada_verify.run_verification(
                root=root_a, phase="4", decision1="off", reuse_cache=True, no_report=False, pre_review=False
            )
            self.assertEqual(res_default_again["counts"][dada_verify.HIGH], 1)
            self.assertEqual(res_default_again["exit_code"], 1)

            # ケースB: 対応中 / 未対応 / Open は --pre-review でも High 停止
            for st in ("対応中", "未対応", "Open"):
                root_b = Path(tmpdir) / f"case_b_{st}"
                art_b = _make_minimal_sw_docs(root_b)
                (art_b / "BUG101_バグ管理表.md").write_text(
                    "# BUG101\n"
                    "| バグID | 発生日 | 発生機能 | 重要度 | 期待値 | 原因 | ステータス |\n"
                    "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                    f"| B002 | 2026-12-26 | f2 | High | d2 | fix2 | {st} |\n",
                    encoding="utf-8",
                )
                res_b = dada_verify.run_verification(
                    root=root_b, phase="4", decision1="off", reuse_cache=False, no_report=True, pre_review=True
                )
                self.assertEqual(res_b["counts"][dada_verify.HIGH], 1, msg=f"status={st}")
                self.assertEqual(res_b["exit_code"], 1, msg=f"status={st}")

    def test_tc004_hints_judge_line_closed_residual_and_tag_style(self) -> None:
        """TC-004 (UNIT-002 / REQ-002): 誘導文言・6.2節判定・プレースホルダ異常・Closed残留・ASDoQタグゆれ。"""
        # Arrange (準備): 実績行 Pass 版・プレースホルダ版を用意し、Closed ID残留・全角タグを配置する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_ok = Path(tmpdir) / "ok"
            art_ok = _make_minimal_sw_docs(root_ok, swp6_judge="**判定: Pass**（全20件 Pass、Fail 0件・Skip 0件）")
            (art_ok / "BUG101_バグ管理表.md").write_text(
                "# BUG101\n"
                "| バグID | 発生日 | 発生機能 | 重要度 | 期待値 | 原因 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| B001 | 2026-12-26 | f1 | High | d1 | fix1 | Closed |\n",
                encoding="utf-8",
            )
            (art_ok / "TM101_トレーサビリティマトリクス.md").write_text(
                "# TM101\n"
                "| 要求ID (SW105) | 設計ユニットID (SW205) | テストID (SWP6) | Phase 5連携 | 備考 |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| REQ-001 | UNIT-001 | TC-001 | なし | B001 再確認待ち |\n",
                encoding="utf-8",
            )
            (art_ok / "REV101_Test.md").write_text(
                "# REV101\n"
                "| 指摘ID | 発生日 | 箇所 | 重要度 | 指摘内容 | 対応結果 | ステータス |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| R001 | 2026-12-26 | SWP6 | High | 【ASDoQ:整合性-無矛盾性】指摘 | 修正中 | 対応中 |\n",
                encoding="utf-8",
            )

            # Act (実行): report と status を実行
            docs_ok = dada_check.load_docs(root_ok)
            sec_rep = dada_check.check_report(root_ok, docs_ok)
            sec_st = dada_check.check_status(root_ok)

            # Assert (検証): 6.2未記入誤認なし・Closed残留 Mid・タグゆれ要確認・誘導文言2語句
            self.assertFalse(any("6.2の総合判定" in f.message for f in sec_rep.findings), msg=sec_rep.render())
            self.assertTrue(any(f.severity == dada_check.MID and "B001" in f.message for f in sec_rep.findings))
            self.assertTrue(any(f.severity == dada_check.CHECK and "【ASDoQ:" in f.message for f in sec_st.findings))
            self.assertTrue(
                any("解決済（再確認待ち）" in f.hint and "レビュー役のみ `Closed`" in f.hint for f in sec_st.findings),
                msg=sec_st.render(),
            )

            # 異常系: プレースホルダのままなら未記入 High
            root_ph = Path(tmpdir) / "ph"
            _make_minimal_sw_docs(root_ph, swp6_judge="**判定: Pass / Conditional Pass / Fail**")
            sec_ph = dada_check.check_report(root_ph, dada_check.load_docs(root_ph))
            self.assertTrue(any(f.severity == dada_check.HIGH and "6.2の総合判定" in f.message for f in sec_ph.findings))

    def test_tc005_tm101_template_and_three_way_traceability(self) -> None:
        """TC-005 (UNIT-002, UNIT-003, UNIT-007 / REQ-003): TM101テンプレート・不在/未記入スキップ・3者整合。"""
        # Arrange (準備): テンプレート必須4列を確認し、不在/未記入/不一致の3環境を用意する
        tm_tpl = REPO_ROOT / "docs" / "templates" / "TM101_トレーサビリティマトリクス.md"
        self.assertTrue(tm_tpl.is_file())
        tpl_text = tm_tpl.read_text(encoding="utf-8")
        for col in ("要求ID", "設計ユニットID", "テストID", "Phase 5連携"):
            self.assertIn(col, tpl_text)

        with tempfile.TemporaryDirectory() as tmpdir:
            # 不在版: 誤検知なし
            r_none = Path(tmpdir) / "none"
            _make_minimal_sw_docs(r_none)
            sec_none = dada_check.check_trace(r_none, dada_check.load_docs(r_none))
            self.assertEqual(sec_none.counts()[dada_check.MID], 0, msg=sec_none.render())

            # 未記入版: 誤検知なし
            r_blank = Path(tmpdir) / "blank"
            art_b = _make_minimal_sw_docs(r_blank)
            (art_b / "TM101_トレーサビリティマトリクス.md").write_text(tpl_text, encoding="utf-8")
            self.assertFalse(dada_check.is_filled_tm101(art_b / "TM101_トレーサビリティマトリクス.md"))
            sec_blank = dada_check.check_trace(r_blank, dada_check.load_docs(r_blank))
            self.assertEqual(sec_blank.counts()[dada_check.MID], 0, msg=sec_blank.render())

            # 不一致版: SW205定義表乖離・H-01ズレ・網羅性件数乖離を Mid 検出
            r_bad = Path(tmpdir) / "bad"
            art_bad = _make_minimal_sw_docs(r_bad)
            swp6_p = art_bad / "SWP6_ソフトウェア総合テスト仕様書・報告書.md"
            swp6_p.write_text(
                swp6_p.read_text(encoding="utf-8").replace("全REQ-ID数: 1件", "全REQ-ID数: 9件") + "\n- H-01 実機確認\n",
                encoding="utf-8",
            )
            sw205_p = art_bad / "SW205_ソフトウェアアーキテクチャ設計書.md"
            sw205_p.write_text(
                sw205_p.read_text(encoding="utf-8").replace("| REQ-001 | UNIT-001 |", "| REQ-001 | UNIT-099 |"),
                encoding="utf-8",
            )
            (art_bad / "TM101_トレーサビリティマトリクス.md").write_text(
                "# TM101\n"
                "| 要求ID (SW105) | 設計ユニットID (SW205) | テストID (SWP6) | Phase 5連携 |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| REQ-001 | UNIT-001 | TC-001 | なし |\n",
                encoding="utf-8",
            )
            sec_bad = dada_check.check_trace(r_bad, dada_check.load_docs(r_bad))
            msgs = "\n".join(f.message for f in sec_bad.findings if f.severity == dada_check.MID)
            self.assertIn("トレーサビリティ表", msgs)
            self.assertIn("全REQ-ID数", msgs)
            self.assertIn("Phase 5 連携ID集合", msgs)

    def test_tc006_rule606_table_cell_isolation(self) -> None:
        """TC-006 (UNIT-004 / REQ-004): RULE-606 が表セル跨ぎを誤検知せず同一セル内二重ヲ格を検知する。"""
        # Arrange (準備): セル跨ぎ表と同一セル二重ヲ格表を用意
        ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")
        doc_ok = (
            "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n"
            "| 項目 | 説明 |\n| :--- | :--- |\n| 処理を実行 | 結果を保存 |\n"
        )
        doc_ng = (
            "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n"
            "| 項目 | 説明 |\n| :--- | :--- |\n| 辞書 | ファイルを構文検証を実行する |\n"
        )

        # Act (実行): Layer 0 解析を実行
        r_ok = asdoq_lint.analyze_document_layer0(doc_ok, ruleset, profile="general")
        r_ng = asdoq_lint.analyze_document_layer0(doc_ng, ruleset, profile="general")

        # Assert (検証): 跨ぎは0件、同一セル内は1件以上
        self.assertEqual([f for f in r_ok["confirmed_findings"] if f["rule_id"] == "RULE-606"], [])
        self.assertGreaterEqual(len([f for f in r_ng["confirmed_findings"] if f["rule_id"] == "RULE-606"]), 1)

    def test_tc007_external_table_ref_and_phase2_swp6_placeholders(self) -> None:
        """TC-007 (UNIT-004 / REQ-004): 外部文書修飾付き図表参照除外と --phase 2 SWP6 5〜6章除外。"""
        # Arrange (準備): 外部参照・未定義表99・SWP6 5〜6章プレースホルダ節を含む文書
        ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")
        text = (
            "# SWP6\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n"
            "詳細は SW105 表4 および SW205 図1 と自文書の 表99 を参照する。\n"
            "## 5. テスト実行結果\n### 5.1 実行環境\n（未実施）\n"
            "## 6. 総合判定\n### 6.2 総合判定\n（未実施）\n"
        )

        # Act (実行): profile=swp6, phase=2 で解析
        res = asdoq_lint.analyze_document_layer0(text, ruleset, profile="swp6", phase="2")
        hf = res["cross_reference"]["heading_figure_table_check"]

        # Assert (検証): 外部参照は未定義にならず 表99 のみ検出、5〜6章は希薄判定から除外
        self.assertEqual(hf["missing_figure_definitions"], [])
        self.assertEqual(hf["missing_table_definitions"], ["表99"])
        sparse_heads = [s["heading"] for s in hf["sparse_sections"]]
        self.assertFalse(any(h.startswith(("5", "6")) for h in sparse_heads), msg=sparse_heads)

    def test_tc008_tbd_resolved_sync_and_http_403_402_messages(self) -> None:
        """TC-008 (UNIT-002, UNIT-004 / REQ-004): 既解消TBD同期・未解消維持・HTTP 403/402 文言分離・マスク。"""
        # Arrange (準備): 既解消表現・未解消表現とダミーキー付き模擬HTTPエラー
        ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")
        doc_ok = (
            "# 設計\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n"
            "### 8.2 SWP6のTBD解消\n"
            "TBD-01（解決済み）を記載する。解消済および解消の語句を含む記録とする。\n"
        )
        doc_ng = (
            "# 設計\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n"
            "データベース製品はTBDとする。\n"
        )
        dummy_key = "AIzaTestV734SecretKey00001"

        # Act (実行): RULE-702 / TBD_RE と HTTP 403/402 フォールバックを検証
        r_ok = asdoq_lint.analyze_document_layer0(doc_ok, ruleset, profile="general")
        r_ng = asdoq_lint.analyze_document_layer0(doc_ng, ruleset, profile="general")
        self.assertEqual([f for f in r_ok["confirmed_findings"] if f["rule_id"] == "RULE-702"], [])
        self.assertGreaterEqual(len([f for f in r_ng["confirmed_findings"] if f["rule_id"] == "RULE-702"]), 1)
        self.assertIsNone(dada_check.TBD_RE.search("SWP6のTBD解消"))
        self.assertIn("解決済", dada_check.TBD_PLAN_HINTS)

        for code, expect_kw, forbid_kw in (
            (403, "--decision off", "課金切れ"),
            (402, "課金切れ", "--decision off"),
        ):
            with tempfile.TemporaryDirectory() as tmpdir:
                env_k = {**os.environ, "GEMINI_API_KEY": dummy_key}
                with mock.patch.dict(os.environ, env_k, clear=True):
                    with mock.patch("urllib.request.urlopen", side_effect=_make_http_error(code, f"err {dummy_key}")):
                        err_buf = io.StringIO()
                        with redirect_stderr(err_buf):
                            l1 = asdoq_lint.evaluate_layer1_decision1(
                                candidate_slices=r_ng["candidate_slices"],
                                decision1_mode="auto",
                                base_dir=Path(tmpdir),
                            )
                err_txt = err_buf.getvalue()
                self.assertEqual(l1["retry_count"], 0)
                self.assertEqual(l1["decision1_mode"], "off (local_fallback_after_error)")
                self.assertIn(expect_kw, err_txt)
                self.assertNotIn(forbid_kw, err_txt)
                self.assertNotIn(dummy_key, err_txt)
                self.assertIn("***REDACTED***", err_txt)

    def test_tc009_meta_id_line_compact_code_len_and_pipe_hint(self) -> None:
        """TC-009 (UNIT-002, UNIT-004, UNIT-005 / REQ-004): ID列挙メタ除外・コード短縮計測・縦棒ヒント。"""
        # Arrange (準備): 長いID列挙メタ行・長識別子コードスパン段落・列分裂表行
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            md_path = root / "sample.md"
            ids = ", ".join(f"TC-{i:03d}" for i in range(1, 30))
            long_code = "`" + ("veryLongIdentifierSegment_" * 6) + "`"
            md_path.write_text(
                f"# 文書\n\n- **対応テスト**: {ids}\n\n"
                f"本段落は {long_code} と {long_code} の連携を確認する短い説明文である。\n",
                encoding="utf-8",
            )
            # Act (実行): style_check と asdoq_lint の段落計測を実行
            st_findings, _ = style_check.lint_markdown_style(md_path)
            ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")
            l0 = asdoq_lint.analyze_document_layer0(md_path.read_text(encoding="utf-8"), ruleset, profile="general")

            # Assert (検証): 長文/長大段落誤検知なし
            self.assertEqual([f for f in st_findings if "長文" in f["category"]], [])
            self.assertEqual([f for f in st_findings if "長大段落" in f["category"]], [])
            self.assertEqual([f for f in l0["confirmed_findings"] if f["rule_id"] == "STRUCT-LONG-PARA"], [])

            # 表列数不一致ヒントに未エスケープ縦棒案内がある
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True)
            (art / "SW105_ソフトウェア要求仕様書.md").write_text(
                "# SW105\n| A | B |\n| :--- | :--- |\n| 1 | x|y |\n",
                encoding="utf-8",
            )
            sec_lint = dada_check.check_lint(root, dada_check.load_docs(root))
            self.assertTrue(any("未エスケープ" in f.hint and "\\|" in f.hint for f in sec_lint.findings))

    def test_tc010_setup_adapter_and_agent_def_check_skills_only(self) -> None:
        """TC-010 (UNIT-006 / REQ-005): .github単独非誤判定・--dry-run・--existing-only・--skills-only。"""
        # Arrange (準備): .github/workflows のみ存在し入口ファイル0件の模擬ルート
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / ".github" / "workflows").mkdir(parents=True)
            (root / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")

            # Act / Assert (実行・検証): .github 単独で copilot 単独誤判定にならない
            with mock.patch.dict(os.environ, {}, clear=True):
                targets, fallback = setup_adapter.resolve_target_clients(root, "auto", env={})
            self.assertTrue(fallback)
            self.assertEqual(len(targets), 4)

            # --dry-run は無変更・サマリに予定件数出力 (B002)
            res_dry = setup_adapter.generate_entries(root=root, client="all", env={}, dry_run=True)
            self.assertEqual(res_dry["exit_code"], 0)
            self.assertTrue(all(e["action"] == "would_create" for e in res_dry["entries"]))
            dry_sum = setup_adapter.format_generate_output(res_dry, summary=True)
            self.assertIn("mode=dry-run", dry_sum)
            self.assertIn("would_create=4", dry_sum)
            self.assertFalse((root / "AGENTS.md").exists())

            # --existing-only 0件時は新規作成0件・終了0
            res_ex = setup_adapter.generate_entries(root=root, client="all", env={}, existing_only=True)
            self.assertEqual(res_ex["exit_code"], 0)
            self.assertEqual(res_ex["entries"], [])
            self.assertFalse((root / "AGENTS.md").exists())

            # 不存在 --root は両ツール終了コード 2
            missing = root / "no_such_dir"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(setup_adapter.main(["generate", "--root", str(missing)]), 2)
                self.assertEqual(agent_def_check.main(["all", "--root", str(missing)]), 2)

            # --skills-only は終了0
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc_skills = agent_def_check.main(["all", "--root", str(REPO_ROOT), "--skills-only", "--no-report"])
            self.assertEqual(rc_skills, 0)

    def test_tc011_deterministic_docs_version_and_skeleton_checks(self) -> None:
        """TC-011 (UNIT-007, UNIT-008 / REQ-006): 必須要素13点・版数7.3.4・SWP6見出し保持・禁止要素0件。"""
        # Arrange (準備): 版数正本・主要ガイド・スキル・スケルトンを読み込む
        ver = (REPO_ROOT / ".agents" / "DADA_VERSION").read_text(encoding="utf-8").strip()
        rev_g = (REPO_ROOT / "docs" / "guidelines" / "revision_guide.md").read_text(encoding="utf-8")
        upg_g = (REPO_ROOT / "docs" / "guidelines" / "upgrade_guide.md").read_text(encoding="utf-8")
        cod_g = (REPO_ROOT / "docs" / "guidelines" / "coding_guidelines.md").read_text(encoding="utf-8")
        chk_g = (REPO_ROOT / "docs" / "guidelines" / "asdoq_checklist.md").read_text(encoding="utf-8")
        wri_g = (REPO_ROOT / "docs" / "guidelines" / "asdoq_writing_rules.md").read_text(encoding="utf-8")
        swp6_sk = (REPO_ROOT / ".agents" / "skills" / "test-engineer" / "references" / "SWP6_skeleton.md").read_text(encoding="utf-8")
        sw205_sk = (REPO_ROOT / ".agents" / "skills" / "architect" / "references" / "SW205_skeleton.md").read_text(encoding="utf-8")
        dp_sk = (REPO_ROOT / ".agents" / "skills" / "dada-process" / "SKILL.md").read_text(encoding="utf-8")
        te_sk = (REPO_ROOT / ".agents" / "skills" / "test-engineer" / "SKILL.md").read_text(encoding="utf-8")
        pr_sk = (REPO_ROOT / ".agents" / "skills" / "programmer" / "SKILL.md").read_text(encoding="utf-8")

        # Assert (検証): 必須要素13点・版数形式(semver)・SWP6必須2〜3階層見出し保持・禁止要素非混入
        self.assertRegex(ver, r"^\d+\.\d+\.\d+$")
        self.assertIn("要件原点クリーンリビルド", rev_g)
        self.assertIn(".git/worktrees/", upg_g)
        self.assertIn("--skills-only", upg_g)
        self.assertIn("仕様許容誤差定数の直接参照", cod_g)
        self.assertIn("上書き消去されないよう", cod_g)
        self.assertIn("テスト観測契約", chk_g)
        self.assertIn("`✅ After` 例文自体", chk_g)
        self.assertIn("禁止語リテラルの非転記", wri_g)
        self.assertIn("PO 連携・人間確認項目（合否対象外", swp6_sk)
        self.assertIn("####", swp6_sk)
        self.assertIn("確定値は 5.1節", swp6_sk)
        self.assertIn("テスト観測契約", sw205_sk)
        self.assertIn("--pre-review", dp_sk)
        self.assertIn("--no-cache", dp_sk)
        self.assertIn("style_check.py snapshot", te_sk)
        self.assertIn("最終再テスト実行ログの値を単一参照元", pr_sk)
        for req_h in ("## 1. テストの概要と目的", "## 2. テスト環境とシステム構成", "## 3. テスト方針", "## 4. テストシナリオと項目詳細（計画）", "## 5. テスト実行結果", "## 6. 総合判定と不具合報告"):
            self.assertIn(req_h, swp6_sk)
        # Chrome拡張MV3固有記述が共通ひな形へ混入していないことを確認
        self.assertNotIn("onClicked", sw205_sk)
        self.assertNotIn("default_popup", sw205_sk)


if __name__ == "__main__":
    unittest.main()
