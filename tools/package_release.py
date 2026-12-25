#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/package_release.py
バージョン番号：1.2.0
作成日：2026-12-06
更新日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAProcess 開発リポジトリから DADA 開発用資産・機密・一時ファイルおよび
    Git Worktree の .git ファイルを除外し、配布用案内文書（docs/dist/README_DIST.md）、
    ライセンス文書（docs/dist/LICENSE_DIST.txt）、および任意のマッピング指定（--map）・
    設定ファイル（--config）・配布プリセット（--preset）・固定名ZIP出力（--fixed-output）・
    直下マニュアルPDF検証（--require-manual）・未署名スクリプト阻止（--forbid-unsigned-scripts）・
    事前安全監査連携（--audit）を適用したクリーンな配布用 ZIP アーカイブを生成する汎用 CLI ツール。
対応機能ID（トレーサビリティ）：
    UNIT-001 (REQ-001, REQ-002) / UNIT-003 (v7.2.3 REQ-003) / UNIT-008 (REQ-006) / v7.3.2: UNIT-001 (REQ-001, REQ-003) / v7.3.3: UNIT-005 (REQ-005, REQ-009)

終了コード：
    0 = 成功（ZIP 生成またはドライラン完了）
    1 = 検証・前提条件失敗（配布文書不在、成果物0件、禁止ファイル指定、衝突、パストラバーサル等）
    2 = 実行エラー（ルートディレクトリ不在、設定JSON不正、引数不正、ファイル書き込み失敗）
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import sys
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import release_audit
except ImportError:
    try:
        from tools import release_audit  # type: ignore
    except ImportError:
        release_audit = None  # type: ignore


# ---------------------------------------------------------------------------
# 定数定義（SW105 表3・SW205 5章/6章準拠の除外・保護・設定確定集合）
# ---------------------------------------------------------------------------

# 既定で除外する DADA 標準スキル 17 本（.agents/skills/<name>/）
DEFAULT_EXCLUDED_DADA_SKILLS = frozenset({
    "architect",
    "architecture-reviewer",
    "asdoq-reviewer",
    "code-reviewer",
    "context-reset",
    "context7-mcp",
    "dada-check",
    "dada-process",
    "document-writer",
    "JP-Humanizer",
    "office-document",
    "programmer",
    "requirements-engineer",
    "requirements-reviewer",
    "test-engineer",
    "test-reviewer",
    "unit-test-generator",
})

# 既定で除外する DADA 標準ツール 17 ファイル（tools/<name>）
DEFAULT_EXCLUDED_DADA_TOOLS = frozenset({
    "agent_def_check.py",
    "asdoq_dictionary.json",
    "asdoq_lint.py",
    "dada_benchmark.py",
    "dada_check.py",
    "dada_impact.py",
    "dada_metrics.py",
    "dada_regression.py",
    "dada_verify.py",
    "eval_harness.py",
    "export_skillset.py",
    "office_io.py",
    "package_release.py",
    "release_audit.py",
    "setup_adapter.py",
    "style_check.py",
    "README.md",
})

# 既定で除外する docs/ 配下の開発・配布元ディレクトリ（docs/artifacts/ は standard で同梱対象）
DEFAULT_EXCLUDED_DOCS_DIRS = frozenset({
    "docs/guidelines",
    "docs/templates",
    "docs/examples",
    "docs/process",
    "docs/dist",
})

# 既定で除外する特定相対パスファイル（DADA 本体憲法・版数正本および setup_adapter.py が生成する開発用入口ファイル）
DEFAULT_EXCLUDED_REL_FILES = frozenset({
    ".agents/AGENTS.md",
    ".agents/DADA_VERSION",
    "AGENTS.md",
    "CLAUDE.md",
    ".cursor/rules/dada.mdc",
    ".github/copilot-instructions.md",
})

# 軽量版数同期チェック対象の配布文書相対パス一覧（最大4文書）
VERSION_SYNC_TARGET_RELS: Tuple[str, ...] = (
    "site/index.html",
    "docs/dist/README_DIST.md",
    "docs/dist/manual.md",
    "README.md",
)

# 小文字セマンティックバージョン表記抽出パターン（vX.Y.Z）
SEMVER_LOWER_RE = re.compile(r"v\d+\.\d+\.\d+")

# ルート直下限定で除外する開発用ディレクトリ
DEFAULT_EXCLUDED_ROOT_DIRS = frozenset({
    "tests_template",
    "scratch",
})

# ルート直下限定で除外する開発用文書（配布用 README_DIST.md / LICENSE_DIST.txt へ差し替えるため）
DEFAULT_EXCLUDED_ROOT_FILES = frozenset({
    "README.md",
    "LICENSE",
})

# 全階層で除外する VCS・キャッシュディレクトリ名（Worktree 等の .git ファイル判定にも共用）
DEFAULT_EXCLUDED_DIR_NAMES = frozenset({
    "__pycache__",
    ".git",
})

# 全階層で除外する機密・VCS・OS一時ファイル名（Git Worktree の .git ファイルを含む）
DEFAULT_EXCLUDED_FILE_NAMES = frozenset({
    ".env",
    ".env.local",
    ".DS_Store",
    ".git",
})

# 全階層で除外するコンパイル済みキャッシュ拡張子
DEFAULT_EXCLUDED_SUFFIXES = frozenset({
    ".pyc",
})

# 未署名スクリプト・実行ファイル判定用拡張子集合（--forbid-unsigned-scripts で阻止対象）
UNSIGNED_SCRIPT_SUFFIXES = frozenset({
    ".bat",
    ".ps1",
    ".exe",
})

# --include および --map で明示指定されても誤同梱を拒否する禁止名称集合
FORBIDDEN_INCLUDE_NAMES = frozenset({
    ".env",
    ".env.local",
    ".git",
})

# 有効な配布プリセット名一覧
VALID_PRESETS: Tuple[str, ...] = ("standard", "end-user")

