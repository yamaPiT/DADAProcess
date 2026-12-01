# 実装進捗台帳 (Implementation Progress)

> 本ファイルは Phase 4（実装・総合テスト報告）で `programmer` スキルが更新する作業ファイルです。
> **目的**: 実装状況をコンテキスト（AIの一時記憶）の外に置くことで、会話が中断してもコンテキストが尽きても、**やり直しではなく続きから再開**できるようにします。
> Phase 4を開始するAIエージェントは、まずSW205のすべてのUNIT-IDを本表に転記してから実装を始めてください。

- **対象設計書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（版数: 1.0）
- **最終更新日**: 2026-11-30

## 実装順序の方針
依存されている側（下層）から順に実装する。SW205の「依存先」を確認し、依存先を持たないユニットから着手する（`UNIT-005` → `UNIT-006` → `UNIT-001` → `UNIT-002` → `UNIT-003` → `UNIT-007` → `UNIT-004` → `UNIT-010` → `UNIT-008` → `UNIT-009` → `UNIT-011` → `UNIT-012`）。

## 進捗表

> 【AIへの指示】UNIT-IDはSW205を開いて転記する（記憶から書かない）。
> 状態は「未着手 / 実装中 / テスト作成中 / 完了」のいずれかに保つ。**1ユニット完了ごとに本表を更新する。**
> 「テスト」列には、そのユニットのユニットテストが全件グリーンになった時点で `N件グリーン` と記入する。

| UNIT-ID | ユニット名 | 対応要求 | 状態 | 実装ファイル | テスト | 備考 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| UNIT-005 | 報告書検証・設計パス互換拡張 CLI | REQ-005 | 完了 | `tools/dada_check.py` | 3件グリーン | 依存先なし（`tests/test_dada_check.py`） |
| UNIT-006 | エージェント定義整合チェッカ拡張 CLI | REQ-005 | 完了 | `tools/agent_def_check.py` | 3件グリーン | 依存先なし（`tests/test_agent_def_check.py`） |
| UNIT-001 | フェーズ計測・比較集計 CLI | REQ-001, REQ-008 | 完了 | `tools/dada_metrics.py` | 6件グリーン | 依存先なし（`tests/test_dada_metrics.py`） |
| UNIT-002 | 変更影響範囲解析・凍結違反検知 CLI | REQ-003 | 完了 | `tools/dada_impact.py` | 5件グリーン | 依存: UNIT-005（`tests/test_dada_impact.py`） |
| UNIT-003 | 文書デグレード・回帰ベースライン検証 CLI | REQ-004, REQ-005 | 完了 | `tools/dada_regression.py` | 11件グリーン | 依存: UNIT-005（`tests/test_dada_regression.py`） |
| UNIT-007 | ベースライン比較ベンチマーク拡張 CLI | REQ-008 | 完了 | `tools/dada_benchmark.py` | 4件グリーン | 依存: UNIT-001（`tests/test_dada_benchmark.py`） |
| UNIT-004 | 統合機械検証 CLI 拡張 | REQ-003, REQ-004, REQ-005, REQ-007 | 完了 | `tools/dada_verify.py` | 6件グリーン | 依存: UNIT-002, UNIT-003, UNIT-005, UNIT-006（`tests/test_dada_verify.py`） |
| UNIT-010 | オンデマンド改訂開発ガイドライン | REQ-002, REQ-006, REQ-007, REQ-008 | 完了 | `docs/guidelines/revision_guide.md` | コマンド整合OK | Stage 2 |
| UNIT-008 | ワークスペース憲法（改訂不変条件追加） | REQ-006, REQ-008 | 完了 | `.agents/AGENTS.md` | 11,127B / 4原則OK | Stage 2 |
| UNIT-009 | 工程管理・アテンションリセットスキル群 | REQ-006, REQ-008 | 完了 | `.agents/skills/dada-process/SKILL.md`, `.agents/skills/context-reset/SKILL.md` | 構文/参照OK | Stage 2 |
| UNIT-011 | 改訂耐性ひな形・作成役スキル群 | REQ-002, REQ-007, REQ-008 | 完了 | `.agents/skills/{requirements-engineer,test-engineer,architect,programmer}/SKILL.md` ほか4件 | 構文/参照/7指標OK | Stage 2 |
| UNIT-012 | 差分フォーカスレビュー役スキル群 | REQ-007 | 完了 | `.agents/skills/{requirements-reviewer,test-reviewer,architecture-reviewer,code-reviewer}/SKILL.md` | 構文/参照OK | Stage 2 |

