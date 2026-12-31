<!-- UNIT-012 / REQ-006 (既存: UNIT-002 / REQ-003) | v7.3.2: UNIT-008 (REQ-001) -->

# docs/templates/dist/ ディレクトリについて（配布テンプレート・非エンジニア配布標準一式）

本ディレクトリには、エンドユーザー（非エンジニア含む）向け配布パッケージで使うテンプレート一式を格納します。具体的には、マルチクライアント（Codex / Claude Code / Grok Build / Antigravity / GitHub Copilot）自動起動用の薄い入口テンプレートと配布設定見本です。あわせて GitHub Actions / Pages 自動公開テンプレート、日本語ダウンロードページ、および **利用者向けマニュアル雛形** も収録します。

配布パターン（パターン P1：限定配布 vs パターン P2：一般公開）と安全監査基準は、[エージェント・開発成果の配布標準ガイド（agent_distribution_guide.md）](../../guidelines/agent_distribution_guide.md) に定義しています。Private → Public 切替前安全監査と、公開後の受け入れ検証手順もあわせて参照してください。

## なぜ `docs/templates/dist/`（案件では `docs/dist/`）に置くのか

開発リポジトリのルート直下へ `AGENTS.md` や `CLAUDE.md` を常置すると、DADA プロセス本体のワークスペース憲法（`.agents/AGENTS.md`）と指示が競合します。

そのため、案件リポジトリでは配布用ファイルを **`docs/dist/` 配下へ隔離して管理** します。配布 ZIP 生成時のみ [`tools/package_release.py`](../../../tools/package_release.py) の `--map` または `docs/dist/release_config.json`（`--config`）を使って ZIP 内の所定位置へリネーム配置します。

## 格納テンプレート一覧

| テンプレートファイル | 案件側の配置元 / 利用先（推奨） | 配布 ZIP 内 / 公開時の配置先 | 対象クライアント・用途 |
| :--- | :--- | :--- | :--- |
| `AGENTS_DIST.md` | `docs/dist/AGENTS_DIST.md` | `AGENTS.md`（`--map` 配置） | Codex / Antigravity / Grok Build / GitHub Copilot |
| `CLAUDE_DIST.md` | `docs/dist/CLAUDE_DIST.md` | `CLAUDE.md`（`--map` 配置） | Claude Code |
| `cursor_rules.mdc` | `docs/dist/cursor_rules.mdc` | `.cursor/rules/<project>.mdc`（`--map` 配置） | Grok Build（旧 Cursor）互換ルール |
| `release_config.example.json` | `docs/dist/release_config.json` | （ZIP 同梱対象外：`docs/dist/` 除外） | `tools/package_release.py` の再現用設定（`fixed_output`・`audit_config`・`manual.pdf` の `map` 配置等対応） |
| `audit_config.example.json` | `docs/dist/audit_config.json` | （ZIP 同梱対象外：`docs/dist/` 除外） | `tools/release_audit.py` および `package_release.py --audit-config` の除外・禁止設定見本 |
| `USER_MANUAL_TEMPLATE.md` | `docs/dist/` で編集し PDF 出力（`docs/dist/manual.pdf`） | `manual.pdf`（ZIP 直下および公開ページ） | 非エンジニア向け標準 7 章＋管理者付録マニュアル雛形 |
| `site/index.html` | `site/index.html` | GitHub Pages 公開ルート（`index.html`） | 開発用語を使わないシンプルな日本語ダウンロード案内ページ |
| `workflows/release.yml` | `.github/workflows/release.yml` | （CI ワークフロー定義） | `v*` タグで検証＋アセット 3 点（ZIP×2・PDF）自動公開 |
| `workflows/pages.yml` | `.github/workflows/pages.yml` | （CI ワークフロー定義） | `site/` と最新マニュアル PDF 限定の Pages 公開 |

## 運用原則（SSOT：単一情報源・安全公開）

1. **業務ルールやスキル手順を複製しない**: 入口ファイル（`AGENTS_DIST.md` / `CLAUDE_DIST.md` / `cursor_rules.mdc`）には初期起動案内と安全注意だけを残し、処理本体は必ず正本である **`.agents/skills/<作成スキル>/SKILL.md`** を参照させます。
2. **DADA 本体資産を含めない**: 配布 ZIP に `.agents/AGENTS.md`・`.agents/DADA_VERSION`・`dada-process/`・`tools/dada_*.py`（`dada_upgrade.py`・`dada_sync.py` 含む）・他の AI開発ツール開発用入口ファイル 4 点（`AGENTS.md`・`CLAUDE.md`・`.cursor/rules/dada.mdc`・`.github/copilot-instructions.md`）を同梱しないでください（`package_release.py` が既定で自動除外します）。
3. **配布利用時の個人情報・機密データ注意喚起**: 入口ファイル・`README_DIST.md`・利用者向けマニュアルに、クラウド AI へ実在の顧客情報や原本を直接送信しない注意喚起（4 項目チェックリスト）を必ず含めてください。
4. **`/docs` 丸ごと公開禁止・開発用語ゼロ・方式 R2 隔離保管**: GitHub Pages は必ず `workflows/pages.yml`（方式 R2 では開発側 `.github/workflows/` ではなく `docs/dist/workflows/pages.yml` に隔離保管し、配布専用 Public 側へ転送）で `site/` と最新マニュアル PDF のみを公開し、`site/index.html` には開発用語 8 語を 1 文字も入れないでください。

## 実行例（案件リポジトリでの配布 ZIP 生成）

```bash
# 1. docs/dist/release_config.json（release_config.example.json をコピー・調整）を使って一覧確認
python -B tools/package_release.py --root . --dry-run

# 2. 安全監査・マニュアルPDF検証・未署名スクリプト阻止・固定名ZIP同時出力で本番 ZIP を生成
python -B tools/package_release.py --root . --output dist/app_v1.0.0.zip \
  --fixed-output dist/app_latest.zip --require-manual --forbid-unsigned-scripts --audit
```
