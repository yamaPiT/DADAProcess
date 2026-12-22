#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_office_io_v723.py
バージョン番号：1.0.0
作成日：2026-12-06
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.3 改訂における UNIT-001 (tools/office_io.py) の
    Markdown → DOCX / PDF / PPTX 変換修正（番号付きリスト連番・ネスト階層保持、
    PDF リスト内 <br> 改行タグ反映、DOCX 太字＋インラインコード入れ子記法正規化、
    不完全記法・不在入力耐性、BOM 付き UTF-8 読込）を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-001 (REQ-001) / TC-001, TC-002, TC-003, TC-004, TC-014
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import docx
import pdfplumber
import pptx

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import office_io  # noqa: E402


class TestOfficeIoV723Unit001(unittest.TestCase):
    """UNIT-001 (REQ-001): tools/office_io.py の DOCX / PDF / PPTX 変換修正検証テスト。"""

    def test_tc001_ordered_list_numbers_and_nested_indent_preserved(self) -> None:
        """TC-001 (UNIT-001 / REQ-001): 連番・途中開始・2段ネストが DOCX / PDF / PPTX で保持される。"""
        # Arrange (準備): 1〜3連番、4〜5途中開始、および親子2段ネストを含むMarkdownを作成する
        md_content = (
            "# リスト検証文書\n\n"
            "## 連番とネスト\n"
            "1. 最初の手順\n"
            "2. 二番目の手順\n"
            "3. 三番目の手順\n\n"
            "## 途中開始と階層\n"
            "4. 四番目の親項目\n"
            "  1. 子項目アルファ\n"
            "  2. 子項目ベータ\n"
            "5. 五番目の親項目\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_path = tmp / "list_test.md"
            docx_path = tmp / "list_test.docx"
            pdf_path = tmp / "list_test.pdf"
            pptx_path = tmp / "list_test.pptx"
            md_path.write_text(md_content, encoding="utf-8")

            # Act (実行): DOCX / PDF / PPTX の3形式へ変換する
            office_io.export_md_to_docx(md_path, docx_path)
            office_io.export_md_to_pdf(md_path, pdf_path)
            office_io.export_md_to_pptx(md_path, pptx_path)

            # Assert (検証): DOCX で元番号と親子左インデント階層が保持されていること
            doc = docx.Document(str(docx_path))
            doc_paras = {p.text.strip(): p for p in doc.paragraphs if p.text.strip()}
            for expected in (
                "1. 最初の手順",
                "2. 二番目の手順",
                "3. 三番目の手順",
                "4. 四番目の親項目",
                "1. 子項目アルファ",
                "2. 子項目ベータ",
                "5. 五番目の親項目",
            ):
                self.assertIn(expected, doc_paras)
            parent_indent = doc_paras["4. 四番目の親項目"].paragraph_format.left_indent
            child_indent = doc_paras["1. 子項目アルファ"].paragraph_format.left_indent
            self.assertIsNotNone(parent_indent)
            self.assertIsNotNone(child_indent)
            self.assertGreater(child_indent, parent_indent)

            # Assert (検証): PDF で全元番号と子項目の深いx0開始座標が保持されていること
            with pdfplumber.open(str(pdf_path)) as pdf:
                pdf_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                words = [w for page in pdf.pages for w in page.extract_words()]
            for expected in (
                "1. 最初の手順",
                "2. 二番目の手順",
                "3. 三番目の手順",
                "4. 四番目の親項目",
                "1. 子項目アルファ",
                "2. 子項目ベータ",
                "5. 五番目の親項目",
            ):
                self.assertIn(expected, pdf_text)
            parent_words = [w for w in words if "四番目の親項目" in w["text"]]
            child_words = [w for w in words if "子項目アルファ" in w["text"]]
            self.assertTrue(parent_words and child_words)
            self.assertGreater(child_words[0]["x0"], parent_words[0]["x0"])

            # Assert (検証): PPTX で全元番号と段落レベル階層 (level 1 > level 0) が保持されていること
            prs = pptx.Presentation(str(pptx_path))
            slide_paras = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            if para.text.strip():
                                slide_paras.append((para.text.strip(), para.level))
            para_map = dict(slide_paras)
            for expected in (
                "1. 最初の手順",
                "2. 二番目の手順",
                "3. 三番目の手順",
                "4. 四番目の親項目",
                "1. 子項目アルファ",
                "2. 子項目ベータ",
                "5. 五番目の親項目",
            ):
                self.assertIn(expected, para_map)
            self.assertGreater(para_map["1. 子項目アルファ"], para_map["4. 四番目の親項目"])

    def test_tc002_pdf_list_inline_br_renders_line_breaks(self) -> None:
        """TC-002 (UNIT-001 / REQ-001): PDF 出力時のリスト項目内 <br> 系タグが複数行として描画される。"""
        # Arrange (準備): <br>, <br/>, <br /> を含む箇条書きと番号付きリストを作成する
        md_content = (
            "# 改行タグ検証\n\n"
            "- 箇条書き一行目<br>箇条書き二行目<br/>箇条書き三行目<br />箇条書き四行目\n"
            "1. 手順メイン行<br>手順補足行\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_path = tmp / "br_list.md"
            pdf_path = tmp / "br_list.pdf"
            md_path.write_text(md_content, encoding="utf-8")

            # Act (実行): PDF へ変換し抽出テキストを取得する
            office_io.export_md_to_pdf(md_path, pdf_path)
            with pdfplumber.open(str(pdf_path)) as pdf:
                extracted_lines = [
                    ln.strip()
                    for page in pdf.pages
                    for ln in (page.extract_text() or "").splitlines()
                    if ln.strip()
                ]

            # Assert (検証): 各断片が個別の行として描画され、リテラル '\n' が残っていないこと
            joined = "\n".join(extracted_lines)
            self.assertNotIn("\\n", joined)
            self.assertNotIn("<br", joined)
            for expected_line in (
                "• 箇条書き一行目",
                "箇条書き二行目",
                "箇条書き三行目",
                "箇条書き四行目",
                "1. 手順メイン行",
                "手順補足行",
            ):
                self.assertTrue(
                    any(expected_line == ln for ln in extracted_lines),
                    msg=f"行 '{expected_line}' が独立行として見つかりません: {extracted_lines}",
                )

    def test_tc003_docx_bold_inline_code_nested_removes_backticks(self) -> None:
        """TC-003 (UNIT-001 / REQ-001): DOCX の **`code`** 入れ子でバッククォート除去・太字等幅書式が付与される。"""
        # Arrange (準備): **`code`** と **前文 `code` 後文** を含む Markdown を作成する
        md_content = (
            "# 入れ子記法検証\n\n"
            "単独入れ子 **`only_code`** 確認。\n\n"
            "複合入れ子 **前文 `inner_cmd` 後文** 確認。\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_path = tmp / "nested_inline.md"
            docx_path = tmp / "nested_inline.docx"
            md_path.write_text(md_content, encoding="utf-8")

            # Act (実行): DOCX へ変換して段落・ランを検査する
            office_io.export_md_to_docx(md_path, docx_path)
            doc = docx.Document(str(docx_path))

            # Assert (検証): 全段落テキストにバッククォートが 0 文字であること
            all_text = "\n".join(p.text for p in doc.paragraphs)
            self.assertNotIn("`", all_text)

            # Assert (検証): 単独入れ子段落で only_code が bold=True かつ等幅フォントであること
            only_para = next(p for p in doc.paragraphs if "only_code" in p.text)
            only_code_run = next(r for r in only_para.runs if "only_code" in r.text)
            self.assertTrue(only_code_run.bold)
            self.assertEqual(only_code_run.font.name, office_io.FONT_MONO)

            # Assert (検証): 複合入れ子段落で 前文・inner_cmd・後文 全ランが bold=True、inner_cmd のみ等幅フォントであること
            mix_para = next(p for p in doc.paragraphs if "inner_cmd" in p.text)
            pre_run = next(r for r in mix_para.runs if "前文" in r.text)
            code_run = next(r for r in mix_para.runs if "inner_cmd" in r.text)
            post_run = next(r for r in mix_para.runs if "後文" in r.text)
            self.assertTrue(pre_run.bold)
            self.assertTrue(code_run.bold)
            self.assertTrue(post_run.bold)
            self.assertEqual(code_run.font.name, office_io.FONT_MONO)
            self.assertNotEqual(pre_run.font.name, office_io.FONT_MONO)
            self.assertNotEqual(post_run.font.name, office_io.FONT_MONO)

    def test_tc004_missing_input_incomplete_markup_and_mixed_lists(self) -> None:
        """TC-004 (UNIT-001 / REQ-001): 不在入力は終了コード2、不完全記法・混在リストは例外なく終了コード0となる。"""
        # Arrange (準備): 閉じ記号欠落記法と箇条書き・番号付き混在リストを含む Markdown を用意する
        md_content = (
            "# 境界耐性検証\n\n"
            "閉じ太字欠落 **未閉テキスト と 閉じコード欠落 `unclosed\n\n"
            "- 箇条書き先頭\n"
            "2. 混在番号項目\n"
            "* 混在アスタリスク\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            missing_md = tmp / "does_not_exist.md"
            missing_out = tmp / "should_not_exist.docx"
            valid_md = tmp / "edge.md"
            out_docx = tmp / "edge.docx"
            out_pdf = tmp / "edge.pdf"
            out_pptx = tmp / "edge.pptx"
            valid_md.write_text(md_content, encoding="utf-8")

            # Act (実行): 不在入力および境界Markdownに対して main() を呼び出す
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                rc_missing = office_io.main(["export", "--input", str(missing_md), "--output", str(missing_out)])
                rc_docx = office_io.main(["export", "--input", str(valid_md), "--output", str(out_docx)])
                rc_pdf = office_io.main(["export", "--input", str(valid_md), "--output", str(out_pdf)])
                rc_pptx = office_io.main(["export", "--input", str(valid_md), "--output", str(out_pptx)])

            # Assert (検証): 不在時は終了コード2・未生成、境界Markdownは終了コード0で3形式生成、旧3要素タプル互換も動作
            self.assertEqual(rc_missing, 2)
            self.assertFalse(missing_out.exists())
            self.assertEqual(rc_docx, 0)
            self.assertEqual(rc_pdf, 0)
            self.assertEqual(rc_pptx, 0)
            self.assertTrue(out_docx.is_file() and out_pdf.is_file() and out_pptx.is_file())
            self.assertEqual(office_io._unpack_list_item((1, "旧形式項目", True)), (1, "旧形式項目", True, "1."))

    def test_tc014_bom_utf8_markdown_parsed_cleanly(self) -> None:
        """TC-014 (UNIT-001 / REQ-001): BOM 付き UTF-8 の Markdown で先頭文字に \\ufeff が残らず変換される。"""
        # Arrange (準備): UTF-8 BOM (\ufeff) を付与した Markdown 文字列・ファイルを準備する
        raw_md = "\ufeff# BOMタイトル\n\n1. 最初の項目\n2. 次の項目\n"
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_path = tmp / "bom.md"
            docx_path = tmp / "bom.docx"
            pdf_path = tmp / "bom.pdf"
            pptx_path = tmp / "bom.pptx"
            md_path.write_bytes(raw_md.encode("utf-8"))

            # Act (実行): parse_markdown 直接呼出しおよび3形式変換を行う
            _, blocks = office_io.parse_markdown(raw_md)
            office_io.export_md_to_docx(md_path, docx_path)
            office_io.export_md_to_pdf(md_path, pdf_path)
            office_io.export_md_to_pptx(md_path, pptx_path)

            # Assert (検証): 解析結果および出力ファイルに \ufeff が含まれないこと
            self.assertEqual(blocks[0].kind, "heading")
            self.assertEqual(blocks[0].text, "BOMタイトル")
            self.assertNotIn("\ufeff", blocks[0].text)
            doc = docx.Document(str(docx_path))
            self.assertNotIn("\ufeff", "\n".join(p.text for p in doc.paragraphs))
            with pdfplumber.open(str(pdf_path)) as pdf:
                self.assertNotIn("\ufeff", "\n".join(page.extract_text() or "" for page in pdf.pages))
            prs = pptx.Presentation(str(pptx_path))
            self.assertNotIn("\ufeff", prs.slides[0].shapes.title.text)

    def test_pdf_and_docx_code_blocks_render_shaded_box_and_keep_ascii_spaces(self) -> None:
        """v7.3.1 (UNIT-001): PDF/DOCX のコードブロックが薄灰色背景＋枠線で強調され、空白が半角保持される。"""
        long_lines = "\n".join(f"echo line_{i:02d} --opt value" for i in range(1, 75))
        md_content = (
            "# コード枠強調テスト\n\n"
            "## 短いコマンド\n"
            "```powershell\n"
            "# Python バージョン確認\n"
            "python --version\n"
            "```\n\n"
            "## 日本語チャット例文\n"
            "```text\n"
            "初めてこのツールを使います。\n"
            "必要な入力ファイルと手順を教えてください。\n"
            "```\n\n"
            "## ページまたぎ長大ブロック\n"
            f"```powershell\n{long_lines}\n```\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_path = tmp / "code_box.md"
            pdf_path = tmp / "code_box.pdf"
            docx_path = tmp / "code_box.docx"
            md_path.write_text(md_content, encoding="utf-8")

            office_io.export_md_to_pdf(md_path, pdf_path)
            office_io.export_md_to_docx(md_path, docx_path)

            with pdfplumber.open(str(pdf_path)) as pdf:
                self.assertGreaterEqual(len(pdf.pages), 2)
                full_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                self.assertIn("python --version", full_text)
                self.assertIn("初めてこのツールを使います。", full_text)
                self.assertIn("echo line_01 --opt value", full_text)
                self.assertIn("echo line_74 --opt value", full_text)
                self.assertNotIn("\u00a0", full_text)

                # 背景色 #F1F5F9 に相当する非白グレー塗りつぶし矩形が存在することを確認する
                shaded_rects = []
                for page in pdf.pages:
                    for rect in page.rects:
                        col = rect.get("non_stroking_color")
                        if isinstance(col, (tuple, list)) and len(col) == 3:
                            if all(0.85 <= c <= 0.99 for c in col) and min(col) < 0.98:
                                shaded_rects.append(rect)
                self.assertTrue(shaded_rects, msg="PDF に薄灰色背景のコード枠矩形が見つかりません")

            doc = docx.Document(str(docx_path))
            code_paras = [p for p in doc.paragraphs if "python --version" in p.text]
            self.assertEqual(len(code_paras), 1)
            xml_str = code_paras[0]._p.xml
            self.assertIn("F1F5F9", xml_str)
            self.assertIn("pBdr", xml_str)


if __name__ == "__main__":
    unittest.main()
