# (REV101) アーキテクチャ設計レビュー記録表

【運用ルール】
1. **人間（Product Owner）**または**レビュアーエージェント**が、アーキテクチャ設計書（`SW205`）をレビューし、指摘事項を「指摘内容」列に記入します。指摘分類は **`[ASDoQ:特性-副特性]`** 形式で統一して記述します。
2. **AIエージェント（作成役）**は、この記録表を読み込んで指摘箇所を修正し、「対応結果・修正内容」を追記して、ステータスを **`解決済（再確認待ち）`** に変更します。
3. **レビュー役または人間**が再確認に合格したときのみ、ステータスを **`Closed`** へ更新します（作成役自身による `Closed` 更新は禁止。書込不可の外部レビュー環境では承認コメントを根拠リンク付きで追記）。

## 1. 第 1 周レビュー指摘一覧（2026-12-28）

- **対象文書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（v0.1）
- **参照した機械検証**: `docs/process/check_report.md`（確定済み: `High=0 / Mid=0 / 要確認=1`、未編集のため再利用）
- **件数要約**: `High=1` / `Mid=3` / `Low=2`（計 6 件、うち `RULE-206` 要確認 1 件を含む）
- **判定**: **`REVIEW: REJECTED`**（`High` 指摘解消および実コード整合修正のため `architect` へ差し戻し）

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 指摘内容 (人間が記入) | 対応結果・修正内容 (AIが記入) | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R001 | 2026-12-28 | `SW205` 3.2節 `UNIT-001` 公開インターフェース（135行目） | **重要度: High** `[ASDoQ:整合性-無矛盾性]` 実コード `tools/asdoq_lint.py` に `extract_structural_cross_reference` 関数は存在せず、実際の関数名は `_build_cross_reference`（913行目）である。実在しない関数名を参照すると Phase 4 実装者が不要な新規関数を作成または参照エラーを起こす。<br>❌ Before: `引数・入力: 既存の extract_structural_cross_reference / analyze_document_layer0 引数（変更なし）。`<br>✅ After: `引数・入力: 既存の _build_cross_reference（heading_figure_table_check を返却）および analyze_document_layer0 の引数（変更なし）。` | 実関数名 `_build_cross_reference` へ修正済。（第 2 周再確認: `SW205` 135行目で解消確認） | Closed |
| R002 | 2026-12-28 | `SW205` 3.2節 `UNIT-001` 検証条件（141行目） | **重要度: Mid** `[ASDoQ:整合性-無矛盾性]` `表8` は `tools/release_audit.py` の ACI 仕様表であり、`missing_intro_sections` 固定章節除外一覧は `表12` である（ADR-003 448行目は `表12 参照` で一致）。<br>❌ Before: `導入文あり・箇条書きあり・表のみ・### 1 個・除外見出し（表8 確定一覧）・Phase 2 SWP6 第 5〜6 章では 0 件になる。`<br>✅ After: `導入文あり・箇条書きあり・表のみ・### 1 個・除外見出し（表12 確定一覧）・Phase 2 SWP6 第 5〜6 章では 0 件になる。` | 表参照を `表12` へ修正済。（第 2 周再確認: `SW205` 141行目で解消確認） | Closed |
| R003 | 2026-12-28 | `SW205` 3.2節 `UNIT-004`（183行目）、5.4節 表8（376行目）、8.1節 `ADR-003`（448行目）、8.2節 表12（462行目） | **重要度: Mid** `[ASDoQ:整合性-無矛盾性]` `ADR-003` は「既存 `history_scan_status` と命名を揃えて予測可能性と保守性を高めるため」としているが、実コード `tools/release_audit.py`（991〜1034行目）の `history_scan_status` 値は `"executed"` / `"warning_unavailable"` / `"skipped_not_requested"` であり、`SW205` 記載の `"ok"` / `"warning_unavailable"` / `"skipped"` と語彙が不統一である。また表8 の標準出力 `<OK\|NG>` も実コード（1040〜1043行目）の `OK` / `VIOLATIONS` と一致しない。<br>❌ Before: `deleted_scan_status（"ok" / "warning_unavailable" / "skipped"）` および `RELEASE-AUDIT: <OK\|NG> \| scope=... \| ...`<br>✅ After: `deleted_scan_status（"executed" / "warning_unavailable" / "skipped_not_requested"）` および `RELEASE-AUDIT: <OK\|VIOLATIONS> \| scope=... \| scanned=... \| violations=... \| history=...` | `deleted_scan_status` 値および表8 標準出力を実コード準拠へ統一済。（第 2 周再確認: `SW205` 183・376・448・462行目で解消確認） | Closed |
| R004 | 2026-12-28 | `SW205` 3.2節 `UNIT-003`（169行目）、5.2節 表6（342〜349行目）、5.3節 表7（357〜363行目）、5.5節 表9（387〜394行目） | **重要度: Mid** `[ASDoQ:保守性-持続可能性]` ACI 仕様表に実コードおよび使用例との不一致が 3 点ある。(1) 表6 のコマンド行に `--profile` と `--decision` が欠落しているのに使用例で両引数を使用している（一貫性5項目 #3 違反）。(2) 表7 と `UNIT-003` は `export` の終了コードに `1=警告` を記しているが、実コード `tools/office_io.py`（3195〜3197行目）の `export` サブコマンドは `return 0` 固定である。(3) 表9 の標準出力欄が「集計要約行」のみで実コード（1191行目）の `EVAL-HARNESS:` 形式が未記載である。<br>❌ Before: 表6 `python -B tools/dada_verify.py --phase <1\|2\|3\|4> [--input <path>] [--changed-ids <ids>] [--focus-changed] [--auto-snapshot] [--no-cache] [--summary]` / 表7 `0=成功 / 1=警告 / 2=引数・実行エラー` / 表9 `集計要約行`<br>✅ After: 表6 `python -B tools/dada_verify.py --phase <1\|2\|3\|4> [--input <path>] [--profile <sw105\|swp6\|sw205\|general>] [--decision <auto\|on\|off>] [--changed-ids <ids>] [--focus-changed] [--auto-snapshot] [--no-cache] [--summary]` / 表7 `0=成功 / 2=引数・実行エラー`（既存 `export` 実装に準拠） / 表9 `EVAL-HARNESS: cases=<件数> skipped=<件数> executed=<件数> ...`（`--summary` 時） | 表6 コマンド行・表7 終了コード・表9 標準出力を実コード準拠へ修正済。（第 2 周再確認: `SW205` 169・345・363・391行目で解消確認） | Closed |
| R005 | 2026-12-28 | `SW205` 3.2節 `UNIT-002` 検証条件（156行目、直前 `check_report.md` 要確認 `RULE-206`） | **重要度: Low** `[ASDoQ:整合性-一貫性]` 「`asdoq_lint` および `style_check` の再計算回数が 0 回になる」は修飾範囲が曖昧になる `RULE-206` パターンに該当する。<br>❌ Before: `このとき asdoq_lint および style_check の再計算回数が 0 回になる。`<br>✅ After: `asdoq_lint の再計算回数と、style_check の再計算回数がともに 0 回になる。` | `RULE-206` 対象文を分割・明確化済。（第 2 周再確認: `SW205` 156行目および `asdoq_lint` 0 件で解消確認） | Closed |
| R006 | 2026-12-28 | `SW205` 3.2節 `UNIT-007`（221〜234行目）・`UNIT-008`（236〜250行目） | **重要度: Low** `[ASDoQ:整合性-無矛盾性]` 3.1節ファイル構成（76〜106行目）で `agent_def_phase_addon.md` と `agent_distribution_guide.md` が `UNIT-007` / `UNIT-008` の双方にまたがるが、3.2節で各ユニットの編集担当節境界が明示されておらず、Phase 4 での編集競合・抜け漏れリスクがある。<br>❌ Before: `UNIT-007` 出力・戻り値で圧縮対象 2 節のみ記述し、`UNIT-008` 出力・戻り値でファイル名 8 本のみ列挙する。<br>✅ After: `UNIT-007` は `agent_def_phase_addon.md` の「評価ハーネス 5 原則」正本集約および `agent_distribution_guide.md` の冒頭ジャンプ目次を担当する。`UNIT-008` は `agent_def_phase_addon.md` の決定論アサーション 2 原則、および `agent_distribution_guide.md` の Step 2・付録 B・方式 R2 分離ルールを担当する。 | `UNIT-007`・`UNIT-008` の編集担当節境界を明記済。（第 2 周再確認: `SW205` 228・244行目で解消確認） | Closed |

