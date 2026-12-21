#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_agent_def_check.py
バージョン番号：1.0.0
作成日：2026-11-24
プログラマ名：DADA Programmer Agent
ファイルの概要：
    エージェント定義チェッカ（tools/agent_def_check.py / UNIT-010）の
    ワークスペース憲法12,288 bytes上限検査・必須4原則キーワード検査・
    キャッシュパス除外（.verify_cache.json, benchmark_report.md）を検証する単体テストスイート。
対応機能ID（トレーサビリティ）：
    UNIT-010 (REQ-001, REQ-005) / TC-001, TC-002
    UNIT-006 (REQ-004, REQ-005) / TC-004, TC-006, TC-015, TC-016, TC-017
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import agent_def_check  # noqa: E402


def _make_base_agents_root(root: Path, agents_content: str | bytes, ref_exists: bool = True) -> None:
    """
    関数名：_make_base_agents_root
    戻り値：なし
    引数：root (Path), agents_content (str | bytes), ref_exists (bool)
    関数の概要：AGENTS.md とテスト用 SKILL.md を持つ最小エージェント定義ルートを構築する。
    対応機能ID（トレーサビリティ）：UNIT-010 (TC-001, TC-002)
    """
    agents_dir = root / ".agents"
    skill_dir = agents_dir / "skills" / "sample-skill"
    skill_dir.mkdir(parents=True, exist_ok=True)
    if isinstance(agents_content, bytes):
        (agents_dir / "AGENTS.md").write_bytes(agents_content)
    else:
        (agents_dir / "AGENTS.md").write_text(agents_content, encoding="utf-8")

    ref_file = root / "docs" / "guidelines" / "ref.md"
    ref_file.parent.mkdir(parents=True, exist_ok=True)
    if ref_exists:
        ref_file.write_text("# ref\n", encoding="utf-8")

    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: sample-skill\n"
        "description: テスト用のサンプルスキル定義ファイルです。\n"
        "---\n\n"
        "参照: `docs/guidelines/ref.md`\n"
        "出力先キャッシュ: `docs/process/.verify_cache.json` / `docs/process/benchmark_report.md` / "
        "`docs/process/phase_metrics.jsonl` / `docs/process/.regression_baseline.json` / "
        "`docs/process/revision_benchmark_report.md` / `docs/process/autoloop_log.md`\n\n"
        "## 禁止事項\n- 禁止事項テスト。\n",
        encoding="utf-8",
    )


