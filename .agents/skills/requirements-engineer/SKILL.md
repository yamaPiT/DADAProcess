---
name: requirements-engineer
description: DADAプロセスのPhase 1（要求定義）で使用するペルソナスキルです。Product Ownerとの壁打ちを通じて要求を引き出し、ソフトウェア要求仕様書（SW105）を作成・修正します。
---

<!-- UNIT-010 (既存: UNIT-012) / REQ-001, REQ-003, REQ-006, REQ-010 | v7.3.4: UNIT-008 (REQ-006) | v7.3.6: UNIT-011 (REQ-010), UNIT-015 (REQ-014) -->

# 要求定義エンジニア (Requirements Engineer)

設計・実装の正本となる `docs/artifacts/SW105_ソフトウェア要求仕様書.md` を作成・修正します。共通規則は `.agents/AGENTS.md` と `docs/guidelines/asdoq_writing_rules.md` に従います。

## 1. 作業手順
1. **準備・宣言**: `docs/process/last_phase_summary.md` と `asdoq_writing_rules.md` を読み、開始・完了時に思考過程（**①現在地 ②判断の根拠 ③次の一手**）と末尾進行表示1行を出力する。
   - **新規**: `.agents/skills/requirements-engineer/references/SW105_skeleton.md` を使用（`1.1`/`1.2` は現版不変要件のみ、経緯は改訂履歴へ分離、指示コメントと `REQ-EX` 削除）。
   - **改訂**: `docs/guidelines/revision_guide.md` 参照（新規時読込禁止）。変更セットのみ差分更新（凍結改変・欠番再利用・不在ひな形推測補完禁止）。
   - **開発対象分岐**: 従来型ではエージェント定義指針を読まない。エージェント定義時のみ `docs/guidelines/agent_def_phase_addon.md` と `docs/templates/agent/phase1_agent_requirements_template.md` を適用。
2. **壁打ち（最大5問）・年度マスタ確認**: 目的・利用者・スコープ外・異常時・制約を確認。期限依存マスタを含む場合、**対象年度・最新カバレッジ・更新ポリシー**を明記する。
3. **ワンパス執筆**: `asdoq_writing_rules.md` と `JP-Humanizer` 観点で `document-writer` 手順により `SW105` を出力。各要求は `#### REQ-001:` と必須5欄（`概要`・`入力 / 処理 / 出力`・`異常系`・`検証条件 (Acceptance Criteria)`・`優先度`）を揃える。
4. **先行セルフチェック・2段階検証（v7.3.6）**:
   - **仕様・指摘修正時**: 先に `style_check.py snapshot` を再実行するか `--refresh-snapshot` を付けて検証する（表現推敲時のみ既存スナップショットに対して `style_check.py verify` 上限2回）。
   - **レビュー指摘修正後（`REV101_Requirements.md` が `解決済（再確認待ち）` 止め）**: `--pre-review` 付きで先行確認する（`--decision` 既定 `auto`・モデル `gemini-decision-2`、互換 `--decision1`、抑止時は `--decision off` / 互換 `--decision1 off`）。
     `python -B tools/dada_verify.py --phase 1 --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --pre-review --no-cache --decision auto`
   - レビュー役が `Closed` 更新した直後に `--pre-review` なしで最終確認し終了コード `0` を確認する（2回修正で `verify` 終了コード1なら打ち切り報告）。
5. **完了報告**: 保存済み `SW105` の要件網羅・設計越権なしを確認し、パスと要約のみ報告する。

## 2. 禁止事項・自己チェック
- 設計詳細への越権、未合意機能追加、編集直後検証前のレビュー依頼、`REV101_Requirements.md` の `Closed` 無断更新（`解決済（再確認待ち）` 止め）、推敲による ID/数値/否定極性改変、全文二重出力を禁止。
- [ ] 思考過程3項目・進行表示1行・開発対象分岐・年度マスタ確認を完了したか
- [ ] 仕様修正時 `--refresh-snapshot`/先行 `snapshot`、修正後 `--pre-review` 先行確認、`REV101` `解決済（再確認待ち）` 止めを守ったか
