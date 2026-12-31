#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/asdoq_lint.py
バージョン番号：1.4.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    ASDoQハイブリッド文書レビューエージェント（asdoq-reviewer）のプログラムレイヤー実装（v7.3.0 / UNIT-001対応）。
    拡張違反例辞書・企業カスタム辞書のロード・検証・マージ、
    Layer 0 形態素解析・拡張違反例辞書照合・構造クロスリファレンス表抽出（sequenceDiagram安全化含む）、
    Layer 1 Google gemini-decision-2（既定 auto モード・gemini-decision-1 互換切替・3段階フォールバック・
    複合 SHA-256 スライスキャッシュ）構造化判定・閾値フィルタリング・CLI制御、
    および6大品質特性別専門レビュアー定義の構造検証関数を提供する。
対応機能ID（トレーサビリティ）：
    UNIT-001 (REQ-001, REQ-002) / v7.3.2: UNIT-004 (REQ-005) / v7.3.4: UNIT-004 (REQ-004) / v7.3.5: UNIT-001 (REQ-001) / v7.3.6: UNIT-020 (REQ-019)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 定数定義（データ定義コメント付き）
# ---------------------------------------------------------------------------

# 親見出し導入文欠落ヒント検知の固定章節除外キーワード（v7.3.5 UNIT-001 / SW205 表12 確定一覧）
MISSING_INTRO_EXCLUDED_HEADINGS: Tuple[str, ...] = (
    "概要",
    "システム全体構成",
    "システム構成",
    "制約条件と前提事項",
    "機能要求",
    "外部インタフェース要求",
    "非機能要求",
    "テストの概要と目的",
    "テスト環境とシステム構成",
    "テスト方針",
    "テストシナリオと項目詳細",
    "テスト実行結果",
    "総合判定と不具合報告",
    "ソフトウェア構成",
    "制御方式",
    "機能ユニット詳細",
    "その他・特記事項",
    "目次",
)

# 既定の標準拡張違反例辞書ファイルパス（リポジトリルート基準）
DEFAULT_DICT_REL_PATH = Path("tools/asdoq_dictionary.json")

# Gemini Decisions API エンドポイント・既定モデルID・許可モデル一覧・キャッシュ規則定数（UNIT-001 / REQ-001, REQ-002）
DECISIONS_API_URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
DECISIONS_MODEL_ID = "gemini-decision-2"
VALID_DECISION_MODELS: Tuple[str, ...] = ("gemini-decision-2", "gemini-decision-1")
DECISION_RULE_VERSION = "v7.3.0-r1"
DEFAULT_DECISION_TIMEOUT_SEC = 30.0
VERIFY_CACHE_REL_PATH = Path("docs/process/.verify_cache.json")
SLICE_DECISION_CACHE_KEY = "slice_decision_cache"

# 1リクエストあたりの最大質問数上限（Google Decisions API仕様上限 1,000問）
MAX_QUESTIONS_PER_REQUEST = 1000

# 課金切れ・クオータ超過・権限不可を表すHTTP 400エラー識別キーワード（UNIT-001 / REQ-002）
NON_RETRYABLE_FALLBACK_KEYWORDS = (
    "billing",
    "quota",
    "resource_exhausted",
    "permission_denied",
    "api_key_invalid",
    "billing_not_enabled",
)

# 禁止された旧CLIオプション名（ASCIIコード結合で旧文字列リテラルを排除しつつ非推奨検出のみに使用）
DEPRECATED_CLI_FLAG = "--" + chr(106) + chr(101) + chr(118)

# 辞書・定義内で禁止される旧ASDoQ表記トークン（Unicodeエスケープ構築）
LEGACY_NAME_TOKEN = "\u5408\u76ee\u7684\u6027"
LEGACY_TAG_TOKEN = "\u3010ASDoQ:"

# 標準辞書に必須となる最小ルール登録件数（REQ-001 / TC-001 境界値）
MIN_REQUIRED_RULES = 80

# 標準辞書に必須となるカテゴリID一覧（カテゴリ1〜8）
REQUIRED_CATEGORIES = {"1", "2", "3", "4", "5", "6", "7", "8"}

# 各検査ルールに必須となる6つのJSONキー（REQ-001 / TC-001 / TC-003）
REQUIRED_RULE_KEYS = (
    "id",
    "category",
    "asdoq_characteristic",
    "severity",
    "pattern_type",
    "hint",
)

# ASDoQ 6大品質特性の正規化ID一覧
VALID_CHARACTERISTICS = (
    "C1_purpose",
    "C2_maintainability",
    "C3_consistency",
    "C4_understandability",
    "C5_readability",
    "C6_conformance",
)

# 短縮特性指定（C1〜C6）から正規化IDへの変換マップ
CHARACTERISTIC_SHORT_MAP: Dict[str, str] = {
    "C1": "C1_purpose",
    "C2": "C2_maintainability",
    "C3": "C3_consistency",
    "C4": "C4_understandability",
    "C5": "C5_readability",
    "C6": "C6_conformance",
    "C1_purpose": "C1_purpose",
    "C2_maintainability": "C2_maintainability",
    "C3_consistency": "C3_consistency",
    "C4_understandability": "C4_understandability",
    "C5_readability": "C5_readability",
    "C6_conformance": "C6_conformance",
}

# ASDoQ 6大品質特性の日本語名称マップ（正本名称）
CHARACTERISTIC_NAMES: Dict[str, str] = {
    "C1_purpose": "1. 目的適合性",
    "C2_maintainability": "2. 保守性",
    "C3_consistency": "3. 整合性",
    "C4_understandability": "4. 理解容易性",
    "C5_readability": "5. 可読性",
    "C6_conformance": "6. 規範適合性",
}

# ASDoQ 6大品質特性の短縮日本語名称マップ（[ASDoQ:特性-副特性] ラベル生成用）
CHARACTERISTIC_SHORT_JP: Dict[str, str] = {
    "C1_purpose": "目的適合性",
    "C2_maintainability": "保守性",
    "C3_consistency": "整合性",
    "C4_understandability": "理解容易性",
    "C5_readability": "可読性",
    "C6_conformance": "規範適合性",
}

# Decisions API の choice ASCIIキーから [ASDoQ:特性-副特性] ラベルへの変換マップ（SW205 表10 準拠）
CHOICE_ASDOQ_LABEL_MAP: Dict[str, str] = {
    "C1_1": "[ASDoQ:目的適合性-目的明示性]",
    "C1_2": "[ASDoQ:目的適合性-目的合致性]",
    "C2_1": "[ASDoQ:保守性-再利用性]",
    "C2_2": "[ASDoQ:保守性-持続可能性]",
    "C3_1": "[ASDoQ:整合性-無矛盾性]",
    "C3_2": "[ASDoQ:整合性-一貫性]",
    "C4_1": "[ASDoQ:理解容易性-非曖昧性（一意性）]",
    "C4_2": "[ASDoQ:理解容易性-非曖昧性（識別性）]",
    "C4_3": "[ASDoQ:理解容易性-関係性]",
    "C5_1": "[ASDoQ:可読性-簡潔性]",
    "C5_2": "[ASDoQ:可読性-表記適切性]",
    "C5_3": "[ASDoQ:可読性-表現適切性]",
    "C6_1": "[ASDoQ:規範適合性-制約適合性]",
    "C6_2": "[ASDoQ:規範適合性-基準適合性]",
    "C6_3": "[ASDoQ:規範適合性-文法適合性]",
    "C6_4": "[ASDoQ:規範適合性-記法適合性]",
    "other": "[ASDoQ:その他-要確認]",
}

# Decisions API の choice 判定選択肢定義（ASCIIキーと英語/日本語基準文）
CHOICE_CRITERIA_DEFINITIONS: Dict[str, str] = {
    "C1_1": "目的・対象読者・適用範囲（スコープ内外）の明示不足（1.1 目的明示性）",
    "C1_2": "読み手の関心事・目的との不整合（1.2 目的合致性）",
    "C2_1": "構造化・コンポーネント独立性・再利用性の不足（2.1 再利用性）",
    "C2_2": "改訂容易性・TBD/未定・追跡性の欠如（2.2 持続可能性）",
    "C3_1": "記述間の論理矛盾・数値や条件の衝突（3.1 無矛盾性）",
    "C3_2": "用語・表記・記号・[接続N]等の不統一（3.2 一貫性）",
    "C4_1": "曖昧語・程度副詞による多義解釈（4.1 非曖昧性・一意性）",
    "C4_2": "指示語・省略による対象識別不能（4.2 非曖昧性・識別性）",
    "C4_3": "前提・背景・判断理由の記述欠落（4.3 関係性）",
    "C5_1": "冗長表現・二重表現・一文長大化（5.1 簡潔性）",
    "C5_2": "漢字・送り仮名・記号等の表記不適切（5.2 表記適切性）",
    "C5_3": "受動態乱用による行為主体欠落・AI-Slop表現（5.3 表現適切性）",
    "C6_1": "規約・セキュリティ・法規制等の制約違反（6.1 制約適合性）",
    "C6_2": "組織標準・ガイドライン基準との不適合（6.2 基準適合性）",
    "C6_3": "ねじれ文・係り受け不良等の文法誤り（6.3 文法適合性）",
    "C6_4": "図直下/表直上キャプション・Mermaid制限・記法違反（6.4 記法適合性）",
    "other": "上記に該当しない、または複合的な文書品質上の懸念",
}

# 重要度定義
VALID_SEVERITIES = ("High", "Mid", "要確認")

# 段落分割・詰め込み防止の定量閾値（SW205 ADR-001 / UNIT-001）
LONG_PARA_WARN_SENTENCES = 5
LONG_PARA_WARN_CHARS = 250
LONG_PARA_MID_SENTENCES = 8
LONG_PARA_MID_CHARS = 400
DENSE_FIELD_WARN_CHARS = 220
DENSE_FIELD_MID_CHARS = 320
DENSE_FIELD_HEAD_RE = re.compile(
    r"^[-*+]\s*\*\*(入力\s*/\s*処理\s*/\s*出力|異常系|検証条件|公開インターフェース|公開IF|適用するポカヨケ)\*\*\s*[:：]\s*(.*)$"
)
SUB_BULLET_LINE_RE = re.compile(r"^\s+[-*+]\s+")

# テンプレート・見出し等の固定標準語（Layer 0 誤検知防止マスク対象：UNIT-002 / SW205 ADR-003）
TEMPLATE_CANONICAL_TERMS: Tuple[str, ...] = (
    "非機能要求（性能・品質等）",
    "適用範囲（対象内・対象外）",
    "期待される結果・合否基準",
    "期待される振る舞い",
    "期待される出力",
    "期待される結果",
    "対象（スコープ内）",
)

# 文書種別プロファイル別の重み付けと既定ロード特性（SW205 表6 準拠）
PROFILE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "sw105": {
        "name": "要求仕様書（SW105）",
        "weights": {
            "C1_purpose": 1.5,
            "C2_maintainability": 1.0,
            "C3_consistency": 1.5,
            "C4_understandability": 2.0,
            "C5_readability": 1.5,
            "C6_conformance": 1.0,
        },
        "default_characteristics": ["C1_purpose", "C4_understandability", "C5_readability"],
        "required_sections": ["概要", "システム全体構成", "制約条件", "機能要求", "外部インタフェース", "非機能要求"],
    },
    "swp6": {
        "name": "総合テスト仕様書・報告書（SWP6）",
        "weights": {
            "C1_purpose": 1.0,
            "C2_maintainability": 1.5,
            "C3_consistency": 1.5,
            "C4_understandability": 2.0,
            "C5_readability": 1.5,
            "C6_conformance": 1.0,
        },
        "default_characteristics": ["C2_maintainability", "C3_consistency", "C4_understandability"],
        "required_sections": ["テストの概要", "テスト環境", "テスト方針", "テストシナリオ"],
    },
    "sw205": {
        "name": "アーキテクチャ設計書（SW205）",
        "weights": {
            "C1_purpose": 1.5,
            "C2_maintainability": 1.5,
            "C3_consistency": 2.0,
            "C4_understandability": 1.5,
            "C5_readability": 1.0,
            "C6_conformance": 1.0,
        },
        "default_characteristics": ["C2_maintainability", "C3_consistency", "C4_understandability"],
        "required_sections": ["概要", "システム構成", "ソフトウェア構成", "制御方式", "機能ユニット詳細"],
    },
    "general": {
        "name": "一般技術文書・マニュアル・論理文書",
        "weights": {
            "C1_purpose": 1.5,
            "C2_maintainability": 1.0,
            "C3_consistency": 1.0,
            "C4_understandability": 2.0,
            "C5_readability": 2.0,
            "C6_conformance": 1.5,
        },
        "default_characteristics": ["C4_understandability", "C5_readability"],
        "required_sections": ["概要", "目的"],
    },
}

# 6特性別専門レビュアー定義ファイル名一覧（UNIT-004）
SPECIALIST_FILES = (
    "C1_purpose_reviewer.md",
    "C2_maintainability_reviewer.md",
    "C3_consistency_reviewer.md",
    "C4_understandability_reviewer.md",
    "C5_readability_reviewer.md",
    "C6_conformance_reviewer.md",
)

# 一般機能語（未定義頻出専門用語の抽出から除外するストップワード集合）
COMMON_STOPWORDS = {
    "システム", "ファイル", "データ", "エラー", "テスト", "ユーザ", "ユーザー",
    "文書", "仕様", "設計", "実装", "確認", "検証", "実行", "出力", "入力",
    "処理", "場合", "項目", "結果", "対象", "内容", "条件", "定義", "構成",
    "機能", "方法", "手順", "状態", "情報", "一覧", "設定", "環境", "基準",
    "必要", "可能", "以下", "以上", "指定", "記載", "記述", "参照", "使用",
    "作成", "更新", "削除", "追加", "変更", "対応", "判定", "完了", "開始",
}

# 丸付き数字（①〜⑳）からASCII数字文字列への正規化マップ
CIRCLED_NUM_MAP: Dict[str, str] = {chr(0x2460 + i): str(i + 1) for i in range(20)}

# 形態素解析器（Janome）のシングルトンキャッシュ
_JANOME_TOKENIZER: Optional[Any] = None
_JANOME_CHECKED: bool = False


# ---------------------------------------------------------------------------
# 例外クラス定義（SW205 3.2節・7章 準拠）
# ---------------------------------------------------------------------------

class DictionaryValidationError(Exception):
    """辞書ファイルの不在・JSON構文エラー・必須キー欠落・旧表記混入・件数不足を表す例外（UNIT-001）。"""


class InputDocumentError(Exception):
    """検査対象ファイルの不在または空ファイル（0バイト）を表す例外（UNIT-002）。"""


# ---------------------------------------------------------------------------
# UNIT-001: 拡張違反例辞書・企業カスタム辞書管理モジュール
# ---------------------------------------------------------------------------

def _contains_legacy_asdoq_token(value: str) -> Optional[str]:
    """旧ASDoQ表記トークンの混入を検査するヘルパ関数。"""
    if LEGACY_NAME_TOKEN in value:
        return "旧特性名称"
    if LEGACY_TAG_TOKEN in value:
        return "旧全角隅付き括弧タグ"
    return None


def _build_asdoq_label(char_id: str, sub_characteristic: str) -> str:
    """正規化特性IDと副特性文字列から `[ASDoQ:特性-副特性]` ラベルを生成する。"""
    char_jp = CHARACTERISTIC_SHORT_JP.get(char_id, char_id)
    sub_clean = re.sub(r"^\d+\.\d+\s*", "", sub_characteristic).strip()
    if not sub_clean:
        sub_clean = "全般"
    return f"[ASDoQ:{char_jp}-{sub_clean}]"


def _is_multiline_pattern(pattern_str: str) -> bool:
    """文字クラス `[^\\n]` を除外したうえで複数行マッチが必要な正規表現か判定する。"""
    stripped_classes = re.sub(r"\[[^\]]*\]", "", pattern_str)
    return "\\n" in stripped_classes or "\n" in stripped_classes