## 2. 合格項目の根拠引用（反証確認済み）

| 観点 | 判定 | 対象文書内の根拠引用 |
| :--- | :--- | :--- |
| `C1_purpose`（目的適合性・事前棚卸し） | 合格 | 1.1節（14行目）「本設計書は、承認済み `SW105` v1.0 および `SWP6` v1.0 に基づき、DADAProcess v7.3.5 改訂開発（`UNIT-001`〜`UNIT-009`）の静的構造・制御方式・インタフェース・例外処理を定義します。」1.2節（18〜20行目）に Python `3.15.1`・`unittest`・Office 依存 7 パッケージ導入済・`.venv/` なしの実測棚卸し結果を明記。 |
| `C2_maintainability`（ADR・TBD 解消） | 一部合格（R004 除く） | 8.1節 `ADR-001`〜`ADR-003`（434〜450行目）に全 3 件の「捨てた選択肢」と不採用理由を明記。8.2節 表12（456〜462行目）で `SW105` 表11 #1・#3 と `SWP6` 表1 の TBD をすべて確定。 |
| `C3_consistency`（トレーサビリティ・同期表・図表規則） | 一部合格（R001〜R003, R005, R006 除く） | 8.3節 表14（476〜487行目）で `REQ-001`〜`REQ-008` 全 8 件が `UNIT-001`〜`UNIT-009` に対応。8.2節 表13（464〜470行目）に模擬ファイルパス同期表を配置。3.1節 図1（9 ノード）と 4.2節 図2（participant/actor 計 4 名）は Mermaid 10 ノード上限を満たし、図下・表上キャプションも適合。依存グラフは非循環（DAG）。 |
| `C5_readability`（ラベル固定・段落構成・可読性） | 合格 | 3.2節（128〜265行目）で全 9 ユニットが `- **責務**:` 等テンプレート固定ラベルおよびサブ箇条書き展開を遵守。1段落1トピック・個人ホーム絶対パス非含有・特定モデル世代名非含有を確認。 |
| テスト実行可能性（`TC-001`〜`TC-017`・`EV-001`〜`EV-003`） | 合格（R001〜R004 解消前提） | `TC-001`〜`TC-017` 全 17 件が `UNIT-001`〜`UNIT-009` の公開IF・ACI 仕様へ対応し、`EV-001`〜`EV-003` は `UNIT-005`・`UNIT-006`・`UNIT-008`・`UNIT-009`（`eval_cases.json`）で実行・観測可能。 |
| ポカヨケ 8 基準（8.4節 表15） | 合格 | 493〜504行目の表15に基準 1〜8 全 8 行が記載され、空欄なし。 |
| 外部スモーク観察・年度マスタ監査 | 対象外（確認済） | 本改訂 `UNIT-001`〜`UNIT-009` に外部 Web/API スクレイピング解析ユニットおよび年度・法改正・期限依存マスタは含まれない。 |

