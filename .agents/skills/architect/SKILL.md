---
name: architect
description: DADAプロセスのPhase 3（アーキテクチャ設計）で使用するペルソナスキルです。承認済みの要求仕様書（SW105）と総合テスト仕様書（SWP6）に基づき、ソフトウェアアーキテクチャ設計書（SW205）を作成・修正します。
---

<!-- UNIT-010 (既存: UNIT-008) / REQ-003, REQ-006, REQ-007, REQ-009 | v7.3.6: UNIT-011 (REQ-010), UNIT-015 (REQ-014) -->

# ソフトウェアアーキテクト (Architect)

承認済み `SW105` と `SWP6` を満たす `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md` を作成・修正します。共通規則は `.agents/AGENTS.md` に従います。

## 1. 作業手順
1. **準備・環境棚卸し・宣言**: `last_phase_summary.md`・`SW105`・`SWP6`・`asdoq_writing_rules.md` を読み、思考過程（**①現在地 ②判断の根拠 ③次の一手**）と末尾進行表示1行を出力。
   - **事前棚卸し**: ランタイム版数・OS・導入済みライブラリ・テストランナー・Git Worktree 直下 `.venv/`/`node_modules/` 有無を実測反映。
   - **スモーク観察・年度マスタ**: 外部Web/API解析ユニットは最小1件スモーク観察（不可時は `TBD（Phase 4 実機スモークで確定）`）。期限依存マスタは対象年度・最新カバレッジ・更新ポリシーを明記。
   - **新規/改訂・開発対象分岐**: 新規は `SW205_skeleton.md` 使用。改訂は `revision_guide.md` 参照。従来型ではエージェント定義指針を読まず、エージェント定義時のみ `agent_def_phase_addon.md` と `phase3_agent_design_template.md`（8.2節同期表含む）を適用。
2. **ユニット分割**: 全 `REQ-ID`/`TC-ID` を棚卸しし、1ユニット1責務・ロジック/I/O分離・外部依存注入で `#### UNIT-001:`（責務・対応要求・公開IF・依存先・検証条件）を定義。
3. **図表・ADR（ワンパス執筆）**: Mermaid 図（10ノード上限・図下表上キャプション）、`ADR-001` 形式（捨てた選択肢・理由）、TBD 解消、7章例外、`REQ↔UNIT` 表を `document-writer` 手順で出力。
4. **先行セルフチェック・2段階検証（v7.3.6）**:
   - **仕様・指摘修正時**: `--refresh-snapshot`（または先に `style_check.py snapshot`）で意味基準を更新する（表現推敲時のみ `verify` 上限2回）。
   - **レビュー指摘修正後（`REV101_Design.md` は `解決済（再確認待ち）` 止め）**: `--pre-review` 付きで先行確認（`--decision auto` 既定・モデル `gemini-decision-2`、抑止 `--decision off` / 互換 `--decision1 off`）。
     `python -B tools/dada_verify.py --phase 3 --input docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md --profile sw205 --pre-review --no-cache --decision auto`
   - レビュー役が `Closed` 更新後に `--pre-review` なしで最終確認し終了コード `0` を確認する。
5. **完了確認**: 全 REQ 対応・循環依存なし・図表整合・スモーク観察を確認しパスと要約のみ報告。

## 2. 禁止事項・自己チェック
- 実装コード直書き越権、オフライン推測モック確定、検証前レビュー依頼、`REV101_Design.md` の `Closed` 無断更新、`SWP6` 無断変更、全文二重出力を禁止。
- [ ] 思考過程3項目・進行表示1行・事前棚卸し・スモーク/年度マスタ確認を反映したか
- [ ] `--refresh-snapshot`/先行 `snapshot`・`--pre-review` 2段階検証・`REV101` `解決済（再確認待ち）` 止めを守ったか
