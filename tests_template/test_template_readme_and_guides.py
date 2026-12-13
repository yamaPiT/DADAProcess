#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests_template/test_template_readme_and_guides.py
バージョン番号：1.0.0
作成日：2026-12-06
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAProcess テンプレート本体専用の保守テストスイート。
    旧 tests/test_v721_enhancements.py から分離移管した本体 README.md 検証、
    ルート README.md 案件差し替え環境での tests/ 非衝突・全件 Pass 検証、
    および v7.2.3 改訂で拡充した 2 系統配布・省クオータ段階実行・ドキュメント系
    Hotfix 軽量運用ルールの記載整合・異常系検知を検証する。
対応機能ID（トレーサビリティ）：
    UNIT-002, UNIT-004, UNIT-005, UNIT-006 (REQ-002, REQ-003, REQ-004, REQ-005)
    / TC-005, TC-006, TC-007, TC-011, TC-012, TC-013
"""

from __future__ import annotations

import ast
import io
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tokenize
import unittest
from pathlib import Path
from typing import List

REPO_ROOT = Path(__file__).resolve().parents[1]

# 特定モデル世代名・固有モデルIDの混入を検出する禁止パターン（UNIT-005 / REQ-004）
FORBIDDEN_MODEL_ID_PATTERN = re.compile(
    r"\b(?:gemini-[234]|gpt-[345]|o1-|o3-|claude-[234]|sonnet|opus|haiku)\b",
    re.IGNORECASE,
)


def validate_template_readme(repo_root: Path) -> List[str]:
    """
    関数名：validate_template_readme
    戻り値：List[str]（検出されたエラーメッセージ一覧。正常時は空リスト）
    引数：repo_root - 検査対象のリポジトリルートパス
    関数の概要：DADAProcess 本体の README.md と tools/README.md の必須記載・リンク整合を検査する。
    対応機能ID（トレーサビリティ）：UNIT-002, UNIT-004 (REQ-002, REQ-003, REQ-004)
    """
    errors: List[str] = []
    readme_path = repo_root / "README.md"
    if not readme_path.is_file():
        return [f"README.md が存在しません: {readme_path}"]

    text = readme_path.read_text(encoding="utf-8")

    # 1. v7.2.1 移管分の本体 README.md 必須記載および旧表現非混入チェック
    for required in (
        "UNIT-006",
        "レビュー性能",
        "複合名詞",
        "--decision1 auto",
        "課金切れ",
        '<a id="作業ブランチ"></a>',
        "Work in a New Worktree",
        "プルダウン",
        "等価",
        ".env.local",
        "GEMINI_API_KEY",
    ):
        if required not in text:
            errors.append(f"README.md に必須記載 '{required}' がありません")

    for forbidden in (
        "品詞・助詞検査の精度が上がります",
        "既定は未設定 OFF",
        "図1：ASDoQ 3層ハイブリッドレビュー（工夫④＋工夫⑤の一体動作）による省トークン・高精度化の仕組み",
        ".env.local` は自動でコピー",
        ".env.local は自動で新 worktree",
    ):
        if forbidden in text:
            errors.append(f"README.md に禁止記載 '{forbidden}' が混入しています")

    # 2. v7.2.3 改訂分の2系統管理・package_release.py・tests_template・省クオータリンク確認
    for req_v723 in (
        "docs/dist/README_DIST.md",
        "docs/dist/LICENSE_DIST.txt",
        "tools/package_release.py",
        "tests_template/",
        "docs/guidelines/antigravity_adapter.md",
    ):
        if req_v723 not in text:
            errors.append(f"README.md に v7.2.3 必須記載 '{req_v723}' がありません")

    # 2.5 v7.2.4 改訂分のマルチクライアント入口・個人情報保護・アップグレード・CLI 拡張確認
    for req_v724 in (
        "docs/templates/dist/",
        "AGENTS_DIST.md",
        "CLAUDE_DIST.md",
        "--map",
        "--config",
        "--preset end-user",
        "docs/guidelines/upgrade_guide.md",
        "学習利用オフ",
        "匿名化",
    ):
        if req_v724 not in text:
            errors.append(f"README.md に v7.2.4 必須記載 '{req_v724}' がありません")

    # 2.6 v7.2.5 改訂分の他環境モデル切替可否・非対応時弊害・代替運用・ASDoQ対象外・.gitignore確認
    for req_v725 in (
        "docs/guidelines/model_allocation_guide.md",
        "環境別のサブエージェント起動時モデル切替可否",
        "爆増",
        "ASDoQ 6 特性レビューおよび独立 `UNIT` 3 個以下の小規模 Phase 4 は `/swarm` 対象外",
        "docs/process/.verify_cache.json",
    ):
        if req_v725 not in text:
            errors.append(f"README.md に v7.2.5 必須記載 '{req_v725}' がありません")

    # 3. README.md 内部アンカーおよび相対リンク整合チェック
    anchors = set(re.findall(r'<a\s+id="([^"]+)"', text))
    for heading in re.findall(r"^#{1,6}\s+(.+)$", text, re.MULTILINE):
        slug = re.sub(r"[^\w\s-]", "", heading.strip().lower())
        slug = re.sub(r"\s+", "-", slug).strip("-")
        if slug:
            anchors.add(slug)

    for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text):
        target = m.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if target.startswith("#"):
            if target[1:] not in anchors:
                errors.append(f"README.md 内部アンカー切れ: {target}")
        else:
            rel_file = target.split("#", 1)[0]
            if not (repo_root / rel_file).exists():
                errors.append(f"README.md 相対リンク切れ: {target}")

    # 4. tools/README.md の更新確認
    tools_readme = repo_root / "tools" / "README.md"
    if not tools_readme.is_file():
        errors.append(f"tools/README.md が存在しません: {tools_readme}")
    else:
        tr_text = tools_readme.read_text(encoding="utf-8")
        for req_tr in ("package_release.py", "tests_template", "python -m unittest discover -s tests"):
            if req_tr not in tr_text:
                errors.append(f"tools/README.md に必須記載 '{req_tr}' がありません")

    # 5. v7.2.4 配布入口テンプレート・個人情報保護・examples_reference分離・upgrade_guide・高速テスト規約チェック
    dist_dir = repo_root / "docs" / "templates" / "dist"
    for fname in ("README.md", "AGENTS_DIST.md", "CLAUDE_DIST.md", "cursor_rules.mdc", "release_config.example.json"):
        fpath = dist_dir / fname
        if not fpath.is_file():
            errors.append(f"docs/templates/dist/{fname} が存在しません")
        elif fname in ("AGENTS_DIST.md", "CLAUDE_DIST.md", "cursor_rules.mdc"):
            ftxt = fpath.read_text(encoding="utf-8")
            if ".agents/skills/" not in ftxt:
                errors.append(f"docs/templates/dist/{fname} に正本 .agents/skills/ 参照がありません")
            if "学習" not in ftxt or "匿名化" not in ftxt:
                errors.append(f"docs/templates/dist/{fname} に個人情報保護注意がありません")

    ex_ref = repo_root / "docs" / "templates" / "agent" / "examples_reference.md"
    if not ex_ref.is_file():
        errors.append("docs/templates/agent/examples_reference.md が存在しません")

    p1_tpl = repo_root / "docs" / "templates" / "agent" / "phase1_agent_requirements_template.md"
    if not p1_tpl.is_file():
        errors.append("phase1_agent_requirements_template.md が存在しません")
    else:
        p1_txt = p1_tpl.read_text(encoding="utf-8")
        for kw in ("学習利用オフ", "実在顧客データ", "匿名化", "ローカルスクリプト", "examples_reference.md"):
            if kw not in p1_txt:
                errors.append(f"phase1_agent_requirements_template.md に必須語句 '{kw}' がありません")

    up_path = repo_root / "docs" / "guidelines" / "upgrade_guide.md"
    if not up_path.is_file():
        errors.append("docs/guidelines/upgrade_guide.md が存在しません")
    else:
        up_txt = up_path.read_text(encoding="utf-8")
        for kw in ("上書き対象", "案件保護対象", "tests_template/", "dada_verify.py", "agent_def_check.py", "dada_benchmark.py", "docs/process/.verify_cache.json"):
            if kw not in up_txt:
                errors.append(f"upgrade_guide.md に必須語句 '{kw}' がありません")

    cg_path = repo_root / "docs" / "guidelines" / "coding_guidelines.md"
    if cg_path.is_file():
        cg_txt = cg_path.read_text(encoding="utf-8")
        if "import" not in cg_txt or "subprocess" not in cg_txt:
            errors.append("coding_guidelines.md に直接 import 高速テスト規約がありません")

    return errors


def validate_template_guides(repo_root: Path) -> List[str]:
    """
    関数名：validate_template_guides
    戻り値：List[str]（検出されたエラーメッセージ一覧。正常時は空リスト）
    引数：repo_root - 検査対象のリポジトリルートパス
    関数の概要：4 ガイド文書（antigravity_adapter / agent_def_phase_addon / revision_guide / phase5_evaluation_guide）を検査する。
    対応機能ID（トレーサビリティ）：UNIT-002, UNIT-005, UNIT-006 (REQ-002, REQ-004, REQ-005)
    """
    errors: List[str] = []

    # 1. docs/guidelines/antigravity_adapter.md の省クオータ段階実行・復旧手順チェック
    adapter_path = repo_root / "docs" / "guidelines" / "antigravity_adapter.md"
    if not adapter_path.is_file():
        errors.append(f"antigravity_adapter.md が存在しません: {adapter_path}")
    else:
        ad_txt = adapter_path.read_text(encoding="utf-8")
        for kw in ("ステージ分割", "3〜5", "impl_progress.md", "最小", "台帳更新漏れ", "model_allocation_guide.md", "適用対象外"):
            if kw not in ad_txt:
                errors.append(f"antigravity_adapter.md に必須語句 '{kw}' がありません")
        m_model = FORBIDDEN_MODEL_ID_PATTERN.search(ad_txt)
        if m_model:
            errors.append(f"antigravity_adapter.md に特定モデル名 '{m_model.group(0)}' が混入しています")

    # 1.5 docs/guidelines/model_allocation_guide.md の全環境共通モデル配分・ASDoQ対象外・禁止モデル名非混入チェック
    ma_path = repo_root / "docs" / "guidelines" / "model_allocation_guide.md"
    if not ma_path.is_file():
        errors.append(f"model_allocation_guide.md が存在しません: {ma_path}")
    else:
        ma_txt = ma_path.read_text(encoding="utf-8")
        for kw in ("上位推論層", "軽量・高速層", "2 回連続", "ASDoQ", "パターン A", "パターン B", "パターン C"):
            if kw not in ma_txt:
                errors.append(f"model_allocation_guide.md に必須語句 '{kw}' がありません")
        m_model = FORBIDDEN_MODEL_ID_PATTERN.search(ma_txt)
        if m_model:
            errors.append(f"model_allocation_guide.md に特定モデル名 '{m_model.group(0)}' が混入しています")

    # 2. docs/guidelines/agent_def_phase_addon.md のステージ評価・制約維持チェック
    addon_path = repo_root / "docs" / "guidelines" / "agent_def_phase_addon.md"
    if not addon_path.is_file():
        errors.append(f"agent_def_phase_addon.md が存在しません: {addon_path}")
    else:
        add_txt = addon_path.read_text(encoding="utf-8")
        for kw in ("ステージ分割", "eval_report.md", "1回試行", "閾値緩和禁止"):
            if kw not in add_txt:
                errors.append(f"agent_def_phase_addon.md に必須語句 '{kw}' がありません")
        m_model = FORBIDDEN_MODEL_ID_PATTERN.search(add_txt)
        if m_model:
            errors.append(f"agent_def_phase_addon.md に特定モデル名 '{m_model.group(0)}' が混入しています")

    # 3. docs/guidelines/revision_guide.md のドキュメント系 Hotfix 軽量運用ルールチェック
    rev_path = repo_root / "docs" / "guidelines" / "revision_guide.md"
    if not rev_path.is_file():
        errors.append(f"revision_guide.md が存在しません: {rev_path}")
    else:
        rev_txt = rev_path.read_text(encoding="utf-8")
        for kw in (
            "BUG101 記録必須",
            "軽量反映可",
            "SW105",
            "SW205",
            "SWP6",
            "tools/office_io.py",
            "プログラムコード・テストコードの変更",
        ):
            if kw not in rev_txt:
                errors.append(f"revision_guide.md に必須語句 '{kw}' がありません")

    # 4. docs/process/phase5_evaluation_guide.md の対応表・リンクチェック
    p5_path = repo_root / "docs" / "process" / "phase5_evaluation_guide.md"
    if not p5_path.is_file():
        errors.append(f"phase5_evaluation_guide.md が存在しません: {p5_path}")
    else:
        p5_txt = p5_path.read_text(encoding="utf-8")
        if "ドキュメント表現の微修正" not in p5_txt:
            errors.append("phase5_evaluation_guide.md に 'ドキュメント表現の微修正' 行がありません")
        link_match = re.search(r"\[[^\]]+\]\(([^)]*revision_guide\.md)\)", p5_txt)
        if not link_match:
            errors.append("phase5_evaluation_guide.md に revision_guide.md へのリンクがありません")
        else:
            resolved_target = (p5_path.parent / link_match.group(1)).resolve()
            if not resolved_target.is_file():
                errors.append(f"phase5_evaluation_guide.md のリンク先が存在しません: {link_match.group(1)}")

    # 5. v7.2.4 配布入口テンプレート・個人情報保護・examples_reference分離・upgrade_guide・高速テスト規約チェック
    dist_dir = repo_root / "docs" / "templates" / "dist"
    for fname in ("README.md", "AGENTS_DIST.md", "CLAUDE_DIST.md", "cursor_rules.mdc", "release_config.example.json"):
        fpath = dist_dir / fname
        if not fpath.is_file():
            errors.append(f"docs/templates/dist/{fname} が存在しません")
        elif fname in ("AGENTS_DIST.md", "CLAUDE_DIST.md", "cursor_rules.mdc"):
            ftxt = fpath.read_text(encoding="utf-8")
            if ".agents/skills/" not in ftxt:
                errors.append(f"docs/templates/dist/{fname} に正本 .agents/skills/ 参照がありません")
            if "学習" not in ftxt or "匿名化" not in ftxt:
                errors.append(f"docs/templates/dist/{fname} に個人情報保護注意がありません")

    ex_ref = repo_root / "docs" / "templates" / "agent" / "examples_reference.md"
    if not ex_ref.is_file():
        errors.append("docs/templates/agent/examples_reference.md が存在しません")

    p1_tpl = repo_root / "docs" / "templates" / "agent" / "phase1_agent_requirements_template.md"
    if not p1_tpl.is_file():
        errors.append("phase1_agent_requirements_template.md が存在しません")
    else:
        p1_txt = p1_tpl.read_text(encoding="utf-8")
        for kw in ("学習利用オフ", "実在顧客データ", "匿名化", "ローカルスクリプト", "examples_reference.md"):
            if kw not in p1_txt:
                errors.append(f"phase1_agent_requirements_template.md に必須語句 '{kw}' がありません")

    up_path = repo_root / "docs" / "guidelines" / "upgrade_guide.md"
    if not up_path.is_file():
        errors.append("docs/guidelines/upgrade_guide.md が存在しません")
    else:
        up_txt = up_path.read_text(encoding="utf-8")
        for kw in ("上書き対象", "案件保護対象", "tests_template/", "dada_verify.py", "agent_def_check.py", "dada_benchmark.py", "docs/process/.verify_cache.json"):
            if kw not in up_txt:
                errors.append(f"upgrade_guide.md に必須語句 '{kw}' がありません")

    cg_path = repo_root / "docs" / "guidelines" / "coding_guidelines.md"
    if cg_path.is_file():
        cg_txt = cg_path.read_text(encoding="utf-8")
        if "import" not in cg_txt or "subprocess" not in cg_txt:
            errors.append("coding_guidelines.md に直接 import 高速テスト規約がありません")

    return errors


class TestTemplateReadmeAndGuidesUnit002(unittest.TestCase):
    """UNIT-002, UNIT-004, UNIT-005, UNIT-006: テンプレート本体検証・分離テストスイート。"""

    def test_tc005_project_readme_replacement_does_not_break_tests_suite(self) -> None:
        """TC-005 (UNIT-002 / REQ-002): ルート README.md を案件独自内容へ差し替えた環境で tests/ が全件 Pass する。"""
        # Arrange (準備): 一時リポジトリへ tests/・tools/・.agents/・docs/ を複製し、README.md を案件用へ全面置換する
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir) / "project_copy"
            tmp_root.mkdir()
            for rel_dir in ("tests", "tools", ".agents", "docs"):
                shutil.copytree(REPO_ROOT / rel_dir, tmp_root / rel_dir)
            (tmp_root / "README.md").write_text(
                "# 案件独自システム (LandValue)\n\n本ファイルは案件プロジェクト専用の README です。\n",
                encoding="utf-8",
            )
            (tmp_root / "LICENSE").write_text("Project License\n", encoding="utf-8")

            # Act (実行): 複製先一時リポジトリ上で python -m unittest discover -s tests を実行する
            t0 = time.perf_counter()
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            elapsed = time.perf_counter() - t0

            # Assert (検証): 終了コード0・15秒以内・スキップ0件・エラー/失敗なしを検証する
            combined_out = (proc.stdout or "") + "\n" + (proc.stderr or "")
            self.assertEqual(proc.returncode, 0, msg=combined_out)
            self.assertLess(elapsed, 15.0)
            self.assertNotIn("skipped", combined_out.lower())
            self.assertNotIn("FAIL:", combined_out)
            self.assertNotIn("ERROR:", combined_out)
            self.assertIn("OK", combined_out)

    def test_tc006_and_tc011_template_readme_valid_and_detects_corruption(self) -> None:
        """TC-006, TC-011 (UNIT-002, UNIT-004 / REQ-002, REQ-003): 本体 README 検証合格と破損検知を確認する。"""
        # Arrange (準備): DADA 本体ルートと、必須見出し・リンクを意図的に破壊した一時ルートを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken"
            broken_root.mkdir()
            shutil.copy2(REPO_ROOT / "README.md", broken_root / "README.md")
            shutil.copytree(REPO_ROOT / "tools", broken_root / "tools")
            shutil.copytree(REPO_ROOT / "docs", broken_root / "docs")
            shutil.copytree(REPO_ROOT / "tests_template", broken_root / "tests_template")
            shutil.copytree(REPO_ROOT / "tests", broken_root / "tests")
            shutil.copytree(REPO_ROOT / ".agents", broken_root / ".agents")

            broken_readme = (broken_root / "README.md").read_text(encoding="utf-8")
            broken_readme = broken_readme.replace('<a id="作業ブランチ"></a>', "")
            broken_readme = broken_readme.replace("](tools/package_release.py)", "](tools/missing_link.py)")
            (broken_root / "README.md").write_text(broken_readme, encoding="utf-8")

            # Act (実行): 本体ルートと破損一時ルートの双方で validate_template_readme を実行する
            ok_errors = validate_template_readme(REPO_ROOT)
            bad_errors = validate_template_readme(broken_root)

            # Assert (検証): 本体は0件、破損環境では必須語句欠落とリンク切れの失敗を検出すること
            self.assertEqual(ok_errors, [], msg="\n".join(ok_errors))
            self.assertTrue(any("作業ブランチ" in err for err in bad_errors), msg=bad_errors)
            self.assertTrue(any("相対リンク切れ" in err for err in bad_errors), msg=bad_errors)

    def test_tc007_tests_dir_has_no_template_reference_and_preserves_suite(self) -> None:
        """TC-007 (UNIT-002 / REQ-002): tests/ 配下に tests_template 依存やスキップがなく既存 58 件以上が Pass する。"""
        # Arrange (準備): tests/ 配下の全テストファイルパスを収集する
        test_files = sorted((REPO_ROOT / "tests").glob("test_*.py"))

        # Act (実行): AST・トークン解析で tests_template 依存/再帰と skip 混入を検査する
        found_bad_refs: List[str] = []
        for tf in test_files:
            content = tf.read_text(encoding="utf-8")
            tree = ast.parse(content, filename=str(tf))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if "tests_template" in alias.name:
                            found_bad_refs.append(f"{tf.name}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module and "tests_template" in node.module:
                    found_bad_refs.append(f"{tf.name}: from {node.module}")

            # コメント以外の実行コード/文字列を行単位で復元し、REPO_ROOT 参照や unittest 再帰実行がないか検査する
            tokens_by_line: dict[int, List[str]] = {}
            for tok in tokenize.generate_tokens(io.StringIO(content).readline):
                if tok.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE):
                    tokens_by_line.setdefault(tok.start[0], []).append(tok.string)
            code_lines = [" ".join(tokens_by_line[ln]) for ln in sorted(tokens_by_line)]
            if tf.name != "test_package_release.py" and any("tests_template" in ln for ln in code_lines):
                found_bad_refs.append(f"{tf.name}: tests_template reference in code")
            elif tf.name == "test_package_release.py":
                # 除外検証用の疑似一時フォルダ構築以外（REPO_ROOT 参照・discover 呼び出し）を禁止する
                if any(
                    re.search(r"REPO_ROOT.*tests_template|discover.*tests_template", ln)
                    for ln in code_lines
                ):
                    found_bad_refs.append(f"{tf.name}: runtime tests_template reference")

            skip_markers = ("@unittest." + "skip", "skip" + "Test(")
            if any(marker in content for marker in skip_markers):
                found_bad_refs.append(f"{tf.name}: skip marker found")

        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        combined = proc.stdout + "\n" + proc.stderr
        ran_match = re.search(r"Ran (\d+) tests?", combined)
        ran_count = int(ran_match.group(1)) if ran_match else 0

        # Assert (検証): 不正参照・skip が0件、既存含む 58 件以上が Pass（終了コード 0）すること
        self.assertEqual(found_bad_refs, [])
        self.assertGreaterEqual(len(test_files), 8)
        self.assertEqual(proc.returncode, 0, msg=combined)
        self.assertGreaterEqual(ran_count, 58, msg=combined)
        self.assertNotIn("skipped", combined.lower(), msg=combined)
        self.assertIn("OK", combined, msg=combined)

    def test_tc012_and_tc013_template_guides_valid_and_detects_violations(self) -> None:
        """TC-012, TC-013 (UNIT-005, UNIT-006 / REQ-004, REQ-005): 4ガイド検証合格と異常系検知を確認する。"""
        # Arrange (準備): 一時コピー先へモデル名混入・禁止条件欠落の異常系ケースを構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken_guides"
            shutil.copytree(REPO_ROOT / "docs", broken_root / "docs")

            ad_path = broken_root / "docs" / "guidelines" / "antigravity_adapter.md"
            ad_path.write_text(
                ad_path.read_text(encoding="utf-8") + "\n例: gemini-4 を使う\n",
                encoding="utf-8",
            )
            rev_path = broken_root / "docs" / "guidelines" / "revision_guide.md"
            rev_path.write_text(
                rev_path.read_text(encoding="utf-8").replace("軽量反映可", "修正可"),
                encoding="utf-8",
            )
            p5_path = broken_root / "docs" / "process" / "phase5_evaluation_guide.md"
            p5_path.write_text(
                p5_path.read_text(encoding="utf-8").replace("revision_guide.md", "missing_guide.md"),
                encoding="utf-8",
            )

            # Act (実行): 本体ルートと異常系一時ルートで validate_template_guides を実行する
            ok_errors = validate_template_guides(REPO_ROOT)
            bad_errors = validate_template_guides(broken_root)

            # Assert (検証): 本体は0エラー、異常系ではモデル名混入・語句欠落・リンク欠落を検出すること
            self.assertEqual(ok_errors, [], msg="\n".join(ok_errors))
            self.assertTrue(any("特定モデル名" in e for e in bad_errors), msg=bad_errors)
            self.assertTrue(any("軽量反映可" in e for e in bad_errors), msg=bad_errors)
            self.assertTrue(any("revision_guide.md" in e for e in bad_errors), msg=bad_errors)

    def test_tc005_tc007_tc009_v724_templates_upgrade_and_readme_checks(self) -> None:
        """TC-005 / TC-007 / TC-009 (UNIT-002〜004, UNIT-006): v7.2.4 入口テンプレート・個人情報保護・upgrade_guide 検査と異常系検知を確認する。"""
        # Arrange (準備): 本体ルートと、upgrade_guide / phase1 テンプレート必須語句を破壊した模擬ルートを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken_v724"
            shutil.copytree(REPO_ROOT / "docs", broken_root / "docs")
            shutil.copy2(REPO_ROOT / "README.md", broken_root / "README.md")
            shutil.copytree(REPO_ROOT / "tools", broken_root / "tools")

            up_p = broken_root / "docs" / "guidelines" / "upgrade_guide.md"
            up_p.write_text(up_p.read_text(encoding="utf-8").replace("案件保護対象", "対象一覧"), encoding="utf-8")
            p1_p = broken_root / "docs" / "templates" / "agent" / "phase1_agent_requirements_template.md"
            p1_p.write_text(p1_p.read_text(encoding="utf-8").replace("学習利用オフ", "設定"), encoding="utf-8")
            (broken_root / "docs" / "templates" / "dist" / "AGENTS_DIST.md").unlink()

            # Act (実行): 本体ルートと破損ルートを検査する
            ok_readme_errs = validate_template_readme(REPO_ROOT)
            ok_guide_errs = validate_template_guides(REPO_ROOT)
            bad_guide_errs = validate_template_guides(broken_root)

        # Assert (検証): 本体は0エラー、破損ルートでは 3 種の違反をすべて検出すること
        self.assertEqual(ok_readme_errs, [], msg="\n".join(ok_readme_errs))
        self.assertEqual(ok_guide_errs, [], msg="\n".join(ok_guide_errs))
        self.assertTrue(any("案件保護対象" in e for e in bad_guide_errs), msg=bad_guide_errs)
        self.assertTrue(any("学習利用オフ" in e for e in bad_guide_errs), msg=bad_guide_errs)
        self.assertTrue(any("AGENTS_DIST.md" in e for e in bad_guide_errs), msg=bad_guide_errs)

    def test_tc003_and_tc005_v725_model_allocation_and_porting_checks(self) -> None:
        """TC-003, TC-005 (UNIT-005〜UNIT-007, UNIT-014, UNIT-015): v7.2.5 モデル配分・他環境移植制約・.gitignore案内・禁止モデル名非混入を確認する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken_v725"
            shutil.copytree(REPO_ROOT / "docs", broken_root / "docs")
            shutil.copy2(REPO_ROOT / "README.md", broken_root / "README.md")
            shutil.copytree(REPO_ROOT / "tools", broken_root / "tools")

            ma_p = broken_root / "docs" / "guidelines" / "model_allocation_guide.md"
            ma_p.write_text(ma_p.read_text(encoding="utf-8") + "\n禁止例: gpt-4 を使用する。\n", encoding="utf-8")
            rm_p = broken_root / "README.md"
            rm_p.write_text(rm_p.read_text(encoding="utf-8").replace("爆増", "増加"), encoding="utf-8")

            ok_readme = validate_template_readme(REPO_ROOT)
            ok_guides = validate_template_guides(REPO_ROOT)
            bad_readme = validate_template_readme(broken_root)
            bad_guides = validate_template_guides(broken_root)

        self.assertEqual(ok_readme, [], msg="\n".join(ok_readme))
        self.assertEqual(ok_guides, [], msg="\n".join(ok_guides))
        self.assertTrue(any("爆増" in e for e in bad_readme), msg=bad_readme)
        self.assertTrue(any("特定モデル名" in e for e in bad_guides), msg=bad_guides)


if __name__ == "__main__":
    unittest.main()
