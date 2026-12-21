#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v725_enhancements.py
バージョン番号：1.0.0
作成日：2026-12-13
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.5 プログラムレイヤー改修（UNIT-001〜UNIT-004）を検証する単体・結合テスト。
    TC-006〜TC-014（DOC-DEGRADE 影響展開、--target auto 自動判定とキャッシュ分離、
    3色DFSによるDAG循環誤検知根絶、Worktree git diff 失敗時 files ハッシュフォールバック、
    カンマ区切り ID 正規化、Mermaid sequenceDiagram / flowchart ノード計数精度）を検証する。
対応機能ID（トレーサビリティ）：
    UNIT-001, UNIT-002, UNIT-003, UNIT-004 (REQ-003, REQ-004, REQ-005, REQ-006)
    / TC-006, TC-007, TC-008, TC-009, TC-010, TC-011, TC-012, TC-013, TC-014
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import asdoq_lint  # noqa: E402
import dada_impact  # noqa: E402
import dada_regression  # noqa: E402
import dada_verify  # noqa: E402


def _build_v725_sample_repo(root: Path, dev_target: str = "従来型プログラム", cyclic: bool = False) -> None:
    """v7.2.5 検証用の模擬リポジトリ（SW105 / SWP6 / SW205 / src / tests / .agents）を構築する。"""
    art = root / "docs" / "artifacts"
    proc = root / "docs" / "process"
    src = root / "src"
    tst = root / "tests"
    sk = root / ".agents" / "skills" / "programmer"
    art.mkdir(parents=True, exist_ok=True)
    proc.mkdir(parents=True, exist_ok=True)
    src.mkdir(parents=True, exist_ok=True)
    tst.mkdir(parents=True, exist_ok=True)
    sk.mkdir(parents=True, exist_ok=True)

    (sk / "SKILL.md").write_text("---\nname: programmer\ndescription: sample\n---\n# Programmer\n", encoding="utf-8")
    for rev_name in ("REV101_Requirements.md", "REV101_Test.md", "REV101_Design.md", "BUG101_バグ管理表.md"):
        (art / rev_name).write_text("# 記録\n", encoding="utf-8")

    (art / "SW105_仕様.md").write_text(
        f"# 1. 概要\n- **開発対象**: {dev_target}\n目的は検証である。読み手は開発者とする。適用範囲は対象内とする。\n"
        "#### REQ-001: 基盤計算\n- **概要**: 10件を処理する。エラーを隠蔽しない。\n"
        "- **入力 / 処理 / 出力**: 入力を受け取り10件を処理して結果を出力する。\n"
        "- **異常系**: 不正入力時は停止する。\n"
        "- **検証条件 (Acceptance Criteria)**: 10件処理後に終了コード0を返すこと。\n"
        "- **優先度**: Must\n"
        "#### REQ-002: 出力整形\n- **概要**: 20件を出力する。空文字を許可しない。\n"
        "- **入力 / 処理 / 出力**: データを受け取り20件を整形して出力する。\n"
        "- **異常系**: 空文字時は終了コード1を返す。\n"
        "- **検証条件 (Acceptance Criteria)**: 20件出力後に終了コード0を返すこと。\n"
        "- **優先度**: Must\n"
        "#### REQ-003: 凍結監査\n- **概要**: 30件を記録する。改変しない。\n"
        "- **入力 / 処理 / 出力**: 監査記録を受け取り30件を保存して出力する。\n"
        "- **異常系**: 権限不足時は停止する。\n"
        "- **検証条件 (Acceptance Criteria)**: 30件記録後に終了コード0を返すこと。\n"
        "- **優先度**: Must\n",
        encoding="utf-8",
    )
    (art / "SWP6_テスト.md").write_text(
        "# SWP6\n## 4. 計画\n"
        "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        "| TC-001 | REQ-001 | 基盤試験 | なし | a | 10件 | 自動 |\n"
        "| TC-002 | REQ-002 | 出力試験 | なし | b | 20件 | 自動 |\n"
        "| TC-003 | REQ-003 | 凍結試験 | なし | c | 30件 | 自動 |\n",
        encoding="utf-8",
    )
    u1_dep = "UNIT-011" if cyclic else "なし"
    (art / "SW205_設計.md").write_text(
        "# SW205\n"
        "#### UNIT-001: 下位モジュールA\n"
        f"- **責務**: 処理A。\n- **対応要求**: REQ-001\n- **公開インターフェース**: 関数 `run_a()` を提供する。\n- **依存先**: {u1_dep}\n"
        "- **検証条件**: 10件処理時に終了コード0を返すこと。\n"
        "- **実装ファイルパス**: `src/mod_a.py`\n- **テストファイルパス**: `tests/test_a.py`\n\n"
        "#### UNIT-002: 下位モジュールB\n"
        "- **責務**: 処理B。\n- **対応要求**: REQ-002\n- **公開インターフェース**: 関数 `run_b()` を提供する。\n- **依存先**: なし\n"
        "- **検証条件**: 20件出力時に終了コード0を返すこと。\n"
        "- **実装ファイルパス**: `src/mod_b.py`\n- **テストファイルパス**: `tests/test_b.py`\n\n"
        "#### UNIT-011: 統合コントローラ\n"
        "- **責務**: AとBを統合呼び出しする。\n- **対応要求**: REQ-001, REQ-002\n- **公開インターフェース**: 関数 `run_ctrl()` を提供する。\n- **依存先**: UNIT-001, UNIT-002\n"
        "- **検証条件**: 統合処理時に終了コード0を返すこと。\n"
        "- **実装ファイルパス**: `src/ctrl.py`\n- **テストファイルパス**: `tests/test_ctrl.py`\n\n"
        "#### UNIT-012: 凍結独立モジュール\n"
        "- **責務**: 独立記録。\n- **対応要求**: REQ-003\n- **公開インターフェース**: 関数 `run_frozen()` を提供する。\n- **依存先**: なし\n"
        "- **検証条件**: 30件記録時に終了コード0を返すこと。\n"
        "- **実装ファイルパス**: `src/frozen.py`\n- **テストファイルパス**: `tests/test_frozen.py`\n",
        encoding="utf-8",
    )
    (src / "mod_a.py").write_text("# UNIT-001\n", encoding="utf-8")
    (src / "mod_b.py").write_text("# UNIT-002\n", encoding="utf-8")
    (src / "ctrl.py").write_text("# UNIT-011\n", encoding="utf-8")
    (src / "frozen.py").write_text("# UNIT-012\n", encoding="utf-8")
    (tst / "test_a.py").write_text("# TC-001 / UNIT-001\n", encoding="utf-8")
    (tst / "test_b.py").write_text("# TC-002 / UNIT-002\n", encoding="utf-8")
    (tst / "test_ctrl.py").write_text("# TC-001, TC-002 / UNIT-011\n", encoding="utf-8")
    (tst / "test_frozen.py").write_text("# TC-003 / UNIT-012\n", encoding="utf-8")


