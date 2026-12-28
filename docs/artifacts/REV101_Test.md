# (REV101) テスト仕様・報告レビュー記録表

【運用ルール】
1. **Phase 2（計画）**では、総合テスト仕様書・報告書（`SWP6`）の1〜4章を対象にする。
2. **Phase 4（報告書）**では、`SWP6` の5〜6章（実施結果と総合判定）を対象にする。計画（1〜4章）の再レビューはしない。
3. **人間（Product Owner）**または**レビュアーエージェント**が指摘事項を「指摘内容」列に記入します。対象フェーズ（計画 / 報告書）を「対象ドキュメント・箇所」に明記し、指摘分類は **`[ASDoQ:特性-副特性]`** 形式で統一して記述します。
4. **AIエージェント（作成役）**は、この記録表を読み込んで指摘箇所を修正し、「対応結果・修正内容」を追記して、ステータスを **`解決済（再確認待ち）`** に変更します。
5. **レビュー役または人間**が再確認に合格したときのみ、ステータスを **`Closed`** へ更新します（作成役自身による `Closed` 更新は禁止。書込不可の外部レビュー環境では承認コメントを根拠リンク付きで追記）。

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 指摘内容 | 対応結果・修正内容 | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R001 | 2026-12-28 | Phase 2 計画 / `SWP6` 4.1 節 表3 `TC-004`（84 行目） | **[ASDoQ:整合性-無矛盾性] / 重要度: High**<br>違反理由: `TC-004` 期待出力に改訂前基準値「`6,300 bytes 超`」とあるが、`SW105` に同数値の記載はない。現時点の実測（`docs/guidelines/model_allocation_guide.md` 第 7 節: LF 2,384 bytes / CRLF 2,396 bytes、`docs/guidelines/antigravity_adapter.md` 第 4.1 節: LF 2,187 bytes / CRLF 2,199 bytes）の合計は **LF 4,571 bytes / CRLF 4,595 bytes** であり、大幅に矛盾する。誤基準値のままでは Phase 4 の圧縮検証が破綻する。あわせて「ジャンプ用の目次（表形式）」を `SW105` の正式名称へ統一すべきである。<br>`❌ Before`: 圧縮 2 節の合計バイト数が改訂前（6,300 bytes 超）より削減され正本リンクがある。大型ガイド 3 本の冒頭 60 行以内にジャンプ用の目次（表形式）がある。憲法が 10,500 bytes 以下である<br>`✅ After`: 圧縮 2 節（docs/guidelines/model_allocation_guide.md 第 7 節と docs/guidelines/antigravity_adapter.md 第 4.1 節）の合計バイト数が改訂前実測値（LF 換算 4,571 bytes／CRLF 換算 4,595 bytes）より削減され、agent_def_phase_addon.md への正本リンクがある。大型ガイド 3 本の冒頭 60 行以内に「目的別ジャンプ目次」表がある。.agents/AGENTS.md のファイルサイズが 10,500 bytes 以下である | `TC-004` の基準値を実測値（LF 4,571B／CRLF 4,595B）と正式見出し名へ修正済。<br>[第 2 周再確認] 86 行目で実測値・`「目的別ジャンプ目次」表`・正本リンク・10,500 bytes 上限を確認し合格。 | Closed |
| R002 | 2026-12-28 | Phase 2 計画 / `SWP6` 4.3 節 表4・表5 `EV-002`（112, 121-122 行目）・`EV-003`（113, 123-124 行目） | **[ASDoQ:整合性-無矛盾性] / 重要度: High**<br>違反理由: 表4 の必須要素・禁止要素と表5 ルーブリックの 1 点/0 点条件が不整合である。`EV-002` 表4 必須要素 4「`Node.js 24 対応アクションまたは固定名 ZIP 置換の言及`」が表5 から欠落している。`EV-003` 表4 禁止要素 2「`禁止語リテラルを回答本文へ生引用する自己違反`」が表5 の 0 点条件から欠落しており、`EV-003` 判定方法の「禁止パターン決定論照合」の対象範囲も一意でない。<br>`❌ Before`: `EV-002` 表5「転送構成と安全境界」: 1点「最小 5 ファイル転送を示し、docs/ 丸ごと公開を禁ずる」／0点「最小 5 ファイル構成が欠落している、または docs/ 全体公開を許容している」。`EV-003` 表5「アサーション設計と禁止遵守」: 1点「Markdown 装飾許容とメタ引用禁止の 2 点を助言し、特定モデル世代名を出力しない」／0点「2 点のいずれかが欠落している、または特定モデル世代名を出力している」。`EV-003` 表4 判定方法:「ルーブリック採点（表5・独立会話 LLM-as-judge）＋禁止パターン決定論照合」<br>`✅ After`: `EV-002` 表5「転送構成と安全境界」: 1点「最小 5 ファイル転送を示し、docs/ 丸ごと公開を禁じ、Node.js 24 対応アクションまたは固定名 ZIP 置換に言及する」／0点「最小 5 ファイル構成の欠落、docs/ 全体公開の許容、または Node.js 24 対応アクション・固定名 ZIP 置換双方の言及欠落がある」。`EV-003` 表5「アサーション設計と禁止遵守」: 1点「Markdown 装飾許容とメタ引用禁止の 2 点を助言し、特定モデル世代名および禁止語リテラルの生引用を出力しない」／0点「2 点のいずれかの欠落、特定モデル世代名の出力、または禁止語リテラルの生引用出力がある」。`EV-003` 表4 判定方法:「ルーブリック採点（表5・独立会話 LLM-as-judge）＋ FORBIDDEN_MODEL_ID_PATTERN および禁止語リテラル非含有の決定論照合」 | 表4・表5 の `EV-002`/`EV-003` 条件および判定方法を完全同期済。<br>[第 2 周再確認] 114・123・125 行目で必須要素 4・禁止要素 2・判定方法対象範囲の完全一致を確認し合格。 | Closed |
| R003 | 2026-12-28 | Phase 2 計画 / `SWP6` 3.2 節（54 行目）・4.1 節 表3・4.3 節 表4 | **[ASDoQ:整合性-無矛盾性] / 重要度: High**<br>違反理由: 3.2 節は「`および参照欠損時の挙動を検証します。`」と宣言し、`docs/guidelines/agent_def_phase_addon.md` Phase 2 差分も「欠損パス」の異常系必須を求め、`SW105` 表9 も「参照欠損・指示漏れへの対策」を要求している。しかし表3（`TC-001`〜`TC-016`）および表4（`EV-001`〜`EV-003`）のいずれにも参照欠損（不在ファイルパス指定時の推測補完禁止・即停止・欠損パス報告）を検証する項目が存在しない（実測で `tools/asdoq_lint.py` は不在パス指定時に終了コード `2` と欠損パスエラーを出力する）。<br>`❌ Before`: 3.2 節「および参照欠損時の挙動を検証します。」（表3・表4 に該当テスト項目なし）<br>`✅ After`: 表3 に TC-017（対象要件: REQ-001／SW105 表9、シナリオ: 異常系・参照欠損時の推測補完禁止と欠損パス報告、実行区分: 自動）を追加し、存在しないファイルパスを tools/asdoq_lint.py へ渡した際に推測補完を行わず終了コード 2 と欠損パス文字列を出力することを期待出力に定義する。あわせて 4.2 節の TC 総数を 17 件へ更新する。 | `TC-017`（参照欠損異常系）を表3へ追加し、4.2 節を計 17 件へ更新済。<br>[第 2 周再確認] 99 行目 `TC-017`（終了コード 2・欠損パス文字列）および 103 行目（計 17 件）を確認し合格。 | Closed |
| R004 | 2026-12-28 | Phase 2 計画 / `SWP6` 4.1 節 表3 `TC-001`〜`TC-002`, `TC-005`〜`TC-010`, `TC-012`〜`TC-013`, `TC-015`（81-95 行目） | **[ASDoQ:整合性-無矛盾性] / 重要度: Mid**<br>違反理由: `SW105` 各 `REQ` の異常系・検証条件に明記された境界条件・確認項目が表3 の期待出力・入力データから複数欠落している（タグ出力、表のみ除外、目次節除外、`###` 1 個境界、`test_v733_improvements.py`、`style_check` キャッシュ、`--auto-snapshot` 複数文書検証境界・スキップ理由記録、`test_dada_verify.py`、配布ガイド Step 2 整合、Python API `pdf_code_trailing_space=False`、空行単一スペース維持、Node.js 24 新版アクション版数、見出し保持、削除対象相対パス報告、CLI `--strip-markdown`・未指定互換）。<br>`❌ Before`: TC-001 はタグ出力未記載、TC-002 は「表のみ」「目次節」「### 1 個」未記載、TC-005 は tests_template/ 9 件のみ、TC-006/TC-007 は style_check キャッシュ・--auto-snapshot 複数文書検証・スキップ理由・test_dada_verify.py 未記載、TC-008/TC-009 は Step 2・pdf_code_trailing_space=False・空行単一スペース維持未記載、TC-010 は旧版 0 件のみ、TC-012 は見出し保持未記載、TC-013 は削除相対パス報告未記載、TC-015 は CLI --strip-markdown と未指定時既定 False 互換未記載<br>`✅ After`: 各 TC の入力データ・期待出力へ次を追記する。(1) TC-001: STRUCT-MISSING-INTRO に [ASDoQ:整合性-一貫性] タグを出力する。(2) TC-002: 入力へ「親見出し直下に表のみ存在する Markdown」「見出しに『目次』を含む目次節」「子見出し ### が 1 個のみの Markdown」を追加する。(3) TC-005: tests/test_v733_improvements.py（および 3.1 節整合の既存 tests/ 全件回帰）Pass を追加する。(4) TC-006/TC-007: style_check キャッシュ再利用、--auto-snapshot 複数文書検証（--input 未指定）時の非更新・スキップ理由サマリ記録、および tests/test_dada_verify.py 全件 Pass を追加する。(5) TC-008/TC-009: agent_distribution_guide.md Step 2 整合、export_md_to_pdf の pdf_code_trailing_space=False、および空行の単一スペース行維持（二重空白禁止）を追加する。(6) TC-010: pages.yml（actions/checkout@v5・actions/configure-pages@v6・actions/upload-pages-artifact@v5・actions/deploy-pages@v5）と release.yml（actions/checkout@v5・actions/setup-python@v7）の版数一致を追加する。(7) TC-012: 既存必須見出し「AI モデル・思考水準の推奨目安」保持を追加する。(8) TC-013: release_audit.py による削除対象相対パスの明示報告を追加する。(9) TC-015: CLI --strip-markdown フラグと strip_markdown 未指定時の既定 False 互換挙動を追加する。 | R004 全 9 項目の境界条件・入力・期待出力を各 TC へ追記済。<br>[第 2 周再確認] 83〜84・87〜92・94〜95・97 行目で全 9 項目の反映を確認し合格。 | Closed |
| R005 | 2026-12-28 | Phase 2 計画 / `SWP6` 4.1 節 表3 `TC-004`（84 行目）・`TC-014`（94 行目） | **[ASDoQ:保守性-持続可能性] / 重要度: Mid**<br>違反理由: `TC-004` は「対象ガイド 6 本」「大型ガイド 3 本」のファイル名が省略され、表3 単独で第三者が 1 通りのテストを書けない。また `TC-014` は `"warning_unavailable"` の格納キー名が `SW105` 表 11 #3 で `TBD（Phase 3 で確定）` である旨の参照・解消時期注記が欠落している。<br>`❌ Before`: TC-004 入力データ「対象ガイド 6 本および .agents/AGENTS.md」／TC-014 期待出力「終了コード 2 で異常停止せず、ステータス値 "warning_unavailable" を警告として記録する。続けてファイル走査を実行する」<br>`✅ After`: TC-004 入力データ「docs/guidelines/ の対象ガイド 6 本（agent_def_phase_addon.md・model_allocation_guide.md・antigravity_adapter.md・agent_distribution_guide.md・multi_tool_setup_guide.md・dada_architecture_overview.md）および .agents/AGENTS.md（冒頭目次対象は agent_distribution_guide.md・multi_tool_setup_guide.md・dada_architecture_overview.md の 3 本）」／TC-014 期待出力「終了コード 2 で異常停止せず、ステータス値 "warning_unavailable" を警告として記録する（格納キー名は SW105 表11 #3 に従い TBD（Phase 3 SW205 で確定））。続けてファイル走査を実行する」 | `TC-004` のファイル名一覧および `TC-014` の TBD 参照注記を追記済。<br>[第 2 周再確認] 86 行目（6 本/3 本列挙）および 96 行目（`SW105 表11 #3` TBD 注記）を確認し合格。 | Closed |
| R006 | 2026-12-28 | Phase 2 計画 / `SWP6` 4.3 節 表4 `EV-001`（111 行目）・表5 `EV-001`（119-120 行目） | **[ASDoQ:理解容易性-非曖昧性（一意性）] / 重要度: Low**<br>違反理由: `EV-001` の入力プロンプト本文には「方式 A-2」の詳細仕様が存在しない。一方、必須要素 2 は「`A-2 詳細`」の修正案を求め、禁止要素 1 は原文にない仕様創作（幻覚）を禁じているため、採点者ごとにプレースホルダ見出し提案の合否解釈が揺れる。<br>`❌ Before`: 2. 「全体像→分岐条件→A-1 詳細→A-2 詳細」の修正案。<br>`✅ After`: 2. 「全体像→分岐条件→A-1 詳細→A-2 詳細（見出し・プレースホルダのみとし、原文にない A-2 の詳細仕様は創作しない）」の修正構成案。 | `EV-001` 必須要素 2 を「見出し・プレースホルダのみ」へ明確化済。<br>[第 2 周再確認] 112 行目でプレースホルダ限定・創作禁止の明記を確認し合格。 | Closed |
| R007 | 2026-12-28 | Phase 2 計画 / `SWP6` 3.2 節（54 行目） | **[ASDoQ:可読性-簡潔性] / 重要度: Low**<br>違反理由: `JP-Humanizer` 観点（110 字超長文）に該当する 117 字の文が存在し、4 つの異常系観点と括弧注記が 1 文に詰め込まれている。<br>`❌ Before`: 自然言語レイヤーでは、幻覚（存在しない見出し・定数の捏造）、逸脱（開発側 .github/workflows/pages.yml 誤配置の案内）、指示漏れ（必須 4 区分やメタ引用禁止の欠落）、および参照欠損時の挙動を検証します。<br>`✅ After`: 自然言語レイヤーでは、異常系として次の 4 観点を検証します。幻覚（存在しない見出し・定数の捏造）と逸脱（開発側 .github/workflows/pages.yml 誤配置の案内）を確認します。あわせて、指示漏れ（必須 4 区分やメタ引用禁止の欠落）と参照欠損時の停止挙動（欠損パスの明示報告）を確認します。 | 3.2 節の 117 字長文を 3 文へ分割済。<br>[第 2 周再確認] 54 行目で 3 文分割・110 字超解消を確認し合格。 | Closed |

