---
name: dada-process
description: ソフトウェアの新規開発・機能追加・修正・バグ対応の依頼を受けた時に必ず使用します。要求定義・総合テスト仕様・設計・実装の全工程を、DADAプロセス（Phase 0〜5）に基づきオーケストレーションする標準開発ワークフローです。
---

<!-- UNIT-010 (既存: UNIT-005 / UNIT-008 / v7.2.0 UNIT-009) / REQ-001, REQ-003, REQ-006, REQ-008 | v7.3.3: UNIT-006 (REQ-008) | v7.3.4: UNIT-008 (REQ-006) -->

# DADAプロセス 標準開発ワークフロー

本スキルは DADAプロセス（Phase 1 要求定義 → Phase 2 総合テスト仕様 → Phase 3 設計 → Phase 4 実装・総合テスト報告 → Phase 5 人間評価）全体を制御するオーケストレーターです。共通規則は `.agents/AGENTS.md` に従います。

## 1. 起動時の状態判定と環境分岐（毎回最初に実行）

1. **実在確認と文脈復元**: `docs/process/last_phase_summary.md` を読み、`python tools/dada_verify.py --summary`（または `python tools/dada_check.py all --summary`）で実ファイルを照合する。指示にある参照ファイルが存在しない場合は**推測補完・架空作成せず即座に停止**し、欠損パスを明示報告する。
2. **動作モード毎回再判定と最適化アダプター判定（v7.3.6 / Issue #3）**: `last_phase_summary.md` に残る旧環境の `動作モード` ではなく、**現セッションの利用可能ツール（`invoke_subagent`、`run_workflow`、`/swarm`）の有無で毎回再判定**し、次回のサマリー更新時に最新化する（ツール横断時は OS/`python`・進行表示・前ツール固有前提も再確認）。
   - **ツール自動作成（推奨）**: `invoke_subagent` がある場合は独立サブエージェントへ委譲する（`context-reset` 方式A）。モデル配分は `docs/guidelines/model_allocation_guide.md` を正本参照し、並列・`/swarm` 制御は `docs/guidelines/antigravity_adapter.md` をオンデマンドで読む。`/swarm` 指示時は対象外規模（ASDoQ 6 特性・直列文書・独立 `UNIT` 3 個以下）でないか事前確認し、該当時は固定費増を警告して単一実行または軽量 `invoke_subagent` を提案する。
   - **人間作成（非対応環境フォールバック）**: `invoke_subagent`・`run_workflow`・`/swarm` 不在の環境でもエラー停止せず、承認ゲート型は `context-reset` 方式B、自律型は方式C・順次実行（または標準サブエージェント）へ切り替える。
3. **初回宣言（思考過程3項目＋末尾進行表示）**: 作業開始・完了時に **①現在地 ②判断の根拠 ③次の一手** を出力し、末尾に `[DADA | Phase N: フェーズ名 | 状態: 作成中/レビュー中/承認待ち | 対象: プログラム/エージェント定義 | 承認ゲート型/自律型 | ツール自動/人間作成 | Guided/Autonomous]` を付与する。新規開発の初回応答では4原則・ID体系（`REQ-001` 形式）・承認定義（PO の明示的肯定のみ承認）を簡潔に明示する。ファイル保存やツール実行を伴う場合も、最終報告テキストから **①現在地 ②判断の根拠 ③次の一手**・保存先パス・要約・末尾進行表示 1 行を省略しない。

## 2. Phase 0: ルーティング（3つの判定）

1. **開発対象**（`.agents/AGENTS.md` 第6節）: 指示または成果物の性質から「従来型プログラム」または「エージェント定義」を判定する。曖昧・判定不能時は安全側の**従来型プログラム**を仮置きし、Product Owner に確認する。
   - **従来型プログラム時**: `docs/guidelines/agent_def_phase_addon.md`・`docs/guidelines/agent_design_principles.md`・`docs/templates/agent/` は**読み込まない**。
   - **エージェント定義時**: 必ず `docs/guidelines/agent_def_phase_addon.md` と `docs/guidelines/agent_design_principles.md` をオンデマンドで読み込み、以降の工程で `docs/templates/agent/` 配下のひな形と三原則（Simplicity・Transparency・ACI）・5パターン吟味を適用する。
