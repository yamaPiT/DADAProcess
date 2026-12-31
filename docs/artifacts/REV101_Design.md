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

## 4. 追補レビュー記録（v7.3.6 Phase 3 設計: UNIT-010〜UNIT-016）

- **対象文書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（v1.4 差分: `UNIT-010`〜`UNIT-016`・表16〜表20・6〜8 章差分）
- **参照した機械検証**: `docs/process/check_report.md`（確定済み: `High=0 / Mid=1 / 要確認=2`・`[優先:変更範囲]` 0 件・終了コード `0`、未編集のため再利用）
- **件数要約**: `High=0` / `Mid=3` / `Low=3`（計 6 件、うち `RULE-206` 要確認 1 件を含む。凍結範囲 `UNIT-006` 217行目および `UNIT-009` 269行目の機械指摘は凍結保護のため対象外）
- **判定**: **`REVIEW: APPROVED`**（第 1 周 `REVIEW: REJECTED` 差し戻し後、第 2 周再確認で `R-ADD-001`〜`R-ADD-006` 全 6 件 `Closed`）

### 4.1 第 1 周追補レビュー指摘一覧（2026-12-29）

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 重要度 | 指摘内容（追補） | 対応結果・修正内容 | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| R-ADD-001 | 2026-12-29 | `SW205` 5.6節 表16（504行目）・5.7節 表17（519行目）・5.8節 表18（534〜540行目）・5.10節 表20（564行目） | Mid | `[ASDoQ:整合性-無矛盾性]` 既存ツールの実コード CLI 定義および `TC-031` 検証契約と、表16〜表18・表20の記載に欠落がある。(1) `tools/dada_check.py`（2004行目）の `command` choices にある `code` が表16 から欠落しており、`TC-031` が要求する `dada_check.py code` を観測できない（既存 `--root`・`--no-report`・`--open-only` も省略）。(2) `tools/dada_impact.py`（733〜739行目）の `extract` にある既存オプション `--root`・`--docs`・`--format` が表20 から欠落している。(3) 表17 に既存 `表6` オプションとの併用注記がない。(4) 表18 に `dada_regression.py verify-docs`（889〜894行目）の既存 `--root`・`--baseline`・`--scale`・`--format` および `release_audit.py --strict-emails` 使用例が欠落している。<br>❌ Before: 表16 `python -B tools/dada_check.py <report\|trace\|lint\|all\|status> [--phase <1\|2\|3\|4\|all>] [--pre-review] [--summary]` / 表17 既存表6オプション言及なし / 表18 `verify-docs` 使用例のみ・既存オプション省略 / 表20 `python -B tools/dada_impact.py extract --ids <REQ-ID,...> [--packet [出力パス]] [--with-impact] [--summary]`<br>✅ After: 表16 `python -B tools/dada_check.py <all\|trace\|lint\|code\|status\|report> [--phase <1\|2\|3\|4\|all>] [--root <dir>] [--open-only] [--pre-review] [--no-report] [--summary]` / 表17 の引数欄に「表6 の既存オプション（`--profile`・`--decision`・`--changed-ids`・`--focus-changed`・`--auto-snapshot`）を併用可能」と追記 / 表18 `verify-docs [--root <dir>] [--baseline <path>] [--scale <minor\|major>] [--format <markdown\|json>]` を補記し使用例へ `python -B tools/release_audit.py --root . --scope all --strict-emails --summary` を追記 / 表20 `python -B tools/dada_impact.py extract --ids <REQ-ID,...> [--root <dir>] [--docs <SW105\|SW205\|SWP6>...] [--with-impact] [--packet [出力パス]] [--format <markdown\|json>] [--summary]` | 表16〜表20 の既存引数・`code` サブコマンド・`表6` 併用注記・`--strict-emails` 使用例を補記済。（第 2 周再確認: `SW205` 559・575・589・595・619〜620行目で解消確認） | Closed |
| R-ADD-002 | 2026-12-29 | `SW205` 6章 表10（585行目） | Mid | `[ASDoQ:整合性-無矛盾性]` 表10 の `docs/process/eval_cases.json` 行が `EV-001〜EV-005`・書く主体 `UNIT-009` のままで、`UNIT-016`（363行目: `eval_cases.json 計 7 ケース`）および表13（681〜682行目: `EV-006`・`EV-007`）と矛盾している。また `UNIT-013` の出力先 `docs/artifacts/TM101_トレーサビリティマトリクス.md` が表10 に未掲載である。<br>❌ Before: `\| docs/process/eval_cases.json \| JSON（EV-001〜EV-005、strip_markdown キー対応） \| UNIT-009 \| UNIT-005 \|`（`TM101` 行なし）<br>✅ After: `\| docs/process/eval_cases.json \| JSON（EV-001〜EV-007、strip_markdown キー対応） \| UNIT-009, UNIT-016 \| UNIT-005 \|` および `\| docs/artifacts/TM101_トレーサビリティマトリクス.md \| Markdown（6 列構成・備考列先頭マーカー＋手動注記） \| UNIT-013 \| 作成役・レビュー役・PO \|` | 表10 `eval_cases.json` を `EV-001`〜`EV-007`・`UNIT-009, UNIT-016` へ更新し、`TM101` 行を追記済。（第 2 周再確認: `SW205` 640〜641行目で解消確認） | Closed |
| R-ADD-003 | 2026-12-29 | `SW205` 3.1節（79〜135行目） | Mid | `[ASDoQ:整合性-無矛盾性]` 3.1節「成果物のファイル構成」と図1が凍結範囲 `UNIT-001`〜`UNIT-009` のみの記述であり、新規ファイル `tools/dada_sync.py`（`UNIT-013`）・`tests/test_v736_improvements.py`（`UNIT-016`）と `UNIT-010`〜`UNIT-016` の変更対象・依存方向が 3.1節から追跡できない。<br>❌ Before: 3.1節に `UNIT-001`〜`UNIT-009` のファイル構成と図1のみ記載する。<br>✅ After: 既存のファイル構成と図1を非破壊保持した直下に、追補分（`v7.3.6 追補ファイル構成`：`tools/dada_sync.py`・`tests/test_v736_improvements.py`・各更新ファイル）と `図3：v7.3.6 追補ユニットの依存方向`（Mermaid 7 ノード、`UNIT-010`〜`UNIT-016`）を追記する。 | 3.1 節に v7.3.6 追補ファイル構成と `図3`（Mermaid 7 ノード）を追記済。（第 2 周再確認: `SW205` 137〜187行目で解消確認） | Closed |
| R-ADD-004 | 2026-12-29 | `SW205` 5.6節 表16〜5.10節 表20（498〜569行目） | Low | `[ASDoQ:可読性-表現適切性]` 文書内の表番号出現順が `表1〜表9 → 表16〜表20 → 表10〜表15` と飛び番号になっており、既存凍結参照（`SW105` 表11 #3、`REV101` の `表12`）を維持する追補番号付けである理由が未記載である。<br>❌ Before: 5.6節が説明注記なしで `**表16：tools/dada_check.py の ACI 仕様**` から開始する。<br>✅ After: 5.6節見出し直下に「既存 `表10`〜`表15` の参照番号を固定維持するため、v7.3.6 追補の ACI 仕様表には連番 `表16`〜`表20` を付与する。」の注記を追記する。 | 5.6 節見出し直下に既存表番号固定・追補連番 `表16`〜`表20` の理由注記を追記済。（第 2 周再確認: `SW205` 552行目で解消確認） | Closed |
| R-ADD-005 | 2026-12-29 | `SW205` 3.2節 `UNIT-011`（296行目）・`UNIT-013`（323行目）・`UNIT-014`（336〜337行目） | Low | `[ASDoQ:理解容易性-関係性]` (1) `UNIT-011` に `decision_fallback` の `ttl_sec=3600`・`api_key_hash` および `表12` 参照がない。(2) `UNIT-013` の「配布一覧 3 本」のフルパス列挙がない。(3) `UNIT-014` の「5 項目格納」と `表12` 8 キー（メタデータ 3 キー＋検証内容 5 キー）の対応および「除外 4 箇所」のフルパス列挙がない。<br>❌ Before: `UNIT-011`「decision_fallback キャッシュ利用時の cached_local_fallback 表示」/ `UNIT-013`「配布一覧 3 本を同期する」/ `UNIT-014`「一時生成物除外 4 箇所」「5 項目格納」<br>✅ After: `UNIT-011`「`decision_fallback`（`reason`・`recorded_at`・`ttl_sec=3600`・`api_key_hash`、詳細は表12 参照）」/ `UNIT-013`「`tools/README.md`・`tools/export_skillset.py`（`dada-core`）・`docs/guidelines/upgrade_guide.md`（標準ツール 18 ファイル）を同期する」/ `UNIT-014`「`.gitignore`・`docs/guidelines/upgrade_guide.md` 第 2 章・`tools/release_audit.py`・`tools/dada_regression.py` の 4 箇所を同期し、`phase4_evidence.json`（メタデータ 3 キー＋検証内容 5 項目、スキーマは表12 参照）を出力する」 | `UNIT-011` の `表12` 参照、`UNIT-013` 配布一覧 3 本、`UNIT-014` 除外 4 箇所とメタ 3 キー＋検証 5 項目を明記済。（第 2 周再確認: `SW205` 349・375・388〜389行目で解消確認） | Closed |
| R-ADD-006 | 2026-12-29 | `SW205` 8.1節 `ADR-006`（650行目、直前 `check_report.md` 要確認 `RULE-206`） | Low | `[ASDoQ:整合性-一貫性]` 「全既存テストのパス契約および既存利用者のコマンドが破壊される」が `RULE-206`（`AとBのC` 修飾範囲の曖昧さ）に該当している。<br>❌ Before: `本体の tests/ を tests/dada/ へ移動すると、全既存テストのパス契約および既存利用者のコマンドが破壊される。`<br>✅ After: `本体の tests/ を tests/dada/ へ移動すると、全既存テストのパス契約が破壊される。加えて、既存利用者のコマンドも互換性を失う。` | `ADR-006` を 2 文へ分割し `RULE-206` を解消済。（第 2 周再確認: `SW205` 705行目および最新 `check_report.md` で `RULE-206` 消滅を確認） | Closed |