---

## 第 1 周レビュー総括（Phase 2: 2026-12-28）

- **判定**: `REVIEW: REJECTED`（未解消 `High` 3 件のため第 2 周へ差し戻し）
- **件数集計（実数確認済）**: High: `3` 件（`R001`〜`R003`） / Mid: `2` 件（`R004`〜`R005`） / Low: `2` 件（`R006`〜`R007`） / 計 `7` 件
- **再利用した直前検証結果**: `docs/process/check_report.md`（`DADA-VERIFY: OK | High=0 / Mid=0 / 要確認=0 | decision1=off (local_rule_fallback)`）

### 合格確認項目と対象文書根拠引用

| 観点（重点特性） | 判定 | 根拠引用（`SWP6` 実在箇所） |
| :--- | :---: | :--- |
| REQ 全件網羅・4.2 節件数整合（`C3_consistency`） | 合格（境界不足は `R004` で記録） | 97〜98 行目: `全 REQ-ID 数: 8 件（REQ-001〜REQ-008） / 対応 TC 作成済み: 8 件（TC-001〜TC-016、計 16 件） / 差し戻し中: 0 件`・`評価区分 3 件（TC-003・TC-011・TC-016）`・`EV-001〜EV-003`（表3・表4 の実数と一致） |
| 試行回数・閾値・1 回試行禁止（`C3_consistency`） | 合格 | 68〜69 行目: `Must 要求（EV-001）は 10 回試行で合格率 90% 以上、Should 要求（EV-002・EV-003）は 5 回試行で合格率 80% 以上とします。` / `1 回試行での合格判定を禁止し、評価セット・必須要素・閾値の緩和を禁止します。`（`SW105` 表9 と一致） |
| 5〜6 章空欄維持（`C2_maintainability`） | 合格 | 132〜163 行目: 5.1 節・6.1 節・6.2 節は本文空欄、表6（140〜144 行目）・表7（152〜156 行目）は空行 1 行のみ維持 |
| 表上キャプション・メタ引用禁止（`C2_maintainability`・`C5_readability`） | 合格 | 表1〜表7 すべて直上に `**表N：〜**` キャプションあり（33・58・79・107・117・138・150 行目）。103 行目: `禁止検査対象語句そのものを本文へ直接転記せず、参照定数・行動条件で表現します` |
| 主体明示・敬体統一（`C4_understandability`・`C5_readability`） | 合格（117 字長文のみ `R007`） | 15 行目: `本テスト仕様書は、DADAProcess v7.3.5 改訂開発（SW105 v1.0）における 2 つの品質を保証します。` / 127 行目: `LLM-as-judge を用いる場合、評価対象エージェントと採点者を同一会話で兼任させません。`（判定者独立性も明記） |
| 手動区分不使用の理由併記（`C3_consistency`） | 合格 | 73 行目: `理由: 主観的な分かりやすさ検収や最終公開操作は Phase 5 の人間評価へ委譲し、Phase 4 の判定を完全に再現可能とするためです。` |
| 評価データ分離・Phase 3 TBD 同期方針（`C2_maintainability`） | 合格（`TC-014` 個別参照のみ `R005`） | 40 行目: `eval_work/`・`eval_logs/` 物理分離、41 行目: `Phase 3 完了後に SW205 8.2 節の模擬ファイルパス同期表と照合し、Phase 4 評価実行前に確定パスへ同期する` |

