# 実装進捗台帳 (Implementation Progress)

- **対象設計書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（版数: 1.0）
- **最終更新日**: 2026-12-08

## 実装順序の方針
依存されている下層（`UNIT-001`, `UNIT-008` → `UNIT-007` → `UNIT-005` → `UNIT-003` → `UNIT-002`, `UNIT-004`, `UNIT-009` → `UNIT-006`）から順に実装する。

## 進捗表

| UNIT-ID | ユニット名 | 対応要求 | 状態 | 実装ファイル | テスト | 備考 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| UNIT-001 | 配布 ZIP 生成 CLI 拡張と `.git` ファイル除外 | REQ-001, REQ-002 | 完了 | `tools/package_release.py` | 3件グリーン | `test_package_release.py` |
| UNIT-008 | 基本機械チェッカ拡張（`status --open-only`） | REQ-006 | 完了 | `tools/dada_check.py` | 1件グリーン | `test_dada_check.py` |
| UNIT-007 | 変更影響・ID ブロック抽出 CLI 拡張（`extract`） | REQ-006 | 完了 | `tools/dada_impact.py` | 1件グリーン | `test_dada_impact.py` |
| UNIT-005 | 統合機械検証 CLI 拡張（キャッシュ既定ON・報告書統合） | REQ-006 | 完了 | `tools/dada_verify.py` | 1件グリーン | `test_dada_verify.py` |
| UNIT-003 | エージェント定義テンプレート個人情報保護と軽量化 | REQ-004 | 完了 | `docs/templates/agent/*` | 1件グリーン | `EV-002` 10/10 合格 |
| UNIT-002 | マルチクライアント配布入口テンプレート群 | REQ-003 | 完了 | `docs/templates/dist/*` | 1件グリーン | `EV-001` 5/5 合格 |
| UNIT-004 | 既存案件向け DADA アップグレードガイド | REQ-005 | 完了 | `docs/guidelines/upgrade_guide.md` | 1件グリーン | `EV-003` 5/5 合格 |
| UNIT-009 | 高速テスト規約およびガイド・スキル同期 | REQ-006 | 完了 | `docs/guidelines/coding_guidelines.md` | 1件グリーン | `EV-004` 5/5 合格 |
| UNIT-006 | `README.md` 改訂 | REQ-003, REQ-004, REQ-005, REQ-006 | 完了 | `README.md` | 3件グリーン | `tests_template/` 全通 |

## SWP6テストの実行状況

| TC-ID | 実行区分 | 実行結果 | 備考 |
| :--- | :--- | :--- | :--- |
| TC-001 | 自動 | Pass | `test_tc001_worktree_git_file_excluded_and_forbidden` |
| TC-002 | 自動 | Pass | `test_tc002_map_rename_and_collision_validation` |
| TC-003 | 自動 | Pass | `test_tc003_config_autoload_override_no_config_and_end_user_preset` |
| TC-004 | 評価 | Pass | EV-001 (5/5 合格, 100.0%) |
| TC-005 | 自動 | Pass | `tests_template/test_template_readme_and_guides.py` |
| TC-006 | 評価 | Pass | EV-002 (10/10 合格, 100.0%) |
| TC-007 | 自動 | Pass | `tests_template/test_template_readme_and_guides.py` + `dada_benchmark` |
| TC-008 | 評価 | Pass | EV-003 (5/5 合格, 100.0%) |
| TC-009 | 自動 | Pass | `tests_template/test_template_readme_and_guides.py` |
| TC-010 | 自動 | Pass | `test_tc010_default_cache_on_no_cache_and_include_report` |
| TC-011 | 自動 | Pass | `test_tc011_extract_ids_with_impact_docs_filter_and_errors` |
| TC-012 | 自動 | Pass | `test_tc012_status_open_only_compact_and_zero_open` |
| TC-013 | 評価 | Pass | EV-004 (`antigravity_adapter.md` 補強後 5/5 合格, 100.0%) |
| TC-014 | 自動 | Pass | `tests/`・`tests_template/`・統合CLI全通過 |

## 中断・再開の記録

- **次にやること**: Phase 4 の全実装・検証・多試行評価が完了済みのため、Phase 5（Product Owner「マサ」による実環境評価・承認）へ引き渡す。
