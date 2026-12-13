<!-- UNIT-014 (既存: UNIT-004) / REQ-005, REQ-006 -->

# 既存案件リポジトリ向け DADA アップグレードガイド

本ガイドは、すでに開発が進行中または完了済みの既存案件リポジトリへ、新しい版の DADA プロセスを取り込む際の安全な差分適用手順を定めます。アップグレードの実行および運用チェックリスト・手順回答時は、応答冒頭に思考過程 3 項目（**①現在地 ②判断の根拠 ③次の一手**）を明示してください。

利用者が実際に行う作業は **第 1 章（AI エージェントへの依頼）** と **第 2 章（案件側 `.gitignore` の最終確認）** の 2 つだけです（手作業で 1 ファイルずつ差し替える必要はありません → [1. AI エージェントへ依頼する際の指示例](#ai-upgrade-prompt)）。**第 3 章〜第 7 章** は、第 1 章の指示を受けた AI エージェントが内部で実行する処理ルールと判定基準の解説です。

---

<a id="ai-upgrade-prompt"></a>
## 1. AI エージェントへ依頼する際の指示例（利用者が実施）

### 1.1 指示例A（推奨：GitHub URL を渡して直接アップグレード）

```text
https://github.com/yamaPiT/DADAProcess.git の最新版から、この案件リポジトリへ DADA プロセスをアップグレードしてください。

【厳守事項】
1. 作業前に作業ブランチ（chore/upgrade-dada）を切るか現在の作業ブランチ上で実施し、main へ直接コミットしない。
2. https://github.com/yamaPiT/DADAProcess.git を一時フォルダ（例: ../_dada_tmp_new）へ `git clone --depth 1` で取得し、docs/guidelines/upgrade_guide.md の「4. 上書き対象ファイル群」のみを取り込む。
3. 「5. 案件保護対象リスト」（ルート README.md / LICENSE / docs/artifacts / docs/manual / docs/dist / 案件コード・独自スキル・独自テスト）は一切変更しない。tests_template/ と scratch/ も取り込まない。
4. 取り込み後、一時フォルダを削除し、案件側 `.gitignore` の除外設定（4項目）を確認したうえで「7. 組み込み後の検証コマンド」4 本を実行して結果を報告する。
```

> ※ サンドボックス環境で外部通信の確認が出た場合は 1 回許可してください。社内ネットワーク制限やオフライン環境で GitHub から取得できない場合は、事前に別フォルダへ取得して以下の **指示例B** を使用してください。

### 1.2 指示例B（オフライン／手元フォルダ指定版）

```text
../DADAProcess_new/（新版 DADAProcess フォルダ）から、この案件リポジトリへ DADA プロセスをアップグレードしてください。

【厳守事項】
1. 作業前に作業ブランチ（chore/upgrade-dada）を切るか現在の作業ブランチ上で実施し、main へ直接コミットしない。
2. docs/guidelines/upgrade_guide.md の「4. 上書き対象ファイル群」のみを取り込み、「5. 案件保護対象リスト」（ルート README.md / LICENSE / docs/artifacts / docs/manual / docs/dist / 案件コード・独自スキル・独自テスト）は一切変更しない。
3. tests_template/ と scratch/ は取り込まない。
4. 取り込み後、案件側 `.gitignore` の除外設定を確認し、「7. 組み込み後の検証コマンド」4 本を実行して結果を報告する。
```

---

## 2. 案件側 `.gitignore` の確認・追記手順（必須・利用者が最終確認）

既存案件の `.gitignore` は保護対象のため、AI が新版の `.gitignore` で自動上書きすることはありません。第 1 章の作業完了後、案件側 `.gitignore` に以下の 4 項目（機械検証キャッシュ・一時出力）が含まれているか利用者自身でも確認し、不足があれば追記してください。これにより、`docs/process/.verify_cache.json` 等が `git status` の未追跡ファイルへ混入するのを防げます。

```gitignore
# DADA 機械チェックの生成物（毎回再生成されるため履歴管理しない）
docs/process/check_report.md
docs/process/agent_def_check_report.md
docs/process/.style_snapshots/
docs/process/.verify_cache.json
```

---

> ここから下の **第 3 章〜第 7 章** は、**第 1 章の指示を受けた AI エージェントが内部で実施する手順・判定基準の解説** です（手作業で確認・適用したい場合のリファレンスも兼ねます）。

## 3. 解説：事前準備（AI が最初に確認すること）

1. **作業ブランチまたは Worktree の作成**: いきなり `main` ブランチへ上書きせず、必ず作業用ブランチ（例: `chore/upgrade-dada-v725`）または Antigravity App の「Work in a New Worktree」を作成して作業します。
2. **現状のクリーン確認**: `git status` で未コミットの変更や未追跡ファイルが残っていない状態にしてから開始します。
3. **新版 DADAProcess の参照方法（GitHub URL 直指定を推奨）**: AI エージェントへ GitHub の URL（`https://github.com/yamaPiT/DADAProcess.git`）をそのまま渡し、一時フォルダへ `git clone --depth 1` してから必要ファイルだけを取り込ませます。ネットワーク制限・オフライン環境で GitHub に接続できない場合のみ、別フォルダへ事前取得したローカル版（例: `../DADAProcess_new/`）を指定します。

---

## 4. 解説：上書き対象ファイル群（DADA プロセス本体資産）

AI エージェントは、新版 DADAProcess から以下の DADA 本体資産のみを取り込み、既存ファイルがある場合は上書きします（案件独自ファイルと名前が衝突しないファイル群のみ）。

| カテゴリ | 上書き対象パス | 補足・注意点 |
| :--- | :--- | :--- |
| **ワークスペース憲法** | `.agents/AGENTS.md` | 12,288 bytes 以下の正本ルール。案件固有追記がある場合はマージ確認 |
| **DADA 標準スキル 17 本** | `.agents/skills/architect/`, `architecture-reviewer/`, `asdoq-reviewer/`, `code-reviewer/`, `context-reset/`, `context7-mcp/`, `dada-check/`, `dada-process/`, `document-writer/`, `JP-Humanizer/`, `office-document/`, `programmer/`, `requirements-engineer/`, `requirements-reviewer/`, `test-engineer/`, `test-reviewer/`, `unit-test-generator/` | 案件独自スキル（`.agents/skills/<案件スキル>/`）には触れない |
| **DADA 標準ツール 14 ファイル** | `tools/agent_def_check.py`, `tools/asdoq_dictionary.json`, `tools/asdoq_lint.py`, `tools/dada_benchmark.py`, `tools/dada_check.py`, `tools/dada_impact.py`, `tools/dada_metrics.py`, `tools/dada_regression.py`, `tools/dada_verify.py`, `tools/export_skillset.py`, `tools/office_io.py`, `tools/package_release.py`, `tools/style_check.py`, `tools/README.md` | 案件独自ツール（`tools/<独自スクリプト>.py`）には触れない |
| **ガイドライン・テンプレート・例** | `docs/guidelines/`, `docs/templates/`, `docs/examples/` | `docs/templates/dist/` の新規追加を含む。`docs/guidelines/coding_guidelines.md` に言語固有規約を追記済みの場合は差分マージする |
| **DADA 共通自動テスト** | `tests/test_agent_def_check.py`, `tests/test_dada_benchmark.py`, `tests/test_dada_check.py`, `tests/test_dada_impact.py`, `tests/test_dada_metrics.py`, `tests/test_dada_regression.py`, `tests/test_dada_verify.py`, `tests/test_export_skillset.py`, `tests/test_office_io_v723.py`, `tests/test_package_release.py`, `tests/test_v720_enhancements.py`, `tests/test_v721_enhancements.py`, `tests/test_v725_enhancements.py` | 案件独自テスト（例: `tests/test_<案件名>.py`）はそのまま維持する |

---

## 5. 解説：案件保護対象リスト（上書き・削除禁止）

以下のファイル・ディレクトリは **案件固有の資産** であるため、AI エージェントは DADA アップグレード時に絶対へ上書き・削除しません。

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

## 6. 解説：`tests_template/` と `scratch/` の取捨選択（取り込まないフォルダ）

- **`tests_template/` は既存案件リポジトリへ取り込まない**: `tests_template/` は DADAProcess テンプレート本体のルート `README.md` とガイド記述を検査する保守専用スイートです。案件側でルート `README.md` を案件用へ書き換えていると失敗する原因になるため、既存案件へのコピー対象から除外します。
- **`scratch/` は取り込まない**: DADAProcess テンプレート自身のリンク検査用一時スクリプト群であるため、案件リポジトリへ持ち込まないでください。

---

## 7. 解説：組み込み後の検証コマンド（AI が最後に実行・全終了コード 0 を確認）

アップグレード完了後、AI エージェントは作業ブランチ上で以下の 4 本を順に実行し、すべて終了コード `0`・失敗 0・スキップ 0 で通過することを確認します。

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

※ 必要に応じて `python tools/package_release.py --root . --dry-run` を実行し、`.git` や開発用資産が配布 ZIP へ混入しないことも併せて確認します。