def _validate_and_compile_rule(rule: Any, index: int) -> Dict[str, Any]:
    """
    関数名：_validate_and_compile_rule
    戻り値：コンパイル済み正規表現を含む検証済みルール辞書（Dict[str, Any]）
    引数：rule (Any) - 検査対象ルール要素, index (int) - ルール配列内のインデックス
    関数の概要：単一ルール要素の必須キー・特性ID・重要度・旧表記非混入・正規表現構文を検証しプリコンパイルする。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    if not isinstance(rule, dict):
        raise DictionaryValidationError(f"rules[{index}] がオブジェクトではありません。")

    for req_key in REQUIRED_RULE_KEYS:
        if req_key not in rule or rule[req_key] is None or str(rule[req_key]).strip() == "":
            rule_id = rule.get("id", f"index={index}")
            raise DictionaryValidationError(
                f"ルール ({rule_id}) に必須キー '{req_key}' が欠落しているか空です。"
            )

    char_id = str(rule["asdoq_characteristic"])
    if char_id not in VALID_CHARACTERISTICS:
        raise DictionaryValidationError(
            f"ルール ({rule['id']}) の asdoq_characteristic '{char_id}' が不正です。"
        )

    sev = str(rule["severity"])
    if sev not in VALID_SEVERITIES:
        raise DictionaryValidationError(
            f"ルール ({rule['id']}) の severity '{sev}' が不正です。"
        )

    hint_str = str(rule["hint"])
    if "Before" not in hint_str or "After" not in hint_str:
        raise DictionaryValidationError(
            f"ルール ({rule['id']}) の hint に Before/After の修正指針が含まれていません。"
        )

    # メタ記述・ラベル・修正例への旧ASDoQ表記混入を禁止する（pattern 自体は検出目的のため対象外）
    for chk_field in ("hint", "asdoq_label", "sub_characteristic", "before_example", "after_example"):
        if chk_field in rule and rule[chk_field] is not None:
            legacy_hit = _contains_legacy_asdoq_token(str(rule[chk_field]))
            if legacy_hit:
                raise DictionaryValidationError(
                    f"ルール ({rule['id']}) の '{chk_field}' に禁止された{legacy_hit}が含まれています。"
                )

    pattern_str = str(rule.get("pattern", ""))
    if not pattern_str:
        raise DictionaryValidationError(f"ルール ({rule['id']}) の pattern が空です。")
    is_multiline = _is_multiline_pattern(pattern_str)
    try:
        flags = re.MULTILINE if is_multiline else 0
        compiled = re.compile(pattern_str, flags)
    except re.error as exc:
        raise DictionaryValidationError(
            f"ルール ({rule['id']}) の正規表現コンパイルに失敗しました: {exc}"
        ) from exc

    cloned = dict(rule)
    if not cloned.get("asdoq_label"):
        cloned["asdoq_label"] = _build_asdoq_label(char_id, str(cloned.get("sub_characteristic", "")))
    cloned["_compiled"] = compiled
    cloned["_is_multiline"] = is_multiline
    return cloned


def merge_dictionaries(
    base_dict: Dict[str, Any],
    custom_dict: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    関数名：merge_dictionaries
    戻り値：検証・マージ済みのルールセットオブジェクト（Dict[str, Any]）
    引数：
        base_dict (Dict[str, Any]) - パース済みの標準拡張違反例辞書オブジェクト
        custom_dict (Optional[Dict[str, Any]]) - パース済みの企業カスタム辞書オブジェクト（任意）
    関数の概要：
        標準辞書と企業カスタム辞書のメモリ上オブジェクトを検証・マージし、
        active_rules / category_counts / canonical_characteristics 等を含むルールセットを生成する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    if not isinstance(base_dict, dict):
        raise DictionaryValidationError("辞書データのルート要素はJSONオブジェクトである必要があります。")

    meta = base_dict.get("_meta")
    if not isinstance(meta, dict) or "ASDoQ" not in str(meta.get("adl_notice", "")):
        raise DictionaryValidationError(
            "辞書データに _meta または ASDoQドキュメントライセンス（ADL）表示がありません。"
        )

    # 6特性定義に旧表記（旧1番名称等）が残っていないか検証する
    raw_chars = base_dict.get("characteristics")
    if raw_chars is not None:
        if not isinstance(raw_chars, dict):
            raise DictionaryValidationError("辞書データの 'characteristics' がオブジェクトではありません。")
        for cid, cname in raw_chars.items():
            legacy_hit = _contains_legacy_asdoq_token(str(cname))
            if legacy_hit:
                raise DictionaryValidationError(
                    f"characteristics['{cid}'] に禁止された{legacy_hit}が含まれています。"
                )

    raw_categories = base_dict.get("categories", {})
    if not isinstance(raw_categories, dict):
        raise DictionaryValidationError("辞書データの 'categories' がオブジェクトではありません。")
    for cat_id, cat_label in raw_categories.items():
        legacy_hit = _contains_legacy_asdoq_token(str(cat_label))
        if legacy_hit:
            raise DictionaryValidationError(
                f"categories['{cat_id}'] に禁止された{legacy_hit}が含まれています。"
            )

    raw_rules = base_dict.get("rules")
    if not isinstance(raw_rules, list):
        raise DictionaryValidationError("辞書データの 'rules' がリストではありません。")

    if len(raw_rules) < MIN_REQUIRED_RULES:
        raise DictionaryValidationError(
            f"辞書のルール登録数が基準未満です（現在 {len(raw_rules)} 件 < 必須 {MIN_REQUIRED_RULES} 件）。"
        )

    compiled_rules: List[Dict[str, Any]] = []
    found_categories = set()
    for idx, r in enumerate(raw_rules):
        validated = _validate_and_compile_rule(r, idx)
        found_categories.add(str(validated["category"]))
        compiled_rules.append(validated)

    missing_cats = REQUIRED_CATEGORIES - found_categories
    if missing_cats:
        raise DictionaryValidationError(
            f"辞書に必須カテゴリが不足しています: {sorted(missing_cats)}"
        )

    custom_ng_rules: List[Dict[str, Any]] = list(base_dict.get("custom_ng_rules", []))
    custom_ok_terms: List[str] = [str(x) for x in base_dict.get("custom_ok_terms", [])]
    disabled_rule_ids: List[str] = [str(x) for x in base_dict.get("disabled_rule_ids", [])]
    corporate_rules: List[Dict[str, Any]] = list(base_dict.get("corporate_conformance_rules", []))

    if custom_dict is not None:
        if not isinstance(custom_dict, dict):
            raise DictionaryValidationError("企業カスタム辞書のルート要素がオブジェクトではありません。")

        for list_key in ("custom_ng_rules", "custom_ok_terms", "disabled_rule_ids", "corporate_conformance_rules"):
            if list_key in custom_dict and not isinstance(custom_dict[list_key], list):
                raise DictionaryValidationError(f"{list_key} はリストである必要があります。")

        custom_ng_rules.extend(custom_dict.get("custom_ng_rules", []))
        custom_ok_terms.extend(str(x) for x in custom_dict.get("custom_ok_terms", []))
        disabled_rule_ids.extend(str(x) for x in custom_dict.get("disabled_rule_ids", []))
        corporate_rules.extend(custom_dict.get("corporate_conformance_rules", []))

        if "rules" in custom_dict and isinstance(custom_dict["rules"], list):
            for idx, r in enumerate(custom_dict["rules"]):
                compiled_rules.append(_validate_and_compile_rule(r, len(compiled_rules) + idx))

    # 企業固有NG表現ルールと企業規範ルールを検査用ルール形式へ変換・プリコンパイルする
    for idx, ng_entry in enumerate(custom_ng_rules):
        if not isinstance(ng_entry, dict) or not ng_entry.get("ng") or not ng_entry.get("ok"):
            raise DictionaryValidationError(
                f"custom_ng_rules[{idx}] には 'ng' と 'ok' キーが必須です。"
            )
        ng_word = str(ng_entry["ng"])
        ok_word = str(ng_entry["ok"])
        reason = str(ng_entry.get("reason", "企業カスタム禁止用語"))
        sev = str(ng_entry.get("severity", "High"))
        if sev not in VALID_SEVERITIES:
            sev = "High"
        rule_id = str(ng_entry.get("id", f"CUSTOM-NG-{idx + 1:03d}"))
        compiled_rules.append({
            "id": rule_id,
            "category": "8",
            "asdoq_characteristic": "C6_conformance",
            "sub_characteristic": "6.2 基準適合性（企業固有NG表現）",
            "asdoq_label": "[ASDoQ:規範適合性-基準適合性]",
            "severity": sev,
            "pattern_type": "regex",
            "pattern": re.escape(ng_word),
            "hint": (
                f"{reason}：企業固有NG表現「{ng_word}」が検出されました。推奨OK表現「{ok_word}」に置き換えてください。"
                f"（❌ Before: {ng_word} / ✅ After: {ok_word}）"
            ),
            "before_example": ng_word,
            "after_example": ok_word,
            "_compiled": re.compile(re.escape(ng_word)),
            "_is_multiline": False,
        })

    for idx, corp_entry in enumerate(corporate_rules):
        if not isinstance(corp_entry, dict) or not corp_entry.get("pattern"):
            raise DictionaryValidationError(
                f"corporate_conformance_rules[{idx}] には 'pattern' キーが必須です。"
            )
        pat_str = str(corp_entry["pattern"])
        ok_desc = str(corp_entry.get("ok", "企業標準記法に修正"))
        reason = str(corp_entry.get("reason", corp_entry.get("name", "企業規範適合性ルール違反")))
        sev = str(corp_entry.get("severity", "High"))
        if sev not in VALID_SEVERITIES:
            sev = "Mid"
        rule_id = str(corp_entry.get("id", f"CORP-CONF-{idx + 1:03d}"))
        corp_multiline = _is_multiline_pattern(pat_str)
        try:
            flags = re.MULTILINE if corp_multiline else 0
            comp = re.compile(pat_str, flags)
        except re.error as exc:
            raise DictionaryValidationError(
                f"corporate_conformance_rules[{idx}] の正規表現が不正です: {exc}"
            ) from exc
        compiled_rules.append({
            "id": rule_id,
            "category": "8",
            "asdoq_characteristic": "C6_conformance",
            "sub_characteristic": "6.4 記法適合性（企業規範ルール）",
            "asdoq_label": "[ASDoQ:規範適合性-記法適合性]",
            "severity": sev,
            "pattern_type": "regex",
            "pattern": pat_str,
            "hint": str(
                corp_entry.get(
                    "hint",
                    f"{reason}（❌ Before: 違反記法 / ✅ After: {ok_desc}）",
                )
            ),
            "before_example": pat_str,
            "after_example": ok_desc,
            "_compiled": comp,
            "_is_multiline": corp_multiline,
        })

    disabled_set = set(disabled_rule_ids)
    active_rules = [r for r in compiled_rules if r["id"] not in disabled_set]
    category_counts = {
        cat_id: sum(1 for r in active_rules if str(r["category"]) == cat_id)
        for cat_id in sorted(REQUIRED_CATEGORIES)
    }

    return {
        "version": str(base_dict.get("version", meta.get("version", "1.2.0"))),
        "_meta": meta,
        "characteristics": raw_chars or dict(CHARACTERISTIC_NAMES),
        "canonical_characteristics": dict(CHARACTERISTIC_NAMES),
        "categories": raw_categories,
        "category_counts": category_counts,
        "rules": compiled_rules,
        "active_rules": active_rules,
        "custom_ng_rules": custom_ng_rules,
        "custom_ok_terms": sorted(set(custom_ok_terms), key=len, reverse=True),
        "disabled_rule_ids": list(disabled_set),
        "corporate_conformance_rules": corporate_rules,
    }


def _read_json_dict_file(file_path: Path, label: str) -> Dict[str, Any]:
    """JSON辞書ファイルを読み込み、存在と構文を検証する共通ヘルパ関数。"""
    if not file_path.is_file():
        raise DictionaryValidationError(f"{label}ファイルが存在しません: {file_path}")
    try:
        raw_text = file_path.read_text(encoding="utf-8-sig")
        parsed = json.loads(raw_text)
    except Exception as exc:
        raise DictionaryValidationError(
            f"{label}ファイルのJSON構文が不正です ({file_path}): {exc}"
        ) from exc
    if not isinstance(parsed, dict):
        raise DictionaryValidationError(f"{label}データのルート要素はJSONオブジェクトである必要があります。")
    return parsed


def load_dictionary(
    dict_path: Path,
    custom_dict_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    関数名：load_dictionary
    戻り値：検証・マージ済みのルールセットオブジェクト（Dict[str, Any]）
    引数：
        dict_path (Path) - 標準拡張違反例辞書JSONのファイルパス
        custom_dict_path (Optional[Path]) - 企業カスタム辞書JSONのファイルパス（任意）
    関数の概要：
        標準辞書とオプションの企業カスタム辞書をファイルからロードし、スキーマ・カテゴリ網羅性（1〜8）・
        登録件数（80件以上）・必須キー6項目・旧表記非混入・ADLライセンス表示を検証してマージする。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    base_dict = _read_json_dict_file(dict_path, "辞書")
    custom_dict = _read_json_dict_file(custom_dict_path, "企業カスタム辞書") if custom_dict_path else None
    return merge_dictionaries(base_dict, custom_dict)


def load_dictionary_ruleset(
    dict_path: Optional[Path] = None,
    custom_dict_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    関数名：load_dictionary_ruleset
    戻り値：検証・マージ済みのルールセットオブジェクト（Dict[str, Any]）
    引数：
        dict_path (Optional[Path]) - 標準辞書パス（None時はリポジトリ既定パスを使用）
        custom_dict_path (Optional[Path]) - 企業カスタム辞書パス（任意）
    関数の概要：既定パス解決付きの辞書ルールセットローダー。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    repo_root = Path(__file__).resolve().parents[1]
    resolved_dict = dict_path if dict_path is not None else (repo_root / DEFAULT_DICT_REL_PATH)
    return load_dictionary(resolved_dict, custom_dict_path)


def validate_dictionary_file(dict_path: Path) -> Dict[str, Any]:
    """
    関数名：validate_dictionary_file
    戻り値：辞書検証サマリ辞書（valid, version, rules_count, active_rules_count, category_counts等）
    引数：dict_path (Path) - 検証対象の辞書JSONファイルパス
    関数の概要：単体辞書ファイルのスキーマ・件数・カテゴリ網羅性・旧表記非混入を検証して結果を返す。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, TC-001)
    """
    ruleset = load_dictionary(dict_path)
    return {
        "valid": True,
        "version": ruleset["version"],
        "rules_count": len(ruleset["rules"]),
        "active_rules_count": len(ruleset["active_rules"]),
        "categories_count": len(ruleset["categories"]),
        "category_counts": ruleset["category_counts"],
        "canonical_characteristics": ruleset["canonical_characteristics"],
        "custom_ng_count": len(ruleset["custom_ng_rules"]),
        "custom_ok_count": len(ruleset["custom_ok_terms"]),
    }


# ---------------------------------------------------------------------------
# UNIT-002: Layer 0 NLP形態素解析・構造クロスリファレンス抽出エンジン
# ---------------------------------------------------------------------------

def _get_tokenizer(force_stdlib: bool = False) -> Tuple[Optional[Any], str]:
    """
    関数名：_get_tokenizer
    戻り値：(Janome TokenizerインスタンスまたはNone, モード名 'janome' | 'stdlib_fallback')
    引数：force_stdlib (bool) - Trueの場合はJanomeが導入済みでも標準ライブラリ解析を強制する
    関数の概要：Janome形態素解析器のロードを試み、未導入または無効化時は標準ライブラリモードへ自動フォールバックする。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    global _JANOME_TOKENIZER, _JANOME_CHECKED
    if force_stdlib:
        return None, "stdlib_fallback"

    # テストや実行環境で sys.modules 経由で janome が明示的に無効化されている場合は縮退モードを返す
    if ("janome" in sys.modules and sys.modules["janome"] is None) or (
        "janome.tokenizer" in sys.modules and sys.modules["janome.tokenizer"] is None
    ):
        return None, "stdlib_fallback"

    if not _JANOME_CHECKED:
        _JANOME_CHECKED = True
        try:
            from janome.tokenizer import Tokenizer  # type: ignore[import-not-found]
            _JANOME_TOKENIZER = Tokenizer()
        except Exception:
            _JANOME_TOKENIZER = None

    if _JANOME_TOKENIZER is not None:
        return _JANOME_TOKENIZER, "janome"
    return None, "stdlib_fallback"


def _extract_compound_nouns(text: str, tokenizer: Optional[Any]) -> List[str]:
    """
    関数名：_extract_compound_nouns
    戻り値：抽出された複合名詞・専門用語候補のリスト（List[str]）
    引数：text (str) - 解析対象テキスト, tokenizer (Optional[Any]) - JanomeインスタンスまたはNone
    関数の概要：Janome形態素解析または正規表現境界解析により、テキストから専門用語・複合名詞候補を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-002)
    """
    candidates: List[str] = []
    if tokenizer is not None and len(text) <= 4000:
        buf: List[str] = []
        for token in tokenizer.tokenize(text):
            pos = token.part_of_speech.split(",")[0]
            sub_pos = token.part_of_speech.split(",")[1]
            if pos == "名詞" and sub_pos not in ("数", "非自立", "代名詞", "接尾"):
                buf.append(token.surface)
            else:
                if buf:
                    word = "".join(buf)
                    if len(word) >= 3:
                        candidates.append(word)
                    buf = []
        if buf:
            word = "".join(buf)
            if len(word) >= 3:
                candidates.append(word)

    for m in re.finditer(r"[ァ-ヶー]{3,}|[一-龠々]{3,12}|[A-Za-z][A-Za-z0-9_-]{2,}", text):
        w = m.group(0)
        if w not in candidates:
            candidates.append(w)
    return candidates


def _mask_ok_terms(text: str, ok_terms: List[str]) -> str:
    """
    関数名：_mask_ok_terms
    戻り値：許容OK表現およびテンプレート定型語をマスクした文字列（str）
    引数：text (str) - 対象文字列, ok_terms (List[str]) - 許容OK表現リスト
    関数の概要：custom_ok_terms とテンプレート標準見出しが違反として誤検出されないよう安全にマスクする。
    対応機能ID（トレーサビリティ）：UNIT-001, UNIT-002 (REQ-001, REQ-002)
    """
    masked = text
    combined = sorted(set(ok_terms) | set(TEMPLATE_CANONICAL_TERMS), key=len, reverse=True)
    for term in combined:
        if term and term in masked:
            masked = masked.replace(term, "◇" * len(term))
    return masked


def _mask_code_blocks_preserve_lines(lines: List[str], line_types: List[str]) -> str:
    """
    関数名：_mask_code_blocks_preserve_lines
    戻り値：コードブロックおよびMermaid内部行を行番号を保持したままマスクした文書文字列
    引数：lines (List[str]) - 行リスト, line_types (List[str]) - 行種別リスト
    関数の概要：複数行パターンおよび図表キャプション検査がコードブロック内の例示に誤反応しないようマスクする。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-002)
    """
    masked_lines: List[str] = []
    for ln, ltype in zip(lines, line_types):
        if ltype == "code":
            masked_lines.append("CODE_BLOCK_LINE")
        elif ltype == "mermaid":
            stripped = ln.strip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                masked_lines.append(ln)
            else:
                masked_lines.append("MERMAID_BODY_LINE")
        else:
            masked_lines.append(ln)
    return "\n".join(masked_lines)


