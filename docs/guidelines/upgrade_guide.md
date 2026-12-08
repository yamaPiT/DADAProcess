<!-- UNIT-004 / REQ-005 -->

# 既存案件リポジトリ向け DADA アップグレードガイド

本ガイドは、すでに開発が進行中または完了済みの既存案件リポジトリへ、新しい版の DADA プロセスを取り込む際の **安全な差分適用手順・上書き対象一覧・案件保護対象リスト・検証コマンド** を定めます。

---

## 1. 事前準備（必須）

1. **作業ブランチまたは Worktree の作成**: いきなり `main` ブランチへ上書きせず、必ず作業用ブランチ（例: `chore/upgrade-dada-v724`）または Antigravity App の「Work in a New Worktree」を作成して作業します。
2. **現状のクリーン確認**: `git status` で未コミットの変更や未追跡ファイルが残っていない状態にしてから開始します。
3. **新版 DADAProcess の取得**: 新版の DADAProcess リポジトリを別フォルダへ取得（`git clone` または ZIP 解凍）しておきます。

---

## 2. 上書き対象ファイル群（DADA プロセス本体資産）

新版 DADAProcess から以下の DADA 本体資産を取り込み、既存ファイルがある場合は上書きします（案件独自ファイルと名前が衝突しないファイル群のみ）。

| カテゴリ | 上書き対象パス | 補足・注意点 |
| :--- | :--- | :--- |
| **ワークスペース憲法** | `.agents/AGENTS.md` | 12,288 bytes 以下の正本ルール。案件固有追記がある場合はマージ確認 |
| **DADA 標準スキル 17 本** | `.agents/skills/architect/`, `architecture-reviewer/`, `asdoq-reviewer/`, `code-reviewer/`, `context-reset/`, `context7-mcp/`, `dada-check/`, `dada-process/`, `document-writer/`, `JP-Humanizer/`, `office-document/`, `programmer/`, `requirements-engineer/`, `requirements-reviewer/`, `test-engineer/`, `test-reviewer/`, `unit-test-generator/` | 案件独自スキル（`.agents/skills/<案件スキル>/`）には触れない |
| **DADA 標準ツール 14 ファイル** | `tools/agent_def_check.py`, `tools/asdoq_dictionary.json`, `tools/asdoq_lint.py`, `tools/dada_benchmark.py`, `tools/dada_check.py`, `tools/dada_impact.py`, `tools/dada_metrics.py`, `tools/dada_regression.py`, `tools/dada_verify.py`, `tools/export_skillset.py`, `tools/office_io.py`, `tools/package_release.py`, `tools/style_check.py`, `tools/README.md` | 案件独自ツール（`tools/<独自スクリプト>.py`）には触れない |
| **ガイドライン・テンプレート・例** | `docs/guidelines/`, `docs/templates/`, `docs/examples/` | `docs/templates/dist/` の新規追加を含む。`docs/guidelines/coding_guidelines.md` に言語固有規約を追記済みの場合は差分マージする |
| **DADA 共通自動テスト** | `tests/test_agent_def_check.py`, `tests/test_dada_benchmark.py`, `tests/test_dada_check.py`, `tests/test_dada_impact.py`, `tests/test_dada_metrics.py`, `tests/test_dada_regression.py`, `tests/test_dada_verify.py`, `tests/test_export_skillset.py`, `tests/test_office_io_v723.py`, `tests/test_package_release.py`, `tests/test_v720_enhancements.py`, `tests/test_v721_enhancements.py` | 案件独自テスト（例: `tests/test_<案件名>.py`）はそのまま維持する |

---

## 3. 案件保護対象リスト（上書き・削除禁止）

以下のファイル・ディレクトリは **案件固有の資産** であるため、DADA アップグレード時に絶対へ上書き・削除しないでください。

| 保護対象パス | 理由・扱い |
| :--- | :--- |
| ルート `README.md` / `LICENSE` | 案件プロジェクト固有の案内・ライセンス文書（DADA 本体の `README.md` で上書きしない） |
| `src/` 等、案件ソースコード全般 | 開発済みのプログラム資産 |
| `.agents/skills/<案件スキル>/` | 案件で作成した独自スキル・ルール |
| `tools/<案件独自スクリプト>.py` | 案件専用の補助ツール |
| `tests/test_<案件名>.py` | 案件固有の自動テスト一式 |
| `docs/artifacts/`（`SW105`, `SWP6`, `SW205`, `REV101_*`, `BUG101`, `TM101`, `office/`） | 案件の開発仕様・テスト報告・レビュー履歴 |
| `docs/manual/` | 案件利用マニュアル・業務手順書 |
| `docs/dist/`（`README_DIST.md`, `LICENSE_DIST.txt`, `AGENTS_DIST.md`, `release_config.json` 等） | エンドユーザー配布用の確定済み案内・設定一式 |
| `.env.local` / `.env` / 顧客データ | 環境固有の API キー・機密データ（`.gitignore` 管理外含む） |
| `docs/process/`（`last_phase_summary.md`, `impl_progress.md`, `eval_report.md`, `autoloop_log.md`, `.regression_baseline.json` 等） | 案件の進捗・評価・ベースライン記録 |

---

## 4. `tests_template/` と `scratch/` の取捨選択

- **`tests_template/` は既存案件リポジトリへ取り込まない**: `tests_template/` は DADAProcess テンプレート本体のルート `README.md` とガイド記述を検査する保守専用スイートです。案件側でルート `README.md` を案件用へ書き換えていると失敗する原因になるため、既存案件へのコピー対象から除外します。
- **`scratch/` は取り込まない**: DADAProcess テンプレート自身のリンク検査用一時スクリプト群であるため、案件リポジトリへ持ち込まないでください。

---

## 5. AI エージェントへ依頼する際の指示例

```text
../DADAProcess_new/（新版 DADAProcess フォルダ）から、この案件リポジトリへ DADA プロセスをアップグレードしてください。

【厳守事項】
1. 作業前に作業ブランチ（chore/upgrade-dada）を切るか現在の作業ブランチ上で実施し、main へ直接コミットしない。
2. docs/guidelines/upgrade_guide.md の「2. 上書き対象ファイル群」のみを取り込み、「3. 案件保護対象リスト」（ルート README.md / LICENSE / docs/artifacts / docs/manual / docs/dist / 案件コード・独自スキル・独自テスト）は一切変更しない。
3. tests_template/ と scratch/ は取り込まない。
4. 取り込み後、検証コマンド 4 本を実行して結果を報告する。
```

---

## 6. 組み込み後の検証コマンド（全終了コード 0 を確認）

アップグレード完了後、作業ブランチ上で以下の 4 本を順に実行し、すべて終了コード `0`・失敗 0・スキップ 0 で通過することを確認してください。

```bash
# 1. 案件テスト＋DADA 共通ツールテストの全件回帰（ルート README 置換後でも完走）
python -m unittest discover -s tests

# 2. 開発文書・コード・キャッシュ・報告書整合の統合機械検証
python tools/dada_verify.py --phase 4 --summary

# 3. エージェント定義（スキル・コマンド整合・UNIT パス）の機械検証
python tools/agent_def_check.py all --summary

# 4. ワークスペース憲法サイズ・読込削減率ベンチマークの検証
python tools/dada_benchmark.py --summary
```

※ 必要に応じて `python tools/package_release.py --root . --dry-run` を実行し、`.git` や開発用資産が配布 ZIP へ混入しないことも併せて確認してください。
