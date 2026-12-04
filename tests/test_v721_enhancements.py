#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_v721_enhancements.py
バージョン番号：1.0.0
作成日：2026-12-04
プログラマ名：DADA Programmer Agent
ファイルの概要：
    DADAプロセス v7.2.1 改訂の単体・統合テストスイート。
    UNIT-001 (asdoq_lint.py), UNIT-002 (dada_verify.py), UNIT-003 (.agents/AGENTS.md),
    UNIT-004 (asdoq-reviewer), UNIT-005 (dada-process + 付随同期12ファイル), UNIT-006 (README.md)
    の検証条件（TC-001〜TC-006, TC-009, TC-011, TC-014, TC-015）を網羅検証する。
対応機能ID（トレーサビリティ）：
    UNIT-001, UNIT-002, UNIT-003, UNIT-004, UNIT-005, UNIT-006
    (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005 / TC-001〜TC-006, TC-009, TC-011, TC-014, TC-015)
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import agent_def_check  # noqa: E402
import asdoq_lint  # noqa: E402
import dada_verify  # noqa: E402


class _FakeHttpResponse:
    """urllib.request.urlopen モック用の簡易HTTPレスポンスオブジェクト。"""

    def __init__(self, payload: dict):
        self._raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def _make_success_decisions_payload(body_bytes: bytes) -> dict:
    """送信された questions キーすべてに対して決定論的な成功レスポンスを構築する。"""
    req = json.loads(body_bytes.decode("utf-8"))
    answers = {}
    for q_key, q_spec in req.get("questions", {}).items():
        q_type = q_spec.get("type", "noul")
        if q_type == "noul":
            answers[q_key] = {"type": "noul", "noul": 0.72, "confidence": 0.90}
        elif q_type == "choice":
            answers[q_key] = {
                "type": "choice",
                "choice": "C4_1",
                "probabilities": {"C4_1": 0.72, "other": 0.28},
                "confidence": 0.85,
            }
        else:
            answers[q_key] = {
                "type": "score",
                "score": 2.1,
                "probabilities": [0.15, 0.55, 0.30],
                "confidence": 0.88,
            }
    return {
        "answers": answers,
        "usage": {"total_input_tokens": 120, "total_output_tokens": 0},
    }


def _make_http_error(code: int, body_text: str) -> urllib.error.HTTPError:
    """指定ステータスコードと本文を持つ HTTPError を生成する。"""
    return urllib.error.HTTPError(
        url=asdoq_lint.DECISIONS_API_URL,
        code=code,
        msg=f"HTTP {code}",
        hdrs=None,
        fp=io.BytesIO(body_text.encode("utf-8")),
    )


