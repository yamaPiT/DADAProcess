#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests_template/test_template_readme_and_guides.py
バージョン番号：1.1.0
作成日：2026-12-06
更新日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAProcess テンプレート本体専用の保守テストスイート。
    v7.3.0 / UNIT-014 (ADR-004) に対応し、スリム化後の README.md（500 行以下）・
    3 分離先（dada_architecture_overview.md / agent_distribution_guide.md / tools/README.md）の
    必須キーワード無欠損検査、リンク・アンカー整合検査、誤訳語「反重力」混入禁止検査、
    および TC-025（USER_MANUAL_TEMPLATE.md / pages.yml / site/index.html）と
    TC-032（501 行・リンク切れ・反重力 模擬異常検知）を検証する。
対応機能ID（トレーサビリティ）：
    UNIT-014 (既存: UNIT-002, UNIT-004, UNIT-005, UNIT-006)
    / REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-008, REQ-009
    / TC-005, TC-006, TC-007, TC-011, TC-012, TC-013, TC-025, TC-032
"""

from __future__ import annotations

import ast
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tokenize
import unittest
from pathlib import Path
from typing import List, Set

REPO_ROOT = Path(__file__).resolve().parents[1]

# README.md の最大許容行数（UNIT-014 / REQ-009）
README_MAX_LINES = 500

# 特定モデル世代名・固有モデルIDの混入を検出する禁止パターン（gemini-decision-2 / -1 は非該当）
FORBIDDEN_MODEL_ID_PATTERN = re.compile(
    r"\b(?:gemini-[234]|gpt-[345]|o1-|o3-|claude-[234]|sonnet|opus|haiku)\b",
    re.IGNORECASE,
)

# 誤訳語「反重力」チェック対象の関連 Markdown ファイル一覧（リポジトリルート相対）
MISTRANSLATION_CHECK_FILES = (
    "README.md",
    "docs/guidelines/README.md",
    "docs/guidelines/dada_architecture_overview.md",
    "docs/guidelines/agent_distribution_guide.md",
    "docs/guidelines/multi_tool_setup_guide.md",
    "docs/guidelines/upgrade_guide.md",
    "tools/README.md",
)

# site/index.html で完全禁止する開発用語 8 語（UNIT-012 / TC-025）
FORBIDDEN_SITE_DEV_TERMS = (
    ("GitHub", re.compile(r"GitHub", re.IGNORECASE)),
    ("リポジトリ", re.compile(r"リポジトリ")),
    ("クローン", re.compile(r"クローン")),
    ("ブランチ", re.compile(r"ブランチ")),
    ("PR", re.compile(r"(?<![A-Za-z0-9_])PR(?![A-Za-z0-9_])")),
    ("コミット", re.compile(r"コミット")),
    ("マージ", re.compile(r"マージ")),
    ("Actions", re.compile(r"Actions", re.IGNORECASE)),
)


def _extract_markdown_anchors(text: str) -> Set[str]:
    """Markdown 本文から HTML id アンカーと見出しスラッグを収集する。"""
    anchors = set(re.findall(r'<a\s+id="([^"]+)"', text))
    for heading in re.findall(r"^#{1,6}\s+(.+)$", text, re.MULTILINE):
        slug = re.sub(r"[^\w\s-]", "", heading.strip().lower())
        slug = re.sub(r"\s+", "-", slug).strip("-")
        if slug:
            anchors.add(slug)
    return anchors


def _check_markdown_links(md_path: Path, repo_root: Path, label: str) -> List[str]:
    """Markdown ファイル内の内部アンカー・相対ファイルリンク・クロスファイルアンカーを検査する。"""
    errors: List[str] = []
    text = md_path.read_text(encoding="utf-8")
    local_anchors = _extract_markdown_anchors(text)

    for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text):
        target = m.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if target.startswith("#"):
            if target[1:] not in local_anchors:
                errors.append(f"{label} 内部アンカー切れ: {target}")
            continue
        if "#" in target:
            rel_file, anchor = target.split("#", 1)
        else:
            rel_file, anchor = target, ""
        resolved = (md_path.parent / rel_file).resolve() if rel_file else md_path.resolve()
        if not resolved.exists():
            # リポジトリルート基準でも念のため解決を試みる
            if not (repo_root / rel_file).exists():
                errors.append(f"{label} 相対リンク切れ: {target}")
                continue
            resolved = (repo_root / rel_file).resolve()
        if anchor and resolved.is_file() and resolved.suffix.lower() == ".md":
            target_anchors = _extract_markdown_anchors(resolved.read_text(encoding="utf-8"))
            if anchor not in target_anchors:
                errors.append(f"{label} 外部アンカー切れ: {target}")
    return errors


def validate_template_readme(repo_root: Path) -> List[str]:
    """
    関数名：validate_template_readme
    戻り値：List[str]（検出されたエラーメッセージ一覧。正常時は空リスト）
    引数：repo_root - 検査対象のリポジトリルートパス
    関数の概要：
        ADR-004 の移管マッピングに従い、README.md 本体（500 行以下）と
        3 分離先（dada_architecture_overview.md / agent_distribution_guide.md / tools/README.md）、
        誤訳語「反重力」不在、リンク・アンカー整合、およびテンプレート群を検査する。
    対応機能ID（トレーサビリティ）：UNIT-014 (REQ-001, REQ-002, REQ-006, REQ-008, REQ-009)
    """
    errors: List[str] = []
    readme_path = repo_root / "README.md"
    if not readme_path.is_file():
        return [f"README.md が存在しません: {readme_path}"]

    text = readme_path.read_text(encoding="utf-8")
    line_count = len(text.splitlines())
    if line_count > README_MAX_LINES:
        errors.append(f"README.md の行数が上限 {README_MAX_LINES} 行を超えています: {line_count} 行")

    # 1. ADR-004: README.md 本体保持（識別子・キー）
    for required in (
        "UNIT-006",
        "--decision",
        "--decision1 auto",
        "GEMINI_API_KEY",
        ".env.local",
    ):
        if required not in text:
            errors.append(f"README.md に必須記載 '{required}' がありません")

    # 2. ADR-004: README.md 本体保持（リンク・構成）
    for req_link in (
        "docs/guidelines/agent_distribution_guide.md",
        "docs/guidelines/multi_tool_setup_guide.md",
        "docs/guidelines/upgrade_guide.md",
        "docs/guidelines/dada_architecture_overview.md",
        "tools/README.md",
        "tests_template/",
        "docs/guidelines/antigravity_adapter.md",
        "docs/guidelines/model_allocation_guide.md",
        "docs/process/.verify_cache.json",
        "Antigravity",
        "バージョンアップ",
        "docs/guidelines/agent_distribution_guide.md に沿って、この案件の開発成果を公開したいです。",
    ):
        if req_link not in text:
            errors.append(f"README.md に必須記載 '{req_link}' がありません")

    # 3. 旧禁止表現の非混入チェック
    for forbidden in (
        "品詞・助詞検査の精度が上がります",
        "既定は未設定 OFF",
        "図1：ASDoQ 3層ハイブリッドレビュー（工夫④＋工夫⑤の一体動作）による省トークン・高精度化の仕組み",
        ".env.local` は自動でコピー",
        ".env.local は自動で新 worktree",
    ):
        if forbidden in text:
            errors.append(f"README.md に禁止記載 '{forbidden}' が混入しています")

    # 4. 誤訳語「反重力」チェック（関連 Markdown 全件）
    for rel in MISTRANSLATION_CHECK_FILES:
        fpath = repo_root / rel
        if fpath.is_file() and "反重力" in fpath.read_text(encoding="utf-8"):
            errors.append(f"{rel} に誤訳語 '反重力' が混入しています")

    # 5. ADR-004: docs/guidelines/dada_architecture_overview.md への移管語チェック＋モデル名禁止
    arch_path = repo_root / "docs" / "guidelines" / "dada_architecture_overview.md"
    if not arch_path.is_file():
        errors.append(f"docs/guidelines/dada_architecture_overview.md が存在しません: {arch_path}")
    else:
        arch_text = arch_path.read_text(encoding="utf-8")
        for req_arch in (
            "レビュー性能",
            "複合名詞",
            "課金切れ",
            "等価",
            '<a id="作業ブランチ"></a>',
            "Work in a New Worktree",
            "プルダウン",
            "環境別のサブエージェント起動時モデル切替可否",
            "爆増",
            "ASDoQ 6 特性レビューおよび独立 `UNIT` 3 個以下の小規模 Phase 4 は `/swarm` 対象外",
        ):
            if req_arch not in arch_text:
                errors.append(f"dada_architecture_overview.md に必須移管語 '{req_arch}' がありません")
        m_model = FORBIDDEN_MODEL_ID_PATTERN.search(arch_text)
        if m_model:
            errors.append(f"dada_architecture_overview.md に特定モデル名 '{m_model.group(0)}' が混入しています")
        errors.extend(_check_markdown_links(arch_path, repo_root, "dada_architecture_overview.md"))

    # 6. ADR-004: docs/guidelines/agent_distribution_guide.md への移管語チェック
    dist_guide_path = repo_root / "docs" / "guidelines" / "agent_distribution_guide.md"
    if not dist_guide_path.is_file():
        errors.append(f"docs/guidelines/agent_distribution_guide.md が存在しません: {dist_guide_path}")
    else:
        dg_text = dist_guide_path.read_text(encoding="utf-8")
        for req_dg in (
            "docs/dist/README_DIST.md",
            "docs/dist/LICENSE_DIST.txt",
            "tools/package_release.py",
            "docs/templates/dist/",
            "AGENTS_DIST.md",
            "CLAUDE_DIST.md",
            "--map",
            "--config",
            "--preset end-user",
            "学習利用オフ",
            "匿名化",
            "構成 Z1 / Z2 共通",
            "【操作 A：GitHub（ブラウザ）で行う設定",
            "【操作 B：AI開発ツール",
            "バージョンアップ共通",
        ):
            if req_dg not in dg_text:
                errors.append(f"agent_distribution_guide.md に必須移管語 '{req_dg}' がありません")

    # 7. README.md 内部アンカーおよび相対リンク整合チェック
    errors.extend(_check_markdown_links(readme_path, repo_root, "README.md"))

    # 8. ADR-004: tools/README.md の必須記載・新規ツール・対象外理由チェック
    tools_readme = repo_root / "tools" / "README.md"
    if not tools_readme.is_file():
        errors.append(f"tools/README.md が存在しません: {tools_readme}")
    else:
        tr_text = tools_readme.read_text(encoding="utf-8")
        for req_tr in (
            "package_release.py",
            "tests_template",
            "python -m unittest discover -s tests",
            "eval_harness.py",
            "release_audit.py",
            "setup_adapter.py",
            "gemini-decision-2",
            "--decision-model",
            "--root",
            "対象外",
            "dada_check.py",
        ):
            if req_tr not in tr_text:
                errors.append(f"tools/README.md に必須記載 '{req_tr}' がありません")

    # 9. v7.2.4 配布入口テンプレート・個人情報保護・examples_reference分離・upgrade_guide・高速テスト規約チェック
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


def validate_dist_and_pages_templates(repo_root: Path) -> List[str]:
    """
    関数名：validate_dist_and_pages_templates
    戻り値：List[str]（検出されたエラーメッセージ一覧。正常時は空リスト）
    引数：repo_root - 検査対象のリポジトリルートパス
    関数の概要：
        TC-025 として、USER_MANUAL_TEMPLATE.md（標準7章＋管理者付録・個人情報4項目・
        PowerShell 実行ポリシー対処・PDF 長行 75〜80 桁折り返し）、pages.yml（/docs 丸ごと
        公開禁止）、および site/index.html（禁止開発用語 8 語 0 件）を検査する。
    対応機能ID（トレーサビリティ）：UNIT-014, UNIT-012 (REQ-006 / TC-025)
    """
    errors: List[str] = []
    dist_dir = repo_root / "docs" / "templates" / "dist"

    # 1. USER_MANUAL_TEMPLATE.md 検証
    manual_path = dist_dir / "USER_MANUAL_TEMPLATE.md"
    if not manual_path.is_file():
        errors.append(f"USER_MANUAL_TEMPLATE.md が存在しません: {manual_path}")
    else:
        m_txt = manual_path.read_text(encoding="utf-8")
        for ch_no in range(1, 8):
            if f"## 第{ch_no}章" not in m_txt:
                errors.append(f"USER_MANUAL_TEMPLATE.md に標準第{ch_no}章がありません")
        for req_kw in (
            "## 付録",
            "読む必要はありません",
            "契約・学習利用オフ",
            "匿名化・最小化",
            "機微原本の扱い 3 択",
            "外部公開スペース誤保存防止",
            "Set-ExecutionPolicy -Scope CurrentUser RemoteSigned",
            "75〜80 桁",
            "Knowledge Work",
            "ターミナルウィンドウの起動",
            "省略",
        ):
            if req_kw not in m_txt:
                errors.append(f"USER_MANUAL_TEMPLATE.md に必須要件 '{req_kw}' がありません")

    # 2. workflows/pages.yml 検証（/docs 丸ごと公開誤設定の検知）
    pages_path = dist_dir / "workflows" / "pages.yml"
    if not pages_path.is_file():
        errors.append(f"pages.yml が存在しません: {pages_path}")
    else:
        p_lines = [
            ln for ln in pages_path.read_text(encoding="utf-8").splitlines()
            if not ln.lstrip().startswith("#")
        ]
        p_body = "\n".join(p_lines)
        if re.search(r'path\s*:\s*["\']?\.?/?docs/?["\']?\s*$', p_body, re.MULTILINE):
            errors.append("pages.yml が /docs ディレクトリ丸ごとを公開対象にしています")
        if re.search(r"\bcp\s+-[rRa]+\s+\.?/?docs/?\s+", p_body):
            errors.append("pages.yml が docs ディレクトリ全体をステージングしています")
        for req_yml in ("actions/upload-pages-artifact", "actions/deploy-pages", "site/"):
            if req_yml not in p_body:
                errors.append(f"pages.yml に必須記述 '{req_yml}' がありません")

    # 3. site/index.html 検証（禁止開発用語 8 語 0 件）
    site_path = dist_dir / "site" / "index.html"
    if not site_path.is_file():
        errors.append(f"site/index.html が存在しません: {site_path}")
    else:
        s_txt = site_path.read_text(encoding="utf-8")
        for term, pat in FORBIDDEN_SITE_DEV_TERMS:
            if pat.search(s_txt):
                errors.append(f"site/index.html に禁止開発用語 '{term}' が混入しています")
        for forbidden_official in ("公式窓口", "公式配布案内ページ"):
            if forbidden_official in s_txt:
                errors.append(f"site/index.html に禁止文言 '{forbidden_official}' が残っています")

    # 3.5 v7.3.2: release.yml のバイトコード抑止・テスト2パターンおよび .gitignore の /dist/
    release_yml_path = dist_dir / "workflows" / "release.yml"
    if release_yml_path.is_file():
        r_txt = release_yml_path.read_text(encoding="utf-8")
        if 'PYTHONDONTWRITEBYTECODE: "1"' not in r_txt or "python -B" not in r_txt:
            errors.append("release.yml に PYTHONDONTWRITEBYTECODE / python -B 設定がありません")
    gitignore_path = repo_root / ".gitignore"
    if gitignore_path.is_file():
        gi_lines = [ln.strip() for ln in gitignore_path.read_text(encoding="utf-8").splitlines()]
        if "/dist/" not in gi_lines:
            errors.append(".gitignore に先頭スラッシュ付き /dist/ がありません")

    # 4. release_config.example.json 整合検証（require_manual=true 時の直下 *.pdf map 配置）
    cfg_path = dist_dir / "release_config.example.json"
    if not cfg_path.is_file():
        errors.append(f"release_config.example.json が存在しません: {cfg_path}")
    else:
        try:
            cfg_data = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            errors.append(f"release_config.example.json が不正な JSON です: {exc}")
        else:
            if not isinstance(cfg_data, dict):
                errors.append("release_config.example.json のルートは JSON オブジェクトである必要があります")
            elif cfg_data.get("require_manual") is True:
                cfg_map = cfg_data.get("map")
                has_root_pdf = isinstance(cfg_map, dict) and any(
                    isinstance(dst, str) and "/" not in dst and dst.lower().endswith(".pdf")
                    for dst in cfg_map.values()
                )
                if not has_root_pdf:
                    errors.append(
                        "release_config.example.json は require_manual=true ですが、map に ZIP 直下 *.pdf 配置がありません"
                    )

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


def _copy_minimal_root(dst: Path) -> None:
    """破損検証用の一時リポジトリへ必要最小限の資産を複製する。"""
    dst.mkdir(parents=True, exist_ok=True)
    for rel_file in ("README.md", "LICENSE", ".env.example"):
        src_f = REPO_ROOT / rel_file
        if src_f.is_file():
            shutil.copy2(src_f, dst / rel_file)
    for rel_dir in ("tools", "docs", "tests_template", "tests", ".agents"):
        src_d = REPO_ROOT / rel_dir
        if src_d.is_dir():
            shutil.copytree(src_d, dst / rel_dir)


class TestTemplateReadmeAndGuidesUnit002(unittest.TestCase):
    """UNIT-014 (既存: UNIT-002, UNIT-004, UNIT-005, UNIT-006): テンプレート本体検証・分離テストスイート。"""

    def test_tc005_project_readme_replacement_does_not_break_tests_suite(self) -> None:
        """TC-005 (UNIT-002 / REQ-002): ルート README.md を案件独自内容へ差し替えた環境で tests/ が全件 Pass する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir) / "project_copy"
            tmp_root.mkdir()
            for rel_dir in ("tests", "tools", ".agents", "docs"):
                shutil.copytree(REPO_ROOT / rel_dir, tmp_root / rel_dir)
            artifacts_dir = tmp_root / "docs" / "artifacts"
            if artifacts_dir.exists():
                shutil.rmtree(artifacts_dir)
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            (tmp_root / "README.md").write_text(
                "# 案件独自システム (SampleProject)\n\n本ファイルは案件プロジェクト専用の README です。\n",
                encoding="utf-8",
            )
            (tmp_root / "LICENSE").write_text("Project License\n", encoding="utf-8")

            t0 = time.perf_counter()
            child_env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            proc = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=child_env,
            )
            elapsed = time.perf_counter() - t0

            combined_out = (proc.stdout or "") + "\n" + (proc.stderr or "")
            self.assertEqual(proc.returncode, 0, msg=combined_out)
            self.assertLess(elapsed, 30.0)
            self.assertNotIn("skipped", combined_out.lower())
            self.assertNotIn("FAIL:", combined_out)
            self.assertNotIn("ERROR:", combined_out)
            self.assertIn("OK", combined_out)

    def test_tc006_and_tc011_template_readme_valid_and_detects_corruption(self) -> None:
        """TC-006, TC-011 (UNIT-014 / REQ-002, REQ-003, REQ-009): 本体 README・分離先検証合格と破損検知を確認する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken"
            _copy_minimal_root(broken_root)

            arch_p = broken_root / "docs" / "guidelines" / "dada_architecture_overview.md"
            arch_p.write_text(
                arch_p.read_text(encoding="utf-8").replace('<a id="作業ブランチ"></a>', ""),
                encoding="utf-8",
            )
            rm_p = broken_root / "README.md"
            rm_p.write_text(
                rm_p.read_text(encoding="utf-8").replace("](tools/README.md)", "](tools/missing_link.md)"),
                encoding="utf-8",
            )

            ok_errors = validate_template_readme(REPO_ROOT)
            bad_errors = validate_template_readme(broken_root)

            self.assertEqual(ok_errors, [], msg="\n".join(ok_errors))
            self.assertTrue(any("作業ブランチ" in err for err in bad_errors), msg=bad_errors)
            self.assertTrue(any("相対リンク切れ" in err for err in bad_errors), msg=bad_errors)

    def test_tc007_tests_dir_has_no_template_reference_and_preserves_suite(self) -> None:
        """TC-007 (UNIT-002 / REQ-002): tests/ 配下に tests_template 依存やスキップがなく既存 58 件以上が Pass する。"""
        test_files = sorted((REPO_ROOT / "tests").glob("test_*.py"))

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

            tokens_by_line: dict[int, List[str]] = {}
            for tok in tokenize.generate_tokens(io.StringIO(content).readline):
                if tok.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE):
                    tokens_by_line.setdefault(tok.start[0], []).append(tok.string)
            code_lines = [" ".join(tokens_by_line[ln]) for ln in sorted(tokens_by_line)]
            if tf.name != "test_package_release.py" and any("tests_template" in ln for ln in code_lines):
                found_bad_refs.append(f"{tf.name}: tests_template reference in code")
            elif tf.name == "test_package_release.py":
                if any(
                    re.search(r"REPO_ROOT.*tests_template|discover.*tests_template", ln)
                    for ln in code_lines
                ):
                    found_bad_refs.append(f"{tf.name}: runtime tests_template reference")

            # AST 上で実在する unittest skip デコレータ・skipTest 呼び出しのみを検査する（検証用文字列リテラルの誤検知防止）
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    for dec in node.decorator_list:
                        dec_name = ""
                        if isinstance(dec, ast.Attribute):
                            dec_name = dec.attr
                        elif isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                            dec_name = dec.func.attr
                        elif isinstance(dec, ast.Name):
                            dec_name = dec.id
                        elif isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
                            dec_name = dec.func.id
                        if dec_name in ("skip", "skipIf", "skipUnless"):
                            found_bad_refs.append(f"{tf.name}: skip decorator '{dec_name}' found")
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Attribute) and node.func.attr == "skipTest":
                        found_bad_refs.append(f"{tf.name}: skipTest call found")

        child_env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env=child_env,
        )
        combined = proc.stdout + "\n" + proc.stderr
        ran_match = re.search(r"Ran (\d+) tests?", combined)
        ran_count = int(ran_match.group(1)) if ran_match else 0

        self.assertEqual(found_bad_refs, [])
        self.assertGreaterEqual(len(test_files), 8)
        self.assertEqual(proc.returncode, 0, msg=combined)
        self.assertGreaterEqual(ran_count, 58, msg=combined)
        self.assertNotIn("skipped", combined.lower(), msg=combined)
        self.assertIn("OK", combined, msg=combined)

    def test_tc012_and_tc013_template_guides_valid_and_detects_violations(self) -> None:
        """TC-012, TC-013 (UNIT-005, UNIT-006 / REQ-004, REQ-005): 4ガイド検証合格と異常系検知を確認する。"""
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

            ok_errors = validate_template_guides(REPO_ROOT)
            bad_errors = validate_template_guides(broken_root)

            self.assertEqual(ok_errors, [], msg="\n".join(ok_errors))
            self.assertTrue(any("特定モデル名" in e for e in bad_errors), msg=bad_errors)
            self.assertTrue(any("軽量反映可" in e for e in bad_errors), msg=bad_errors)
            self.assertTrue(any("revision_guide.md" in e for e in bad_errors), msg=bad_errors)

    def test_tc005_tc007_tc009_v724_templates_upgrade_and_readme_checks(self) -> None:
        """TC-005 / TC-007 / TC-009 (UNIT-014): v7.2.4 入口テンプレート・個人情報保護・upgrade_guide 検査と異常系検知を確認する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken_v724"
            _copy_minimal_root(broken_root)

            up_p = broken_root / "docs" / "guidelines" / "upgrade_guide.md"
            up_p.write_text(up_p.read_text(encoding="utf-8").replace("案件保護対象", "対象一覧"), encoding="utf-8")
            p1_p = broken_root / "docs" / "templates" / "agent" / "phase1_agent_requirements_template.md"
            p1_p.write_text(p1_p.read_text(encoding="utf-8").replace("学習利用オフ", "設定"), encoding="utf-8")
            (broken_root / "docs" / "templates" / "dist" / "AGENTS_DIST.md").unlink()

            ok_readme_errs = validate_template_readme(REPO_ROOT)
            ok_guide_errs = validate_template_guides(REPO_ROOT)
            bad_guide_errs = validate_template_guides(broken_root)

        self.assertEqual(ok_readme_errs, [], msg="\n".join(ok_readme_errs))
        self.assertEqual(ok_guide_errs, [], msg="\n".join(ok_guide_errs))
        self.assertTrue(any("案件保護対象" in e for e in bad_guide_errs), msg=bad_guide_errs)
        self.assertTrue(any("学習利用オフ" in e for e in bad_guide_errs), msg=bad_guide_errs)
        self.assertTrue(any("AGENTS_DIST.md" in e for e in bad_guide_errs), msg=bad_guide_errs)

    def test_tc003_and_tc005_v725_model_allocation_and_porting_checks(self) -> None:
        """TC-003, TC-005 (UNIT-014): モデル配分・他環境移植制約・移管先キーワード・禁止モデル名非混入を確認する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken_v725"
            _copy_minimal_root(broken_root)

            ma_p = broken_root / "docs" / "guidelines" / "model_allocation_guide.md"
            ma_p.write_text(ma_p.read_text(encoding="utf-8") + "\n禁止例: gpt-4 を使用する。\n", encoding="utf-8")
            arch_p = broken_root / "docs" / "guidelines" / "dada_architecture_overview.md"
            arch_p.write_text(arch_p.read_text(encoding="utf-8").replace("爆増", "増加"), encoding="utf-8")

            ok_readme = validate_template_readme(REPO_ROOT)
            ok_guides = validate_template_guides(REPO_ROOT)
            bad_readme = validate_template_readme(broken_root)
            bad_guides = validate_template_guides(broken_root)

        self.assertEqual(ok_readme, [], msg="\n".join(ok_readme))
        self.assertEqual(ok_guides, [], msg="\n".join(ok_guides))
        self.assertTrue(any("爆増" in e for e in bad_readme), msg=bad_readme)
        self.assertTrue(any("特定モデル名" in e for e in bad_guides), msg=bad_guides)

    def test_tc025_dist_manual_pages_and_site_templates_and_detects_misconfig(self) -> None:
        """TC-025 (UNIT-014, UNIT-012 / REQ-006): マニュアル雛形・pages.yml・site/index.html の正常合格と異常検知を確認する。"""
        # Arrange: 正規リポジトリと、欠落・/docs公開誤設定・開発用語混入を模擬した一時ルートを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken_tc025"
            shutil.copytree(REPO_ROOT / "docs", broken_root / "docs")

            manual_p = broken_root / "docs" / "templates" / "dist" / "USER_MANUAL_TEMPLATE.md"
            m_txt = manual_p.read_text(encoding="utf-8")
            m_txt = m_txt.replace("## 第7章", "## まとめ")
            m_txt = m_txt.replace("Set-ExecutionPolicy -Scope CurrentUser RemoteSigned", "実行する")
            m_txt = m_txt.replace("75〜80 桁", "適宜")
            manual_p.write_text(m_txt, encoding="utf-8")

            pages_p = broken_root / "docs" / "templates" / "dist" / "workflows" / "pages.yml"
            p_txt = pages_p.read_text(encoding="utf-8").replace('path: "_site"', 'path: "docs"')
            pages_p.write_text(p_txt, encoding="utf-8")

            site_p = broken_root / "docs" / "templates" / "dist" / "site" / "index.html"
            s_txt = site_p.read_text(encoding="utf-8") + "\n<!-- GitHub PR テスト混入 -->\n"
            site_p.write_text(s_txt, encoding="utf-8")

            # Act
            ok_errs = validate_dist_and_pages_templates(REPO_ROOT)
            bad_errs = validate_dist_and_pages_templates(broken_root)

        # Assert: 正規時は 0 件、模擬異常入力では全欠陥を確実に検知すること
        self.assertEqual(ok_errs, [], msg="\n".join(ok_errs))
        self.assertTrue(any("第7章" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("Set-ExecutionPolicy" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("75〜80 桁" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("/docs" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("'GitHub'" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("'PR'" in e for e in bad_errs), msg=bad_errs)

    def test_tc032_readme_line_limit_broken_link_and_mistranslation_guard(self) -> None:
        """TC-032 (UNIT-014 / REQ-008, REQ-009): 501行超過・リンク切れ・誤訳語「反重力」・モデル名・対象外理由欠落の検知を確認する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            broken_root = Path(tmpdir) / "broken_tc032"
            _copy_minimal_root(broken_root)

            rm_p = broken_root / "README.md"
            rm_lines = rm_p.read_text(encoding="utf-8").splitlines()
            # 501 行ちょうどまでパディングし、リンク切れと誤訳語を混入させる
            pad_needed = max(1, 501 - len(rm_lines))
            rm_lines.append("リンク切れテスト: [broken](docs/guidelines/nonexistent.md)")
            rm_lines.append("誤訳テスト: 反重力")
            while len(rm_lines) < 501:
                rm_lines.append(f"padding line {len(rm_lines) + 1}")
            self.assertGreaterEqual(len(rm_lines), 501)
            rm_p.write_text("\n".join(rm_lines) + "\n", encoding="utf-8")

            arch_p = broken_root / "docs" / "guidelines" / "dada_architecture_overview.md"
            arch_p.write_text(
                arch_p.read_text(encoding="utf-8").replace("レビュー性能", "品質") + "\n混入: gemini-4\n",
                encoding="utf-8",
            )

            tr_p = broken_root / "tools" / "README.md"
            tr_p.write_text(tr_p.read_text(encoding="utf-8").replace("対象外", "除外"), encoding="utf-8")

            ok_errs = validate_template_readme(REPO_ROOT)
            bad_errs = validate_template_readme(broken_root)

        self.assertEqual(ok_errs, [], msg="\n".join(ok_errs))
        self.assertFalse(FORBIDDEN_MODEL_ID_PATTERN.search("gemini-decision-2"))
        self.assertFalse(FORBIDDEN_MODEL_ID_PATTERN.search("gemini-decision-1"))
        self.assertTrue(any("500 行を超えています" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("相対リンク切れ" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("反重力" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("レビュー性能" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("特定モデル名" in e for e in bad_errs), msg=bad_errs)
        self.assertTrue(any("対象外" in e for e in bad_errs), msg=bad_errs)

    def test_v733_repo_release_audit_clean_without_config_and_version_file(self) -> None:
        """v7.3.3 UNIT-001 (REQ-001, REQ-005): DADAProcess 本体リポジトリ無設定クリーン監査と .agents/DADA_VERSION を検証する。"""
        tools_dir = REPO_ROOT / "tools"
        if str(tools_dir) not in sys.path:
            sys.path.insert(0, str(tools_dir))
        import release_audit  # noqa: E402

        # Arrange / Act: 本体リポジトリ無設定監査および版数正本ファイル読込
        res = release_audit.audit_repository(REPO_ROOT, scope="all")
        ver_file = REPO_ROOT / ".agents" / "DADA_VERSION"

        # Assert: 違反 0 件・実ホーム非露出・版数正本が有効なセマンティックバージョンであること
        self.assertEqual(res["exit_code"], 0, msg=res["findings"])
        self.assertEqual(res["violation_count"], 0)
        self.assertEqual(res["root"], "<repo-root>")
        home_name = Path.home().name
        if home_name:
            self.assertNotIn(home_name, res["root"])
        self.assertTrue(ver_file.is_file())
        ver_text = ver_file.read_text(encoding="utf-8").strip()
        self.assertRegex(ver_text, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