# end-user プリセット時に追加除外するルート直下ファイル・ディレクトリ・docs 配下ディレクトリ
END_USER_EXCLUDED_ROOT_FILES = frozenset({
    ".gitignore",
    ".env.example",
    ".gitattributes",
    ".editorconfig",
})
END_USER_EXCLUDED_ROOT_DIRS = frozenset({
    "tests",
})
END_USER_EXCLUDED_DOCS_DIRS = frozenset({
    "docs/artifacts",
})

# 既定の配布設定ファイル・監査設定ファイル相対パスおよび許可キー集合
DEFAULT_CONFIG_REL = "docs/dist/release_config.json"
DEFAULT_AUDIT_CONFIG_REL = "docs/dist/audit_config.json"
ALLOWED_CONFIG_KEYS = frozenset({
    "_comment",
    "dist_readme",
    "dist_license",
    "output",
    "fixed_output",
    "require_manual",
    "forbid_unsigned_scripts",
    "audit_config",
    "preset",
    "include",
    "exclude",
    "map",
})

# 原子的ZIP生成時に用いる一時ファイル接頭辞（自己巻き込み防止にも使用）
TEMP_ZIP_PREFIX = ".tmp_release_"


class ReleaseValidationError(Exception):
    """
    クラス名：ReleaseValidationError
    概要：配布前提条件違反・禁止対象指定・パストラバーサル・配置衝突など終了コード 1 となる検証エラー。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002) / 互換: UNIT-003
    """


def _safe_print(text: str, stream: Any) -> None:
    """
    関数名：_safe_print
    戻り値：None
    引数：text - 出力文字列 / stream - 出力先ストリーム（sys.stdout / sys.stderr 等）
    関数の概要：cp932 等の非 UTF-8 端末では置換印字でエンコード例外を防ぎ、UTF-8 端末ではそのまま出力する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        safe_text = text.encode(encoding, errors="replace").decode(encoding, errors="replace")
    except (LookupError, UnicodeError):
        safe_text = text.encode("ascii", errors="replace").decode("ascii")
    print(safe_text, file=stream)


def _is_within(target: Path, base: Path) -> bool:
    """
    関数名：_is_within
    戻り値：bool（base 配下であれば True）
    引数：target - 検査対象パス / base - 基準ディレクトリ（resolve 済み）
    関数の概要：Python 3.8 互換で target が base 配下に収まっているかを判定する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    try:
        target.relative_to(base)
        return True
    except ValueError:
        return False


def _validate_rel_spec(raw_rel: str, label: str = "追加同梱パス") -> str:
    """
    関数名：_validate_rel_spec
    戻り値：str（正規化済み POSIX 相対パス）
    引数：raw_rel - ユーザー指定の相対パス文字列 / label - エラー表示ラベル
    関数の概要：絶対パスや '..' パストラバーサルを拒否し POSIX 相対パスへ正規化する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    normalized = raw_rel.replace("\\", "/").strip()
    if not normalized:
        raise ReleaseValidationError(f"空の{label}は指定できません。")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        raise ReleaseValidationError(f"絶対パスは{label}に指定できません: {raw_rel}")
    parts = [p for p in normalized.split("/") if p and p != "."]
    if not parts or any(p == ".." for p in parts):
        raise ReleaseValidationError(f"不正なパス参照（..）は許可されません: {raw_rel}")
    return "/".join(parts)


def _check_forbidden_parts(parts: Sequence[str], original: str) -> None:
    """
    関数名：_check_forbidden_parts
    戻り値：None
    引数：parts - パス構成要素列 / original - 表示用元パス
    関数の概要：機密ファイル・VCS ファイル/ディレクトリ（.env / .env.local / .git）の同梱指定を拒否する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    if any(p in FORBIDDEN_INCLUDE_NAMES for p in parts):
        raise ReleaseValidationError(f"禁止対象（機密・VCS）の同梱は許可されません: {original}")


def parse_map_spec(raw_spec: str) -> Tuple[str, str]:
    """
    関数名：parse_map_spec
    戻り値：Tuple[str, str]（正規化済み (src_rel, dst_rel)）
    引数：raw_spec - 'SRC:DST' 形式のマッピング文字列
    関数の概要：--map 指定を検証・正規化し、絶対パス・パストラバーサル・禁止ファイルを拒否する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-002)
    """
    if not isinstance(raw_spec, str) or raw_spec.count(":") != 1:
        raise ReleaseValidationError(f"--map は 'SRC:DST' 形式で指定してください: {raw_spec}")
    raw_src, raw_dst = raw_spec.split(":", 1)
    src_rel = _validate_rel_spec(raw_src, label="--map 元パス")
    dst_rel = _validate_rel_spec(raw_dst, label="--map 配置先パス")
    _check_forbidden_parts(src_rel.split("/"), raw_spec)
    _check_forbidden_parts(dst_rel.split("/"), raw_spec)
    return src_rel, dst_rel


