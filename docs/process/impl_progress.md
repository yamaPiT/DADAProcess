# 実装進捗台帳 (Implementation Progress)

- **対象設計書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（版数: 1.5）
- **最終更新日**: 2026-12-31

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
| UNIT-010 | `dada_check.py` フェーズ境界・追補 ID・`未実施` 文言検知・7 列表同期 | REQ-009 | 完了 | `tools/dada_check.py`・`docs/guidelines/revision_guide.md` 他 | 181件グリーン（`TC-020`, `TC-021`） | v7.3.6 Stage 1 |
| UNIT-011 | `dada_verify.py` `--refresh-snapshot`・403 短期 TTL・`--forbid-terms`・表キャプション空白検出 | REQ-010 | 完了 | `tools/dada_verify.py`・作成/レビュー各スキル | 181件グリーン（`TC-022`, `TC-023`） | v7.3.6 Stage 1 |
| UNIT-012 | `dada_regression.py` 影響展開・`release_audit.py` `scope="all"` 安全分離・RFC 2606 抑止 | REQ-011 | 完了 | `tools/dada_regression.py`・`tools/release_audit.py` 他 | 181件グリーン（`TC-024`, `TC-025`） | v7.3.6 Stage 1 |
| UNIT-013 | `TM101` 文言統一・`dada_sync.py tm101` 自動生成・`dada_impact.py extract --packet` | REQ-012 | 完了 | `tools/dada_sync.py`・`tools/dada_impact.py`・`TM101` 2 本 他 | 181件グリーン（`TC-026`, `TC-027`） | v7.3.6 Stage 1 |
| UNIT-014 | `dada_verify.py` 証拠バンドル（`--emit-evidence`/`--verify-evidence`）・一時生成物同期・並列ガイド | REQ-013 | 完了 | `tools/dada_verify.py`・`tools/agent_def_check.py`・`.gitignore` 他 | 181件グリーン（`TC-028`, `TC-029`） | v7.3.6 Stage 1 |
| UNIT-015 | 動作モード再判定・上流 2 エージェント統合モード 4 安全弁・`send_message` 再利用・9 スキル軽量化 | REQ-014 | 完了 | `dada-process/SKILL.md`・`revision_guide.md`・9 スキル 他 | 181件グリーン・`EV-006` 5/5・`EV-007` 5/5 | v7.3.6 Stage 2（58,432B→30,880B / −47.2%） |
| UNIT-016 | テスト互換化・`tests/app/` 分離規約・v7.3.6 統合テスト・評価ケース・版数同期 | REQ-009〜REQ-015 | 完了 | `tests/test_v736_improvements.py`・`tests/test_v735_improvements.py`・`eval_cases.json` 他 | 181件グリーン・`tests_template/` 9件・`EV-001`〜`EV-007` | v7.3.6 Stage 3 |
| UNIT-017 | 安全アップグレード CLI `dada_upgrade.py`・`.gitignore` 推奨警告・ガイド同期 | REQ-016 | 完了 | `tools/dada_upgrade.py`・`tools/setup_adapter.py`・`docs/guidelines/upgrade_guide.md` 他 | 186件グリーン（`TC-036`, `TC-037`） | v7.3.6 追補 Stage 1/2 |
| UNIT-018 | 証拠バンドル `tests/app/` 自動探索・`PYTHONPATH=src` 付与・厳格判定 | REQ-017 | 完了 | `tools/dada_verify.py` | 186件グリーン（`TC-038`, `TC-039`） | v7.3.6 追補 Stage 1 |
| UNIT-019 | `TM101` 引き継ぎ保護・実突合強化と変更パケットハブ圧縮 | REQ-018 | 完了 | `tools/dada_sync.py`・`tools/dada_impact.py` | 186件グリーン（`TC-040`, `TC-041`） | v7.3.6 追補 Stage 1 |
| UNIT-020 | 誤検知抑止・未完了時制 8 語・5 除外ガード・状態ファイル検査・`RULE-606` マスキング | REQ-019 | 完了 | `tools/dada_check.py`・`tools/dada_verify.py`・`tools/asdoq_lint.py` | 186件グリーン（`TC-042`, `TC-043`） | v7.3.6 追補 Stage 1 |
| UNIT-021 | Phase 5 同版追補 4 条件・上流統合モード規約・コアスキル軽量化・冒頭目次 | REQ-020 | 完了 | `phase5_evaluation_guide.md`・`revision_guide.md`・コアスキル 2 本 他 | 186件グリーン・`EV-008` 5/5 | v7.3.6 追補 Stage 2（18,356B→10,957B / −40.3%） |
| UNIT-022 | v7.3.6 追補統合テスト・評価ケース `EV-008`・文書同期 | REQ-016〜REQ-021 | 完了 | `tests/test_v736_followup.py`・`eval_cases.json`・`README.md` 他 | 186件グリーン・`EV-001`〜`EV-008` | v7.3.6 追補 Stage 3 |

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
| TC-020 | 自動 | Pass | `test_v736_improvements.py`（`R-ADD`/`REV-ADD`/`B-ADD`/`BUG-ADD`・Phase 1〜3 スキップ・5〜6 章除外・`未実施` 文言検知） |
| TC-021 | 自動 | Pass | `test_v736_improvements.py`（サマリー不在 High 1・`Open` High `--pre-review` 維持・Phase 4 厳密検査・非誤検知） |
| TC-022 | 自動 | Pass | `test_v736_improvements.py`（`--refresh-snapshot`・403 短期 TTL `--no-cache` 透過・`--forbid-terms`・表キャプション空白 `Mid`） |
| TC-023 | 自動 | Pass | `test_v736_improvements.py`（未指定 `STYLE-VERIFY-HIGH`・`--retry-decision`/`--decision on`・TTL 超過失効・`--input` 未指定スキップ） |
| TC-024 | 自動 | Pass | `test_v736_improvements.py`（影響展開・`--changed-ids auto`・`SW205` 不在縮小・`scope="all"` `INFO` 分離・RFC 2606 抑止） |
| TC-025 | 自動 | Pass | `test_v736_improvements.py`（無関係凍結改変・`--no-expand-impact`・`scope="dist"`・追跡済 `.env`・`--strict-emails`・Git 判定不能時 `FAIL`） |
| TC-026 | 自動 | Pass | `test_v736_improvements.py`（`TM101` 2 本 `RULE-209` 0 件・`dada_sync.py tm101` 6 列＋手動備考保持・`--packet`・配布同期） |
| TC-027 | 自動 | Pass | `test_v736_improvements.py`（`--check` 差分検知 exit 1・`SW105` 不在 exit 2・出力 `RULE-209` 0 件） |
| TC-028 | 自動 | Pass | `test_v736_improvements.py`（`--emit-evidence` / `--verify-evidence` exit 0・一時生成物 4 箇所・並列ガイド 5 文書） |
| TC-029 | 自動 | Pass | `test_v736_improvements.py`（1 バイト改変・未突合・不在 exit 1、破損 JSON exit 2） |
| TC-030 | 自動 | Pass | `test_v736_improvements.py`（9 スキル 58,432B→30,880B / −47.2%・憲法 10,221B・4 安全弁・`send_message` 再利用） |
| TC-031 | 自動 | Pass | `test_v736_improvements.py`（`test_tc015` semver 互換・Skip 0 件・`tests/app/` 再帰 `TC-ID`・版数 `7.3.6` 同期） |
| TC-032 | 自動 | Pass | `tests/` 181 件・`tests_template/` 9 件 Pass（Fail 0 / Error 0 / Skip 0） |
| TC-033 | 評価 | Pass | `EV-006` 5/5（100.0%、閾値 80.0% 以上） |
| TC-034 | 評価 | Pass | `EV-007` 5/5（100.0%、閾値 80.0% 以上） |
| TC-035 | 自動 | Pass | `test_v736_improvements.py`（`SW105` 不在 exit 2・循環 import 0 件・既存公開 CLI 互換） |
| TC-036 | 自動 | Pass | `test_v736_followup.py`（`dada_upgrade.py` ドライラン非破壊・キャッシュ除外・`setup_adapter.py` 警告・ガイド同期） |
| TC-037 | 自動 | Pass | `test_v736_followup.py`（`PROTECTED_PREFIXES` 拒否・`phase5_evaluation_guide.md` 例外更新・独自追記ガード・`--strict-gitignore`） |
| TC-038 | 自動 | Pass | `test_v736_followup.py`（`tests/app/` 自動探索・`src/` の `PYTHONPATH` 先頭付与・既存値保持） |
| TC-039 | 自動 | Pass | `test_v736_followup.py`（`tests/test_*.py` 既定維持・失敗/0 件 WARN・`verify_evidence_bundle()` exit 1） |
| TC-040 | 自動 | Pass | `test_v736_followup.py`（`Phase 5連携`/`H-XX` 保護・実突合 `[x]`・ハブ圧縮・`--depth all`） |
| TC-041 | 自動 | Pass | `test_v736_followup.py`（`H-XX` 不一致 `[ ]`・旧版数 `[WARN]`・`--hub-threshold`・`--max-bytes` `truncated=True`） |
| TC-042 | 自動 | Pass | `test_v736_followup.py`（Phase 2 `TM101` スキップ・解決済 `TBD` 除外・未完了時制 8 語・状態ファイル・`RULE-606` マスキング） |
| TC-043 | 自動 | Pass | `test_v736_followup.py`（未解決 `TBD` 維持・5 除外ガード・`--pre-review` 境界・地の文二重ヲ格検出維持） |
| TC-044 | 自動 | Pass | `test_v736_followup.py`（同版追補 4 条件・7.4 節・コアスキル 18,356B→10,957B / −40.3%・冒頭目次 5 本・憲法 10,221B） |
| TC-045 | 自動 | Pass | `test_v736_followup.py`（特定モデル世代名 0 件・必須語句保持） |
| TC-046 | 自動 | Pass | `test_v736_followup.py`（Skip 構文 0 件・公開 4 文書同期・`README.md` 426 行） |
| TC-047 | 評価 | Pass | `EV-008` 5/5（100.0%、閾値 80.0% 以上） |

## 中断・再開の記録

- **現在の状態**: v7.3.6 追補（`REQ-016`〜`REQ-021` / `UNIT-017`〜`UNIT-022` / `TC-036`〜`TC-047` / `EV-008`）Phase 5 Product Owner 検収承認済・v7.3.6 公開完了（独立レビュー 2 名×2 周 `REVIEW: APPROVED`・`BUG101` 8/8・`REV101_Test` 29/29・全 4 帳票 73/73 件 `Closed`）。
- **次にやること**: 次期改訂待機（新規要望・Issue 発生時は Phase 0 から開始）。
