<!-- UNIT-014 (既存: UNIT-017) / REQ-001, REQ-006, REQ-007, REQ-009 -->
# docs/guidelines/ ディレクトリについて

AIエージェントが開発ドキュメントやソースコードを作成・レビューするときに参照する**オンデマンド作業ガイドライン**を格納します（常時読み込みによるトークン消費を抑えるため、必要な条件に一致したときのみ読み込みます）。

## 格納ファイルとロード条件

| ファイル | 役割 | ロードタイミング |
| :--- | :--- | :--- |
| `dada_architecture_overview.md` | **DADA 全体設計・技術詳細（7つの仕組み・標準エージェント連携・7つの工夫詳細・Worktree・トークン最適化・17のコツ）** | 全体構造・Decision 2 比較・Worktree 詳細・コツ確認時 |
| `dada_document_guidelines.md` | ドキュメント作成ガイドライン（標準目次構造・改訂耐性構造） | 文書の執筆・更新時 |
| `asdoq_writing_rules.md` | ASDoQ執筆ルール12箇条（1段落1トピック/3〜4文分割・サブ箇条書き展開・助詞保持含む） | 文書の執筆・修正時 |
| `asdoq_checklist.md` | ASDoQ品質チェックリスト（軽量版・文書別重点特性ガイド付き） | 通常時のレビュー時 |
| `asdoq_model_markdown.md` | ASDoQ品質モデル（フル版：例文・違反例付き） | 「ASDoQ文書品質モデルに基づき厳密にレビューして」と指示された時のみ |
| `coding_guidelines.md` | コーディング規約（言語非依存の原則、テスト規約、導入先 `tests/app/` 分離規約） | Phase 4 のコード作成・レビュー時 |
| `revision_guide.md` | **改訂運用ガイド（宣言・統合ゲート・上流 2 エージェント統合モード 4 安全弁・記録規約・同版追補リンク・差分手順）** | **改訂（`Hotfix` / `Minor` / `Major`）時のみ**（新規開発時は読込禁止） |
| `agent_def_phase_addon.md` | エージェント定義開発専用の Phase 0〜4 差分手順 | 開発対象が「エージェント定義」の時のみ |
| `agent_design_principles.md` | エージェント定義の設計原則（三原則必守・5パターン吟味・二重評価・ポカヨケ） | 開発対象が「エージェント定義」の時のみ |
| `agent_distribution_guide.md` | **開発成果・エージェント配布標準ガイド（チャット文クイックスタート・P1/P2 配布・Z1/Z2 構成・安全監査・個人情報 4 項目）** | 配布パッケージ作成・公開ページ構築・Phase 5 配布準備時 |
| `multi_tool_setup_guide.md` | **他ツール導入・自己カスタマイズガイド（Codex / Claude Code / Grok Build / Copilot・`setup_adapter.py`・Decision 2 案内）** | Antigravity 以外のツールで初期設定・追従・モデル切替確認を行う時 |
| `model_allocation_guide.md` | **全環境共通モデル配分ガイド（工程別マトリクス・上流統合モード上位配分・2回失敗昇格・Phase 4 独立レビュー 2 並列・`send_message` 再利用・切替パターン A/B/C）** | モデル層選択・他環境移植・並列判断時 |
| `antigravity_adapter.md` | Antigravity 環境向けの省クオータ `/swarm`・小規模ポカヨケ・並列・非対応環境フォールバック指針 | 並列実装・`/swarm` 指示時・環境制約確認時 |
| `upgrade_guide.md` | **既存案件リポジトリへの DADA アップグレード手順（`dada_upgrade.py`・10 項目 `.gitignore`・19 ツール・導入先 `tests/app/` 移行・他ツール追従）** | 既存案件へ新版 DADA を取り込む保守作業時 |

## 運用ルール

1. **既定の構造**: `dada_document_guidelines.md` の標準目次構造に従います（Product Owner から `docs/templates/` のひな形指定がある場合は指定ひな形を優先します）。
2. **ASDoQ品質モデルの三層ロード**: 執筆時は `asdoq_writing_rules.md`、通常レビュー時は `asdoq_checklist.md`、厳密校正指示時のみフル版 `asdoq_model_markdown.md` を読み込みます。
3. **機械検証の先取り**: 曖昧語・指示語・表空欄・ID対応・図表ルール・辞書違反・AI-Slop は `python tools/dada_verify.py` と `python tools/asdoq_lint.py` で機械検出します。ガイドラインを用いた思考は「一文一義」「目的適合性」「設計妥当性」といった意味品質に集中させてください。
4. **エージェント定義と新規・改訂の切り分け**: 従来型プログラム開発時は `agent_def_phase_addon.md` / `agent_design_principles.md` を読み込まず、新規開発時は `revision_guide.md` を読み込みません。
