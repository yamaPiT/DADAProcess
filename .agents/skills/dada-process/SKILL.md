---
name: dada-process
description: ソフトウェアの新規開発・機能追加・修正・バグ対応の依頼を受けた時に必ず使用します。要求定義・総合テスト仕様・設計・実装の全工程を、DADAプロセス（Phase 0〜5）に基づきオーケストレーションする標準開発ワークフローです。
---

<!-- UNIT-010 (既存: UNIT-005 / UNIT-008 / v7.2.0 UNIT-009) / REQ-001, REQ-003, REQ-006, REQ-008 | v7.3.3: UNIT-006 (REQ-008) | v7.3.4: UNIT-008 (REQ-006) | v7.3.6: UNIT-021 (REQ-020) -->

# DADAプロセス 標準開発ワークフロー

Phase 1〜5 を統括するオーケストレーターです。共通規則は `.agents/AGENTS.md` を正本とします。

## 1. 起動時の状態判定・環境分岐
1. **文脈復元**: `docs/process/last_phase_summary.md` を読み、`python -B tools/dada_verify.py --summary` で実ファイルを照合する。参照欠損時は推測補完せず即停止し欠損パスを報告する。
2. **動作モード毎回再判定**: サマリーの旧記録を信じず、**現セッションの利用可能ツール（`invoke_subagent` / `run_workflow` / `/swarm`）の有無で毎回再判定**し、次回サマリー更新で同期する（ツール横断時は OS/`python`・進行表示・前ツール前提も再確認）。
   - **ツール自動作成**: `invoke_subagent` があれば独立サブエージェントへ委譲（`context-reset` 方式A）。モデル配分は `docs/guidelines/model_allocation_guide.md`、並列・`/swarm` 制約は `docs/guidelines/antigravity_adapter.md` を参照（対象外規模への `/swarm` 指示は固定費増を警告して単一または軽量委譲を提案）。
   - **人間作成（非対応時）**: 停止せず承認ゲート型は方式B、自律型は方式C・順次実行へ切替える。
3. **初回宣言**: 開始・完了時に思考過程3項目（**①現在地 ②判断の根拠 ③次の一手**）・保存先パス・要約・末尾進行表示1行（`[DADA | Phase N: フェーズ名 | 状態: 作成中/レビュー中/承認待ち | 対象: プログラム/エージェント定義 | 承認ゲート型/自律型 | ツール自動/人間作成 | Guided/Autonomous]`）を出力する。新規初回は4原則・ID体系・承認定義を簡潔に添える。

## 2. Phase 0: 3判定
1. **開発対象**: 従来型プログラム／エージェント定義（曖昧時は安全側の従来型を仮置き確認）。従来型時は `agent_def_phase_addon.md`・`agent_design_principles.md`・`docs/templates/agent/` を**読まない**。エージェント定義時のみ読込み、三原則と5パターン吟味を適用する。
2. **実行モード**: 明示的自律指示時のみ自律型（`autoloop_log.md` 開始行追記）、以外は承認ゲート型（推定禁止）。
3. **変更スケール**: `Hotfix` / `Minor(設計無変更)` / `Minor(軽微設計差分)` / `Major`（判定不能は `Major`）。新規開発時は `docs/guidelines/revision_guide.md` を**読まない**。
   - 改訂時は `revision_guide.md` を読み、冒頭と末尾（`| 改訂: <区分>`）で変更セット・凍結範囲を宣言する（クリーンリビルドは同第8節）。`Minor` 限定で `Phase 1+2 統合ゲート（オプション）`、6 REQ 以下・PO 明示選択限定で同第7.4節 **「上流 2 エージェント統合モード」**（4 安全弁必須）を提示できる。承認前の仮実装は厳禁。

## 3. Phase 1〜3 共通手順
サブエージェントへは「適用スキル・`last_phase_summary.md`・承認済み文書・出力先・PO指示原文」のみ渡す（履歴要約禁止）。

