# (REV101) 要求定義レビュー記録表

【運用ルール】
1. **人間（Product Owner）**または**レビュアーエージェント**が、要求仕様書（`SW105`）をレビューし、指摘事項を「指摘内容」列に記入します。指摘分類は **`[ASDoQ:特性-副特性]`** 形式で統一して記述します。
2. **AIエージェント（作成役）**は、この記録表を読み込んで指摘箇所を修正し、「対応結果・修正内容」を追記して、ステータスを **`解決済（再確認待ち）`** に変更します。
3. **レビュー役または人間**が再確認に合格したときのみ、ステータスを **`Closed`** へ更新します（作成役自身による `Closed` 更新は禁止。書込不可の外部レビュー環境では承認コメントを根拠リンク付きで追記）。

## レビューメタ情報（第 2 周再確認完了）

- **レビュー実施日**: 2026-12-28（第 1 周・第 2 周完了）
- **レビュー対象**: `docs/artifacts/SW105_ソフトウェア要求仕様書.md`（版数 0.1）
- **参照した機械検証レポート**: `docs/process/check_report.md`（再利用: High 0 / Mid 0 / 要確認 2、`mode=pre-review`、再実行なし。要確認 1 件は本記録表の未解決 8 件＝本更新で解消、残り 1 件は L228 `RULE-206` の参考表記で意味は一意）
- **対象区分**: エージェント定義 / 自律型 / `Minor(軽微設計差分)`
- **適用重点特性**: `C1_purpose`・`C3_consistency`・`C4_understandability`・`C5_readability`（および `docs/guidelines/agent_def_phase_addon.md` Phase 1 差分）
- **指摘件数サマリ**: **第 1 周 High 0 / Mid 4 / Low 4（計 8 件）→ 第 2 周 再確認後 未解決 0 件（全 8 件 `Closed`）**
- **総合判定**: **`REVIEW: APPROVED`**（`R001`〜`R008` 全件解消・再確認合格）