### 4.2 追補合格項目の根拠引用（反証確認済み）

| 観点 | 判定 | 対象文書内および実測の根拠引用 |
| :--- | :--- | :--- |
| `REQ-009`〜`REQ-015` 網羅性 | 合格 | 8.3節 表14（700〜706行目）で `REQ-009`→`UNIT-010`, `UNIT-016`、`REQ-010`→`UNIT-011`, `UNIT-016`、`REQ-011`→`UNIT-012`, `UNIT-016`、`REQ-012`→`UNIT-013`, `UNIT-016`、`REQ-013`→`UNIT-014`, `UNIT-016`、`REQ-014`→`UNIT-015`, `UNIT-016`、`REQ-015`→`UNIT-016` と全 7 要求が対応済み。 |
| `TC-020`〜`TC-035` / `EV-006`〜`EV-007` 実行可能性 | 合格 | 3.2節 `UNIT-010`〜`UNIT-016`（330〜419行目）の検証条件に `TC-020`〜`TC-035` および `EV-006`〜`EV-007` が漏れなく割り当てられ、表16〜表20の既存オプションも補記完了。8.2節 表13 に `EV-006`・`EV-007` の同期方針も明記。 |
| `SW105` 表11 #5・`TC-030` の TBD 解消（表12） | 合格 | 8.2節 表12（666〜670行目）に `decision_fallback` キー仕様、表キャプション空白検出規則、`dada_sync.py` 備考マージ仕様、`phase4_evidence.json` スキーマ、および軽量化対象 9 スキルの改訂前基準バイト数を確定記載。実ファイル実測合計 `58,432 bytes`（`requirements-engineer` 7,572B〜`dada-check` 3,920B）と 1 バイト誤差なく一致することを確認。 |
| `ADR-004`〜`ADR-006`（捨てた選択肢・実コード裏付け） | 合格 | 8.1節 `ADR-004` は `tools/dada_impact.py` 33行目の実在する `import dada_regression` を根拠とし、関数内遅延 import を決定（捨てた選択肢: 新規第 3 モジュール分離）。`ADR-005` は `--no-cache` 透過、`ADR-006`（705行目、2 文分割で `RULE-206` 解消）は `tests/` 非移動および `scope="dist"`・判定不能時の `FAIL` 維持を決定し、全件に捨てた選択肢と不採用理由を明記。 |
| ポカヨケ 8 基準（8.4節 表15） | 合格 | 8.4節 表15（716〜723行目）で基準 1〜8 すべてに `UNIT-010`〜`UNIT-016` が適用済みで空欄なし。 |
| 凍結範囲・禁止事項保護 | 合格 | `UNIT-001`〜`UNIT-009` の記述は非破壊保持。個人ユーザー名入り絶対パスおよび特定モデル世代名の混入は 0 件（`Select-String` 実測確認）。`SW205` 本体の直接書換えは未実施。 |