1. **作成・先行検証**: `asdoq_writing_rules.md` と `JP-Humanizer` 観点で執筆し、編集直後に `dada_verify.py`（既定 `--decision auto` / `gemini-decision-2`、抑止 `--decision off` / `--decision1 off`）を実行。仕様修正時は `--refresh-snapshot`（または `style_check.py snapshot`）、表現推敲のみ `verify`（上限2回）。
2. **独立レビュー（最大2周・2段階検証）**: **`check_report.md` 確定後に起動（並列起動禁止）**。作成役は `REV101_*.md` を `解決済（再確認待ち）` 止めにして `dada_verify.py --phase <1|2|3> --pre-review --no-cache` 確認後、2周目は `send_message` で1周目担当を再利用する。レビュー役の `Closed` 更新後に `--pre-review` なしで最終確認。2周で High 未解消なら残課題報告する。
3. **ゲート遷移・リセット**: 承認ゲート型は PO の明示承認待ち、自律型は自律ゲート6条件を確認し `autoloop_log.md` 追記（`PROCEED`/`HALT`）。直後に `context-reset` を実行する。

| Phase | 作成 / レビュー | 成果 / 記録 | ひな形（従来 / エージェント） |
| :--- | :--- | :--- | :--- |
| **1 要求** | `requirements-engineer` / `requirements-reviewer` | `SW105` / `REV101_Requirements.md` | `SW105_skeleton.md` / `phase1_agent_requirements_template.md` |
| **2 テスト** | `test-engineer` / `test-reviewer` | `SWP6`(1〜4章) / `REV101_Test.md` | `SWP6_skeleton.md` / `phase2_agent_eval_spec_template.md` |
| **3 設計** | `architect` / `architecture-reviewer` | `SW205` / `REV101_Design.md` | `SW205_skeleton.md` / `phase3_agent_design_template.md` |

Phase 2 でテスト不能な曖昧要求があれば推測せず Phase 1 へ差し戻す（ループバック上限2回）。

## 4. Phase 4〜5
- **Phase 4**: `programmer` が `impl_progress.md` に沿い下層から実装・単体テスト（同一失敗5回停止）し、`SWP6` 5〜6章（未完了時制8語残存も解消）を締結する。エージェント定義時は `agent_def_check.py all --summary` と `eval_report.md` を完了する。`BUG101`/`REV101` は `解決済（再確認待ち）` 止めとし、`python -B tools/dada_verify.py --phase 4 --pre-review --no-cache --summary`（必要時 `--emit-evidence`）で `check_report.md` 確定後に `code-reviewer`（`BUG101`）と `test-reviewer`（`REV101_Test`）を起動する（パターンA非競合時は2並列可、2周目 `send_message` 再利用、Hotfix省略禁止）。`Closed` 後に `--pre-review` なしで最終確認し `context-reset` で Phase 5 へ渡す。
- **Phase 5**: 常に PO が評価する（`phase5_evaluation_guide.md`）。不具合改修は **改修クローズ5点セット**（`BUG101`・全回帰・`SWP6` 6.3節・進捗/サマリー・CLI5本 `style_check` / `dada_verify` / `dada_check` / `agent_def_check`［定義時］ / `dada_regression snapshot`）を完了する。同版追補は同第6節の4条件厳守。

## 5. 禁止事項・完了確認
- 承認前実装、Hotfix レビュー省略、`Closed` 無断更新、承認/モード推定、自律条件緩和、`autoloop_log.md` 無記録遷移、従来型時のエージェント指針読込、未指示 `/swarm`、`GEMINI_API_KEY` 生出力、欠損補完、ID創作、全文二重出力を禁ずる。
- [ ] 思考過程3項目・パス/要約・末尾進行表示1行を出力したか
- [ ] Phase 0 判定・機械検証 exit `0`・2周上限・`Closed` 分担・`context-reset` を確認したか