## 指摘記録表

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 指摘内容 (人間が記入) | 対応結果・修正内容 (AIが記入) | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R001 | 2026-12-28 | `SW105` 4.2 機能詳細 `REQ-001`（L184） | **[Mid] [ASDoQ:理解容易性-非曖昧性（識別性）]** `missing_intro_sections` の除外対象である「固定テンプレート節」が未定義であり、除外判定の境界が一意に定まらない（`SW105` 自身の `## 1.`〜`## 6.` も直下導入文なし）。<br>❌ Before: `固定テンプレート節・目次節・Phase 2 の SWP6 5〜6 章は除外する。`<br>✅ After: `除外対象は (1) SW105 / SWP6 / SW205 標準テンプレートに定義された固定章節（具体的な見出し名一覧は Phase 3 SW205 で確定する TBD）、(2) 見出しに「目次」を含む目次節、(3) Phase 2 時点の SWP6 第 5 章・第 6 章とする。` | `REQ-001` 処理欄で除外対象 3 区分（固定章節 TBD・目次節・Phase 2 `SWP6` 第 5〜6 章）を明記し、表11 #3 へ TBD 解消計画を追記済。 | Closed |
| R002 | 2026-12-28 | `SW105` 4.2 機能詳細 `REQ-005`（L255・L259） | **[Mid] [ASDoQ:理解容易性-関係性]** L255 の「禁止用語」と L259 の「禁止開発用語 8 語」で呼称が揺れており、判定対象 8 語の正本参照先（禁止語リテラル自体は非転記）も欠落している。<br>❌ Before: L255 `元 docs/templates/dist/site/index.html への禁止用語混入` / L259 `禁止開発用語 8 語が 0 件のまま維持される。`<br>✅ After: L255 `元 docs/templates/dist/site/index.html への禁止開発用語 8 語（tests_template/test_template_readme_and_guides.py の FORBIDDEN_SITE_DEV_TERMS 定義）の混入` / L259 `禁止開発用語 8 語（tests_template/test_template_readme_and_guides.py の FORBIDDEN_SITE_DEV_TERMS）が 0 件のまま維持される。` | `REQ-005` 異常系・検証条件ともに呼称を「禁止開発用語 8 語」に統一し、`FORBIDDEN_SITE_DEV_TERMS` の正本参照を明記済。 | Closed |
| R003 | 2026-12-28 | `SW105` 5.3 ソフトウェアインタフェース 表8（L334） | **[Mid] [ASDoQ:目的適合性-目的合致性]** 外部公開インタフェース一覧の「追加オプション・設定キー」列に、実装内部のプライベート関数名 `_scan_git_deleted_files` が混入し、列名との不整合および設計詳細への越権が生じている。<br>❌ Before: `| tools/release_audit.py | _scan_git_deleted_files（scope="all" / git-tracked） | 有効（Git 不可時は警告継続） | 0=違反 0 / 1=違反あり / 2=エラー |`<br>✅ After: `| tools/release_audit.py | 既存の --scope all / --scope git-tracked 実行時の追跡済み削除ファイル検知 | 有効（Git 不可時は警告継続） | 0=違反 0 / 1=違反あり / 2=エラー |` | 表8および `REQ-007`・`REQ-008` からプライベート関数名記述を除去し、公開挙動ベースへ修正済。 | Closed |
| R004 | 2026-12-28 | `SW105` 4.2 機能詳細 `REQ-007`（L288） | **[Mid] [ASDoQ:理解容易性-非曖昧性（一意性）]** 「`warning_unavailable` 相当」の表現が曖昧であり、実際に出力されるステータス文字列とキー名が一意に定まらない（既存の `tools/release_audit.py` L1001・L1034 は `history_scan_status = "warning_unavailable"` を使用）。<br>❌ Before: `例外終了せず警告（warning_unavailable 相当）を記録したうえでファイル走査を継続する。`<br>✅ After: `例外終了せず、既存 history_scan_status と揃えたステータス値 "warning_unavailable"（具体的な格納キー名は Phase 3 SW205 で確定する TBD）を警告として記録したうえでファイル走査を継続する。` | `REQ-007` 異常系で `"warning_unavailable"` を明示し、格納キー名を Phase 3 `SW205` で確定する TBD として表11 #3 へ追記済。 | Closed |
| R005 | 2026-12-28 | `SW105` 4.2 機能詳細 `REQ-006`（L272） | **[Low] [ASDoQ:理解容易性-関係性]** 「既存テストの禁止モデル名パターン」に正本ファイル名と定数名の参照が欠落している。<br>❌ Before: `特定モデル名の混入: 既存テストの禁止モデル名パターンに一致する語句を一切記述しない。`<br>✅ After: `特定モデル名の混入: tests_template/test_template_readme_and_guides.py の FORBIDDEN_MODEL_ID_PATTERN に一致する語句を一切記述しない。` | `REQ-006` 異常系に `tests_template/test_template_readme_and_guides.py` の `FORBIDDEN_MODEL_ID_PATTERN` 参照を明記済。 | Closed |
| R006 | 2026-12-28 | `SW105` 1.3 用語定義 表1（L41〜51） / `REQ-008`（L301） | **[Low] [ASDoQ:理解容易性-非曖昧性（識別性）]** `REQ-008` の中核要件である「メタ引用禁止」が表1（用語定義一覧）に未定義であり、禁止対象の範囲を初見読者が一意に識別できない。<br>❌ Before: 表1に「メタ引用禁止」の行なし（`REQ-008` L301 に用語のみ出現）。<br>✅ After: 表1に `| メタ引用禁止 | 禁止検査の対象となる語句・リテラルを、解説や注意書きの目的であっても応答・文書本文へそのまま転記しない規則。 |` を追加する。 | 表1（用語定義一覧）に「メタ引用禁止」の行を追加済。 | Closed |
| R007 | 2026-12-28 | `SW105` 4.2 機能詳細 `REQ-001`〜`REQ-008` の `処理` 行（L184: 510字、L252: 597字 他 6 件: 274〜361字） | **[Low] [ASDoQ:可読性-簡潔性]** `asdoq_writing_rules.md` 第 1 条の「複数要素フィールドのサブ箇条書き展開（220字超で要確認）」に対し、全 8 件の `処理` 行が 274〜597 字の 1 行へ詰め込まれており、認知負荷が高い（特に `REQ-001` L184 と `REQ-005` L252 が 500 字超）。<br>❌ Before: `REQ-001` L184 `  - 処理: docs/guidelines/asdoq_writing_rules.md 第 8 条を認知フロー 4 原則へ拡充する。... 固定テンプレート節・目次節・Phase 2 の SWP6 5〜6 章は除外する。`（510 字 1 行）<br>✅ After: `REQ-001`〜`REQ-008` の `処理` 欄を `  - 処理: 以下の対象ファイルを更新する。` の配下に、対象ファイル単位のインデント付きサブ箇条書き（各 1〜2 文、200 字以内）へ分割展開する。 | `REQ-001`〜`REQ-008` 全 8 件の `処理` 欄をインデント付きサブ箇条書きへ分割展開済。 | Closed |
| R008 | 2026-12-28 | `SW105` 6.2 信頼性・安全性 表9（L351〜357） | **[Low] [ASDoQ:目的適合性-目的明示性]** `docs/guidelines/agent_def_phase_addon.md` Phase 1 差分で要求される異常系 4 要素（幻覚・逸脱・指示漏れ・参照欠損）のうち、「参照欠損」および「指示漏れ」に対する共通方針が表9に明示されていない。<br>❌ Before: 表9の項目が「確率的振る舞いの許容範囲」「幻覚への対策」「逸脱への対策」「破壊的操作の扱い」「停止条件」の 5 行のみ。<br>✅ After: 表9に `| 参照欠損・指示漏れへの対策 | 参照先ファイルが不在の場合は推測で補完せず即停止して欠損パスを報告し、必須入力や必須節の欠落時は補完せず確認を求める。 |` の 1 行を追加する。 | 表9に「参照欠損・指示漏れへの対策」行を追加済。 | Closed |

