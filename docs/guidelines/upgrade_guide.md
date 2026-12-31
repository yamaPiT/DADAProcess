<!-- UNIT-013 (既存: UNIT-014 / UNIT-004) / REQ-007, REQ-005, REQ-006 | v7.3.2: UNIT-009 (REQ-003) | v7.3.3: UNIT-007 (REQ-002, REQ-005, REQ-010) | v7.3.4: UNIT-007 (REQ-006) | v7.3.5: UNIT-009 (REQ-008) | v7.3.6: UNIT-017 (REQ-016), UNIT-021 (REQ-020) -->

# 既存案件リポジトリ向け DADA アップグレードガイド

本ガイドは、すでに開発が進行中または完了済みの既存案件リポジトリへ、新しい版の DADA プロセスを取り込む際の安全な差分適用手順を定めます。アップグレードの実行および運用チェックリスト・手順回答時は、応答冒頭に思考過程 3 項目（**①現在地 ②判断の根拠 ③次の一手**）を明示してください。

**目的別ジャンプ目次**

| やりたいこと | 読むべき章 |
| :--- | :--- |
| AI へアップグレードを依頼する（`dada_upgrade.py` 含む） | 第 1 章 |
| `.gitignore` の推奨 10 項目を確認・追記する | 第 2 章 |
| 事前準備・上書き対象（19 ツール）・保護対象・除外フォルダを確認する | 第 3〜6 章 |
| 導入先案件向け／本体保守向けの検証・`tests/app/` 移行・`TM101` 追従 | 第 7 章 |
| 他ツール（Codex / Claude Code / Grok Build / Copilot）追従手順 | 第 8 章 |

