# docs/templates/ ディレクトリについて

規格準拠や企業独自の開発文書ひな形を格納します。

## 格納ファイル

| ファイル | 役割 |
| :--- | :--- |
| `IEEE29148_2018_SRS.md` | IEEE 29148:2018 準拠の要求仕様書テンプレート |
| `TM101_トレーサビリティマトリクス.md` | トレーサビリティマトリクス 6 列標準ひな形（`tools/dada_sync.py tm101` 対応・`RULE-209` 0 件） |
| `agent/` | **エージェント定義開発用**のひな形一式（Phase 1〜3・記入例分離リファレンス）。詳細は `docs/templates/agent/README.md` |
| `dist/` | **非エンジニア配布・マルチクライアント入口**の雛形一式（`USER_MANUAL_TEMPLATE.md`・`site/index.html`・GitHub Actions ワークフロー・入口ファイル・`release_config.example.json`）。詳細は `docs/templates/dist/README.md` |
| `office/` | **Office文書（Word / Excel / PowerPoint）変換用**の標準テンプレート一式。詳細は `docs/templates/office/README.md` |

## 運用ルール

1. **通常時**: Product Owner の指定がなければ本ディレクトリのひな形は使わず、作成スキルは `docs/guidelines/dada_document_guidelines.md` と `references/` スケルトンに従います。
2. **テンプレート指定時**: 「IEEE29148に準拠して」「自社テンプレートを使って」と指示された場合のみ、該当ひな形を標準目次より優先して適用します。
3. **カスタムテンプレート追加時の注意（重要）**: 独自の Markdown ひな形を配置する場合も、文書ID（`SW105` / `SWP6` / `SW205`）と不変のID体系（`REQ-001` / `TC-001` / `UNIT-001`）を残してください。あわせて改訂耐性項目（`SW105` 改訂履歴、`SWP6` 回帰コマンド・回帰区分、`SW205` パス欄・後方互換方針）も維持すると、機械チェックとマイナ改訂時の資産再利用がそのまま機能します。
4. **`agent/` は自動切替**: 開発対象が「エージェント定義」と判定された場合のみ、明示指示なしで `agent/` 配下のひな形が自動適用されます。