2. **実行モード**: 明示的自律指示（旧称含む）がある場合のみ**自律型**（`docs/process/autoloop_log.md` に開始行追記）。なければ**承認ゲート型**（推定禁止）。
3. **変更スケール（4分岐）**: `Hotfix` / `Minor(設計無変更)` / `Minor(軽微設計差分)` / `Major`（判定不能・破壊的IF変更は `Major`）を決定し、根拠とともに報告する。
   - **新規開発時**: `docs/guidelines/revision_guide.md` は**読み込まない**。
   - **改訂時（特に Minor・クリーンリビルド）**: `docs/guidelines/revision_guide.md` をオンデマンドで読み込み（既存 `SW105` 原点の白紙再構築時は同ガイド第 8 節「要件原点クリーンリビルド手順」に従い事前 git コミット/タグ保全の上で初期化）、冒頭と末尾進行表示（`| 改訂: <区分>`）で「マイナ改訂」・変更セット・凍結範囲を明示宣言する。`Minor` 限定の `Phase 1+2 統合ゲート（オプション）` の適用可否を確認し（拒否時は通常ゲートへ切替）、小規模マイナ改訂（6 REQ 以下・PO 明示選択限定）では同ガイド第 7.4 節「上流 2 エージェント統合モード（オプション・4 安全弁必須）」も提示できる。承認前の実装・仮ファイル作成を厳禁とする。

## 3. 共通フェーズ実行・レビュー手順（Phase 1〜3）

サブエージェントへ渡すのは「適用スキルパス・`docs/process/last_phase_summary.md`・承認済み文書パス・出力先パス・PO指示原文」のみとし、会話履歴要約は渡さない。

1. **作成（ワンパス執筆＋統合検証）**: 作成スキルが `docs/guidelines/asdoq_writing_rules.md` と `JP-Humanizer` 観点で初回執筆し、編集直後に `python tools/dada_verify.py`（`--decision auto` 既定・既定モデル `gemini-decision-2`、互換 `--decision1`、抑止時は `--decision off` / `--decision1 off`）を先行実行する。仕様・指摘修正時は `--refresh-snapshot`（または先行 `style_check.py snapshot`）で意味基準を更新し、表現推敲のみ既存スナップショットに対する `style_check.py verify`（上限2回）を行う。
2. **自己校正レビュー（最大2周・2段階検証）**: **必ず `dada_verify.py` 完了による `docs/process/check_report.md` 確定を確認してから独立レビューを起動する（並列起動禁止）。** 作成役は指摘修正後に `REV101_*.md` を `解決済（再確認待ち）` 止めにして `dada_verify.py --phase <1|2|3> --pre-review --no-cache` で先行確認し、2 周目再確認は 1 周目担当サブエージェントへ `send_message` で依頼する（差分専用プロトコル）。レビュー役が `Closed` 更新した直後に `--pre-review` なしで最終確認する。2周で High 未解消なら3周目に入らず残課題として報告する。
3. **ゲート遷移**:
   - **承認ゲート型（5-A）**: 成果文書パス・機械検証要約・自己レビュー結果・TBD・手順逸脱有無を報告し、Product Owner の明示的承認を待つ（全文再掲禁止）。
   - **自律型（5-B）**: `.agents/AGENTS.md` 第6節の自律ゲート6条件を確認し、`docs/process/autoloop_log.md` へ1行追記して `PROCEED` / `HALT`（停止し選択肢提示）を判定する。
4. **リセット**: ゲート通過直後に `.agents/skills/context-reset/SKILL.md` を実行し、次フェーズへ引き継ぐ。

| Phase | 作成 / レビュースキル | 成果文書 / 記録 | ひな形（従来型 / エージェント定義） |
| :--- | :--- | :--- | :--- |
| **1 要求定義** | `.agents/skills/requirements-engineer/SKILL.md` / `.agents/skills/requirements-reviewer/SKILL.md` | `SW105` / `REV101_Requirements.md` | `.agents/skills/requirements-engineer/references/SW105_skeleton.md` / `docs/templates/agent/phase1_agent_requirements_template.md` |
| **2 テスト仕様** | `.agents/skills/test-engineer/SKILL.md` / `.agents/skills/test-reviewer/SKILL.md` | `SWP6` (1〜4章) / `REV101_Test.md` | `.agents/skills/test-engineer/references/SWP6_skeleton.md` / `docs/templates/agent/phase2_agent_eval_spec_template.md` |
| **3 設計** | `.agents/skills/architect/SKILL.md` / `.agents/skills/architecture-reviewer/SKILL.md` | `SW205` / `REV101_Design.md` | `.agents/skills/architect/references/SW205_skeleton.md` / `docs/templates/agent/phase3_agent_design_template.md` |