## SWP6テストの実行状況

> 【AIへの指示】全ユニットの実装が完了した後、SWP6の**すべての**テスト項目（実行区分「自動」「手動」「評価」）をAIが実施し、結果を本表とSWP6の5章の双方に記録する。実施者は常にAIである。主観的検収は本表にもSWP6にも書かない。

| TC-ID | 実行区分 | 実行結果 | 備考 |
| :--- | :--- | :--- | :--- |
| TC-001 | 自動 | Pass | `test_dada_metrics` |
| TC-002 | 自動 | Pass | `test_dada_metrics` |
| TC-003 | 自動 | Pass | `test_dada_metrics` |
| TC-004 | 自動 | Pass | `test_dada_metrics` |
| TC-005 | 自動 | Pass | `test_dada_metrics` |
| TC-006 | 評価 | Pass | EV-001 (10/10 合格) |
| TC-007 | 評価 | Pass | EV-002 (10/10 合格) |
| TC-008 | 評価 | Pass | EV-003 (10/10 合格) |
| TC-009 | 自動 | Pass | `test_dada_impact` |
| TC-010 | 自動 | Pass | `test_dada_impact` |
| TC-011 | 自動 | Pass | `test_dada_impact` |
| TC-012 | 自動 | Pass | `test_dada_impact` |
| TC-013 | 自動 | Pass | `test_dada_regression` |
| TC-014 | 自動 | Pass | `test_dada_regression` |
| TC-015 | 自動 | Pass | `test_dada_regression` |
| TC-016 | 自動 | Pass | `test_dada_regression` |
| TC-017 | 自動 | Pass | `test_dada_regression` |
| TC-018 | 自動 | Pass | `test_dada_regression` |
| TC-019 | 自動 | Pass | `test_dada_check` / `test_agent_def_check` |
| TC-020 | 自動 | Pass | `test_dada_check` / `test_agent_def_check` |
| TC-021 | 自動 | Pass | `test_dada_verify` / `test_dada_benchmark` |
| TC-022 | 自動 | Pass | `test_dada_regression` / `test_dada_benchmark` |
| TC-023 | 評価 | Pass | EV-004 (10/10 合格) |
| TC-024 | 評価 | Pass | EV-005 (10/10 合格) |
| TC-025 | 評価 | Pass | EV-006 (10/10 合格) |
| TC-026 | 評価 | Pass | EV-007 (10/10 合格) |
| TC-027 | 評価 | Pass | EV-008 (10/10 合格) |
| TC-028 | 評価 | Pass | EV-009 (10/10 合格) |
| TC-029 | 評価 | Pass | EV-010 (10/10 合格) |
| TC-030 | 自動 | Pass | `dada_benchmark.py --summary` PASS |
| TC-031 | 自動 | Pass | `dada_benchmark.py --compare-logs` PASS (49.8%/77.1%削減) |
| TC-032 | 自動 | Pass | `test_dada_benchmark` |
| TC-033 | 評価 | Pass | EV-011 (4/5 合格) |
| TC-034 | 手動 | Pass | 秘密情報0件・11,127B・作業ブランチ整合確認 |
| TC-035 | 評価 | Pass | EV-012 (10/10 合格) |
| TC-036 | 自動 | Pass | 5,000行・200ファイル <5s |
| TC-037 | 自動 | Pass | UTF-8 BOM読込許容・BOMなし保存 |
| TC-038 | 自動 | Pass | 外部ネットワーク通信 0 回 |
| TC-039 | 自動 | Pass | 3種デグレード検出力 v7.1.0 3/3 阻止 |

## 中断・再開の記録

> 【AIへの指示】作業を中断する場合、次に何をすべきかを1行で書き残す。再開したエージェントはここを最初に読む。

- **次にやること**: Phase 5（人間評価）完了・最終承認待ち（承認後に `main` マージおよび `v7.1.0` タグ付与）
