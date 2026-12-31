#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/release_audit.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    配布・公開前のリポジトリおよび成果物を対象に、個人ホーム絶対パス（3種）、
    個人情報候補（電話番号・メールアドレス・12/13桁連続番号）、機密ファイル・
    キャッシュ・未署名スクリプト（.env / .env.local / *.pem / __pycache__ / .pyc /
    .bat / .ps1 / .exe）を Python 標準ライブラリのみで走査し、生機密値をマスクして
    監査レポートおよび終了コード（0/1/2）を返す安全監査ツール。
対応機能ID（トレーサビリティ）：
    UNIT-007 (REQ-005) / v7.3.2: UNIT-002 (REQ-001, REQ-004, REQ-007) / v7.3.4: UNIT-001 (REQ-001) / v7.3.5: UNIT-004 (REQ-007) / v7.3.6: UNIT-012 (REQ-011), UNIT-014 (REQ-013)

終了コード：
    0 = 違反なし（Git履歴走査未実施時の警告出力を含む）
    1 = 混入違反あり
    2 = 存在しない --root・不正な引数/スコープ・設定JSON破損
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union


# ---------------------------------------------------------------------------
# 定数定義（ADR-003 誤検知抑止リスト・検知対象定義：抑止理由コメント付き）
# ---------------------------------------------------------------------------

# 許可された走査スコープ一覧（SW205 表5-7 準拠）
VALID_SCOPES: Tuple[str, ...] = (
    "all",
    "artifacts",
    "dist",
    "git-tracked",
    "git-history",
)

# 許可された出力フォーマット一覧（SW205 表5-7 準拠）
VALID_FORMATS: Tuple[str, ...] = ("markdown", "json")

# ADR-003 誤検知抑止: 予約・ローカルテスト用ドメイン
# 抑止理由: RFC 2606 予約ドメインおよびローカル検証専用ドメインであり、実在個人のメールアドレスではないため。
SUPPRESSED_EMAIL_DOMAINS: frozenset = frozenset({
    "example.com",
    "example.org",
    "example.net",
    "example.invalid",
    "test.local",
    "localhost",
})

# ADR-003 誤検知抑止: ゼロ埋め架空電話番号
# 抑止理由: テスト・マニュアル例示用のすべてゼロ埋め番号であり、実在する電話番号ではないため。
SUPPRESSED_PHONE_NUMBERS: frozenset = frozenset({
    "03-0000-0000",
    "090-0000-0000",
    "0120-000-000",
    "000-0000-0000",
})

# ADR-003 誤検知抑止: サンプルダミー住所
# 抑止理由: テンプレート・設計書・試験用の明示的ダミー住所であり、実在住所ではないため。
SUPPRESSED_DUMMY_ADDRESSES: frozenset = frozenset({
    "東京都千代田区テスト町",
    "架空県架空市",
    "サンプル市サンプル町",
})

# ADR-003 誤検知抑止: 架空氏名および山括弧プレースホルダ
# 抑止理由: 例示用の架空氏名およびテンプレート置換用プレースホルダであり、実在個人情報ではないため。
SUPPRESSED_DUMMY_NAMES_AND_PLACEHOLDERS: frozenset = frozenset({
    "山田太郎",
    "山田花子",
    "テスト太郎",
    "<氏名>",
    "<電話番号>",
    "<住所>",
})

# 個人ホーム絶対パス中の抽象プレースホルダ集合
# 抑止理由: マニュアル・仕様書の記法例示（<user>, <実名>, <ユーザー名>, ... 等）であり、実ユーザー名ではないため。
SUPPRESSED_HOME_USER_PLACEHOLDERS: frozenset = frozenset({
    "<user>",
    "<username>",
    "<実名>",
    "<ユーザー>",
    "<ユーザー名>",
    "<name>",
    "<your-name>",
    "<your_name>",
    "<account>",
    "...",
    "…",
    "***",
    "***redacted***",
})

# マスク置換文字列（生機密値・APIキー全文を出力へ露出させないための固定トークン）
MASK_TOKEN = "***REDACTED***"

# 機密ファイル名（大文字小文字を区別せず判定する対象。.env.example 等は除外対象外とするため完全一致）
SENSITIVE_EXACT_FILENAMES: frozenset = frozenset({
    ".env",
    ".env.local",
})

# 機密・証明書ファイル拡張子
SENSITIVE_EXTENSIONS: frozenset = frozenset({
    ".pem",
})

# コンパイル済みキャッシュディレクトリ名および拡張子
CACHE_DIR_NAMES: frozenset = frozenset({
    "__pycache__",
})
CACHE_EXTENSIONS: frozenset = frozenset({
    ".pyc",
})

# DADA 既知の一時生成物パス（方式 R1 の scope="all" 走査で誤検知しないよう既定除外。__pycache__/.pyc は除外しない）
DEFAULT_DADA_TEMP_PATHS: Tuple[str, ...] = (
    "docs/process/.style_snapshots",
    "docs/process/.verify_cache.json",
    "docs/process/check_report.md",
    "docs/process/agent_def_check_report.md",
    "docs/process/phase4_evidence.json",
    "docs/process/change_packet.md",
)

# ADR-003 誤検知抑止: tools/asdoq_dictionary.json の RULE-807 既知定義・例示文字列
# 抑止理由: DADA 本体付属の個人パス検出ルール定義そのものであり、実在個人のパスではないため。
DEFAULT_ASDOQ_DICT_REL = "tools/asdoq_dictionary.json"
DEFAULT_ASDOQ_DICT_SUPPRESSED_SNIPPETS: Tuple[str, ...] = (
    "C:\\Users\\" + "taro" + "\\project\\tools\\asdoq_lint.py",
    "C:\\\\Users\\\\" + "taro" + "\\\\project\\\\tools\\\\asdoq_lint.py",
)

# 短縮 SHA / ハッシュ文脈判定用の正規表現（ADR-003）
HASH_CONTEXT_RE = re.compile(
    r"\b(?:sha-?256|sha-?1|sha-?512|md5|hash|digest|checksum|commit)\b",
    re.IGNORECASE,
)

# 未署名スクリプト・実行バイナリ拡張子
UNSIGNED_SCRIPT_EXTENSIONS: frozenset = frozenset({
    ".bat",
    ".ps1",
    ".exe",
})

