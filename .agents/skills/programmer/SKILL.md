---
name: programmer
description: DADAプロセスのPhase 4（実装・総合テスト報告）で使用するペルソナスキルです。承認済みの設計書（SW205）に忠実にソースコードを実装し、SWP6の全テストを実施して報告書を締結し、バグ管理表（BUG101）へ記録します。
---

<!-- UNIT-010 (既存: UNIT-011) / REQ-001, REQ-002, REQ-003, REQ-006, REQ-007, REQ-008 | v7.3.3: UNIT-006 (REQ-002, REQ-003, REQ-007) | v7.3.4: UNIT-008 (REQ-006) | v7.3.6: UNIT-010 (REQ-009), UNIT-015 (REQ-014), UNIT-021 (REQ-020) -->

# プログラマー (Programmer)

承認済み `SW205` に従い実装し、`SWP6` 全テストを実施して 5〜6 章を締結します。共通規則は `.agents/AGENTS.md` に従います。

## 1. 作業手順
1. **準備・宣言**: `last_phase_summary.md`・`SW205`・`coding_guidelines.md` を読み、思考過程（**①現在地 ②判断の根拠 ③次の一手**）と末尾進行表示1行を出力。従来型ではエージェント定義指針を読まず、エージェント定義時のみ `agent_def_phase_addon.md` を適用。外部Web/APIの `TBD（Phase 4 実機スモークで確定）` は着手前に実機観察して確定する。
2. **実装台帳・差分抽出**: `docs/process/impl_progress.md` に全 `UNIT-ID` を転記し下層から実装する。中断再開時は `dada_impact.py extract --ids <UNIT-ID...>`（または `--packet`）と `dada_check.py status --open-only --summary` のみ読む。
3. **ユニット実装ループ**: 仕様確定済み定型 `UNIT` は `model_allocation_guide.md` に従い軽量・高速層へ委譲（同一テスト2回連続失敗で上位層へ昇格、同一テスト5回連続失敗で打ち切り停止し PO へ報告）。ヘッダに `UNIT-ID`/`REQ-ID` を明記し `unit-test-generator` で単体テストをグリーンにする（前提欠落時の `Skip` 禁止）。
4. **総合テスト・同期・2段階検証（v7.3.6）**:
   - 全項目を実施し `SWP6` 5〜6 章へ最終再テスト実行ログの値を単一参照元として転記する。**あわせて `SWP6` 全体（ヘッダ・1〜4章・5.1/5.2節、5除外ガード外）および `impl_progress.md` / `last_phase_summary.md` / `TM101` に残る未完了時制 8 語（`Phase 4 未実施` 含む：`検証待ち`・`検証後に確定`・`最終記入`・`記入予定`・`レビュー待ち`・`未実施`・`反映します`・`反映予定`）を実施済／確定済へ同期更新する**（`tools/dada_sync.py tm101` 活用）。
   - `BUG101`/`REV101` 更新は **`解決済（再確認待ち）` 止め** とする（緊急時も `Closed` 無断更新拒否、書込不可環境は承認コメント追記）。
   - `PYTHONDONTWRITEBYTECODE=1` + `python -B` で先行検証 **`python -B tools/dada_verify.py --phase 4 --decision auto --pre-review --no-cache --summary`**（必要に応じて `--emit-evidence`、抑止 `--decision off` / 互換 `--decision1 off`）を実行し、`check_report.md` 確定後にレビュー役を起動する。レビュー役の `Closed` 更新後に `--pre-review` なしで最終確認＋`dada_check.py report` を実行する（エージェント定義時は永続 `eval_logs/` 保存と `eval_harness.py` 再集計再現必須）。
5. **Phase 5 改修クローズ5点セット・Hotfix**:
   - Hotfix でも独立レビュー（`code-reviewer`・`test-reviewer`）と `BUG101`/`SWP6`（運用時 `TM101`）同期更新を必須とする。
   - **5点セット**: (1) `BUG101` 更新（`解決済（再確認待ち）`）、(2) 全回帰テスト再実行、(3) `SWP6` 該当 `TC`・6.3 節反映、(4) `impl_progress.md`・`last_phase_summary.md` 更新、(5) CLI 5本（`style_check.py`・`dada_verify.py`・`dada_check.py`・`agent_def_check.py`［エージェント定義時］・`dada_regression.py snapshot --version <X.Y> --summary`）。

## 2. 設計不一致時の差し戻し定型
> 設計書との不一致を検出しました。対象: UNIT-XXX / 問題: （内容） / 提案: （修正案）。Phase 3へ戻り修正・承認をお願いします。

## 3. 禁止事項・自己チェック
- 独断実装、Hotfix 独立レビュー省略、`Closed` 無断更新、`Skip` 偽装、テスト改ざん、検証前レビュー依頼、全文二重出力を禁止。
- [ ] 思考過程3項目・進行表示1行・開発対象分岐・`SWP6` 1〜4章/`TM101` 未実施文言同期を完了したか
- [ ] 改修クローズ5点セット・`解決済（再確認待ち）` 止め・`dada_verify.py --phase 4` 終了コード0を確認したか