## 3. 第 2 周再確認レビュー総括（2026-12-28）

- **対象文書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（v0.1 修正後、`SW205` 直接編集なし）
- **参照した機械検証**: `docs/process/check_report.md`（`High=0 / Mid=0 / 要確認=1`、`mode=pre-review`。`asdoq_lint` 側の `RULE-206` 要確認は 0 件となり、残る要確認 1 件は再確認前の `REV101_Design.md` 未クローズ行のみであることを確認）
- **再確認結果**:
  - `R001`（High）: `SW205` 135行目 `_build_cross_reference` への修正を確認 → `Closed`
  - `R002`（Mid）: `SW205` 141行目 `表12 確定一覧` への修正を確認 → `Closed`
  - `R003`（Mid）: `SW205` 183・376・448・462行目での語彙統一と `RELEASE-AUDIT: <OK|VIOLATIONS>` 出力形式整合を確認 → `Closed`
  - `R004`（Mid）: `SW205` 169・345・363・391行目でのコマンド行・終了コード・`EVAL-HARNESS:` 標準出力形式整合を確認 → `Closed`
  - `R005`（Low）: `SW205` 156行目の文分割および `asdoq_lint` `RULE-206` 0 件を確認 → `Closed`
  - `R006`（Low）: `SW205` 228・244行目での `UNIT-007`・`UNIT-008` 編集担当節境界明記を確認 → `Closed`
- **新規指摘**: なし（`High=0` / `Mid=0` / `Low=0` / 未解決 0 件 / クローズ 6 件）
- **最終判定**: **`REVIEW: APPROVED`**（Phase 3 設計承認ゲート通過可）
