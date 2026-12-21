#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ファイル名：tests/test_asdoq_lint_decision2.py
バージョン番号：1.0.0
作成日：2026-12-20
プログラマ名：DADA Programmer Agent
ファイルの概要：
    UNIT-001（tools/asdoq_lint.py）の v7.3.0 機能拡張を検証する単体テストスイート。
    gemini-decision-2 既定モデル・公開IF定数/関数（redact_api_key_text, RestDecision1Client等）、
    CLIオプション（--input/--file/--target 排他、--decision/--decision1 互換、--decision-model）、
    3段階フォールバック（ok / fallback_local_api_failed / retained_fail_open）と7種障害注入、
    janome 未導入時の標準ライブラリ縮退とマスク記録、4要素複合 SHA-256 スライスキャッシュ、
    および sequenceDiagram 矢印前後スペースなしノード抽出安全化を直接 import 方式で検証する。
対応機能ID（トレーサビリティ）：
    UNIT-001 (REQ-001, REQ-002, TC-001, TC-002, TC-003)
"""

from __future__ import annotations

import hashlib
import io
import json
import os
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

import asdoq_lint  # noqa: E402


class _FakeHttpResponse:
    """urllib.request.urlopen モック用の簡易HTTPレスポンスオブジェクト（UNIT-001）。"""

    def __init__(self, payload: dict):
        self._raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def _make_http_error(code: int, body_text: str) -> urllib.error.HTTPError:
    """指定ステータスコードと本文を持つ HTTPError を生成するテスト補助関数。"""
    return urllib.error.HTTPError(
        url=asdoq_lint.DECISIONS_API_URL,
        code=code,
        msg=f"HTTP {code}",
        hdrs=None,
        fp=io.BytesIO(body_text.encode("utf-8")),
    )


def _make_success_payload(body_bytes: bytes, extra_text: str = "") -> dict:
    """Decisions API リクエストに対して決定論的な成功レスポンスを構築するテスト補助関数。"""
    req = json.loads(body_bytes.decode("utf-8"))
    answers = {}
    for q_key, q_spec in req.get("questions", {}).items():
        q_type = q_spec.get("type", "noul")
        instr = str(q_spec.get("instructions", ""))
        is_low = "0.29" in instr or "境界029" in instr
        if q_type == "noul":
            answers[q_key] = {
                "type": "noul",
                "noul": 0.29 if is_low else 0.78,
                "confidence": 0.91,
            }
        elif q_type == "choice":
            answers[q_key] = {
                "type": "choice",
                "choice": "C4_1",
                "probabilities": {"C4_1": 0.29 if is_low else 0.78, "other": 0.22},
                "confidence": 0.88,
            }
        else:
            answers[q_key] = {
                "type": "score",
                "score": 1.2 if is_low else 2.2,
                "probabilities": [0.85, 0.10, 0.05] if is_low else [0.10, 0.55, 0.35],
                "confidence": 0.89,
                "note": extra_text,
            }
    return {
        "answers": answers,
        "usage": {"total_input_tokens": 100, "total_output_tokens": 0},
    }


class TestAsdoqLintDecision2Unit001(unittest.TestCase):
    """UNIT-001 (REQ-001, REQ-002): gemini-decision-2 連携・3段階フォールバック・複合キャッシュの単体テスト。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ruleset = asdoq_lint.load_dictionary(REPO_ROOT / "tools" / "asdoq_dictionary.json")

    def test_public_constants_and_redaction_interface(self) -> None:
        """UNIT-001 (REQ-001): 既定モデル・ルール版数・公開エイリアスと応答/エラーマスクを検証する。"""
        # Arrange (準備): ダミーAPIキーを含む文字列とモックHTTP応答を用意する
        dummy_key = "AIzaSecretUnit001TestKey12345"
        client = asdoq_lint.RestDecision1Client(api_key=dummy_key)

        def _fake_urlopen(req, timeout=30.0):
            req_data = json.loads(req.data.decode("utf-8"))
            self.assertEqual(req_data["model"], "gemini-decision-2")
            return _FakeHttpResponse(_make_success_payload(req.data, extra_text=f"leak={dummy_key}"))

        # Act (実行): 定数・公開マスク関数・RestDecision1Client.evaluate_decisions を呼び出す
        masked = asdoq_lint.redact_api_key_text(f"err key={dummy_key} AIzaAnotherLeakKey9999", dummy_key)
        with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            resp = client.evaluate_decisions({
                "input": "テスト文書",
                "questions": {"q1_noul": {"type": "noul", "instructions": "判定"}},
            })

        # Assert (検証): v7.3.0 定数と ***REDACTED*** マスク置換を確認する
        self.assertEqual(asdoq_lint.DECISIONS_MODEL_ID, "gemini-decision-2")
        self.assertEqual(asdoq_lint.DECISION_RULE_VERSION, "v7.3.0-r1")
        self.assertIs(asdoq_lint.redact_api_key_text, asdoq_lint._redact_api_key_text)
        self.assertNotIn(dummy_key, masked)
        self.assertNotIn("AIzaAnotherLeakKey9999", masked)
        self.assertIn("***REDACTED***", masked)
        self.assertEqual(resp["usage"]["total_output_tokens"], 0)

    def test_cli_input_aliases_mutual_exclusion_and_decision_model_validation(self) -> None:
        """UNIT-001 (REQ-001, REQ-002): --input/--file/--target 排他、--decision/--decision1 互換、--decision-model 検証。"""
        # Arrange (準備): 検証用Markdownと送信payload記録リストを用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "sample.md"
            doc.write_text(
                "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n"
                "- 処理は条件に応じて実行される場合がある。\n",
                encoding="utf-8",
            )
            sent_models = []

            def _fake_urlopen(req, timeout=30.0):
                body = json.loads(req.data.decode("utf-8"))
                sent_models.append(body.get("model"))
                return _FakeHttpResponse(_make_success_payload(req.data))

            env_with_key = {**os.environ, "GEMINI_API_KEY": "AIzaCliTestKey000000000"}
            with mock.patch.dict(os.environ, env_with_key, clear=True):
                with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
                    # Act (実行): --file と --target エイリアス、--decision / --decision1、--decision-model を呼び出す
                    out_file = io.StringIO()
                    with redirect_stdout(out_file):
                        rc_file = asdoq_lint.main([
                            "--file", str(doc), "--decision", "auto", "--format", "json",
                        ])
                    out_target = io.StringIO()
                    with redirect_stdout(out_target):
                        rc_target = asdoq_lint.main([
                            "--target", str(doc), "--decision1", "auto",
                            "--decision-model", "gemini-decision-1", "--summary",
                        ])

                # 異常系引数（重複フラグ・不正モデル・不在パス・キー未設定on）を実行する
                with redirect_stderr(io.StringIO()):
                    rc_dup_pair = asdoq_lint.main(["--input", str(doc), "--file", str(doc)])
                    rc_dup_same = asdoq_lint.main(["--input", str(doc), "--input", str(doc)])
                    rc_dup_target = asdoq_lint.main(["--file", str(doc), "--target", str(doc)])
                    rc_bad_model = asdoq_lint.main(["--input", str(doc), "--decision-model", "gemini-invalid"])
                    rc_missing = asdoq_lint.main(["--target", str(root / "missing.md")])

            env_no_key = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            with mock.patch.dict(os.environ, env_no_key, clear=True):
                with mock.patch.object(asdoq_lint, "resolve_gemini_api_key", return_value=(None, "unset")):
                    with mock.patch("urllib.request.urlopen") as mock_no_net:
                        with redirect_stderr(io.StringIO()):
                            rc_on_nokey = asdoq_lint.main(["--input", str(doc), "--decision", "on"])

        # Assert (検証): 正常エイリアス・モデル切替および異常系終了コード2を確認する
        data_file = json.loads(out_file.getvalue())
        self.assertIn(rc_file, (0, 1))
        self.assertEqual(data_file["model"], "gemini-decision-2")
        self.assertEqual(data_file["total_output_tokens"], 0)
        self.assertEqual(data_file["layer1"]["status"], "ok")
        self.assertIn(rc_target, (0, 1))
        self.assertIn("model=gemini-decision-1", out_target.getvalue())
        self.assertEqual(sent_models, ["gemini-decision-2", "gemini-decision-1"])
        self.assertEqual(rc_dup_pair, 2)
        self.assertEqual(rc_dup_same, 2)
        self.assertEqual(rc_dup_target, 2)
        self.assertEqual(rc_bad_model, 2)
        self.assertEqual(rc_missing, 2)
        self.assertEqual(rc_on_nokey, 2)
        self.assertEqual(mock_no_net.call_count, 0)

    def test_seven_failure_injections_trigger_three_stage_fallback_and_fail_open(self) -> None:
        """UNIT-001 (REQ-001, REQ-002): 7種障害注入で例外停止せず、低確信候補が retained_fail_open で残り非キャッシュとなる。"""
        # Arrange (準備): 高確信候補と低確信候補（境界029 / 一般文）を含むスライスと7種障害ケースを準備する
        slices = [
            {"slice_id": "SLICE-001", "line": 1, "section": "概要", "text": "適切に処理されると思われる。"},
            {"slice_id": "SLICE-002", "line": 2, "section": "概要", "text": "境界029の通常条件である。"},
            {"slice_id": "SLICE-003", "line": 3, "section": "概要", "text": "対象レコードを順番に確認する。"},
        ]
        dummy_key = "AIzaSevenFailureSecretKey88888"

        class _BrokenJsonClient:
            def __init__(self):
                self._api_key = dummy_key

            def evaluate_decisions(self, payload):
                raise json.JSONDecodeError(f"bad json {dummy_key}", "{bad", 1)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            cache_file = root / "docs" / "process" / ".verify_cache.json"

            # ケース1: auto + キー未設定
            env_clean = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            with mock.patch.dict(os.environ, env_clean, clear=True):
                with mock.patch.object(asdoq_lint, "resolve_gemini_api_key", return_value=(None, "unset")):
                    with mock.patch("urllib.request.urlopen") as mock_open:
                        res_unset = asdoq_lint.evaluate_layer1_decision1(
                            slices, decision1_mode="auto", base_dir=root, cache_path=cache_file
                        )
            self.assertEqual(mock_open.call_count, 0)
            self.assertEqual(res_unset["evaluated_slices"][0]["status"], "fallback_local_api_failed")
            self.assertEqual(res_unset["evaluated_slices"][1]["status"], "retained_fail_open")
            self.assertEqual(res_unset["evaluated_slices"][2]["status"], "retained_fail_open")
            self.assertEqual(len(res_unset["discarded_slices"]), 0)
            self.assertEqual(len(res_unset["retained_slices"]), 3)

            # ケース2〜7: HTTP 402, HTTP 403, HTTP 429, ConnectionError, TimeoutError, JSONDecodeError
            fault_injections = [
                ("http_402", _make_http_error(402, f"billing required {dummy_key}"), 0),
                ("http_403", _make_http_error(403, f"forbidden {dummy_key}"), 0),
                ("http_429", _make_http_error(429, f"rate limit {dummy_key}"), 2),
                ("disconnect", ConnectionError(f"connection reset {dummy_key}"), 2),
                ("timeout", TimeoutError(f"timed out {dummy_key}"), 2),
            ]

            # Act / Assert (実行・検証): 各障害で例外停止せず fail-open 保持・マスク・非キャッシュを検証する
            for label, exc_obj, expected_retries in fault_injections:
                client = asdoq_lint.RestDecision1Client(api_key=dummy_key)
                err_buf = io.StringIO()
                with mock.patch("urllib.request.urlopen", side_effect=exc_obj):
                    with redirect_stderr(err_buf):
                        res = asdoq_lint.evaluate_layer1_decision1(
                            slices, decision1_mode="auto", client=client, cache_path=cache_file
                        )
                self.assertEqual(res["status"], "fallback_local_api_failed", msg=label)
                self.assertEqual(res["retry_count"], expected_retries, msg=label)
                self.assertEqual(res["evaluated_slices"][0]["status"], "fallback_local_api_failed", msg=label)
                self.assertEqual(res["evaluated_slices"][1]["status"], "retained_fail_open", msg=label)
                self.assertEqual(res["evaluated_slices"][2]["status"], "retained_fail_open", msg=label)
                self.assertEqual(len(res["discarded_slices"]), 0, msg=label)
                self.assertNotIn(dummy_key, res["fallback_reason"], msg=label)
                self.assertNotIn(dummy_key, err_buf.getvalue(), msg=label)

            # JSON破損注入
            with redirect_stderr(io.StringIO()):
                res_json = asdoq_lint.evaluate_layer1_decision1(
                    slices, decision1_mode="auto", client=_BrokenJsonClient(), cache_path=cache_file
                )
            self.assertEqual(res_json["status"], "fallback_local_api_failed")
            self.assertEqual(res_json["evaluated_slices"][1]["status"], "retained_fail_open")
            self.assertNotIn(dummy_key, res_json["fallback_reason"])
            self.assertIn("***REDACTED***", res_json["fallback_reason"])
            self.assertFalse(cache_file.exists())

    def test_janome_unavailable_degrades_to_stdlib_and_records_status(self) -> None:
        """UNIT-001 (REQ-002): janome 未導入模擬でも第2段選別が動作し未導入状態とマスクを記録する。"""
        # Arrange (準備): sys.modules で janome 未導入を模擬し、ダミーキー付き402失敗を準備する
        dummy_key = "AIzaJanomeMaskTestKey55555"
        doc = (
            "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n"
            "- この処理は環境に応じて実行されると思われる。\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            cache_file = root / "docs" / "process" / ".verify_cache.json"

            with mock.patch.dict(sys.modules, {"janome": None, "janome.tokenizer": None}):
                # Act (実行): Layer 0 解析および第2段フォールバック評価を実行する
                layer0 = asdoq_lint.analyze_document_layer0(doc, self.ruleset, profile="general")
                client = asdoq_lint.RestDecision1Client(api_key=dummy_key)
                with mock.patch("urllib.request.urlopen", side_effect=_make_http_error(402, f"quota {dummy_key}")):
                    with redirect_stderr(io.StringIO()):
                        layer1 = asdoq_lint.evaluate_layer1_decision1(
                            layer0["candidate_slices"],
                            decision1_mode="auto",
                            client=client,
                            cache_path=cache_file,
                        )

        # Assert (検証): stdlib_fallback と janome_available=False および ***REDACTED*** マスク記録を確認する
        self.assertEqual(layer0["tokenizer_mode"], "stdlib_fallback")
        self.assertFalse(layer0["janome_available"])
        self.assertEqual(layer1["tokenizer_mode"], "stdlib_fallback")
        self.assertFalse(layer1["janome_available"])
        self.assertIn("unavailable", layer1["janome_status"])
        self.assertIn("***REDACTED***", layer1["fallback_reason"])
        self.assertNotIn(dummy_key, layer1["fallback_reason"])

    def test_composite_sha256_slice_cache_hit_invalidation_and_non_persistence_of_fallbacks(self) -> None:
        """UNIT-001 (REQ-001, REQ-002): 2回目実行API呼出0回、4要素1箇所変更時のみ再送信、第2/3段非保存を検証する。"""
        # Arrange (準備): 既存の entries を持つ .verify_cache.json と2スライス、呼び出し記録モックを用意する
        slices = [
            {"slice_id": "SLICE-001", "line": 1, "section": "概要", "text": "適切に処理されると思われる。"},
            {"slice_id": "SLICE-002", "line": 2, "section": "概要", "text": "境界029の条件である。"},
        ]
        recorded_question_counts = []
        recorded_models = []

        def _fake_urlopen(req, timeout=30.0):
            body = json.loads(req.data.decode("utf-8"))
            recorded_question_counts.append(len(body.get("questions", {})))
            recorded_models.append(body.get("model"))
            return _FakeHttpResponse(_make_success_payload(req.data))

        with tempfile.TemporaryDirectory() as tmpdir:
            cache_file = Path(tmpdir) / "docs" / "process" / ".verify_cache.json"
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps({"entries": {"legacy_entry": {"high": 0}}}), encoding="utf-8")

            client = asdoq_lint.RestDecision1Client(api_key="AIzaCacheTestKey000000000")
            with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
                # Act (実行): 1) 初回実行 -> 2) 同一文書2回目実行 -> 3) 1スライス変更 -> 4) model変更 -> 5) profile変更 -> 6) rule_version変更
                r1 = asdoq_lint.evaluate_layer1_decision1(
                    slices, decision1_mode="auto", client=client, profile="general",
                    decision_model="gemini-decision-2", cache_path=cache_file,
                )
                r2 = asdoq_lint.evaluate_layer1_decision1(
                    slices, decision1_mode="auto", client=client, profile="general",
                    decision_model="gemini-decision-2", cache_path=cache_file,
                )

                slices_one_edited = [
                    slices[0],
                    {"slice_id": "SLICE-002", "line": 2, "section": "概要", "text": "条件Aを変更した場合の処理。"},
                ]
                r3 = asdoq_lint.evaluate_layer1_decision1(
                    slices_one_edited, decision1_mode="auto", client=client, profile="general",
                    decision_model="gemini-decision-2", cache_path=cache_file,
                )
                r4 = asdoq_lint.evaluate_layer1_decision1(
                    slices, decision1_mode="auto", client=client, profile="general",
                    decision_model="gemini-decision-1", cache_path=cache_file,
                )
                r5 = asdoq_lint.evaluate_layer1_decision1(
                    slices, decision1_mode="auto", client=client, profile="sw205",
                    decision_model="gemini-decision-2", cache_path=cache_file,
                )
                with mock.patch.object(asdoq_lint, "DECISION_RULE_VERSION", "v7.3.0-r2"):
                    r6 = asdoq_lint.evaluate_layer1_decision1(
                        slices, decision1_mode="auto", client=client, profile="general",
                        decision_model="gemini-decision-2", cache_path=cache_file,
                    )

            # Assert (検証): 初回全送信 -> 2回目API0回 -> 1スライス変更時のみ1スライス(3問)送信 -> 他3要素変更時再送信
            self.assertEqual(r1["api_calls"], 1)
            self.assertEqual(r1["cache_hits"], 0)
            self.assertEqual(r1["total_output_tokens"], 0)
            self.assertEqual(r1["evaluated_slices"][0]["status"], "ok")
            self.assertEqual(r1["evaluated_slices"][1]["status"], "ok")
            self.assertEqual(len(r1["discarded_slices"]), 1)

            self.assertEqual(r2["api_calls"], 0)
            self.assertEqual(r2["cache_hits"], 2)
            self.assertEqual(r2["cache_misses"], 0)

            self.assertEqual(r3["api_calls"], 1)
            self.assertEqual(r3["cache_hits"], 1)
            self.assertEqual(r3["cache_misses"], 1)

            self.assertEqual(r4["api_calls"], 1)
            self.assertEqual(r5["api_calls"], 1)
            self.assertEqual(r6["api_calls"], 1)
            # 初回6問(2スライス)、r3は3問(変更1スライスのみ)、r4/r5/r6は各6問
            self.assertEqual(recorded_question_counts, [6, 3, 6, 6, 6])
            self.assertEqual(recorded_models, [
                "gemini-decision-2",
                "gemini-decision-2",
                "gemini-decision-1",
                "gemini-decision-2",
                "gemini-decision-2",
            ])

            # キャッシュJSON構造（entries保持 + 複合SHA-256キー + status=="ok"のみ保存）を検証する
            saved = json.loads(cache_file.read_text(encoding="utf-8"))
            self.assertIn("entries", saved)
            self.assertIn("legacy_entry", saved["entries"])
            slice_cache = saved["slice_decision_cache"]
            expected_key = hashlib.sha256(
                f"{slices[0]['text']}\0gemini-decision-2\0general\0v7.3.0-r1".encode("utf-8")
            ).hexdigest()
            self.assertIn(expected_key, slice_cache)
            self.assertTrue(all(v.get("status") == "ok" for v in slice_cache.values()))

    def test_cli_second_run_hits_slice_cache_with_zero_api_calls(self) -> None:
        """UNIT-001 (REQ-001, REQ-002): CLI経由の同一文書2回目実行で docs/process/.verify_cache.json 命中・API呼出0回となることを検証する。"""
        # Arrange (準備): 一時ディレクトリ配下にMarkdown文書とダミーAPIキー環境を用意する
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "docs" / "process").mkdir(parents=True, exist_ok=True)
            doc = root / "doc.md"
            doc.write_text(
                "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n"
                "- 処理は条件に応じて実行されると思われる。\n",
                encoding="utf-8",
            )
            env_with_key = {**os.environ, "GEMINI_API_KEY": "AIzaCliCacheKey00000000"}

            def _fake_urlopen(req, timeout=30.0):
                return _FakeHttpResponse(_make_success_payload(req.data))

            with mock.patch.dict(os.environ, env_with_key, clear=True):
                with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen) as mock_open:
                    # Act (実行): 同一文書に対して asdoq_lint.main を2回連続で実行する
                    out1 = io.StringIO()
                    with redirect_stdout(out1):
                        rc1 = asdoq_lint.main(["--input", str(doc), "--profile", "general", "--format", "json"])
                    out2 = io.StringIO()
                    with redirect_stdout(out2):
                        rc2 = asdoq_lint.main(["--input", str(doc), "--profile", "general", "--format", "json"])

            # Assert (検証): 1回目はAPI通信1回、2回目はAPI通信0回かつキャッシュ命中となること
            d1 = json.loads(out1.getvalue())
            d2 = json.loads(out2.getvalue())
            self.assertIn(rc1, (0, 1))
            self.assertEqual(rc2, rc1)
            self.assertEqual(mock_open.call_count, 1)
            self.assertEqual(d1["api_calls"], 1)
            self.assertEqual(d1["cache_hits"], 0)
            self.assertEqual(d2["api_calls"], 0)
            self.assertGreaterEqual(d2["cache_hits"], 1)
            self.assertTrue((root / "docs" / "process" / ".verify_cache.json").is_file())

    def test_sequence_diagram_no_space_arrow_node_extraction_safety(self) -> None:
        """UNIT-001 (REQ-002): sequenceDiagram の矢印前後スペースなし表記で末尾 '-' をノードIDに含めないことを検証する。"""
        # Arrange (準備): 矢印前後にスペースがない API-->>UNIT001 およびハイフン付き UNIT-001-->>UNIT-002 を含む図を作成する
        doc = (
            "# 1. 概要\n読み手は開発者とする。目的は確認である。適用範囲は対象内と対象外とする。\n\n"
            "```mermaid\n"
            "sequenceDiagram\n"
            "    API-->>UNIT001: 応答\n"
            "    UNIT-001-->>UNIT-002: 連携\n"
            "```\n"
            "**図1：テストシーケンス図**\n"
        )
        lines = doc.splitlines()
        line_types = []
        in_mermaid = False
        for ln in lines:
            if ln.strip().startswith("```mermaid"):
                in_mermaid = True
                line_types.append("mermaid")
            elif ln.strip().startswith("```") and in_mermaid:
                line_types.append("mermaid")
                in_mermaid = False
            else:
                line_types.append("mermaid" if in_mermaid else "prose")

        # Act (実行): Mermaid ノード数検査を実行する（10ノード以下でも内部抽出を検証するため直接9->11境界も確認）
        checks = asdoq_lint._extract_mermaid_blocks_and_checks(lines, line_types)

        # 10ノードにAPI-->>UNIT001等の重複で11ノードへ誤膨張しない境界ケースも検証する
        doc_10 = (
            "```mermaid\nsequenceDiagram\n"
            "    API-->>UNIT001: 1\n"
            "    API-->>UNIT001: 2\n"
            "    UNIT001-->>UNIT002: 3\n"
            "    UNIT002-->>UNIT003: 4\n"
            "    UNIT003-->>UNIT004: 5\n"
            "    UNIT004-->>UNIT005: 6\n"
            "    UNIT005-->>UNIT006: 7\n"
            "    UNIT006-->>UNIT007: 8\n"
            "    UNIT007-->>UNIT008: 9\n"
            "    UNIT008-->>UNIT009: 10\n"
            "```\n"
        )
        l_10 = doc_10.splitlines()
        lt_10 = ["mermaid"] * len(l_10)
        checks_10 = asdoq_lint._extract_mermaid_blocks_and_checks(l_10, lt_10)

        # Assert (検証): 10ノード（API + UNIT001..009 = 10個）が API- 混入で11個超過と誤判定されないこと
        self.assertEqual(checks["mermaid_over_10_nodes"], [])
        self.assertEqual(checks_10["mermaid_over_10_nodes"], [])


if __name__ == "__main__":
    unittest.main()
