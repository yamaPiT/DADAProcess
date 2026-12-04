# 実装進捗台帳 (Implementation Progress)

- **対象設計書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（版数: 1.0）
- **最終更新日**: 2026-12-04

## 実装順序の方針
依存されている側（下層）から順に実装する。`UNIT-001`（依存なし）→ `UNIT-002`（依存: `UNIT-001`）→ `UNIT-003`（依存: `UNIT-001, UNIT-002`）→ `UNIT-004`（依存: `UNIT-001, UNIT-003`）→ `UNIT-005`＋付随同期 12 ファイル（依存: `UNIT-002, UNIT-003, UNIT-004`）→ `UNIT-006`（依存: `UNIT-001, UNIT-002, UNIT-003`）の順に進める。

## 進捗表

| UNIT-ID | ユニット名 | 対応要求 | 状態 | 実装ファイル | テスト | 備考 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| UNIT-001 | `asdoq_lint.py` Layer 1 `auto` モードおよび課金切れフォールバック制御 | REQ-001, REQ-002 | 完了 | `tools/asdoq_lint.py` | 5件グリーン | `TC-001`〜`TC-005`（`test_v721_enhancements.py`）完了 |
| UNIT-002 | `dada_verify.py` 統合検証 CLI の `--decision1 auto` 連携・キャッシュ整合 | REQ-001, REQ-002 | 完了 | `tools/dada_verify.py` | 11件グリーン | `test_dada_verify.py` 6件 + `TC-001`〜`TC-005` 5件完了 |
| UNIT-003 | `.agents/AGENTS.md` ワークスペース憲法の `--decision1 auto` 方針同期 | REQ-003 | 完了 | `.agents/AGENTS.md` | 1件グリーン | 12,288B以下維持・冒頭 `UNIT-003` 追記 (`TC-006`) |
| UNIT-004 | `.agents/skills/asdoq-reviewer/SKILL.md` 単体文書レビュー役の `auto` 既定運用 | REQ-003 | 完了 | `.agents/skills/asdoq-reviewer/SKILL.md` | 1件グリーン + EV合格 | 冒頭 `UNIT-004` 追記 (`TC-006`)・`EV-001`(10/10)・`EV-002`(10/10) 合格 |
| UNIT-005 | `.agents/skills/dada-process/SKILL.md` オーケストレーターおよび付随同期文書群の同期 | REQ-003 | 完了 | `.agents/skills/dada-process/SKILL.md` | 1件グリーン | 冒頭 `UNIT-005` 追記＋付随同期 12 ファイル (`TC-006`) |
| UNIT-006 | `README.md` 性能結論・形態素解析 3 層解説・`auto` 既定・Worktree 案内 | REQ-004, REQ-005 | 完了 | `README.md` | 4件グリーン + EV合格 | 末尾 `UNIT-006` 追記 (`TC-009`,`TC-011`,`TC-014`,`TC-015`)・`EV-003`(10/10)・`EV-004`(10/10) 合格 |

## SWP6テストの実行状況

| TC-ID | 実行区分 | 実行結果 | 備考 |
| :--- | :--- | :--- | :--- |
| TC-001 | 自動 | Pass | `UNIT-001`, `UNIT-002` (`unittest` 60件合格内) |
| TC-002 | 自動 | Pass | `UNIT-001`, `UNIT-002` |
| TC-003 | 自動 | Pass | `UNIT-001`, `UNIT-002` |
| TC-004 | 自動 | Pass | `UNIT-001`, `UNIT-002` |
| TC-005 | 自動 | Pass | `UNIT-001`, `UNIT-002` |
| TC-006 | 自動 | Pass | `UNIT-003`〜`UNIT-005`＋付随同期 12 ファイル (`agent_def_check.py` 0件) |
| TC-007 | 評価 | Pass | `EV-001` Rerun2: 10/10 合格（100% >= 90%） |
| TC-008 | 評価 | Pass | `EV-002`: 10/10 合格（100% >= 90%） |
| TC-009 | 自動 | Pass | `UNIT-006` |
| TC-010 | 評価 | Pass | `EV-003`: 10/10 合格（100% >= 90%） |
| TC-011 | 自動 | Pass | `UNIT-006` |
| TC-012 | 評価 | Pass | `EV-004` Rerun: 10/10 合格（100% >= 90%） |
| TC-013 | 自動 | Pass | 既存 52 件＋新規テスト 8 件（計 60 件 Pass・skip 0 件） |
| TC-014 | 自動 | Pass | `UNIT-006` |
| TC-015 | 自動 | Pass | `UNIT-006` |

## 中断・再開の記録

- **現在の状態**: Phase 4 承認済（`SWP6` 報告書承認済・`README.md` / `LICENSE` v7.2.1 更新・`context-reset` 完了）→ **Phase 5（人間評価）** へ移行。
- **次にやること**: Product Owner（マサ）が `docs/process/phase5_evaluation_guide.md` 等を参照して実機評価・検収を行う。