def load_release_config(
    root: Path,
    config_arg: Optional[str] = None,
    no_config: bool = False,
) -> Dict[str, Any]:
    """
    関数名：load_release_config
    戻り値：Dict[str, Any]（正規化済み設定辞書）
    引数：root - リポジトリルート / config_arg - 明示 --config パス / no_config - 自動読込抑止フラグ
    関数の概要：--config または既定 docs/dist/release_config.json を読み込み、スキーマ・型を検証する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-002)
    """
    if no_config:
        return {}

    if config_arg is not None:
        cand = Path(config_arg)
        cfg_path = cand if cand.is_absolute() else (root / cand)
        if not cfg_path.is_file():
            raise ValueError(f"指定された配布設定ファイルが見つかりません: {cfg_path}")
    else:
        cfg_path = root / DEFAULT_CONFIG_REL
        if not cfg_path.is_file():
            return {}

    try:
        raw_text = cfg_path.read_text(encoding="utf-8-sig")
        parsed = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"配布設定ファイル（{cfg_path}）の読込・解析に失敗しました: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError(f"配布設定ファイル（{cfg_path}）のルートは JSON オブジェクトである必要があります。")

    unknown = sorted(set(parsed.keys()) - ALLOWED_CONFIG_KEYS)
    if unknown:
        raise ValueError(f"配布設定ファイルに未知のキーがあります: {', '.join(unknown)}")

    normalized: Dict[str, Any] = {}
    for str_key in ("dist_readme", "dist_license", "output"):
        if str_key in parsed and parsed[str_key] is not None:
            val = parsed[str_key]
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"配布設定ファイル '{str_key}' は空でない文字列である必要があります。")
            normalized[str_key] = val.strip()

    if "fixed_output" in parsed:
        fixed_val = parsed["fixed_output"]
        if fixed_val is None:
            normalized["fixed_output"] = None
        elif not isinstance(fixed_val, str) or not fixed_val.strip():
            raise ValueError("配布設定ファイル 'fixed_output' は空でない文字列または null である必要があります。")
        else:
            normalized["fixed_output"] = fixed_val.strip()

    if "audit_config" in parsed:
        audit_cfg_val = parsed["audit_config"]
        if audit_cfg_val is None:
            normalized["audit_config"] = None
        elif not isinstance(audit_cfg_val, str) or not audit_cfg_val.strip():
            raise ValueError("配布設定ファイル 'audit_config' は空でない文字列または null である必要があります。")
        else:
            normalized["audit_config"] = audit_cfg_val.strip()

    for bool_key in ("require_manual", "forbid_unsigned_scripts"):
        if bool_key in parsed:
            bool_val = parsed[bool_key]
            if not isinstance(bool_val, bool):
                raise ValueError(f"配布設定ファイル '{bool_key}' は真偽値 (true/false) である必要があります。")
            normalized[bool_key] = bool_val

    if "preset" in parsed and parsed["preset"] is not None:
        preset_val = parsed["preset"]
        if not isinstance(preset_val, str) or preset_val not in VALID_PRESETS:
            raise ValueError(
                f"配布設定ファイル 'preset' は {', '.join(VALID_PRESETS)} のいずれかである必要があります。"
            )
        normalized["preset"] = preset_val

    for list_key in ("include", "exclude"):
        if list_key in parsed and parsed[list_key] is not None:
            raw_list = parsed[list_key]
            if not isinstance(raw_list, list) or not all(isinstance(x, str) for x in raw_list):
                raise ValueError(f"配布設定ファイル '{list_key}' は文字列の配列である必要があります。")
            normalized[list_key] = list(raw_list)

    if "map" in parsed and parsed["map"] is not None:
        raw_map = parsed["map"]
        map_specs: List[str] = []
        if isinstance(raw_map, dict):
            for k, v in raw_map.items():
                if not isinstance(k, str) or not isinstance(v, str):
                    raise ValueError("配布設定ファイル 'map' オブジェクトのキーと値は文字列である必要があります。")
                map_specs.append(f"{k}:{v}")
        elif isinstance(raw_map, list):
            if not all(isinstance(x, str) for x in raw_map):
                raise ValueError("配布設定ファイル 'map' 配列の要素は 'SRC:DST' 文字列である必要があります。")
            map_specs.extend(raw_map)
        else:
            raise ValueError("配布設定ファイル 'map' はオブジェクトまたは文字列配列である必要があります。")
        normalized["map_specs"] = map_specs

    return normalized