class TestAgentDefCheckUnit010(unittest.TestCase):
    """UNIT-010 agent_def_check.py 拡張検証の単体テスト（TC-001, TC-002）。"""

    def test_tc001_valid_agents_md_at_12288_bytes_boundary_returns_zero(self) -> None:
        """TC-001 (UNIT-010 / REQ-001): 12,288 bytes境界内憲法・4原則完備・キャッシュ除外で終了コード0を検証する。"""
        # Arrange (準備): 4原則を含み厳密に UTF-8 12,288 bytes の .agents/AGENTS.md を構築する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            header = (
                "# 憲法\n"
                "- ドキュメント絶対主義\n"
                "- 承認ゲート\n"
                "- アテンション-リセット\n"
                "- 役割の純化\n"
            )
            header_bytes = header.encode("utf-8")
            padded = header_bytes + b"a" * (12288 - len(header_bytes))
            _make_base_agents_root(root, padded, ref_exists=True)
            self.assertEqual((root / ".agents" / "AGENTS.md").stat().st_size, 12288)

            # Act (実行): agent_def_check.py skill を実行する
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = agent_def_check.main(["skill", "--root", str(root), "--no-report"])

        # Assert (検証): 12,288 bytesちょうどかつ生成物キャッシュパス無視により終了コード0を返すこと
        self.assertEqual(rc, 0, msg=out_buf.getvalue())
        self.assertIn("High 0", out_buf.getvalue())

    def test_tc002_exceeded_12289_bytes_missing_principle_or_dead_link_returns_one(self) -> None:
        """TC-002 (UNIT-010 / REQ-001): 12,289B超過・4原則欠落・参照欠損で終了コード1を検証する。"""
        # Arrange (準備): (1) 12,289 bytes超過、(2) 原則欠落、(3) 参照先欠損 の3パターンを準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_over = Path(tmpdir) / "over"
            base = (
                "# 憲法\n"
                "- ドキュメント絶対主義\n"
                "- 承認ゲート\n"
                "- アテンション-リセット\n"
                "- 役割の純化\n"
            )
            base_bytes = base.encode("utf-8")
            over_bytes = base_bytes + b"a" * (12289 - len(base_bytes))
            _make_base_agents_root(root_over, over_bytes, ref_exists=True)

            root_missing_kw = Path(tmpdir) / "missing_kw"
            _make_base_agents_root(
                root_missing_kw,
                "# 憲法\n- ドキュメント絶対主義\n- 承認ゲート\n- アテンション\n",  # 役割の純化が欠落
                ref_exists=True,
            )

            root_dead_ref = Path(tmpdir) / "dead_ref"
            _make_base_agents_root(
                root_dead_ref,
                base,
                ref_exists=False,  # docs/guidelines/ref.md が不在
            )

            # Act (実行): それぞれに対して agent_def_check.py skill を実行する
            out_over = io.StringIO()
            with redirect_stdout(out_over):
                rc_over = agent_def_check.main(["skill", "--root", str(root_over), "--no-report"])

            out_kw = io.StringIO()
            with redirect_stdout(out_kw):
                rc_kw = agent_def_check.main(["skill", "--root", str(root_missing_kw), "--no-report"])

            out_ref = io.StringIO()
            with redirect_stdout(out_ref):
                rc_ref = agent_def_check.main(["skill", "--root", str(root_dead_ref), "--no-report"])

        # Assert (検証): すべて High 指摘が検出され終了コード1を返すこと
        self.assertEqual(rc_over, 1)
        self.assertIn("12289", out_over.getvalue())
        self.assertEqual(rc_kw, 1)
        self.assertIn("役割の純化", out_kw.getvalue())
        self.assertEqual(rc_ref, 1)
        self.assertIn("docs/guidelines/ref.md", out_ref.getvalue())

    def test_eval_carryover_format_and_single_trial_detection(self) -> None:
        """UNIT-006 (REQ-005): eval_report.md の正規 Carry-over 合格・不正 Carry-over 及び 1回試行 High 検知を検証する。"""
        # Arrange (準備): (1) 正規Carry-over合格、(2) 不正Carry-over、(3) 1回試行違反 の3パターンを準備する
        with tempfile.TemporaryDirectory() as tmpdir:
            for name, ev_line, expected_rc in (
                ("valid_co", "| EV-001 | TC-001 | 10回 | 10回 | 100% | 90%以上 | Carry-over（v1.0 Pass / 影響なし） |\n", 0),
                ("bad_co", "| EV-001 | TC-001 | 10回 | 10回 | 100% | 90%以上 | Carry-over |\n", 1),
                ("one_trial", "| EV-001 | TC-001 | 1回 | 1回 | 100% | 90%以上 | 合格 |\n", 1),
            ):
                root = Path(tmpdir) / name
                _make_base_agents_root(
                    root,
                    "# 憲法\n- ドキュメント絶対主義\n- 承認ゲート\n- アテンション\n- 役割の純化\n",
                )
                art = root / "docs" / "artifacts"
                art.mkdir(parents=True, exist_ok=True)
                (art / "SWP6_テスト.md").write_text(
                    "# SWP6\n| 評価ID | 対応TC |\n| :--- | :--- |\n| EV-001 | TC-001 |\n",
                    encoding="utf-8",
                )
                proc = root / "docs" / "process"
                proc.mkdir(parents=True, exist_ok=True)
                (proc / "eval_report.md").write_text(
                    "# Eval\n| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |\n"
                    "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                    + ev_line,
                    encoding="utf-8",
                )

                # Act (実行): agent_def_check.py eval を実行する
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = agent_def_check.main(["eval", "--root", str(root), "--no-report"])

                # Assert (検証): 期待どおり 0 または 1 が返ること
                self.assertEqual(rc, expected_rc, msg=f"{name}: {out_buf.getvalue()}")

    def test_tc004_tc006_sub_bullet_unit_and_escaped_pipe_eval_table(self) -> None:
        """TC-004 / TC-006 (UNIT-006 / REQ-002, REQ-003): 成果物パス等のサブ箇条書き結合とeval_report内縦棒解析を検証する。"""
        # Arrange (準備): 成果物パス・公開IFにサブ箇条書きを持つSW205と、`\|`入りeval_reportを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            _make_base_agents_root(
                root,
                "# 憲法\n- ドキュメント絶対主義\n- 承認ゲート\n- アテンション\n- 役割の純化\n",
            )
            (root / "tools").mkdir(parents=True, exist_ok=True)
            (root / "tools" / "sample_unit.py").write_text("# UNIT-001\n", encoding="utf-8")
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True, exist_ok=True)
            (art / "SW205_設計書.md").write_text(
                "# SW205\n#### UNIT-001: サンプル\n"
                "- **レイヤー**: プログラム\n"
                "- **成果物パス**:\n"
                "  - 主実装: `tools/sample_unit.py`\n"
                "- **公開インターフェース**:\n"
                "  - **入力**: サンプル文字列\n",
                encoding="utf-8",
            )
            (art / "SWP6_テスト.md").write_text(
                "# SWP6\n| 評価ID | 対応TC |\n| :--- | :--- |\n| EV-001 | TC-001 |\n",
                encoding="utf-8",
            )
            proc = root / "docs" / "process"
            proc.mkdir(parents=True, exist_ok=True)
            (proc / "eval_report.md").write_text(
                "# Eval\n| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| EV-001 | TC-001 | 5回 | 5回 | 100% | `80%|高` と \\| 基準 | 合格 |\n",
                encoding="utf-8",
            )

            # Act (実行): agent_def_check.py unit および eval を実行する
            out_unit = io.StringIO()
            with redirect_stdout(out_unit):
                rc_unit = agent_def_check.main(["unit", "--root", str(root), "--no-report"])
            out_eval = io.StringIO()
            with redirect_stdout(out_eval):
                rc_eval = agent_def_check.main(["eval", "--root", str(root), "--no-report"])

        # Assert (検証): 両サブコマンドとも High 0 / Mid 0 で終了コード0となること
        self.assertEqual(rc_unit, 0, msg=out_unit.getvalue())
        self.assertEqual(rc_eval, 0, msg=out_eval.getvalue())
        self.assertIn("High 0 / Mid 0", out_unit.getvalue())
        self.assertIn("High 0 / Mid 0", out_eval.getvalue())

    def test_tc015_tc016_check_eval_unstarted_note_vs_started_mid(self) -> None:
        """TC-015 / TC-016 (UNIT-006 / REQ-008): 評価未着手時NOTE扱い、着手後未記録Mid、1回試行Highを検証する。"""
        # Arrange (準備): (1) Phase 2未着手(SW205なし・eval_reportなし), (2) 評価着手後EV-002未記録 の2環境を作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root_p2 = Path(tmpdir) / "p2"
            (root_p2 / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
            (root_p2 / "docs" / "artifacts" / "SWP6_テスト.md").write_text(
                "# SWP6\n| 評価ID | 対応TC |\n| :--- | :--- |\n| EV-001 | TC-001 |\n",
                encoding="utf-8",
            )

            root_p4 = Path(tmpdir) / "p4"
            (root_p4 / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
            (root_p4 / "docs" / "process").mkdir(parents=True, exist_ok=True)
            (root_p4 / "docs" / "artifacts" / "SW205_設計書.md").write_text(
                "# SW205\n- **承認状態**: 承認済\n", encoding="utf-8"
            )
            (root_p4 / "docs" / "artifacts" / "SWP6_テスト.md").write_text(
                "# SWP6\n| 評価ID | 対応TC |\n| :--- | :--- |\n| EV-001 | TC-001 |\n| EV-002 | TC-002 |\n",
                encoding="utf-8",
            )
            (root_p4 / "docs" / "process" / "eval_report.md").write_text(
                "# Eval\n| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| EV-001 | TC-001 | 5回 | 5回 | 100% | 80%以上 | 合格 |\n",
                encoding="utf-8",
            )

            # Act (実行): 評価未着手環境および評価着手済み環境に対して check_eval を実行する
            sec_p2 = agent_def_check.check_eval(root_p2)
            sec_p4 = agent_def_check.check_eval(root_p4)

        # Assert (検証): 未着手時は High 0 / Mid 0 + NOTE、着手後未記録 EV-002 は Mid となること
        self.assertEqual(sec_p2.counts().get(agent_def_check.HIGH, 0), 0)
        self.assertEqual(sec_p2.counts().get(agent_def_check.MID, 0), 0)
        self.assertTrue(any("NOTE 扱い" in n for n in sec_p2.notes))
        self.assertEqual(sec_p4.counts().get(agent_def_check.MID, 0), 1)
        self.assertTrue(any("EV-002" in f.location for f in sec_p4.findings))

    def test_tc017_eval_logs_separation_and_schema_validation(self) -> None:
        """TC-017 (UNIT-006 / REQ-004): eval_logs/ の中間ファイル混入・破損JSON・必須12キー欠落の検知と正常JSON合格を検証する。"""
        # Arrange (準備): 正常12キーJSON単体ケースと5種の混入・不正JSONケースを構築する
        valid_payload = {
            "ev_id": "EV-001",
            "trial_index": 1,
            "definition_sha256": "a" * 64,
            "status": "PASS",
            "judge_source": "decision2",
            "score": 0.95,
            "needs_llm_judge": False,
            "rubric_results": [{"id": "R1", "passed": 1, "reason": "ok"}],
            "retries_used": 0,
            "output_chars": 1200,
            "full_file_ref": None,
            "error_summary": "",
        }

        def _setup_eval_root(case_dir: Path) -> Path:
            _make_base_agents_root(
                case_dir,
                "# 憲法\n- ドキュメント絶対主義\n- 承認ゲート\n- アテンション\n- 役割の純化\n",
            )
            art = case_dir / "docs" / "artifacts"
            art.mkdir(parents=True, exist_ok=True)
            (art / "SW205_設計書.md").write_text("# SW205\n- **承認状態**: 承認済\n", encoding="utf-8")
            (art / "SWP6_テスト.md").write_text(
                "# SWP6\n| 評価ID | 対応TC |\n| :--- | :--- |\n| EV-001 | TC-001 |\n",
                encoding="utf-8",
            )
            proc = case_dir / "docs" / "process"
            proc.mkdir(parents=True, exist_ok=True)
            (proc / "eval_report.md").write_text(
                "# Eval\n| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| EV-001 | TC-001 | 5回 | 5回 | 100% | 80%以上 | 合格 |\n",
                encoding="utf-8",
            )
            logs_dir = case_dir / "eval_logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            return logs_dir

        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)

            # 正常系: 12キー完備のJSONのみ
            logs_ok = _setup_eval_root(base / "ok")
            (logs_ok / "EV-001_trial_01.json").write_text(
                json.dumps(valid_payload, ensure_ascii=False), encoding="utf-8"
            )

            # 異常系1: 構文破損JSON
            logs_broken = _setup_eval_root(base / "broken_json")
            (logs_broken / "EV-001_trial_01.json").write_text("{broken json", encoding="utf-8")

            # 異常系2: *.raw.txt 混入
            logs_raw = _setup_eval_root(base / "raw_txt")
            (logs_raw / "EV-001_trial_01.json").write_text(json.dumps(valid_payload), encoding="utf-8")
            (logs_raw / "EV-001_trial_01.raw.txt").write_text("raw response", encoding="utf-8")

            # 異常系3: *.tmp.json 混入
            logs_tmp = _setup_eval_root(base / "tmp_json")
            (logs_tmp / "EV-001_trial_01.tmp.json").write_text(json.dumps(valid_payload), encoding="utf-8")

            # 異常系4: prompt_* 混入
            logs_prompt = _setup_eval_root(base / "prompt_file")
            (logs_prompt / "prompt_EV-001.txt").write_text("prompt body", encoding="utf-8")

            # 異常系5: ADR-002 必須12キー欠落
            logs_missing_key = _setup_eval_root(base / "missing_key")
            incomplete = dict(valid_payload)
            del incomplete["error_summary"]
            del incomplete["definition_sha256"]
            (logs_missing_key / "EV-001_trial_01.json").write_text(
                json.dumps(incomplete), encoding="utf-8"
            )

            # Act (実行): 全6ケースで agent_def_check.main(["eval", ...]) を実行する
            results = {}
            for key in ("ok", "broken_json", "raw_txt", "tmp_json", "prompt_file", "missing_key"):
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = agent_def_check.main(["eval", "--root", str(base / key), "--no-report"])
                results[key] = (rc, out_buf.getvalue())

        # Assert (検証): 正常12キーJSONのみ終了コード0、混入・破損・キー欠落5ケースはすべて終了コード1となること
        self.assertEqual(results["ok"][0], 0, msg=results["ok"][1])
        self.assertIn("High 0", results["ok"][1])
        for bad_key in ("broken_json", "raw_txt", "tmp_json", "prompt_file", "missing_key"):
            rc_bad, out_bad = results[bad_key]
            self.assertEqual(rc_bad, 1, msg=f"{bad_key}: {out_bad}")
        self.assertIn("definition_sha256", results["missing_key"][1])
        self.assertIn("error_summary", results["missing_key"][1])


if __name__ == "__main__":
    unittest.main()