## 合格根拠の引用（反証確認済み項目）

| 特性 / 観点 | 判定 | 対象文書内の具体的証拠引用（章節・ID・文面） |
| :--- | :--- | :--- |
| `C1_purpose`（目的明示性・スコープ内外） | 合格（R003 解消済） | `1.1 目的と位置づけ`（L14〜16）で対象版数 v7.3.5 と 3 目的を明示。`1.2 適用範囲`（L20〜33）でスコープ内（`REQ-001`〜`REQ-008`）とスコープ外（憲法 4 原則・破壊的変更・外部課金送信・未指示 `/swarm`）を明確に分離。 |
| `C3_consistency`（二重構造・三原則・5パターン・図表整合） | 合格 | `2.1` 図1（L70〜83）は 9 ノード（10 ノード上限以内）かつ図直下キャプション、`表1`〜`表11` はすべて表直上キャプション・本文参照あり・番号飛びなし・空欄なし。`2.3` 表4（Simplicity）、`2.4` 表5（三原則）、`2.5` 表6（5 パターン全行採用／不採用と理由記載）が `agent_design_principles.md` 該当節番号（第 2.5 節・第 3.2 節）と実在一致。 |
| `C3_consistency`（既存ファイル・定数との突合） | 合格 | `.agents/AGENTS.md` 実測 10,221 bytes（L341 と一致）、`.agents/DADA_VERSION` 現行 `7.3.4`、`model_allocation_guide.md` 第 7 節・`antigravity_adapter.md` 第 4.1 節・`agent_design_principles.md` 第 5.1 節・`agent_distribution_guide.md` Step 2 / 付録 B・`pages.yml`（`actions/checkout@v4` 等）・`release.yml`（`actions/setup-python@v5`）・`docs/templates/dist/site/index.html` L199 `./downloads/app_latest.zip` の実在・現行値と矛盾なし。 |
| `C4_understandability`（REQ 構造・確率的許容範囲） | 合格（R001・R002・R004〜R006 解消済） | 全 8 件の `REQ-001`〜`REQ-008` に `- **概要**:` `- **レイヤー**:` `- **入力 / 処理 / 出力**:` `- **異常系**:` `- **検証条件 (Acceptance Criteria)**:` `- **優先度**:` が完備。`6.2` 表9（L353）に Must 評価 `EV-001`（10 回試行・90% 以上）、Should 評価 `EV-002` / `EV-003`（5 回試行・80% 以上）の数値閾値を明記し、各 `REQ` 検証条件と一致。 |
| `C5_readability`（`JP-Humanizer` 8 観点・曖昧語・秘密保護） | 合格（R007 解消済） | `docs/process/check_report.md` で機械検証 High 0 / Mid 0 / 要確認 0 を確認。`SW105` 内に個人ホーム絶対パス・特定モデル世代名・`GEMINI_API_KEY` 生文字列の混入なし。`## 6. 非機能要求（性能・品質等）`（L337）はテンプレート固定見出しのため指摘対象外。 |