# テキスト内容走査をスキップするバイナリ拡張子（ファイル名/拡張子検査自体は別途実行する）
BINARY_CONTENT_EXTENSIONS: frozenset = frozenset({
    ".pyc",
    ".pyo",
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".zip",
    ".gz",
    ".tar",
    ".tgz",
    ".7z",
    ".rar",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".bmp",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".docx",
    ".xlsx",
    ".pptx",
    ".bin",
    ".db",
    ".sqlite",
    ".sqlite3",
})

# Git履歴走査不可時の1行警告文（標準出力・レポート双方へそのまま出力する）
GIT_HISTORY_WARNING_LINE = (
    "WARNING: Git履歴走査は未実施です（Git不在またはWorktree制限により実行不能）。"
    "ワークツリー実ファイル走査のみ実施しました。"
)

# Gitトラック対象取得不可時の1行警告文
GIT_TRACKED_WARNING_LINE = (
    "WARNING: Git追跡対象一覧の取得に失敗したため、ワークツリー実ファイル走査へフォールバックしました。"
)

# 各種正規表現パターン
WIN_HOME_RE = re.compile(
    r"[A-Za-z]:(?:\\{1,2}|/)Users(?:\\{1,2}|/)([^\\/\s\"'`|,;)\]}\*?]+)"
)
UNIX_HOME_RE = re.compile(
    r"(?<![A-Za-z0-9._:-])/(Users|home)/([^\\/\s\"'`|,;)\]}\*?]+)"
)
EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+(?:\.[A-Za-z]{2,}|(?<=@)localhost))(?![A-Za-z0-9._-])"
)
PHONE_HYPHEN_RE = re.compile(
    r"(?<![0-9A-Za-z-])((?:\+81[- ]?|0\d{1,4}-)\d{1,4}-\d{3,4})(?![0-9A-Za-z-])"
)
PHONE_COMPACT_RE = re.compile(
    r"(?<![0-9A-Za-z-])(0(?:[5789]0\d{8}|120\d{6}))(?![0-9A-Za-z-])"
)
NUMBER_12_13_RE = re.compile(r"(?<!\d)(\d{12,13})(?!\d)")
ISO_FRACTIONAL_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\.\d+")
COMMIT_SHA_CONTEXT_RE = re.compile(r"(?:\b(?:commit|sha|sha-?1|sha-?256|git)\b)\s*[:=#]?\s*$", re.IGNORECASE)
API_KEY_SCRUB_PATTERNS: Tuple[re.Pattern, ...] = (
    re.compile(r"AIza[A-Za-z0-9_-]{8,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{10,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{10,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)

# 1回の Git 履歴走査で検査する最大コミット数（大規模履歴によるタイムアウト防止）
MAX_GIT_HISTORY_COMMITS = 100
GIT_CMD_TIMEOUT_SEC = 15


class AuditInputError(ValueError):
    """
    クラス名：AuditInputError
    概要：存在しない --root、不正な --scope、破損した --config JSON 等（終了コード 2）を表す例外。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """


def _safe_print(text: str, stream: Any) -> None:
    """
    関数名：_safe_print
    戻り値：None
    引数：text - 出力文字列 / stream - 出力先ストリーム
    関数の概要：Windows cp932 等の非 UTF-8 端末でも UnicodeEncodeError を起こさず安全に出力する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        safe_text = text.encode(encoding, errors="replace").decode(encoding, errors="replace")
    except (LookupError, UnicodeError):
        safe_text = text.encode("ascii", errors="replace").decode("ascii")
    print(safe_text, file=stream)


def _load_audit_config(config_path: Optional[Union[str, Path]], root: Path) -> Dict[str, Any]:
    """
    関数名：_load_audit_config
    戻り値：Dict[str, Any]（正規化済みカスタム除外・禁止設定）
    引数：config_path - --config で指定された JSON パス / root - 基準ルートディレクトリ
    関数の概要：カスタム除外・禁止パターン JSON を読み込み検証する。破損・不在時は AuditInputError を送出する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    # 未指定時は空のデフォルト設定を返す
    empty_cfg: Dict[str, Any] = {
        "exclude_paths": [],
        "exclude_domains": set(),
        "exclude_phones": set(),
        "exclude_patterns": [],
        "forbidden_patterns": [],
        "forbidden_files": [],
    }
    if config_path is None:
        return empty_cfg

    # 相対パスは CWD 実在を優先し、無ければ root 配下を解決する
    cfg_file = Path(config_path)
    if not cfg_file.is_absolute() and not cfg_file.exists():
        candidate = root / cfg_file
        if candidate.exists():
            cfg_file = candidate

    if not cfg_file.exists() or not cfg_file.is_file():
        raise AuditInputError(f"設定ファイルが見つかりません: {config_path}")

    try:
        raw_text = cfg_file.read_text(encoding="utf-8-sig")
        data = json.loads(raw_text)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AuditInputError(f"設定JSONの読み込みまたは構文解析に失敗しました ({cfg_file}): {exc}") from exc

    if not isinstance(data, dict):
        raise AuditInputError(f"設定JSONのルートはオブジェクトである必要があります: {cfg_file}")

    def _read_str_list(key: str) -> List[str]:
        val = data.get(key, [])
        if val is None:
            return []
        if not isinstance(val, list) or not all(isinstance(item, str) for item in val):
            raise AuditInputError(f"設定JSONのキー '{key}' は文字列配列である必要があります")
        return list(val)

    def _compile_regex_list(key: str) -> List[re.Pattern]:
        patterns: List[re.Pattern] = []
        for raw_pat in _read_str_list(key):
            try:
                patterns.append(re.compile(raw_pat))
            except re.error as exc:
                raise AuditInputError(f"設定JSON '{key}' の正規表現が不正です ({raw_pat}): {exc}") from exc
        return patterns

    return {
        "exclude_paths": [p.replace("\\", "/") for p in _read_str_list("exclude_paths")],
        "exclude_domains": {d.strip().lower() for d in _read_str_list("exclude_domains") if d.strip()},
        "exclude_phones": {p.strip() for p in _read_str_list("exclude_phones") if p.strip()},
        "exclude_patterns": _compile_regex_list("exclude_patterns"),
        "forbidden_patterns": _compile_regex_list("forbidden_patterns"),
        "forbidden_files": _read_str_list("forbidden_files"),
    }


def _is_excluded_rel_path(rel_posix: str, exclude_paths: Sequence[str]) -> bool:
    """
    関数名：_is_excluded_rel_path
    戻り値：bool（除外対象なら True）
    引数：rel_posix - POSIX 相対パス / exclude_paths - 設定上の除外パス・glob一覧
    関数の概要：--config の exclude_paths に一致する相対パス・配下ディレクトリかを判定する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    norm = rel_posix.strip("/")
    for pattern in exclude_paths:
        pat = pattern.strip("/")
        if not pat:
            continue
        if norm == pat or norm.startswith(pat + "/") or fnmatch.fnmatch(norm, pat):
            return True
    return False


def _is_abstract_home_user(username: str) -> bool:
    """
    関数名：_is_abstract_home_user
    戻り値：bool（抽象プレースホルダなら True）
    引数：username - パスから抽出したユーザー名セグメント
    関数の概要：個人ホームパス中の <user> / <実名> / <ユーザー名> / ... 等の抽象プレースホルダを判定する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    cleaned = username.strip()
    lowered = cleaned.lower()
    if lowered in SUPPRESSED_HOME_USER_PLACEHOLDERS or cleaned in SUPPRESSED_HOME_USER_PLACEHOLDERS:
        return True
    # <...> / {...} / ${...} / %...% 形式はすべてテンプレートプレースホルダとみなす
    if (cleaned.startswith("<") and ">" in cleaned) or (cleaned.startswith("{") and "}" in cleaned):
        return True
    # 正規表現文字クラス（例: [^/\s`]+）は検出パターン記述であり実ユーザー名ではない
    if cleaned.startswith("["):
        return True
    if cleaned.startswith("${") or (cleaned.startswith("%") and cleaned.endswith("%")):
        return True
    if cleaned.startswith("$") and len(cleaned) > 1 and cleaned[1:].replace("_", "").isupper():
        return True
    if "..." in cleaned or "…" in cleaned or "***" in cleaned:
        return True
    return False


def _is_suppressed_domain(domain: str, custom_domains: Set[str], strict_emails: bool = False) -> bool:
    """
    関数名：_is_suppressed_domain
    戻り値：bool（抑止対象ドメインなら True）
    引数：domain - メールアドレスのドメイン部 / custom_domains - --config 追加除外ドメイン
    関数の概要：ADR-003 予約・ローカルドメインおよび --config 追加除外ドメインに該当するか判定する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    d = domain.lower().strip(".")
    if strict_emails:
        return d in custom_domains or any(d.endswith("." + base) for base in custom_domains)
    if d == "invalid" or d.endswith(".invalid"):
        return True
    all_domains = SUPPRESSED_EMAIL_DOMAINS | custom_domains
    if d in all_domains:
        return True
    return any(d.endswith("." + base) for base in all_domains)


def _is_suppressed_phone(phone: str, custom_phones: Set[str]) -> bool:
    """
    関数名：_is_suppressed_phone
    戻り値：bool（抑止対象電話番号なら True）
    引数：phone - 検出された電話番号候補 / custom_phones - --config 追加除外番号
    関数の概要：ADR-003 の架空ゼロ埋め電話番号および --config 追加除外番号に一致するか判定する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    normalized = phone.strip()
    all_phones = SUPPRESSED_PHONE_NUMBERS | custom_phones
    if normalized in all_phones:
        return True
    digits_only = re.sub(r"\D", "", normalized)
    return any(re.sub(r"\D", "", p) == digits_only for p in all_phones)


def _is_suppressed_number_12_13(line: str, start: int, end: int) -> bool:
    """
    関数名：_is_suppressed_number_12_13
    戻り値：bool（非個人数値として抑止すべき場合 True）
    引数：line - 検査対象行 / start - 一致開始位置 / end - 一致終了位置
    関数の概要：ISO-8601日付小数部、40/64桁SHAハッシュ、commit/sha文脈の短縮SHAに該当するか判定する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    # 1. 前後の16進数文字を連結して SHA-1 (40桁) / SHA-256 (64桁) の一部か確認する
    hex_chars = set("0123456789abcdefABCDEF")
    left = start
    while left > 0 and line[left - 1] in hex_chars:
        left -= 1
    right = end
    while right < len(line) and line[right] in hex_chars:
        right += 1
    hex_token_len = right - left
    hex_token = line[left:right]
    if hex_token_len in (40, 64) or hex_token_len >= 32:
        return True
    # 16桁以上の16進トークンで英字 [a-fA-F] を含む場合は短縮 SHA-256 等と判定する（ADR-003）
    if hex_token_len >= 16 and any(c in "abcdefABCDEF" for c in hex_token):
        return True

    # 2. ISO-8601 タイムスタンプ（YYYY-MM-DDTHH:MM:SS.xxxxxxxxxxxx）の一部を除外する
    for iso_match in ISO_FRACTIONAL_RE.finditer(line):
        if iso_match.start() <= start and end <= iso_match.end():
            return True

    # 3. commit / sha-256 / hash / digest / checksum 文脈がある12桁以上の16進トークンを抑止する（ADR-003）
    if COMMIT_SHA_CONTEXT_RE.search(line[:start]):
        prev_ch = line[start - 1] if start > 0 else " "
        next_ch = line[end] if end < len(line) else " "
        if not prev_ch.isalnum() and not next_ch.isalnum():
            return True
    if hex_token_len >= 12 and HASH_CONTEXT_RE.search(line):
        return True

    return False


def _matches_exclude_pattern(text: str, line: str, exclude_patterns: Sequence[re.Pattern]) -> bool:
    """
    関数名：_matches_exclude_pattern
    戻り値：bool（除外パターンに該当する場合 True）
    引数：text - 検出トークン / line - 対象行全体 / exclude_patterns - --config の除外正規表現一覧
    関数の概要：ADR-003 ダミー住所・氏名プレースホルダおよび --config 除外パターンによる抑止判定を行う。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    if text in SUPPRESSED_DUMMY_ADDRESSES or text in SUPPRESSED_DUMMY_NAMES_AND_PLACEHOLDERS:
        return True
    for pat in exclude_patterns:
        if pat.search(text) or pat.search(line):
            return True
    return False


def _mask_line_secrets(line: str, cfg: Dict[str, Any]) -> str:
    """
    関数名：_mask_line_secrets
    戻り値：str（生機密値・APIキーを除去した安全な抜粋文字列）
    引数：line - 元のテキスト行 / cfg - 監査設定辞書
    関数の概要：出力レポートや標準出力へ生個人情報・ホームパス実名・APIキー全文を露出させないようマスクする。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    masked = line.strip()

    # APIキー形式を無条件でマスクする
    for api_pat in API_KEY_SCRUB_PATTERNS:
        masked = api_pat.sub(MASK_TOKEN, masked)

    # 非抽象の個人ホームパス実名部をマスクする
    def _mask_win_home(match: re.Match) -> str:
        user = match.group(1)
        if _is_abstract_home_user(user):
            return match.group(0)
        full = match.group(0)
        idx = full.rfind(user)
        return full[:idx] + MASK_TOKEN

    def _mask_unix_home(match: re.Match) -> str:
        root_seg, user = match.group(1), match.group(2)
        if _is_abstract_home_user(user):
            return match.group(0)
        return f"/{root_seg}/{MASK_TOKEN}"

    masked = WIN_HOME_RE.sub(_mask_win_home, masked)
    masked = UNIX_HOME_RE.sub(_mask_unix_home, masked)

    # 非抑止メールアドレスをマスクする
    def _mask_email(match: re.Match) -> str:
        addr = match.group(1)
        _, _, domain = addr.partition("@")
        if _is_suppressed_domain(domain, cfg["exclude_domains"], strict_emails=bool(cfg.get("strict_emails", False))):
            return addr
        return MASK_TOKEN

    masked = EMAIL_RE.sub(_mask_email, masked)

    # 非抑止電話番号をマスクする
    def _mask_phone(match: re.Match) -> str:
        num = match.group(1)
        if _is_suppressed_phone(num, cfg["exclude_phones"]):
            return num
        return MASK_TOKEN

    masked = PHONE_HYPHEN_RE.sub(_mask_phone, masked)
    masked = PHONE_COMPACT_RE.sub(_mask_phone, masked)

    # 非抑止 12/13 桁連続番号をマスクする
    def _mask_num(match: re.Match) -> str:
        if _is_suppressed_number_12_13(masked, match.start(1), match.end(1)):
            return match.group(1)
        return MASK_TOKEN

    masked = NUMBER_12_13_RE.sub(_mask_num, masked)

    # カスタム禁止パターン一致箇所をマスクする
    for fpat in cfg["forbidden_patterns"]:
        masked = fpat.sub(MASK_TOKEN, masked)

    # 長大行は出力肥大防止のため切り詰める
    if len(masked) > 120:
        masked = masked[:117] + "..."
    return masked


def _scan_text_lines(
    rel_path: str,
    lines: Sequence[str],
    cfg: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> None:
    """
    関数名：_scan_text_lines
    戻り値：None
    引数：rel_path - 対象相対パス / lines - テキスト行リスト / cfg - 監査設定 / findings - 違反追記リスト
    関数の概要：1ファイル（または差分）のテキスト行を走査し、ホームパス3種・個人情報候補・禁止パターンを検出する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    exclude_patterns: List[re.Pattern] = cfg["exclude_patterns"]
    forbidden_patterns: List[re.Pattern] = cfg["forbidden_patterns"]

    for line_no, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        if not line:
            continue

        # 遅延計算で必要なときだけ行全体をマスクする
        masked_cache: Optional[str] = None

        def _get_masked() -> str:
            nonlocal masked_cache
            if masked_cache is None:
                masked_cache = _mask_line_secrets(line, cfg)
            return masked_cache

        # 1. Windows ホームパス (C:\Users\<実名>)
        for m in WIN_HOME_RE.finditer(line):
            user = m.group(1)
            if _is_abstract_home_user(user) or _matches_exclude_pattern(m.group(0), line, exclude_patterns):
                continue
            # tools/asdoq_dictionary.json の RULE-807 既知例示行のみ限定抑止（実名混入時は検知を維持）
            if rel_path == DEFAULT_ASDOQ_DICT_REL and any(
                snip in line for snip in DEFAULT_ASDOQ_DICT_SUPPRESSED_SNIPPETS
            ):
                continue
            findings.append({
                "path": rel_path,
                "line": line_no,
                "category": "home_path",
                "masked_excerpt": _get_masked(),
                "detail": "個人ホーム絶対パス（Windows）を検出",
            })

        # 2. macOS / Linux ホームパス (/Users/<実名>, /home/<実名>)
        for m in UNIX_HOME_RE.finditer(line):
            root_seg, user = m.group(1), m.group(2)
            if _is_abstract_home_user(user) or _matches_exclude_pattern(m.group(0), line, exclude_patterns):
                continue
            os_label = "macOS" if root_seg == "Users" else "Linux"
            findings.append({
                "path": rel_path,
                "line": line_no,
                "category": "home_path",
                "masked_excerpt": _get_masked(),
                "detail": f"個人ホーム絶対パス（{os_label}）を検出",
            })

        # 3. メールアドレス
        for m in EMAIL_RE.finditer(line):
            addr = m.group(1)
            _, _, domain = addr.partition("@")
            if _is_suppressed_domain(domain, cfg["exclude_domains"], strict_emails=bool(cfg.get("strict_emails", False))):
                continue
            if _matches_exclude_pattern(addr, line, exclude_patterns):
                continue
            findings.append({
                "path": rel_path,
                "line": line_no,
                "category": "email",
                "masked_excerpt": _get_masked(),
                "detail": "メールアドレス候補を検出",
            })

        # 4. 電話番号（ハイフン付き・ハイフンなし携帯/0120）
        seen_phone_spans: Set[Tuple[int, int]] = set()
        for phone_re in (PHONE_HYPHEN_RE, PHONE_COMPACT_RE):
            for m in phone_re.finditer(line):
                span = (m.start(1), m.end(1))
                if span in seen_phone_spans:
                    continue
                seen_phone_spans.add(span)
                num = m.group(1)
                digits_count = len(re.sub(r"\D", "", num))
                if digits_count < 10 or digits_count > 11:
                    continue
                if _is_suppressed_phone(num, cfg["exclude_phones"]):
                    continue
                if _matches_exclude_pattern(num, line, exclude_patterns):
                    continue
                findings.append({
                    "path": rel_path,
                    "line": line_no,
                    "category": "phone_number",
                    "masked_excerpt": _get_masked(),
                    "detail": "電話番号候補を検出",
                })

        # 5. 12桁または13桁の連続番号（ISO日付・SHA256・commit/sha短縮SHAを除外）
        for m in NUMBER_12_13_RE.finditer(line):
            num_str = m.group(1)
            if _is_suppressed_number_12_13(line, m.start(1), m.end(1)):
                continue
            if _matches_exclude_pattern(num_str, line, exclude_patterns):
                continue
            findings.append({
                "path": rel_path,
                "line": line_no,
                "category": "number_12_13",
                "masked_excerpt": _get_masked(),
                "detail": f"{len(num_str)}桁の連続番号を検出",
            })

        # 6. --config 指定のカスタム禁止パターン
        for fpat in forbidden_patterns:
            for m in fpat.finditer(line):
                if _matches_exclude_pattern(m.group(0), line, exclude_patterns):
                    continue
                findings.append({
                    "path": rel_path,
                    "line": line_no,
                    "category": "forbidden_pattern",
                    "masked_excerpt": _get_masked(),
                    "detail": "カスタム禁止パターンを検出",
                })


def _check_path_artifact_violation(
    rel_posix: str,
    is_dir: bool,
    cfg: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> bool:
    """
    関数名：_check_path_artifact_violation
    戻り値：bool（機密ファイル等で中身走査をスキップすべき場合 True）
    引数：rel_posix - POSIX 相対パス / is_dir - ディレクトリかどうか / cfg - 設定 / findings - 追記先
    関数の概要：.env / .env.local / *.pem / __pycache__ / .pyc / .bat / .ps1 / .exe およびカスタム禁止ファイルを検査する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    name = PurePosixName(rel_posix)
    lower_name = name.lower()

    if is_dir:
        if lower_name in CACHE_DIR_NAMES:
            findings.append({
                "path": rel_posix,
                "line": None,
                "category": "cache_artifact",
                "masked_excerpt": f"{MASK_TOKEN} (directory: {name})",
                "detail": "キャッシュディレクトリ (__pycache__) を検出",
            })
        return False

    # 機密ファイル（中身は一切表示せずマスク抜粋のみ報告し、本文走査もスキップして生キー露出を防ぐ）
    if lower_name in SENSITIVE_EXACT_FILENAMES or any(lower_name.endswith(ext) for ext in SENSITIVE_EXTENSIONS):
        findings.append({
            "path": rel_posix,
            "line": None,
            "category": "sensitive_file",
            "masked_excerpt": f"{MASK_TOKEN} (sensitive file: {name})",
            "detail": f"機密ファイル ({name}) を検出",
        })
        return True

    # コンパイル済みキャッシュ拡張子 (.pyc)
    if any(lower_name.endswith(ext) for ext in CACHE_EXTENSIONS):
        findings.append({
            "path": rel_posix,
            "line": None,
            "category": "cache_artifact",
            "masked_excerpt": f"{MASK_TOKEN} (cache file: {name})",
            "detail": "キャッシュファイル (.pyc) を検出",
        })
        return True

    # 未署名スクリプト・実行ファイル (.bat / .ps1 / .exe)
    if any(lower_name.endswith(ext) for ext in UNSIGNED_SCRIPT_EXTENSIONS):
        ext = os.path.splitext(lower_name)[1]
        findings.append({
            "path": rel_posix,
            "line": None,
            "category": "unsigned_script",
            "masked_excerpt": f"{MASK_TOKEN} (executable/script: {name})",
            "detail": f"未署名スクリプト・実行ファイル ({ext}) を検出",
        })
        return ext == ".exe"

    # --config 指定のカスタム禁止ファイルパターン
    for pat in cfg["forbidden_files"]:
        if fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_posix, pat):
            findings.append({
                "path": rel_posix,
                "line": None,
                "category": "sensitive_file",
                "masked_excerpt": f"{MASK_TOKEN} (forbidden file: {name})",
                "detail": f"カスタム禁止ファイル ({pat}) を検出",
            })
            return True

    return False


def PurePosixName(rel_posix: str) -> str:
    """
    関数名：PurePosixName
    戻り値：str（末尾要素名）
    引数：rel_posix - POSIX 相対パス
    関数の概要：POSIX 相対パスからファイル名/ディレクトリ名を取得する小ヘルパー。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    trimmed = rel_posix.rstrip("/")
    return trimmed.rsplit("/", 1)[-1] if "/" in trimmed else trimmed


def _is_binary_file(file_path: Path) -> bool:
    """
    関数名：_is_binary_file
    戻り値：bool（バイナリファイルなら True）
    引数：file_path - 対象ファイルパス
    関数の概要：拡張子および先頭バイトの NUL 文字有無からバイナリファイルを判定する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    if file_path.suffix.lower() in BINARY_CONTENT_EXTENSIONS:
        return True
    try:
        with file_path.open("rb") as fp:
            chunk = fp.read(4096)
        return b"\x00" in chunk
    except OSError:
        return True


def _scan_single_file(
    root: Path,
    file_path: Path,
    cfg: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> bool:
    """
    関数名：_scan_single_file
    戻り値：bool（走査を実行した場合 True、除外・不在時 False）
    引数：root - ルートディレクトリ / file_path - 検査ファイル / cfg - 設定 / findings - 結果リスト
    関数の概要：1ファイルについてパス検査および（非バイナリ・非機密ファイル時の）テキスト行検査を実行する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    if not file_path.is_file():
        return False

    rel_posix = file_path.relative_to(root).as_posix()
    if _is_excluded_rel_path(rel_posix, cfg["exclude_paths"]) or _is_excluded_rel_path(rel_posix, DEFAULT_DADA_TEMP_PATHS):
        return False

    skip_content = _check_path_artifact_violation(rel_posix, is_dir=False, cfg=cfg, findings=findings)
    if skip_content or _is_binary_file(file_path):
        return True

    try:
        content = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return True

    _scan_text_lines(rel_posix, content.splitlines(), cfg, findings)
    return True


def _scan_directory_tree(
    root: Path,
    target_dirs: Sequence[Path],
    cfg: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> int:
    """
    関数名：_scan_directory_tree
    戻り値：int（走査したファイル数）
    引数：root - 基準ルート / target_dirs - 走査開始ディレクトリ群 / cfg - 設定 / findings - 結果リスト
    関数の概要：対象ディレクトリ群を再帰走査し、.git を除外しつつディレクトリ・ファイル違反と本文違反を収集する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    scanned_count = 0
    seen_files: Set[Path] = set()

    for base_dir in target_dirs:
        if not base_dir.exists() or not base_dir.is_dir():
            continue

        for current_root, dirs, files in os.walk(base_dir):
            cur_path = Path(current_root)

            # .git は VCS メタ情報であり、--config で除外指定されたディレクトリも走査対象から外す
            kept_dirs: List[str] = []
            for dname in sorted(dirs):
                if dname == ".git":
                    continue
                d_rel = (cur_path / dname).relative_to(root).as_posix()
                if _is_excluded_rel_path(d_rel, cfg["exclude_paths"]) or _is_excluded_rel_path(d_rel, DEFAULT_DADA_TEMP_PATHS):
                    continue
                _check_path_artifact_violation(d_rel, is_dir=True, cfg=cfg, findings=findings)
                kept_dirs.append(dname)
            dirs[:] = kept_dirs

            for fname in sorted(files):
                if fname == ".git":
                    continue
                fpath = cur_path / fname
                if fpath in seen_files:
                    continue
                seen_files.add(fpath)
                if _scan_single_file(root, fpath, cfg, findings):
                    scanned_count += 1

    return scanned_count


def _run_git_command(root: Path, git_args: Sequence[str]) -> Tuple[Optional[int], str, str]:
    """
    関数名：_run_git_command
    戻り値：Tuple[Optional[int], str, str]（終了コード［Git不在/タイムアウト時は None］, stdout, stderr）
    引数：root - 作業ルート / git_args - git サブコマンド引数
    関数の概要：Git コマンドを安全に実行し、Git 不在・権限/Worktree 制限・タイムアウトを捕捉する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    if shutil.which("git") is None:
        return None, "", "git command not found"
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *git_args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_CMD_TIMEOUT_SEC,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "", str(exc)


def _scan_git_history(
    root: Path,
    cfg: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> Tuple[bool, int]:
    """
    関数名：_scan_git_history
    戻り値：Tuple[bool, int]（(履歴走査実施成功なら True / 不可なら False, 検査コミット数)）
    引数：root - リポジトリルート / cfg - 設定 / findings - 追記先
    関数の概要：Git 履歴（ファイル名および追加行差分）を走査する。Git 不在または Worktree 制限時は False を返す。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    if not (root / ".git").exists():
        return False, 0

    rc_wt, out_wt, _ = _run_git_command(root, ["rev-parse", "--is-inside-work-tree"])
    if rc_wt != 0 or out_wt.strip().lower() != "true":
        return False, 0

    # 1. コミット履歴内のファイル名（機密・キャッシュ・未署名スクリプト）を検査する
    rc_names, out_names, _ = _run_git_command(
        root,
        ["log", "--all", f"-n{MAX_GIT_HISTORY_COMMITS}", "--name-only", "--pretty=format:__COMMIT__:%h"],
    )
    if rc_names != 0:
        return False, 0

    current_commit = "unknown"
    commit_count = 0
    seen_hist_files: Set[Tuple[str, str]] = set()
    for raw_line in out_names.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("__COMMIT__:"):
            current_commit = line.split(":", 1)[1]
            commit_count += 1
            continue
        rel_posix = line.replace("\\", "/")
        if _is_excluded_rel_path(rel_posix, cfg["exclude_paths"]):
            continue
        key = (current_commit, rel_posix)
        if key in seen_hist_files:
            continue
        seen_hist_files.add(key)
        _check_path_artifact_violation(f"git-history:{current_commit}:{rel_posix}", is_dir=False, cfg=cfg, findings=findings)

    # 2. コミット差分の追加行（+ 行）からホームパス・個人情報候補を検査する
    rc_diff, out_diff, _ = _run_git_command(
        root,
        ["log", "--all", f"-n{MAX_GIT_HISTORY_COMMITS}", "-p", "--no-color", "--pretty=format:__COMMIT__:%h"],
    )
    if rc_diff != 0:
        return False, commit_count

    current_commit = "unknown"
    current_file = "unknown"
    added_lines: List[str] = []

    def _flush_added() -> None:
        if added_lines and not _is_excluded_rel_path(current_file, cfg["exclude_paths"]):
            _scan_text_lines(f"git-history:{current_commit}:{current_file}", added_lines, cfg, findings)
        added_lines.clear()

    for raw_line in out_diff.splitlines():
        if raw_line.startswith("__COMMIT__:"):
            _flush_added()
            current_commit = raw_line.split(":", 1)[1]
        elif raw_line.startswith("+++ b/"):
            _flush_added()
            current_file = raw_line[6:].strip()
        elif raw_line.startswith("+++ /dev/null"):
            _flush_added()
            current_file = "/dev/null"
        elif raw_line.startswith("+") and not raw_line.startswith("+++"):
            if current_file != "/dev/null":
                added_lines.append(raw_line[1:])

    _flush_added()
    return True, commit_count


GIT_DELETED_WARNING_LINE = (
    "WARNING: Git削除状態走査は未実施です（Git不在またはWorktree制限により実行不能）。"
)


def _scan_git_deleted_files(root: Path) -> Tuple[bool, List[str]]:
    """
    関数名：_scan_git_deleted_files
    戻り値：Tuple[bool, List[str]]（(実行成否, 追跡済み削除ファイルの相対パス一覧)）
    引数：root - 監査対象ルートディレクトリ
    関数の概要：
        git status --porcelain から作業ツリー・インデックス上の削除（D）状態の追跡済みファイルを検知する。
        Git 不在または Worktree 制限時は (False, []) を返す。
    対応機能ID（トレーサビリティ）：v7.3.5 UNIT-004 (REQ-007)
    """
    rc, out, _ = _run_git_command(root, ["status", "--porcelain", "-uall"])
    if rc != 0:
        return False, []
    deleted_paths: List[str] = []
    for raw_line in out.splitlines():
        if len(raw_line) < 4:
            continue
        xy = raw_line[:2]
        if "D" not in xy:
            continue
        rel_entry = raw_line[3:].strip()
        if " -> " in rel_entry:
            rel_entry = rel_entry.split(" -> ", 1)[1].strip()
        if rel_entry:
            deleted_paths.append(rel_entry.replace("\\", "/"))
    return True, sorted(set(deleted_paths))


def _sanitize_root_display(root_path: Path) -> str:
    """
    関数名：_sanitize_root_display
    戻り値：str（常に `<repo-root>`）
    引数：root_path - 対象ルートディレクトリパス
    関数の概要：環境（Windowsホーム・Unixホーム・Linux /tmp・macOS /var/folders 等）によらず実絶対パスを露出させないよう `<repo-root>` を返す。
    対応機能ID（トレーサビリティ）：v7.3.2 UNIT-002 (REQ-007) / v7.3.4 UNIT-001 (REQ-001)
    """
    _ = root_path
    return "<repo-root>"


def _is_git_ignored_untracked(root: Path, rel_posix: str) -> bool:
    """`git check-ignore -q` が成功かつ `git ls-files --error-unmatch` が未追跡（終了コード 1）の双方を確認できた場合のみ True。

    Git 不在・Worktree 制限で判定不能な場合は安全側の False（FAIL 維持）を返す（v7.3.6 UNIT-012）。
    """
    rc_ign, _, _ = _run_git_command(root, ["check-ignore", "-q", rel_posix])
    if rc_ign != 0:
        return False
    rc_trk, _, _ = _run_git_command(root, ["ls-files", "--error-unmatch", "--", rel_posix])
    if rc_trk != 1:
        return False
    return True


def audit_repository(
    root: Union[str, Path],
    scope: str = "all",
    config_path: Optional[Union[str, Path]] = None,
    strict_emails: bool = False,
) -> Dict[str, Any]:
    """
    関数名：audit_repository
    戻り値：Dict[str, Any]（監査結果・違反一覧・警告・1行サマリを含む構造化辞書）
    引数：root - 監査対象ルートディレクトリ / scope - 走査スコープ / config_path - 任意の設定JSONパス / strict_emails - 予約ドメインもFAIL対象化
    関数の概要：リポジトリおよび成果物の安全監査を実行し、UNIT-008（package_release.py）からも直接呼出可能な結果辞書を返す。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005) / v7.3.6: UNIT-012 (REQ-011)
    """
    if scope not in VALID_SCOPES:
        allowed = ", ".join(VALID_SCOPES)
        raise AuditInputError(f"不正な --scope 指定です: {scope}（許可値: {allowed}）")

    root_path = Path(root)
    if not root_path.exists() or not root_path.is_dir():
        raise AuditInputError(f"指定された --root が存在しないかディレクトリではありません: {root_path}")

    cfg = _load_audit_config(config_path, root_path)
    cfg["strict_emails"] = bool(strict_emails)

    findings: List[Dict[str, Any]] = []
    ignored_sensitive_files: List[Dict[str, Any]] = []
    warnings: List[str] = []
    scanned_files = 0
    history_scan_status = "skipped_not_requested"
    deleted_scan_status = "skipped_not_requested"
    history_warning: Optional[str] = None

    # スコープに応じた走査の実行
    if scope == "all":
        scanned_files += _scan_directory_tree(root_path, [root_path], cfg, findings)
        # scope="all" かつ .gitignore 済み未追跡の確定時のみ sensitive_file を INFO 枠へ分離（ADR-006 / v7.3.6 UNIT-012）
        kept_findings: List[Dict[str, Any]] = []
        for item in findings:
            if (
                item.get("category") == "sensitive_file"
                and isinstance(item.get("path"), str)
                and _is_git_ignored_untracked(root_path, item["path"])
            ):
                ignored_sensitive_files.append({
                    "path": item["path"],
                    "severity": "INFO",
                    "detail": f".gitignore 除外済み・未追跡のローカル機密ファイル: {item['path']}",
                })
                continue
            kept_findings.append(item)
        findings = kept_findings
        del_ok, deleted_files = _scan_git_deleted_files(root_path)
        if del_ok:
            deleted_scan_status = "executed"
            for rel_del in deleted_files:
                findings.append({
                    "rule": "git_deleted_file",
                    "severity": "High",
                    "file": rel_del,
                    "line": 0,
                    "message": f"Git 追跡済みファイルが削除（D）状態です: {rel_del}",
                })
        else:
            deleted_scan_status = "warning_unavailable"
            warnings.append(GIT_DELETED_WARNING_LINE)
        hist_ok, _ = _scan_git_history(root_path, cfg, findings)
        if hist_ok:
            history_scan_status = "executed"
        else:
            history_scan_status = "warning_unavailable"
            history_warning = GIT_HISTORY_WARNING_LINE
            warnings.append(GIT_HISTORY_WARNING_LINE)

    elif scope == "artifacts":
        scanned_files += _scan_directory_tree(root_path, [root_path / "docs" / "artifacts"], cfg, findings)

    elif scope == "dist":
        scanned_files += _scan_directory_tree(
            root_path,
            [root_path / "dist", root_path / "docs" / "dist"],
            cfg,
            findings,
        )

    elif scope == "git-tracked":
        del_ok, deleted_files = _scan_git_deleted_files(root_path)
        if del_ok:
            deleted_scan_status = "executed"
            for rel_del in deleted_files:
                findings.append({
                    "rule": "git_deleted_file",
                    "severity": "High",
                    "file": rel_del,
                    "line": 0,
                    "message": f"Git 追跡済みファイルが削除（D）状態です: {rel_del}",
                })
        else:
            deleted_scan_status = "warning_unavailable"
            warnings.append(GIT_DELETED_WARNING_LINE)
        rc_ls, out_ls, _ = _run_git_command(root_path, ["ls-files", "-z"])
        if rc_ls == 0 and (root_path / ".git").exists():
            for rel_item in sorted(out_ls.split("\x00")):
                if not rel_item:
                    continue
                if _scan_single_file(root_path, root_path / rel_item, cfg, findings):
                    scanned_files += 1
        else:
            warnings.append(GIT_TRACKED_WARNING_LINE)
            scanned_files += _scan_directory_tree(root_path, [root_path], cfg, findings)

    elif scope == "git-history":
        hist_ok, _ = _scan_git_history(root_path, cfg, findings)
        if hist_ok:
            history_scan_status = "executed"
        else:
            # Git 不在または Worktree 制限時はワークツリー実ファイル走査を継続し警告1行を付与する
            history_scan_status = "warning_unavailable"
            history_warning = GIT_HISTORY_WARNING_LINE
            warnings.append(GIT_HISTORY_WARNING_LINE)
            scanned_files += _scan_directory_tree(root_path, [root_path], cfg, findings)

    passed = len(findings) == 0
    status_label = "OK" if passed else "VIOLATIONS"
    summary_line = (
        f"RELEASE-AUDIT: {status_label} | scope={scope} | "
        f"scanned={scanned_files} | violations={len(findings)} | history={history_scan_status}"
    )

    return {
        "unit_id": "UNIT-007",
        "req_id": "REQ-005",
        "root": _sanitize_root_display(root_path),
        "scope": scope,
        "passed": passed,
        "exit_code": 0 if passed else 1,
        "scanned_files": scanned_files,
        "violation_count": len(findings),
        "history_scan_status": history_scan_status,
        "deleted_scan_status": deleted_scan_status,
        "history_warning": history_warning,
        "warnings": warnings,
        "findings": findings,
        "ignored_sensitive_files": ignored_sensitive_files,
        "summary_line": summary_line,
    }


def render_markdown_report(result: Dict[str, Any]) -> str:
    """
    関数名：render_markdown_report
    戻り値：str（Markdown 形式の監査レポート本文）
    引数：result - audit_repository が返却した監査結果辞書
    関数の概要：監査結果（マスク済み抜粋・履歴走査状態・警告・サマリ）を Markdown レポートへ整形する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    lines: List[str] = [
        "# Release Audit Report (UNIT-007 / REQ-005)",
        "",
        f"- **対象ルート**: `{result['root']}`",
        f"- **走査スコープ**: `{result['scope']}`",
        f"- **走査ファイル数**: {result['scanned_files']}",
        f"- **検出件数**: {result['violation_count']}",
        f"- **履歴走査状態**: `{result['history_scan_status']}`",
        f"- **判定**: {'PASS (違反なし)' if result['passed'] else 'FAIL (違反あり)'}",
        "",
    ]

    for warn in result["warnings"]:
        lines.append(warn)
    if result["warnings"]:
        lines.append("")

    if result["findings"]:
        lines.extend([
            "## 検出された違反一覧（生機密値はマスク済み）",
            "",
            "| パス | 行番号 | 種別 | マスク済み抜粋 | 内容 |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])
        for item in result["findings"]:
            line_str = str(item["line"]) if item["line"] is not None else "-"
            excerpt = str(item["masked_excerpt"]).replace("|", "\\|")
            detail = str(item["detail"]).replace("|", "\\|")
            lines.append(f"| `{item['path']}` | {line_str} | `{item['category']}` | `{excerpt}` | {detail} |")
    else:
        lines.append("違反は検出されませんでした。")

    if result.get("ignored_sensitive_files"):
        lines.extend(["", "## INFO: `.gitignore` 除外済み・未追跡のローカル機密ファイル", ""])
        for info_item in result["ignored_sensitive_files"]:
            lines.append(f"- [INFO] `{info_item['path']}`: {info_item['detail']}")

    lines.extend(["", result["summary_line"]])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：argparse.ArgumentParser
    引数：なし
    関数の概要：SW205 表5-7 に準拠した CLI 引数パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    parser = argparse.ArgumentParser(
        prog="release_audit.py",
        description="安全・個人情報・機密監査ツール (UNIT-007 / REQ-005)",
    )
    parser.add_argument("--root", default=".", help="監査対象ルートディレクトリ（既定: .）")
    parser.add_argument(
        "--scope",
        default="all",
        choices=VALID_SCOPES,
        help="走査スコープ（既定: all）",
    )
    parser.add_argument("--config", default=None, help="カスタム除外・禁止設定JSONパス")
    parser.add_argument(
        "--format",
        dest="out_format",
        default="markdown",
        choices=VALID_FORMATS,
        help="出力形式（markdown / json、既定: markdown）",
    )
    parser.add_argument("--output", default=None, help="監査レポート保存先ファイルパス")
    parser.add_argument("--summary", action="store_true", help="1行サマリのみ標準出力へ表示する")
    parser.add_argument("--strict-emails", action="store_true", help="RFC 2606 予約テストドメイン（@example.invalid 等）も違反として検出する")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """
    関数名：main
    戻り値：int（終了コード 0=違反なし / 1=違反あり / 2=入力・引数・設定エラー）
    引数：argv - コマンドライン引数リスト（省略時は sys.argv[1:]）
    関数の概要：CLI 引数を解析して監査を実行し、標準出力および --output へレポートを出力する。
    対応機能ID（トレーサビリティ）：UNIT-007 (REQ-005)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        code = int(exc.code) if exc.code is not None else 2
        return 0 if code == 0 else 2

    try:
        result = audit_repository(
            root=args.root,
            scope=args.scope,
            config_path=args.config,
            strict_emails=args.strict_emails,
        )
    except AuditInputError as exc:
        _safe_print(f"[ERROR] {exc}", sys.stderr)
        return 2

    report_text = (
        json.dumps(result, ensure_ascii=False, indent=2)
        if args.out_format == "json"
        else render_markdown_report(result)
    )

    # --output 指定時は親ディレクトリを作成して UTF-8 で書き出す
    if args.output:
        out_path = Path(args.output)
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(report_text + "\n", encoding="utf-8")
        except OSError as exc:
            _safe_print(f"[ERROR] レポート書き出しに失敗しました ({out_path}): {exc}", sys.stderr)
            return 2

    if args.summary:
        for warn in result["warnings"]:
            _safe_print(warn, sys.stdout)
        _safe_print(result["summary_line"], sys.stdout)
    elif args.out_format == "json":
        # JSON 出力時は stdout の JSON 構造を壊さないよう警告は stderr へ併記し JSON 本体にも保持する
        for warn in result["warnings"]:
            _safe_print(warn, sys.stderr)
        _safe_print(report_text, sys.stdout)
    else:
        _safe_print(report_text, sys.stdout)

    return int(result["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