class TestDecision1AutoAndFallbackUnit001Unit002(unittest.TestCase):
    """UNIT-001, UNIT-002 (REQ-001, REQ-002): --decision1 auto 既定と課金切れ自動フォールバック。"""

    def test_tc001_auto_default_key_priority_and_api_execution(self) -> None:
        """TC-001 (UNIT-001, UNIT-002 / REQ-001): auto既定で環境変数>.env.local>.env優先解決しon (api)実行する。"""
        # Arrange (準備): 環境変数/.env.local/.env の各優先順と疑似検証文書・HTTPモックを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / ".env").write_text('GEMINI_API_KEY="AIzaFromDotEnv0000000000"\n', encoding="utf-8")
            (root / ".env.local").write_text('GEMINI_API_KEY="AIzaFromDotEnvLocal00000"\n', encoding="utf-8")

            env_clean = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            # Act / Assert (実行・検証): .env.local > .env の優先解決を確認する
            with mock.patch.dict(os.environ, env_clean, clear=True):
                key_local, src_local = asdoq_lint.resolve_gemini_api_key(base_dir=root)
                self.assertEqual(key_local, "AIzaFromDotEnvLocal00000")
                self.assertEqual(src_local, "file:.env.local")

                (root / ".env.local").unlink()
                key_env_file, src_env_file = asdoq_lint.resolve_gemini_api_key(base_dir=root)
                self.assertEqual(key_env_file, "AIzaFromDotEnv0000000000")
                self.assertEqual(src_env_file, "file:.env")

            with mock.patch.dict(os.environ, {**env_clean, "GEMINI_API_KEY": "AIzaFromOsEnv0000000000"}, clear=True):
                key_os, src_os = asdoq_lint.resolve_gemini_api_key(base_dir=root)
                self.assertEqual(key_os, "AIzaFromOsEnv0000000000")
                self.assertEqual(src_os, "env:GEMINI_API_KEY")

                doc = root / "sample.md"
                doc.write_text(
                    "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n"
                    "- 処理は環境に応じて実行される場合がある。\n",
                    encoding="utf-8",
                )

                def _fake_urlopen(req, timeout=30.0):
                    return _FakeHttpResponse(_make_success_decisions_payload(req.data))

                # Act (実行): --decision1 省略で asdoq_lint と dada_verify を実行する
                with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen) as mock_open:
                    out_lint = io.StringIO()
                    with redirect_stdout(out_lint):
                        with mock.patch.object(asdoq_lint, "resolve_gemini_api_key", return_value=("AIzaFromOsEnv0000000000", "env:GEMINI_API_KEY")):
                            rc_lint = asdoq_lint.main(["--input", str(doc), "--profile", "general", "--summary"])

                    out_dv = io.StringIO()
                    with redirect_stdout(out_dv):
                        rc_dv = dada_verify.main(["--root", str(root), "--input", str(doc), "--profile", "general", "--summary"])

                # Assert (検証): 両CLIが on (api) で動作し終了コード 0/1 を返す
                self.assertGreaterEqual(mock_open.call_count, 2)
                self.assertIn(rc_lint, (0, 1))
                self.assertIn("DECISION1_MODE=on (api)", out_lint.getvalue())
                self.assertIn(rc_dv, (0, 1))
                self.assertIn("decision1=on (api)", out_dv.getvalue())

    def test_tc002_auto_default_without_key_runs_locally(self) -> None:
        """TC-002 (UNIT-001, UNIT-002 / REQ-001): auto既定でキー未設定・空文字時は外部通信0回でローカル実行する。"""
        # Arrange (準備): 空文字キー入り .env.local と検証用Markdownを作成する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / ".env.local").write_text('GEMINI_API_KEY=""\n', encoding="utf-8")
            doc = root / "doc.md"
            doc.write_text(
                "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n"
                "- 処理は条件に応じて実行される。\n",
                encoding="utf-8",
            )
            env_clean = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            # Act (実行): キー未設定環境下で両CLIを --decision1 省略実行する
            with mock.patch.dict(os.environ, env_clean, clear=True):
                with mock.patch("urllib.request.urlopen") as mock_open:
                    out_lint = io.StringIO()
                    with redirect_stdout(out_lint):
                        with mock.patch.object(asdoq_lint, "resolve_gemini_api_key", return_value=(None, "unset")):
                            rc_lint = asdoq_lint.main(["--input", str(doc), "--profile", "general", "--summary"])

                    out_dv = io.StringIO()
                    with redirect_stdout(out_dv):
                        rc_dv = dada_verify.main(["--root", str(root), "--input", str(doc), "--profile", "general", "--summary"])

            # Assert (検証): 外部通信0回・local_rule_fallback となることを検証する
            self.assertEqual(mock_open.call_count, 0)
            self.assertIn(rc_lint, (0, 1))
            self.assertIn("DECISION1_MODE=off (local_rule_fallback)", out_lint.getvalue())
            self.assertIn(rc_dv, (0, 1))
            self.assertIn("decision1=off (local_rule_fallback)", out_dv.getvalue())

    def test_tc003_explicit_off_on_and_invalid_value_compatibility(self) -> None:
        """TC-003 (UNIT-001, UNIT-002 / REQ-001): 明示off、キーなしon（0スライス含む）、不正--decision1値の後方互換を検証する。"""
        # Arrange (準備): 通常文書と疑義スライス0件文書を用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "doc.md"
            doc.write_text("# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n- 処理は実行される。\n", encoding="utf-8")
            clean_doc = root / "clean.md"
            clean_doc.write_text("# 1. 概要\n目的は確認である。\n", encoding="utf-8")

            env_clean = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            # Act / Assert (実行・検証): ケースA: APIキーあり + --decision1 off -> 外部通信0回
            with mock.patch.dict(os.environ, {**env_clean, "GEMINI_API_KEY": "AIzaKeyConfigured000000"}, clear=True):
                with mock.patch("urllib.request.urlopen") as mock_open:
                    out_dv = io.StringIO()
                    with redirect_stdout(out_dv):
                        rc_off = dada_verify.main([
                            "--root", str(root), "--input", str(doc), "--decision1", "off", "--summary"
                        ])
                self.assertEqual(mock_open.call_count, 0)
                self.assertIn(rc_off, (0, 1))
                self.assertIn("decision1=off (local_rule_fallback)", out_dv.getvalue())

            # Act / Assert (実行・検証): ケースB/C: APIキーなし + --decision1 on（asdoq_lint/dada_verify・0スライス含む）と不正値 -> 終了コード2
            with mock.patch.dict(os.environ, env_clean, clear=True):
                with mock.patch("urllib.request.urlopen") as mock_open:
                    with mock.patch.object(asdoq_lint, "resolve_gemini_api_key", return_value=(None, "unset")):
                        err_on_lint = io.StringIO()
                        with redirect_stderr(err_on_lint):
                            rc_on_lint = asdoq_lint.main(["--input", str(doc), "--decision1", "on"])

                        err_on_clean = io.StringIO()
                        with redirect_stderr(err_on_clean):
                            rc_on_clean = asdoq_lint.main(["--input", str(clean_doc), "--decision1", "on"])

                    err_on = io.StringIO()
                    with redirect_stderr(err_on):
                        rc_on = dada_verify.main(["--root", str(root), "--input", str(doc), "--decision1", "on"])

                    err_inv_lint = io.StringIO()
                    with redirect_stderr(err_inv_lint):
                        rc_inv_lint = asdoq_lint.main(["--input", str(doc), "--decision1", "invalid"])

                    err_inv_dv = io.StringIO()
                    with redirect_stderr(err_inv_dv):
                        rc_inv_dv = dada_verify.main(["--root", str(root), "--input", str(doc), "--decision1", "invalid"])

                self.assertEqual(mock_open.call_count, 0)
                self.assertEqual(rc_on_lint, 2)
                self.assertEqual(rc_on_clean, 2)
                self.assertEqual(rc_on, 2)
                self.assertEqual(rc_inv_lint, 2)
                self.assertEqual(rc_inv_dv, 2)

    def test_tc004_billing_quota_errors_trigger_zero_retry_fallback_and_redact_key(self) -> None:
        """TC-004 (UNIT-001, UNIT-002 / REQ-002): 402/403/400課金切れでリトライ0回即フォールバックしキー非露出を検証する。"""
        # Arrange (準備): 5パターンのHTTP課金・権限エラー（ダミーキー埋め込み）と検査文書を準備する
        dummy_key = "AIzaSecretBillingLeakTestKey99999"
        error_cases = [
            (402, f"Payment Required for key {dummy_key}"),
            (403, f"Permission denied for {dummy_key}"),
            (400, f'{{"error": {{"status": "RESOURCE_EXHAUSTED", "message": "quota exceeded {dummy_key}"}}}}'),
            (400, "billing_not_enabled on this project"),
            (400, "API_KEY_INVALID"),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "doc.md"
            doc.write_text(
                "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n"
                "- 処理は環境に応じて実行される場合がある。\n",
                encoding="utf-8",
            )
            ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")
            layer0 = asdoq_lint.analyze_document_layer0(doc.read_text(encoding="utf-8"), ruleset, profile="general")

            # Act / Assert (実行・検証): auto / on 双方でリトライ0回即切替と標準エラーのマスクを検証する
            for status_code, body_txt in error_cases:
                for mode in ("auto", "on"):
                    env_with_key = {**os.environ, "GEMINI_API_KEY": dummy_key}
                    with mock.patch.dict(os.environ, env_with_key, clear=True):
                        with mock.patch(
                            "urllib.request.urlopen",
                            side_effect=_make_http_error(status_code, body_txt),
                        ) as mock_open:
                            err_buf = io.StringIO()
                            out_buf = io.StringIO()
                            with redirect_stderr(err_buf), redirect_stdout(out_buf):
                                l1 = asdoq_lint.evaluate_layer1_decision1(
                                    candidate_slices=layer0["candidate_slices"],
                                    decision1_mode=mode,
                                    base_dir=root,
                                )
                            self.assertEqual(mock_open.call_count, 1, f"mode={mode}, code={status_code}")
                            self.assertEqual(l1["retry_count"], 0)
                            self.assertEqual(l1["decision1_mode"], "off (local_fallback_after_error)")
                            self.assertNotIn(dummy_key, err_buf.getvalue())
                            self.assertNotIn("AIzaSecret", err_buf.getvalue())
                            self.assertIn("[WARN]", err_buf.getvalue())

            # Act / Assert (実行・検証): dada_verify 経由でも終了コード0/1・レポート生キー非露出を検証する
            env_with_key = {**os.environ, "GEMINI_API_KEY": dummy_key}
            with mock.patch.dict(os.environ, env_with_key, clear=True):
                with mock.patch(
                    "urllib.request.urlopen",
                    side_effect=_make_http_error(402, f"billing disabled for {dummy_key}"),
                ) as mock_open:
                    err_dv = io.StringIO()
                    out_dv = io.StringIO()
                    with redirect_stderr(err_dv), redirect_stdout(out_dv):
                        rc_dv = dada_verify.main([
                            "--root", str(root), "--input", str(doc), "--decision1", "auto", "--summary"
                        ])
                report_text = (root / "docs" / "process" / "check_report.md").read_text(encoding="utf-8")
                self.assertEqual(mock_open.call_count, 1)
                self.assertIn(rc_dv, (0, 1))
                self.assertIn("decision1=off (local_fallback_after_error)", out_dv.getvalue())
                self.assertNotIn(dummy_key, err_dv.getvalue())
                self.assertNotIn(dummy_key, out_dv.getvalue())
                self.assertNotIn(dummy_key, report_text)

    def test_tc005_transient_retry_limit_multibatch_and_cache_key_isolation(self) -> None:
        """TC-005 (UNIT-001, UNIT-002 / REQ-002): 一時障害2回リトライ・途中バッチ抑止・連続文書引継ぎ・キャッシュ分離。"""
        # Arrange (準備): 一時障害モック・700スライス3バッチ・複数文書キャッシュ検証環境を用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            # Act / Assert (実行・検証): 1) 一時障害 (429 / TimeoutError / 不正JSON) で最大2回リトライ (計3回呼出)
            slices_single = [{"slice_id": "SLICE-001", "line": 1, "section": "概要", "text": "実行される場合がある。"}]
            for transient_exc in (
                _make_http_error(429, "rate limit"),
                TimeoutError("timed out"),
                json.JSONDecodeError("bad", "{", 1),
            ):
                client = asdoq_lint.RestDecision1Client(api_key="AIzaTransientKey00000000")
                with mock.patch("urllib.request.urlopen", side_effect=transient_exc) as mock_open:
                    if isinstance(transient_exc, json.JSONDecodeError):
                        with mock.patch.object(client, "evaluate_decisions", side_effect=transient_exc) as mock_eval:
                            err_b = io.StringIO()
                            with redirect_stderr(err_b):
                                res = asdoq_lint.evaluate_layer1_decision1(slices_single, decision1_mode="auto", client=client)
                            self.assertEqual(mock_eval.call_count, 3)
                    else:
                        err_b = io.StringIO()
                        with redirect_stderr(err_b):
                            res = asdoq_lint.evaluate_layer1_decision1(slices_single, decision1_mode="auto", client=client)
                        self.assertEqual(mock_open.call_count, 3)
                    self.assertEqual(res["retry_count"], 2)
                    self.assertEqual(res["decision1_mode"], "off (local_fallback_after_error)")

            # Act / Assert (実行・検証): 2) 複数バッチ (700スライス=3バッチ) の2バッチ目で402失敗 -> 3バッチ目はAPI呼出0回
            many_slices = [
                {"slice_id": f"SLICE-{i + 1:03d}", "line": i + 1, "section": "本文", "text": "実行される場合がある。"}
                for i in range(700)
            ]

            class _BatchFailSecondClient:
                def __init__(self):
                    self.calls = 0

                def evaluate_decisions(self, payload):
                    self.calls += 1
                    if self.calls == 2:
                        raise asdoq_lint._NonRetryableFallbackDecision1Error("HTTP 402: billing")
                    return _make_success_decisions_payload(json.dumps(payload).encode("utf-8"))

            batch_client = _BatchFailSecondClient()
            with redirect_stderr(io.StringIO()):
                batch_res = asdoq_lint.evaluate_layer1_decision1(many_slices, decision1_mode="auto", client=batch_client)
            self.assertEqual(batch_client.calls, 2)
            self.assertEqual(len(batch_res["evaluated_slices"]), 700)
            self.assertEqual(batch_res["decision1_mode"], "off (local_fallback_after_error)")

            # Act / Assert (実行・検証): 3) dada_verify の複数文書連続検証でのフォールバック引継ぎと api_key_configured キャッシュ分離
            art = root / "docs" / "artifacts"
            art.mkdir(parents=True, exist_ok=True)
            (art / "SW105_要求.md").write_text(
                "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内とする。\n"
                "#### REQ-001: テスト\n- **概要**: 条件に応じて実行される。\n"
                "- **入力 / 処理 / 出力**: 入力を受け取り処理して出力する。\n- **異常系**: 停止する。\n"
                "- **検証条件 (Acceptance Criteria)**: 終了コード0。\n- **優先度**: Must\n",
                encoding="utf-8",
            )
            (art / "SWP6_テスト.md").write_text(
                "# 1. 概要\nテスト項目は実行される場合がある。\n"
                "| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| TC-001 | REQ-001 | test | なし | a | 終了コード0 | 自動 |\n",
                encoding="utf-8",
            )

            env_clean = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            with mock.patch.dict(os.environ, env_clean, clear=True):
                out_no_key = io.StringIO()
                with redirect_stdout(out_no_key):
                    dada_verify.main(["--root", str(root), "--phase", "all", "--summary"])
                self.assertIn("decision1=off (local_rule_fallback)", out_no_key.getvalue())

            with mock.patch.dict(os.environ, {**env_clean, "GEMINI_API_KEY": "AIzaMultiDocKey00000000"}, clear=True):
                with mock.patch("urllib.request.urlopen", side_effect=_make_http_error(402, "billing")) as mock_open:
                    out_with_key = io.StringIO()
                    with redirect_stderr(io.StringIO()), redirect_stdout(out_with_key):
                        dada_verify.main(["--root", str(root), "--phase", "all", "--reuse-cache", "--summary"])
                self.assertEqual(mock_open.call_count, 1)
                self.assertIn("cache=MISS", out_with_key.getvalue())
                self.assertIn("decision1=off (local_fallback_after_error)", out_with_key.getvalue())


class TestNaturalLanguageConsistencyAndReadmeUnit003ToUnit006(unittest.TestCase):
    """UNIT-003〜UNIT-006 (REQ-003〜REQ-005): 憲法・スキル・ガイドライン・READMEの整合性検査。"""

    def test_tc006_agents_md_size_agent_def_check_and_decision1_auto_sync(self) -> None:
        """TC-006 (UNIT-003, UNIT-004, UNIT-005 / REQ-003): 憲法容量・agent_def_check・12ファイルauto同期を検証する。"""
        # Arrange (準備): 憲法・主要スキル・同期対象15ファイルパスを準備する
        agents_md = REPO_ROOT / ".agents" / "AGENTS.md"
        sync_targets = [
            REPO_ROOT / ".agents" / "AGENTS.md",
            REPO_ROOT / ".agents" / "skills" / "asdoq-reviewer" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "dada-process" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "architect" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "architecture-reviewer" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "code-reviewer" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "dada-check" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "programmer" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "requirements-engineer" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "requirements-reviewer" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "test-engineer" / "SKILL.md",
            REPO_ROOT / ".agents" / "skills" / "test-reviewer" / "SKILL.md",
            REPO_ROOT / "docs" / "guidelines" / "asdoq_writing_rules.md",
            REPO_ROOT / "docs" / "guidelines" / "revision_guide.md",
            REPO_ROOT / "tools" / "README.md",
        ]
        legacy_phrases = ("無断 `--decision1 on`", "未承認の `on` 禁止", "事前承認なく `--decision1 on`")

        # Act (実行): 容量・テキスト読み込みと agent_def_check を実行する
        agents_size = agents_md.stat().st_size
        agents_text = agents_md.read_text(encoding="utf-8")
        out_adc = io.StringIO()
        with redirect_stdout(out_adc):
            rc_adc = agent_def_check.main(["all", "--root", str(REPO_ROOT), "--no-report", "--summary"])
        asdoq_rev = (REPO_ROOT / ".agents" / "skills" / "asdoq-reviewer" / "SKILL.md").read_text(encoding="utf-8")
        dada_proc = (REPO_ROOT / ".agents" / "skills" / "dada-process" / "SKILL.md").read_text(encoding="utf-8")

        # Assert (検証): 容量上限・エージェント定義検査・全15ファイルの auto/--decision1 off 同期を確認する
        self.assertLessEqual(agents_size, 12288)
        self.assertIn("UNIT-003", agents_text)
        self.assertIn("auto", agents_text)
        self.assertEqual(rc_adc, 0, msg=out_adc.getvalue())
        self.assertIn("UNIT-004", asdoq_rev)
        self.assertIn("UNIT-005", dada_proc)

        for path in sync_targets:
            text = path.read_text(encoding="utf-8")
            self.assertIn("auto", text, msg=f"{path} に auto 既定の記載がありません")
            self.assertIn("--decision1 off", text, msg=f"{path} に明示 off 抑止の記載がありません")
            for legacy in legacy_phrases:
                self.assertNotIn(legacy, text, msg=f"{path} に旧禁止文言 {legacy} が残っています")

    def test_tc009_and_tc014_readme_decision1_performance_morphological_and_links(self) -> None:
        """TC-009, TC-014 (UNIT-006 / REQ-004): README性能結論・形態素解析説明・旧記述非混入・リンク整合を検証する。"""
        # Arrange (準備): README.md パスを指定する
        readme_path = REPO_ROOT / "README.md"

        # Act (実行): README.md 全文を読み込み見出し・アンカー・リンクを抽出する
        text = readme_path.read_text(encoding="utf-8")
        anchors = set(re.findall(r'<a\s+id="([^"]+)"', text))
        for heading in re.findall(r"^#{1,6}\s+(.+)$", text, re.MULTILINE):
            slug = re.sub(r"[^\w\s-]", "", heading.strip().lower())
            slug = re.sub(r"\s+", "-", slug).strip("-")
            if slug:
                anchors.add(slug)

        # Assert (検証): 必須表現・旧表現非混入・全リンクアンカー整合を検証する
        self.assertIn("UNIT-006", text)
        self.assertIn("レビュー性能", text)
        self.assertIn("複合名詞", text)
        self.assertIn("--decision1 auto", text)
        self.assertIn("課金切れ", text)

        self.assertNotIn("品詞・助詞検査の精度が上がります", text)
        self.assertNotIn("既定は未設定 OFF", text)
        self.assertNotIn("図1：ASDoQ 3層ハイブリッドレビュー（工夫④＋工夫⑤の一体動作）による省トークン・高精度化の仕組み", text)

        for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text):
            target = m.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if target.startswith("#"):
                self.assertIn(target[1:], anchors, msg=f"README内部アンカー切れ: {target}")
            else:
                rel_file = target.split("#", 1)[0]
                self.assertTrue((REPO_ROOT / rel_file).exists(), msg=f"README相対リンク切れ: {target}")

    def test_tc011_and_tc015_readme_worktree_guidance_and_prohibitions(self) -> None:
        """TC-011, TC-015 (UNIT-006 / REQ-005): README Step 4 のWorktree案内・注意点・禁止表現非混入を検証する。"""
        # Arrange (準備): README.md パスを用意する
        readme_path = REPO_ROOT / "README.md"

        # Act (実行): README.md 全文を読み込む
        text = readme_path.read_text(encoding="utf-8")

        # Assert (検証): Worktree 必須記載と禁止表現非混入を検証する
        self.assertIn('<a id="作業ブランチ"></a>', text)
        self.assertIn("Work in a New Worktree", text)
        self.assertIn("プルダウン", text)
        self.assertIn("等価", text)
        self.assertIn(".env.local", text)
        self.assertIn("GEMINI_API_KEY", text)

        self.assertNotIn(".env.local` は自動でコピー", text)
        self.assertNotIn(".env.local は自動で新 worktree", text)


if __name__ == "__main__":
    unittest.main()