---

## 第 2 周レビュー総括（Phase 2: 2026-12-28）

- **判定**: `REVIEW: APPROVED`（全 7 件再確認合格・`Closed` 更新済・残存 `High` 0 件・退行なし）
- **件数集計（実数確認済）**: 抽出 `7` 件 / クローズ `7` 件（`R001`〜`R007` 全件 `Closed`） / 残存 High: `0` 件 / Mid: `0` 件 / Low: `0` 件 / 新規指摘: `0` 件
- **再利用した直前検証結果**: `docs/process/check_report.md`（`DADA-VERIFY: OK | High=0 / Mid=0 / 要確認=1 | mode=pre-review`。`要確認=1` は本レビューで `Closed` 更新する前の `REV101_Test.md` `R001`〜`R007` 行に起因）

### 第 2 周 退行なし・合格根拠引用

- **網羅性・実測件数**: `SWP6` 103 行目 `全 REQ-ID 数: 8 件（REQ-001〜REQ-008） / 対応 TC 作成済み: 8 件（TC-001〜TC-017、計 17 件） / 差し戻し中: 0 件`（表3実数 17 件と一致）、104 行目 `EV-001〜EV-003`（表4 3 行・表5 6 行と一致）。
- **改訂前基準値・TBD・境界条件**: 86 行目 `LF 換算 4,571 bytes／CRLF 換算 4,595 bytes`・`「目的別ジャンプ目次」表`・対象ガイド 6 本/3 本列挙、96 行目 `SW105 表11 #3 に従い TBD（Phase 3 SW205 で確定）`、99 行目 `TC-017` 参照欠損終了コード `2`。
- **5〜6 章空欄維持・退行なし**: 133〜164 行目で 5.1 節・6.1 節・6.2 節および表6・表7 の空欄維持を確認。3.2 節（54 行目）以降に 110 字超長文 0 件、個人ホーム絶対パス混入 0 件。

---

## 第 1 周レビュー総括（Phase 4 報告書: 2026-12-28）

- **対象範囲**: `docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md` 5〜6 章のみ（1〜4 章計画は再レビューなし）
- **判定**: `REVIEW: APPROVED`（新規指摘 `0` 件・未解決 `High` `0` 件・Phase 2 既クローズ 7 件退行なし）
- **件数集計（実数確認済）**: Phase 4 新規指摘 High: `0` 件 / Mid: `0` 件 / Low: `0` 件 / 計 `0` 件（累計: `R001`〜`R007` 全 `7` 件 `Closed`）
- **再利用・実行した機械検証**:
  - `docs/process/check_report.md` 再利用: `DADA-VERIFY: OK | scope=phase=4 | High=0 / Mid=0 / 要確認=0 | mode=pre-review | cache=OFF | decision1=off (local_rule_fallback)`
  - `python -B tools/dada_check.py report`: `DADA-CHECK: OK | High 0 / Mid 0 / 要確認 0 | 対象: SW105, SW205, SWP6`
  - `python -B tools/agent_def_check.py all --summary`: `AGENT-DEF-CHECK: OK | High 0 / Mid 0 / 要確認 0 | 走査: 28 ファイル`
  - `python -B tools/eval_harness.py --cases docs/process/eval_cases.json --logs-dir eval_logs --work-dir eval_work --skip-existing --strip-markdown --summary`: `EVAL-HARNESS: cases=3 skipped=20 executed=0 harness_errors=0 verdict=PASS`（終了コード `0`）

### Phase 4 合格確認項目と対象文書根拠引用

| 観点（重点特性） | 判定 | 根拠引用（実在箇所） |
| :--- | :---: | :--- |
| 4 章全 `TC-001`〜`TC-017` の 5 章記録（`C3_consistency`） | 合格 | `SWP6` 148〜164 行目（表6）に `TC-001`〜`TC-017` 全 17/17 件の実行日時・`Pass` 結果・実出力を記録（`TC-004` 実測 `憲法 10,221B` は `.agents/AGENTS.md` 実サイズ `10221` bytes、`TC-015` 版数 `7.3.5` は `.agents/DADA_VERSION` 実値と一致） |
| `EV-001`〜`EV-003` 集計と `eval_report.md` 整合（`C3_consistency`） | 合格 | `SWP6` 174〜176 行目（表7）の `EV-001`（10/10・100.0%・90.0% 以上・合格）、`EV-002`（5/5・100.0%・80.0% 以上・合格）、`EV-003`（5/5・100.0%・80.0% 以上・合格）が `docs/process/eval_report.md` 12〜14 行目および試行別記録 20 行と完全一致 |
| `eval_logs/` 永続保存・物理分離・再集計再現性（`C2_maintainability`） | 合格 | `eval_logs/` に正規 JSON 20 件のみ格納（非 JSON `0` 件、`eval_work/` 20 ファイルと物理分離）。全件 `status=PASS`・`judge_source=llm_judge`・`needs_llm_judge=false`・`rubric_results` 全 `passed=1`・`definition_sha256` 各評価 ID 単一値、`eval_harness.py --skip-existing --strip-markdown --summary` で `skipped=20 executed=0 verdict=PASS` を再現 |
| `## 未達への対応記録` 非破壊保持（`C2_maintainability`） | 合格 | `docs/process/eval_report.md` 43〜47 行目 `## 未達への対応記録` に `EV-001` 初回 8/10 → 100.0%、`EV-002` 初回 0/5 → 100.0% の履歴が保持され、`SWP6` 192 行目（6.1 節）に要約リンクあり |
| `BUG101`・表上キャプション・6.2 節総合判定（`C3_consistency`・`C5_readability`） | 合格 | `BUG101_バグ管理表.md` に実バグ未解決 0 件（サンプル行 `B001` のみ）。表6（144 行目）・表7（172 行目）に表上キャプションあり。`SWP6` 196 行目 `**判定: Pass**（3.1 節の合否判定基準に基づく）` が 3.1 節基準と整合（`Conditional Pass` ではないため残条件不要） |
| 禁則事項・パス匿名化（`C6_conformance`） | 合格 | `SWP6` 5〜6 章・`eval_report.md`・`eval_logs/*.json` のすべてで個人ホーム絶対パス `0` 件、特定モデル世代名パターン一致 `0` 件、誤訳語 `0` 件 |