class TestDadaV725Enhancements(unittest.TestCase):
    """v7.2.5 UNIT-001〜UNIT-004 改修検証テスト（TC-006〜TC-014）。"""

    def test_tc006_changed_ids_expands_impact_to_verify_docs_and_allows_comma_mixed(self) -> None:
        """TC-006 (UNIT-003 / REQ-003): REQ-001更新に連動したUNIT-001/TC-001改訂でDOC-DEGRADE誤検知せず、REQ/TC/EV混在・カンマ区切りを許容する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_v725_sample_repo(root)
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])

            # REQ-001 と連動する TC-001 および UNIT-001 を正当に更新（REQ-003 / TC-003 / UNIT-012 は凍結維持）
            sw105_p = root / "docs" / "artifacts" / "SW105_仕様.md"
            sw105_p.write_text(
                sw105_p.read_text(encoding="utf-8").replace("10件を処理する。", "15件を処理する。"),
                encoding="utf-8",
            )
            (root / "docs" / "artifacts" / "SWP6_テスト.md").write_text(
                "# SWP6\n## 4. 計画\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | 基盤試験（改訂） | なし | a | 15件 | 自動 |\n"
                "| TC-002 | REQ-002 | 出力試験 | なし | b | 20件 | 自動 |\n"
                "| TC-003 | REQ-003 | 凍結試験 | なし | c | 30件 | 自動 |\n",
                encoding="utf-8",
            )
            sw205_txt = (root / "docs" / "artifacts" / "SW205_設計.md").read_text(encoding="utf-8")
            (root / "docs" / "artifacts" / "SW205_設計.md").write_text(
                sw205_txt.replace("処理A。", "処理A（15件対応）。"),
                encoding="utf-8",
            )

            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_verify.main([
                    "--root", str(root),
                    "--phase", "2",
                    "--decision1", "off",
                    "--changed-ids", "REQ-001,TC-001", "EV-001",
                ])

        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertNotIn("DOC-DEGRADE", out_buf.getvalue())

    def test_tc007_frozen_violation_still_detected_and_target_auto_skips_program_without_cache_leak(self) -> None:
        """TC-007 (UNIT-003 / REQ-003): 凍結ID改変のHigh検出と、--target autoによる従来型スキップ・未記入サマリー時次順位判定・キャッシュ分離を検証する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_v725_sample_repo(root, dev_target="従来型プログラム")
            # 未記入プレースホルダのみの last_phase_summary.md を配置 -> 次順位 SW105 開発対象欄から program 判定されること
            (root / "docs" / "process" / "last_phase_summary.md").write_text(
                "# Summary\n- **開発対象**: （従来型プログラム / エージェント定義）\n",
                encoding="utf-8",
            )
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])

            # 1. 未改変状態で --phase 4 --target auto -> program 判定で agent_def_check スキップ（Mid 0件）
            out_prog = io.StringIO()
            with redirect_stdout(out_prog):
                rc_prog = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--skip-report", "--target", "auto", "--decision1", "off",
                ])

            # 2. サマリーをエージェント定義へ確定変更（または --target agent）-> キャッシュ汚染せず実行切替されること
            (root / "docs" / "process" / "last_phase_summary.md").write_text(
                "# Summary\n- **開発対象**: エージェント定義\n",
                encoding="utf-8",
            )
            out_agent = io.StringIO()
            with redirect_stdout(out_agent):
                rc_agent = dada_verify.main([
                    "--root", str(root), "--phase", "4", "--skip-report", "--target", "auto", "--decision1", "off",
                ])

            # 3. 凍結REQ-003 を無断改変 -> DOC-DEGRADE High 検出（終了コード 1）
            sw105_p = root / "docs" / "artifacts" / "SW105_仕様.md"
            sw105_p.write_text(
                sw105_p.read_text(encoding="utf-8").replace("30件を記録する。", "99件を記録する。"),
                encoding="utf-8",
            )
            out_deg = io.StringIO()
            with redirect_stdout(out_deg):
                rc_deg = dada_verify.main([
                    "--root", str(root), "--phase", "1", "--decision1", "off", "--changed-ids", "REQ-001",
                ])

        self.assertEqual(rc_prog, 0, msg=out_prog.getvalue())
        self.assertIn("自動スキップした", out_prog.getvalue())
        self.assertEqual(rc_agent, 0, msg=out_agent.getvalue())
        self.assertNotIn("自動スキップした", out_agent.getvalue())
        self.assertIn("cache=MISS", out_agent.getvalue())
        self.assertEqual(rc_deg, 1, msg=out_deg.getvalue())
        self.assertIn("DOC-DEGRADE", out_deg.getvalue())

    def test_tc008_invalid_target_or_missing_baseline_returns_exit_code_2(self) -> None:
        """TC-008 (UNIT-003 / REQ-003): --target 不正値および不在ベースライン指定で終了コード2を返すことを検証する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_v725_sample_repo(root)

            err1 = io.StringIO()
            with redirect_stderr(err1):
                rc_bad_target = dada_verify.main(["--root", str(root), "--target", "invalid"])

            err2 = io.StringIO()
            with redirect_stderr(err2):
                rc_bad_base = dada_verify.main(["--root", str(root), "--baseline", "missing_base.json"])

        self.assertEqual(rc_bad_target, 2)
        self.assertEqual(rc_bad_base, 2)

    def test_tc009_dag_multi_seed_confluence_produces_zero_cycle_warnings(self) -> None:
        """TC-009 (UNIT-002 / REQ-004): UNIT-011 が UNIT-001/002 を呼ぶ単方向DAGへ複数シード指定しても循環誤検知0件かつカンマ区切り許容を検証する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_v725_sample_repo(root, cyclic=False)

            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_impact.main([
                    "analyze", "--ids", "REQ-001,REQ-002", "UNIT-011", "--root", str(root), "--format", "json",
                ])
            data = json.loads(out_buf.getvalue())

        self.assertEqual(rc, 0)
        self.assertEqual(data["cycle_warnings"], [])
        self.assertEqual(data["impacted_units"], ["UNIT-001", "UNIT-002", "UNIT-011"])
        self.assertNotIn("UNIT-012", data["impacted_units"])

    def test_tc010_true_cycle_detected_by_three_color_dfs(self) -> None:
        """TC-010 (UNIT-002 / REQ-004): 真の循環依存（UNIT-001 -> UNIT-011 -> UNIT-001）を3色DFSで確実に検知する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_v725_sample_repo(root, cyclic=True)

            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_impact.main(["analyze", "--ids", "REQ-001", "--root", str(root), "--format", "json"])
            data = json.loads(out_buf.getvalue())

        self.assertEqual(rc, 0)
        self.assertGreaterEqual(len(data["cycle_warnings"]), 1)
        self.assertTrue(any("循環依存" in w for w in data["cycle_warnings"]))

    def test_tc011_worktree_git_diff_fallback_uses_baseline_files_hashes(self) -> None:
        """TC-011 (UNIT-002 / REQ-004): git diff 失敗時に .regression_baseline.json の files ハッシュ比較へフォールバックすることを検証する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_v725_sample_repo(root)
            dada_regression.main(["snapshot", "--version", "1.0", "--root", str(root)])

            with mock.patch.object(dada_impact, "_git_changed_files", side_effect=dada_impact.ImpactError("not a git repository")):
                # (1) 許可ファイル src/mod_a.py のみ変更 -> 終了コード 0 + フォールバック記録
                (root / "src" / "mod_a.py").write_text("# UNIT-001\n# updated\n", encoding="utf-8")
                out_ok = io.StringIO()
                with redirect_stdout(out_ok):
                    rc_ok = dada_impact.main(["check", "--ids", "REQ-001", "--git-diff", "--root", str(root), "--format", "json"])
                data_ok = json.loads(out_ok.getvalue())

                # (2) 凍結ファイル src/frozen.py を変更 -> 終了コード 1 + 違反検出
                (root / "src" / "frozen.py").write_text("# UNIT-012\n# illegal edit\n", encoding="utf-8")
                out_ng = io.StringIO()
                with redirect_stdout(out_ng):
                    rc_ng = dada_impact.main(["check", "--ids", "REQ-001", "--git-diff", "--root", str(root)])

                # (3) ベースライン削除時 -> 終了コード 2
                (root / "docs" / "process" / ".regression_baseline.json").unlink()
                err_missing = io.StringIO()
                with redirect_stderr(err_missing):
                    rc_err = dada_impact.main(["check", "--ids", "REQ-001", "--git-diff", "--root", str(root)])

        self.assertEqual(rc_ok, 0)
        self.assertIn("フォールバック", data_ok.get("fallback_note", ""))
        self.assertEqual(rc_ng, 1, msg=out_ng.getvalue())
        self.assertIn("src/frozen.py", out_ng.getvalue())
        self.assertEqual(rc_err, 2)

    def test_tc012_regression_snapshot_records_files_excluding_temp_dirs_and_comma_ids(self) -> None:
        """TC-012 (UNIT-001 / REQ-004): snapshot の files 記録（node_modules/.git 除外）とカンマ区切り ID 正規化を検証する。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _build_v725_sample_repo(root)
            (root / "node_modules" / "pkg").mkdir(parents=True)
            (root / "node_modules" / "pkg" / "index.js").write_text("console.log(1)\n", encoding="utf-8")
            (root / ".git").mkdir()
            (root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")

            snap = dada_regression.create_snapshot(root, version="1.0", test_ids=["test_a,test_b"])
            bpath = root / "docs" / "process" / ".regression_baseline.json"
            saved = json.loads(bpath.read_text(encoding="utf-8"))

            # REQ-001,REQ-002 を同時変更してカンマ区切りで verify-docs
            sw105_p = root / "docs" / "artifacts" / "SW105_仕様.md"
            txt = sw105_p.read_text(encoding="utf-8")
            sw105_p.write_text(txt.replace("10件", "11件").replace("20件", "21件"), encoding="utf-8")

            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = dada_regression.main(["verify-docs", "--root", str(root), "--changed-ids", "REQ-001,REQ-002"])

        self.assertIn("files", snap)
        self.assertIn("src/mod_a.py", saved["files"])
        self.assertFalse(any(k.startswith(("node_modules/", ".git/")) for k in saved["files"]))
        self.assertEqual(saved["tests"]["unit_test_ids"], ["test_a", "test_b"])
        self.assertEqual(rc, 0, msg=out_buf.getvalue())

    def test_tc013_and_tc014_mermaid_node_counting_precision(self) -> None:
        """TC-013, TC-014 (UNIT-004 / REQ-005): sequenceDiagram メッセージ/Note 除外・flowchart 引用括弧除外と 11 ノード超過検出を検証する。"""
        ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")

        # 1. sequenceDiagram: 参加者4名で Note とメッセージ内に funcName(...) が多数含まれる
        seq_md = (
            "# 設計\n\n"
            "```mermaid\n"
            "sequenceDiagram\n"
            "    actor User\n"
            "    participant UI\n"
            "    participant Core\n"
            "    participant Store\n"
            "    Note over UI,Core: validateInput(a), parseConfig(b), buildState(c)\n"
            "    User->>UI: handleStart(ev1)\n"
            "    UI->>Core: dispatchAction(payload)\n"
            "    Core->>Store: saveSnapshot(id, data)\n"
            "    Store-->>Core: emitUpdated(ok)\n"
            "    Core-->>UI: renderView(state)\n"
            "    UI-->>User: notifyReady(msg)\n"
            "    Note right of Store: flushQueue(q), closeHandle(h)\n"
            "```\n"
            "図1：シーケンス\n"
        )
        res_seq = asdoq_lint.analyze_document_layer0(seq_md, ruleset, profile="sw205")
        self.assertEqual(res_seq["cross_reference"]["heading_figure_table_check"]["mermaid_over_10_nodes"], [])

        # 2. flowchart: 5ノード図（ラベル内に func(x) を含む） -> 超過なし
        flow_ok_md = (
            "# 設計\n\n"
            "```mermaid\n"
            "flowchart TD\n"
            '    A["parseArgs(argv)"] --> B["loadConfig(path)"]\n'
            '    B --> C["validateSchema(doc)"]\n'
            '    C --> D["renderReport(out)"]\n'
            '    D --> E["exitWithCode(0)"]\n'
            "```\n"
            "図2：フロー\n"
        )
        res_flow_ok = asdoq_lint.analyze_document_layer0(flow_ok_md, ruleset, profile="sw205")
        self.assertEqual(res_flow_ok["cross_reference"]["heading_figure_table_check"]["mermaid_over_10_nodes"], [])

        # 3. flowchart: 実ノード11個 -> 確実に超過検出
        edges_11 = "\n".join(f"    N{i} --> N{i+1}" for i in range(1, 11))
        flow_ng_md = f"# 設計\n\n```mermaid\nflowchart TD\n{edges_11}\n```\n図3：超過\n"
        res_flow_ng = asdoq_lint.analyze_document_layer0(flow_ng_md, ruleset, profile="sw205")
        over_list = res_flow_ng["cross_reference"]["heading_figure_table_check"]["mermaid_over_10_nodes"]
        self.assertEqual(len(over_list), 1)
        self.assertEqual(over_list[0]["node_count"], 11)


if __name__ == "__main__":
    unittest.main()