### 4.3 第 2 周再確認レビュー総括（2026-12-29）

- **対象文書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（v1.4 修正後、`SW205` 直接編集なし）
- **参照した機械検証**: `docs/process/check_report.md`（`DADA-VERIFY: WARN | High=0 / Mid=1 / 要確認=1 | mode=pre-review`、`[優先:変更範囲]` 0 件。残る Mid 1・要確認 1 は凍結範囲 `UNIT-006` 269行目および `UNIT-009` 321行目の既存指摘のみで、`ADR-006` の `RULE-206` は解消済み）
- **再確認結果**:
  - `R-ADD-001`（Mid）: `SW205` 559・575・589・595・619〜620行目で表16 `code` ほか既存オプション・表17 併用注記・表18 `--strict-emails` 使用例・表20 既存オプションの補記を確認 → `Closed`
  - `R-ADD-002`（Mid）: `SW205` 640〜641行目で表10 `eval_cases.json`（`EV-001`〜`EV-007`・`UNIT-009, UNIT-016`）および `TM101` 行追記を確認 → `Closed`
  - `R-ADD-003`（Mid）: `SW205` 137〜187行目で v7.3.6 追補ファイル構成および `図3：v7.3.6 追補ユニットの依存方向`（Mermaid 7 ノード・図下キャプション）追記を確認 → `Closed`
  - `R-ADD-004`（Low）: `SW205` 552行目で 5.6節の表番号固定・連番 `表16`〜`表20` 理由注記を確認 → `Closed`
  - `R-ADD-005`（Low）: `SW205` 349・375・388〜389行目で `UNIT-011` 表12 参照・`UNIT-013` 配布一覧 3 本・`UNIT-014` 除外 4 箇所とメタ 3 キー＋検証 5 項目の明記を確認 → `Closed`
  - `R-ADD-006`（Low）: `SW205` 705行目の 2 文分割および最新 `check_report.md` での `RULE-206` 消滅を確認 → `Closed`
