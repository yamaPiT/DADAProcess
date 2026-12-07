#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/package_release.py
バージョン番号：1.0.0
作成日：2026-12-06
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAProcess 開発リポジトリから DADA 開発用資産・機密・一時ファイルを除外し、
    配布用案内文書（docs/dist/README_DIST.md）およびライセンス文書
    （docs/dist/LICENSE_DIST.txt）を ZIP 直下（README.md / LICENSE）へリネーム同梱した
    クリーンなエンドユーザー配布用 ZIP アーカイブを生成する汎用 CLI ツール。
対応機能ID（トレーサビリティ）：
    UNIT-003 (REQ-003)

終了コード：
    0 = 成功（ZIP 生成またはドライラン完了）
    1 = 検証・前提条件失敗（配布文書不在、成果物0件、禁止ファイル指定、パストラバーサル等）
    2 = 実行エラー（ルートディレクトリ不在、引数不正、ファイル書き込み失敗）
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import sys
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# 定数定義（SW105 表3・SW205 6章準拠の除外・保護確定集合）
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

# 既定で除外する DADA 標準ツール 14 ファイル（tools/<name>）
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
    "export_skillset.py",
    "office_io.py",
    "package_release.py",
    "style_check.py",
    "README.md",
})

# 既定で除外する docs/ 配下の開発・配布元ディレクトリ（docs/artifacts/ は同梱対象）
DEFAULT_EXCLUDED_DOCS_DIRS = frozenset({
    "docs/guidelines",
    "docs/templates",
    "docs/examples",
    "docs/process",
    "docs/dist",
})

# 既定で除外する特定相対パスファイル
DEFAULT_EXCLUDED_REL_FILES = frozenset({
    ".agents/AGENTS.md",
})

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

# 全階層で除外する VCS・キャッシュディレクトリ名
DEFAULT_EXCLUDED_DIR_NAMES = frozenset({
    "__pycache__",
    ".git",
})

# 全階層で除外する機密・OS一時ファイル名
DEFAULT_EXCLUDED_FILE_NAMES = frozenset({
    ".env",
    ".env.local",
    ".DS_Store",
})

# 全階層で除外するコンパイル済みキャッシュ拡張子
DEFAULT_EXCLUDED_SUFFIXES = frozenset({
    ".pyc",
})

# --include で明示指定されても誤同梱を拒否する禁止名称集合
FORBIDDEN_INCLUDE_NAMES = frozenset({
    ".env",
    ".env.local",
    ".git",
})

# 原子的ZIP生成時に用いる一時ファイル接頭辞（自己巻き込み防止にも使用）
TEMP_ZIP_PREFIX = ".tmp_release_"


class ReleaseValidationError(Exception):
    """
    クラス名：ReleaseValidationError
    概要：配布前提条件違反・禁止対象指定・パストラバーサル検出など終了コード 1 となる検証エラー。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """


def _safe_print(text: str, stream: Any) -> None:
    """
    関数名：_safe_print
    戻り値：None
    引数：text - 出力文字列 / stream - 出力先ストリーム（sys.stdout / sys.stderr 等）
    関数の概要：cp932 等の非 UTF-8 端末では置換印字でエンコード例外を防ぎ、UTF-8 端末ではそのまま出力する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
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
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    try:
        target.relative_to(base)
        return True
    except ValueError:
        return False


def _validate_rel_spec(raw_rel: str) -> str:
    """
    関数名：_validate_rel_spec
    戻り値：str（正規化済み POSIX 相対パス）
    引数：raw_rel - ユーザー指定の相対パス文字列
    関数の概要：絶対パスや '..' パストラバーサルを拒否し POSIX 相対パスへ正規化する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    normalized = raw_rel.replace("\\", "/").strip()
    if not normalized:
        raise ReleaseValidationError("空の追加同梱パスは指定できません。")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        raise ReleaseValidationError(f"絶対パスは --include に指定できません: {raw_rel}")
    parts = [p for p in normalized.split("/") if p and p != "."]
    if not parts or any(p == ".." for p in parts):
        raise ReleaseValidationError(f"不正なパス参照（..）は許可されません: {raw_rel}")
    return "/".join(parts)


def _check_forbidden_parts(parts: Sequence[str], original: str) -> None:
    """
    関数名：_check_forbidden_parts
    戻り値：None
    引数：parts - パス構成要素列 / original - 表示用元パス
    関数の概要：機密ファイル・VCS ディレクトリ（.env / .env.local / .git）の同梱指定を拒否する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    if any(p in FORBIDDEN_INCLUDE_NAMES for p in parts):
        raise ReleaseValidationError(f"禁止対象（機密・VCS）の同梱は許可されません: {original}")


def _is_default_excluded(rel_posix: str, parts: Sequence[str]) -> bool:
    """
    関数名：_is_default_excluded
    戻り値：bool（既定除外対象であれば True）
    引数：rel_posix - ルートからの POSIX 相対パス / parts - パス要素列
    関数の概要：SW105 表3 および SW205 6章の確定集合に基づき既定除外対象かを判定する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    if rel_posix in DEFAULT_EXCLUDED_REL_FILES:
        return True
    if any(part in DEFAULT_EXCLUDED_DIR_NAMES for part in parts[:-1]):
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
    return False