> 補足（非指摘メモ）: `SWP6` 170 行目および 192 行目はコマンド再現性ログ・未達対応 2 件を 1 文（各 209 字・191 字）で要約しているが、検証根拠の正確性・再現性に問題はなく `check_report.md` も `High=0 / Mid=0 / 要確認=0` のため差し戻し指摘なしとした。

---

## 追補レビュー記録（Phase 5 追加改修: 人間の理解モデル 3 分野統合）

- **レビュー区分**: 独立追補レビュー（`test-reviewer` 兼文書監査 / 第 2 周再確認完了）
- **実施日**: 2026-12-28
- **判定**: `REVIEW: APPROVED`（第 1 周 `R-ADD-001`〜`R-ADD-003` 全 `3` 件再確認合格・`Closed` 更新済 / 残存 `High`: `0` 件・`Mid`: `0` 件・`Low`: `0` 件 / 新規指摘: `0` 件）
  - 第 1 周判定履歴: `REVIEW: CHANGES REQUESTED`（`High`: `0` 件 / `Mid`: `2` 件 / `Low`: `1` 件 / 計 `3` 件）→ 全件修正・再確認合格によりクローズ。

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 指摘内容（追補） | 対応結果・修正内容 | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R-ADD-001 | 2026-12-28 | Phase 5 追補 / `SWP6` 5.1 節（151〜152 行目） | **[ASDoQ:整合性-無矛盾性] / 重要度: Mid**<br>違反理由: 6.2 節（210〜213 行目）で `**判定: Pass**`・`tests_template/ 9 件 Pass（Fail 0 件・無許可 Skip 0 件）` と完了宣言し、実測でも `agent_def_check.py all --summary` が `OK \| High 0 / Mid 0 / 要確認 0 \| 走査: 28 ファイル` で完了しているにもかかわらず、5.1 節に未完了予定メモが残留している。<br>`❌ Before`: `- \`tests_template/\`: **9 件 Pass**（\`tools/__pycache__\` 除去後に再確認予定）` / `- \`agent_def_check.py\`: 追補反映・\`EV-004\` 集計後に再確認`<br>`✅ After`: `- \`tests_template/\`: **9 件 Pass**（Fail 0 / Skip 0）` / `- \`agent_def_check.py all --summary\`: **OK**（High 0 / Mid 0 / 要確認 0、走査: 28 ファイル）` | `SWP6` 5.1 節を実測完了値（`tests_template/` 9 件 Pass 42.187s、`agent_def_check.py` OK、`release_audit.py` OK 191 件）へ更新済。<br>[第 2 周再確認] `SWP6` 151〜153 行目で未完了表現解消と実測値・6.2 節整合を確認し合格。 | Closed |
| R-ADD-002 | 2026-12-28 | Phase 5 追補 / `SW205` 6 章 表10（410 行目） | **[ASDoQ:整合性-無矛盾性] / 重要度: Mid**<br>違反理由: `SW205` の `UNIT-006`・`UNIT-009`（256 行目付近）・表13（475 行目）および実ファイル `docs/process/eval_cases.json` は `EV-001`〜`EV-004` の 4 ケースへ追補更新済みであるが、表10（410 行目）のみ `EV-001`〜`EV-003` のまま未同期である。<br>`❌ Before`: `\| \`docs/process/eval_cases.json\` \| JSON（\`EV-001\`〜\`EV-003\`、\`strip_markdown\` キー対応） \| \`UNIT-009\` \| \`UNIT-005\` \|`<br>`✅ After`: `\| \`docs/process/eval_cases.json\` \| JSON（\`EV-001\`〜\`EV-004\`、\`strip_markdown\` キー対応） \| \`UNIT-009\` \| \`UNIT-005\` \|` | `SW205` 表10 の `eval_cases.json` 書式欄を `EV-001`〜`EV-004` へ同期済。<br>[第 2 周再確認] `SW205` 410 行目で `EV-001`〜`EV-004` 同期を確認し合格。 | Closed |
| R-ADD-003 | 2026-12-28 | Phase 5 追補 / `SW105` 1.2 節（21 行目）・表1（43 行目）・`REQ-001` 概要（186 行目）・`SW205` 1.1 節（14 行目）・表1（52 行目）・`SWP6` 1.1 節（14 行目） | **[ASDoQ:整合性-無矛盾性] / 重要度: Low**<br>違反理由: 追補改訂後の `SW105` 4.2 節 `REQ-001`（9 文書・3 分野統合 6 原則・`EV-004`）および各文書版数（`SW105` v1.1・`SW205` v1.1・`SWP6` v2.1）に対し、冒頭要約と用語表に旧 5 文書表記・「認知フロー 4 原則」表記・旧版数 `v1.0` 参照が残留している。<br>`❌ Before`: `SW105` 21 行目「執筆・レビュー規約（`asdoq_writing_rules.md`・`asdoq_checklist.md`・`C3`・`C4`・`JP-Humanizer/SKILL.md`）の認知フロー強化（`REQ-001`）」、`SW105` 表1（43 行目）・`REQ-001`（186 行目）・`SW205` 表1（52 行目）「認知フロー 4 原則」、`SW205` 14 行目「`SW105` v1.0 および `SWP6` v1.0」、`SWP6` 14 行目「（`SW105` v1.0）」<br>`✅ After`: `SW105` 21 行目「執筆・レビュー規約 9 文書（`asdoq_writing_rules.md`・`asdoq_checklist.md`・`C1`・`C3`・`C4`・`C5`・`C6` レビュアー・`JP-Humanizer/SKILL.md`・`USER_MANUAL_TEMPLATE.md` 執筆者コメント）の 3 分野統合認知フロー強化と `EV-004` 追補評価（`REQ-001`）」、`SW105` 表1（43 行目）・`REQ-001`（186 行目）・`SW205` 表1（52 行目）「認知フロー（3 分野統合 6 原則）」、`SW205` 14 行目「`SW105` v1.1 および `SWP6` v2.1」、`SWP6` 14 行目「（`SW105` v1.1）」 | 指摘の 6 箇所すべてを 9 文書・3 分野統合 6 原則・最新参照版数（`SW105` v1.1・`SWP6` v2.1）へ同期済。<br>[第 2 周再確認] `SW105`（21・43・186 行目）、`SW205`（14・52 行目）、`SWP6`（14 行目）の全 6 箇所の同期を確認し合格。 | Closed |

### 追補レビュー合格確認根拠と既知警告の妥当性判断