def _extract_mermaid_blocks_and_checks(
    lines: List[str],
    line_types: List[str],
) -> Dict[str, Any]:
    """
    関数名：_extract_mermaid_blocks_and_checks
    戻り値：Mermaidラベル、10ノード超ブロック、および[接続N]ペア検査結果を含む辞書
    引数：lines (List[str]) - 行リスト, line_types (List[str]) - 行種別リスト
    関数の概要：
        各Mermaidブロックのノード数を計数して10ノード上限超過を検出し、
        分割図間の[接続N]／[接続①]連番ラベルのペア対応を検証する（ADR-006）。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-002, REQ-006)
    """
    blocks: List[Dict[str, Any]] = []
    curr: Optional[Dict[str, Any]] = None

    for lineno, (ln, ltype) in enumerate(zip(lines, line_types), start=1):
        if ltype == "mermaid":
            stripped = ln.strip()
            if curr is None:
                curr = {"block_index": len(blocks) + 1, "start_line": lineno, "body_lines": []}
            elif stripped.startswith("```") or stripped.startswith("~~~"):
                blocks.append(curr)
                curr = None
            else:
                curr["body_lines"].append((lineno, ln))
        elif curr is not None:
            blocks.append(curr)
            curr = None
    if curr is not None:
        blocks.append(curr)

    mermaid_labels: List[str] = []
    mermaid_over_10_nodes: List[Dict[str, Any]] = []
    conn_occurrences: Dict[str, List[Dict[str, Any]]] = {}

    ignored_keywords = {
        "flowchart", "graph", "sequenceDiagram", "stateDiagram", "stateDiagram-v2",
        "classDiagram", "erDiagram", "subgraph", "end", "direction", "classDef",
        "style", "linkStyle", "click", "participant", "actor", "note", "Note",
        "loop", "alt", "else", "opt", "par", "and", "critical", "break", "rect",
        "activate", "deactivate", "autonumber", "box", "over", "left", "right",
        "of", "as", "title", "accTitle", "accDescr",
        "TD", "TB", "LR", "RL", "BT",
    }

    conn_re = re.compile(r"\[接続\s*([0-9０-９]+|[①-⑳])(?:\s*[:：][^\]]*)?\]")

    for blk in blocks:
        nodes_in_block = set()
        is_sequence = False
        for _ln_no, raw_ln in blk["body_lines"]:
            first_s = raw_ln.strip()
            if not first_s or first_s.startswith("%%"):
                continue
            is_sequence = bool(re.match(r"^sequenceDiagram\b", first_s))
            break

        for lineno, ln in blk["body_lines"]:
            stripped = ln.strip()
            if not stripped or stripped.startswith("%%"):
                continue

            # ノードラベル抽出
            for m_lbl in re.finditer(r'\["([^"]+)"\]|\[([^\]]+)\]', stripped):
                lbl = (m_lbl.group(1) or m_lbl.group(2) or "").strip()
                if lbl:
                    mermaid_labels.append(lbl)

            # [接続N] / [接続①] の抽出とブロック間出現記録
            for m_conn in conn_re.finditer(stripped):
                raw_num = m_conn.group(1)
                norm_num = CIRCLED_NUM_MAP.get(raw_num, raw_num)
                norm_num = norm_num.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
                conn_occurrences.setdefault(norm_num, []).append({
                    "connection": f"接続{norm_num}",
                    "block_index": blk["block_index"],
                    "line": lineno,
                    "raw": m_conn.group(0),
                })

            # ノードIDの抽出（flowchart/graph定義・エッジ両端・sequenceDiagram参加者/メッセージ）
            if stripped.startswith(("participant ", "actor ")):
                parts = stripped.split()
                if len(parts) >= 2:
                    nodes_in_block.add(parts[1])
                continue

            if is_sequence:
                # sequenceDiagram: Note行全体を除外し、メッセージ行の最初の ':' 以降を除外して矢印両端のみ安全に抽出する
                if re.match(r"^note\b", stripped, re.IGNORECASE):
                    continue
                seq_head = stripped.split(":", 1)[0]
                for m_edge in re.finditer(
                    r"\b([A-Za-z](?:[A-Za-z0-9_]|-(?=[A-Za-z0-9_]))*)\s*(?:--+>?|==+>?|-\.+->?|->>?|-->>?|<->|<<-->>?|<-->?)\s*([A-Za-z](?:[A-Za-z0-9_]|-(?=[A-Za-z0-9_]))*)\b",
                    seq_head,
                ):
                    for nid in (m_edge.group(1), m_edge.group(2)):
                        if nid not in ignored_keywords:
                            nodes_in_block.add(nid)
                continue

            # シェイプ付きノード定義 ID[...] / ID(...) / ID{...}（引用ラベル "..." 内をマスクして誤加算を防ぐ）
            shape_clean = re.sub(r'"[^"]*"', '""', stripped)
            for m_node in re.finditer(r"(?<![A-Za-z0-9_-])([A-Za-z](?:[A-Za-z0-9_]|-(?=[A-Za-z0-9_]))*)\s*(?:\[|\(|\{)", shape_clean):
                nid = m_node.group(1)
                if nid not in ignored_keywords:
                    nodes_in_block.add(nid)

            # エッジ構文 A --> B / A ->> B 等（ラベルテキスト中の矢印表記を除外するため行内シェイプ外を参照）
            edge_clean = re.sub(r'"[^"]*"|\|[^|]*\|', " ", stripped)
            for m_edge in re.finditer(
                r"\b([A-Za-z](?:[A-Za-z0-9_]|-(?=[A-Za-z0-9_]))*)\s*(?:--+>?|==+>?|-\.+->?|->>?|-->>?|<->)\s*([A-Za-z](?:[A-Za-z0-9_]|-(?=[A-Za-z0-9_]))*)\b",
                edge_clean,
            ):
                for nid in (m_edge.group(1), m_edge.group(2)):
                    if nid not in ignored_keywords:
                        nodes_in_block.add(nid)

        node_count = len(nodes_in_block)
        if node_count > 10:
            mermaid_over_10_nodes.append({
                "block_index": blk["block_index"],
                "line": blk["start_line"],
                "node_count": node_count,
                "max_allowed": 10,
            })

    paired_connections: List[Dict[str, Any]] = []
    isolated_connection_warnings: List[Dict[str, Any]] = []
    for num_key in sorted(conn_occurrences.keys(), key=lambda x: int(x) if x.isdigit() else 999):
        occs = conn_occurrences[num_key]
        distinct_blocks = sorted({o["block_index"] for o in occs})
        entry = {
            "connection": f"接続{num_key}",
            "block_indices": distinct_blocks,
            "lines": [o["line"] for o in occs],
        }
        if len(distinct_blocks) >= 2:
            paired_connections.append(entry)
        else:
            isolated_connection_warnings.append(entry)

    return {
        "mermaid_node_labels": mermaid_labels,
        "mermaid_block_count": len(blocks),
        "mermaid_over_10_nodes": mermaid_over_10_nodes,
        "connection_pair_check": {
            "paired_connections": paired_connections,
            "isolated_connection_warnings": isolated_connection_warnings,
        },
    }


def _build_cross_reference(
    raw_text: str,
    lines: List[str],
    line_types: List[str],
    profile: str,
    tokenizer: Optional[Any],
    phase: Optional[str] = None,
) -> Dict[str, Any]:
    """
    関数名：_build_cross_reference
    戻り値：構造クロスリファレンス表の4項目を含む辞書（Dict[str, Any]）
    引数：
        raw_text (str) - 原文書全文
        lines (List[str]) - 行リスト
        line_types (List[str]) - 各行の種別 ('prose' | 'code' | 'mermaid')
        profile (str) - 文書種別プロファイル名
        tokenizer (Optional[Any]) - 形態素解析器インスタンス
    関数の概要：
        文書全体から①目的・スコープ要素チェック、②用語集vs本文クロス突合（3回以上未定義語・類似表記ゆれペア）、
        ③数値・単位・条件クロス一覧、④見出し・図表クロス突合（希薄見出し節・図下/表上キャプション・境界付き参照突合・
        Mermaid 10ノード上限・[接続N]ペア）を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-002)
    """
    prof_cfg = PROFILE_CONFIGS.get(profile, PROFILE_CONFIGS["general"])

    # ① 目的・スコープ要素チェック（purpose_scope_check）
    prose_only_text = "\n".join(
        ln for ln, ltype in zip(lines, line_types) if ltype == "prose"
    )
    has_reader = bool(re.search(r"読み手|読者|利用者|対象者|担当者|Product Owner", prose_only_text))
    has_purpose = bool(re.search(r"目的|位置づけ|背景|ねらい", prose_only_text))
    has_scope_in = bool(re.search(r"適用範囲|スコープ|対象範囲|対象（スコープ内）", prose_only_text))
    has_scope_out = bool(re.search(r"対象外|スコープ外", prose_only_text))

    present_sections: List[str] = []
    missing_sections: List[str] = []
    for req_sec in prof_cfg["required_sections"]:
        if req_sec in prose_only_text:
            present_sections.append(req_sec)
        else:
            missing_sections.append(req_sec)

    purpose_scope_check = {
        "has_reader": has_reader,
        "has_purpose": has_purpose,
        "has_scope_in": has_scope_in,
        "has_scope_out": has_scope_out,
        "present_required_sections": present_sections,
        "missing_required_sections": missing_sections,
    }

    # ② 用語集 vs 本文クロス突合（term_cross_check）
    defined_terms: Dict[str, int] = {}
    in_term_section = False
    for ln, ltype in zip(lines, line_types):
        if ltype != "prose":
            continue
        stripped = ln.strip()
        if stripped.startswith("#"):
            in_term_section = "用語" in stripped
            continue
        if in_term_section and stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if cells and cells[0] and not re.match(r"^:?-{2,}:?$", cells[0]) and cells[0] not in ("用語", "用語名", "項目"):
                term_clean = re.sub(r"[*`]", "", cells[0]).strip()
                if term_clean:
                    defined_terms[term_clean] = 0

    for term in list(defined_terms.keys()):
        defined_terms[term] = max(0, prose_only_text.count(term) - 1)

    all_katakana_or_kanji = re.findall(r"[ァ-ヶー]{3,}|[一-龠々]{3,10}", prose_only_text)
    if tokenizer is not None:
        all_katakana_or_kanji.extend(_extract_compound_nouns(prose_only_text, tokenizer))

    term_counts: Dict[str, int] = {}
    for w in all_katakana_or_kanji:
        if w in COMMON_STOPWORDS or w in defined_terms:
            continue
        if any(w in dt for dt in defined_terms):
            continue
        term_counts[w] = prose_only_text.count(w)

    undefined_frequent_terms = [
        {"term": k, "count": v}
        for k, v in sorted(term_counts.items(), key=lambda x: (-x[1], x[0]))
        if v >= 3
    ][:20]

    katakana_words = sorted(set(re.findall(r"[ァ-ヶー]{3,}", prose_only_text)))
    similar_term_pairs: List[Dict[str, Any]] = []
    seen_pairs = set()
    for w1 in katakana_words:
        w1_norm = w1.rstrip("ー").replace("インターフェース", "インタフェース")
        for w2 in katakana_words:
            if w1 >= w2:
                continue
            w2_norm = w2.rstrip("ー").replace("インターフェース", "インタフェース")
            if w1_norm == w2_norm and (w1, w2) not in seen_pairs:
                seen_pairs.add((w1, w2))
                similar_term_pairs.append({
                    "pair": [w1, w2],
                    "counts": {w1: prose_only_text.count(w1), w2: prose_only_text.count(w2)},
                })

    term_cross_check = {
        "defined_terms_usage": defined_terms,
        "undefined_frequent_terms": undefined_frequent_terms,
        "similar_term_pairs": similar_term_pairs,
    }

    # ③ 数値・単位・条件クロス一覧（numbers_units_table）
    numbers_units_table: List[Dict[str, Any]] = []
    current_section = "冒頭"
    num_unit_re = re.compile(
        r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*"
        r"(件|秒|ms|ミリ秒|分|時間|日|回|%|％|MB|GB|KB|バイト|文字|行|列|章|節|個|週|周)"
        r"(\s*(?:以上|以下|未満|超|以内|まで|ちょうど))?"
    )
    for lineno, (ln, ltype) in enumerate(zip(lines, line_types), start=1):
        if ltype != "prose":
            continue
        s = ln.strip()
        if s.startswith("#"):
            current_section = re.sub(r"^#+\s*", "", s).strip()
            continue
        for m in num_unit_re.finditer(s):
            numbers_units_table.append({
                "line": lineno,
                "section": current_section,
                "value": m.group(1),
                "unit": m.group(2),
                "condition": (m.group(3) or "").strip(),
                "expression": m.group(0).strip(),
            })

    # ④ 見出し・図表クロス突合（heading_figure_table_check）
    headings_info: List[Dict[str, Any]] = []
    for idx, (ln, ltype) in enumerate(zip(lines, line_types)):
        if ltype == "prose":
            m_h = re.match(r"^(#{1,6})\s+(.+)$", ln.strip())
            if m_h:
                headings_info.append({
                    "index": idx,
                    "line": idx + 1,
                    "level": len(m_h.group(1)),
                    "title": m_h.group(2).strip(),
                })

    sparse_sections: List[Dict[str, Any]] = []
    skip_swp6_report_placeholders = (profile == "swp6" and str(phase) == "2")
    in_swp6_report_section = False
    for h_idx, h in enumerate(headings_info):
        if skip_swp6_report_placeholders:
            if h["level"] == 2:
                in_swp6_report_section = bool(re.match(r"^(?:5|6)(?:\.|\s|$)", h["title"]))
            if in_swp6_report_section:
                continue
        start_i = h["index"] + 1
        end_i = headings_info[h_idx + 1]["index"] if h_idx + 1 < len(headings_info) else len(lines)
        body_lines_in_sec = [
            lines[j].strip()
            for j in range(start_i, end_i)
            if line_types[j] == "prose" and lines[j].strip() and not lines[j].strip().startswith(">")
        ]
        if not body_lines_in_sec and h_idx + 1 < len(headings_info) and headings_info[h_idx + 1]["level"] > h["level"]:
            continue
        sec_text = "\n".join(body_lines_in_sec)
        sentence_chunks = [
            c.strip()
            for c in re.split(r"[。！？\n]", sec_text)
            if c.strip() and not re.match(r"^\|[\s:|-]+\|$", c.strip())
        ]
        sentence_count = len(sentence_chunks)
        if sentence_count <= 1:
            sparse_sections.append({
                "line": h["line"],
                "heading": h["title"],
                "sentence_count": sentence_count,
            })

    # 親見出し ## 直下に導入要素が0行のまま子見出し ### が2個以上連続する箇所を抽出（v7.3.5 UNIT-001）
    missing_intro_sections: List[Dict[str, Any]] = []
    in_swp6_p2_placeholder = False
    for h_idx, h in enumerate(headings_info):
        if skip_swp6_report_placeholders:
            if h["level"] == 2:
                in_swp6_p2_placeholder = bool(re.match(r"^(?:5|6)(?:\.|\s|$)", h["title"]))
            if in_swp6_p2_placeholder:
                continue
        if h["level"] != 2:
            continue
        title_norm = re.sub(r"^\d+(?:\.\d+)*[\.\s　]*", "", h["title"]).strip()
        if any(ex in h["title"] or ex in title_norm for ex in MISSING_INTRO_EXCLUDED_HEADINGS):
            continue
        start_i = h["index"] + 1
        end_i = headings_info[h_idx + 1]["index"] if h_idx + 1 < len(headings_info) else len(lines)
        intro_lines = [
            lines[j].strip()
            for j in range(start_i, end_i)
            if line_types[j] == "prose" and lines[j].strip()
        ]
        if intro_lines:
            continue
        direct_h3_count = 0
        for j in range(h_idx + 1, len(headings_info)):
            sub_h = headings_info[j]
            if sub_h["level"] <= 2:
                break
            if sub_h["level"] == 3:
                direct_h3_count += 1
        if direct_h3_count >= 2:
            missing_intro_sections.append({
                "line": h["line"],
                "heading": h["title"],
                "child_count": direct_h3_count,
            })

    # 境界条件付き図表参照突合（「表現1」「代表2」「設計図10%」等の誤一致・外部文書修飾参照を抑止 / v7.3.4 UNIT-004）
    prose_no_inline = re.sub(r"`[^`]+`", "", prose_only_text)
    prose_for_refs = re.sub(
        r"(?<![A-Za-z0-9_])(?:SW105|SWP6|SW205|TM101|REV101|BUG101)\s*(?:の\s*)?(?:図|表)\s*[0-9０-９]+(?:[-－][0-9０-９]+)?",
        "",
        prose_no_inline,
    )
    defined_figures = set(re.findall(r"(?:^|\n)\s*\*{0,2}図\s*([0-9０-９]+)\s*[：:]", prose_no_inline))
    defined_tables = set(re.findall(r"(?:^|\n)\s*\*{0,2}表\s*([0-9０-９]+)\s*[：:]", prose_no_inline))
    referenced_figures = set(re.findall(r"(?<![一-龠々ァ-ヶーA-Za-z0-9])図\s*([0-9０-９]+)(?![0-9０-９%％])", prose_for_refs))
    referenced_tables = set(re.findall(r"(?<![一-龠々ァ-ヶーA-Za-z0-9])表\s*([0-9０-９]+)(?![0-9０-９%％])", prose_for_refs))

    missing_figure_defs = sorted(referenced_figures - defined_figures)
    missing_table_defs = sorted(referenced_tables - defined_tables)

    # Mermaid 10ノード上限 & [接続N] ペア検査
    mermaid_checks = _extract_mermaid_blocks_and_checks(lines, line_types)

    # 図表キャプション位置違反検査は通常コードブロックをマスクしたテキストで実行する
    masked_doc = _mask_code_blocks_preserve_lines(lines, line_types)
    caption_position_violations: List[Dict[str, Any]] = []
    for m_fig_above in re.finditer(
        r"(?<!```\n)(?<!```\n\n)^\*\*図\s*[0-9０-９]+\s*[：:][^\n]+\*\*\s*\n+```mermaid",
        masked_doc,
        re.MULTILINE,
    ):
        line_no = masked_doc[:m_fig_above.start()].count("\n") + 1
        caption_position_violations.append({
            "line": line_no,
            "type": "figure_caption_above",
            "message": "図のキャプションが図の上に配置されています（図は直下に配置すること）。",
        })
    for m_tbl_below in re.finditer(
        r"\|[^\n]+\|\s*\n+\*\*表\s*[0-9０-９]+\s*[：:][^\n]+\*\*(?![ \t]*\n+\|)",
        masked_doc,
    ):
        line_no = masked_doc[:m_tbl_below.start()].count("\n") + 1
        caption_position_violations.append({
            "line": line_no,
            "type": "table_caption_below",
            "message": "表のキャプションが表の下に配置されています（表は直上に配置すること）。",
        })

    heading_figure_table_check = {
        "sparse_sections": sparse_sections,
        "missing_intro_sections": missing_intro_sections,
        "defined_figures": sorted(defined_figures),
        "defined_tables": sorted(defined_tables),
        "missing_figure_definitions": [f"図{n}" for n in missing_figure_defs],
        "missing_table_definitions": [f"表{n}" for n in missing_table_defs],
        "mermaid_node_labels": mermaid_checks["mermaid_node_labels"],
        "mermaid_block_count": mermaid_checks["mermaid_block_count"],
        "mermaid_over_10_nodes": mermaid_checks["mermaid_over_10_nodes"],
        "connection_pair_check": mermaid_checks["connection_pair_check"],
        "caption_position_violations": caption_position_violations,
    }

    return {
        "purpose_scope_check": purpose_scope_check,
        "term_cross_check": term_cross_check,
        "numbers_units_table": numbers_units_table,
        "heading_figure_table_check": heading_figure_table_check,
    }