def _matches_exclude_pattern(rel_posix: str, patterns: Sequence[str]) -> bool:
    """
    関数名：_matches_exclude_pattern
    戻り値：bool（いずれかの追加除外パターンに一致すれば True）
    引数：rel_posix - POSIX 相対パス / patterns - fnmatch パターン列
    関数の概要：--exclude 指定パターン（ワイルドカード・ディレクトリ接頭辞）と一致するかを判定する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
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
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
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
    関数の概要：DADA 開発用資産を除外しつつ成果物とリネーム配布文書を収集し、安全性を検証する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"プロジェクトルートが存在しないかディレクトリではありません: {root}")

    root_resolved = root.resolve()
    readme_src = _resolve_dist_doc(root_resolved, dist_readme, "配布用 README")
    license_src = _resolve_dist_doc(root_resolved, dist_license, "配布用 LICENSE")

    out_resolved = output_zip.resolve() if output_zip is not None else None
    excludes_list = list(extra_excludes or [])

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

            # 出力先 ZIP 自身および一時ファイルは収集カウントから完全にスキップ（自己巻き込み防止）
            if out_resolved is not None and f_res == out_resolved:
                continue
            if fname.startswith(TEMP_ZIP_PREFIX) and fname.endswith(".zip"):
                continue

            # 配布元ドキュメント実体自体は元パスでは同梱せず、後段で ZIP 直下へリネーム格納する
            if f_res == readme_src or f_res == license_src:
                excluded_count += 1
                continue

            rel_posix = f_full.relative_to(root_resolved).as_posix()
            parts = rel_posix.split("/")

            if _matches_exclude_pattern(rel_posix, excludes_list):
                excluded_count += 1
                continue

            if rel_posix in forced_include_map:
                collected[rel_posix] = f_res
                continue

            if _is_default_excluded(rel_posix, parts):
                excluded_count += 1
                continue

            collected[rel_posix] = f_res

    # 3. 追加同梱指定でまだ未登録のルート内相対パスを補完
    for rel_inc, inc_res in forced_include_map.items():
        if _matches_exclude_pattern(rel_inc, excludes_list):
            continue
        if out_resolved is not None and inc_res == out_resolved:
            continue
        collected.setdefault(rel_inc, inc_res)

    # 4. リネーム対象の配布用文書以外に本体成果物が 0 件ならエラーとする
    if not collected:
        raise ReleaseValidationError("除外適用後の配布対象成果物が 0 件のため、配布 ZIP を生成できません。")

    entries: List[Tuple[Path, str]] = [
        (src_path, rel_posix) for rel_posix, src_path in sorted(collected.items(), key=lambda kv: kv[0])
    ]
    entries.append((readme_src, "README.md"))
    entries.append((license_src, "LICENSE"))
    entries.sort(key=lambda item: item[1])
    return entries, excluded_count


def build_release_zip(entries: Sequence[Tuple[Path, str]], output_zip: Path) -> None:
    """
    関数名：build_release_zip
    戻り値：None
    引数：entries - (実ファイルパス, ZIP内相対パス) の列 / output_zip - 出力先 ZIP パス
    関数の概要：一時ファイルへ ZIP を書き込み完了後に原子的置換し、失敗時は一時ファイルを確実削除する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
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
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    parser = argparse.ArgumentParser(
        description="DADA開発用資産を除外し、配布用 README/LICENSE を直下へリネーム同梱した配布 ZIP を生成する。"
    )
    parser.add_argument("--root", default=".", help="配布対象プロジェクトのルートディレクトリ（既定: .）")
    parser.add_argument("--output", default=None, help="出力先 ZIP パス（既定: dist/<root_name>_release.zip）")
    parser.add_argument(
        "--dist-readme",
        default="docs/dist/README_DIST.md",
        help="ZIP 直下 README.md として同梱する配布用案内文書（既定: docs/dist/README_DIST.md）",
    )
    parser.add_argument(
        "--dist-license",
        default="docs/dist/LICENSE_DIST.txt",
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
    戻り値：int（終了コード 0=成功 / 1=検証エラー / 2=実行・引数エラー）
    引数：argv - コマンドライン引数リスト（省略時は sys.argv[1:]）
    関数の概要：配布 ZIP 生成 CLI のエントリポイント。検証・収集・ZIP出力および要約表示を行う。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-003)
    """
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = int(exc.code) if exc.code is not None else 2
        return 0 if code == 0 else 2

    root_path = Path(args.root)
    if args.output:
        out_zip = Path(args.output)
    else:
        resolved_name = root_path.resolve().name if root_path.exists() else (root_path.name or "release")
        out_zip = root_path / "dist" / f"{resolved_name}_release.zip"

    try:
        entries, excluded_cnt = collect_release_entries(
            root=root_path,
            dist_readme=Path(args.dist_readme),
            dist_license=Path(args.dist_license),
            output_zip=out_zip,
            extra_includes=args.include,
            extra_excludes=args.exclude,
        )

        if args.dry_run:
            if not args.summary:
                for _, arcname in entries:
                    _safe_print(f"INCLUDE: {arcname}", sys.stdout)
            mode_label = "dry-run"
        else:
            build_release_zip(entries, out_zip)
            mode_label = "build"

        summary_line = (
            f"PACKAGE-RELEASE: OK | mode={mode_label} | "
            f"included={len(entries)} | excluded={excluded_cnt} | output={out_zip.as_posix()}"
        )
        _safe_print(summary_line, sys.stdout)
        return 0

    except ReleaseValidationError as exc:
        _safe_print(f"[ERROR] {exc}", sys.stderr)
        return 1
    except (FileNotFoundError, OSError) as exc:
        _safe_print(f"[ERROR] {exc}", sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
