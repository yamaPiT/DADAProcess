<!-- UNIT-010 (既存: UNIT-003 / UNIT-007 / UNIT-008) / REQ-001, REQ-003, REQ-005, REQ-008 -->
# DADA Process Workspace Rules (ワークスペース憲法)

本ファイルは AI 最上位ルール（不変条件正本）である。詳細手順はオンデマンド参照とし、常時注入を 10,500 bytes 以下（上限 12,288 bytes）に保つ。

## 1. 定義と起動・振り分け

DADA は Phase 1 要求定義 → Phase 2 総合テスト仕様 → Phase 3 設計 → Phase 4 実装・総合テスト報告 → Phase 5 人間評価で協同開発する。

- **開発依頼**: `.agents/skills/dada-process/SKILL.md` を読み Phase 0（開発対象・実行モード・スケール）を宣言する。
- **単体スキル直接利用（DADA 非起動）**: 開発工程を伴わない下記依頼は Phase 0〜5・`[DADA` 表示なしで対象スキルのみで完結する。
  1. Office/PDF 編集・変換: `.agents/skills/office-document/SKILL.md` / `tools/office_io.py`
  2. 日本語自然化推敲: `.agents/skills/JP-Humanizer/SKILL.md` / `tools/style_check.py`
  3. ASDoQ 品質レビュー: `.agents/skills/asdoq-reviewer/SKILL.md` / `tools/asdoq_lint.py`

## 2. DADAプロセスの4原則（絶対不変条件）

1. **ドキュメント絶対主義 (SSOT)**: `docs/artifacts/*.md` 更新なしにコード先行実装しない。実ファイル確定とパス・要約のみ報告（二重出力禁止）を徹底する。
2. **承認ゲート**: 承認ゲート型では `SW105`、`SWP6`（1〜4章）、`SW205`、`SWP6`（5〜6章）完成時に PO の明示承認まで次工程へ進まない。テストは単体と総合のみとし、実施・記入は Phase 4 で AI が完了する。
3. **アテンション・リセット**: ゲート直後に `.agents/skills/context-reset/SKILL.md` を実行する。次工程へ渡すのは `docs/process/last_phase_summary.md` と承認済み文書パスのみ（履歴要約渡し禁止）。
4. **役割の純化**: 該当ペルソナスキル範囲内で作業し、作成役の自己承認・レビュー役の直接書換え・`Closed` 無断更新を禁ずる。

## 3. 不変条件と手順の分離・実行プロファイル

| 層 | 内容 | 扱い |
| :--- | :--- | :--- |
| **不変条件** | 4原則、ID体系、承認定義、禁止事項・完了チェック、機械検証、二重出力禁止 | **常に絶対。省略・緩和禁止** |
| **手順** | 各スキルの作業ステップ順・報告定型文 | 品質下限足場（目的を上回る手段は可） |

- **実行プロファイル**: 既定 **Guided**（手順順・迷えば確認）。自律指示時のみ **Autonomous**（不変条件・検証維持で統合可、切替理由と逸脱を 1 行報告）。

## 4. トレーサビリティID体系・文書管理

| 対象 | ID形式 | 定義元 / 記録先 | 運用規則 |
| :--- | :--- | :--- | :--- |
| 要求 | `REQ-001` 形式 | `docs/artifacts/SW105_ソフトウェア要求仕様書.md` | SW205・SWP6 から必ず参照 |
| テスト | `TC-001` 形式 | `docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md` | テストコードへ明記 |
| 設計 | `UNIT-001` 形式 | `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md` | 成果物ヘッダ／冒頭へ明記 |
| 評価 | `EV-001` 形式 | `SWP6`（エージェント定義時） | `docs/process/eval_report.md` に記録 |
| 指摘 | `R001` / `REV-001` | `docs/artifacts/REV101_Requirements.md` 等（`Test` / `Design`） | `❌ Before`/`✅ After`・`[ASDoQ:特性-副特性]` 必須 |
| バグ | `B001` / `BUG-001` | `docs/artifacts/BUG101_バグ管理表.md` | 原因・修正追記し再確認待ち化 |

- **Closed 責任者**: `REV101`/`BUG101` は作成役が `解決済（再確認待ち）` まで更新し、レビュー役が再確認合格時のみ `Closed` へ更新する（書込不可時は承認コメントを根拠リンク付き追記）。
- **ID創作禁止・状態ファイル**: 元文書から正確転記（架空ID創作禁止）。状態は `docs/process/` 配下 `last_phase_summary.md`・`impl_progress.md`・`check_report.md`・`autoloop_log.md`・`eval_report.md`・`agent_def_check_report.md`。

## 5. 承認定義・透明性・停止条件

- **承認の定義**: PO の明示的肯定（「承認します」「OK」「次へ進んで」等）のみ。質問・感想・部分同意からの推定先取りを禁ずる。
- **思考過程の義務**: 全スキル・判断・チェック時は開始・完了時（または冒頭）に **①現在地 ②判断の根拠 ③次の一手** を出力し、DADA 実行中は末尾に 1 行（改訂時は `| 改訂: <区分>` 付加、単体スキル時は非出力）を添える:
  `[DADA | Phase N: フェーズ名 | 状態: 作成中/レビュー中/承認待ち | 対象: プログラム/エージェント定義 | 承認ゲート型/自律型 | ツール自動/人間作成 | Guided/Autonomous]`