利用者が実際に行う作業は **第 1 章（AI への依頼）** と **第 2 章（`.gitignore` の最終確認）** の 2 つだけです（手作業で 1 ファイルずつ差し替える必要はありません → [1. AI エージェントへ依頼する際の指示例](#ai-upgrade-prompt)）。

**第 3 章〜第 8 章** は、第 1 章の指示を受けた AI エージェントが内部で実行する処理ルール、他ツール利用時の追従手順、および判定基準の解説です。

---

<a id="ai-upgrade-prompt"></a>
## 1. AI エージェントへ依頼する際の指示例（利用者が実施）

### 1.1 指示例 1（推奨：GitHub URL を渡して直接アップグレード）

```text
https://github.com/yamaPiT/DADAProcess.git の最新版から、この案件リポジトリへ DADA プロセスを安全にアップグレードしてください。

【厳守事項】
1. 作業前に作業ブランチ（chore/upgrade-dada）を切るか現在の作業ブランチ上で実施し、main へ直接コミットしない。
2. https://github.com/yamaPiT/DADAProcess.git を一時フォルダ（Worktree・サンドボックス環境では親ディレクトリが参照不能になるため、ツール所定のスクラッチ領域または OS 一時ディレクトリを使用。完了後削除）へ `git clone --depth 1` で取得する。
3. まず新版側の `python -B <一時フォルダ>/tools/dada_upgrade.py --from <一時フォルダ> --to . --dry-run` を実行し、非破壊ドライラン差分（保護対象拒否・独自追記ガード・stale file）を報告する。
4. 問題なければ `--apply --sync-gitignore` で「4. 上書き対象ファイル群」と `.gitignore` 推奨 10 項目のみ安全適用する（`coding_guidelines.md` 等に独自追記がある場合は `--force` せず差分マージを確認する）。「5. 案件保護対象リスト」は変更せず、`tests_template/` と `scratch/` も取り込まない。
5. 一時フォルダを削除後、`PYTHONDONTWRITEBYTECODE=1` と `python -B` を併用して「7.1 導入先案件向け検証」（`dada_verify.py --version`・`setup_adapter.py check`・`tests/app`・`dada_verify.py --phase 4`・`agent_def_check.py all --skills-only`・`dada_benchmark.py`。`TM101` 運用時は `dada_sync.py tm101 --check` も）を実行して結果を報告する。他ツール利用時は第 8 章の追従手順も実施する。
```

> ※ サンドボックス環境で外部通信の確認が出た場合は 1 回許可してください。社内ネットワーク制限やオフライン環境で GitHub から取得できない場合は、事前に別フォルダへ取得して以下の **指示例 2** を使用してください。

### 1.2 指示例 2（オフライン／手元フォルダ指定版）

```text
../DADAProcess_new/（新版 DADAProcess フォルダ）から、この案件リポジトリへ DADA プロセスを安全にアップグレードしてください。

【厳守事項】
1. 作業前に作業ブランチ（chore/upgrade-dada）を切るか現在の作業ブランチ上で実施し、main へ直接コミットしない。
2. まず新版側の `python -B ../DADAProcess_new/tools/dada_upgrade.py --from ../DADAProcess_new --to . --dry-run` を実行し、保護対象拒否・独自追記ガード・stale file を報告する。
3. 問題なければ `--apply --sync-gitignore` で「4. 上書き対象ファイル群」と `.gitignore` 推奨 10 項目のみ安全適用する（独自追記は `--force` せず差分マージ確認）。「5. 案件保護対象リスト」は変更せず、`tests_template/` と `scratch/` も取り込まない。
4. `PYTHONDONTWRITEBYTECODE=1` と `python -B` を併用して「7.1 導入先案件向け検証」（`TM101` 運用時は `dada_sync.py tm101 --check` も。他ツール利用時は第 8 章の追従手順も）を実行して結果を報告する。
```

---

## 2. 案件側 `.gitignore` の確認・追記手順（必須・利用者が最終確認）

既存案件の `.gitignore` は保護対象のため、AI が新版の `.gitignore` で自動上書きすることはありません。第 1 章の作業完了後、案件側 `.gitignore` に以下の **10 項目（機械生成物 6＋隔離・作業 3＋配布 ZIP 1）** が含まれているか利用者自身でも確認し、不足があれば追記してください（`python -B tools/dada_upgrade.py --from <新版> --to . --apply --sync-gitignore` で非破壊追記もできます）。

対象は機械生成物 6 項目・隔離・作業領域 3 項目・配布 ZIP 出力先 1 項目の **計 10 項目（機械生成物 6＋隔離・作業 3＋配布 ZIP 1）** です。追記することで、`docs/process/.verify_cache.json` や `work_private/` が `git status` の未追跡ファイルへ混入するのを防げます。

```gitignore
# DADA 機械チェックの生成物（毎回再生成されるため履歴管理しない）
docs/process/check_report.md
docs/process/agent_def_check_report.md
docs/process/phase4_evidence.json
docs/process/change_packet.md
docs/process/.style_snapshots/
docs/process/.verify_cache.json

# 実案件検証・個人情報隔離領域・評価作業一時領域
work_private/
docs/target/private/
eval_work/

# 配布 ZIP 出力先（※先頭スラッシュ必須。dist/ と書くと docs/dist/ まで無視される）
/dist/
```

> [!WARNING]
> **`.gitignore` には必ず先頭スラッシュ付きの `/dist/` を指定してください。**
> 先頭スラッシュなしの `dist/` と書くと、`docs/dist/`（`README_DIST.md`・`LICENSE_DIST.txt`・`manual.pdf`・`release_config.json` 等）まで丸ごと Git 無視され、CI 上で配布資産が欠落します（`setup_adapter.py check` および `package_release.py` が検知します）。

---

> ここから下の **第 3 章〜第 8 章** は、**第 1 章の指示を受けた AI エージェントが内部で実施する手順・判定基準の解説** です（手作業で確認・適用したい場合のリファレンスも兼ねます）。

## 3. 解説：事前準備（AI が最初に確認すること）

1. **作業ブランチまたは Worktree の作成**: いきなり `main` ブランチへ上書きせず、必ず作業用ブランチ（例: `chore/upgrade-dada-v730`）または Antigravity App の「Work in a New Worktree」を作成して作業します。
2. **現状のクリーン確認**: `git status` で未コミットの変更や未追跡ファイルが残っていない状態にしてから開始します。
3. **新版 DADAProcess の参照方法（GitHub URL 直指定を推奨）**: AI エージェントへ GitHub の URL（`https://github.com/yamaPiT/DADAProcess.git`）をそのまま渡し、一時フォルダへ `git clone --depth 1` してから必要ファイルだけを取り込ませます。Worktree＋標準サンドボックス環境ではワークスペース親ディレクトリや `.git/worktrees/` 参照先が制限されて `git status` / `git diff` が失敗する場合があるため、一時クローン先はツール所定のスクラッチ領域または OS 一時ディレクトリ（完了後削除）とし、差分検証は `.regression_baseline.json` フォールバックまたはメインリポジトリ側（`git -C <main-repo>`）で操作します。ネットワーク制限・オフライン環境で GitHub に接続できない場合のみ、別フォルダへ事前取得したローカル版（例: `../DADAProcess_new/`）を指定します。
4. **オフライン環境・従来型プログラム案件での運用目安（v7.3.4）**:
   - サンドボックス等で外部通信が遮断されている場合は、`dada_verify.py` / `asdoq_lint.py` へ `--decision off` を明示すると不要な HTTP 403 警告を防げます。
   - 従来型プログラム案件で `agent_def_check.py` を単体実行する場合は `--skills-only`（または `dada_verify.py --target program`）を指定すると、`SW205`/`SWP6` のエージェント専用欄不在による不要な Mid 警告を防げます。

---

## 4. 解説：上書き対象ファイル群（DADA プロセス本体資産）

AI エージェントは、新版 DADAProcess から以下の DADA 本体資産のみを取り込み、既存ファイルがある場合は上書きします（案件独自ファイルと名前が衝突しないファイル群のみ）。

| カテゴリ | 上書き対象パス | 補足・注意点 |
| :--- | :--- | :--- |
| **ワークスペース憲法・版数正本** | `.agents/AGENTS.md`, `.agents/DADA_VERSION` | 憲法は 12,288 bytes 以下の正本ルール（案件固有追記がある場合はマージ確認）。`.agents/DADA_VERSION` は導入版数正本（`python -B tools/dada_verify.py --version` で確認可能） |
| **DADA 標準スキル 17 本** | `.agents/skills/architect/`, `architecture-reviewer/`, `asdoq-reviewer/`, `code-reviewer/`, `context-reset/`, `context7-mcp/`, `dada-check/`, `dada-process/`, `document-writer/`, `JP-Humanizer/`, `office-document/`, `programmer/`, `requirements-engineer/`, `requirements-reviewer/`, `test-engineer/`, `test-reviewer/`, `unit-test-generator/` | 案件独自スキル（`.agents/skills/<案件スキル>/`）には触れない |
| **DADA 標準ツール 19 ファイル** | `tools/agent_def_check.py`, `tools/asdoq_dictionary.json`, `tools/asdoq_lint.py`, `tools/dada_benchmark.py`, `tools/dada_check.py`, `tools/dada_impact.py`, `tools/dada_metrics.py`, `tools/dada_regression.py`, `tools/dada_sync.py`, `tools/dada_upgrade.py`, `tools/dada_verify.py`, `tools/eval_harness.py`, `tools/export_skillset.py`, `tools/office_io.py`, `tools/package_release.py`, `tools/release_audit.py`, `tools/setup_adapter.py`, `tools/style_check.py`, `tools/README.md` | 案件独自ツール（`tools/<独自スクリプト>.py`）には触れない |
| **ガイドライン・テンプレート・例** | `docs/guidelines/`, `docs/templates/`, `docs/examples/` | 全体設計・配布標準・他ツール導入ガイド（`docs/guidelines/dada_architecture_overview.md`, `docs/guidelines/agent_distribution_guide.md`, `docs/guidelines/multi_tool_setup_guide.md`）、`docs/templates/TM101_トレーサビリティマトリクス.md`、および `docs/templates/dist/` の配布テンプレート一式（`workflows/release.yml`, `workflows/pages.yml`, `site/index.html`, `USER_MANUAL_TEMPLATE.md`, `release_config.example.json`, `README.md`）を含む。`docs/guidelines/coding_guidelines.md` に言語固有規約を追記済みの場合は差分マージする |
| **安全アップグレード CLI（v7.3.6 追補）** | `tools/dada_upgrade.py` | 既定は非破壊ドライラン（`--dry-run`）。`--apply` 指定時のみ非保護ファイルを更新し、`PROTECTED_PREFIXES`（`docs/process/phase5_evaluation_guide.md` 例外許可）への書込を物理拒否する。`__pycache__`/`.pyc` 除外、独自追記スキップ警告（`--force` のみ上書き）、stale file 非削除レポート、`--sync-gitignore` に対応 |
| **DADA 共通自動テスト（導入先非コピー原則 / v7.3.6）** | （導入先案件には原則コピーせず、一時クローン側で検証する。同居が必要な場合のみ `tests/test_v736_improvements.py`・`tests/test_v736_followup.py` 含む 24 本を隔離管理） | 案件固有テストは `tests/app/` 等へ配置し、`python -B -m unittest discover -s tests/app` を単一リグレッションコマンドとする（Issue #8） |

---

## 5. 解説：案件保護対象リスト（上書き・削除禁止）

以下のファイル・ディレクトリは **案件固有の資産** であるため、AI エージェントは DADA アップグレード時に絶対に上書き・削除しません。

| 保護対象パス | 理由・扱い |
| :--- | :--- |
| ルート `README.md` / `LICENSE` | 案件プロジェクト固有の案内・ライセンス文書（DADA 本体の `README.md` で上書きしない） |
| `src/` 配下の案件ソースコード全般 | 開発済みのプログラム資産 |
| `.agents/skills/<案件スキル>/` | 案件で作成した独自スキル・ルール |
| `AGENTS.md` / `CLAUDE.md` / `.cursor/rules/dada.mdc` / `.github/copilot-instructions.md` | 他ツール入口ファイルに案件固有追記がある場合は無断上書き禁止（第 8 章の互換確認・人間承認後のみ `--force` 再同期） |
| `tools/<案件独自スクリプト>.py` | 案件専用の補助ツール |
| `tests/app/`・`tests/test_<案件名>.py` | 案件固有の自動テスト一式（導入先では `tests/app/` 分離を推奨） |
| `docs/artifacts/`（`SW105`, `SWP6`, `SW205`, `REV101_*`, `BUG101`, `TM101`, `office/`） | 案件の開発仕様・テスト報告・レビュー履歴 |
| `docs/manual/` | 案件利用マニュアル・業務手順書 |
| `docs/dist/`（`README_DIST.md`, `LICENSE_DIST.txt`, `AGENTS_DIST.md`, `CLAUDE_DIST.md`, `cursor_rules.mdc`, `release_config.json`） | エンドユーザー配布用の確定済み案内・設定一式 |
| `.env.local` / `.env` / 顧客データ | 環境固有の API キー・機密データ（`.gitignore` 管理外含む） |
| `docs/process/`（`last_phase_summary.md`, `impl_progress.md`, `eval_report.md`, `autoloop_log.md`, `.regression_baseline.json`） | 案件の進捗・評価・ベースライン記録 |

---

## 6. 解説：`tests_template/` と `scratch/` の取捨選択（取り込まないフォルダ）

- **`tests_template/` は既存案件リポジトリへ取り込まない**: `tests_template/` は DADAProcess テンプレート本体のルート `README.md` とガイド記述を検査する保守専用スイートです。案件側でルート `README.md` を案件用へ書き換えていると失敗する原因になるため、既存案件へのコピー対象から除外します。
- **`scratch/` は取り込まない**: DADAProcess テンプレート自身のリンク検査用一時スクリプト群であるため、案件リポジトリへ持ち込まないでください。

---

## 7. 解説：組み込み後の検証コマンド（AI が最後に実行・全終了コード 0 を確認）

アップグレード完了後、AI エージェントは作業ブランチ上で **`PYTHONDONTWRITEBYTECODE=1` と `python -B` を併用**し、対象区分に応じた検証を実行して全終了コード `0`・失敗 0・スキップ 0 を確認します。

### 7.1 導入先案件向け検証（標準・`tests/app/` 分離構成）

導入先案件では DADA 本体テストを案件 `tests/` へコピーせず（一時クローン側で検証）、案件テストは `tests/app/` で実行します。従来型プログラム案件では `--skills-only` を付けて不要なエージェント専用警告を防ぎます。

```powershell
# PowerShell: 環境変数と -B を併用する（導入先案件向け）
$env:PYTHONDONTWRITEBYTECODE="1"
python -B tools/dada_verify.py --version
python -B tools/setup_adapter.py check --root . --summary
python -B -m unittest discover -s tests/app
python -B tools/dada_verify.py --phase 4 --summary
python -B tools/agent_def_check.py all --skills-only --summary
python -B tools/dada_benchmark.py --summary
```

```bash
# bash: 環境変数と -B を併用する（導入先案件向け）
export PYTHONDONTWRITEBYTECODE=1
python -B tools/dada_verify.py --version
python -B tools/setup_adapter.py check --root . --summary
python -B -m unittest discover -s tests/app
python -B tools/dada_verify.py --phase 4 --summary
python -B tools/agent_def_check.py all --skills-only --summary
python -B tools/dada_benchmark.py --summary
```

- **安全アップグレード CLI による事前ドライラン／適用**:
  ```bash
  python -B tools/dada_upgrade.py --from <新版DADAパス> --to . --dry-run --summary
  python -B tools/dada_upgrade.py --from <新版DADAパス> --to . --apply --sync-gitignore --summary
  ```
- **`tests/ → tests/app/` 移行チェックリスト（既存同居案件向け）**:
  - [ ] 移動したテストコード内の `__file__` 相対パス（階層が 1 段深くなるため `parents[1]` → `parents[2]` 等）を確認・修正したか
  - [ ] `src/` 構成の場合、`PYTHONPATH=src` 設定（または `dada_verify.py --emit-evidence` 自動付与）で import が通るか
  - [ ] `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md` およびルート `README.md` のテストパス・実行コマンド表記を更新したか
  - [ ] 移行・検証完了後に `python -B tools/dada_regression.py snapshot --version <X.Y> --summary` でベースラインを更新したか
- **`TM101` の `dada_sync.py` 追従案内**:
  - 既存の `docs/artifacts/TM101_トレーサビリティマトリクス.md` に `Phase 5連携` 列や備考内 `H-XX` を持つ案件では、まず差分検査とドライランを実行して保護引き継ぎを確認してから同期します。
  ```bash
  python -B tools/dada_sync.py tm101 --root . --check --summary
  python -B tools/dada_sync.py tm101 --root . --dry-run --summary
  ```

### 7.2 DADA 本体保守向け検証（DADAProcess リポジトリ自身）

DADAProcess 本体（およびテンプレート保守環境）では、`tests/` と `tests_template/` の双方を実行し、エージェント定義検査をフルモードで実行します。

```powershell
# PowerShell: DADA 本体保守向け
$env:PYTHONDONTWRITEBYTECODE="1"
python -B tools/dada_verify.py --version
python -B -m unittest discover -s tests
python -B -m unittest discover -s tests_template
python -B tools/dada_verify.py --phase 4 --summary
python -B tools/agent_def_check.py all --summary
python -B tools/dada_benchmark.py --summary
```

```bash
# bash: DADA 本体保守向け
export PYTHONDONTWRITEBYTECODE=1
python -B tools/dada_verify.py --version
python -B -m unittest discover -s tests
python -B -m unittest discover -s tests_template
python -B tools/dada_verify.py --phase 4 --summary
python -B tools/agent_def_check.py all --summary
python -B tools/dada_benchmark.py --summary
```

- **既存案件テスト内のダミー PII 対処**: 案件テスト内に PII 検知用の生ダミー電話番号等があると `release_audit.py` が違反検知します。対処は **(1) 文字列連結化**（例: `"090-" + "2222-3333"`）、または **(2) `docs/dist/audit_config.json` の `exclude_paths` 設定** のいずれかで行ってください。
- **Worktree 環境での履歴監査注意**: Worktree では `.git` 参照がワークスペース外を指すため、`release_audit.py --scope all` の履歴走査が `warning_unavailable` になります。通常クローンまたは CI 側で `--scope git-history` を実行して担保してください。

※ 配布パッケージの同梱除外を事前確認したい場合は `python -B tools/package_release.py --root . --dry-run` を実行し、`.git` や開発用資産・`.agents/DADA_VERSION` が配布 ZIP へ混入しないことも併せて確認します。

---

## 8. 解説：他ツール利用時のバージョンアップ追従手順（Codex / Claude Code / Grok Build / GitHub Copilot）

Codex・Claude Code・Grok Build・GitHub Copilot を併用している既存案件では、本体資産の取り込み後に以下の **4 手順** を順に実行します。入口ファイルと環境設定を安全に追従させる手順です（詳細仕様: [`docs/guidelines/multi_tool_setup_guide.md`](multi_tool_setup_guide.md)）。

1. **(1) DADA 本体ファイルの更新（v7.3.6 対応）**:
   第 4 章の上書き対象ファイル群（`.agents/AGENTS.md`、標準スキル 17 本、標準ツール 19 ファイル、`docs/guidelines/`・`docs/templates/`・`docs/examples/`。共通自動テストは一時クローン側で検証し導入先非コピー原則）を `tools/dada_upgrade.py`（既定ドライラン → `--apply --sync-gitignore`）等で取り込みます。第 5 章の案件保護対象および案件固有の追記がある入口ファイルは無断上書きしません。
2. **(2) 既存入口ファイルの互換性確認**:
   利用中の入口ファイル（`AGENTS.md` / `CLAUDE.md` / `.cursor/rules/dada.mdc` / `.github/copilot-instructions.md`）を確認します。正本（`.agents/AGENTS.md`・`.agents/skills/`）や最新ガイドへの参照、およびモデル配分・並列抑止ルールが最新仕様と整合しているか点検してください。
3. **(3) `setup_adapter.py check` 実行と必要時承認後の `--force` 再同期**:
   まず `python tools/setup_adapter.py check --root .`（要約時は `--summary`）を実行し、必須環境（Python 3.8+・Git・`.gitignore` 必須除外項目）および推奨環境（`janome`・`GEMINI_API_KEY`［生値非表示］）を診断します。入口ファイルを最新テンプレートへ同期する場合は、最初に `--force` を付けずに差分警告を確認し、**上書きが必要な場合のみ人間の明示的承認を得た後で** `--force` を付けて再同期します。
   ```bash
   # 1. 環境診断（必須項目欠落時は終了コード 1、APIキー生値は非表示）
   python tools/setup_adapter.py check --root .

   # 2. 既存入口ファイルの保護スキップと差分確認（--force なし）
   python tools/setup_adapter.py generate --root . --client auto

   # 3. 差分確認後に人間の明示承認を得た場合のみ上書き再同期
   python tools/setup_adapter.py generate --root . --client auto --force
   ```
4. **(4) 検証コマンド 4 本＋`release_audit.py` 確認**:
   第 7 章の検証コマンド（`PYTHONDONTWRITEBYTECODE=1` と `python -B` 併用）を実行します。あわせて個人情報・機密情報・キャッシュの混入有無を確認するため、以下の監査コマンドも実行し、全終了コード `0` を確認してください（Worktree 環境で `warning_unavailable` 時は通常クローンまたは CI 側で履歴監査を実施）。
   ```bash
   PYTHONDONTWRITEBYTECODE=1 python -B tools/release_audit.py --root . --scope all --summary
   ```