def _is_default_excluded(rel_posix: str, parts: Sequence[str], preset: str = "standard") -> bool:
    """
    関数名：_is_default_excluded
    戻り値：bool（既定除外対象であれば True）
    引数：rel_posix - ルートからの POSIX 相対パス / parts - パス要素列 / preset - 配布プリセット名
    関数の概要：確定集合とプリセット定義に基づき、VCS (.git ディレクトリ・ファイル含む) と開発用資産を除外判定する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    if rel_posix in DEFAULT_EXCLUDED_REL_FILES:
        return True
    if any(part in DEFAULT_EXCLUDED_DIR_NAMES for part in parts):
        return True
    filename = parts[-1]
    if filename in DEFAULT_EXCLUDED_FILE_NAMES:
        return True
    if any(filename.endswith(sfx) for sfx in DEFAULT_EXCLUDED_SUFFIXES):
        return True
    if len(parts) == 1 and filename in DEFAULT_EXCLUDED_ROOT_FILES:
        return True
    if parts[0] in DEFAULT_EXCLUDED_ROOT_DIRS:
        return True
    if len(parts) >= 3 and parts[0] == ".agents" and parts[1] == "skills":
        if parts[2] in DEFAULT_EXCLUDED_DADA_SKILLS:
            return True
    if len(parts) == 2 and parts[0] == "tools" and parts[1] in DEFAULT_EXCLUDED_DADA_TOOLS:
        return True
    for doc_dir in DEFAULT_EXCLUDED_DOCS_DIRS:
        if rel_posix == doc_dir or rel_posix.startswith(doc_dir + "/"):
            return True

    if preset == "end-user":
        if len(parts) == 1 and filename in END_USER_EXCLUDED_ROOT_FILES:
            return True
        if parts[0] in END_USER_EXCLUDED_ROOT_DIRS:
            return True
        for doc_dir in END_USER_EXCLUDED_DOCS_DIRS:
            if rel_posix == doc_dir or rel_posix.startswith(doc_dir + "/"):
                return True

    return False


def _matches_exclude_pattern(rel_posix: str, patterns: Sequence[str]) -> bool:
    """
    関数名：_matches_exclude_pattern
    戻り値：bool（いずれかの追加除外パターンに一致すれば True）
    引数：rel_posix - POSIX 相対パス / patterns - fnmatch パターン列
    関数の概要：--exclude 指定パターン（ワイルドカード・ディレクトリ接頭辞）と一致するかを判定する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-002)
    """
    for raw_pat in patterns:
        pat = raw_pat.replace("\\", "/").strip().rstrip("/")
        if not pat:
            continue
        if fnmatch.fnmatch(rel_posix, pat):
            return True
        if rel_posix == pat or rel_posix.startswith(pat + "/"):
            return True
    return False


def _resolve_dist_doc(root_resolved: Path, raw_path: Path, label: str) -> Path:
    """
    関数名：_resolve_dist_doc
    戻り値：Path（検証済みの配布文書実パス）
    引数：root_resolved - resolve済みプロジェクトルート / raw_path - 指定パス / label - エラー表示用ラベル
    関数の概要：配布用文書（README_DIST.md / LICENSE_DIST.txt）の存在・ルート内境界・UTF-8読込を検証する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-002)
    """
    raw_str = raw_path.as_posix()
    if not raw_path.is_absolute():
        parts = [p for p in raw_str.split("/") if p and p != "."]
        if any(p == ".." for p in parts):
            raise ReleaseValidationError(f"{label} に不正なパス参照（..）が含まれています: {raw_path}")
        candidate = root_resolved / raw_path
    else:
        candidate = raw_path

    resolved = candidate.resolve()
    if candidate.is_symlink() and not _is_within(resolved, root_resolved):
        raise ReleaseValidationError(f"{label} がプロジェクトルート外を参照しています: {raw_path}")
    if not resolved.is_file():
        raise ReleaseValidationError(f"必須の配布用文書が見つかりません（{label}）: {candidate}")

    # BOM 有無両対応の UTF-8 で読込可能かを事前検証する
    try:
        resolved.read_text(encoding="utf-8-sig")
    except (UnicodeDecodeError, OSError) as exc:
        raise ReleaseValidationError(f"{label} を UTF-8 として読み込めません ({candidate}): {exc}") from exc
    return resolved


def collect_release_entries(
    root: Path,
    dist_readme: Path,
    dist_license: Path,
    output_zip: Optional[Path] = None,
    extra_includes: Optional[Sequence[str]] = None,
    extra_excludes: Optional[Sequence[str]] = None,
    extra_maps: Optional[Sequence[Tuple[str, str]]] = None,
    preset: str = "standard",
    extra_output_paths: Optional[Sequence[Path]] = None,
) -> Tuple[List[Tuple[Path, str]], int]:
    """
    関数名：collect_release_entries
    戻り値：Tuple[List[Tuple[Path, str]], int]（(実ファイルパス, ZIP内相対パス) の一覧と除外件数）
    引数：
        root - 対象プロジェクトルート
        dist_readme - 配布用 README（ZIP 直下 README.md へリネーム）
        dist_license - 配布用 LICENSE（ZIP 直下 LICENSE へリネーム）
        output_zip - 出力先 ZIP パス（自己巻き込み除外用）
        extra_includes - 既定除外対象から明示追加同梱する相対パス列
        extra_excludes - 追加除外パターン列
        extra_maps - 任意リネーム配置 (src_rel, dst_rel) タプル列
        preset - 配布プリセット ('standard' | 'end-user')
        extra_output_paths - 固定名ZIP等の追加出力先パス列（自己巻き込み除外用）
    関数の概要：DADA 開発用資産・.git ファイルを除外しつつ成果物・リネーム配布文書・--map エントリを収集し検証する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002) / UNIT-008 (REQ-006)
    """
    if preset not in VALID_PRESETS:
        raise ReleaseValidationError(f"不正な配布プリセットです: {preset}")
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"プロジェクトルートが存在しないかディレクトリではありません: {root}")

    root_resolved = root.resolve()
    readme_src = _resolve_dist_doc(root_resolved, dist_readme, "配布用 README")
    license_src = _resolve_dist_doc(root_resolved, dist_license, "配布用 LICENSE")

    excluded_output_paths = set()
    if output_zip is not None:
        excluded_output_paths.add(output_zip.resolve())
    for extra_out in (extra_output_paths or ()):
        if extra_out is not None:
            excluded_output_paths.add(extra_out.resolve())
    excludes_list = list(extra_excludes or [])

    # 0. --map 指定の事前検証・ソース実体解決・重複チェック
    mapped_entries: Dict[str, Path] = {}
    mapped_source_rels: set[str] = set()
    for raw_src, raw_dst in (extra_maps or []):
        src_rel = _validate_rel_spec(raw_src, label="--map 元パス")
        dst_rel = _validate_rel_spec(raw_dst, label="--map 配置先パス")
        _check_forbidden_parts(src_rel.split("/"), f"{raw_src}:{raw_dst}")
        _check_forbidden_parts(dst_rel.split("/"), f"{raw_src}:{raw_dst}")

        if dst_rel in ("README.md", "LICENSE"):
            raise ReleaseValidationError(f"--map 配置先が配布用固定文書（{dst_rel}）と衝突します: {raw_src}:{raw_dst}")

        src_candidate = root_resolved / src_rel
        if not src_candidate.exists() and not src_candidate.is_symlink():
            raise ReleaseValidationError(f"--map 指定元ファイルが存在しません: {src_rel}")
        src_resolved = src_candidate.resolve()
        if not _is_within(src_resolved, root_resolved):
            raise ReleaseValidationError(f"--map 指定元がルート外のシンボリックリンクです: {src_rel}")
        if not src_resolved.is_file():
            raise ReleaseValidationError(f"--map 指定元は通常ファイルである必要があります: {src_rel}")

        if dst_rel in mapped_entries:
            if mapped_entries[dst_rel] == src_resolved:
                # 設定 JSON と CLI の双方で同一 (src, dst) を指定した場合は冪等重複として許容する
                continue
            raise ReleaseValidationError(f"--map 配置先が重複しています: {dst_rel}")

        mapped_entries[dst_rel] = src_resolved
        mapped_source_rels.add(src_rel)

    # 1. 追加同梱指定 (--include) の検証と対象ファイル展開
    forced_include_map: Dict[str, Path] = {}
    for raw_inc in (extra_includes or []):
        rel_inc = _validate_rel_spec(raw_inc)
        inc_parts = rel_inc.split("/")
        _check_forbidden_parts(inc_parts, raw_inc)

        target_path = root_resolved / rel_inc
        if not target_path.exists() and not target_path.is_symlink():
            raise ReleaseValidationError(f"--include 指定パスが存在しません: {raw_inc}")

        target_resolved = target_path.resolve()
        if not _is_within(target_resolved, root_resolved):
            raise ReleaseValidationError(f"--include 指定がルート外のシンボリックリンクです: {raw_inc}")

        if target_resolved.is_file():
            forced_include_map[rel_inc] = target_resolved
        elif target_resolved.is_dir():
            for dirpath, dirnames, filenames in os.walk(target_resolved, followlinks=False):
                dp = Path(dirpath)
                kept_dirs: List[str] = []
                for dname in dirnames:
                    d_full = dp / dname
                    if d_full.is_symlink() and not _is_within(d_full.resolve(), root_resolved):
                        raise ReleaseValidationError(f"ルート外へ向くシンボリックリンクを検出しました: {d_full}")
                    if dname in DEFAULT_EXCLUDED_DIR_NAMES:
                        continue
                    kept_dirs.append(dname)
                dirnames[:] = kept_dirs
                for fname in filenames:
                    f_full = dp / fname
                    f_res = f_full.resolve()
                    if f_full.is_symlink() and not _is_within(f_res, root_resolved):
                        raise ReleaseValidationError(f"ルート外へ向くシンボリックリンクを検出しました: {f_full}")
                    if fname in DEFAULT_EXCLUDED_FILE_NAMES or any(fname.endswith(s) for s in DEFAULT_EXCLUDED_SUFFIXES):
                        continue
                    f_rel = f_full.relative_to(root_resolved).as_posix()
                    forced_include_map[f_rel] = f_res

    # 2. プロジェクトルートの走査（シンボリックリンク安全性・自己巻き込み・既定除外・追加除外）
    collected: Dict[str, Path] = {}
    excluded_count = 0

    for dirpath, dirnames, filenames in os.walk(root_resolved, followlinks=False):
        dp = Path(dirpath)
        for dname in dirnames:
            d_full = dp / dname
            if d_full.is_symlink() and not _is_within(d_full.resolve(), root_resolved):
                raise ReleaseValidationError(f"ルート外へ向くシンボリックリンクを検出しました: {d_full}")

        for fname in filenames:
            f_full = dp / fname
            f_res = f_full.resolve()
            if f_full.is_symlink() and not _is_within(f_res, root_resolved):
                raise ReleaseValidationError(f"ルート外へ向くシンボリックリンクを検出しました: {f_full}")

            # 出力先 ZIP（バージョン付・固定名）自身および一時ファイルは収集カウントから完全にスキップ（自己巻き込み防止）
            if f_res in excluded_output_paths:
                continue
            if fname.startswith(TEMP_ZIP_PREFIX) and fname.endswith(".zip"):
                continue

            # 配布元ドキュメント実体自体は元パスでは同梱せず、後段で ZIP 直下へリネーム格納する
            if f_res == readme_src or f_res == license_src:
                excluded_count += 1
                continue

            rel_posix = f_full.relative_to(root_resolved).as_posix()
            parts = rel_posix.split("/")

            # --map 元ファイル自体は元の相対パスでは格納しない
            if rel_posix in mapped_source_rels:
                excluded_count += 1
                continue

            if _matches_exclude_pattern(rel_posix, excludes_list):
                excluded_count += 1
                continue

            if rel_posix in forced_include_map:
                collected[rel_posix] = f_res
                continue

            if _is_default_excluded(rel_posix, parts, preset=preset):
                excluded_count += 1
                continue

            collected[rel_posix] = f_res

    # 3. 追加同梱指定でまだ未登録のルート内相対パスを補完
    for rel_inc, inc_res in forced_include_map.items():
        if rel_inc in mapped_source_rels:
            continue
        if _matches_exclude_pattern(rel_inc, excludes_list):
            continue
        if inc_res in excluded_output_paths:
            continue
        collected.setdefault(rel_inc, inc_res)

    # 4. --map 配置先と通常収集エントリの衝突検証
    for dst_rel in mapped_entries:
        if dst_rel in collected:
            raise ReleaseValidationError(f"--map 配置先が既存ファイルと衝突しています: {dst_rel}")

    # 5. リネーム対象の配布用文書以外に本体成果物が 0 件ならエラーとする
    if not collected and not mapped_entries:
        raise ReleaseValidationError("除外適用後の配布対象成果物が 0 件のため、配布 ZIP を生成できません。")

    entries: List[Tuple[Path, str]] = [
        (src_path, rel_posix) for rel_posix, src_path in sorted(collected.items(), key=lambda kv: kv[0])
    ]
    for dst_rel, src_res in sorted(mapped_entries.items(), key=lambda kv: kv[0]):
        entries.append((src_res, dst_rel))
    entries.append((readme_src, "README.md"))
    entries.append((license_src, "LICENSE"))
    entries.sort(key=lambda item: item[1])
    return entries, excluded_count


def _validate_manual_pdf(entries: Sequence[Tuple[Path, str]]) -> None:
    """
    関数名：_validate_manual_pdf
    戻り値：None
    引数：entries - (実ファイルパス, ZIP内相対パス) の列
    関数の概要：ZIP 直下に利用者向けマニュアルPDF (*.pdf) が1件以上含まれているかを検証する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-006)
    """
    # ZIP 直下（ディレクトリ区切り '/' を含まない）に拡張子 .pdf が存在するか確認する
    has_root_pdf = any(
        "/" not in arcname and arcname.lower().endswith(".pdf")
        for _, arcname in entries
    )
    if not has_root_pdf:
        raise ReleaseValidationError(
            "ZIP 直下に利用者向けマニュアルPDF (*.pdf) が見つかりません。"
            "ZIP 直下へマニュアルPDFを配置または --map で配置してから再実行してください。"
        )


def _check_unsigned_scripts(entries: Sequence[Tuple[Path, str]], forbid: bool) -> List[str]:
    """
    関数名：_check_unsigned_scripts
    戻り値：List[str]（検出された未署名スクリプト・実行ファイルの ZIP 内相対パス一覧）
    引数：entries - (実ファイルパス, ZIP内相対パス) の列 / forbid - True 時は終了コード 1 相当で拒否
    関数の概要：同梱候補に含まれる .bat / .ps1 / .exe ファイルを検出し、禁止時は拒否、未指定時は警告出力する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-006)
    """
    found = [
        arcname
        for src_path, arcname in entries
        if (
            Path(arcname).suffix.lower() in UNSIGNED_SCRIPT_SUFFIXES
            or src_path.suffix.lower() in UNSIGNED_SCRIPT_SUFFIXES
        )
    ]
    if found:
        listed = ", ".join(found)
        if forbid:
            raise ReleaseValidationError(
                f"未署名スクリプト・実行ファイル (.bat/.ps1/.exe) の同梱は禁止されています: {listed}"
            )
        _safe_print(
            f"[WARN] 未署名スクリプト・実行ファイル (.bat/.ps1/.exe) が同梱候補に含まれています: {listed}",
            sys.stderr,
        )
    return found


def _check_gitignore_dist_trap(root_path: Path) -> Optional[str]:
    """
    関数名：_check_gitignore_dist_trap
    戻り値：Optional[str]（先頭スラッシュなし dist / dist/ の誤除外検知時は警告文、問題なければ None）
    引数：root_path - 対象プロジェクトルート
    関数の概要：.gitignore 内に先頭 / なしの dist または dist/ 行があり、かつ !docs/dist/ 打ち消しがない場合に警告文を返す。
    対応機能ID（トレーサビリティ）：v7.3.2 UNIT-001 (REQ-003)
    """
    gitignore_path = root_path / ".gitignore"
    if not gitignore_path.is_file():
        return None
    try:
        raw_text = gitignore_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None

    has_bad_dist = False
    has_docs_dist_negation = False
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line in ("dist", "dist/"):
            has_bad_dist = True
        elif line in ("!docs/dist", "!docs/dist/", "!docs/dist/**", "!/docs/dist", "!/docs/dist/", "!/docs/dist/**"):
            has_docs_dist_negation = True
    if has_bad_dist and not has_docs_dist_negation:
        return (
            ".gitignore に先頭スラッシュなしの 'dist/'（または 'dist'）が記載されており、"
            "docs/dist/ まで Git 無視されます。'/dist/' へ修正してください。"
        )
    return None


def _resolve_audit_config_path(
    root_path: Path,
    cli_arg: Optional[str],
    cfg_val: Optional[str],
) -> Optional[Path]:
    """
    関数名：_resolve_audit_config_path
    戻り値：Optional[Path]（使用する監査設定 JSON パス。未使用時は None）
    引数：root_path - プロジェクトルート / cli_arg - --audit-config 指定値 / cfg_val - release_config.json の値
    関数の概要：明示指定 → release_config.json → docs/dist/audit_config.json 自動読込の順で監査設定を解決する。
    対応機能ID（トレーサビリティ）：v7.3.2 UNIT-001 (REQ-001)
    """
    if cli_arg is not None:
        if not cli_arg.strip():
            raise ValueError("--audit-config に空のパスは指定できません。")
        cand = Path(cli_arg.strip())
        resolved = cand if cand.is_absolute() else (root_path / cand)
        if not resolved.is_file():
            raise ValueError(f"指定された監査設定ファイルが見つかりません: {cli_arg}")
        return resolved

    if cfg_val is not None:
        cand = Path(cfg_val)
        resolved = cand if cand.is_absolute() else (root_path / cand)
        if not resolved.is_file():
            raise ValueError(f"配布設定ファイル 'audit_config' で指定された監査設定ファイルが見つかりません: {cfg_val}")
        return resolved

    auto_cfg = root_path / DEFAULT_AUDIT_CONFIG_REL
    if auto_cfg.is_file():
        return auto_cfg
    return None


def _run_release_audit(root_path: Path, audit_config_path: Optional[Path] = None) -> None:
    """
    関数名：_run_release_audit
    戻り値：None
    引数：root_path - 監査対象プロジェクトルート / audit_config_path - 監査設定 JSON パス（任意）
    関数の概要：UNIT-007 (release_audit.audit_repository) を呼び出し、違反検知時は ZIP 生成を中止する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-006) / v7.3.2: UNIT-001 (REQ-001)
    """
    if release_audit is None:
        raise ValueError("release_audit モジュールを読み込めないため --audit を実行できません。")

    try:
        audit_result = release_audit.audit_repository(
            root_path,
            scope="all",
            config_path=audit_config_path,
        )
    except Exception as exc:
        if type(exc).__name__ == "AuditInputError":
            raise ValueError(str(exc)) from exc
        raise

    if not audit_result.get("passed", False):
        findings = audit_result.get("findings", [])
        # 生機密値を露出させないよう、パスと種別詳細のみ要約する
        preview_items = [
            f"{item.get('path', '?')} ({item.get('detail', item.get('category', 'violation'))})"
            for item in findings[:5]
        ]
        more_count = len(findings) - len(preview_items)
        more_suffix = f" ほか {more_count} 件" if more_count > 0 else ""
        raise ReleaseValidationError(
            f"release_audit により {len(findings)} 件の違反を検知したため ZIP 生成を中止しました: "
            f"{'; '.join(preview_items)}{more_suffix}"
        )


def _compute_sha256(file_path: Path) -> str:
    """
    関数名：_compute_sha256
    戻り値：str（64桁小文字16進 SHA-256 ダイジェスト）
    引数：file_path - ハッシュ算出対象ファイルパス
    関数の概要：生成済み配布 ZIP ファイルの SHA-256 ハッシュを算出する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-006)
    """
    digest = hashlib.sha256()
    with file_path.open("rb") as fp:
        while True:
            chunk = fp.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _copy_file_atomic(src_path: Path, dst_path: Path) -> None:
    """
    関数名：_copy_file_atomic
    戻り値：None
    引数：src_path - コピー元ZIPパス / dst_path - コピー先固定名ZIPパス
    関数の概要：一時ファイル経由の原子的置換により、元ZIPと同一 SHA-256 内容の固定名ZIPを出力する。
    対応機能ID（トレーサビリティ）：UNIT-008 (REQ-006)
    """
    if src_path.resolve() == dst_path.resolve():
        return
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dst_path.parent / f"{TEMP_ZIP_PREFIX}{os.getpid()}_{uuid.uuid4().hex[:8]}.zip"
    try:
        shutil.copyfile(str(src_path), str(tmp_path))
        os.replace(str(tmp_path), str(dst_path))
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _check_version_sync_warnings(
    root: Path,
    out_zip: Path,
    cfg: Dict[str, Any],
) -> List[str]:
    """
    関数名：_check_version_sync_warnings
    戻り値：List[str]（警告メッセージ一覧。不一致なし・対象外時は空リスト）
    引数：root - リポジトリルート / out_zip - 出力ZIPパス / cfg - 設定辞書
    関数の概要：
        out_zip.name を優先し、非含有時のみ cfg.get("output") ファイル名から小文字 vX.Y.Z を抽出する。
        抽出成功時のみ対象 4 文書（site/index.html, docs/dist/README_DIST.md, docs/dist/manual.md, README.md）を走査し、
        最新版数が 1 回も含まれず別の vX.Y.Z が含まれる文書にのみ軽量警告を返す。
        UTF-8 読込不能ファイルは例外停止せずスキップする。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-009)
    """
    target_ver: Optional[str] = None
    m_out = SEMVER_LOWER_RE.search(out_zip.name)
    if m_out:
        target_ver = m_out.group(0)
    elif cfg.get("output"):
        m_cfg = SEMVER_LOWER_RE.search(Path(str(cfg["output"])).name)
        if m_cfg:
            target_ver = m_cfg.group(0)

    if not target_ver:
        return []

    warnings: List[str] = []
    for rel in VERSION_SYNC_TARGET_RELS:
        fpath = root / rel
        if not fpath.is_file():
            continue
        try:
            content = fpath.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        found_versions = set(SEMVER_LOWER_RE.findall(content))
        if not found_versions or target_ver in found_versions:
            continue
        old_list = ", ".join(sorted(found_versions))
        warnings.append(
            f"配布文書の版数同期確認: {rel} に {target_ver} が見当たらず旧版数 ({old_list}) のみが含まれています。"
        )
    return warnings


def build_release_zip(entries: Sequence[Tuple[Path, str]], output_zip: Path) -> None:
    """
    関数名：build_release_zip
    戻り値：None
    引数：entries - (実ファイルパス, ZIP内相対パス) の列 / output_zip - 出力先 ZIP パス
    関数の概要：一時ファイルへ ZIP を書き込み完了後に原子的置換し、失敗時は一時ファイルを確実削除する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_zip.parent / f"{TEMP_ZIP_PREFIX}{os.getpid()}_{uuid.uuid4().hex[:8]}.zip"
    try:
        with zipfile.ZipFile(str(tmp_path), "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for src_path, arcname in entries:
                zf.write(str(src_path), arcname=arcname)
        os.replace(str(tmp_path), str(output_zip))
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def build_parser() -> argparse.ArgumentParser:
    """
    関数名：build_parser
    戻り値：argparse.ArgumentParser
    引数：なし
    関数の概要：SW205 5.1 節で定義した配布 ZIP 生成 CLI の引数パーサを構築する。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002)
    """
    parser = argparse.ArgumentParser(
        description="DADA開発用資産・.gitファイルを除外し、配布用文書や任意マッピングを同梱した配布 ZIP を生成する。"
    )
    parser.add_argument("--root", default=".", help="配布対象プロジェクトのルートディレクトリ（既定: .）")
    parser.add_argument(
        "--output",
        default=None,
        help="出力先 ZIP パス（既定: dist/<root_name>_release.zip）",
    )
    parser.add_argument(
        "--fixed-output",
        default=None,
        help="バージョン付 ZIP と同一内容（同一 SHA-256）を同時出力する固定名 ZIP パス",
    )
    parser.add_argument(
        "--require-manual",
        action="store_true",
        default=False,
        help="ZIP 直下に利用者向けマニュアルPDF (*.pdf) が1件以上含まれることを必須検証する",
    )
    parser.add_argument(
        "--forbid-unsigned-scripts",
        action="store_true",
        default=False,
        help="同梱候補に .bat / .ps1 / .exe が含まれる場合に ZIP 生成を拒否する",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        default=False,
        help="ZIP 生成前に release_audit.audit_repository による安全監査を実行する",
    )
    parser.add_argument(
        "--audit-config",
        default=None,
        help="release_audit.py へ渡す監査設定 JSON パス（未指定時は docs/dist/audit_config.json を自動読込）",
    )
    parser.add_argument(
        "--dist-readme",
        default=None,
        help="ZIP 直下 README.md として同梱する配布用案内文書（既定: docs/dist/README_DIST.md）",
    )
    parser.add_argument(
        "--dist-license",
        default=None,
        help="ZIP 直下 LICENSE として同梱する配布用ライセンス文書（既定: docs/dist/LICENSE_DIST.txt）",
    )
    parser.add_argument(
        "--include",
        action="append",
        default=[],
        help="既定除外対象から追加同梱する相対パス（複数指定可。ただし .env / .env.local / .git は禁止）",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="追加で除外する相対パスまたは fnmatch パターン（複数指定可）",
    )
    parser.add_argument(
        "--map",
        action="append",
        default=[],
        help="指定ファイルを任意パスへリネーム配置する（形式: SRC:DST、複数指定可）",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="配布設定 JSON パス（未指定時は docs/dist/release_config.json が存在すれば自動読込）",
    )
    parser.add_argument(
        "--no-config",
        action="store_true",
        help="既定パス docs/dist/release_config.json の自動読込を抑止する",
    )
    parser.add_argument(
        "--preset",
        default=None,
        choices=list(VALID_PRESETS),
        help="配布プリセット（standard / end-user。既定: standard）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="ZIP を生成せずに同梱予定ファイル一覧と末尾 1 行要約を表示する",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="詳細一覧出力を抑止し、1 行要約のみを標準出力へ印字する",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    関数名：main
    戻り値：int（終了コード 0=成功 / 1=検証エラー / 2=実行・引数・設定エラー）
    引数：argv - コマンドライン引数リスト（省略時は sys.argv[1:]）
    関数の概要：設定読込・検証・収集・ZIP出力および要約表示を行う。
    対応機能ID（トレーサビリティ）：UNIT-001 (REQ-001, REQ-002) / UNIT-008 (REQ-006)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = int(exc.code) if exc.code is not None else 2
        return 0 if code == 0 else 2

    root_path = Path(args.root)
    if not root_path.exists() or not root_path.is_dir():
        _safe_print(f"[ERROR] プロジェクトルートが存在しないかディレクトリではありません: {root_path}", sys.stderr)
        return 2

    try:
        # 1. 設定 JSON 読込と CLI 指定値優先によるパラメータ解決
        cfg = load_release_config(root_path, config_arg=args.config, no_config=args.no_config)
        dist_readme_str = args.dist_readme or cfg.get("dist_readme") or "docs/dist/README_DIST.md"
        dist_license_str = args.dist_license or cfg.get("dist_license") or "docs/dist/LICENSE_DIST.txt"
        preset = args.preset or cfg.get("preset") or "standard"
        require_manual = bool(args.require_manual or cfg.get("require_manual", False))
        forbid_unsigned = bool(args.forbid_unsigned_scripts or cfg.get("forbid_unsigned_scripts", False))

        if args.output:
            out_zip = Path(args.output)
        elif cfg.get("output"):
            cfg_out = Path(cfg["output"])
            out_zip = cfg_out if cfg_out.is_absolute() else (root_path / cfg_out)
        else:
            resolved_name = root_path.resolve().name if root_path.exists() else (root_path.name or "release")
            out_zip = root_path / "dist" / f"{resolved_name}_release.zip"

        if args.fixed_output is not None:
            if not args.fixed_output.strip():
                raise ValueError("--fixed-output に空のパスは指定できません。")
            fixed_zip: Optional[Path] = Path(args.fixed_output.strip())
        elif cfg.get("fixed_output"):
            cfg_fixed = Path(cfg["fixed_output"])
            fixed_zip = cfg_fixed if cfg_fixed.is_absolute() else (root_path / cfg_fixed)
        else:
            fixed_zip = None

        combined_includes = list(cfg.get("include", [])) + list(args.include)
        combined_excludes = list(cfg.get("exclude", [])) + list(args.exclude)
        raw_maps = list(cfg.get("map_specs", [])) + list(args.map)
        parsed_maps = [parse_map_spec(spec) for spec in raw_maps]

        # 2. 同梱エントリ収集と各種事前検証（失敗時は ZIP 未生成で終了コード 1）
        entries, excluded_cnt = collect_release_entries(
            root=root_path,
            dist_readme=Path(dist_readme_str),
            dist_license=Path(dist_license_str),
            output_zip=out_zip,
            extra_includes=combined_includes,
            extra_excludes=combined_excludes,
            extra_maps=parsed_maps,
            preset=preset,
            extra_output_paths=[fixed_zip] if fixed_zip is not None else None,
        )

        if require_manual:
            _validate_manual_pdf(entries)

        _check_unsigned_scripts(entries, forbid=forbid_unsigned)

        # .gitignore 誤除外（dist/）の検査：通常実行は [WARN]、--audit 時は終了コード 1 で停止する
        gitignore_warn = _check_gitignore_dist_trap(root_path)
        if gitignore_warn:
            if args.audit:
                raise ReleaseValidationError(gitignore_warn)
            _safe_print(f"[WARN] {gitignore_warn}", sys.stderr)

        if args.audit:
            audit_cfg_path = _resolve_audit_config_path(
                root_path,
                cli_arg=args.audit_config,
                cfg_val=cfg.get("audit_config"),
            )
            _run_release_audit(root_path, audit_config_path=audit_cfg_path)
        elif args.audit_config is not None:
            # --audit 未指定でも明示指定された --audit-config の存在を事前検証する
            _resolve_audit_config_path(root_path, cli_arg=args.audit_config, cfg_val=None)

        # 配布文書間の軽量版数同期チェック（警告のみ、終了コードは変更しない）
        for ver_warn in _check_version_sync_warnings(root_path, out_zip, cfg):
            _safe_print(f"[WARN] {ver_warn}", sys.stderr)

        # 3. ドライラン表示または原子的 ZIP 生成・固定名 ZIP 同時出力
        sha256_hex: Optional[str] = None
        if args.dry_run:
            if not args.summary:
                for _, arcname in entries:
                    _safe_print(f"INCLUDE: {arcname}", sys.stdout)
            mode_label = "dry-run"
        else:
            build_release_zip(entries, out_zip)
            sha256_hex = _compute_sha256(out_zip)
            if fixed_zip is not None:
                _copy_file_atomic(out_zip, fixed_zip)
            mode_label = "build"

        # 4. 1行要約の出力（SHA-256 および fixed_output を含む）
        summary_parts = [
            "PACKAGE-RELEASE: OK",
            f"mode={mode_label}",
            f"included={len(entries)}",
            f"excluded={excluded_cnt}",
            f"output={out_zip.as_posix()}",
            f"fixed_output={fixed_zip.as_posix() if fixed_zip is not None else 'none'}",
        ]
        if sha256_hex is not None:
            summary_parts.append(f"sha256={sha256_hex}")
        summary_line = " | ".join(summary_parts)
        _safe_print(summary_line, sys.stdout)
        return 0

    except ReleaseValidationError as exc:
        _safe_print(f"[ERROR] {exc}", sys.stderr)
        return 1
    except (FileNotFoundError, OSError, ValueError) as exc:
        _safe_print(f"[ERROR] {exc}", sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
