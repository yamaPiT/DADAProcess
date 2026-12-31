#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tools/dada_check.py
バージョン番号：1.1.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADA Process 機械チェッカ (dada_check.py)。
    AIエージェントが推論で行うと取りこぼしやすい機械的な検証（ID対応、文書リント、
    コード照合、Skip構文7種検知、REV101/BUG101 4形式ID・状態集合・High判定、
    SWP6 総合テスト報告書および Conditional Pass 判定）を決定論的に実行する。
対応機能ID（トレーサビリティ）：
    UNIT-003 (REQ-002, REQ-003) / 既存: UNIT-008 (REQ-006), UNIT-005 (REQ-005) / v7.3.4: UNIT-002 (REQ-001, REQ-002, REQ-003, REQ-004) / v7.3.6: UNIT-010 (REQ-009), UNIT-020 (REQ-019)

前提:
    Python 3.8 以降の標準ライブラリのみ。外部依存なし。

使い方:
    python tools/dada_check.py all        # 全チェック（推奨。report は含まない）
    python tools/dada_check.py trace      # ID対応（REQ↔TC↔UNIT）のみ
    python tools/dada_check.py lint       # 文書の書き方（曖昧語・空欄等）のみ
    python tools/dada_check.py code       # ソースコードとの照合のみ
    python tools/dada_check.py status     # REV101/BUG101 の未解決件数のみ
    python tools/dada_check.py report     # 総合テスト報告書（SWP6 5〜6章）の完成。Phase 4ゲート前のみ

    オプション:
      --root <path>   リポジトリルート（既定: 本スクリプトの親ディレクトリの親）
      --open-only     status 指定時に解決済み行を除外し未解決行のみを出力する
      --summary       サマリ1行のみ出力する
      --no-report     docs/process/check_report.md を書き出さない

終了コード:
    0 = High指摘なし / 1 = High指摘あり / 2 = 実行エラー
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 定数
# ---------------------------------------------------------------------------

HIGH = "High"
MID = "Mid"
CHECK = "要確認"
SEVERITY_ORDER = {HIGH: 0, MID: 1, CHECK: 2}

MAX_ITEMS_PER_CATEGORY = 25  # 出力の肥大（トークン浪費）を防ぐ上限

# ASDoQ執筆ルール12箇条 第3条の曖昧語（`asdoq_writing_rules.md` と同一に保つこと）
AMBIGUOUS_WORDS = [
    "適切に", "高速に", "柔軟に", "使いやすい", "基本的に",
    "十分な", "可能な限り", "必要に応じて", "正しく", "問題なく", "など",
]
# 「等」は「等しい」「均等」等の正当な用法と区別するため文脈付きで検出する
AMBIGUOUS_PATTERNS = [(re.compile(re.escape(w)), w) for w in AMBIGUOUS_WORDS]
AMBIGUOUS_PATTERNS.append(
    (re.compile(r"(?<![均平対同高不上劣])等(?=[のをはがにでとや、。）\)\s]|$)"), "等")
)

# ASDoQ執筆ルール12箇条 第4条の指示語
DEIXIS_PATTERNS = [
    (re.compile(r"それ(?!ぞれ)"), "それ"),
    (re.compile(r"これ"), "これ"),
    (re.compile(r"上記"), "上記"),
    (re.compile(r"当該"), "当該"),
    (re.compile(r"同様"), "同様"),
]

# TBDの解消計画（時期・方法）が併記されていると判断できる語 (v7.3.4 UNIT-002)
TBD_PLAN_HINTS = ("Phase", "phase", "決定", "確定", "確認", "期限", "まで", "時点", "レビュー", "解決済", "解消済", "解消")
# 「TBD項目」「TBD解消」等の既解消表現と「未定義」（別語）を誤検出しないよう境界を付ける (v7.3.4 UNIT-002)
TBD_RE = re.compile(r"TBD(?!項目|解消|一覧|管理|解決済)|未定(?!義)")

# 文書ID → (ファイル名の先頭一致, スケルトンの相対パス)
DOC_SPECS = {
    "SW105": ("SW105", ".agents/skills/requirements-engineer/references/SW105_skeleton.md"),
    "SWP6": ("SWP6", ".agents/skills/test-engineer/references/SWP6_skeleton.md"),
    "SW205": ("SW205", ".agents/skills/architect/references/SW205_skeleton.md"),
}
AGENT_TEMPLATE_SPECS = {
    "SW105": "docs/templates/agent/phase1_agent_requirements_template.md",
    "SWP6": "docs/templates/agent/phase2_agent_eval_spec_template.md",
    "SW205": "docs/templates/agent/phase3_agent_design_template.md",
}

# ソースコード走査の対象・除外
SOURCE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".java", ".c", ".h",
    ".cc", ".cpp", ".hpp", ".cs", ".go", ".rs", ".rb", ".php", ".kt", ".kts",
    ".swift", ".dart", ".vue", ".svelte", ".scala", ".m", ".mm", ".sql",
    ".sh", ".ps1", ".bat",
}
SOURCE_EXCLUDE_DIRS = {
    ".git", ".github", ".agents", "docs", "tools", "scratch", "node_modules",
    ".venv", "venv", "env", "__pycache__", "dist", "build", "out", ".next",
    "target", "coverage", ".pytest_cache", ".mypy_cache", "vendor",
}

# 無許可時に High 扱いとする Python 7 種 + JS/TS/Playwright 6 種の Skip 構文 (v7.3.4 UNIT-002)
SKIP_TAMPER_PATTERNS = [
    (re.compile(r"\bself\.skipTest\s*\("), "self.skipTest() によるスキップ"),
    (re.compile(r"\bunittest\.skipIf\b"), "unittest.skipIf によるスキップ"),
    (re.compile(r"\bunittest\.skipUnless\b"), "unittest.skipUnless によるスキップ"),
    (re.compile(r"\bunittest\.skip\b"), "unittest.skip によるスキップ"),
    (re.compile(r"\bpytest\.mark\.skipif\b"), "pytest.mark.skipif によるスキップ"),
    (re.compile(r"\bpytest\.mark\.skip\b"), "pytest.mark.skip によるスキップ"),
    (re.compile(r"\bpytest\.skip\s*\("), "pytest.skip() によるスキップ"),
    (re.compile(r"\btest\.describe\.skip\s*\("), "test.describe.skip() によるスキップ"),
    (re.compile(r"\btest\.describe\.fixme\s*\("), "test.describe.fixme() によるスキップ"),
    (re.compile(r"\btest\.skip\s*\("), "test.skip() によるスキップ"),
    (re.compile(r"\btest\.fixme\s*\("), "test.fixme() によるスキップ"),
    (re.compile(r"\bit\.skip\s*\("), "it.skip() によるスキップ"),
    (re.compile(r"\bdescribe\.skip\s*\("), "describe.skip() によるスキップ"),
]
# High 判定対象となる Skip パターンラベル集合
SKIP_TAMPER_LABELS = {label for _, label in SKIP_TAMPER_PATTERNS}
# 任意拡張依存テストに限り Skip を許容するコメント形式（Python # および JS/TS // 対応、理由非空必須）
ALLOW_OPTIONAL_SKIP_RE = re.compile(r"(?:#|//)\s*dada:allow-optional-skip[ \t]+(\S+)")

# テスト改ざんの疑いがあるマーカー（Python/JS/TS Skip + 他言語のテスト除外・無効化マーカー）
TAMPER_PATTERNS = [
    *SKIP_TAMPER_PATTERNS,
    (re.compile(r"(?<!\bpytest)(?<!\bunittest)(?<!\btest)(?<!\bit)(?<!\bdescribe)\.skip\s*\("), "skip されたテスト"),
    (re.compile(r"\.only\s*\("), "only による他テストの除外"),
    (re.compile(r"\b(xit|xdescribe|xtest)\s*\("), "無効化されたテスト"),
    (re.compile(r"@Ignore\b"), "無効化されたテスト"),
    (re.compile(r"\bt\.Skip\s*\("), "skip されたテスト"),
    (re.compile(r"\bit\.todo\s*\("), "未実装のまま残されたテスト"),
]

ID_RE = {
    "REQ": re.compile(r"\bREQ-(\d{1,4}|EX)\b"),
    "TC": re.compile(r"\bTC-(\d{1,4}|EX)\b"),
    "UNIT": re.compile(r"\bUNIT-(\d{1,4}|EX)\b"),
}
HEADING_ID_RE = {
    kind: re.compile(r"^#{2,6}\s*(" + kind + r"-(?:\d{1,4}|EX))\b")
    for kind in ("REQ", "TC", "UNIT")
}
# 親フィールド見出し（先頭インデントなし）とサブ箇条書き（インデントあり）を区別する
FIELD_RE = re.compile(r"^[-*+]\s*\*\*(.+?)\*\*\s*[:：]\s*(.*)$")
SUB_BULLET_RE = re.compile(r"^\s+[-*+]\s*(.*)$")
SECTION_RE = re.compile(r"^(#{1,6})\s+(.*)$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")

# lint の対象とする「規範的な記述」のフィールド名（部分一致）
NORMATIVE_FIELDS = (
    "概要", "入力", "処理", "出力", "異常系", "検証条件", "責務",
    "公開インターフェース", "依存先", "期待", "前提",
)
# SWP6 のテスト表で lint 対象とする列名
NORMATIVE_TC_COLUMNS = ("シナリオ", "前提条件", "入力データ", "期待される出力")


# ---------------------------------------------------------------------------
# データ構造
# ---------------------------------------------------------------------------

class Finding:
    __slots__ = ("severity", "location", "message", "hint")

    def __init__(self, severity: str, location: str, message: str, hint: str = ""):
        self.severity = severity
        self.location = location
        self.message = message
        self.hint = hint

    def render(self) -> str:
        line = "- [{sev}] {loc}: {msg}".format(
            sev=self.severity, loc=self.location, msg=self.message)
        if self.hint:
            line += "（対応: {}）".format(self.hint)
        return line


class Section:
    """チェック結果の1カテゴリ。"""

    def __init__(self, title: str):
        self.title = title
        self.findings: list[Finding] = []
        self.notes: list[str] = []

    def add(self, severity: str, location: str, message: str, hint: str = "") -> None:
        self.findings.append(Finding(severity, location, message, hint))

    def note(self, text: str) -> None:
        self.notes.append(text)

    def counts(self) -> dict:
        result = {HIGH: 0, MID: 0, CHECK: 0}
        for f in self.findings:
            result[f.severity] = result.get(f.severity, 0) + 1
        return result

    def render(self) -> str:
        lines = ["## {}".format(self.title)]
        for note in self.notes:
            lines.append("- (情報) {}".format(note))
        if not self.findings:
            lines.append("- 指摘なし")
            return "\n".join(lines)
        ordered = sorted(self.findings, key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.location))
        for f in ordered[:MAX_ITEMS_PER_CATEGORY]:
            lines.append(f.render())
        if len(ordered) > MAX_ITEMS_PER_CATEGORY:
            lines.append("- ...他 {} 件（同種の指摘。上記を直すと連鎖的に解消する場合が多い）".format(
                len(ordered) - MAX_ITEMS_PER_CATEGORY))
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# 汎用ユーティリティ
# ---------------------------------------------------------------------------

def read_lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def classify_lines(lines: list[str]) -> list[str]:
    """各行を 'code'（コードブロック内） / 'quote'（引用＝AI向け指示） / 'text' に分類する。"""
    kinds = []
    in_fence = False
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            kinds.append("code")
            continue
        if in_fence:
            kinds.append("code")
        elif line.lstrip().startswith(">"):
            kinds.append("quote")
        else:
            kinds.append("text")
    return kinds


def split_row(line: str) -> list[str]:
    """
    関数名：split_row
    戻り値：セル文字列のリスト（list[str]）
    引数：line (str) - Markdown表の1行文字列
    関数の概要：エスケープ \\| とインラインコード `...` 内の | を保護して Markdown 表行をセル分割する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-003)
    """
    s = line.strip()
    if not s:
        return []
    if s.startswith("|"):
        s = s[1:]
    # 行末の「直前バックスラッシュが偶数個の |」のみ終端区切りとして除去する
    if s.endswith("|"):
        bs = 0
        idx = len(s) - 2
        while idx >= 0 and s[idx] == "\\":
            bs += 1
            idx -= 1
        if bs % 2 == 0:
            s = s[:-1]

    cells = []
    buf = []
    in_code = False
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\":
            if i + 1 < n and s[i + 1] == "|":
                buf.append("|")
                i += 2
                continue
            if not in_code and i + 1 < n and s[i + 1] == "\\":
                buf.append("\\\\")
                i += 2
                continue
            buf.append(ch)
            i += 1
            continue
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
            i += 1
            continue
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf.clear()
            i += 1
            continue
        buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def is_separator_row(line: str) -> bool:
    cells = split_row(line)
    if not cells:
        return False
    for c in cells:
        if not c or not re.fullmatch(r":?-{1,}:?", c.replace(" ", "")):
            return False
    return True


