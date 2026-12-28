# 実装進捗台帳 (Implementation Progress)

- **対象設計書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（版数: 1.3）
- **最終更新日**: 2026-12-28

## 実装順序の方針

依存されている側（下層）から順に Stage 1（`UNIT-001`〜`UNIT-005`）→ Stage 2（`UNIT-006`〜`UNIT-008`）→ Stage 3（`UNIT-009`）で実装した。

## 進捗表

| UNIT-ID | ユニット名 | 対応要求 | 状態 | 実装ファイル | テスト | 備考 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| UNIT-001 | 親見出し導入文欠落ヒント検知 | REQ-001 | 完了 | `tools/asdoq_lint.py` | 175件グリーン（全回帰内） | Stage 1 |
| UNIT-002 | 文書単位部分キャッシュ・変更範囲 API スキップ・自動スナップショット | REQ-003 | 完了 | `tools/dada_verify.py` | 175件グリーン（全回帰内） | Stage 1 |
| UNIT-003 | PDF コード枠コピー選択性改善 | REQ-004 | 完了 | `tools/office_io.py` | 175件グリーン（全回帰内） | Stage 1 |
| UNIT-004 | Git 追跡済み削除ファイル検知 | REQ-007 | 完了 | `tools/release_audit.py` | 175件グリーン（全回帰内） | Stage 1 |
| UNIT-005 | 評価ハーネス Markdown 装飾除去オプション | REQ-008 | 完了 | `tools/eval_harness.py` | 175件グリーン（全回帰内） | Stage 1 |
| UNIT-006 | 認知フロー執筆・レビュー規約群（3 分野統合 7 原則・多義的接続表現・IEC/IEEE 82079-1 一般原則 3 点・9 文書） | REQ-001 | 完了 | `docs/guidelines/asdoq_writing_rules.md` 他 8 文書 | 175件グリーン・`EV-004` 5/5・`EV-005` 5/5 | Stage 2 + Phase 5 追補第1〜3回 |
| UNIT-007 | AI 使用量・高速化ガイド群（SSOT 圧縮・目次） | REQ-002 | 完了 | `docs/guidelines/model_allocation_guide.md` 他 | 9件グリーン（tests_template） | Stage 2 |
| UNIT-008 | 配布・モデル・Phase 5・評価ガイドおよびワークフロー群 | REQ-004, REQ-005, REQ-006, REQ-007, REQ-008 | 完了 | `docs/guidelines/agent_distribution_guide.md` 他 | 9件グリーン（tests_template） | Stage 2 |
| UNIT-009 | v7.3.5 統合テスト・評価ケース・版数・`LICENSE`/`README.md` 同期 | REQ-001〜REQ-008 | 完了 | `tests/test_v735_improvements.py` 他 | 175件グリーン・`EV-001`〜`EV-005` | Stage 3 + Phase 5 追補第1〜3回 |

## SWP6 テストの実行状況

| TC-ID | 実行区分 | 実行結果 | 備考 |
| :--- | :--- | :--- | :--- |
| TC-001 | 自動 | Pass | `test_v735_improvements.py`（3 分野統合・多義的接続表現単義化 9 文書キーワード確認含む） |
| TC-002 | 自動 | Pass | `test_v735_improvements.py` |
| TC-003 | 評価 | Pass | `EV-001` 10/10（100.0%） |
| TC-004 | 自動 | Pass | 憲法 10,221B / 圧縮 1,751B(LF) |
| TC-005 | 自動 | Pass | `tests/` 175件・`tests_template/` 9件 Pass |
| TC-006 | 自動 | Pass | `doc_cache_hits >= 1`・L1 スキップ確認 |
| TC-007 | 自動 | Pass | 破損回復・`--no-cache`・`--auto-snapshot` |
| TC-008 | 自動 | Pass | 末尾空白付与・使い分け規約整合 |
| TC-009 | 自動 | Pass | 行継続・空行保護・無効化フラグ |
| TC-010 | 自動 | Pass | R2 分離・`FIXED_ZIP_NAME`・Node 24 |
| TC-011 | 評価 | Pass | `EV-002` 5/5（100.0%） |
| TC-012 | 自動 | Pass | 4 区分・20pt/2回基準・禁止モデル名 0 |
| TC-013 | 自動 | Pass | Git 削除検知 exit 1・第 5 節・`R-ADD-001` |
| TC-014 | 自動 | Pass | `warning_unavailable` 継続 |
| TC-015 | 自動 | Pass | 2 原則・`strip_markdown`・版数 `7.3.5`・`LICENSE` 同期 |
| TC-016 | 評価 | Pass | `EV-003` 5/5（100.0%） |
| TC-017 | 自動 | Pass | 不在パス exit 2・欠損パス報告 |
| TC-018 | 評価 | Pass | `EV-004` 5/5（100.0%） |
| TC-019 | 評価 | Pass | `EV-005` 5/5（100.0%、目的「あなたのために」保持） |

## 中断・再開の記録

- **現在の状態**: Phase 5 追補改修第 3 回（IEC/IEEE 82079-1 / JIS Z 82079-1 一般原則 3 点の極小追補）完了・独立追補レビュー第 2 周 `REVIEW: APPROVED`（`R-ADD-001`〜`R-ADD-007` 全件 `Closed`）。
- **次にやること**: Product Owner（マサ）の Phase 5 検収確認および必要に応じたメインリポジトリ側 `git status --short` / リリース操作。