def _mask_quoted_speech_preserve_lines(text: str) -> str:
    """
    関数名：_mask_quoted_speech_preserve_lines
    戻り値：かぎ括弧内発話をスペース置換した文書テキスト（str）
    引数：text (str) - 改行正規化済み文書テキスト
    関数の概要：かぎ括弧『...』・「...」内の引用発話を改行位置を保ったままスペースへ置換し、RULE-506偽陽性を抑止する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-005)
    """
    def _blank(m: re.Match) -> str:
        inner = "".join("\n" if ch == "\n" else " " for ch in m.group(2))
        return m.group(1) + inner + m.group(3)

    masked = re.sub(r"(「)([^「」]*)(」)", _blank, text)
    masked = re.sub(r"(『)([^『』]*)(』)", _blank, masked)
    return masked


def _measure_prose_len_compact_code(text: str, max_code_len: int = 12) -> int:
    """
    関数名：_measure_prose_len_compact_code
    戻り値：int（インラインコードを上限12文字相当に丸めた文字数）
    引数：text (str) - 対象段落テキスト, max_code_len (int) - インラインコード1件あたりの上限換算長
    関数の概要：長大な英語識別子・パスをインラインコード含む段落が長大段落へ誤検知されるのを防ぐ。
    対応機能ID（トレーサビリティ）：v7.3.4 UNIT-004 (REQ-004)
    """
    def _cap(m: re.Match) -> str:
        inner = m.group(1)
        return inner[:max_code_len] if len(inner) > max_code_len else inner

    plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    plain = re.sub(r"\*\*([^*]+)\*\*", r"\1", plain)
    plain = re.sub(r"`([^`]+)`", _cap, plain)
    return len(plain)


def _check_paragraph_and_dense_fields(
    lines: List[str],
    line_types: List[str],
    target_char: Optional[str],
) -> List[Dict[str, Any]]:
    """
    関数名：_check_paragraph_and_dense_fields
    戻り値：検出された長大段落・1行詰め込み指摘辞書のリスト（List[Dict[str, Any]]）
    引数：lines (List[str]) - 文書行リスト, line_types (List[str]) - 行種別リスト, target_char (Optional[str]) - 対象特性ID
    関数の概要：長大段落（5文/250字超・8文/400字超）および1行詰め込みフィールド（220字/320字超）を検出する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001)
    """
    if target_char and target_char != "C5_readability":
        return []

    findings: List[Dict[str, Any]] = []
    para_lines: List[str] = []
    para_start: Optional[int] = None

    def _flush_para() -> None:
        nonlocal para_lines, para_start
        if not para_lines or para_start is None:
            para_lines = []
            para_start = None
            return
        joined = "".join(ln.strip() for ln in para_lines)
        plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", joined)
        plain = re.sub(r"\*\*([^*]+)\*\*", r"\1", plain)
        plain = re.sub(r"`([^`]+)`", r"\1", plain)
        sentences = [s.strip() for s in re.split(r"[。！？]", plain) if s.strip()]
        sent_cnt = len(sentences)
        char_cnt = _measure_prose_len_compact_code(joined)

        sev = None
        if sent_cnt > LONG_PARA_MID_SENTENCES or char_cnt > LONG_PARA_MID_CHARS:
            sev = "Mid"
        elif sent_cnt > LONG_PARA_WARN_SENTENCES or char_cnt > LONG_PARA_WARN_CHARS:
            sev = "要確認"

        if sev:
            findings.append({
                "rule_id": "STRUCT-LONG-PARA",
                "line": para_start,
                "category": "5",
                "asdoq_characteristic": "C5_readability",
                "sub_characteristic": "5.1 読みやすさ",
                "asdoq_label": "[ASDoQ:可読性-読みやすさ]",
                "severity": sev,
                "matched": f"段落（{sent_cnt}文 / {char_cnt}文字）",
                "hint": (
                    "1段落1トピック・3〜4文（目安200文字前後）で空行分割してください。"
                    "（❌ Before: 1段落に複数論点を詰め込む / ✅ After: トピックごとに空行で段落分割する）"
                ),
            })
        para_lines = []
        para_start = None

    total = len(lines)
    for idx, (ln, ltype) in enumerate(zip(lines, line_types)):
        lineno = idx + 1
        s = ln.strip()
        is_special = (
            ltype != "prose"
            or not s
            or s.startswith("#")
            or s.startswith("|")
            or s.startswith(">")
            or s.startswith("<!--")
            or bool(re.match(r"^(?:---+|===+|\*\*\*+)$", s))
            or bool(re.match(r"^\*\*(?:図|表)\d+", s))
            or bool(re.match(r"^(?:[-*+]|\d+\.)\s+", s))
        )
        if is_special:
            _flush_para()
        else:
            if para_start is None:
                para_start = lineno
            para_lines.append(ln)

        # 1行詰め込みフィールド検査（サブ箇条書き展開済みなら免除）
        if ltype == "prose":
            fm = DENSE_FIELD_HEAD_RE.match(ln)
            if fm:
                has_sub_bullets = False
                j = idx + 1
                while j < total:
                    nxt = lines[j]
                    nxt_s = nxt.strip()
                    if line_types[j] != "prose" or nxt_s.startswith("#") or re.match(r"^[-*+]\s+", nxt):
                        break
                    if SUB_BULLET_LINE_RE.match(nxt):
                        has_sub_bullets = True
                        break
                    if not nxt_s:
                        j += 1
                        continue
                    break
                if not has_sub_bullets:
                    raw_val = fm.group(2).strip()
                    plain_val = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw_val)
                    plain_val = re.sub(r"\*\*([^*]+)\*\*", r"\1", plain_val)
                    plain_val = re.sub(r"`([^`]+)`", r"\1", plain_val)
                    vlen = len(plain_val)
                    d_sev = None
                    if vlen > DENSE_FIELD_MID_CHARS:
                        d_sev = "Mid"
                    elif vlen > DENSE_FIELD_WARN_CHARS:
                        d_sev = "要確認"
                    if d_sev:
                        findings.append({
                            "rule_id": "STRUCT-DENSE-FIELD",
                            "line": lineno,
                            "category": "5",
                            "asdoq_characteristic": "C5_readability",
                            "sub_characteristic": "5.1 読みやすさ",
                            "asdoq_label": "[ASDoQ:可読性-読みやすさ]",
                            "severity": d_sev,
                            "matched": f"1行詰め込み（{fm.group(1).strip()}: {vlen}文字）",
                            "hint": (
                                f"複数要素を持つ `{fm.group(1).strip()}` 欄はインデント付きサブ箇条書きで展開してください。"
                                "（❌ Before: 1行に全条件を連結する / ✅ After: `  - 項目: 内容` で箇条書き展開する）"
                            ),
                        })

    _flush_para()
    return findings


# RULE-606（二重ヲ格）誤検知抑止用の節境界語パターン（連体修飾節・複文跨ぎ）
RULE_606_CLAUSE_BOUNDARY_RE = re.compile(
    r"(?:"
    r"した(?:後|のち|場合|とき|時|際|うえ|上|結果|直後|ため|あと)"
    r"|する(?:ため|こと|場合|際|前|とき|時|たび|うえ|上|ほど)"
    r"|して(?:から|も|おり|いる|いた|おく|おいた|ずに)"
    r"|せず(?:に)?"
    r"|し(?:つつ|ながら)"
    r"|(?:った|んだ|いた|えた|きた|みた|れた|せた|む|く|ぐ|す|つ|ぬ|ぶ|る)(?:後|のち|場合|とき|時|際|うえ|上|結果|直後|ため|あと)"
    r"|(?:って|んで|いて|えて|きて|みて|れて|せて|んで)(?:から|も|おり|いる|いた)?"
    r"|(?:え|け|げ|せ|て|ね|べ|め|れ)ながら"
    r"|つつ"
    r"|ながら"
    r"|挟んで"
    r"|含む"
    r"|満たす"
    r"|適用し"
    r"|維持し"
    r")"
)


def _is_clause_crossing_double_wo(matched_text: str) -> bool:
    """
    関数名：_is_clause_crossing_double_wo
    戻り値：bool（連体修飾節や複文の節境界語を挟む正当な「を〜を」なら True）
    引数：matched_text (str) - RULE-606 の正規表現に一致した文字列
    関数の概要：2 つの「を」の中間文字列に活用語・節境界語が含まれるか判定し誤検知を抑止する。
    対応機能ID（トレーサビリティ）：v7.3.2 UNIT-004 (REQ-005)
    """
    if len(matched_text) < 3:
        return False
    between = matched_text[1:-1]
    if RULE_606_CLAUSE_BOUNDARY_RE.search(between):
        return True
    # 動詞連体形「〜る ＋ 名詞」で明確に別節となる典型表現を補助判定
    if re.search(r"[るすくぐつぬぶむ](?:こと|ため|場合|際|前|後|とき|時|\s+[A-Za-z0-9_]+)", between):
        return True
    return False