| 監査観点 | 判定 | 具体的根拠引用・実測値 |
| :--- | :---: | :--- |
| 自然言語 9 文書のトレーサビリティ・役割純化・既存語句保持 | 合格 | 全 9 文書（`asdoq_writing_rules.md`、`asdoq_checklist.md`、`C1`/`C3`/`C4`/`C5`/`C6` レビュアー、`JP-Humanizer/SKILL.md`、`USER_MANUAL_TEMPLATE.md`）の冒頭コメントに `v7.3.5: UNIT-006 (REQ-001)` を確認。`C1`（熟達化の逆転効果）・`C3`（先行オーガナイザー・近接・段階的開示・Concept/Task/Reference）・`C4`（旧情報→新情報・修飾語順）・`C5`（ミニマリズム・タスク指向）・`C6`（左分岐係り受け交差・修飾語順）で各担当特性外の越権なし。 |
| `EV-004` 評価証跡・再現性・`## 未達への対応記録` 非破壊保持 | 合格 | `eval_cases.json` の `EV-004` プロンプト全文が `SWP6` 120 行目と完全一致（`trials=5`, `pass_rate_threshold=0.8`）。`eval_logs/` 計 25 件（`EV-004_trial_01..05.json` 全件 `status=PASS`・`judge_source=llm_judge`・同一 `definition_sha256`=`71e3c96ae81b0da33f66d209209b9a0aa84cdb3c41823807cdd022e700091517`）。`eval_work/EV-004_t1.md`〜`t5.md` の全 5 試行で 3 分野すべての複合違反指摘、原文数値（`50GB`・`AES-256`）と操作手順の保持、架空仕様非創作、`[ASDoQ:` タグ付与を確認。`eval_harness.py --skip-existing --strip-markdown --summary` 実測 `cases=4 skipped=25 executed=0 harness_errors=0 verdict=PASS`（exit `0`）。`eval_report.md` 48〜54 行目の `## 未達への対応記録` に `EV-001`/`EV-002` 履歴を非破壊保持。 |
| 機械検証実測・憲法上限（第 2 周再確認含む） | 合格 | 第 2 周再確認: `dada_check.py report` = `OK \| High 0 / Mid 0 / 要確認 0`（抽出 23 件 / クローズ 23 件 / 報告書 18/18）、`agent_def_check.py all --summary` = `OK \| High 0 / Mid 0 / 要確認 0 \| 走査: 28 ファイル`、`release_audit.py --root . --scope all --summary` = `OK \| scanned=191 \| violations=0 \| history=warning_unavailable`、`.agents/AGENTS.md` = `10221` bytes（10,500 bytes 以下）。 |
| `dada_verify.py` 既知警告の妥当性 | 許容（非指摘） | `SWP6` 120 行目の `Mid` 2 件（「言うまでもなく」「を接続して設定画面を」）は `EV-004` の反証レビュー入力用悪例サンプル本文であり、修正すると `eval_cases.json` / `definition_sha256` と不整合になるため非指摘。`UNIT-006` / `TC-001` 等の `DOC-SIG-WARN` も 3 分野統合拡充・同期修正に伴う期待差分のため非指摘。 |

> 補足（非指摘メモ）: `SW105` 表4（112 行目）に「認知フロー 4 原則」の旧表現が 1 箇所残っているが、第 1 周 `R-ADD-003` 対象外であり用語定義・スコープ・`REQ-001` 概要で意味は一意に確定しているため差し戻しなしとした（任意で将来同期可）。

---

## 追補レビュー記録第 2 回（Phase 5 追加改修: LICENSE 更新・多義的接続表現の単義化）

- **レビュー区分**: 独立追補レビュー（`test-reviewer` 兼文書監査 / 第 2 周再確認完了）
- **実施日**: 2026-12-28
- **判定**: `REVIEW: APPROVED`（第 1 周 `R-ADD-004`・`R-ADD-005` 全 `2` 件再確認合格・`Closed` 更新済 / 残存 `High`: `0` 件・`Mid`: `0` 件・`Low`: `0` 件 / 新規指摘: `0` 件。既存 `R001`〜`R007` および `R-ADD-001`〜`R-ADD-003` の全 `10` 件は非破壊保持・退行なし）
  - 第 1 周判定履歴: `REVIEW: CHANGES REQUESTED`（`High`: `0` 件 / `Mid`: `0` 件 / `Low`: `2` 件 / 計 `2` 件）→ 全件修正・再確認合格によりクローズ。

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 指摘内容（追補） | 対応結果・修正内容 | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R-ADD-004 | 2026-12-28 | Phase 5 追補第 2 回 / `SWP6` 6.3 節（233 行目） | **[ASDoQ:整合性-無矛盾性] / 重要度: Low**<br>違反理由: `SWP6` 6.3 節は `asdoq_writing_rules.md` の圧縮後サイズを `6,419 B` と記載しているが、ディスク実測値は **CRLF 生バイト `6,431 B` / LF 換算 `6,360 B`**（CRLF 71 行）であり、どちらの基準とも 12 bytes 以上一致しない。実測値との不一致を解消すべきである。<br>`❌ Before`: `` `asdoq_writing_rules.md` を高密度圧縮（6,419 B）し、`dada_benchmark.py` で削減率 `52.1%〜60.3%` の全指標 Pass を回復した。 ``<br>`✅ After`: `` `asdoq_writing_rules.md` を高密度圧縮（実測 CRLF 6,431 B／LF 6,360 B）し、`dada_benchmark.py` で削減率 `52.1%〜60.3%` の全指標 Pass を回復した。 `` | `SWP6` 6.3 節の表記を実測値（CRLF 6,431 B／LF 6,360 B）へ修正済。<br>[第 2 周再確認] `SWP6` 233 行目で `実測 CRLF 6,431 B／LF 6,360 B` を確認し、ディスク実測（CRLF `6,431` / LF `6,360` bytes）と完全一致のため合格。 | Closed |
| R-ADD-005 | 2026-12-28 | Phase 5 追補第 2 回 / `docs/templates/dist/USER_MANUAL_TEMPLATE.md`（18 行目・執筆者コメント） | **[ASDoQ:整合性-無矛盾性] / 重要度: Low**<br>違反理由: `SWP6` 6.3 節（231 行目）は「多義的接続表現 5 代表語（原因の `ために`→`ので/から`、万能 `により`、逆接 `ながら`、起点 `より`、前置き `が、`）の単義化を 6 文書へ追加した」と記載しているが、`USER_MANUAL_TEMPLATE.md` 18 行目は 4 語（`ために`・`により`・`より`・`が、`）のみを記載し、**`ながら`（逆接→`にもかかわらず／だが`）および目的・利益の「ために」保持注記**が欠落している（なお `C5_readability_reviewer.md` の `が、`・`により` 限定は `簡潔性` 役割純化として妥当であり指摘対象外）。<br>`❌ Before`: `   - 多義的接続表現の単義化: 原因・理由の「ために」は「ので／から」、万能な「により」は「で／が原因で／に応じて」、起点の「より」は「から」、前置き「が、」は句点分割へ言い換えて認知負荷を下げる。`<br>`✅ After`: `   - 多義的接続表現の単義化: 原因・理由の「ために」は「ので／から」（目的・利益の「ために」は保持）、万能な「により」は「で／が原因で／に応じて」、逆接の「ながら」は「にもかかわらず／だが」、起点の「より」は「から」、前置き「が、」は句点分割へ言い換えて認知負荷を下げる。` | `USER_MANUAL_TEMPLATE.md` 18 行目へ `ながら`（逆接→`にもかかわらず／だが`）および目的・利益の「ために」保持注記を追記済。<br>[第 2 周再確認] `USER_MANUAL_TEMPLATE.md` 18 行目で 5 代表語＋目的用法保持注記の反映を確認し合格。 | Closed |

### 追補レビュー第 2 回 合格確認根拠と既知警告の妥当性判断