- **新規指摘**: なし（`High=0` / `Mid=0` / `Low=0` / 未解決 0 件 / クローズ 6 件）
- **最終判定**: **`REVIEW: APPROVED`**（Phase 3 設計承認ゲート通過可）

## 5. 追補レビュー記録（v7.3.6 第 2 追補 / 上流統合モード監査: UNIT-017〜UNIT-022）

- **対象文書**: `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（v1.5 差分: `UNIT-017`〜`UNIT-022`・図4・表21〜表22・`ADR-007`〜`ADR-009`・表10〜表15 差分）
- **参照した機械検証**: `docs/process/check_report.md`（`--phase 3 --pre-review` 確定済み・`High=0 / Mid=4 / 要確認=5`）。なお `Mid 1`（`SW205:317` `UNIT-006` 長文）・`要確認 1`（`SW205:369` `UNIT-009` 読点過多）は凍結範囲の既知指摘、`TM101` `Mid 3` は Phase 3 時点未同期のため非指摘。
- **件数要約**: **第 1 周 `High=0` / `Mid=3` / `Low=1`（計 4 件）→ 第 2 周再確認後 未解決 0 件（全 4 件 `Closed`）**（既存 `R001`〜`R006`・`R-ADD-001`〜`R-ADD-006` 計 12 件は非破壊保持・全件 `Closed`）
- **判定**: **`REVIEW: APPROVED`**（`R-ADD-007`〜`R-ADD-010` 全件解消・再確認合格。上流 3 文書一括承認ゲート通過可）

### 5.1 第 1 周追補レビュー指摘一覧（2026-12-31）

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 重要度 | 指摘内容（追補） | 対応結果・修正内容 | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| R-ADD-007 | 2026-12-31 | `SW205` 3.1 節 図4（L223〜L233） | Mid | `[ASDoQ:整合性-無矛盾性]` 3.2 節 `UNIT-021` の依存先欄に `UNIT-015, UNIT-019, UNIT-020` と明記されているにもかかわらず、`図4：v7.3.6 第 2 追補ユニットの依存方向` には `U17`〜`U21 --> U22` の 5 本しかなく、追補ユニット間依存 `U19 --> U21`・`U20 --> U21` が図から欠落している（6 ノード・Mermaid 10 ノード上限内・非循環維持可）。<br>❌ Before: 図4 に `U17..U21 --> U22` の 5 本のみ記載。<br>✅ After: 図4 に `U19 --> U21` と `U20 --> U21` の 2 本の矢印を追加し、3.2 節依存先と図を 1 対 1 一致させる。 | `SW205` `図4` へ `U19 --> U21` および `U20 --> U21` の依存矢印を追加し、3.2 節依存先と 1 対 1 一致させた。<br>[第 2 周再確認] `SW205` `図4`（6 ノード・7 矢印・DAG）で 3.2 節との一致を確認し合格。 | Closed |
| R-ADD-008 | 2026-12-31 | `SW205` 3.2 節 `UNIT-019`（L500）・`UNIT-020`（L513）・表11 #20（L829）・表12（L908） | Mid | `[ASDoQ:整合性-無矛盾性]` (1) `UNIT-019`（L500）と表11 #20（L829）が「`SWP6` 表2」と誤記している（正本表記は「`SWP6` 3.3節 PO連携サブ表」）。(2) `UNIT-020` の `_scan_process_state_files()` が検出する「未完了語」集合と「非実在パス」抽出規則が未定義である。(3) `UNIT-019` / 表22 / 表12 の `--hub-threshold` の型・単位（件数 `int` か比率 `float` か）と `change_packet.md` での `truncated=True` 出力箇所が未定義である。<br>❌ Before: `UNIT-019`「`SWP6` 表2 の全 `H-XX`」・`--hub-threshold` 型未定義 / `UNIT-020`「`_scan_process_state_files()` の未完了語と非実在パス `Mid` 検出」<br>✅ After: `UNIT-019`・表11 #20 を「`SWP6` 3.3節 PO連携サブ表」へ統一し、`--hub-threshold <int>`（接続 `REQ` 件数しきい値）と `change_packet.md` 先頭メタデータ欄 `truncated=True` 表記を明記する。表12 に `_scan_process_state_files()` の対象語（上記 8 語・`--pre-review` 時 `レビュー待ち` のみ除外）および非実在パス抽出対象（`tests/`・`src/`・`tools/` 配下）を確定記載する。 | `UNIT-019`・表11 #20 を「`SWP6` 3.3節 PO連携サブ表」へ統一し、`--hub-threshold <int>`・`change_packet.md` 先頭メタデータ欄 `truncated=True`・`_scan_process_state_files()` 対象 8 語/パス規則（`tests/`・`src/`・`tools/` 配下）を表12 へ確定記載済。<br>[第 2 周再確認] `SW205` `UNIT-019`・表11 #20・表12・表22 の整合を確認し合格。 | Closed |
| R-ADD-009 | 2026-12-31 | `SW205` 5.11 節 表21（L755〜L766）・5.12 節 表22（L774）・8.2 節 表12（L904） | Mid | `[ASDoQ:整合性-無矛盾性]` (1) 表21（`tools/dada_upgrade.py`）の終了コード `1` が「拒否・警告あり」と曖昧であり、`--dry-run` 時および stale file 検出のみの終了コードが `0` か `1` か未確定。(2) 表10 L791 にある `test_result` の任意キー `warning` が、表12 L904 の `phase4_evidence.json` スキーマ定義から欠落している（文書内不整合）。(3) 表12 に `REQUIRED_GITIGNORE_ENTRIES` 既存 4 項目（`tools/setup_adapter.py` L76〜L81）と `.gitignore` 10 項目内訳の対応が未明記。<br>❌ Before: 表21 `0=成功 / 1=拒否・警告あり / 2=必須ディレクトリ不在・引数エラー` / 表12 L904 `test_result: {ran, failures, errors, skipped, elapsed_sec, exit_code}`<br>✅ After: 表21 を `0=成功（ドライラン・stale file 提示のみ含む） / 1=保護拒否または独自追記スキップ発生 / 2=必須ディレクトリ不在・引数エラー` へ明確化し、表12 L904 に `warning（任意）` を追記し、表12 へ `REQUIRED_GITIGNORE_ENTRIES` 既存 4 項目＋`RECOMMENDED_V736_GITIGNORE_ENTRIES` 2 項目を明記する。 | `UNIT-017`/表21 終了コードを `0=成功（既定ドライラン・stale file 提示のみを含む） / 1=保護拒否または独自追記スキップ発生` へ明確化し、表12 の `test_result` へ `warning（任意）`・`REQUIRED_GITIGNORE_ENTRIES` 4 項目・`RECOMMENDED_V736_GITIGNORE_ENTRIES` 2 項目・10 項目内訳を明記済。<br>[第 2 周再確認] `UNIT-017`・表21・表10・表12 の完全一致を確認し合格。 | Closed |
| R-ADD-010 | 2026-12-31 | `SW205` 2.1 節（L37）・8.2 節 表12（L910） | Low | `[ASDoQ:理解容易性-関係性]` (1) 2.1 節 L37 が v7.3.5 初版の「計 9 ユニット」記述のみで、v7.3.6 追補（`UNIT-010`〜`UNIT-016`・`UNIT-017`〜`UNIT-022`）を含む全 22 ユニット構成の案内が欠落している。(2) 表12 L910 の「Phase 5 同版追補 4 条件」について、現行 `docs/process/phase5_evaluation_guide.md` にはまだ未記載であるため、Phase 4 で `UNIT-021` 実装時に追記確定する旨を明示すると追跡性が高まる。<br>❌ Before: 2.1 節「計 9 ユニットを追加改修します。」 / 表12 L910「4 条件の正本は `docs/process/phase5_evaluation_guide.md`」<br>✅ After: 2.1 節末尾に「v7.3.6 追補（`UNIT-010`〜`UNIT-016`）および第 2 追補（`UNIT-017`〜`UNIT-022`）を加えた全 22 ユニットで構成します。」を追記する。表12 L910 に「Phase 4 `UNIT-021` で同ファイルへ 4 条件を追記確定する」旨を明記する。 | `SW205` 2.1 節へ v7.3.6 追補・第 2 追補を含む全 22 ユニット構成を追記し、表12 へ Phase 4 `UNIT-021` で `phase5_evaluation_guide.md` へ 4 条件を追記確定・`eval_cases.json` 同期する旨を明記済。<br>[第 2 周再確認] `SW205` L37・表12 の反映を確認し合格。 | Closed |

### 5.2 追補合格項目の根拠引用（反証確認済み）

| 観点 | 判定 | 根拠引用・実測値 |
| :--- | :---: | :--- |
| 1 ユニット 1 責務・非循環（DAG）・後方互換契約 | 合格 | `UNIT-017`〜`UNIT-022` は循環依存なし（DAG）。`setup_adapter.py` 既存 4 項目互換、`dada_impact.py` `SHARED_GOV_PATTERNS` への `TM101` 追加、`dada_verify.py` `emit_evidence_bundle` 既存 `--test-cmd` / `tests/test_*.py` 優先互換を確認。 |
| `ADR-007`〜`ADR-009`（捨てた選択肢・理由） | 合格 | 全 3 ADR に背景・決定・理由・捨てた選択肢と不採用理由を明記。 |
| コアスキル基準バイト数・憲法サイズ実測一致 | 合格 | `dada-process/SKILL.md` 実測 `12,813 B`、`context-reset/SKILL.md` 実測 `5,543 B`、合計 **`18,356 B`**、`AGENTS.md` 実測 **`10,221 B`** が `SW105` / `SWP6` / `SW205` 表12 と 1 バイト誤差なく一致。 |
| 表14（`REQ`↔`UNIT`）・表15（ポカヨケ）・禁則 | 合格 | 表14 全 21 件（`REQ-001`〜`REQ-021`）、表15 全 8 基準、表22 全 7 行に空欄なし。個人ホーム絶対パス・特定モデル世代名・API キー生値 0 件。 |