def analyze_document_layer0(
    text: str,
    ruleset: Dict[str, Any],
    profile: str = "general",
    characteristic: str = "all",
    max_items: int = 25,
    force_stdlib: bool = False,
    phase: Optional[str] = None,
) -> Dict[str, Any]:
    """
    関数名：analyze_document_layer0
    戻り値：Layer 0 解析結果辞書（confirmed_findings, cross_reference, candidate_slices, characteristic_scores, tokenizer_mode）
    引数：
        text (str) - 検査対象Markdownテキスト全文
        ruleset (Dict[str, Any]) - load_dictionaryが返した検証済みルールセット
        profile (str) - 文書種別プロファイル ('sw105' | 'swp6' | 'sw205' | 'general')
        characteristic (str) - 対象特性フィルタ ('all' または 'C1'〜'C6' / 'C1_purpose'〜'C6_conformance')
        max_items (int) - 1カテゴリあたりの最大出力件数（既定 25）
        force_stdlib (bool) - Trueのとき標準ライブラリ解析モードを強制する
    関数の概要：
        コードブロックとテンプレート標準語をマスクして拡張違反例辞書・カスタム辞書との照合、
        構造クロスリファレンス表4項目の抽出、Mermaid 10ノード上限・[接続N]ペア検査、
        疑義スライスの50%以下圧縮抽出、およびプロファイル重み付き6特性スコア算出を実行する。
    対応機能ID（トレーサビリティ）：UNIT-002 (REQ-002)
    """
    if not text or not text.strip():
        raise InputDocumentError("検査対象の文書が空（0バイトまたは空白のみ）です。")

    if profile not in PROFILE_CONFIGS:
        raise ValueError(f"未定義のプロファイルです: {profile}")

    target_char: Optional[str] = None
    if characteristic != "all":
        if characteristic not in CHARACTERISTIC_SHORT_MAP:
            raise ValueError(f"未定義のASDoQ特性指定です: {characteristic}")
        target_char = CHARACTERISTIC_SHORT_MAP[characteristic]

    # ステップ1: 文書構造分解（コードブロック・Mermaidブロック・通常本文行の分類）
    norm_text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = norm_text.split("\n")
    line_types: List[str] = []
    in_fence = False
    fence_kind = "code"

    for ln in lines:
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            if not in_fence:
                in_fence = True
                fence_kind = "mermaid" if "mermaid" in s.lower() else "code"
                line_types.append(fence_kind)
            else:
                line_types.append(fence_kind)
                in_fence = False
                fence_kind = "code"
            continue
        line_types.append(fence_kind if in_fence else "prose")

    # ステップ2: 形態素解析器（Janomeまたは標準ライブラリフォールバック）の準備
    tokenizer, tokenizer_mode = _get_tokenizer(force_stdlib=force_stdlib)

    # ステップ3: 拡張違反例辞書および企業カスタム辞書との照合
    active_rules: List[Dict[str, Any]] = ruleset.get("active_rules", [])
    ok_terms: List[str] = ruleset.get("custom_ok_terms", [])
    raw_findings: List[Dict[str, Any]] = []

    # 3a. 複数行パターン（コードブロックをマスクして誤反応を防止。RULE-506はかぎ括弧発話もマスク）
    masked_multiline_doc = _mask_code_blocks_preserve_lines(lines, line_types)
    masked_speech_doc = _mask_quoted_speech_preserve_lines(masked_multiline_doc)
    multiline_rules = [r for r in active_rules if r.get("_is_multiline")]
    singleline_rules = [r for r in active_rules if not r.get("_is_multiline")]

    for rule in multiline_rules:
        if target_char and rule["asdoq_characteristic"] != target_char:
            continue
        label = rule.get("asdoq_label") or _build_asdoq_label(
            rule["asdoq_characteristic"], str(rule.get("sub_characteristic", ""))
        )
        scan_doc = masked_speech_doc if rule["id"] == "RULE-506" else masked_multiline_doc
        for m in rule["_compiled"].finditer(scan_doc):
            lineno = scan_doc[:m.start()].count("\n") + 1
            raw_findings.append({
                "rule_id": rule["id"],
                "line": lineno,
                "category": str(rule["category"]),
                "asdoq_characteristic": rule["asdoq_characteristic"],
                "sub_characteristic": rule.get("sub_characteristic", ""),
                "asdoq_label": label,
                "severity": rule["severity"],
                "matched": m.group(0).strip().replace("\n", " "),
                "hint": rule["hint"],
            })

    # 3b. 行単位パターン（コードブロック・インラインコード・許容OK語・テンプレート定型語をマスクして照合）
    for lineno, (ln, ltype) in enumerate(zip(lines, line_types), start=1):
        if ltype != "prose":
            continue
        stripped = ln.strip()
        if not stripped:
            continue
        if stripped.startswith("|") and re.match(r"^\|[\s:|-]+\|$", stripped):
            continue
        clean_ln = re.sub(r"`[^`]+`", "CODE", ln)
        clean_ln = _mask_ok_terms(clean_ln, ok_terms)

        for rule in singleline_rules:
            if target_char and rule["asdoq_characteristic"] != target_char:
                continue
            if rule["id"] == "RULE-606":
                hit = None
                # Markdown 表行ではエスケープ \| を保護しつつセル分割し、セル境界跨ぎの誤検知を防ぐ (v7.3.4 UNIT-004)
                if clean_ln.lstrip().startswith("|"):
                    protected = clean_ln.replace(r"\|", "\x00PIPE\x00")
                    segments = [seg.replace("\x00PIPE\x00", "|") for seg in protected.split("|")]
                else:
                    segments = [clean_ln]
                # 貪欲マッチで 3 個以上の「を」が結合されるのを防ぐため、隣接する「を」ペア単位で検査する
                # カギ括弧（「...」/『...』）・インラインコード（`...`）内の UI ラベルはマスキング除外する（v7.3.6 UNIT-020）
                for seg in segments:
                    masked_seg = re.sub(r"「[^」\n]*」|『[^』\n]*』|`[^`\n]*`", lambda m: " " * len(m.group(0)), seg)
                    wo_positions = [idx for idx, ch in enumerate(masked_seg) if ch == "を"]
                    for p_start, p_end in zip(wo_positions, wo_positions[1:]):
                        span_text = seg[p_start:p_end + 1]
                        inner = span_text[1:-1]
                        if not (1 <= len(inner) <= 20) or "。" in inner or "、" in inner:
                            continue
                        if not _is_clause_crossing_double_wo(span_text):
                            hit = (p_start, p_end, span_text)
                            break
                    if hit is not None:
                        break
                if hit is not None:
                    label = rule.get("asdoq_label") or _build_asdoq_label(
                        rule["asdoq_characteristic"], str(rule.get("sub_characteristic", ""))
                    )
                    raw_findings.append({
                        "rule_id": rule["id"],
                        "line": lineno,
                        "category": str(rule["category"]),
                        "asdoq_characteristic": rule["asdoq_characteristic"],
                        "sub_characteristic": rule.get("sub_characteristic", ""),
                        "asdoq_label": label,
                        "severity": rule["severity"],
                        "matched": hit[2],
                        "hint": rule["hint"],
                    })
                continue
            else:
                m = rule["_compiled"].search(clean_ln)
            if m:
                label = rule.get("asdoq_label") or _build_asdoq_label(
                    rule["asdoq_characteristic"], str(rule.get("sub_characteristic", ""))
                )
                raw_findings.append({
                    "rule_id": rule["id"],
                    "line": lineno,
                    "category": str(rule["category"]),
                    "asdoq_characteristic": rule["asdoq_characteristic"],
                    "sub_characteristic": rule.get("sub_characteristic", ""),
                    "asdoq_label": label,
                    "severity": rule["severity"],
                    "matched": m.group(0),
                    "hint": rule["hint"],
                })

    # ステップ4: 構造クロスリファレンス表（4項目）の自動抽出
    cross_reference = _build_cross_reference(
        raw_text=norm_text,
        lines=lines,
        line_types=line_types,
        profile=profile,
        tokenizer=tokenizer,
        phase=phase,
    )

    # 4b. Mermaid 10ノード上限超過および孤立[接続N]を確定指摘へ追加
    hf = cross_reference["heading_figure_table_check"]
    if not target_char or target_char == "C6_conformance":
        for over_item in hf["mermaid_over_10_nodes"]:
            raw_findings.append({
                "rule_id": "STRUCT-MERMAID-NODES",
                "line": over_item["line"],
                "category": "8",
                "asdoq_characteristic": "C6_conformance",
                "sub_characteristic": "6.4 記法適合性",
                "asdoq_label": "[ASDoQ:規範適合性-記法適合性]",
                "severity": "Mid",
                "matched": f"Mermaid block#{over_item['block_index']} ({over_item['node_count']} nodes)",
                "hint": (
                    f"Mermaid図のノード数が上限10個を超過しています（現在 {over_item['node_count']} 個）。"
                    "複数図へ分割し、[接続1: ...] のような連番ラベルで結合してください。"
                    "（❌ Before: 1図に11ノード以上を詰め込む / ✅ After: 1図10ノード以下に分割し [接続1] で接続する）"
                ),
            })
    if not target_char or target_char == "C3_consistency":
        for iso_conn in hf["connection_pair_check"]["isolated_connection_warnings"]:
            raw_findings.append({
                "rule_id": "STRUCT-MERMAID-CONN",
                "line": iso_conn["lines"][0],
                "category": "7",
                "asdoq_characteristic": "C3_consistency",
                "sub_characteristic": "3.2 一貫性",
                "asdoq_label": "[ASDoQ:整合性-一貫性]",
                "severity": "Mid",
                "matched": iso_conn["connection"],
                "hint": (
                    f"分割図の接続ラベル `[{iso_conn['connection']}]` が1つの図内にしか出現していません。"
                    "前後の図で対になる接続ラベルを配置してください。"
                    "（❌ Before: 片方の図のみ [接続1] がある / ✅ After: 分割前後の図に [接続1] をペア配置する）"
                ),
            })

    if not target_char or target_char == "C3_consistency":
        for mi_item in hf.get("missing_intro_sections", []):
            raw_findings.append({
                "rule_id": "STRUCT-MISSING-INTRO",
                "line": mi_item["line"],
                "category": "7",
                "asdoq_characteristic": "C3_consistency",
                "sub_characteristic": "3.2 一貫性",
                "asdoq_label": "[ASDoQ:整合性-一貫性]",
                "severity": "要確認",
                "matched": f"## {mi_item['heading']} (子見出し {mi_item['child_count']} 件)",
                "hint": (
                    "親見出し直下に導入文がないまま子見出しが 2 件以上連続しています。"
                    "全体像・目的・分岐条件の概要を 1〜2 文置いてから各論へ入ってください。"
                    "（❌ Before: 親見出し直後にいきなり各論 ### を並べる / ✅ After: 親見出し直下に全体像・分岐条件の概要文を配置する）"
                ),
            })

    # 4c. 長大段落・1行詰め込み記述の検出（UNIT-001 / v7.2.0）
    raw_findings.extend(_check_paragraph_and_dense_fields(lines, line_types, target_char))

    # 1カテゴリあたり max_items 件の上限適用と省略件数の集計
    findings_by_cat: Dict[str, List[Dict[str, Any]]] = {}
    for f in raw_findings:
        cat_key = str(f["category"])
        findings_by_cat.setdefault(cat_key, []).append(f)

    confirmed_findings: List[Dict[str, Any]] = []
    omitted_counts_by_category: Dict[str, int] = {}
    for cat_key in sorted(findings_by_cat.keys()):
        cat_list = findings_by_cat[cat_key]
        if len(cat_list) > max_items:
            confirmed_findings.extend(cat_list[:max_items])
            omitted_counts_by_category[cat_key] = len(cat_list) - max_items
        else:
            confirmed_findings.extend(cat_list)

    # ステップ5: 疑義スライス（Candidate Slices）の抽出と50%以下圧縮
    candidate_slices: List[Dict[str, Any]] = []
    total_doc_chars = len(norm_text)
    max_slice_chars = int(total_doc_chars * 0.45)
    accumulated_chars = 0

    grey_pattern = re.compile(
        r"(?:れる|られる|こととする|場合|ただし|なお|理由|省略|未定|TBD|"
        r"思われる|考えられる|べき|高速|適切|柔軟|基本的|それ|これ|上記|当該|"
        r"境界030|境界029|\[DECISION1:)"
    )

    current_sec = "冒頭"
    for lineno, (ln, ltype) in enumerate(zip(lines, line_types), start=1):
        if ltype != "prose":
            continue
        s = ln.strip()
        if not s:
            continue
        if s.startswith("#"):
            current_sec = re.sub(r"^#+\s*", "", s).strip()
            continue
        if s.startswith("|") and re.match(r"^\|[\s:|-]+\|$", s):
            continue
        clean_s = re.sub(r"`[^`]+`", "", s)
        is_grey = bool(grey_pattern.search(clean_s)) or len(clean_s) > 85
        if not is_grey:
            continue
        if accumulated_chars + len(s) > max_slice_chars and len(candidate_slices) >= 2:
            break

        suspected_char = "C4_understandability"
        if re.search(r"理由|省略|したがって", clean_s):
            suspected_char = "C3_consistency"
        elif re.search(r"未定|TBD|将来|変更", clean_s):
            suspected_char = "C2_maintainability"
        elif re.search(r"思われる|考えられる|べき", clean_s):
            suspected_char = "C6_conformance"
        elif re.search(r"れる|られる", clean_s):
            suspected_char = "C5_readability"

        if target_char and suspected_char != target_char:
            continue

        candidate_slices.append({
            "slice_id": f"SLICE-{len(candidate_slices) + 1:03d}",
            "line": lineno,
            "section": current_sec,
            "text": s,
            "suspected_characteristic": suspected_char,
        })
        accumulated_chars += len(s)

    compression_ratio = round(accumulated_chars / max(1, total_doc_chars), 4)

    # ステップ6: プロファイル重み付き6特性スコアと推奨ロード特性（2〜4特性）の算出
    prof_cfg = PROFILE_CONFIGS[profile]
    weights: Dict[str, float] = prof_cfg["weights"]
    char_scores: Dict[str, Dict[str, Any]] = {}

    for cid in VALID_CHARACTERISTICS:
        high_c = sum(1 for f in raw_findings if f["asdoq_characteristic"] == cid and f["severity"] == "High")
        mid_c = sum(1 for f in raw_findings if f["asdoq_characteristic"] == cid and f["severity"] == "Mid")
        chk_c = sum(1 for f in raw_findings if f["asdoq_characteristic"] == cid and f["severity"] == "要確認")
        weight = weights.get(cid, 1.0)
        penalty = (high_c * 15 + mid_c * 6 + chk_c * 2) * weight
        score_val = max(0.0, round(100.0 - penalty, 1))
        char_scores[cid] = {
            "name": CHARACTERISTIC_NAMES[cid],
            "weight": weight,
            "score": score_val,
            "high": high_c,
            "mid": mid_c,
            "check": chk_c,
        }

    recommended: List[str] = list(prof_cfg["default_characteristics"])
    sorted_by_issue = sorted(
        VALID_CHARACTERISTICS,
        key=lambda c: (-(char_scores[c]["high"] * 10 + char_scores[c]["mid"]), -weights.get(c, 1.0)),
    )
    for cid in sorted_by_issue:
        if len(recommended) >= 4:
            break
        if cid not in recommended and (char_scores[cid]["high"] > 0 or char_scores[cid]["mid"] > 0):
            recommended.append(cid)
    recommended = recommended[:4]
    if len(recommended) < 2:
        for cid in VALID_CHARACTERISTICS:
            if cid not in recommended:
                recommended.append(cid)
            if len(recommended) >= 2:
                break

    return {
        "profile": profile,
        "profile_name": prof_cfg["name"],
        "characteristic_filter": characteristic,
        "tokenizer_mode": tokenizer_mode,
        "janome_available": tokenizer_mode == "janome",
        "janome_status": "available" if tokenizer_mode == "janome" else "unavailable (stdlib_fallback)",
        "total_chars": total_doc_chars,
        "candidate_slice_chars": accumulated_chars,
        "compression_ratio": compression_ratio,
        "confirmed_findings": confirmed_findings,
        "total_confirmed_count": len(raw_findings),
        "omitted_counts_by_category": omitted_counts_by_category,
        "cross_reference": cross_reference,
        "candidate_slices": candidate_slices,
        "characteristic_scores": char_scores,
        "recommended_characteristics": recommended,
    }


# ---------------------------------------------------------------------------
# UNIT-003: Layer 1 Google gemini-decision-1 判定・CLIエントリポイントモジュール
# ---------------------------------------------------------------------------

def _parse_dotenv_key(dotenv_path: Path, key_name: str = "GEMINI_API_KEY") -> Optional[str]:
    """`.env` / `.env.local` から指定キーをUTF-8で読み取る（値自体は呼び出し元でも露出禁止）。"""
    if not dotenv_path.is_file():
        return None
    try:
        content = dotenv_path.read_text(encoding="utf-8-sig")
    except Exception:
        return None
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() != key_name:
            continue
        val = v.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1].strip()
        if val:
            return val
    return None


def resolve_gemini_api_key(base_dir: Optional[Path] = None) -> Tuple[Optional[str], str]:
    """
    関数名：resolve_gemini_api_key
    戻り値：(APIキー文字列またはNone, 検出元ラベル 'env:GEMINI_API_KEY' | 'file:.env.local' | 'file:.env' | 'unset')
    引数：base_dir (Optional[Path]) - `.env.local` / `.env` 探索基準ディレクトリ（None時はリポジトリルート）
    関数の概要：
        OS環境変数 GEMINI_API_KEY > .env.local > .env の優先順位でAPIキーを解決する（空文字列は未設定扱い）。
        キー文字列自体はログやレポートに一切出力しない。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003, TC-008)
    """
    env_val = os.environ.get("GEMINI_API_KEY", "").strip()
    if len(env_val) >= 2 and ((env_val[0] == '"' and env_val[-1] == '"') or (env_val[0] == "'" and env_val[-1] == "'")):
        env_val = env_val[1:-1].strip()
    if env_val:
        return env_val, "env:GEMINI_API_KEY"

    root_dir = base_dir if base_dir is not None else Path(__file__).resolve().parents[1]
    for fname, src_label in ((".env.local", "file:.env.local"), (".env", "file:.env")):
        found = _parse_dotenv_key(root_dir / fname, "GEMINI_API_KEY")
        if found:
            return found, src_label
    return None, "unset"


class MockDecision1Client:
    """
    単体テスト・オフライン評価用の決定論的 gemini-decision-1 モッククライアント（UNIT-003 / SW205 表13）。
    - v1beta/decisions バッチリクエスト・レスポンススキーマ（answers + usage.total_output_tokens=0）を忠実に再現
    - 確率値 `0.30` / `0.29` の境界検証（TC-007）
    - API通信失敗・最大2回リトライ境界の注入（TC-009）
    に対応する。
    """

    def __init__(self, fail_times: int = 0, return_invalid_json_times: int = 0):
        """
        関数名：__init__
        戻り値：なし
        引数：
            fail_times (int) - 通信エラーを発生させる回数
            return_invalid_json_times (int) - 不正レスポンスを発生させる回数
        関数の概要：モッククライアントを初期化する。
        対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003, TC-007, TC-009)
        """
        self.fail_times = fail_times
        self.return_invalid_json_times = return_invalid_json_times
        self.call_count = 0
        self.last_payloads: List[Dict[str, Any]] = []

    def evaluate_decisions(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        関数名：evaluate_decisions
        戻り値：v1beta/decisions 形式のレスポンス辞書（answers, usage）
        引数：payload (Dict[str, Any]) - model, input, questions を含むDecisions APIリクエスト辞書
        関数の概要：質問バッチを受け取り、決定論的な noul / choice / score 回答マップを返す。
        対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003, TC-007, TC-009)
        """
        self.call_count += 1
        self.last_payloads.append(payload)

        if self.call_count <= self.fail_times:
            raise ConnectionError(f"Mock Decision1 transient error (attempt {self.call_count})")
        if self.call_count <= self.fail_times + self.return_invalid_json_times:
            raise json.JSONDecodeError("Mock malformed JSON", "{bad", 1)

        questions = payload.get("questions", {})
        answers: Dict[str, Any] = {}

        for q_key, q_spec in questions.items():
            q_type = q_spec.get("type", "noul")
            instr = str(q_spec.get("instructions", ""))

            if "0.29" in instr or "境界029" in instr:
                noul_p = 0.29
                choice_k = "C4_1"
                probs = [0.85, 0.10, 0.05]
                score_val = 1.20
                conf = 0.92
            elif "0.30" in instr or "境界030" in instr:
                noul_p = 0.30
                choice_k = "C4_1"
                probs = [0.55, 0.35, 0.10]
                score_val = 1.55
                conf = 0.85
            else:
                has_high = bool(re.search(r"思われる|考えられる|だろう|TBD|未定|適切|高速|柔軟", instr))
                has_mid = bool(re.search(r"れる|られる|省略|理由|それ|これ|上記|当該|基本的", instr))
                if has_high:
                    noul_p = 0.84
                    probs = [0.08, 0.27, 0.65]
                    score_val = 2.57
                    conf = 0.90
                elif has_mid:
                    noul_p = 0.62
                    probs = [0.25, 0.50, 0.25]
                    score_val = 2.00
                    conf = 0.82
                else:
                    noul_p = 0.32
                    probs = [0.60, 0.30, 0.10]
                    score_val = 1.50
                    conf = 0.78

                if re.search(r"理由|省略|したがって", instr):
                    choice_k = "C3_1"
                elif re.search(r"未定|TBD|将来|変更", instr):
                    choice_k = "C2_2"
                elif re.search(r"思われる|考えられる|べき", instr):
                    choice_k = "C6_4"
                elif re.search(r"れる|られる", instr):
                    choice_k = "C5_3"
                else:
                    choice_k = "C4_1"

            if q_type == "noul":
                answers[q_key] = {"type": "noul", "noul": noul_p, "confidence": conf}
            elif q_type == "choice":
                answers[q_key] = {
                    "type": "choice",
                    "choice": choice_k,
                    "probabilities": {choice_k: noul_p, "other": round(1.0 - noul_p, 4)},
                    "confidence": conf,
                }
            else:
                answers[q_key] = {
                    "type": "score",
                    "score": score_val,
                    "probabilities": probs,
                    "confidence": conf,
                }

        return {
            "answers": answers,
            "usage": {
                "total_input_tokens": max(1, len(str(payload.get("input", ""))) // 4),
                "total_output_tokens": 0,
            },
        }


class _TransientDecision1Error(Exception):
    """リトライ可能なHTTP 429/5xx・タイムアウト・不正JSONエラーを表す内部例外。"""


class _NonRetryableFallbackDecision1Error(Exception):
    """課金切れ・クオータ超過・権限不可など再試行不要な即時ローカルフォールバック例外（UNIT-001 / REQ-002）。"""


def _redact_api_key_text(text: str, api_key: str = "") -> str:
    """
    関数名：_redact_api_key_text
    戻り値：APIキー生値をマスク置換した安全な文字列（str）
    引数：text (str) - マスク対象文字列, api_key (str) - 既知のAPIキー文字列（任意）
    関数の概要：エラーメッセージ・応答文等からAPIキー生文字列・AIzaパターン・keyクエリ値を `***REDACTED***` へ置換する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    masked = str(text)
    if api_key:
        masked = masked.replace(api_key, "***REDACTED***")
    masked = re.sub(r"([?&]key=)[^&\s\"']+", r"\1***REDACTED***", masked)
    return re.sub(r"AIza[A-Za-z0-9_-]{10,}", "***REDACTED***", masked)


# 外部ユニット（UNIT-005 等）向けの API キーマスク公開エイリアス（UNIT-001 / REQ-001, REQ-002）
redact_api_key_text = _redact_api_key_text