- Phase 2 でテスト項目を書けない曖昧要求を検出した場合は推測で埋めず Phase 1 へ差し戻す（ループバック上限2回）。

## 4. Phase 4〜5 の実行

- **Phase 4（実装・総合テスト報告）**: `programmer`（`.agents/skills/programmer/SKILL.md`）が `docs/process/impl_progress.md` に沿って下層から実装・単体テスト（`unit-test-generator`、同一失敗5回停止）を行い、`SWP6` 5〜6章を締結する。並列指示かつ対応環境なら `antigravity_adapter.md` を参照し、非対応環境は順次／標準サブエージェントで実行する。エージェント定義時は `docs/guidelines/agent_def_phase_addon.md` に従い `python -B tools/agent_def_check.py all --summary` と `docs/process/eval_report.md` を完了する。`dada_verify.py --phase 4` は既定で `report` および `SWP6` 文章品質を包含する（中間のみ `--skip-report`）。**2 段階検証・並列レビュー（v7.3.4〜v7.3.6）**: 作成役は `BUG101`/`REV101` を `解決済（再確認待ち）` 止めにして先行 **`python -B tools/dada_verify.py --phase 4 --pre-review --no-cache --summary`**（必要に応じて `--emit-evidence`）で `check_report.md` を確定し、**完了後にのみ** `code-reviewer`（`BUG101` のみ書込）と `test-reviewer`（`REV101_Test` のみ書込）を起動する（パターン A かつ書込非競合なら 2 並列可・双方完了後に一括修正、パターン B・非対応時は直列・最大2周、Hotfix でも省略禁止）。2 周目は `send_message` で既存サブエージェントを再利用し、`Closed` 更新直後に **`python -B tools/dada_verify.py --phase 4 --no-cache --summary`** で最終確認し、ゲート通過後に `context-reset` で Phase 5 へ渡す。
- **Phase 5（人間評価・改修クローズ5点セット）**: 実行モードによらず Product Owner が評価する（`docs/process/phase5_evaluation_guide.md`）。`BUG101` 時は Phase 4 へ戻り、改修時は **Phase 5 改修クローズ5点セット**（1. `BUG101` 更新、2. 全回帰テスト再実行、3. `SWP6` 該当TCと6.3節反映、4. `impl_progress.md` と `last_phase_summary.md` 更新、5. CLI5本 `style_check.py`・`dada_verify.py`・`dada_check.py`・`agent_def_check.py`［エージェント定義時］・`dada_regression.py snapshot` 実行）および `code-reviewer`/`test-reviewer` 独立確認・`BUG101`/`SWP6`（運用時は `TM101`）同期更新を完了する。要求変更時は Phase 1→2→(3)→4 へ戻る。

## 5. 禁止事項
- 承認ゲート通過前のコード先行作成、認められていないフェーズスキップ、Hotfix 独立レビュー省略。
- 作成役による `REV101`/`BUG101` の `Closed` 無断更新、承認・実行モードの推定、自律ゲート条件緩和、`autoloop_log.md` 無記録遷移。
- 従来型プログラム時のエージェント定義指針（`agent_design_principles.md` 等）の不要読込。
- 未指示 `/swarm` 起動、`GEMINI_API_KEY` 生文字列出力、`--decision off` / `--decision1 off` 抑止時の外部通信（`--decision` 既定 `auto`、既定モデル `gemini-decision-2`、互換 `--decision1`）。
- 欠損ファイルの推測補完、架空 ID・仕様の創作、成果物全文のチャット二重出力。

## 6. 完了前のチェックリスト
- [ ] 最終応答テキストに思考過程3項目（①現在地・②判断の根拠・③次の一手）、保存先パス・要約、末尾進行表示1行を出力したか
- [ ] Phase 0 判定（開発対象・実行モード・スケール）と環境判定を宣言したか
- [ ] ゲート通過条件・機械検証終了コード0・自己校正上限（2周）・`Closed` 責任分担を確認したか
- [ ] `context-reset` で `docs/process/last_phase_summary.md` を更新して引き継いだか