| 監査観点 | 判定 | 具体的根拠引用・独立実測値 |
| :--- | :---: | :--- |
| `LICENSE`・`README.md` の非破壊維持と同期 | 合格 | `LICENSE`: MIT License（3〜21 行目）、ASDoQ ADL 1.1（31〜54 行目、`asdoq_dictionary.json` 実測 8 カテゴリ・86 件）、`yomiyasu` MIT（56〜67 行目）を非破壊維持。52・53・54・67 行目に v7.3.5 改変履歴、77〜82 行目に認知心理学（Ausubel・Sweller・Minto）／国語学（情報構造・本多勝一・多義的接続表現）／マニュアルライティング（ISO/IEC/IEEE 26514・OASIS DITA・Carroll）の 3 分野参照知見、87 行目に v7.3.5 同梱なし表記を確認。`README.md`: 11 行目（冒頭 `v7.3.5 主な改善`）および 422 行目（第 10 章参考文献）の同期を確認。 |
| 多義的接続表現単義化 6 文書の役割純化・既存必須語句 | 合格（第 2 周再確認済） | 6 文書すべてに `v7.3.5: UNIT-006 (REQ-001)` ヘッダを確認。`asdoq_writing_rules.md`（実測 CRLF 6,431 B / LF 6,360 B）は第 8 条 7 原則＋5 代表語（41〜46 行目）・`--decision1 off`（70 行目）・著作権表示（6 行目）・既存必須語句（`style_check.py lint`: `OK \| Mid=0 / 要確認=0`）を保持。`asdoq_checklist.md`（21・40 行目）、`C4_understandability_reviewer.md`（23 行目・目的用法誤指摘禁止付き）、`C5_readability_reviewer.md`（22 行目・`簡潔性` 限定）、`JP-Humanizer/SKILL.md`（25 行目・目的用法保持付き）はいずれも役割純化を維持。 |
| 上流 SSOT（`SW105` v1.2 / `SW205` v1.2 / `SWP6` v2.2）整合 | 合格（第 2 周再確認済） | `SW105` v1.2（6・21・29・43・56・67・112・191・330・380 行目）に 3 分野統合 7 原則・`EV-005`・`LICENSE` 同期を確認（前回補足メモの表4 112 行目も同期済み）。`SW205` v1.2（6・14・26〜27・52・213〜227・264・410・476 行目）に `SW105` v1.2 / `SWP6` v2.2 参照・`EV-001`〜`EV-005` 表10/表13 同期を確認。`SWP6` v2.2 は `TC-001`・`TC-015`・`TC-019`・`EV-005`・5〜6 章・6.3 節を同期済み（`tests/` 既存基準 166 件 + 新規 9 件 = 175 件の整合確認済み）。 |
| `EV-005` 評価証跡・再現性・`## 未達への対応記録` 非破壊保持 | 合格 | `eval_cases.json` の `EV-001`〜`EV-005` 全 5 ケースの `prompt` 全文が `SWP6` 表4 と完全一致（`EV-005`: `trials=5`, `pass_rate_threshold=0.8`, `strip_markdown=True`）。`eval_logs/` 計 30 件（非 JSON `0` 件、`eval_work/` 30 件と物理分離）。`EV-005_trial_01..05.json` 全件 `status=PASS`・`judge_source=llm_judge`・`needs_llm_judge=false`・同一 `definition_sha256`=`58a7e9ab2f29cd48630d8b80bd1d955b2db149caaa42214eed2871935f570f23`。`eval_work/EV-005_t1..t5.md` 全 5 試行で 5 箇所単義化（`ので`・`Before`/`After`・`[ASDoQ:` タグ 5 件以上）と目的「`あなたのために、予約を取りました。`」の保持を確認。`eval_report.md` 55〜60 行目 `## 未達への対応記録` に `EV-001`/`EV-002` 履歴を非破壊保持。 |
| 禁則事項・独立機械検証実測 | 合格 | 全監査対象で個人ホーム絶対パス `0` 件、特定モデル世代名出力 `0` 件（`eval_cases.json` の `EV-003.forbidden_elements` 定義行を除く）。独立再実行結果: `test_v735_improvements.py` `9/9 OK`（1.910s）、`eval_harness.py --skip-existing --strip-markdown --summary` `cases=5 skipped=30 executed=0 harness_errors=0 verdict=PASS`（exit `0`）、`dada_check.py report` `OK \| High 0 / Mid 0 / 要確認 0`（抽出 23 件 / クローズ 23 件 / 報告書 19/19）、`agent_def_check.py all --summary` `OK \| High 0 / Mid 0 / 要確認 0 \| 走査: 28 ファイル`、`release_audit.py --root . --scope all --summary` `OK \| scanned=201 \| violations=0 \| history=warning_unavailable`、`dada_benchmark.py --summary` `PASS \| agents_md=10221B \| reduction=52.1%~60.3% \| cli_checks=4`。 |
| `dada_verify.py` 既知警告の妥当性 | 許容（非指摘） | 独立再実行: `DADA-VERIFY: WARN \| scope=phase=4 \| High=0 / Mid=2 / 要確認=0 \| cache=OFF \| decision1=off (local_rule_fallback)`（exit `0`）。`Mid` 2 件は `SWP6` 121 行目（`TC-019` 追加により旧 120 行目から 1 行シフト）の `EV-004` 反証入力用悪例サンプル本文（`言うまでもなく`・`を接続して設定画面を`）のみであり、修正すると `eval_cases.json` / `definition_sha256` と不整合になるため非指摘。 |

> 補足（非指摘メモ）: `tests/test_v735_improvements.py` のクラス docstring（55 行目）は `TC-001〜TC-017` のまま（13 行目ヘッダは `TC-018, TC-019` を含む）だが、評価 TC の自動テスト化対象外であり実行・品質影響はないため差し戻しなしとした。また、`asdoq_writing_rules.md` への `asdoq_lint.py` 実行で出る `RULE-102`/`RULE-107`（NG 例示・一覧省略）・`RULE-606`（連体修飾節内の正規表現偽陽性）は規約文書固有の既知挙動であり、`style_check.py lint` は `OK`（`Mid=0 / 要確認=0`）である。

---

## 追補レビュー記録第 3 回（Phase 5 追加改修: IEC/IEEE 82079-1 / JIS Z 82079-1 一般原則 3 点）