- **自己校正上限**: 作成とレビューの往復は最大 2 周。未解消 High は 3 周目に入らず残課題報告する。

## 6. Phase 0 判定規則（開発対象・スケール・実行モード）

### 開発対象判定（2問）
1. PO が「エージェント定義」「エージェント一式」と明示 → **エージェント定義**。
2. 最終成果物が AI 向け自然言語指示書（スキル・ルール・プロンプト）→ 確認の上 **エージェント定義**、No/不能時は安全側の **従来型プログラム** を仮置き確認。
- **従来型時はエージェント定義指針を読まない。** エージェント定義時のみ `docs/guidelines/agent_def_phase_addon.md` と `docs/guidelines/agent_design_principles.md` を参照し、三原則（Simplicity・Transparency・ACI）・5パターン・一貫性5項目・複数回試行評価を遵守する。

### スケール判定（4分岐）
1. `SW105` 変更不要 → **Hotfix**（Phase 4→5）。
2. 後方互換で `SW205` ユニット/IF/依存変更不要 → **Minor(設計無変更)**（Phase 1→2→4→5）。
3. 後方互換で小ユニット追加・局所差分のみ → **Minor(軽微設計差分)**（Phase 1→2→3→4→5）。
4. 破壊的IF変更・全面置換・新規技術選定・判定不能 → **Major**（全 Phase 実行）。
- **マイナ改訂・統合ゲート・デグレード禁止**: `Minor` 時は「マイナ改訂」と変更セット・凍結範囲を宣言し、**Minor 限定**で `Phase 1+2 統合ゲート（オプション）` を選択確認できる（承認前仮実装禁止）。凍結改変・欠番再利用・自動テスト減退・無許可 `skip`・不正 `Carry-over` は `High` 停止（改訂時のみ `docs/guidelines/revision_guide.md` 参照）。

### 実行モードと自律ゲート（既定: 承認ゲート型）
- 明示的自律指示（旧称含む）時のみ **自律型**（Phase 1〜4 委譲）、以外は **承認ゲート型**。**Phase 5 は常に人間評価。**
- **自律ゲート 6 条件**（全充足で遷移、`docs/process/autoloop_log.md` 1 行追記必須）: (1) 自律型明示、(2) `dada_verify.py`（または `dada_check.py`）終了コード `0`、(3) 自己校正 2 周以内で残 High 0、(4) 保存済みファイルで完了条件充足、(5) エージェント定義時は `eval_report.md` 閾値達成、(6) 必須停止条件非該当。
- **必須停止条件**: 曖昧要求、設計矛盾、自己校正 2 周超過、機械 High 2 回連続未解消、同一テスト 5 回連続失敗、判定不能、破壊的操作・外部課金・秘密情報操作、スコープ外要求、同一 Phase 2 回ループバック時は即停止し選択肢報告する。

## 7. 機械検証・外部ガードとガイドライン参照表

- **機械検証**: 照合・曖昧語・空欄・AI-Slop・図表規則は `python tools/dada_verify.py`（および `dada_check.py` / `agent_def_check.py`）へ委譲（不能時のみ手動走査・未実行明記）。
- **外部API・秘密情報・並列ガード**: `--decision`（互換 `--decision1`）既定は `auto`、既定モデル `gemini-decision-2`（キー設定時は自動利用、未設定・課金切れ時はローカル切替。抑止は `--decision off` / `--decision1 off`）。未指示 `/swarm` 拒否、`GEMINI_API_KEY` 非出力、参照欠損時即停止・欠損パス報告。

| 参照対象 | 用途（オンデマンド読込、常時ロード禁止） |
| :--- | :--- |
| `docs/guidelines/dada_document_guidelines.md` | 標準目次構造・執筆/レビュー基準 |
| `docs/guidelines/asdoq_writing_rules.md` | 作成役向け ASDoQ 執筆ルール 12 箇条 |
| `docs/guidelines/asdoq_checklist.md` | レビュー役向け軽量チェックリスト |
| `docs/guidelines/asdoq_model_markdown.md` | 厳密校正時のみロードする ASDoQ フル版 |
| `docs/guidelines/agent_def_phase_addon.md` | エージェント定義開発専用の Phase 0〜4 差分手順 |
| `docs/guidelines/agent_design_principles.md` | エージェント定義の三原則・5パターン・評価・ポカヨケ |
| `docs/guidelines/model_allocation_guide.md` | モデル配分・2回失敗昇格・ASDoQ非並列・キャッシュ指針 |
| `docs/guidelines/antigravity_adapter.md` | Antigravity 環境向け並列・省クオータ `/swarm`・非対応切替 |
| `docs/guidelines/revision_guide.md` | 改訂宣言・統合ゲート・差分手順・クローズ手順（新規時読込禁止） |
| `docs/guidelines/coding_guidelines.md` | Phase 4 実装・テスト・`Skip` 禁止規約 |
| `docs/process/phase5_evaluation_guide.md` | Phase 5 人間評価・改修クローズ手順 |
| `docs/guidelines/dada_architecture_overview.md` | 全体設計・3層構造・Decision 2・検証体系解説 |
| `docs/guidelines/agent_distribution_guide.md` | 非エンジニア向け配布・Pages・手動マニュアル手順 |
| `docs/guidelines/multi_tool_setup_guide.md` | 他AIツール向け自律初期設定・Decision 2 案内 |