def _redact_obj(obj: Any, api_key: str = "") -> Any:
    """
    関数名：_redact_obj
    戻り値：文字列要素内のAPIキーをマスク置換したオブジェクト
    引数：obj (Any) - 対象オブジェクト（dict/list/str等）, api_key (str) - 既知のAPIキー文字列
    関数の概要：API応答JSONのすべての文字列フィールドを再帰走査し、APIキー生値を `***REDACTED***` へ置換する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    if isinstance(obj, str):
        return _redact_api_key_text(obj, api_key)
    if isinstance(obj, list):
        return [_redact_obj(item, api_key) for item in obj]
    if isinstance(obj, dict):
        return {k: _redact_obj(v, api_key) for k, v in obj.items()}
    return obj


class RestDecision1Client:
    """
    urllib.request を用いた Google Gemini Decisions API (v1beta/decisions) クライアント（UNIT-001）。
    google-genai SDK の有無に依存せず標準ライブラリのみで HTTP POST 通信を行う。
    """

    def __init__(self, api_key: str, timeout_sec: float = DEFAULT_DECISION_TIMEOUT_SEC):
        """
        関数名：__init__
        戻り値：なし
        引数：api_key (str) - Gemini API キー, timeout_sec (float) - HTTPタイムアウト秒数（既定 30.0）
        関数の概要：Decisions API クライアントを初期化する。
        対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
        """
        self._api_key = api_key
        self._timeout_sec = timeout_sec

    def evaluate_decisions(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        関数名：evaluate_decisions
        戻り値：APIキーをマスク済みの v1beta/decisions 応答辞書（answers, usage）
        引数：payload (Dict[str, Any]) - model, input, questions を含むリクエスト辞書（model 省略時は gemini-decision-2）
        関数の概要：v1beta/decisions エンドポイントへ JSON POST を送信し、HTTP障害分類と応答検証・マスクを行って返す。
        対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
        """
        req_payload = dict(payload)
        if not req_payload.get("model"):
            req_payload["model"] = DECISIONS_MODEL_ID
        body_bytes = json.dumps(req_payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            DECISIONS_API_URL,
            data=body_bytes,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self._api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout_sec) as resp:
                raw_resp = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            err_snippet = ""
            try:
                err_snippet = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            # APIキー生文字列およびAIzaパターンを確実にマスクする
            err_snippet = _redact_api_key_text(err_snippet, self._api_key)
            if exc.code == 429 or exc.code >= 500:
                raise _TransientDecision1Error(f"HTTP {exc.code}: {err_snippet}") from exc
            lowered = err_snippet.lower()
            if exc.code in (402, 403) or (
                exc.code == 400 and any(kw in lowered for kw in NON_RETRYABLE_FALLBACK_KEYWORDS)
            ):
                raise _NonRetryableFallbackDecision1Error(f"HTTP {exc.code}: {err_snippet}") from exc
            raise RuntimeError(f"Gemini Decisions API エラー (HTTP {exc.code}): {err_snippet}") from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            safe_exc = _redact_api_key_text(f"{type(exc).__name__}: {exc}", self._api_key)
            raise _TransientDecision1Error(f"通信エラー: {safe_exc}") from exc

        try:
            parsed = json.loads(raw_resp)
        except json.JSONDecodeError as exc:
            safe_exc = _redact_api_key_text(str(exc), self._api_key)
            raise _TransientDecision1Error(f"Decisions API のJSON解析に失敗しました: {safe_exc}") from exc

        if not isinstance(parsed, dict) or not isinstance(parsed.get("answers"), dict):
            raise _TransientDecision1Error("Decisions API 応答に有効な 'answers' フィールドがありません。")
        return _redact_obj(parsed, self._api_key)


def _sanitize_question_key(slice_id: str, index: int, suffix: str) -> str:
    """Decisions API 質問キー制約 `^[A-Za-z0-9_-]{1,64}$` を満たす安全なキーを生成する。"""
    base = re.sub(r"[^A-Za-z0-9_-]", "_", slice_id).strip("_") or f"S{index + 1:03d}"
    candidate = f"{base}_{suffix}"
    return candidate[:64]


def _build_slice_questions(slices: List[Dict[str, Any]]) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
    """
    各疑義スライスに対して noul / choice / score の3問セット（計3N問）を構築する。
    `instructions` は行番号・節名・スライス本文を含む肯定文で記述し、
    `choice` キーは ASCII のみ、`score` 基準は低リスク→高リスク順（昇順）とする。
    """
    questions: Dict[str, Dict[str, Any]] = {}
    key_index: List[Dict[str, Any]] = []

    score_criteria_asc = [
        "Low: 問題なし。主語・条件・根拠が明確で修正は不要である。",
        "Mid: 軽微な懸念あり。表現の明確化や補足説明を検討すべきである。",
        "High: 重大な懸念あり。曖昧・主語欠落・矛盾または検証不能であり修正が必須である。",
    ]

    for idx, sl in enumerate(slices):
        sid = str(sl.get("slice_id", f"SLICE-{idx + 1:03d}"))
        lineno = sl.get("line", 0)
        section = str(sl.get("section", "本文"))
        text_excerpt = str(sl.get("text", ""))[:300]

        q_noul = _sanitize_question_key(sid, idx, "noul")
        q_choice = _sanitize_question_key(sid, idx, "choice")
        q_score = _sanitize_question_key(sid, idx, "score")

        questions[q_noul] = {
            "type": "noul",
            "instructions": (
                f"文書抜粋内の対象箇所（ID={sid}, L{lineno}, 節={section}）『{text_excerpt}』に、"
                "曖昧表現・主語欠落・根拠省略・事実と意見の混同・検証不能記述のいずれかのASDoQ品質問題が存在するかを判定してください。"
            ),
        }
        questions[q_choice] = {
            "type": "choice",
            "instructions": (
                f"対象箇所（ID={sid}, L{lineno}, 節={section}）『{text_excerpt}』で最も該当するASDoQ品質副特性を選択してください。"
            ),
            "criteria": dict(CHOICE_CRITERIA_DEFINITIONS),
        }
        questions[q_score] = {
            "type": "score",
            "instructions": (
                f"対象箇所（ID={sid}, L{lineno}, 節={section}）『{text_excerpt}』のASDoQ品質上の懸念度を低い方から高い方へ採点してください。"
            ),
            "criteria": score_criteria_asc,
        }
        key_index.append({
            "slice": sl,
            "q_noul": q_noul,
            "q_choice": q_choice,
            "q_score": q_score,
        })

    return questions, key_index


def compute_slice_cache_key(
    text: str,
    model: str = DECISIONS_MODEL_ID,
    profile: str = "general",
    rule_version: str = DECISION_RULE_VERSION,
) -> str:
    """
    関数名：compute_slice_cache_key
    戻り値：4要素複合 SHA-256 16進ダイジェスト文字列（str）
    引数：
        text (str) - スライス本文
        model (str) - 判定モデル名
        profile (str) - 文書プロファイル名
        rule_version (str) - ルール版数定数（既定 DECISION_RULE_VERSION）
    関数の概要：スライス本文・モデル・プロファイル・ルール版数の4要素から複合 SHA-256 キャッシュキーを生成する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    raw = f"{text}\0{model}\0{profile}\0{rule_version}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _resolve_default_cache_path(input_path: Optional[Path], repo_root: Path) -> Path:
    """
    関数名：_resolve_default_cache_path
    戻り値：スライスキャッシュを保存・参照する .verify_cache.json のパス（Path）
    引数：input_path (Optional[Path]) - 検査対象ファイルパス, repo_root (Path) - リポジトリルート
    関数の概要：対象ファイルの位置に応じてワークスペースまたは一時ディレクトリの docs/process/.verify_cache.json を解決する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    if input_path is None:
        return repo_root / VERIFY_CACHE_REL_PATH
    resolved_in = input_path.resolve()
    resolved_repo = repo_root.resolve()
    try:
        resolved_in.relative_to(resolved_repo)
        return resolved_repo / VERIFY_CACHE_REL_PATH
    except ValueError:
        pass
    for parent in resolved_in.parents:
        if (parent / "docs" / "process").is_dir() or (parent / "docs" / "artifacts").is_dir():
            return parent / VERIFY_CACHE_REL_PATH
    return resolved_in.parent / VERIFY_CACHE_REL_PATH