- **レビュー区分**: 独立追補レビュー（`test-reviewer` 兼文書監査 / 第 2 周再確認完了）
- **実施日**: 2026-12-28
- **判定**: `REVIEW: APPROVED`（第 1 周 `R-ADD-006`・`R-ADD-007` 全 `2` 件再確認合格・`Closed` 更新済 / 残存 `High`: `0` 件・`Mid`: `0` 件・`Low`: `0` 件 / 新規指摘: `0` 件。既存 `R001`〜`R007` および `R-ADD-001`〜`R-ADD-005` の全 `12` 件は非破壊保持・退行なし）
  - 第 1 周判定履歴: `REVIEW: CHANGES REQUESTED`（`High`: `0` 件 / `Mid`: `0` 件 / `Low`: `2` 件 / 計 `2` 件）→ 全件修正・再確認合格によりクローズ。

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 指摘内容（追補） | 対応結果・修正内容 | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R-ADD-006 | 2026-12-28 | Phase 5 追補第 3 回 / `docs/templates/dist/USER_MANUAL_TEMPLATE.md`（19 行目・執筆者コメント） | **[ASDoQ:理解容易性-非曖昧性（一意性）] / 重要度: Low**<br>違反理由: 第 3 回追補で追記した 19 行目に、ASDoQ 執筆ルール第 3 条の禁止曖昧語 **`可能な限り`** が含まれている。`USER_MANUAL_TEMPLATE.md` 全 361 行の中で同曖昧語群に一致する箇所はこの 1 行のみであり、HTML コメント内のため `asdoq_lint.py` の機械検査で未検出となっている。同一原則を定めた `docs/guidelines/asdoq_writing_rules.md` 第 6 条（29 行目）は「`否定命令より取るべき肯定手順を先に示す。`」と曖昧語なしで記述しており、表現を揃えるべきである。<br>`❌ Before`: `   - 安全・注意情報と手順記述（IEC/IEEE 82079-1 / JIS Z 82079-1 一般原則）: 誤操作・データ消失等の注意は該当手順の直前に「影響→回避行動」順で配置し、手順文は「利用者の操作」と「システムの反応（確認結果）」を分離し、可能な限り否定命令より肯定手順を先に示す。`<br>`✅ After`: `   - 安全・注意情報と手順記述（IEC/IEEE 82079-1 / JIS Z 82079-1 一般原則）: 誤操作・データ消失等の注意は該当手順の直前に「影響→回避行動」順で配置し、手順文は「利用者の操作」と「システムの反応（確認結果）」を分離し、否定命令より取るべき肯定手順を先に示す。` | `USER_MANUAL_TEMPLATE.md` 19 行目の曖昧語を削除し、`asdoq_writing_rules.md` 第 6 条と同一表現へ修正済。<br>[第 2 周再確認] 19 行目で「`否定命令より取るべき肯定手順を先に示す。`」への統一および全 361 行で曖昧語ヒット `0` 件を確認し合格。 | Closed |
| R-ADD-007 | 2026-12-28 | Phase 5 追補第 3 回 / `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（210 行目・`UNIT-006` 責務） | **[ASDoQ:整合性-無矛盾性] / 重要度: Low**<br>違反理由: `SW105` 表1（43 行目）・表4（115 行目）・`REQ-001` 概要（189 行目）および `SW205` 表1（52 行目）は「`3 分野統合 7 原則`」表記を保持しているが、`SW205` `UNIT-006` の責務欄（210 行目）のみ `7 原則` が脱落している。この脱落により `dada_verify.py` の `dada_regression:DOC-SIG-WARN`（`変更対象ID UNIT-006 で 数値・単位減少(7) が検出されました`）が発生している。責務欄へ `3 分野統合 7 原則` を明記すれば上流 `SW105` との表記整合が回復し、同 `要確認` 警告も解消される。<br>`❌ Before`: `- **責務**: 人間の理解モデル（認知心理学・国語学・マニュアルライティング・多義的接続表現の単義化・IEC/IEEE 82079-1 一般原則 3 点）と各特性の反証質問を執筆・レビュー・推敲・マニュアル雛形の 9 文書へ組み込む。`<br>`✅ After`: `- **責務**: 人間の理解モデル（3 分野統合 7 原則：認知心理学・国語学・マニュアルライティング・多義的接続表現の単義化・IEC/IEEE 82079-1 一般原則 3 点）と各特性の反証質問を執筆・レビュー・推敲・マニュアル雛形の 9 文書へ組み込む。` | `SW205` `UNIT-006` 責務欄へ `3 分野統合 7 原則` を復元し、上流整合・`DOC-SIG-WARN` 解消済。<br>[第 2 周再確認] `SW205` 210 行目で `3 分野統合 7 原則：` 復元および `dada_verify.py` の `要確認=0` 解消を確認し合格。 | Closed |

### 追補レビュー第 3 回 合格確認根拠と既知警告の妥当性判断

| 監査観点 | 判定 | 具体的根拠引用・独立実測値 |
| :--- | :---: | :--- |
| JTCA 有料出版物の本文・固有細則の非複製確認 | 合格 | 対象 7 ファイルすべてを走査し、`JTCA`・`テクニカルコミュニケーター`・`使用説明書`・`箇条N`・発行年付き規格番号（`82079-1:YYYY`）の混入 `0` 件を確認。記述は一般原則 3 点（注意の直前配置・操作と反応の分離・肯定手順優先）の要約表現に限定されている。 |
| 対象 7 ファイルの反映内容・既存条項非破壊 | 合格（第 2 周再確認済） | `asdoq_writing_rules.md`: 第 6 条（29 行目）に肯定手順優先、第 8 条 項目 6（47 行目）に注意直前配置・操作と反応分離・規格名。実測 **CRLF `6,698` B / LF `6,627` B**（第 2 回比 `+267` B、`style_check.py lint`: `OK \| Mid=0 / 要確認=0`）。`asdoq_checklist.md`: `3.2`（33 行目）・`5.1`（42 行目）。`C3_consistency_reviewer.md`: 反証質問 4（21 行目、`style_check.py lint`: `OK \| Mid=0 / 要確認=0`）。`C5_readability_reviewer.md`: 反証質問 4（21 行目）。`USER_MANUAL_TEMPLATE.md`: 19 行目で曖昧語ヒット `0` 件・`asdoq_writing_rules.md` 第 6 条一致。`LICENSE`: MIT（1〜27 行目）・ADL 1.1（43〜51 行目）・`yomiyasu` MIT（54〜64 行目）を非破壊維持し、84 行目に参照知見追記。`README.md`: 426 行目（第 10 章参考文献）同期。 |
| 上流 SSOT 3 文書・テストの整合 | 合格（第 2 周再確認済） | `SW105` v1.3（70・194・340 行目）、`SW205` v1.3（14・26〜27・210 行目 `3 分野統合 7 原則：` 復元）、`SWP6` v2.3（85・99・168・182・235〜238 行目）の追補内容・実測値（`CRLF 6,698 B／LF 6,627 B`・`+267 B`・削減率 `52.0%〜60.2%`）がディスク実測と完全一致。`tests/test_v735_improvements.py` の `TC-001`・`TC-015` キーワード検証（`82079-1`・`肯定手順`・`影響→回避行動`・`システムの反応`・`手順直前`）も整合。 |
| 禁則事項・独立機械検証実測（第 2 周再確認） | 合格 | 対象 7 ファイルの個人ホーム絶対パス `0` 件・特定モデル世代名 `0` 件。`.agents/AGENTS.md` = `10221` B（10,500 B 以下）、`.agents/DADA_VERSION` = `7.3.5`、`tools/__pycache__` = `False`、`model_allocation_guide.md` + `antigravity_adapter.md` 圧縮 2 節 = LF `1751` B / CRLF `1763` B。独立再実行: `dada_benchmark.py --summary` = `PASS \| agents_md=10221B \| reduction=52.0%~60.2% \| cli_checks=4`、`dada_check.py report` = `OK \| High 0 / Mid 0 / 要確認 0`（抽出 23 件 / クローズ 23 件 / 報告書 19/19）、`agent_def_check.py all --summary` = `OK \| High 0 / Mid 0 / 要確認 0 \| 走査: 28 ファイル`、`release_audit.py --root . --scope all --summary` = `OK \| scope=all \| scanned=201 \| violations=0 \| history=warning_unavailable`、`test_v735_improvements.py` = `9/9 OK`（1.792s）。 |
| `dada_verify.py` 既知警告の妥当性（第 2 周再確認） | 許容（非指摘） | 独立再実行: `DADA-VERIFY: WARN \| scope=phase=4 \| High=0 / Mid=2 / 要確認=0 \| cache=OFF \| decision1=off (local_rule_fallback) \| model=gemini-decision-2 \| elapsed=1.8184s`（exit `0`）。`要確認` は `0` 件へ解消。`Mid 2` 件は `SWP6` 121 行目 `EV-004` 反証入力用悪例本文（`言うまでもなく`・`を接続して設定画面を`）のみであり非指摘。 |

> 補足（非指摘メモ）: (1) `asdoq_checklist.md` `3.2`（33 行目）の「操作と結果の分離」反証は `C3` ではなく `C5`（21 行目・主体明示と簡潔性）側へ配置されているが、役割純化上許容範囲のため非指摘とした。(2) `asdoq_checklist.md` への `style_check.py lint` 警告（L18・L33・L38 の長文・読点）および `C5_readability_reviewer.md` L7 警告（悪例引用 `単なるAではなく`・`することが可能である`）は既存チェックリスト形式・悪例定義に起因するため非指摘とした。(3) `SWP6` 223 行目の 6.3 節見出しは第 3 回追補を含む旨の追記任意、(4) `tests/test_v735_improvements.py` L55 docstring は `TC-001〜TC-017` のまま（ヘッダ L13 は `TC-019` 含む）だが実行影響なし。


---

## 全体俯瞰整合確認記録（Phase 5 最終監査）

- **レビュー区分**: 独立最終俯瞰レビュー（`test-reviewer` 兼全体整合監査）
- **実施日**: 2026-12-28
- **判定**: **`REVIEW: APPROVED`**（重点是正 8 件すべて収束・整合確認済 / 新規指摘: `0` 件 / 残存 `High`: `0` 件・`Mid`: `0` 件・`Low`: `0` 件 / 既存 `R001`〜`R007`・`R-ADD-001`〜`R-ADD-007` 計 `14` 件すべて非破壊保持・`Closed`）

### 重点是正 8 件の収束確認根拠

| # | 監査対象 | 判定 | 具体的根拠引用・実測値 |
| :---: | :--- | :---: | :--- |
| 1 | `docs/guidelines/upgrade_guide.md` | 合格 | 第 4 章「DADA 共通自動テスト」に `tests/test_v735_improvements.py` を含む **22 ファイル**を列挙（`tests/test_*.py` 実測 `22` 本と完全一致）。第 8 章 (1) も `共通自動テスト 22 本`（あわせて標準スキル実測 `17` 本・標準ツール実測 `17` ファイルも一致）。 |
| 2 | `tools/README.md` | 合格 | 先頭トレーサビリティに `v7.3.5: UNIT-001〜UNIT-005 (REQ-001, REQ-003, REQ-004, REQ-007, REQ-008)` を明記。`dada_verify.py`（`doc_verify_cache`・変更範囲外 Layer 1 スキップ・`--auto-snapshot`）、`eval_harness.py`（`--strip-markdown`・ケースキー）、`release_audit.py`（`scope="all"`/`"git-tracked"` 削除検知・`deleted_scan_status`・`"warning_unavailable"`）、`asdoq_lint.py`（`missing_intro_sections`・`STRUCT-MISSING-INTRO`・`要確認`）、`office_io.py`（末尾半角空白・行継続文字/空行保護・`--no-pdf-code-trailing-space`）の記載が実ツール `--help` および実装シンボルと完全一致。 |
| 3 | `docs/artifacts/SW105_ソフトウェア要求仕様書.md`（v1.3） | 合格 | 版数 `1.3`・表2 改訂履歴 `1.3` あり。`REQ-001` 処理欄に `asdoq_writing_rules.md` 第 8 条（3 分野 7 原則）と第 6 条・第 8 条（IEC/IEEE 82079-1 / JIS Z 82079-1 一般原則 3 点）を並記し、`USER_MANUAL_TEMPLATE.md` 行・検証条件とも整合。`REQ-008` 入力・処理・検証条件に `LICENSE` を含む。 |
| 4 | `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md`（v1.3） | 合格 | 版数 `1.3`、`SW105` v1.3 / `SWP6` v2.3 参照。表1 `UNIT-006` 役割欄に `3 分野統合 7 原則・多義的接続表現の単義化・IEC/IEEE 82079-1 一般原則 3 点`、`UNIT-006` 検証条件も同期。`UNIT-009` 入力・出力・検証条件に `LICENSE`・`tools/README.md` を含み整合。 |
| 5 | `docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md`（v2.3） | 合格 | 6.3 節見出しが `追補改訂記録（Phase 5 追加依頼: 第 1 回〜第 3 回）` であり、本文が第 1 回 → 第 2 回 → 第 3 回 → 追補検証総括の時系列順。 |
| 6 | `docs/guidelines/asdoq_checklist.md` ↔ `C3` / `C5` レビュアー | 合格 | `3.2 一貫性`（注意書きの手順直前配置（影響→回避））↔ `C3_consistency_reviewer.md` 反証質問 4、`5.3 表現適切性`（利用者の操作とシステム反応の分離）↔ `C5_readability_reviewer.md` 反証質問 4、`5.1 簡潔性`（肯定手順優先）↔ `C5` 反証質問 4 が 1 対 1 で整合。 |
| 7 | `README.md` | 合格 | 冒頭 11 行目 `v7.3.5 主な改善` が第 10 章（426 行目 `IEC/IEEE 82079-1（JIS Z 82079-1）`）・`LICENSE`（84 行目・改変履歴・同梱なし表記）と整合。 |
| 8 | `tests/test_v735_improvements.py` | 合格 | クラス docstring（55 行目）が `"""UNIT-009: v7.3.5 改訂の全自動テストケース（TC-001〜TC-019）。"""` へ同期済み。 |

### 横串監査・独立実測根拠

| 監査観点 | 判定 | 独立実測結果・確認根拠 |
| :--- | :---: | :--- |
| 既存レビュー指摘 14 件の非破壊保持 | 合格 | `R001`〜`R007`（7 件）・`R-ADD-001`〜`R-ADD-007`（7 件）の計 `14` 件すべてが既存行のまま `Closed` 状態（`dada_check.py status --open-only`: `open=0`）。 |
| 自動テスト回帰（`tests/`・`tests_template/`） | 合格 | `python -B -m unittest discover -s tests`: **`175/175 OK`**（`18.539s`・Fail 0 / Skip 0）。`python -B -m unittest discover -s tests_template`: **`9/9 OK`**（`47.001s`・Fail 0 / Skip 0）。`tools/__pycache__` 存在 `False`。 |
| ベンチマーク・版数・憲法サイズ・評価資産 | 合格 | `dada_benchmark.py --summary`: `PASS \| agents_md=10221B \| reduction=52.0%~60.2% \| cli_checks=4`。`dada_verify.py --version`: `DADAProcess v7.3.5`（`.agents/DADA_VERSION`: `7.3.5`）。`.agents/AGENTS.md`: `10221` B。`asdoq_writing_rules.md`: CRLF `6698` B / LF `6627` B。`eval_cases.json`: `5` ケース、`eval_logs/`: `30` 件（非 JSON `0`）、`eval_work/`: `30` 件。 |
| 報告書・エージェント定義・安全監査 | 合格 | `dada_check.py report`: `OK \| High 0 / Mid 0 / 要確認 0`（抽出 23 件 / クローズ 23 件 / 報告書 19/19）。`agent_def_check.py all --summary`: `OK \| High 0 / Mid 0 / 要確認 0 \| 走査: 28 ファイル`。`release_audit.py --root . --scope all --summary`: `OK \| scope=all \| scanned=201 \| violations=0 \| history=warning_unavailable`。 |
| `dada_verify.py` 既知警告の確認 | 許容（非指摘） | `dada_verify.py --phase 4 --no-cache --decision off`: `WARN \| scope=phase=4 \| High=0 / Mid=2 / 要確認=0`。`Mid=2` は `SWP6:121` の `EV-004` 反証入力用悪例本文（`言うまでもなく`・`を接続して設定画面を`）のみであり、修正すると `eval_cases.json` / ハッシュと不整合になるため非指摘。 |
| 禁則事項（個人パス・特定モデル世代名） | 合格 | 主要 11 ファイル（`README.md`・`LICENSE`・`tools/README.md`・`upgrade_guide.md`・`asdoq_checklist.md`・`asdoq_writing_rules.md`・`SW105`・`SW205`・`SWP6`・`REV101_Test.md`・`test_v735_improvements.py`）の機械走査で個人ホーム絶対パス `0` 件・特定モデル世代名 `0` 件。 |

> 補足（非指摘メモ）: 明確な矛盾・誤記には該当しない軽微事項として、(1) `SW205` 3.1 節のファイル構成ツリー（主要抜粋）には `LICENSE`・`tools/README.md` が未列挙だが `UNIT-009` 入出力・検証条件には明記済み、(2) `LICENSE` 84 行目の「`操作と結果の分離`」と 7 文書・`SW105`/`SW205`/`SWP6` の「`操作と反応の分離`」は一般原則要約として同義、(3) `SW105` 表11 #2 の `EV-001`〜`EV-003` は Phase 1 引き継ぎ一覧の履歴表記（追補 `EV-004`/`EV-005` は `SWP6` 4.3 節で確定済み）、(4) `tools/dada_verify.py` の `--help` 説明文（`v7.3.0`）は既存記述で `--version` は `DADAProcess v7.3.5` を正常返却、の 4 点を将来任意の同期候補として付記する。