def iter_tables(lines: list[str], kinds: list[str]):
    """Markdown表を (header_lineno, header_cells, [(lineno, cells), ...]) で列挙する。"""
    i = 0
    total = len(lines)
    while i < total:
        line = lines[i]
        if kinds[i] == "text" and line.strip().startswith("|"):
            if i + 1 < total and is_separator_row(lines[i + 1]):
                header = split_row(line)
                rows = []
                j = i + 2
                while j < total and lines[j].strip().startswith("|") and kinds[j] == "text":
                    if not is_separator_row(lines[j]):
                        rows.append((j + 1, split_row(lines[j])))
                    j += 1
                yield (i + 1, header, rows)
                i = j
                continue
        i += 1


def collect_ids(text: str, kind: str, include_example: bool = False) -> set:
    found = set()
    for m in ID_RE[kind].finditer(text):
        full = m.group(0)
        if full.endswith("-EX") and not include_example:
            continue
        found.add(full)
    return found


def normalize_id_list(cell: str, kind: str) -> list[str]:
    return sorted(collect_ids(cell, kind))


def find_artifact(root: Path, prefix: str) -> Path | None:
    art_dir = root / "docs" / "artifacts"
    if not art_dir.is_dir():
        return None
    candidates = sorted(p for p in art_dir.glob("*.md") if p.name.startswith(prefix))
    return candidates[0] if candidates else None


