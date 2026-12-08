<!-- UNIT-002 / REQ-003 -->

# docs/templates/dist/ ディレクトリについて（マルチクライアント配布入口テンプレート）

本ディレクトリには、開発したプログラムやエージェント定義を **エンドユーザー向け配布 ZIP** として届ける際に使用する、マルチクライアント（Codex / Claude Code / Grok Build / Antigravity / GitHub Copilot）自動起動用の **薄い入口テンプレート** と **配布設定見本** を格納します。

## なぜ `docs/templates/dist/`（案件では `docs/dist/`）に置くのか

開発リポジトリのルート直下へ `AGENTS.md` や `CLAUDE.md` を常置すると、DADA プロセス本体のワークスペース憲法（`.agents/AGENTS.md`）と指示が競合します。
そのため、案件リポジトリでは配布用ファイルを **`docs/dist/` 配下へ隔離して管理** し、配布 ZIP 生成時のみ [`tools/package_release.py`](../../../tools/package_release.py) の `--map` または `docs/dist/release_config.json`（`--config`）を使って ZIP 内の所定位置へリネーム配置します。

## 格納テンプレート一覧

| テンプレートファイル | 案件側の配置元（推奨） | 配布 ZIP 内の配置先（`--map`） | 対象クライアント |
| :--- | :--- | :--- | :--- |
| `AGENTS_DIST.md` | `docs/dist/AGENTS_DIST.md` | `AGENTS.md` | Codex / Antigravity / Grok Build / GitHub Copilot |
| `CLAUDE_DIST.md` | `docs/dist/CLAUDE_DIST.md` | `CLAUDE.md` | Claude Code |
| `cursor_rules.mdc` | `docs/dist/cursor_rules.mdc` | `.cursor/rules/<project>.mdc` | Grok Build（旧 Cursor）互換ルール |
| `release_config.example.json` | `docs/dist/release_config.json` | （ZIP 同梱対象外：`docs/dist/` 除外） | `tools/package_release.py` の再現用設定 |

## 運用原則（SSOT：単一情報源）

1. **業務ルールやスキル手順を複製しない**: 入口ファイル（`AGENTS_DIST.md` / `CLAUDE_DIST.md` / `cursor_rules.mdc`）には初期起動案内と安全注意だけを残し、処理本体は必ず正本である **`.agents/skills/<作成スキル>/SKILL.md`** を参照させます。
2. **DADA 本体資産を含めない**: 配布 ZIP に `.agents/AGENTS.md` や `dada-process/` を同梱しないでください（`package_release.py` が既定で自動除外します）。
3. **配布利用時の個人情報・機密データ注意喚起**: 入口ファイルおよび `README_DIST.md` に、クラウド AI へ実在の顧客情報や原本を直接送信しない注意喚起を含めてください。

## 実行例（案件リポジトリでの配布 ZIP 生成）

```bash
# 1. docs/dist/release_config.json（release_config.example.json をコピー・調整）を使って一覧確認
python tools/package_release.py --root . --dry-run

# 2. 問題なければ本番 ZIP を生成
python tools/package_release.py --root .
```