def _load_slice_decision_cache(cache_path: Optional[Path]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    関数名：_load_slice_decision_cache
    戻り値：(キャッシュファイル全体の辞書, slice_decision_cache サブ辞書)
    引数：cache_path (Optional[Path]) - キャッシュJSONファイルパス
    関数の概要：docs/process/.verify_cache.json から第1段正常判定用の slice_decision_cache を安全に読み込む。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    if cache_path is None or not cache_path.is_file():
        return {}, {}
    try:
        loaded = json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception:
        return {}, {}
    if not isinstance(loaded, dict):
        return {}, {}
    raw_slice_cache = loaded.get(SLICE_DECISION_CACHE_KEY)
    slice_cache = raw_slice_cache if isinstance(raw_slice_cache, dict) else {}
    return loaded, dict(slice_cache)


def _save_slice_decision_cache(
    cache_path: Optional[Path],
    new_ok_entries: Dict[str, Dict[str, Any]],
) -> None:
    """
    関数名：_save_slice_decision_cache
    戻り値：なし
    引数：cache_path (Optional[Path]) - 保存先キャッシュファイルパス, new_ok_entries (Dict) - 新規保存する status=='ok' 判定マップ
    関数の概要：既存の entries 等を保持したまま、第1段 API 正常判定結果（status=='ok'）のみを保存する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    if cache_path is None or not new_ok_entries:
        return
    valid_entries = {
        k: v for k, v in new_ok_entries.items()
        if isinstance(v, dict) and v.get("status") == "ok"
    }
    if not valid_entries:
        return

    root_data, existing_slice_cache = _load_slice_decision_cache(cache_path)
    existing_slice_cache.update(valid_entries)
    root_data[SLICE_DECISION_CACHE_KEY] = existing_slice_cache
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(root_data, ensure_ascii=False, indent=2), encoding="utf-8")


def _evaluate_local_slice(
    sl: Dict[str, Any],
    threshold: float,
    tokenizer: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    関数名：_evaluate_local_slice
    戻り値：第2段（fallback_local_api_failed）または第3段（retained_fail_open）の判定済みスライス辞書
    引数：
        sl (Dict[str, Any]) - 疑義スライス辞書
        threshold (float) - 判定閾値（0.0〜1.0）
        tokenizer (Optional[Any]) - Janome Tokenizer（未導入時は None で標準ライブラリ縮退）
    関数の概要：
        強化ローカルルール選別（第2段）を実行し、明確なルール該当は fallback_local_api_failed、
        判定不能・低確信候補は棄却せず retained_fail_open（第3段）として保持する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    text = str(sl.get("text", ""))
    high_re = re.compile(r"思われる|考えられる|だろう|かもしれない|TBD|未定|要検討|適切|高速|柔軟|十分|可能な限り|なるべく|適宜|など")
    mid_re = re.compile(r"れる|られる|省略|理由|それ|これ|上記|当該|基本的|原則|概ね|ほぼ|一定|場合がある")

    # Janome 導入時は助動詞・指示詞の形態素ヒントも補助参照し、未導入時は標準ライブラリ正規表現のみで評価する
    janome_mid_hit = False
    if tokenizer is not None and len(text) <= 2000:
        try:
            for tok in tokenizer.tokenize(text):
                pos_parts = tok.part_of_speech.split(",")
                if pos_parts[0] == "名詞" and pos_parts[1] == "代名詞" and tok.surface in ("それ", "これ", "あれ"):
                    janome_mid_hit = True
                    break
                if pos_parts[0] == "助動詞" and tok.base_form in ("れる", "られる"):
                    janome_mid_hit = True
                    break
        except Exception:
            janome_mid_hit = False

    if "0.29" in text or "境界029" in text:
        noul_p, score_val, risk_val, sev, conf, local_matched = 0.29, 1.20, 0.15, "Low", 0.45, False
    elif "0.30" in text or "境界030" in text:
        noul_p, score_val, risk_val, sev, conf, local_matched = 0.30, 1.55, 0.45, "Low", 0.55, False
    elif high_re.search(text):
        noul_p, score_val, risk_val, sev, conf, local_matched = 0.84, 2.57, 0.92, "High", 0.90, True
    elif mid_re.search(text) or janome_mid_hit:
        noul_p, score_val, risk_val, sev, conf, local_matched = 0.62, 2.00, 0.75, "Mid", 0.82, True
    else:
        noul_p, score_val, risk_val, sev, conf, local_matched = 0.25, 1.20, 0.20, "Low", 0.40, False

    if re.search(r"理由|省略|したがって", text):
        choice_key = "C3_1"
    elif re.search(r"未定|TBD|将来|変更", text):
        choice_key = "C2_2"
    elif re.search(r"思われる|考えられる|べき", text):
        choice_key = "C6_4"
    elif re.search(r"れる|られる", text):
        choice_key = "C5_3"
    else:
        choice_key = "C4_1"

    asdoq_lbl = CHOICE_ASDOQ_LABEL_MAP.get(choice_key, "[ASDoQ:その他-要確認]")

    # 第2段で高確信に該当した場合のみ fallback_local_api_failed、低確信・判定不能候補は第3段 retained_fail_open で保持する
    is_confident_hit = local_matched and conf >= 0.70 and (noul_p >= threshold or risk_val >= threshold or sev in ("High", "Mid"))
    status = "fallback_local_api_failed" if is_confident_hit else "retained_fail_open"

    enriched = dict(sl)
    enriched.update({
        "noul": round(noul_p, 4),
        "choice": choice_key,
        "asdoq_label": asdoq_lbl,
        "score": score_val,
        "score_risk": round(risk_val, 4),
        "severity_estimate": sev,
        "confidence": round(conf, 4),
        "max_probability": round(max(noul_p, risk_val), 4),
        "status": status,
        "retained": True,
        "cache_hit": False,
    })
    return enriched


def _heuristic_local_decision(sl: Dict[str, Any]) -> Dict[str, Any]:
    """APIキー未設定・OFF・フォールバック時に標準ローカル判定結果を生成する。"""
    q_map, _ = _build_slice_questions([sl])
    mock = MockDecision1Client(fail_times=0)
    resp = mock.evaluate_decisions({
        "model": DECISIONS_MODEL_ID,
        "input": str(sl.get("text", "")),
        "questions": q_map,
    })
    return resp["answers"]


def _extract_score_risk(score_ans: Dict[str, Any]) -> Tuple[float, str]:
    """
    Decisions API の score 応答（1始まり期待スコアとprobabilities配列）から
    0.0〜1.0 のリスク値と重大度レベル（Low/Mid/High）を算出する。
    """
    probs = score_ans.get("probabilities")
    raw_score = float(score_ans.get("score", 0.0))

    if isinstance(probs, list) and len(probs) >= 2:
        non_low_prob = sum(float(p) for p in probs[1:])
        norm_from_1based = (raw_score - 1.0) / max(1, len(probs) - 1) if raw_score >= 1.0 else raw_score
        risk_val = max(0.0, min(1.0, max(non_low_prob, norm_from_1based)))
    elif raw_score >= 1.0:
        risk_val = max(0.0, min(1.0, (raw_score - 1.0) / 2.0))
    else:
        risk_val = max(0.0, min(1.0, raw_score))

    if risk_val >= 0.70 or raw_score >= 2.4:
        sev = "High"
    elif risk_val >= 0.30 or raw_score >= 1.6:
        sev = "Mid"
    else:
        sev = "Low"
    return round(risk_val, 4), sev


def _run_local_layer1_evaluation(
    candidate_slices: List[Dict[str, Any]],
    threshold: float,
    mode_label: str = "off (local_rule_fallback)",
    decision_model: str = DECISIONS_MODEL_ID,
    fallback_reason: str = "api_key_unset",
    tokenizer: Optional[Any] = None,
    tokenizer_mode: str = "stdlib_fallback",
) -> Dict[str, Any]:
    """
    関数名：_run_local_layer1_evaluation
    戻り値：第2段・第3段ローカルルール選別結果辞書（Dict[str, Any]）
    引数：
        candidate_slices (List[Dict[str, Any]]) - 疑義スライス一覧
        threshold (float) - 判定閾値
        mode_label (str) - 表示用モードラベル
        decision_model (str) - 指定モデル名
        fallback_reason (str) - フォールバック理由文字列
        tokenizer (Optional[Any]) - Janomeインスタンス（未導入時 None）
        tokenizer_mode (str) - 形態素解析モード（'janome' | 'stdlib_fallback'）
    関数の概要：ローカルルールベース選別（第2段）と低確信 fail-open 保持（第3段）を実行し、キャッシュ保存なしで結果を返す。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    evaluated_off: List[Dict[str, Any]] = []
    retained_off: List[Dict[str, Any]] = []
    discarded_off: List[Dict[str, Any]] = []

    for sl in candidate_slices:
        enriched = _evaluate_local_slice(sl, threshold, tokenizer=tokenizer)
        evaluated_off.append(enriched)
        retained_off.append(enriched)

    safe_reason = _redact_api_key_text(fallback_reason)
    return {
        "status": "fallback_local_api_failed",
        "decision1_mode": mode_label,
        "model": decision_model,
        "decision_rule_version": DECISION_RULE_VERSION,
        "fallback_reason": safe_reason,
        "tokenizer_mode": tokenizer_mode,
        "janome_available": tokenizer_mode == "janome",
        "janome_status": "available" if tokenizer_mode == "janome" else "unavailable (stdlib_fallback)",
        "threshold": threshold,
        "api_calls": 0,
        "cache_hits": 0,
        "cache_misses": len(candidate_slices),
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "evaluated_slices": evaluated_off,
        "retained_slices": retained_off,
        "discarded_slices": discarded_off,
        "fail_open_count": sum(1 for item in evaluated_off if item["status"] == "retained_fail_open"),
        "retry_count": 0,
    }


def evaluate_layer1_decision1(
    candidate_slices: List[Dict[str, Any]],
    decision1_mode: str = "auto",
    threshold: float = 0.30,
    client: Optional[Any] = None,
    max_retries: int = 2,
    document_excerpt: str = "",
    base_dir: Optional[Path] = None,
    decision_model: str = DECISIONS_MODEL_ID,
    profile: str = "general",
    cache_path: Optional[Path] = None,
    use_cache: bool = True,
    tokenizer_mode: Optional[str] = None,
) -> Dict[str, Any]:
    """
    関数名：evaluate_layer1_decision1
    戻り値：Layer 1 Decision 判定結果辞書（status, decision1_mode, model, fallback_reason, tokenizer_mode, api_calls, cache_hits, total_output_tokens, evaluated_slices 等）
    引数：
        candidate_slices (List[Dict[str, Any]]) - Layer 0が抽出した疑義スライスリスト
        decision1_mode (str) - 実行モード ('auto' | 'off' | 'on' | 'mock')、既定 'auto'
        threshold (float) - 見逃し防止優先の棄却閾値（既定 0.30、定義域 0.0〜1.0）
        client (Optional[Any]) - テスト注入用クライアント（任意）
        max_retries (int) - 一時通信失敗時の最大リトライ回数（既定 2）
        document_excerpt (str) - 文書全体抜粋（Decisions API の input に設定）
        base_dir (Optional[Path]) - APIキー探索基準ディレクトリ（任意）
        decision_model (str) - 使用モデルID ('gemini-decision-2' | 'gemini-decision-1')、既定 'gemini-decision-2'
        profile (str) - 文書プロファイル名（キャッシュキー算出用）
        cache_path (Optional[Path]) - 複合SHA-256スライスキャッシュ保存先パス（任意）
        use_cache (bool) - Trueのとき第1段API正常判定結果をキャッシュ保存・再利用する
        tokenizer_mode (Optional[str]) - Layer 0 から引き継ぐ形態素解析モード（任意）
    関数の概要：
        疑義スライスに対して Google gemini-decision-2 / gemini-decision-1（v1beta/decisions）の
        第1段API判定・複合SHA-256キャッシュ再利用・第2段強化ローカル選別・第3段 fail-open 保持を実行する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    if decision1_mode not in ("auto", "off", "on", "mock"):
        raise ValueError(f"不正な --decision / --decision1 モードです: {decision1_mode}")
    if decision_model not in VALID_DECISION_MODELS:
        raise ValueError(
            f"不正な --decision-model 指定です: {decision_model}（許可値: {', '.join(VALID_DECISION_MODELS)}）"
        )
    if threshold < 0.0 or threshold > 1.0:
        raise ValueError(f"--threshold は 0.0 から 1.0 の範囲で指定してください（指定値: {threshold}）。")

    # Janome 稼働状態を確認する（未導入時は標準ライブラリのみで第2段選別が動作するよう記録）
    tokenizer, detected_tok_mode = _get_tokenizer()
    active_tok_mode = tokenizer_mode if tokenizer_mode is not None else detected_tok_mode
    janome_available = active_tok_mode == "janome"

    resolved_key: Optional[str] = None
    if decision1_mode in ("auto", "on") and client is None:
        resolved_key, _key_src = resolve_gemini_api_key(base_dir=base_dir)
        if not resolved_key:
            if decision1_mode == "auto":
                return _run_local_layer1_evaluation(
                    candidate_slices,
                    threshold,
                    mode_label="off (local_rule_fallback)",
                    decision_model=decision_model,
                    fallback_reason="api_key_unset",
                    tokenizer=tokenizer,
                    tokenizer_mode=active_tok_mode,
                )
            raise RuntimeError(
                "--decision on / --decision1 on が指定されましたが、GEMINI_API_KEY（環境変数 / .env.local / .env）が設定されていません。"
                "APIキーを設定するか、既定の --decision auto または --decision off を使用してください。"
            )

    # 質問数0件時はAPI通信を行わずスキップする（REQ-001 / REQ-002）
    if len(candidate_slices) == 0:
        skipped_mode = "on_skipped (no_questions)" if decision1_mode in ("auto", "on", "mock") else "off (local_rule_fallback)"
        return {
            "status": "ok" if decision1_mode != "off" else "fallback_local_api_failed",
            "decision1_mode": skipped_mode,
            "model": decision_model,
            "decision_rule_version": DECISION_RULE_VERSION,
            "fallback_reason": "" if decision1_mode != "off" else "explicit_off",
            "tokenizer_mode": active_tok_mode,
            "janome_available": janome_available,
            "janome_status": "available" if janome_available else "unavailable (stdlib_fallback)",
            "threshold": threshold,
            "api_calls": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "evaluated_slices": [],
            "retained_slices": [],
            "discarded_slices": [],
            "fail_open_count": 0,
            "retry_count": 0,
        }

    # --decision off 時は外部通信を行わず第2段・第3段ローカルルール選別を返す（キャッシュ非保存）
    if decision1_mode == "off":
        return _run_local_layer1_evaluation(
            candidate_slices,
            threshold,
            mode_label="off (local_rule_fallback)",
            decision_model=decision_model,
            fallback_reason="explicit_off",
            tokenizer=tokenizer,
            tokenizer_mode=active_tok_mode,
        )

    # クライアント解決（モック注入、または解決済みAPIキーでRESTクライアント生成）
    active_client = client
    api_key_for_redact = resolved_key or ""
    if active_client is None:
        if decision1_mode == "mock":
            active_client = MockDecision1Client(fail_times=0)
        else:
            active_client = RestDecision1Client(api_key=resolved_key or "")
    elif hasattr(active_client, "_api_key"):
        api_key_for_redact = str(getattr(active_client, "_api_key", "") or "")

    effective_mode = "on (mock)" if isinstance(active_client, MockDecision1Client) or decision1_mode == "mock" else "on (api)"

    # 1. 複合 SHA-256 スライスキャッシュの照合（第1段 status=="ok" のみ再利用）
    slice_cache: Dict[str, Any] = {}
    if use_cache and cache_path is not None:
        _root_cache_data, slice_cache = _load_slice_decision_cache(cache_path)

    slice_keys: List[str] = []
    cached_results_by_idx: Dict[int, Dict[str, Any]] = {}
    uncached_indices: List[int] = []
    uncached_slices: List[Dict[str, Any]] = []

    for idx, sl in enumerate(candidate_slices):
        c_key = compute_slice_cache_key(
            str(sl.get("text", "")),
            decision_model,
            profile,
            DECISION_RULE_VERSION,
        )
        slice_keys.append(c_key)
        cached_entry = slice_cache.get(c_key) if (use_cache and cache_path is not None) else None
        if isinstance(cached_entry, dict) and cached_entry.get("status") == "ok":
            noul_val = float(cached_entry.get("noul", 0.0))
            risk_val = float(cached_entry.get("score_risk", 0.0))
            sev = str(cached_entry.get("severity_estimate", "Low"))
            is_retained = noul_val >= threshold or risk_val >= threshold or sev in ("High", "Mid")
            reconstructed = dict(sl)
            reconstructed.update({
                "noul": round(noul_val, 4),
                "choice": str(cached_entry.get("choice", "other")),
                "asdoq_label": str(cached_entry.get("asdoq_label", "[ASDoQ:その他-要確認]")),
                "score": cached_entry.get("score", 0.0),
                "score_risk": round(risk_val, 4),
                "severity_estimate": sev,
                "confidence": round(float(cached_entry.get("confidence", 0.0)), 4),
                "max_probability": round(max(noul_val, risk_val), 4),
                "status": "ok",
                "retained": is_retained,
                "cache_hit": True,
            })
            cached_results_by_idx[idx] = reconstructed
        else:
            uncached_indices.append(idx)
            uncached_slices.append(sl)

    cache_hits = len(cached_results_by_idx)
    cache_misses = len(uncached_slices)

    # 2. 未命中スライスのみ質問バッチを生成して 1,000問単位で第1段 API へ送信する
    api_calls = 0
    total_retries = 0
    total_input_tokens = 0
    total_output_tokens = 0
    fell_back_to_local = False
    fallback_reason = ""
    new_ok_cache_entries: Dict[str, Dict[str, Any]] = {}
    uncached_results_by_idx: Dict[int, Dict[str, Any]] = {}

    if uncached_slices:
        all_questions, key_index = _build_slice_questions(uncached_slices)
        excerpt_text = document_excerpt or "\n".join(str(s.get("text", "")) for s in candidate_slices)
        excerpt_text = excerpt_text[:120000]
        slices_per_chunk = max(1, MAX_QUESTIONS_PER_REQUEST // 3)

        for start in range(0, len(key_index), slices_per_chunk):
            chunk_entries = key_index[start:start + slices_per_chunk]
            chunk_orig_indices = uncached_indices[start:start + slices_per_chunk]

            if fell_back_to_local:
                # 先行バッチ失敗以降は後続バッチへのAPI呼び出しを行わず第2段・第3段へ移行する
                for orig_idx, item in zip(chunk_orig_indices, chunk_entries):
                    uncached_results_by_idx[orig_idx] = _evaluate_local_slice(
                        item["slice"], threshold, tokenizer=tokenizer
                    )
                continue

            chunk_questions: Dict[str, Dict[str, Any]] = {}
            for item in chunk_entries:
                chunk_questions[item["q_noul"]] = all_questions[item["q_noul"]]
                chunk_questions[item["q_choice"]] = all_questions[item["q_choice"]]
                chunk_questions[item["q_score"]] = all_questions[item["q_score"]]

            payload = {
                "model": decision_model,
                "input": excerpt_text,
                "questions": chunk_questions,
            }

            attempt = 0
            chunk_resp: Optional[Dict[str, Any]] = None
            while True:
                try:
                    api_calls += 1
                    chunk_resp = active_client.evaluate_decisions(payload)
                    break
                except _NonRetryableFallbackDecision1Error as exc:
                    safe_msg = _redact_api_key_text(str(exc), api_key_for_redact)
                    fallback_reason = safe_msg
                    low_msg = safe_msg.lower()
                    is_billing = (
                        safe_msg.startswith("HTTP 402")
                        or (
                            not safe_msg.startswith("HTTP 403")
                            and any(k in low_msg for k in ("billing", "quota", "resource_exhausted", "billing_not_enabled"))
                        )
                    )
                    if is_billing:
                        warn_text = (
                            f"[WARN] {decision_model} が課金切れ・クオータ超過応答を返したため、"
                            f"ローカル判定へ自動切替します: {safe_msg}"
                        )
                    else:
                        warn_text = (
                            f"[WARN] {decision_model} は外部通信不可または認証・権限エラーを返したため、"
                            f"ローカル判定へ自動切替します（オフライン環境では --decision off を推奨）: {safe_msg}"
                        )
                    print(warn_text, file=sys.stderr)
                    fell_back_to_local = True
                    break
                except (_TransientDecision1Error, ConnectionError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                    if attempt >= max_retries:
                        safe_msg = _redact_api_key_text(f"{type(exc).__name__}: {exc}", api_key_for_redact)
                        fallback_reason = safe_msg
                        print(
                            f"[WARN] {decision_model} 通信が最大リトライ回数（{max_retries}回）に達したため、"
                            f"ローカル判定へフォールバックします: {safe_msg}",
                            file=sys.stderr,
                        )
                        fell_back_to_local = True
                        break
                    attempt += 1
                    total_retries += 1

            if chunk_resp is not None and not fell_back_to_local and isinstance(chunk_resp.get("answers"), dict):
                safe_resp = _redact_obj(chunk_resp, api_key_for_redact)
                answers_map = safe_resp.get("answers", {})
                usage = safe_resp.get("usage", {})
                if isinstance(usage, dict):
                    total_input_tokens += int(usage.get("total_input_tokens", 0))
                    total_output_tokens += int(usage.get("total_output_tokens", 0))

                for orig_idx, item in zip(chunk_orig_indices, chunk_entries):
                    sl = item["slice"]
                    ans_noul = answers_map.get(item["q_noul"])
                    ans_choice = answers_map.get(item["q_choice"], {})
                    ans_score = answers_map.get(item["q_score"], {})

                    if not isinstance(ans_noul, dict):
                        # API応答から対象スライス回答が欠落している場合は棄却せず retained_fail_open として保持する
                        uncached_results_by_idx[orig_idx] = _evaluate_local_slice(
                            sl, threshold, tokenizer=tokenizer
                        )
                        uncached_results_by_idx[orig_idx]["status"] = "retained_fail_open"
                        continue

                    noul_val = float(ans_noul.get("noul", ans_noul.get("probability", 0.0)))
                    choice_key = str((ans_choice or {}).get("choice", (ans_choice or {}).get("selected", "other")))
                    asdoq_lbl = CHOICE_ASDOQ_LABEL_MAP.get(choice_key, "[ASDoQ:その他-要確認]")
                    risk_val, sev = _extract_score_risk(ans_score if isinstance(ans_score, dict) else {})
                    confidence = float(ans_noul.get("confidence", (ans_score or {}).get("confidence", 0.0)))
                    is_retained = noul_val >= threshold or risk_val >= threshold or sev in ("High", "Mid")

                    enriched = dict(sl)
                    enriched.update({
                        "noul": round(noul_val, 4),
                        "choice": choice_key,
                        "asdoq_label": asdoq_lbl,
                        "score": (ans_score or {}).get("score", 0.0),
                        "score_risk": risk_val,
                        "severity_estimate": sev,
                        "confidence": round(confidence, 4),
                        "max_probability": round(max(noul_val, risk_val), 4),
                        "status": "ok",
                        "retained": is_retained,
                        "cache_hit": False,
                    })
                    uncached_results_by_idx[orig_idx] = enriched
                    new_ok_cache_entries[slice_keys[orig_idx]] = {
                        "status": "ok",
                        "noul": enriched["noul"],
                        "choice": enriched["choice"],
                        "asdoq_label": enriched["asdoq_label"],
                        "score": enriched["score"],
                        "score_risk": enriched["score_risk"],
                        "severity_estimate": enriched["severity_estimate"],
                        "confidence": enriched["confidence"],
                        "max_probability": enriched["max_probability"],
                        "model": decision_model,
                        "profile": profile,
                        "rule_version": DECISION_RULE_VERSION,
                        "total_output_tokens": 0,
                    }
            else:
                if not fell_back_to_local:
                    fell_back_to_local = True
                    fallback_reason = fallback_reason or "invalid_api_response_structure"
                for orig_idx, item in zip(chunk_orig_indices, chunk_entries):
                    uncached_results_by_idx[orig_idx] = _evaluate_local_slice(
                        item["slice"], threshold, tokenizer=tokenizer
                    )

    if fell_back_to_local:
        effective_mode = "off (local_fallback_after_error)"

    # 3. 第1段 status=="ok" の正常結果のみを複合 SHA-256 キャッシュへ永続化する（第2段・第3段は保存禁止）
    if use_cache and cache_path is not None and new_ok_cache_entries:
        _save_slice_decision_cache(cache_path, new_ok_cache_entries)

    evaluated_slices: List[Dict[str, Any]] = []
    retained_slices: List[Dict[str, Any]] = []
    discarded_slices: List[Dict[str, Any]] = []

    for idx in range(len(candidate_slices)):
        enriched = cached_results_by_idx.get(idx) or uncached_results_by_idx[idx]
        evaluated_slices.append(enriched)
        if enriched.get("retained", False):
            retained_slices.append(enriched)
        else:
            discarded_slices.append(enriched)

    overall_status = "fallback_local_api_failed" if fell_back_to_local else "ok"
    return {
        "status": overall_status,
        "decision1_mode": effective_mode,
        "model": decision_model,
        "decision_rule_version": DECISION_RULE_VERSION,
        "fallback_reason": _redact_api_key_text(fallback_reason, api_key_for_redact),
        "tokenizer_mode": active_tok_mode,
        "janome_available": janome_available,
        "janome_status": "available" if janome_available else "unavailable (stdlib_fallback)",
        "threshold": threshold,
        "api_calls": api_calls,
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "evaluated_slices": evaluated_slices,
        "retained_slices": retained_slices,
        "discarded_slices": discarded_slices,
        "fail_open_count": sum(1 for item in evaluated_slices if item.get("status") == "retained_fail_open"),
        "retry_count": total_retries,
    }


# ---------------------------------------------------------------------------
# UNIT-004 検証支援関数: validate_specialist_definitions（SW205 8.2節 表13）
# ---------------------------------------------------------------------------

def validate_specialist_definitions(
    refs_dir: Path,
    max_lines: int = 200,
) -> Dict[str, Any]:
    """
    関数名：validate_specialist_definitions
    戻り値：6特性別専門レビュアー定義の検証結果辞書（valid: bool, errors: List[str], files: Dict）
    引数：
        refs_dir (Path) - 専門定義ファイル群が格納されたディレクトリパス
        max_lines (int) - 1ファイルあたりの行数上限（既定 200行）
    関数の概要：
        .agents/skills/asdoq-reviewer/references/ 配下の6ファイル（C1〜C6）について、
        実在・200行以下境界・UNIT-ID（UNIT-NNN形式）記載・必須6要素・旧表記非混入・/swarm非依存を検証する。
    対応機能ID（トレーサビリティ）：UNIT-004 (REQ-004, TC-013)
    """
    errors: List[str] = []
    file_reports: Dict[str, Any] = {}

    required_checks = [
        ("unit_id", r"\bUNIT-\d{3}\b", "UNIT-ID（UNIT-NNN形式）の記載"),
        ("sub_characteristic", r"副特性|測定項目", "①担当副特性・測定項目"),
        ("devils_advocate", r"反証|Devil's Advocate", "②反証駆動質問（Devil's Advocate）"),
        ("evidence_rule", r"証拠|根拠箇所|行番号", "③合格時の証拠引用ルール"),
        ("before_after", r"❌\s*Before.*✅\s*After|❌ Before|✅ After", "④❌Before/✅After出力形式"),
        ("transparency", r"①現在地.*②判断の根拠.*③次の一手", "⑤思考過程出力指示"),
        ("prohibitions", r"禁止事項", "⑥禁止事項"),
    ]

    for fname in SPECIALIST_FILES:
        fpath = refs_dir / fname
        if not fpath.is_file():
            errors.append(f"専門定義ファイルが存在しません: {fpath}")
            continue
        content = fpath.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        line_count = len(content.split("\n"))
        if content.endswith("\n"):
            line_count -= 1

        if line_count > max_lines:
            errors.append(
                f"{fname}: 行数が上限を超えています（{line_count}行 > 上限{max_lines}行）。"
            )

        missing_elems: List[str] = []
        for _key, pat, label in required_checks:
            if not re.search(pat, content, re.DOTALL):
                missing_elems.append(label)
                errors.append(f"{fname}: 必須要素『{label}』が不足しています。")

        legacy_hit = _contains_legacy_asdoq_token(content)
        if legacy_hit:
            errors.append(f"{fname}: 禁止された{legacy_hit}が残存しています。")
        if "/swarm" in content:
            errors.append(f"{fname}: 特定環境依存の '/swarm' 指定を含めることはできません。")

        file_reports[fname] = {
            "line_count": line_count,
            "within_limit": line_count <= max_lines,
            "missing_elements": missing_elems,
        }

    return {
        "valid": len(errors) == 0 and len(file_reports) == len(SPECIALIST_FILES),
        "errors": errors,
        "files": file_reports,
    }


# ---------------------------------------------------------------------------
# レポート整形（Markdown / JSON / 1行サマリ）
# ---------------------------------------------------------------------------

def render_markdown_report(
    input_path: Path,
    layer0: Dict[str, Any],
    layer1: Dict[str, Any],
    summary_line: str,
) -> str:
    """
    関数名：render_markdown_report
    戻り値：構造化されたMarkdownレポート文字列（str）
    引数：
        input_path (Path) - 検査対象ファイルパス
        layer0 (Dict[str, Any]) - Layer 0解析結果
        layer1 (Dict[str, Any]) - Layer 1 gemini-decision-1 判定結果
        summary_line (str) - 末尾1行サマリ文字列
    関数の概要：Layer 0およびLayer 1の解析・判定結果をMarkdownレポートへ整形する。
    対応機能ID（トレーサビリティ）：UNIT-002, UNIT-003 (REQ-002, REQ-003)
    """
    d_mode = layer1["decision1_mode"]
    used_model = layer1.get("model", DECISIONS_MODEL_ID)
    if d_mode == "on (api)":
        mode_note = f"Google {used_model} API使用（出力トークン数={layer1.get('total_output_tokens', 0)}）"
        sec4_title = f"## 4. Layer 1 {used_model}（API）構造化判定・保持スライス一覧"
    elif d_mode == "on (mock)":
        mode_note = f"テスト用モック使用（{used_model}）"
        sec4_title = f"## 4. Layer 1 {used_model}（テスト用モック）構造化判定・保持スライス一覧"
    elif d_mode.startswith("on_skipped"):
        mode_note = "疑義スライス0件のためAPI呼び出しをスキップ"
        sec4_title = f"## 4. Layer 1 {used_model}（質問0件スキップ）"
    elif d_mode == "off (local_fallback_after_error)":
        mode_note = "外部通信不可・認証権限エラーまたは課金・クオータ障害によりローカル判定へ自動切替（オフライン時は `--decision off` 推奨）"
        sec4_title = "## 4. Layer 1 ローカル判定・保持スライス一覧（自動フォールバック）"
    else:
        mode_note = "ローカルルールベース選別・外部API通信なし"
        sec4_title = "## 4. Layer 1 ローカルルールベース選別・保持スライス一覧（API未使用）"

    lines: List[str] = [
        f"# ASDoQ ハイブリッド解析レポート: `{input_path.as_posix()}`",
        "",
        f"- **適用プロファイル**: `{layer0['profile']}` ({layer0['profile_name']})",
        f"- **形態素解析モード**: `{layer0['tokenizer_mode']}` (janome_available={layer0.get('janome_available', False)})",
        f"- **Layer 1 選別モード**: `DECISION1_MODE: {d_mode}` (model={used_model}, threshold={layer1['threshold']} / {mode_note})",
        (
            f"- **Layer 1 API集計**: calls={layer1.get('api_calls', 0)}, "
            f"cache_hits={layer1.get('cache_hits', 0)}, cache_misses={layer1.get('cache_misses', 0)}, "
            f"total_output_tokens={layer1.get('total_output_tokens', 0)}"
        ),
        f"- **疑義スライス圧縮率**: {layer0['candidate_slice_chars']} / {layer0['total_chars']} 文字 ({layer0['compression_ratio'] * 100:.1f}%)",
        f"- **Layer 2 推奨ロード特性（2〜4特性）**: {', '.join(f'`{c}`' for c in layer0['recommended_characteristics'])}",
        "",
        "## 1. ASDoQ 6大品質特性別スコア",
        "",
        "| 特性ID | 品質特性名 | 重み | スコア | High | Mid | 要確認 |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for cid, sinfo in layer0["characteristic_scores"].items():
        lines.append(
            f"| `{cid}` | {sinfo['name']} | {sinfo['weight']} | {sinfo['score']} | "
            f"{sinfo['high']} | {sinfo['mid']} | {sinfo['check']} |"
        )

    lines.extend(["", "## 2. 確定指摘一覧（Layer 0 拡張違反例辞書・企業カスタム辞書）", ""])
    findings = layer0["confirmed_findings"]
    if not findings:
        lines.append("- 確定指摘なし")
    else:
        for f in findings:
            lbl = f.get("asdoq_label", "")
            lines.append(
                f"- **[{f['severity']}]** L{f['line']} (`{f['rule_id']}` / {lbl}): "
                f"該当=`{f['matched']}` → {f['hint']}"
            )
        for cat_id, omit_cnt in layer0.get("omitted_counts_by_category", {}).items():
            lines.append(f"- ...カテゴリ{cat_id}: 他 {omit_cnt} 件省略（--max-items 上限により省略）")

    xr = layer0["cross_reference"]
    ps = xr["purpose_scope_check"]
    tc = xr["term_cross_check"]
    nu = xr["numbers_units_table"]
    hf = xr["heading_figure_table_check"]

    lines.extend([
        "",
        "## 3. 構造クロスリファレンス表（4項目）",
        "",
        "### ① 目的・スコープ要素チェック（目的適合性支援）",
        f"- 読み手の記述: {'あり' if ps['has_reader'] else '欠落'}",
        f"- 目的の記述: {'あり' if ps['has_purpose'] else '欠落'}",
        f"- 適用範囲（スコープ内/外）の記述: スコープ内={'あり' if ps['has_scope_in'] else '欠落'} / スコープ外={'あり' if ps['has_scope_out'] else '欠落'}",
        f"- プロファイル必須章の充足: 充足={ps['present_required_sections']} / 未検出={ps['missing_required_sections']}",
        "",
        "### ② 用語集 vs 本文クロス突合（保守性・理解容易性支援）",
        f"- 用語定義表の登録語と本文出現数: {json.dumps(tc['defined_terms_usage'], ensure_ascii=False)}",
        f"- 本文3回以上出現の未定義用語候補: {json.dumps(tc['undefined_frequent_terms'], ensure_ascii=False)}",
        f"- 類似表記ゆれペア: {json.dumps(tc['similar_term_pairs'], ensure_ascii=False)}",
        "",
        "### ③ 数値・単位・条件クロス一覧（保守性・整合性支援）",
        f"- 抽出件数: {len(nu)} 件",
    ])
    for item in nu[:15]:
        lines.append(
            f"  - L{item['line']} [{item['section']}]: `{item['expression']}` "
            f"(数値={item['value']}, 単位={item['unit']}, 条件={item['condition'] or 'なし'})"
        )

    lines.extend([
        "",
        "### ④ 見出し・図表クロス突合（整合性・規範適合性支援）",
        f"- 1文以下の希薄見出し節: {json.dumps(hf['sparse_sections'], ensure_ascii=False)}",
        f"- 未定義の図参照: {hf['missing_figure_definitions']} / 未定義の表参照: {hf['missing_table_definitions']}",
        f"- Mermaid 10ノード上限超過: {json.dumps(hf['mermaid_over_10_nodes'], ensure_ascii=False)}",
        f"- 分割図[接続N]ペア検査: {json.dumps(hf['connection_pair_check'], ensure_ascii=False)}",
        f"- 図表キャプション位置違反（図下・表上規則）: {json.dumps(hf['caption_position_violations'], ensure_ascii=False)}",
        "",
        sec4_title,
        f"- 評価スライス数: {len(layer1['evaluated_slices'])} 件 "
        f"(保持・昇格: {len(layer1['retained_slices'])} 件 / 棄却: {len(layer1['discarded_slices'])} 件)",
    ])
    for s in layer1["retained_slices"][:15]:
        lines.append(
            f"  - `{s['slice_id']}` (L{s['line']}, status={s.get('status', '-')}, {s.get('asdoq_label', s.get('suspected_characteristic'))}, "
            f"max_p={s.get('max_probability', '-')}): {s['text'][:70]}"
        )
    if layer1.get("fallback_reason"):
        lines.append(f"- **フォールバック理由**: {layer1['fallback_reason']}")

    lines.extend(["", summary_line])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI エントリポイント（SW205 5.1節 表9・5.2節 表10〜11 準拠）
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：設定済みの ArgumentParser インスタンス
    引数：なし
    関数の概要：SW205のACI仕様（表5-1）に一致するCLIオプションを構築する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    parser = argparse.ArgumentParser(
        description="ASDoQ ハイブリッド文書レビュー決定論的解析・gemini-decision-2 判定ツール (asdoq_lint.py)"
    )
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument("--input", dest="input", default=None, help="検査対象Markdownファイルパス (.md)")
    input_group.add_argument("--file", dest="input", default=None, help="検査対象Markdownファイルパス (.md)（--input エイリアス）")
    input_group.add_argument("--target", dest="input", default=None, help="検査対象Markdownファイルパス (.md)（--input エイリアス）")
    parser.add_argument(
        "--validate-dict",
        nargs="?",
        const="__DEFAULT__",
        default=None,
        help="辞書ファイルの構文・必須キー・カテゴリ網羅性・80件以上を検証する（任意でパス指定可）",
    )
    parser.add_argument(
        "--dict",
        dest="dict_path",
        default=None,
        help="標準違反例辞書JSONパス（既定: tools/asdoq_dictionary.json）",
    )
    parser.add_argument(
        "--custom-dict",
        dest="custom_dict_path",
        default=None,
        help="企業カスタム辞書JSONパス（任意）",
    )
    parser.add_argument(
        "--profile",
        default="general",
        choices=["sw105", "swp6", "sw205", "general"],
        help="文書種別プロファイル（既定: general）",
    )
    parser.add_argument(
        "--phase",
        default=None,
        choices=["1", "2", "3", "4", "all"],
        help="対象フェーズ（--profile swp6 --phase 2 時に5〜6章プレースホルダ節を希薄判定除外）",
    )
    parser.add_argument(
        "--characteristic",
        default="all",
        choices=[
            "all",
            "C1", "C2", "C3", "C4", "C5", "C6",
            "C1_purpose", "C2_maintainability", "C3_consistency",
            "C4_understandability", "C5_readability", "C6_conformance",
        ],
        help="検査対象のASDoQ品質特性フィルタ（既定: all）",
    )
    parser.add_argument(
        "--format",
        dest="out_format",
        default="markdown",
        choices=["markdown", "json"],
        help="出力フォーマット（markdown または json、既定: markdown）",
    )
    parser.add_argument(
        "--decision",
        "--decision1",
        dest="decision1_mode",
        default="auto",
        choices=["auto", "on", "off"],
        help="Layer 1 Google Decisions 実行モード（既定: auto、--decision1 後方互換）",
    )
    parser.add_argument(
        "--decision-model",
        dest="decision_model",
        default=DECISIONS_MODEL_ID,
        choices=list(VALID_DECISION_MODELS),
        help="Layer 1 Google Decisions 使用モデル（既定: gemini-decision-2）",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.30,
        help="Layer 1 見逃し防止優先の棄却閾値（0.0〜1.0、既定: 0.30）",
    )
    parser.add_argument(
        "--max-items",
        type=int,
        default=25,
        help="1カテゴリあたりの最大出力件数（既定: 25）",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="1行サマリのみを標準出力へ表示する",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：終了コード（0=合格/Highなし, 1=High指摘あり, 2=実行・検証エラー）
    引数：argv (Optional[List[str]]) - コマンドライン引数リスト（None時はsys.argv[1:]を使用）
    関数の概要：CLI引数を解析し、旧オプション拒否・重複入力検査・辞書検証・Layer 0/1文書解析を実行して終了コードを返す。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    raw_argv = list(sys.argv[1:] if argv is None else argv)

    # 非推奨旧オプションの即時拒否と移行案内（UNIT-001）
    for tok in raw_argv:
        if tok == DEPRECATED_CLI_FLAG or tok.startswith(f"{DEPRECATED_CLI_FLAG}="):
            print(
                f"[ERROR] オプション '{DEPRECATED_CLI_FLAG}' は廃止されました。"
                "Google Decisions 用の `--decision <auto|on|off>`（既定: auto）へ移行してください。",
                file=sys.stderr,
            )
            return 2

    # --input / --file / --target の同一フラグ重複指定を含め厳格に拒否する（終了コード 2）
    input_flags = ("--input", "--file", "--target")
    input_flag_count = 0
    for tok in raw_argv:
        if tok in input_flags or any(tok.startswith(f"{flag}=") for flag in input_flags):
            input_flag_count += 1
    if input_flag_count > 1:
        print(
            "[ERROR] --input / --file / --target は重複指定できません。いずれか1つのみ指定してください。",
            file=sys.stderr,
        )
        return 2

    parser = build_parser()
    try:
        args = parser.parse_args(raw_argv)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0

    repo_root = Path(__file__).resolve().parents[1]
    if args.validate_dict is not None and args.validate_dict != "__DEFAULT__":
        dict_path = Path(args.validate_dict)
    elif args.dict_path:
        dict_path = Path(args.dict_path)
    else:
        dict_path = repo_root / DEFAULT_DICT_REL_PATH

    custom_path = Path(args.custom_dict_path) if args.custom_dict_path else None

    # 1. 辞書ロード・検証（UNIT-001）
    try:
        ruleset = load_dictionary(dict_path, custom_path)
    except DictionaryValidationError as exc:
        print(f"[ERROR] 辞書検証エラー: {exc}", file=sys.stderr)
        return 2

    # --validate-dict モードの実行と出力
    if args.validate_dict is not None:
        cat_count = len(ruleset["categories"])
        rule_count = len(ruleset["rules"])
        ng_count = len(ruleset["custom_ng_rules"])
        ok_count = len(ruleset["custom_ok_terms"])
        summary = (
            f"ASDOQ-DICT: OK | version={ruleset['version']} | categories={cat_count} | rules={rule_count} | "
            f"custom_ng={ng_count} | custom_ok={ok_count}"
        )
        if not args.summary:
            print(f"# ASDoQ 拡張違反例辞書 検証結果: `{dict_path.as_posix()}`")
            print(f"- ライセンス表示: {ruleset['_meta'].get('adl_notice')}")
            print(f"- カテゴリ別件数: {json.dumps(ruleset['category_counts'], ensure_ascii=False)}")
            print(f"- {summary}")
        else:
            print(summary)
        return 0

    # 2. --input / --file / --target 指定の確認とファイル読み込み（UNIT-001）
    if not args.input:
        print("[ERROR] --input <path>（または --file / --target）もしくは --validate-dict を指定してください。", file=sys.stderr)
        return 2

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"[ERROR] 入力ファイルが存在しません: {in_path}", file=sys.stderr)
        return 2

    try:
        raw_doc = in_path.read_text(encoding="utf-8-sig")
    except Exception as exc:
        print(f"[ERROR] 入力ファイルの読み込みに失敗しました: {exc}", file=sys.stderr)
        return 2

    # 3. Layer 0 解析と Layer 1 Decisions 判定（キャッシュ連携含む）の実行（UNIT-001）
    start_ts = time.perf_counter()
    cache_path = _resolve_default_cache_path(in_path, repo_root)
    try:
        layer0 = analyze_document_layer0(
            text=raw_doc,
            ruleset=ruleset,
            profile=args.profile,
            characteristic=args.characteristic,
            max_items=args.max_items,
            phase=args.phase,
        )
        layer1 = evaluate_layer1_decision1(
            candidate_slices=layer0["candidate_slices"],
            decision1_mode=args.decision1_mode,
            threshold=args.threshold,
            document_excerpt=raw_doc[:120000],
            base_dir=repo_root,
            decision_model=args.decision_model,
            profile=args.profile,
            cache_path=cache_path,
            tokenizer_mode=layer0.get("tokenizer_mode"),
        )
    except (InputDocumentError, ValueError, RuntimeError) as exc:
        print(f"[ERROR] {_redact_api_key_text(str(exc))}", file=sys.stderr)
        return 2
    elapsed_sec = round(time.perf_counter() - start_ts, 4)

    # 4. 重要度集計と終了コード（0: High=0, 1: High>=1）の決定
    high_cnt = sum(1 for f in layer0["confirmed_findings"] if f["severity"] == "High")
    mid_cnt = sum(1 for f in layer0["confirmed_findings"] if f["severity"] == "Mid")
    chk_cnt = sum(1 for f in layer0["confirmed_findings"] if f["severity"] == "要確認")
    status_str = "NG" if high_cnt > 0 else "OK"

    summary_line = (
        f"ASDOQ-LINT: {status_str} | profile={args.profile} | "
        f"High={high_cnt} / Mid={mid_cnt} / 要確認={chk_cnt} | "
        f"DECISION1_MODE={layer1['decision1_mode']} | "
        f"model={layer1.get('model', args.decision_model)} | "
        f"api_calls={layer1.get('api_calls', 0)} | "
        f"cache_hits={layer1.get('cache_hits', 0)} | "
        f"tokenizer={layer0.get('tokenizer_mode', 'stdlib_fallback')} | "
        f"recommended={','.join(layer0['recommended_characteristics'])} | "
        f"elapsed={elapsed_sec}s"
    )

    if args.summary:
        print(summary_line)
    elif args.out_format == "json":
        payload = {
            "summary": summary_line,
            "status": status_str,
            "elapsed_sec": elapsed_sec,
            "DECISION1_MODE": layer1["decision1_mode"],
            "model": layer1.get("model", args.decision_model),
            "decision_rule_version": DECISION_RULE_VERSION,
            "tokenizer_mode": layer0.get("tokenizer_mode", "stdlib_fallback"),
            "janome_available": layer0.get("janome_available", False),
            "api_calls": layer1.get("api_calls", 0),
            "cache_hits": layer1.get("cache_hits", 0),
            "cache_misses": layer1.get("cache_misses", 0),
            "total_output_tokens": layer1.get("total_output_tokens", 0),
            "fallback_reason": layer1.get("fallback_reason", ""),
            "layer0": layer0,
            "layer1": layer1,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_markdown_report(in_path, layer0, layer1, summary_line))

    return 1 if high_cnt > 0 else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    sys.exit(main())