def rel(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return str(path)


# ---------------------------------------------------------------------------
# 文書パーサ
# ---------------------------------------------------------------------------

class Document:
    def __init__(self, doc_id: str, path: Path, root: Path):
        self.doc_id = doc_id
        self.path = path
        self.rel = rel(root, path)
        self.lines = read_lines(path)
        self.kinds = classify_lines(self.lines)
        self.text = "\n".join(self.lines)
        # 引用（AI向け指示）とコードブロックを除いた本文
        self.body_lines = [
            (i + 1, ln) for i, ln in enumerate(self.lines) if self.kinds[i] == "text"
        ]
        self.body_text = "\n".join(ln for _, ln in self.body_lines)

    def headings(self, level: int = 2) -> list[str]:
        result = []
        for i, ln in enumerate(self.lines):
            if self.kinds[i] != "text":
                continue
            m = SECTION_RE.match(ln)
            if m and len(m.group(1)) == level:
                result.append(m.group(2).strip())
        return result

    def id_blocks(self, kind: str) -> list[dict]:
        """`#### REQ-001: 名称` 形式のブロックを抽出する。"""
        blocks = []
        current = None
        for i, ln in enumerate(self.lines):
            if self.kinds[i] == "code":
                if current is not None:
                    current["lines"].append((i + 1, ln))
                continue
            m = HEADING_ID_RE[kind].match(ln)
            if m:
                current = {"id": m.group(1), "lineno": i + 1, "lines": [], "fields": {}}
                blocks.append(current)
                continue
            if SECTION_RE.match(ln) and self.kinds[i] == "text":
                current = None
                continue
            if current is not None:
                current["lines"].append((i + 1, ln))
        for block in blocks:
            last_field = None
            for lineno, ln in block["lines"]:
                fm = FIELD_RE.match(ln)
                if fm:
                    last_field = fm.group(1).strip()
                    block["fields"][last_field] = {"lineno": lineno, "value": fm.group(2).strip()}
                elif last_field is not None:
                    sm = SUB_BULLET_RE.match(ln)
                    if sm:
                        sub_val = sm.group(1).strip()
                        if sub_val:
                            prev = block["fields"][last_field]["value"]
                            block["fields"][last_field]["value"] = (
                                (prev + " " + sub_val).strip() if prev else sub_val
                            )
        return blocks

    def field_value(self, block: dict, *names: str) -> str:
        for key, data in block["fields"].items():
            for name in names:
                if name in key:
                    return data["value"]
        return ""

    def tc_table(self) -> tuple[list[str], list[tuple[int, list[str]]]]:
        """SWP6の計画側テスト項目表（テストIDかつ対象要件を持つ表）。

        5.2の結果表もテストID列を持つため、対象要件の有無で計画表と区別する。
        計画表が無い場合のみ、テストID列を持つ最大の表へフォールバックする。
        """
        best = ([], [])
        fallback = ([], [])
        for _, header, rows in iter_tables(self.lines, self.kinds):
            if not header:
                continue
            has_tc = any("テストID" in h or "テスト ID" in h for h in header)
            if not has_tc:
                continue
            data_rows = [(no, cells) for no, cells in rows
                         if cells and ID_RE["TC"].search(cells[0] or "")]
            has_req = any("対象要件" in h or "対象要求" in h for h in header)
            if has_req and len(data_rows) >= len(best[1]):
                best = (header, data_rows)
            if len(data_rows) >= len(fallback[1]):
                fallback = (header, data_rows)
        return best if best[1] else fallback

    def result_tc_table(self) -> tuple[list[str], list[tuple[int, list[str]]]]:
        """SWP6の5.2結果表（テストIDかつ検査結果を持つ表）。"""
        best = ([], [])
        for _, header, rows in iter_tables(self.lines, self.kinds):
            if not header:
                continue
            has_tc = any("テストID" in h or "テスト ID" in h for h in header)
            has_res = any("検査結果" in h for h in header)
            if not (has_tc and has_res):
                continue
            data_rows = [(no, cells) for no, cells in rows
                         if cells and ID_RE["TC"].search(cells[0] or "")]
            if len(data_rows) >= len(best[1]):
                best = (header, data_rows)
        return best

    def ev_table(self, result: bool = False) -> tuple[list[str], list[tuple[int, list[str]]]]:
        """評価セット定義表（入力プロンプト列）または5.3結果表（合格率列）。"""
        best = ([], [])
        for _, header, rows in iter_tables(self.lines, self.kinds):
            if not header:
                continue
            has_ev = any("評価ID" in h for h in header)
            if not has_ev:
                continue
            has_prompt = any("入力プロンプト" in h for h in header)
            has_rate = any("合格率" in h for h in header)
            if result and not has_rate:
                continue
            if not result and not has_prompt:
                continue
            data_rows = [(no, cells) for no, cells in rows
                         if cells and re.search(r"\bEV-(?:\d{1,4}|EX)\b", cells[0] or "")]
            data_rows = [(no, cells) for no, cells in data_rows
                         if not re.search(r"\bEV-EX\b", cells[0] or "")]
            if len(data_rows) >= len(best[1]):
                best = (header, data_rows)
        return best

    def column(self, header: list[str], *names: str) -> int:
        for idx, h in enumerate(header):
            for name in names:
                if name in h:
                    return idx
        return -1


# ---------------------------------------------------------------------------
# チェック: トレーサビリティ
# ---------------------------------------------------------------------------

def _detect_phase_from_summary(root: Path) -> str | None:
    """`docs/process/last_phase_summary.md` から次フェーズ番号（"1"〜"5"）を判定する。

    `## 次フェーズ` セクションを優先解析し、不在または判定不能時は None を返す（v7.3.6 UNIT-010）。
    """
    summary_path = root / "docs" / "process" / "last_phase_summary.md"
    if not summary_path.is_file():
        return None
    lines = read_lines(summary_path)
    next_lines: list[str] = []
    in_next = False
    for ln in lines:
        stripped = ln.strip()
        if re.match(r"^##\s+次フェーズ\b", stripped):
            in_next = True
            continue
        if in_next and re.match(r"^##\s+", stripped):
            break
        if in_next:
            next_lines.append(ln)
    target_text = "\n".join(next_lines) if next_lines else "\n".join(lines)
    m = re.search(r"Phase\s*([1-5])(?:\b|[^\d])", target_text, re.IGNORECASE)
    return m.group(1) if m else None


def _find_swp6_phase4_start_line(doc: Document) -> int | None:
    """SWP6 の第 5 章（`## 5.`）開始行番号（1-indexed）を返す（不在時は None）。"""
    for i, ln in enumerate(doc.lines):
        if doc.kinds[i] == "text" and re.match(r"^##\s*5\.", ln.strip()):
            return i + 1
    return None


def check_trace(root: Path, docs: dict, phase: str = "all") -> Section:
    """ID 対応（REQ↔TC↔UNIT / TM101）をフェーズに応じて照合する（v7.3.6 UNIT-010）。"""
    sec = Section("1. トレーサビリティ照合（REQ ↔ TC ↔ UNIT）")
    eff_phase = str(phase or "all")

    sw105 = docs.get("SW105")
    swp6 = docs.get("SWP6")
    sw205 = docs.get("SW205")

    if sw105 is None:
        sec.note("SW105 が未作成のため、ID照合をスキップした（Phase 1 開始前であれば正常）。")
        return sec

    req_blocks = sw105.id_blocks("REQ")
    declared_reqs = [b["id"] for b in req_blocks if not b["id"].endswith("-EX")]
    if not declared_reqs:
        fallback = sorted(collect_ids(sw105.body_text, "REQ"))
        if fallback:
            declared_reqs = fallback
            sec.note("SW105 に `#### REQ-001: 名称` 形式の見出しが見つからないため、本文中のREQ-ID出現から一覧を作った。"
                     "スケルトンのブロック形式に揃えることを推奨する。")
        else:
            sec.add(HIGH, sw105.rel, "REQ-IDが1件も定義されていない",
                    "SW105の機能要求を `#### REQ-001: 名称` 形式で定義する")
            return sec
    req_set = set(declared_reqs)
    sec.note("SW105 の REQ-ID: {} 件（{}）".format(len(declared_reqs), summarize_ids(declared_reqs)))

    # --- 要求ブロックの必須フィールド ---
    for block in req_blocks:
        if block["id"].endswith("-EX"):
            continue
        loc = "{}:{} / {}".format(sw105.rel, block["lineno"], block["id"])
        if not sw105.field_value(block, "検証条件", "Acceptance"):
            sec.add(HIGH, loc, "検証条件（Acceptance Criteria）が未記述",
                    "第三者が合否を機械判定できる文（条件＋数値＋期待結果）を書く")
        if not sw105.field_value(block, "異常系"):
            sec.add(MID, loc, "異常系の記述がない",
                    "異常時の挙動を書く。不要な場合は理由を明記する")
        if not sw105.field_value(block, "優先度"):
            sec.add(MID, loc, "優先度（Must/Should/Could）が未設定")

    # --- SWP6 との照合 ---
    if eff_phase == "1":
        sec.note("Phase 1 のため、SWP6 との REQ↔TC 照合をスキップした（未到達フェーズ）。")
    elif swp6 is None:
        sec.note("SWP6 が未作成のため、REQ↔TC照合をスキップした（Phase 2 開始前であれば正常）。")
    else:
        header, rows = swp6.tc_table()
        if not rows:
            sec.add(HIGH, swp6.rel, "テスト項目表（テストID列を持つ表）が見つからない、または行が0件",
                    "スケルトンの列構成でテスト項目を記述する")
        else:
            col_req = swp6.column(header, "対象要件", "対象要求")
            col_exp = swp6.column(header, "期待")
            col_kind = swp6.column(header, "実行区分")
            covered = {}
            tc_ids = []
            for lineno, cells in rows:
                tc = normalize_id_list(cells[0], "TC")
                tc_id = tc[0] if tc else "TC-?"
                if tc_id.endswith("-EX"):
                    continue
                tc_ids.append(tc_id)
                loc = "{}:{} / {}".format(swp6.rel, lineno, tc_id)
                refs = normalize_id_list(cells[col_req], "REQ") if 0 <= col_req < len(cells) else []
                if not refs:
                    sec.add(HIGH, loc, "対象要件のREQ-IDが未記入",
                            "SW105を開き、対応するREQ-IDを転記する")
                for r in refs:
                    if r.endswith("-EX"):
                        continue
                    if r not in req_set:
                        sec.add(HIGH, loc, "SW105に存在しないREQ-ID `{}` を参照している".format(r),
                                "SW105を開いて正しいIDへ修正する（IDは記憶から書かない）")
                    else:
                        covered.setdefault(r, []).append(tc_id)
                if 0 <= col_kind < len(cells) and not cells[col_kind]:
                    sec.add(HIGH, loc, "実行区分（自動/手動/評価）が未記入",
                            "自動（スクリプト）・手動（AIがツールで実施）・評価（評価セット）のいずれかを明示する")
                if 0 <= col_exp < len(cells) and not cells[col_exp]:
                    sec.add(HIGH, loc, "期待される出力が空欄",
                            "SW105の検証条件から数値・具体値を転記する")
                    # 期待値の曖昧語は「2. 文書リント」で検出する（重複出力を避ける）
            dup = [t for t in set(tc_ids) if tc_ids.count(t) > 1]
            if dup:
                sec.add(MID, swp6.rel, "テストIDが重複している: {}".format(", ".join(sorted(dup))))
            missing = [r for r in declared_reqs if r not in covered]
            for r in missing:
                sec.add(HIGH, "{} / {}".format(sw105.rel, r),
                        "対応するTC-IDがSWP6に存在しない",
                        "正常系1件以上＋異常系・境界値1件以上のテスト項目を追加する")
            sec.note("REQ↔TC 対応: {}/{} 件の要求にテスト項目あり".format(
                len(declared_reqs) - len(missing), len(declared_reqs)))

    # --- SW205 との照合 ---
    if eff_phase in ("1", "2"):
        sec.note("Phase {} のため、SW205 との REQ↔UNIT 照合をスキップした（未到達フェーズ）。".format(eff_phase))
    elif sw205 is None:
        sec.note("SW205 が未作成のため、REQ↔UNIT照合をスキップした（Phase 3 開始前であれば正常）。")
    else:
        unit_blocks = [b for b in sw205.id_blocks("UNIT") if not b["id"].endswith("-EX")]
        if not unit_blocks:
            sec.add(HIGH, sw205.rel, "UNIT-IDが1件も定義されていない",
                    "`#### UNIT-001: 名称` 形式で機能ユニットを定義する")
        else:
            unit_ids = {b["id"] for b in unit_blocks}
            covered_by_unit = {}
            deps = {}
            for block in unit_blocks:
                loc = "{}:{} / {}".format(sw205.rel, block["lineno"], block["id"])
                refs = normalize_id_list(sw205.field_value(block, "対応要求", "対応要件"), "REQ")
                if not refs:
                    sec.add(MID, loc, "対応要求（REQ-ID）が未記入。どの要求にも紐づかないユニットは設計の独走",
                            "対応するREQ-IDを転記する。不要なら削除を検討する")
                for r in refs:
                    if r not in req_set:
                        sec.add(HIGH, loc, "SW105に存在しないREQ-ID `{}` を参照している".format(r),
                                "SW105を開いて正しいIDへ修正する")
                    else:
                        covered_by_unit.setdefault(r, []).append(block["id"])
                if not sw205.field_value(block, "公開インターフェース", "公開IF"):
                    sec.add(HIGH, loc, "公開インターフェース（引数・戻り値・エラー）が未定義",
                            "実装が開始できないため必ず定義する")
                if not sw205.field_value(block, "検証条件"):
                    sec.add(MID, loc, "検証条件が未記述",
                            "このユニット単体で合否判定できる条件を書く")
                dep_value = sw205.field_value(block, "依存先")
                dep_ids = [d for d in normalize_id_list(dep_value, "UNIT") if d != block["id"]]
                for d in dep_ids:
                    if d not in unit_ids:
                        sec.add(HIGH, loc, "存在しないUNIT-ID `{}` に依存している".format(d))
                deps[block["id"]] = [d for d in dep_ids if d in unit_ids]

            for cycle in detect_cycles(deps):
                sec.add(HIGH, sw205.rel, "循環依存を検出: {}".format(" → ".join(cycle)),
                        "依存の向きを一方向に整理する（インターフェース抽出や依存性逆転を検討）")

            missing_units = [r for r in declared_reqs if r not in covered_by_unit]
            for r in missing_units:
                sec.add(HIGH, "{} / {}".format(sw105.rel, r),
                        "対応するUNIT-IDがSW205に存在しない",
                        "この要求を実現する機能ユニットを設計する")
            sec.note("REQ↔UNIT 対応: {}/{} 件の要求に設計ユニットあり".format(
                len(declared_reqs) - len(missing_units), len(declared_reqs)))

            # --- SW205 内部双方向整合（3.2 UNIT定義 ↔ 8.3 トレーサビリティ表・表番号非依存 / v7.3.4 UNIT-002） ---
            def_pairs = set()
            for block in unit_blocks:
                for r in normalize_id_list(sw205.field_value(block, "対応要求", "対応要件"), "REQ"):
                    if not r.endswith("-EX"):
                        def_pairs.add((block["id"], r))
            table_pairs = set()
            found_sw205_trace = False
            for _hdr_no, hdr, t_rows in iter_tables(sw205.lines, sw205.kinds):
                c_req = sw205.column(hdr, "要求ID", "要求")
                c_unit = sw205.column(hdr, "設計ユニット", "UNIT")
                if c_req < 0 or c_unit < 0:
                    continue
                found_sw205_trace = True
                for _ln, cells in t_rows:
                    if c_req >= len(cells) or c_unit >= len(cells):
                        continue
                    reqs = [r for r in normalize_id_list(cells[c_req], "REQ") if not r.endswith("-EX")]
                    units = [u for u in normalize_id_list(cells[c_unit], "UNIT") if not u.endswith("-EX")]
                    for r in reqs:
                        for u in units:
                            table_pairs.add((u, r))
            if found_sw205_trace and table_pairs != def_pairs:
                only_def = sorted(def_pairs - table_pairs)
                only_tbl = sorted(table_pairs - def_pairs)
                if only_def:
                    sec.add(
                        MID,
                        sw205.rel,
                        "SW205 3.2節UNIT定義にありトレーサビリティ表に未記載の組: {}".format(
                            ", ".join(f"{u}↔{r}" for u, r in only_def[:10])
                        ),
                        "SW205 8.3節トレーサビリティ表（REQ↔UNIT）を3.2節UNIT定義と同期する",
                    )
                if only_tbl:
                    sec.add(
                        MID,
                        sw205.rel,
                        "SW205 トレーサビリティ表にあり3.2節UNIT定義にない組: {}".format(
                            ", ".join(f"{u}↔{r}" for u, r in only_tbl[:10])
                        ),
                        "SW205 3.2節UNIT定義または8.3節トレーサビリティ表の記述を一致させる",
                    )

    # --- SWP6 網羅性確認件数と実テーブル件数の整合（IMP-018 汎用統合 / v7.3.4 UNIT-002） ---
    if swp6 is not None and eff_phase != "1":
        _ph, p_rows = swp6.tc_table()
        actual_tc_count = sum(
            1 for _ln, cells in p_rows
            if normalize_id_list(cells[0], "TC") and not normalize_id_list(cells[0], "TC")[0].endswith("-EX")
        )
        m_req_cnt = re.search(r"全REQ-ID数\s*[:：]\s*(\d+)\s*件", swp6.body_text)
        m_tc_cnt = re.search(r"対応TC作成済み\s*[:：]\s*(\d+)\s*件", swp6.body_text)
        if m_req_cnt and int(m_req_cnt.group(1)) != len(declared_reqs):
            sec.add(
                MID,
                swp6.rel,
                "SWP6 網羅性確認の「全REQ-ID数」（{}件）がSW105実件数（{}件）と一致しない".format(
                    m_req_cnt.group(1), len(declared_reqs)
                ),
                "SWP6 網羅性の確認欄の件数をSW105の実REQ-ID数へ同期する",
            )
        if m_tc_cnt:
            claimed_tc = int(m_tc_cnt.group(1))
            if claimed_tc != actual_tc_count and claimed_tc != len(declared_reqs):
                sec.add(
                    MID,
                    swp6.rel,
                    "SWP6 網羅性確認の「対応TC作成済み」（{}件）が実テーブルTC件数（{}件）と一致しない".format(
                        claimed_tc, actual_tc_count
                    ),
                    "SWP6 網羅性の確認欄の件数を実テスト項目テーブルの件数へ同期する",
                )

    # --- TM101 3者整合チェック（実在かつ非テンプレート時のみ / v7.3.4 UNIT-002, v7.3.6 UNIT-010, UNIT-020） ---
    if eff_phase in ("1", "2"):
        sec.note("Phase {} のため、TM101 とのクロス照合をスキップした（未到達フェーズ）。".format(eff_phase))
    else:
        _check_tm101_consistency(root, sw105, swp6, sw205, req_set, sec, phase=eff_phase)

    return sec


H_ID_RE = re.compile(r"\bH-\d{2,3}\b")


def is_filled_tm101(tm_path: Path) -> bool:
    """
    関数名：is_filled_tm101
    戻り値：bool（記入済みの実 TM101 なら True、初期テンプレート未記入時は False）
    引数：tm_path (Path) - TM101 Markdown ファイルパス
    関数の概要：記入例行・空行を除き、実 REQ-ID と UNIT/TC/H-XX のいずれかが記入されているか判定する。
    対応機能ID（トレーサビリティ）：v7.3.4 UNIT-002 (REQ-003)
    """
    if not tm_path.is_file():
        return False
    lines = read_lines(tm_path)
    kinds = classify_lines(lines)
    for _hdr_no, hdr, rows in iter_tables(lines, kinds):
        if not any("要求" in h or "REQ" in h.upper() for h in hdr):
            continue
        for _ln, cells in rows:
            if any(c.startswith(("(例", "（例", "例:", "例：")) for c in cells):
                continue
            row_text = " ".join(cells)
            reqs = [r for r in normalize_id_list(row_text, "REQ") if not r.endswith("-EX")]
            units = [u for u in normalize_id_list(row_text, "UNIT") if not u.endswith("-EX")]
            tcs = [t for t in normalize_id_list(row_text, "TC") if not t.endswith("-EX")]
            hs = H_ID_RE.findall(row_text)
            if reqs and (units or tcs or hs):
                return True
    return False


def _check_tm101_consistency(root: Path, sw105, swp6, sw205, req_set: set, sec: Section, phase: str = "all") -> None:
    """TM101 が実在かつ記入済みの場合に REQ/UNIT/TC/Phase 5 連携ID(H-XX) を双方向照合する（v7.3.4 UNIT-002, v7.3.6 UNIT-010）。"""
    tm_path = find_artifact(root, "TM101")
    if tm_path is None or not is_filled_tm101(tm_path):
        return
    eff_phase = str(phase or "all")
    tm_doc = Document("TM101", tm_path, root)
    tm_reqs: set[str] = set()
    tm_units: set[str] = set()
    tm_tcs: set[str] = set()
    tm_hs: set[str] = set()
    has_c_req = False
    has_c_unit = False
    has_c_tc = False
    for _hdr_no, hdr, rows in iter_tables(tm_doc.lines, tm_doc.kinds):
        c_req = tm_doc.column(hdr, "要求ID", "要求")
        c_unit = tm_doc.column(hdr, "設計ユニット", "UNIT")
        c_tc = tm_doc.column(hdr, "テストID", "TC")
        c_h = tm_doc.column(hdr, "Phase 5", "連携", "人間評価")
        if c_req < 0 and c_tc < 0 and c_unit < 0:
            continue
        has_c_req = has_c_req or (c_req >= 0)
        has_c_unit = has_c_unit or (c_unit >= 0)
        has_c_tc = has_c_tc or (c_tc >= 0)
        for _ln, cells in rows:
            if any(c.startswith(("(例", "（例", "例:", "例：")) for c in cells):
                continue
            if 0 <= c_req < len(cells):
                tm_reqs.update(r for r in normalize_id_list(cells[c_req], "REQ") if not r.endswith("-EX"))
            if 0 <= c_unit < len(cells):
                tm_units.update(u for u in normalize_id_list(cells[c_unit], "UNIT") if not u.endswith("-EX"))
            if 0 <= c_tc < len(cells):
                tm_tcs.update(t for t in normalize_id_list(cells[c_tc], "TC") if not t.endswith("-EX"))
            if 0 <= c_h < len(cells):
                tm_hs.update(H_ID_RE.findall(cells[c_h]))
            # Phase 5 連携列がなくても備考等にある H-XX は回収する
            tm_hs.update(H_ID_RE.findall(" ".join(cells)))

    if has_c_req and tm_reqs != req_set:
        diff_miss = sorted(req_set - tm_reqs)
        diff_extra = sorted(tm_reqs - req_set)
        if diff_miss or diff_extra:
            sec.add(
                MID,
                tm_doc.rel,
                "TM101 の REQ-ID 集合が SW105 と一致しない（不足: {} / 余剰: {}）".format(
                    ", ".join(diff_miss) or "なし", ", ".join(diff_extra) or "なし"
                ),
                "TM101 の要求ID列を SW105 と同期する",
            )
    if sw205 is not None and has_c_unit and eff_phase not in ("1", "2"):
        sw205_units = {b["id"] for b in sw205.id_blocks("UNIT") if not b["id"].endswith("-EX")}
        if tm_units != sw205_units:
            diff_miss = sorted(sw205_units - tm_units)
            diff_extra = sorted(tm_units - sw205_units)
            sec.add(
                MID,
                tm_doc.rel,
                "TM101 の UNIT-ID 集合が SW205 と一致しない（不足: {} / 余剰: {}）".format(
                    ", ".join(diff_miss) or "なし", ", ".join(diff_extra) or "なし"
                ),
                "TM101 の設計ユニットID列を SW205 と同期する",
            )
    if swp6 is not None:
        _ph, p_rows = swp6.tc_table()
        swp6_tcs = {
            normalize_id_list(cells[0], "TC")[0]
            for _ln, cells in p_rows
            if normalize_id_list(cells[0], "TC") and not normalize_id_list(cells[0], "TC")[0].endswith("-EX")
        }
        if has_c_tc and tm_tcs != swp6_tcs:
            diff_miss = sorted(swp6_tcs - tm_tcs)
            diff_extra = sorted(tm_tcs - swp6_tcs)
            sec.add(
                MID,
                tm_doc.rel,
                "TM101 の TC-ID 集合が SWP6 と一致しない（不足: {} / 余剰: {}）".format(
                    ", ".join(diff_miss) or "なし", ", ".join(diff_extra) or "なし"
                ),
                "TM101 のテストID列を SWP6 と同期する",
            )
        swp6_hs = set(H_ID_RE.findall(swp6.body_text))
        if (tm_hs or swp6_hs) and tm_hs != swp6_hs:
            diff_miss = sorted(swp6_hs - tm_hs)
            diff_extra = sorted(tm_hs - swp6_hs)
            sec.add(
                MID,
                tm_doc.rel,
                "TM101 と SWP6 の Phase 5 連携ID集合が一致しない（TM101不足: {} / SWP6不足: {}）".format(
                    ", ".join(diff_miss) or "なし", ", ".join(diff_extra) or "なし"
                ),
                "SWP6 3.3節 PO連携表と TM101 Phase 5 連携列を同期する",
            )
    sec.note("TM101 3者整合照合を実施済（REQ {} / UNIT {} / TC {} / H {} 件）".format(
        len(tm_reqs), len(tm_units), len(tm_tcs), len(tm_hs)
    ))


def summarize_ids(ids: list[str]) -> str:
    if len(ids) <= 8:
        return ", ".join(ids)
    return "{} 〜 {} ほか".format(ids[0], ids[-1])


def detect_cycles(deps: dict) -> list[list[str]]:
    """依存グラフから循環を検出する（見つかった経路を返す）。"""
    cycles = []
    seen_signatures = set()
    state = {}

    def visit(node, stack):
        state[node] = 1
        stack.append(node)
        for nxt in deps.get(node, []):
            if state.get(nxt, 0) == 1:
                idx = stack.index(nxt)
                cycle = stack[idx:] + [nxt]
                sig = tuple(sorted(set(cycle)))
                if sig not in seen_signatures:
                    seen_signatures.add(sig)
                    cycles.append(cycle)
            elif state.get(nxt, 0) == 0:
                visit(nxt, stack)
        stack.pop()
        state[node] = 2

    for node in sorted(deps):
        if state.get(node, 0) == 0:
            visit(node, [])
    return cycles


# ---------------------------------------------------------------------------
# チェック: 文書リント
# ---------------------------------------------------------------------------

def scan_words(text: str, patterns) -> list[str]:
    hits = []
    for pattern, label in patterns:
        if pattern.search(text):
            hits.append(label)
    return hits


def fmt_words(words: list[str]) -> str:
    return "「" + "」「".join(words) + "」"


def normative_spans(doc: Document) -> list[tuple[int, str, str]]:
    """規範的な記述（要求・検証条件・期待値等）を (行番号, ラベル, 本文) で返す。"""
    spans = []
    last_field = None
    for i, ln in enumerate(doc.lines):
        if doc.kinds[i] != "text":
            continue
        m = FIELD_RE.match(ln)
        if m:
            name = m.group(1).strip()
            if any(k in name for k in NORMATIVE_FIELDS):
                last_field = name
                spans.append((i + 1, name, m.group(2).strip()))
            else:
                last_field = None
            continue
        if SECTION_RE.match(ln):
            last_field = None
            continue
        sm = SUB_BULLET_RE.match(ln)
        if last_field and sm:
            sub_val = sm.group(1).strip()
            if sub_val:
                spans.append((i + 1, last_field, sub_val))

    for _, header, rows in iter_tables(doc.lines, doc.kinds):
        targets = [(idx, h) for idx, h in enumerate(header)
                   if any(n in h for n in NORMATIVE_TC_COLUMNS)]
        if not targets:
            continue
        for lineno, cells in rows:
            for idx, name in targets:
                if idx < len(cells) and cells[idx]:
                    spans.append((lineno, name, cells[idx]))
    return spans


FIXED_TEMPLATE_BRACKETS = (
    "REQ ↔ UNIT", "ACI仕様", "ADR", "Eval Dataset", "計画", "テストID別",
    "テストID", "必須", "任意", "実行結果", "変更なし", "主観・実機・承認観点",
)


def is_agent_definition_doc(doc: Document) -> bool:
    """
    関数名：is_agent_definition_doc
    戻り値：エージェント定義版文書であれば True（bool）
    引数：doc (Document) - 解析対象ドキュメントオブジェクト
    関数の概要：開発対象がエージェント定義（またはエージェント定義版文書）かを先頭メタ情報から判定する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    head = "\n".join(doc.lines[:30])
    return ("エージェント定義" in head) or ("エージェント定義版" in head)


def _heading_tokens_from_file(path: Path) -> set:
    """
    関数名：_heading_tokens_from_file
    戻り値：見出し内の括弧表記集合（set）
    引数：path (Path) - テンプレートファイルパス
    関数の概要：見出し行から `（...）` 形式の固定ラベル群を収集する（不在時は空集合を返す）。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-004)
    """
    if not path.is_file():
        return set()
    tokens = set()
    for line in read_lines(path):
        if SECTION_RE.match(line):
            for m in re.finditer(r"（[^（）\n]{1,40}）", line):
                tokens.add(m.group(0))
    return tokens


def skeleton_placeholders(root: Path, doc_id: str) -> set:
    spec = DOC_SPECS.get(doc_id)
    if not spec:
        return set()
    skel = root / spec[1]
    if not skel.is_file():
        return set()
    heading_tokens = _heading_tokens_from_file(skel)
    agent_rel = AGENT_TEMPLATE_SPECS.get(doc_id)
    if agent_rel:
        heading_tokens |= _heading_tokens_from_file(root / agent_rel)

    lines = read_lines(skel)
    kinds = classify_lines(lines)
    found = set()
    for i, line in enumerate(lines):
        # 見出し・AI向け指示（引用）・コードブロックに現れる括弧は、
        # 実文書でも正当な表記なのでプレースホルダとして扱わない
        if kinds[i] != "text" or SECTION_RE.match(line):
            continue
        # パイプ表ヘッダ行（直後がセパレータ行）の括弧は固定列名のため除外する（v7.3.6 UNIT-010）
        if line.strip().startswith("|") and i + 1 < len(lines) and is_separator_row(lines[i + 1]):
            continue
        # 太字の項目名（例: `- **対象（スコープ内）**:`）は実文書でも使う正式なラベルなので除く
        line = re.sub(r"\*\*.*?\*\*", "", line)
        for m in re.finditer(r"（[^（）\n]{1,40}）", line):
            token = m.group(0)
            if token in heading_tokens:
                continue
            if any(k in token for k in ("Phase", "推奨", "版数", "例:", "承認ごと", *FIXED_TEMPLATE_BRACKETS)):
                continue
            found.add(token)
    return found


def check_lint(root: Path, docs: dict, phase: str = "all") -> Section:
    """文書リント（ASDoQ執筆ルール）をフェーズ境界を認識して実行する（v7.3.6 UNIT-010）。"""
    sec = Section("2. 文書リント（ASDoQ執筆ルールの機械検出）")
    eff_phase = str(phase or "all")
    if not docs:
        sec.note("対象文書が未作成のためスキップした。")
        return sec

    for doc_id in ("SW105", "SWP6", "SW205"):
        doc = docs.get(doc_id)
        if doc is None:
            continue
        swp6_p4_start = None
        if doc_id == "SWP6" and eff_phase in ("1", "2", "3"):
            swp6_p4_start = _find_swp6_phase4_start_line(doc)
            if swp6_p4_start is not None:
                sec.note("{} / Phase {} のため、第 5 章以降（{}行目以降）の表空欄・プレースホルダ検査をスキップした。".format(
                    doc.rel, eff_phase, swp6_p4_start
                ))

        # (a) 規範的記述の曖昧語・指示語
        for lineno, label, text in normative_spans(doc):
            loc = "{}:{}".format(doc.rel, lineno)
            amb = scan_words(text, AMBIGUOUS_PATTERNS)
            if amb:
                sec.add(HIGH, loc, "{}に曖昧語 {} がある".format(label, fmt_words(amb)),
                        "数値・条件・列挙に置き換える（執筆ルール第3条）")
            dei = scan_words(text, DEIXIS_PATTERNS)
            if dei:
                sec.add(HIGH, loc, "{}に指示語 {} があり対象が特定できない".format(label, fmt_words(dei)),
                        "名称・ID・章番号で指す（執筆ルール第4条）")

        # (b) 本文全体は件数のみ（トークン節約と誤検出低減のため）
        outside = 0
        for lineno, ln in doc.body_lines:
            # 表（別途チェック済み）と見出し（標準目次の章名）は対象外
            if ln.strip().startswith("|") or SECTION_RE.match(ln):
                continue
            if scan_words(ln, AMBIGUOUS_PATTERNS) or scan_words(ln, DEIXIS_PATTERNS):
                outside += 1
        if outside:
            sec.note("{}: 規範的記述の外に曖昧語・指示語を含む行が {} 行ある（背景説明での使用は許容。"
                     "要求・仕様に該当する行なら書き直す）".format(doc.rel, outside))

        # (c) TBDの解消計画（見出しと表の列名は対象外 / v7.3.6 UNIT-020: 解決・確定済み TBD-NNN は除外）
        resolved_tbd_ids: set[str] = set()
        tbd_resolved_words = ("解決済", "解消済", "解消", "確定", "決定済", "対応済")
        for scan_doc in (docs.get("SW105"), doc):
            if scan_doc is None:
                continue
            for _hdr_no, _hdr, rows in iter_tables(scan_doc.lines, scan_doc.kinds):
                for _tln, cells in rows:
                    row_joined = " ".join(cells)
                    if any(w in row_joined for w in tbd_resolved_words):
                        for m_tbd in re.finditer(r"\bTBD-(\d+)\b", row_joined):
                            resolved_tbd_ids.add(m_tbd.group(1))
        for lineno, ln in doc.body_lines:
            if SECTION_RE.match(ln):
                continue
            if TBD_RE.search(ln):
                if any(h in ln for h in TBD_PLAN_HINTS):
                    continue
                unresolved_hit = False
                for m_hit in TBD_RE.finditer(ln):
                    after = ln[m_hit.start():]
                    m_num = re.match(r"TBD-(\d+)\b", after)
                    if m_num and m_num.group(1) in resolved_tbd_ids:
                        continue
                    unresolved_hit = True
                    break
                if unresolved_hit:
                    sec.add(MID, "{}:{}".format(doc.rel, lineno),
                            "TBD・未定に解消計画（決定時期・決定方法）が併記されていない",
                            "「TBD（Phase 3のADRで決定）」のように時期と方法を書く（執筆ルール第10条）")

        # (d) 表の空欄と列数不一致
        for header_no, header, rows in iter_tables(doc.lines, doc.kinds):
            width = len(header)
            for lineno, cells in rows:
                if swp6_p4_start is not None and lineno >= swp6_p4_start:
                    continue
                if all(not c for c in cells):
                    continue
                if len(cells) != width:
                    sec.add(MID, "{}:{}".format(doc.rel, lineno),
                            "表の列数が見出し行（{}行目）と一致しない（{} 列 / 見出し {} 列）".format(
                                header_no, len(cells), width),
                            "セル内またはインラインコード内の未エスケープ `|` による列分裂がないか確認し、`\\|` へエスケープする")
                    continue
                empty = [header[i] or "第{}列".format(i + 1)
                         for i, c in enumerate(cells) if not c]
                if empty:
                    sec.add(MID, "{}:{}".format(doc.rel, lineno),
                            "表に空欄がある（列: {}）".format(", ".join(empty)),
                            "該当なしの場合は「なし」「対象外」と書く（執筆ルール第11条）")

        # (e) スケルトンの残骸
        if "【AIへの指示】" in doc.text:
            lines = [str(i + 1) for i, ln in enumerate(doc.lines) if "【AIへの指示】" in ln]
            sec.add(HIGH, "{}:{}".format(doc.rel, ",".join(lines[:5])),
                    "スケルトンの指示コメント【AIへの指示】が残っている", "削除する")
        for kind in ("REQ", "TC", "UNIT"):
            if re.search(r"\b" + kind + r"-EX\b", doc.text):
                sec.add(HIGH, doc.rel, "スケルトンの記入例 `{}-EX` が残っている".format(kind), "削除する")
        if "ADR-EX" in doc.text:
            sec.add(HIGH, doc.rel, "スケルトンの記入例 `ADR-EX` が残っている", "削除する")
        non_heading_body = "\n".join(
            ln for lno, ln in doc.body_lines
            if not SECTION_RE.match(ln) and (swp6_p4_start is None or lno < swp6_p4_start)
        )
        leftovers = sorted(p for p in skeleton_placeholders(root, doc_id) if p in non_heading_body)
        if leftovers:
            sec.add(CHECK, doc.rel,
                    "スケルトンのプレースホルダが残っている可能性: {}{}".format(
                        " ".join(leftovers[:6]), " ほか" if len(leftovers) > 6 else ""),
                    "実内容に置き換える。意図して残す場合は理由を明記する")

        # (f) コードブロックの閉じ忘れ
        fences = sum(1 for ln in doc.lines if FENCE_RE.match(ln))
        if fences % 2 != 0:
            sec.add(MID, doc.rel, "コードブロック（```）の数が奇数で閉じ忘れの可能性がある")

        # (g) 章構成の欠落（テンプレート指定時は無視してよい。エージェント定義版も整合）
        spec = DOC_SPECS.get(doc_id)
        if spec:
            skel_path = root / spec[1]
            agent_rel = AGENT_TEMPLATE_SPECS.get(doc_id)
            agent_path = (root / agent_rel) if agent_rel else None
            is_agent_doc = is_agent_definition_doc(doc)
            if skel_path.is_file() or (is_agent_doc and agent_path and agent_path.is_file()):
                expected = []
                accepted = set()
                if skel_path.is_file():
                    skel_doc = Document(doc_id, skel_path, root)
                    expected = [h for h in skel_doc.headings(2) if "追記" not in h]
                    accepted |= {re.sub(r"\s+", "", h) for h in expected}
                if is_agent_doc and agent_path and agent_path.is_file():
                    agent_doc = Document(doc_id, agent_path, root)
                    agent_expected = [h for h in agent_doc.headings(2) if "追記" not in h]
                    expected = agent_expected
                    accepted |= {re.sub(r"\s+", "", h) for h in agent_expected}

                actual_norm = {re.sub(r"\s+", "", a) for a in doc.headings(2)}
                if is_agent_doc:
                    actual_base = {re.sub(r"（[^）]*）$", "", a) for a in actual_norm}
                else:
                    actual_base = set()
                missing = []
                for h in expected:
                    norm_h = re.sub(r"\s+", "", h)
                    base_h = re.sub(r"（[^）]*）$", "", norm_h)
                    if norm_h in actual_norm or (norm_h in accepted and is_agent_doc and base_h in actual_base):
                        continue
                    missing.append(h)
                if missing:
                    sec.add(CHECK, doc.rel,
                            "標準目次の章が見つからない: {}".format(" / ".join(missing[:6])),
                            "章を追加する。Product Ownerがテンプレートを指定した場合は本指摘を無視してよい")

    return sec


# ---------------------------------------------------------------------------
# チェック: ソースコード照合
# ---------------------------------------------------------------------------

def iter_source_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SOURCE_EXTS:
            continue
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        # リポジトリ内の相対パスだけを見る（ルートより上の階層名は判定に使わない）
        if set(relative.parts[:-1]) & SOURCE_EXCLUDE_DIRS:
            continue
        yield path


def declared_artifact_units(root: Path, sw205) -> list[dict]:
    """SW205で「成果物パス」を明示しているUNITを返す。

    エージェント定義開発では、ユニットの実装がリポジトリ直下のソースツリーではなく
    `.agents/` や `tools/` 配下（走査除外ディレクトリ）に置かれる。この場合は
    ソースツリーの走査ではなく、設計書が宣言したパスを直接照合する。
    従来型プログラム開発のSW205は「成果物パス」を持たないため、本関数は空を返し、
    照合の挙動は一切変わらない。
    """
    result = []
    for block in sw205.id_blocks("UNIT"):
        if block["id"].endswith("-EX"):
            continue
        declared = sw205.field_value(block, "成果物パス", "成果物ファイル").strip()
        if not declared:
            continue
        inline_tokens = [t.strip() for t in re.findall(r"`([^`\n]+)`", declared) if t.strip()]
        candidates = inline_tokens if inline_tokens else re.split(r"[、,\s（(）)]+", declared.strip("`"))
        for token in candidates:
            token = token.strip().strip("`").strip()
            if token:
                result.append({"id": block["id"], "path": token})
                break
    return result


def _is_phase4_code_started(root: Path, sw205_doc, swp6_doc, tc_hits: dict) -> bool:
    """
    関数名：_is_phase4_code_started
    戻り値：Phase 4 実装・テストが着手済みであれば True（bool）
    引数：root (Path) - リポジトリルート, sw205_doc (Optional[Document]) - SW205文書, swp6_doc (Optional[Document]) - SWP6文書, tc_hits (dict) - TC検出マップ
    関数の概要：SW205存在・承認状態・実装進捗台帳・テストTC参照の有無から Phase 4 着手状態を判定する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-008)
    """
    if sw205_doc is None:
        return False
    if tc_hits:
        return True
    if re.search(r"-\s*\*\*承認状態\*\*\s*[:：]\s*未承認", "\n".join(sw205_doc.lines[:20])):
        return False
    progress_file = root / "docs" / "process" / "impl_progress.md"
    if progress_file.is_file():
        prog_lines = [ln for ln in read_lines(progress_file) if not ln.strip().startswith(">")]
        has_started = any(
            re.search(r"\|\s*(完了|実装中|テスト作成中|Pass|Fail)\s*\|", ln)
            for ln in prog_lines
        )
        if not has_started:
            return False
    return True


def check_code(root: Path, docs: dict) -> Section:
    sec = Section("3. ソースコード照合（設計・テストとの対応）")
    sw205_doc = docs.get("SW205")
    declared = declared_artifact_units(root, sw205_doc) if sw205_doc is not None else []
    files = list(iter_source_files(root))
    if not files and not declared:
        sec.note("ソースコードが検出されなかった（Phase 4 開始前であれば正常）。")
        return sec
    sec.note("走査したソースファイル: {} 件".format(len(files)))
    if declared:
        sec.note("設計書が成果物パスを宣言したUNIT: {} 件（ソースツリー走査ではなく宣言パスを照合）"
                 .format(len(declared)))

    unit_hits: dict = {}
    tc_hits: dict = {}
    for path in files:
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        location = rel(root, path)
        for uid in collect_ids(text, "UNIT"):
            unit_hits.setdefault(uid, set()).add(location)
        for tid in collect_ids(text, "TC"):
            tc_hits.setdefault(tid, set()).add(location)
        src_lines = text.split("\n")
        for idx, line in enumerate(src_lines):
            lineno = idx + 1
            for pattern, label in TAMPER_PATTERNS:
                if pattern.search(line):
                    if label in SKIP_TAMPER_LABELS:
                        # 当該行または直前行に理由非空の許可コメントがある場合は任意拡張テストとして許容する
                        allowed = bool(ALLOW_OPTIONAL_SKIP_RE.search(line)) or (
                            idx > 0 and bool(ALLOW_OPTIONAL_SKIP_RE.search(src_lines[idx - 1]))
                        )
                        if allowed:
                            break
                        sec.add(
                            HIGH,
                            "{}:{}".format(location, lineno),
                            "{}（許可コメントなし）を検出".format(label),
                            "前提欠落のSkipは禁止。Fail/Fatalへ修正するか、任意拡張不在に限り直前行または同行へ `# dada:allow-optional-skip <理由>`（JS/TSは `// dada:allow-optional-skip <理由>`）を明記する",
                        )
                        break
                    sec.add(CHECK, "{}:{}".format(location, lineno),
                            "{} の可能性がある記述を検出".format(label),
                            "意図的なら理由をコメントで明記する。テストを通すための無効化は禁止")
                    break

    sw205 = sw205_doc
    if sw205 is not None:
        declared_map = {d["id"]: d["path"] for d in declared}
        for uid, decl_path in sorted(declared_map.items()):
            target = (root / decl_path).resolve()
            loc = "{} / {}".format(sw205.rel, uid)
            if not target.is_file():
                sec.add(HIGH, loc,
                        "設計書が宣言した成果物パスが存在しない: {}".format(decl_path),
                        "成果物を生成するか、設計書の成果物パスを実体に合わせる")
                continue
            try:
                body = target.read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                sec.add(HIGH, loc,
                        "成果物パスのファイルを読み込めない: {}".format(decl_path),
                        "ファイルの権限・文字コードを確認する")
                continue
            if uid not in collect_ids(body, "UNIT"):
                sec.add(HIGH, loc,
                        "成果物 {} に対応UNIT-IDの記載がない".format(decl_path),
                        "ファイル冒頭（自然言語ならfrontmatter直後、コードならヘッダ）に対応IDを明記する")

        unit_ids = [b["id"] for b in sw205.id_blocks("UNIT") if not b["id"].endswith("-EX")]
        scan_ids = [u for u in unit_ids if u not in declared_map]
        missing = [u for u in scan_ids if u not in unit_hits]
        for u in missing:
            sec.add(HIGH, "{} / {}".format(sw205.rel, u),
                    "このUNIT-IDを参照するソースファイルがない（未実装、またはヘッダのID記載漏れ）",
                    "実装するか、ファイル・関数ヘッダに対応IDを明記する")
        if scan_ids:
            sec.note("UNIT↔コード 対応: {}/{} 件".format(len(scan_ids) - len(missing), len(scan_ids)))

    swp6 = docs.get("SWP6")
    if swp6 is not None:
        header, rows = swp6.tc_table()
        col_kind = swp6.column(header, "実行区分")
        auto_tcs = []
        for _, cells in rows:
            ids = normalize_id_list(cells[0], "TC")
            if not ids or ids[0].endswith("-EX"):
                continue
            kind = cells[col_kind] if 0 <= col_kind < len(cells) else ""
            if "自動" in kind:
                auto_tcs.append(ids[0])
        missing_tc = [t for t in auto_tcs if t not in tc_hits]
        phase4_started = _is_phase4_code_started(root, sw205_doc, swp6, tc_hits)
        if not phase4_started:
            if missing_tc:
                sec.note("{} / 未実装自動TC {} 件（Phase 4 未着手のため NOTE 扱い: {}）".format(
                    swp6.rel, len(missing_tc), summarize_ids(missing_tc)))
        else:
            for t in missing_tc:
                sec.add(MID, "{} / {}".format(swp6.rel, t),
                        "「自動」区分だがこのTC-IDを参照するテストコードがない",
                        "テストコードを実装し、コメントに対応TC-IDを明記する")
        if auto_tcs:
            sec.note("自動TC↔テストコード 対応: {}/{} 件".format(
                len(auto_tcs) - len(missing_tc), len(auto_tcs)))

    return sec


# ---------------------------------------------------------------------------
# チェック: 帳票の未解決件数
# ---------------------------------------------------------------------------

# REV101 / BUG101 の8形式ID（B/R/BUG/REV および 追補 B-ADD/R-ADD/BUG-ADD/REV-ADD）
STATUS_ID_RE = re.compile(
    r"\b(?:BUG-ADD-\d{1,5}|REV-ADD-\d{1,5}|[RB]-ADD-\d{1,5}|BUG-\d{1,5}|REV-\d{1,5}|[RB]\d{1,5})\b"
)
# クローズ扱いとするステータス集合（部分一致による誤認防止のため先に判定する）
CLOSED_STATUS_TOKENS = ("Closed", "対象外", "解決済（承認済）", "解決済(承認済)")
# 未解決扱いとするステータス集合
OPEN_STATUS_TOKENS = ("対応中", "解決済（再確認待ち）", "解決済(再確認待ち)", "未")


def _is_open_status(status: str) -> bool:
    """
    関数名：_is_open_status
    戻り値：未解決ステータスであれば True（bool）
    引数：status (str) - ステータス列の文字列
    関数の概要：クローズ集合（Closed / 対象外 / 解決済（承認済））を除外したうえで未解決集合を判定する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002)
    """
    s = (status or "").strip()
    if not s:
        return False
    # クローズ集合に該当する場合は必ずクローズ扱いとする（部分一致誤認を防止）
    if any(tok in s for tok in CLOSED_STATUS_TOKENS):
        return False
    if "open" in s.lower() or any(tok in s for tok in OPEN_STATUS_TOKENS):
        return True
    return False


def _is_high_severity(severity: str) -> bool:
    """
    関数名：_is_high_severity
    戻り値：重要度が High（大文字小文字無視）であれば True（bool）
    引数：severity (str) - 重要度列の文字列
    関数の概要：装飾記号を除いた重要度セルが High であるか判定する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002)
    """
    cleaned = re.sub(r"[*`]+", "", severity or "").strip().lower()
    return bool(re.match(r"^high(?:\b|（|\()", cleaned))


def _extract_severity_fallback(desc_text: str) -> str:
    """重要度列不在または空欄時に、指摘内容列冒頭の明示ラベルから重要度を抽出する（v7.3.6 UNIT-010）。"""
    cleaned = (desc_text or "").strip()
    if not cleaned:
        return ""
    m = re.match(
        r"^(?:[*`\[\s]*)(?:重要度\s*[:：]\s*)?(High|Mid|Low)(?:\b|[*`\]\s（(])",
        cleaned,
        re.IGNORECASE,
    )
    if m:
        return m.group(1)
    # `[ASDoQ:...] / 重要度: High` 形式の冒頭ラベルも許容する
    m2 = re.match(r"^[^\n]{0,60}?重要度\s*[:：]\s*(High|Mid|Low)\b", cleaned, re.IGNORECASE)
    return m2.group(1) if m2 else ""


def _scan_status_records(root: Path) -> tuple[list[Path], list[dict]]:
    """
    関数名：_scan_status_records
    戻り値：(対象ファイルPath一覧, 抽出レコード辞書のリスト)
    引数：root (Path) - リポジトリルート
    関数の概要：REV101*.md / BUG101*.md から4形式IDと未解決/クローズ/重要度High判定を走査する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002), UNIT-008 (REQ-006)
    """
    art = root / "docs" / "artifacts"
    if not art.is_dir():
        return [], []
    targets = sorted(list(art.glob("REV101*.md")) + list(art.glob("BUG101*.md")))
    records: list[dict] = []
    for path in targets:
        rel_p = rel(root, path)
        lines = read_lines(path)
        kinds = classify_lines(lines)
        for _, header, rows in iter_tables(lines, kinds):
            col_status = -1
            col_loc = -1
            col_desc = -1
            col_sev = -1
            for idx, h in enumerate(header):
                if "ステータス" in h or "状態" in h:
                    col_status = idx
                elif "箇所" in h or "発生機能" in h:
                    col_loc = idx
                elif "指摘内容" in h or "期待値" in h:
                    col_desc = idx
                elif "重要度" in h or "severity" in h.lower():
                    col_sev = idx
            if col_status < 0:
                continue
            for lineno, cells in rows:
                if col_status >= len(cells):
                    continue
                status = cells[col_status].strip()
                first = cells[0].strip() if cells else ""
                m_id = STATUS_ID_RE.search(first)
                if not m_id:
                    continue
                if any(c.startswith(("(例", "（例", "例:", "例：")) for c in cells):
                    continue
                if not status:
                    continue
                loc_text = cells[col_loc].strip() if 0 <= col_loc < len(cells) else ""
                desc_text = cells[col_desc].strip() if 0 <= col_desc < len(cells) else ""
                if not desc_text and len(cells) > 3:
                    desc_text = cells[3].strip()
                sev_text = cells[col_sev].strip() if 0 <= col_sev < len(cells) else ""
                if not sev_text:
                    sev_text = _extract_severity_fallback(desc_text)
                summary = re.sub(r"\s+", " ", desc_text)
                if len(summary) > 100:
                    summary = summary[:97] + "..."
                is_open = _is_open_status(status)
                records.append({
                    "file": rel_p,
                    "lineno": lineno,
                    "id": m_id.group(0),
                    "location_col": loc_text or "-",
                    "summary": summary or "-",
                    "status": status,
                    "severity": sev_text,
                    "is_open": is_open,
                    "is_high_open": is_open and _is_high_severity(sev_text),
                })
    return targets, records


def collect_open_status_rows(root: Path) -> list[dict]:
    """
    関数名：collect_open_status_rows
    戻り値：未解決行辞書（file, lineno, id, location_col, summary, status, severity）のリスト
    引数：root (Path) - リポジトリルート
    関数の概要：REV101*.md / BUG101*.md から記入例を除く未解決行（4形式ID・未解決集合）を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002), UNIT-008 (REQ-006)
    """
    _, records = _scan_status_records(root)
    return [
        {
            "file": r["file"],
            "lineno": r["lineno"],
            "id": r["id"],
            "location_col": r["location_col"],
            "summary": r["summary"],
            "status": r["status"],
            "severity": r["severity"],
        }
        for r in records
        if r["is_open"]
    ]


# 作成役が止めるべき再確認待ちステータス集合 (v7.3.4 UNIT-002)
PRE_REVIEW_WAITING_TOKENS = ("解決済（再確認待ち）", "解決済(再確認待ち)")
# 役割分離準拠の共通誘導文言 (IMP-016 / v7.3.4 UNIT-002)
ROLE_SEPARATION_HINT = (
    "作成役は原因解消後に `解決済（再確認待ち）` 止めとし、再確認合格後にレビュー役のみ `Closed` / `解決済（承認済）` へ更新する"
)
# REV101 内の全角隅付き括弧 ASDoQ タグゆれ検出正規表現 (IMP-015 / v7.3.4 UNIT-002)
FULLWIDTH_ASDOQ_TAG_RE = re.compile(r"【ASDoQ\s*[:：]\s*([^】]+)】")


def _is_waiting_recheck(status: str) -> bool:
    """ステータスが `解決済（再確認待ち）` であるか判定する（v7.3.4 UNIT-002）。"""
    return any(tok in (status or "") for tok in PRE_REVIEW_WAITING_TOKENS)


def check_status(root: Path, open_only: bool = False, pre_review: bool = False) -> Section:
    """
    関数名：check_status
    戻り値：Section（REV101 / BUG101 の未解決状況）
    引数：root (Path) - リポジトリルート / open_only (bool) - True 時は未解決行のみコンパクト出力 / pre_review (bool) - 独立レビュー前モード
    関数の概要：REV101 / BUG101 帳票の4形式ID抽出・未解決/クローズ集計・重要度High判定・ASDoQタグ記法ゆれを検査する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002), UNIT-008 (REQ-006) / v7.3.4: UNIT-002 (REQ-002)
    """
    sec = Section("4. 帳票の未解決状況（REV101 / BUG101）")
    art = root / "docs" / "artifacts"
    if not art.is_dir():
        sec.note("docs/artifacts が存在しない。")
        return sec

    targets, records = _scan_status_records(root)
    if not targets:
        sec.note("REV101 / BUG101 が見つからない。")
        return sec

    # REV101 内の全角隅付き括弧 `【ASDoQ:...】` 記法ゆれを要確認案内 (IMP-015)
    for tpath in targets:
        if not tpath.name.startswith("REV101"):
            continue
        rel_t = rel(root, tpath)
        for lineno, ln in enumerate(read_lines(tpath), start=1):
            if "特性-副特性" in ln:
                continue
            m_tag = FULLWIDTH_ASDOQ_TAG_RE.search(ln)
            if m_tag:
                sec.add(
                    CHECK,
                    "{}:{}".format(rel_t, lineno),
                    "ASDoQ タグ記法ゆれを検出: `{}`".format(m_tag.group(0)),
                    "`[ASDoQ:特性-副特性]`（半角角括弧）形式へ統一する",
                )

    if open_only:
        open_items = [r for r in records if r["is_open"]]
        if not open_items:
            sec.note("未解決なし (open=0)")
            return sec
        sec.note("未解決行のみ抽出: {} 件".format(len(open_items)))
        for item in open_items:
            is_pre_wait = pre_review and _is_waiting_recheck(item["status"])
            sev = CHECK if (not item["is_high_open"] or is_pre_wait) else HIGH
            msg = "{} | {} | {} | {}".format(
                item["id"], item["status"], item["location_col"], item["summary"]
            )
            if item["severity"]:
                msg = "{} | 重要度:{} | {} | {} | {}".format(
                    item["id"], item["severity"], item["status"], item["location_col"], item["summary"]
                )
            sec.add(
                sev,
                "{}:{}".format(item["file"], item["lineno"]),
                msg,
                ROLE_SEPARATION_HINT,
            )
        return sec

    # ファイル単位で集計し、重要度 High 未解決は HIGH（--pre-review 時の再確認待ちのみ要確認）として計上する
    by_file: dict[str, list[dict]] = {rel(root, p): [] for p in targets}
    for r in records:
        by_file.setdefault(r["file"], []).append(r)

    for rel_p in sorted(by_file):
        file_recs = by_file[rel_p]
        high_open = [
            r for r in file_recs
            if r["is_high_open"] and not (pre_review and _is_waiting_recheck(r["status"]))
        ]
        pre_wait_high = [
            r for r in file_recs
            if r["is_high_open"] and pre_review and _is_waiting_recheck(r["status"])
        ]
        other_open = [r for r in file_recs if r["is_open"] and not r["is_high_open"]]
        closed_recs = [r for r in file_recs if not r["is_open"]]

        for r in high_open:
            sec.add(
                HIGH,
                "{}:{} / {}".format(rel_p, r["lineno"], r["id"]),
                "未解決の重要度 High 項目がある（ステータス: {}）".format(r["status"]),
                ROLE_SEPARATION_HINT,
            )
        for r in pre_wait_high:
            sec.add(
                CHECK,
                "{}:{} / {}".format(rel_p, r["lineno"], r["id"]),
                "レビュー再確認待ちの重要度 High 項目（mode=pre-review / ステータス: {}）".format(r["status"]),
                ROLE_SEPARATION_HINT,
            )
        if other_open:
            open_labels = ["{}({})".format(r["id"], r["lineno"]) for r in other_open]
            sec.add(
                CHECK,
                rel_p,
                "未解決の行が {} 件ある: {}".format(len(open_labels), ", ".join(open_labels[:10])),
                ROLE_SEPARATION_HINT + "。残す場合は承認ゲート報告で残課題として明示する",
            )
        if not high_open and not pre_wait_high and not other_open:
            if file_recs:
                all_ids = [r["id"] for r in file_recs]
                sec.note(
                    "{}: 未解決なし（抽出 {} 件 / クローズ {} 件: {}）".format(
                        rel_p, len(file_recs), len(closed_recs), summarize_ids(all_ids)
                    )
                )
            else:
                sec.note("{}: 未解決なし".format(rel_p))
    return sec


# ---------------------------------------------------------------------------
# チェック: 総合テスト報告書（Phase 4専用。all には含めない）
# ---------------------------------------------------------------------------

# 総合判定行（Pass / Fail / Conditional Pass / 条件付きPass）を抽出する正規表現
JUDGE_RE = re.compile(
    r"判定\**\s*[:：]\s*\**\s*(Conditional\s+Pass|条件付き\s*Pass|Pass|Fail)\b",
    re.IGNORECASE,
)
RESULT_PASS_RE = re.compile(r"\bPass\b", re.IGNORECASE)
RESULT_FAIL_RE = re.compile(r"\bFail\b", re.IGNORECASE)
CARRYOVER_RE = re.compile(r"^Carry-over（v\d+(?:\.\d+)+\s+Pass\s*/\s*影響なし）$")
# 6.2節付近の「残る条件」欄を抽出する正規表現
REMAINING_COND_RE = re.compile(r"^(?:[-*+]\s*)?\*{0,2}残る条件\*{0,2}\s*[:：]\s*\*{0,2}\s*(.*)$")
# 「残る条件」として空欄・未記入・無効とみなす値集合
EMPTY_CONDITION_VALUES = {
    "", "なし", "無し", "特になし", "該当なし", "対象外",
    "-", "--", "---", "n/a", "none", "tbd", "未記入", "空欄",
}


PLACEHOLDER_JUDGE_RE = re.compile(
    r"\bPass\s*/\s*(?:Conditional\s+Pass\s*/\s*)?Fail\b",
    re.IGNORECASE,
)


def _cell_pass_fail(cell: str) -> str | None:
    """Return 'Pass', 'Fail', or None if empty/invalid (slash placeholder or neither)."""
    raw = cell or ""
    if PLACEHOLDER_JUDGE_RE.search(raw):
        return None
    has_p = bool(RESULT_PASS_RE.search(raw))
    has_f = bool(RESULT_FAIL_RE.search(raw))
    if has_p and not has_f:
        return "Pass"
    if has_f and not has_p:
        return "Fail"
    return None


def _classify_report_result(cell: str, tc_kind: str) -> tuple[str | None, str | None]:
    """
    関数名：_classify_report_result
    戻り値：(result_state, error_message) - result_state は Pass / Carry-over / Fail / InvalidCarryOver / None
    引数：cell (str) - 検査結果セル文字列, tc_kind (str) - 4章計画表の実行区分
    関数の概要：5.2節検査結果セルの Pass / Fail / Carry-over（正規書式・区分制限）を判定する。
    対応機能ID（トレーサビリティ）：UNIT-005 (REQ-005)
    """
    stripped = (cell or "").strip()
    if "carry-over" in stripped.lower():
        if "自動" in (tc_kind or ""):
            return "InvalidCarryOver", "「自動」区分のテスト項目を Carry-over とすることは禁止されている"
        if CARRYOVER_RE.match(stripped):
            return "Carry-over", None
        return "InvalidCarryOver", "5.2の Carry-over 書式が不正である（必須形式: Carry-over（vX.Y Pass / 影響なし））"
    return _cell_pass_fail(stripped), None


def _extract_swp6_judge_lines(swp6: Document) -> list[tuple[int, str]]:
    """
    関数名：_extract_swp6_judge_lines
    戻り値：(行番号, 行文字列) のリスト
    引数：swp6 (Document) - SWP6 ドキュメントオブジェクト
    関数の概要：SWP6 の 6.2 総合判定セクション（未見出し時は 6章または本文全体）の行を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002)
    """
    for heading_pat in (r"^(#{1,6})\s*6\.2(?:\b|[\s　\.])", r"^(#{1,6})\s*6(?:\b|[\s　\.])"):
        pat = re.compile(heading_pat)
        collected: list[tuple[int, str]] = []
        in_sec = False
        sec_level = 0
        for i, ln in enumerate(swp6.lines):
            if swp6.kinds[i] != "text":
                continue
            if not in_sec:
                hm = pat.match(ln)
                if hm:
                    in_sec = True
                    sec_level = len(hm.group(1))
                continue
            sm = SECTION_RE.match(ln)
            if sm and len(sm.group(1)) <= sec_level:
                break
            collected.append((i + 1, ln))
        if in_sec:
            return collected
    return swp6.body_lines


def _extract_remaining_conditions(judge_lines: list[tuple[int, str]]) -> str:
    """
    関数名：_extract_remaining_conditions
    戻り値：抽出された「残る条件」テキスト（未記載時は空文字列）
    引数：judge_lines (list[tuple[int, str]]) - 6.2節付近の行リスト
    関数の概要：6.2節付近から「残る条件」の値（同一行・サブ箇条書き・表形式）を抽出する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002)
    """
    for idx, (_lineno, ln) in enumerate(judge_lines):
        m = REMAINING_COND_RE.match(ln.strip())
        if m:
            val = m.group(1).strip()
            if val:
                return val
            # 同一行が空の場合、直後のインデント箇条書きを収集する
            sub_vals = []
            for _sub_no, sub_ln in judge_lines[idx + 1:]:
                if REMAINING_COND_RE.match(sub_ln.strip()) or JUDGE_RE.search(sub_ln):
                    break
                sm = SUB_BULLET_RE.match(sub_ln)
                if sm and sm.group(1).strip():
                    sub_vals.append(sm.group(1).strip())
                elif sub_ln.strip():
                    break
            return " ".join(sub_vals).strip()
        if ln.strip().startswith("|") and not is_separator_row(ln):
            cells = split_row(ln)
            if len(cells) >= 2 and "残る条件" in cells[0]:
                return cells[1].strip()
    return ""


def _is_valid_remaining_conditions(cond_text: str) -> bool:
    """
    関数名：_is_valid_remaining_conditions
    戻り値：残る条件が有効な非空内容であれば True（bool）
    引数：cond_text (str) - 抽出された残る条件文字列
    関数の概要：残る条件が空欄・空白・「なし」・プレースホルダのみでないことを検証する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002)
    """
    cleaned = re.sub(r"[*`]+", "", cond_text or "").strip()
    if not cleaned:
        return False
    if cleaned.startswith(("(例", "（例", "例:", "例：")):
        return False
    normalized = cleaned.strip("（）()[]【】 ").lower()
    if normalized in EMPTY_CONDITION_VALUES:
        return False
    return True


# Phase 4 完了後に SWP6 全体・TM101・状態ファイルへ残存してはならない未完了時制 8 語（v7.3.6 UNIT-010, UNIT-020）
STALE_PHASE4_WORDS = (
    "検証待ち",
    "検証後に確定",
    "最終記入",
    "記入予定",
    "レビュー待ち",
    "未実施",
    "反映します",
    "反映予定",
)
STALE_PHASE4_PATTERNS = tuple(re.compile(re.escape(w)) for w in STALE_PHASE4_WORDS)
INLINE_CODE_MASK_RE = re.compile(r"`[^`\n]*`")
RULE_CONTEXT_HINTS = ("必須形式", "先頭マーカー", "運用ルール", "検出対象", "禁止する", "残さない", "残存させない", "例:", "（例", "(例", "判定基準", "として扱う", "除外")
STATE_PATH_RE = re.compile(r"(?<![A-Za-z0-9_.\-/])((?:tests|src|tools)/[A-Za-z0-9_.\-/]+\.[A-Za-z0-9]{1,8})(?![A-Za-z0-9_.\-/])")


def _mask_inline_code(line: str) -> str:
    """インラインコード（バッククォート内）を空文字へ置換する（v7.3.6 UNIT-020）。"""
    return INLINE_CODE_MASK_RE.sub("", line)


def _compute_swp6_excluded_lines(swp6: Document) -> set[int]:
    """SWP6 内で未完了時制検査から除外する行番号（ガード 3/4/5）を収集する（v7.3.6 UNIT-020）。"""
    excluded: set[int] = set()
    cur_h2 = ""
    cur_h3 = ""
    in_rem_cond = False
    for i, ln in enumerate(swp6.lines):
        lineno = i + 1
        if swp6.kinds[i] != "text":
            excluded.add(lineno)
            continue
        m_sec = SECTION_RE.match(ln)
        if m_sec:
            level = len(m_sec.group(1))
            title = m_sec.group(2).strip()
            if level == 2:
                cur_h2 = title
                cur_h3 = ""
                in_rem_cond = False
            elif level == 3:
                cur_h3 = title
                in_rem_cond = False
            excluded.add(lineno)
            continue
        # ガード 4: 3.3 節 PO 連携表
        if cur_h3.startswith("3.3"):
            excluded.add(lineno)
            continue
        # ガード 5: 過去改訂履歴・6.3 / 6.4 / 6.5 確定記録
        if cur_h3.startswith(("6.3", "6.4", "6.5")) or "改訂履歴" in cur_h2 or "改訂履歴" in cur_h3:
            excluded.add(lineno)
            continue
        # ガード 3: 6.2 節 残条件
        if cur_h3.startswith("6.2"):
            stripped = ln.strip()
            if "残る条件" in stripped:
                in_rem_cond = True
                excluded.add(lineno)
                continue
            if in_rem_cond:
                if SUB_BULLET_RE.match(ln) or (stripped.startswith("|") and not is_separator_row(ln)):
                    excluded.add(lineno)
                    continue
                if stripped:
                    in_rem_cond = False
        # 5.3 以降は検査対象外（ただし 5.1/5.2 は検査対象）
        if cur_h3.startswith("5.3"):
            excluded.add(lineno)
            continue
        if cur_h2.startswith("6.") and not cur_h3.startswith(("6.1", "6.2")):
            excluded.add(lineno)
            continue

    # ガード 5 補足: 改訂履歴テーブル行の除外
    for _hdr_no, hdr, rows in iter_tables(swp6.lines, swp6.kinds):
        hdr_join = " ".join(hdr)
        if any(k in hdr_join for k in ("改訂", "変更履歴")):
            for lineno, _cells in rows:
                excluded.add(lineno)
    return excluded


def _scan_stale_phase4_phrases(root: Path, swp6: Document, sec: Section) -> None:
    """SWP6 全体（ヘッダ・1〜4章・5.1/5.2節・5除外ガード）および TM101 の未完了時制語を Mid 検出する（v7.3.6 UNIT-010, UNIT-020）。"""
    excluded_lines = _compute_swp6_excluded_lines(swp6)
    for i, ln in enumerate(swp6.lines):
        lineno = i + 1
        if lineno in excluded_lines:
            continue
        # ガード 2: コードブロック / 引用 / 運用ルール行
        if swp6.kinds[i] != "text":
            continue
        stripped = ln.strip()
        if stripped.startswith(">") or SECTION_RE.match(stripped):
            continue
        if any(h in stripped for h in RULE_CONTEXT_HINTS):
            continue
        # ガード 1: インラインコード（バッククォート内）マスキング
        masked = _mask_inline_code(ln)
        for pat in STALE_PHASE4_PATTERNS:
            m = pat.search(masked)
            if m:
                sec.add(
                    MID,
                    "{}:{}".format(swp6.rel, lineno),
                    "Phase 4 報告書作成後も未完了時制・未実施・反映予定文言が残存している（該当: `{}`）".format(m.group(0)),
                    "SWP6 の記述を実施済み／確定結果へ同期更新する",
                )
                break

    tm_path = find_artifact(root, "TM101")
    if tm_path is not None and is_filled_tm101(tm_path):
        tm_doc = Document("TM101", tm_path, root)
        for _hdr_no, _hdr, rows in iter_tables(tm_doc.lines, tm_doc.kinds):
            for lineno, cells in rows:
                row_text = _mask_inline_code(" ".join(cells))
                for pat in STALE_PHASE4_PATTERNS:
                    m = pat.search(row_text)
                    if m:
                        sec.add(
                            MID,
                            "{}:{}".format(tm_doc.rel, lineno),
                            "TM101 データ行に未完了時制・反映予定文言が残存している（該当: `{}`）".format(m.group(0)),
                            "TM101 備考列を Phase 4 実施済へ同期する（`tools/dada_sync.py tm101`）",
                        )
                        break


def _scan_process_state_files(root: Path, sec: Section, pre_review: bool = False) -> None:
    """プロセス状態ファイル（impl_progress.md / last_phase_summary.md）の未完了時制語と非実在パスを Mid 検出する（v7.3.6 UNIT-020）。"""
    state_rels = (
        "docs/process/impl_progress.md",
        "docs/process/last_phase_summary.md",
    )
    for rel_p in state_rels:
        fpath = root / rel_p
        if not fpath.is_file():
            continue
        lines = read_lines(fpath)
        kinds = classify_lines(lines)
        for idx, ln in enumerate(lines):
            lineno = idx + 1
            if kinds[idx] != "text":
                continue
            stripped = ln.strip()
            if stripped.startswith(">") or SECTION_RE.match(stripped):
                continue
            masked = _mask_inline_code(ln)
            for word in STALE_PHASE4_WORDS:
                if pre_review and word == "レビュー待ち":
                    continue
                if word in masked:
                    sec.add(
                        MID,
                        "{}:{}".format(rel_p, lineno),
                        "状態ファイルに未完了時制文言が残存している（該当: `{}`）".format(word),
                        "Phase 4 完了状態に合わせて記述を同期更新する",
                    )
                    break
            for m_path in STATE_PATH_RE.finditer(ln):
                cand_rel = m_path.group(1)
                if "*" in cand_rel or "<" in cand_rel or ">" in cand_rel or ".." in cand_rel:
                    continue
                if not (root / cand_rel).exists():
                    sec.add(
                        MID,
                        "{}:{}".format(rel_p, lineno),
                        "状態ファイルに記載されたパスが実在しない（該当: `{}`）".format(cand_rel),
                        "正しい実在パスへ修正するか、削除済みであれば記述を整理する",
                    )


def check_report(root: Path, docs: dict, pre_review: bool = False, phase: str | None = None) -> Section:
    """SWP6の5〜6章が、4章の全TCについて記入されているかを見る。

    評価区分の試行回数・1回試行の禁止は `agent_def_check.py eval` が正である。
    本チェックはSWP6内の転記欠落（5.3にEV-IDが無いこと）、5.2 Carry-over 書式・自動禁止、
    6.2 Conditional Pass 受理条件、REV101/BUG101 未解決 High 項目、
    Phase 1〜3 未到達スキップ、および Phase 4 未実施文言残存を検証する。
    対応機能ID（トレーサビリティ）：UNIT-003 (REQ-002), UNIT-005 (REQ-005), v7.3.6: UNIT-010 (REQ-009)
    """
    sec = Section("5. 総合テスト報告書の完成（Phase 4専用）")
    eff_phase = phase if phase in ("1", "2", "3", "4") else _detect_phase_from_summary(root)
    if eff_phase in ("1", "2", "3"):
        sec.note("Phase {}（Phase 4 未到達）のため報告書検証をスキップした（対象外）。".format(eff_phase))
        return sec
    swp6 = docs.get("SWP6")
    if swp6 is None:
        sec.add(HIGH, "docs/artifacts", "SWP6 が未作成のため報告書を検証できない",
                "Phase 4の前に計画承認済のSWP6が必要")
        return sec

    plan_header, plan_rows = swp6.tc_table()
    res_header, res_rows = swp6.result_tc_table()
    if not plan_rows:
        sec.add(HIGH, swp6.rel, "4章のテスト項目表（対象要件列を持つ表）が見つからない",
                "計画側のテスト項目をSWP6に残す")
        return sec

    col_kind = swp6.column(plan_header, "実行区分")
    plan_ids = []
    plan_kind_map = {}
    for lineno, cells in plan_rows:
        ids = normalize_id_list(cells[0], "TC")
        if not ids or ids[0].endswith("-EX"):
            continue
        plan_ids.append((ids[0], lineno, cells))
        plan_kind_map[ids[0]] = cells[col_kind] if 0 <= col_kind < len(cells) else ""

    res_col = swp6.column(res_header, "検査結果") if res_header else -1
    res_map = {}
    fail_found = False
    invalid_carryover_found = False
    for lineno, cells in res_rows:
        ids = normalize_id_list(cells[0], "TC")
        if not ids:
            continue
        cell_val = cells[res_col] if 0 <= res_col < len(cells) else ""
        pf, err_msg = _classify_report_result(cell_val, plan_kind_map.get(ids[0], ""))
        if err_msg:
            invalid_carryover_found = True
            sec.add(HIGH, "{}:{} / {}".format(swp6.rel, lineno, ids[0]),
                    err_msg,
                    "自動テストは全件実行し、非影響・非スモーク手動TCのみ Carry-over（vX.Y Pass / 影響なし）を記載する")
        res_map[ids[0]] = (lineno, pf)
        if pf == "Fail":
            fail_found = True

    if not res_rows:
        sec.add(HIGH, swp6.rel, "5.2の結果表（検査結果列）が無い、またはTC-ID行が0件",
                "Phase 4でAIが全TCの結果を5.2に記入する")

    required_fail_or_missing = False
    for tc_id, lineno, _cells in plan_ids:
        loc = "{}:{} / {}".format(swp6.rel, lineno, tc_id)
        tc_kind = plan_kind_map.get(tc_id, "")
        is_required_kind = ("自動" in tc_kind) or ("評価" in tc_kind)
        if tc_id not in res_map:
            if is_required_kind:
                required_fail_or_missing = True
            sec.add(HIGH, loc, "4章のTC-IDが5.2の結果表に存在しない",
                    "AIが当該テストを実施し、5.2に1行追記する")
            continue
        _rl, pf = res_map[tc_id]
        if pf is None:
            if is_required_kind:
                required_fail_or_missing = True
            sec.add(HIGH, "{} / {}".format(swp6.rel, tc_id),
                    "5.2の検査結果が Pass または Fail（または正規 Carry-over）になっていない",
                    "プレースホルダ（Pass / Fail）のままにせず、実施結果を1つ書く")
        elif is_required_kind and pf in ("Fail", "InvalidCarryOver"):
            required_fail_or_missing = True

    # 評価IDの転記・合否確認（試行回数の正は agent_def_check.py eval）
    eval_fail = False
    def_h, def_rows = swp6.ev_table(result=False)
    _res_h, ev_res_rows = swp6.ev_table(result=True)
    ev_judge_col = swp6.column(_res_h, "判定") if _res_h else -1
    for _lineno, cells in ev_res_rows:
        cell = cells[ev_judge_col] if 0 <= ev_judge_col < len(cells) else ""
        if "不合格" in cell or (0 <= ev_judge_col and "合格" not in cell):
            eval_fail = True

    def_ids = []
    for lineno, cells in def_rows:
        m = re.search(r"\bEV-\d{1,4}\b", cells[0] or "")
        if m:
            def_ids.append((m.group(0), lineno))
    res_ids = set()
    for _, cells in ev_res_rows:
        m = re.search(r"\bEV-\d{1,4}\b", cells[0] or "")
        if m:
            res_ids.add(m.group(0))
    if def_ids:
        sec.note("評価IDの試行回数・1回試行の禁止は agent_def_check.py eval が正。"
                 "本チェックは5.3への転記欠落のみを見る。")
        for evid, lineno in def_ids:
            if evid not in res_ids:
                eval_fail = True
                sec.add(HIGH, "{}:{} / {}".format(swp6.rel, lineno, evid),
                        "4.3の評価IDが5.3の結果表に存在しない",
                        "eval_report.md の集計をSWP6の5.3へ転記する")

    # REV101 / BUG101 の未解決 High 項目を報告書ゲートでも検証する（--pre-review 時は再確認待ちのみ要確認）
    _targets, status_records = _scan_status_records(root)
    closed_bug_ids: set[str] = set()
    if status_records:
        high_open_cnt = 0
        open_cnt = 0
        closed_cnt = 0
        for r in status_records:
            if r["is_open"]:
                open_cnt += 1
                if r["is_high_open"]:
                    if pre_review and _is_waiting_recheck(r["status"]):
                        sec.add(
                            CHECK,
                            "{}:{} / {}".format(r["file"], r["lineno"], r["id"]),
                            "レビュー再確認待ちの重要度 High 項目（mode=pre-review / ステータス: {}）".format(r["status"]),
                            ROLE_SEPARATION_HINT,
                        )
                    else:
                        high_open_cnt += 1
                        sec.add(
                            HIGH,
                            "{}:{} / {}".format(r["file"], r["lineno"], r["id"]),
                            "未解決の重要度 High 項目が残っている（ステータス: {}）".format(r["status"]),
                            ROLE_SEPARATION_HINT,
                        )
            else:
                closed_cnt += 1
                if Path(r["file"]).name.startswith("BUG101"):
                    closed_bug_ids.add(r["id"])
        sec.note(
            "帳票（REV101/BUG101）照合: 抽出 {} 件 / クローズ {} 件 / 未解決 {} 件（うちHigh {} 件）".format(
                len(status_records), closed_cnt, open_cnt, high_open_cnt
            )
        )

    # BUG101 で Closed の ID に「再確認待ち」「未解決」「対応中」が SWP6 / TM101 の同一行へ残留していないか検査 (IMP-035)
    if closed_bug_ids:
        check_docs = [swp6]
        tm_path = find_artifact(root, "TM101")
        if tm_path is not None:
            check_docs.append(Document("TM101", tm_path, root))
        residual_words = ("再確認待ち", "未解決", "対応中")
        for cdoc in check_docs:
            for lineno, ln in enumerate(cdoc.lines, start=1):
                if cdoc.kinds[lineno - 1] != "text":
                    continue
                if not any(w in ln for w in residual_words):
                    continue
                if not (ln.lstrip().startswith("|") or re.match(r"^\s*[-*+]\s+", ln)):
                    continue
                for bid in sorted(closed_bug_ids):
                    if re.search(rf"\b{re.escape(bid)}\b", ln):
                        sec.add(
                            MID,
                            "{}:{} / {}".format(cdoc.rel, lineno, bid),
                            "BUG101 でクローズ済の {} と「再確認待ち/未解決/対応中」表記が同一行に残留している".format(bid),
                            "BUG101 の最新ステータスに合わせて表記を同期更新する",
                        )

    # 6.2 総合判定（Pass / Conditional Pass / 条件付きPass / Fail）
    judge_lines = _extract_swp6_judge_lines(swp6)
    judge = None
    for _lineno, ln in judge_lines:
        if PLACEHOLDER_JUDGE_RE.search(ln):
            continue  # 「判定: Pass / Conditional Pass / Fail」のスラッシュ区切りプレースホルダのみ除外 (IMP-030)
        m = JUDGE_RE.search(ln)
        if m:
            norm = re.sub(r"\s+", " ", m.group(1)).strip().lower()
            if norm in ("conditional pass", "条件付きpass", "条件付き pass"):
                judge = "Conditional Pass"
            elif norm == "pass":
                judge = "Pass"
            elif norm == "fail":
                judge = "Fail"
    if judge is None:
        sec.add(HIGH, "{} / 6.2".format(swp6.rel),
                "6.2の総合判定（判定: Pass / Conditional Pass / Fail）が未記入",
                "3.1の基準と5章の結果からAIが総合判定を書く")
    else:
        if judge == "Conditional Pass":
            cond_text = _extract_remaining_conditions(judge_lines)
            if not _is_valid_remaining_conditions(cond_text):
                sec.add(HIGH, "{} / 6.2".format(swp6.rel),
                        "判定: Conditional Pass だが「残る条件」が未記入または空欄である",
                        "6.2節付近に「残る条件: <実機確認待ち等の具体内容>」を非空で明記する")
            if fail_found or eval_fail or invalid_carryover_found or required_fail_or_missing:
                sec.add(HIGH, "{} / 6.2".format(swp6.rel),
                        "必須テスト（自動/評価）または5章結果に Fail・未実施・不正Carry-overがあるため Conditional Pass を受理できない",
                        "自動・評価の必須テストを全件 Pass にしてから再判定する")
        elif (fail_found or eval_fail or invalid_carryover_found) and judge == "Pass":
            sec.add(HIGH, "{} / 6.2".format(swp6.rel),
                    "5章にFail・不正Carry-overまたは評価不合格があるのに総合判定がPassである",
                    "3.1の基準に合わせて判定をFailにするか、原因を解消して再実施する")
        if (not fail_found) and (not eval_fail) and (not invalid_carryover_found) and plan_ids and judge == "Fail":
            # すべての5.2がPassまたは正規Carry-overで評価も不合格なし
            all_pass = plan_ids and all(
                res_map.get(tc_id, (0, None))[1] in ("Pass", "Carry-over") for tc_id, _, _ in plan_ids)
            if all_pass:
                sec.add(HIGH, "{} / 6.2".format(swp6.rel),
                        "5章がすべてPass（または正規Carry-over）なのに総合判定がFailである",
                        "3.1の基準と矛盾しない判定にする")

    if plan_ids:
        filled = sum(1 for tc_id, _, _ in plan_ids
                     if res_map.get(tc_id, (0, None))[1] in ("Pass", "Carry-over", "Fail"))
        sec.note("報告書 TC結果: {}/{} 件が Pass / Carry-over または Fail".format(filled, len(plan_ids)))
    _scan_stale_phase4_phrases(root, swp6, sec)
    _scan_process_state_files(root, sec, pre_review=pre_review)
    return sec

def load_docs(root: Path) -> dict:
    docs = {}
    for doc_id, (prefix, _) in DOC_SPECS.items():
        path = find_artifact(root, prefix)
        if path is not None:
            docs[doc_id] = Document(doc_id, path, root)
    return docs


def build_report(
    root: Path,
    command: str,
    open_only: bool = False,
    pre_review: bool = False,
    phase: str | None = None,
) -> tuple[str, str, dict]:
    docs = load_docs(root)
    eff_phase = phase or "all"
    sections = []
    if command in ("all", "trace"):
        sections.append(check_trace(root, docs, phase=eff_phase))
    if command in ("all", "lint"):
        sections.append(check_lint(root, docs, phase=eff_phase))
    if command in ("all", "code"):
        sections.append(check_code(root, docs))
    if command in ("all", "status"):
        sections.append(check_status(root, open_only=open_only, pre_review=pre_review))
    if command == "report":
        sections.append(check_report(root, docs, pre_review=pre_review, phase=phase))

    totals = {HIGH: 0, MID: 0, CHECK: 0}
    for sec in sections:
        for key, value in sec.counts().items():
            totals[key] = totals.get(key, 0) + value

    verdict = "NG（High指摘あり）" if totals[HIGH] else (
        "要対応（Mid指摘あり）" if totals[MID] else "OK")
    mode_tag = " | mode=pre-review" if pre_review else ""
    summary = "DADA-CHECK: {} | High {} / Mid {} / 要確認 {}{} | 対象: {}".format(
        verdict, totals[HIGH], totals[MID], totals[CHECK], mode_tag,
        ", ".join(sorted(docs)) or "文書未作成")

    header = [
        "# DADA 機械チェック結果",
        "",
        "- 実行日時: {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        "- 実行コマンド: `dada_check.py {}`".format(command),
        "- 判定: **{}**（High {} / Mid {} / 要確認 {}）".format(
            verdict, totals[HIGH], totals[MID], totals[CHECK]),
        "",
        "> High = 後工程を開始できない欠陥 / Mid = 品質を損なうが工程は進められる /"
        " 要確認 = 機械判定できないため人間またはAIの判断が必要。",
        "",
        "",
    ]
    body = "\n\n".join(sec.render() for sec in sections)
    return "\n".join(header) + body + "\n", summary, totals


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="DADAプロセスの開発文書とコードを機械的に検証する。")
    parser.add_argument("command", nargs="?", default="all",
                        choices=["all", "trace", "lint", "code", "status", "report"])
    parser.add_argument("--root", default=None, help="リポジトリルート")
    parser.add_argument("--summary", action="store_true", help="サマリ1行のみ出力する")
    parser.add_argument("--no-report", action="store_true",
                        help="docs/process/check_report.md を書き出さない")
    parser.add_argument("--open-only", action="store_true",
                        help="status 指定時に解決済み行を除外し未解決行のみをコンパクト出力する")
    parser.add_argument("--pre-review", action="store_true",
                        help="独立レビュー前モード（解決済（再確認待ち）の High のみ要確認扱いとする）")
    parser.add_argument("--phase", default=None, choices=["1", "2", "3", "4", "all"],
                        help="対象フェーズ（未到達フェーズの誤検知を抑止。report 未指定時は last_phase_summary.md 参照）")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    if not root.is_dir():
        print("エラー: ルートディレクトリが見つからない: {}".format(root), file=sys.stderr)
        return 2

    report, summary, totals = build_report(
        root, args.command, open_only=args.open_only, pre_review=args.pre_review, phase=args.phase
    )

    if not args.no_report:
        out_dir = root / "docs" / "process"
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / "check_report.md").write_text(report, encoding="utf-8")
        except OSError as exc:
            print("警告: レポートを書き出せなかった: {}".format(exc), file=sys.stderr)

    if args.summary:
        print(summary)
    else:
        print(report)
        print(summary)
    return 1 if totals[HIGH] else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
