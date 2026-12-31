<!-- UNIT-014 (既存: UNIT-016) / REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007 | v7.3.2: UNIT-009 (REQ-008) | v7.3.3: UNIT-009 (REQ-003, REQ-004, REQ-005, REQ-007, REQ-009) | v7.3.4: UNIT-008 (REQ-006) | v7.3.5: UNIT-001〜UNIT-005 (REQ-001, REQ-003, REQ-004, REQ-007, REQ-008) | v7.3.6: UNIT-010〜UNIT-014 (REQ-009〜REQ-013), UNIT-017〜UNIT-022 (REQ-016〜REQ-021) -->
# tools（決定論的検証・評価・監査・回帰・変換ツール群）

`tools/` には、DADAプロセスの開発文書・ソースコード・エージェント定義・改訂影響・配布パッケージ・Office文書を**決定論的に検証・評価・監査・計測・変換**するスクリプトを配置しています。

**すべて Python 3.8 以降の標準ライブラリのみで基本動作します**（API キー未設定時および `--decision off` / 互換 `--decision1 off` 抑止時は外部通信なし）。`janome`・Office入出力用ライブラリ・`GEMINI_API_KEY`（既定 `--decision auto` / `--decision1 auto` で **`gemini-decision-2`** を自動有効化、課金切れ・利用不可時はローカルへ自動切替）は任意拡張です。

| 終了コード | 意味 |
| :---: | :--- |
| `0` | 合格（High 指摘なし・基準達成・保護スキップ正常完了） |
| `1` | 要対応（High 指摘あり・基準未達・デグレード/違反検出・必須環境欠落） |
| `2` | 実行エラー（ファイル不在・引数不正・破損データ・APIキー必須時未設定） |

## ツール一覧

| ツール | 対象・役割 | 主な使用場面 |
| :--- | :--- | :--- |
| `dada_verify.py` | 統合機械検証（ID整合・文書リント・エージェント定義・ASDoQ辞書・AI-Slop・改訂回帰・Phase 4 報告書を一括実行） | 各 Phase ゲート前・執筆後の検証（最優先） |
| `dada_check.py` | ID照合・曖昧語/空欄走査・コード対応・帳票残件・SWP6報告書検証 | 個別検査および Phase 4 ゲート前（`report`） |
| `agent_def_check.py` | エージェント定義の frontmatter・リンク切れ・コマンド引数整合・UNITパス・`eval_report.md` 検証 | 開発対象がエージェント定義のとき |
| `eval_harness.py` | エージェント定義の複数回試行評価ハーネス（`eval_logs/`・`eval_work/` 分離・レジューム・`decision2_first` 1次採点・`eval_report.md` 出力） | Phase 4 のエージェント定義評価 |
| `release_audit.py` | 配布・公開前の個人情報・個人ホームパス・機密ファイル・キャッシュ・未署名スクリプト走査 | Private → Public 切替前・配布 ZIP 生成前 |
| `setup_adapter.py` | 他ツール（Codex / Claude Code / Grok Build / Copilot）向けの薄い入口ファイル生成と必須・推奨環境診断 | 他ツール初期設定・バージョンアップ追従 |
| `dada_metrics.py` | フェーズごとの経過秒数・コスト指標の記録（`start` / `end`）および区分間比較（`report`） | フェーズ所要時間の計測・改訂効果比較 |
| `dada_impact.py` | `SW105`↔`SW205`↔`SWP6`↔実装の双方向推移閉包解析・凍結範囲変更違反検知・`change_packet.md` 出力（`extract --packet`） | マイナ改訂の開始時・ファイル編集後の境界検査 |
| `dada_sync.py` | `SW105` / `SW205` / `SWP6` から `TM101`（6 列構成・備考先頭マーカー＋手動注記/`Phase 5連携`/`H-XX` 保護マージ・`--changed-ids` 旧版数警告）を決定論的に自動生成・差分検査（`tm101 --check`） | マイナ改訂・Phase 4 完了時の `TM101` 同期 |
| `dada_upgrade.py` | 既存案件リポジトリへ安全に DADA 資産を取り込む非破壊アップグレード CLI（既定ドライラン・保護対象書込拒否・`__pycache__` 除外・独自追記スキップ警告・stale file 提示・`--sync-gitignore`） | 既存案件への新版 DADA 反映 |
| `dada_regression.py` | 前版ベースライン比較による文書デグレード・欠番再利用・テスト数減退/`Carry-over` 検査 | 改訂版リリース（`snapshot`）と改訂時回帰検証 |
| `dada_benchmark.py` | 憲法サイズ・読込バイト数・CLI回数の7指標検証、および v7.0 vs v7.1.0 改訂ベンチマーク比較 | プロセス資産の軽量性・改訂削減率の監査 |
| `asdoq_lint.py` + `asdoq_dictionary.json` | 拡張違反例辞書86件・日本語形態素解析・図表規則・構造抽出・`gemini-decision-2`（任意・互換 `gemini-decision-1`）連携 | ASDoQ文書レビュー Step 1（単体・DADA共用） |
| `style_check.py` | 日本語 AI-Slop 検出（`lint`）・推敲前後の意味保持検証（`snapshot` / `verify`） | 文書執筆・推敲の前後 |
| `office_io.py` | Office文書・PDF（`.docx` / `.xlsx` / `.pptx` / `.pdf`）と Markdown の相互変換・差分反映 | Office形式入出力・単体編集 |
| `export_skillset.py` | 4種のスキルセット（`dada-core` / `office-suite` / `jp-humanizer` / `asdoq-reviewer`）の切り出し | 他プロジェクトへの単体機能移植 |
| `package_release.py` | DADA 開発資産・Worktree `.git` ファイルを除外し、配布 ZIP・固定名 ZIP・PDF 必須・未署名阻止・安全監査連携を実行 | 開発成果の配布パッケージ作成 |

> [!IMPORTANT]
> LLM に全IDの照合や網羅走査を任せると「取りこぼし」「虚偽の完了報告」「トークン浪費」が起きます。**機械的に確定する検査は必ずスクリプトへ委譲し、AI は仕様の妥当性や設計判断に思考を集中させます。**

---

## dada_verify.py（統合機械検証 CLI）

1 回のコマンド実行で `dada_check`・`agent_def_check`・`asdoq_lint`・`style_check`・（ベースライン存在時）`dada_impact` / `dada_regression` を連結実行します。

- **Decision 2 連携（既定 `auto`）**: `--decision`（後方互換 `--decision1`）の既定値は **`auto`**、使用モデル `--decision-model` の既定値は **`gemini-decision-2`**（互換 `gemini-decision-1` 指定可）です。`GEMINI_API_KEY` 未設定・課金切れ・通信障害時は停止せずローカル判定（第 2 段）と fail-open 保持（第 3 段）へ自動切替します。明示抑止時は `--decision off` / `--decision1 off` を指定します。
- **`--phase 4` 時の `report` と `SWP6` 文章品質の既定包含**: `--phase 4` 指定時は `--input` 省略時も `SWP6` 5〜6 章（`dada_check.py report` 相当）および `SWP6` 文章品質検査（`asdoq_lint` / `style_check`）を既定で統合検証します。除外したい場合のみ `--skip-report` を指定します（`--include-report` は Phase 4 以外での後方互換用）。
- **版数確認（`--version`）と `--changed-ids auto`**: `--version` で `.agents/DADA_VERSION` の導入版数を `DADAProcess v<version>` 形式で表示します（不在・空時は `unknown`）。マイナ改訂時に `--changed-ids auto` を指定すると、`docs/process/last_phase_summary.md` の単一行 `変更セット:`（太字許容・範囲非展開）から `REQ-ID` / `UNIT-ID` を抽出し、明示 ID と重複排除マージして展開します（不在または有効 ID 0 件時は終了コード `2`）。
- **`--target` 誤指定案内と `--input` / `--file` 共通化**: `--target` は `auto` / `program` / `agent` を受け付けます。誤ってファイルパスを `--target` に渡した場合は、`--input` の使用を案内して終了コード `2` を返します。単一ファイル指定は `--input` または共通エイリアス `--file` を使います。
- **キャッシュと差分フォーカス**: `docs/process/.verify_cache.json` の SHA-256 キャッシュ（`slice_decision_cache` 複合キー・v7.3.5 文書単位部分キャッシュ `doc_verify_cache` 含む）は既定 ON です（強制再検証は `--no-cache`、`--reuse-cache` 後方互換維持）。`--changed-ids` と `--focus-changed` の同時指定時は変更行範囲外の Layer 1 API 送信をスキップし、`--auto-snapshot` 指定時は単一文書 `High=0` 時にスナップショットを自動更新します。`--pre-review`（既定 OFF）を指定すると、独立レビュー前の `解決済（再確認待ち）` の High のみを `要確認` 扱いとし `mode=pre-review` を明記します（`対応中`/`未対応`/`Open` は `High` 停止維持）。記入済み `TM101` が実在する場合は `--phase 2/3/4/all` へ自動連動します。`--changed-ids` と `--focus-changed` で改訂範囲の指摘を優先表示でき、Major 全面リベース時は **`--scale major`** または **`--changed-ids all`** で凍結改変 High を抑止しつつ ID 欠落・省略・テスト減退のみ検査できます。

- **v7.3.6 拡張オプション（プリフライト・403 短期 TTL・証拠バンドル）**:
  - `--refresh-snapshot`: 仕様・指摘修正時に `--input` 指定文書の意味スナップショットを `verify` 前に更新します（`--input` 未指定時はスキップ注記）。
  - `decision_fallback` 短期 TTL キャッシュ（既定 `3600` 秒）: HTTP 403 等の通信不可状態を `.verify_cache.json` へ記録し、`--decision auto` 時は `--no-cache` でも再通信を抑止します（再試行は `--retry-decision` または `--decision on`）。
  - `--forbid-terms <語句,...>` / 表キャプション空白検出: 文書（および Phase 4 変更ソース）の禁止語残存を `High`（`FORBID-TERM`）、表キャプション不要空白揺れを `Mid` で検出します。
  - `--emit-evidence` / `--test-cmd <cmd>` / `--verify-evidence`: Phase 4 証拠バンドル（`docs/process/phase4_evidence.json`：テスト結果・SHA-256 マニフェスト・凍結差分要約・静的監査・`swp6_reconcile`）の出力と改ざん・突合検証を行います（子プロセスへ `PYTHONDONTWRITEBYTECODE=1` を伝播）。`--test-cmd` 未指定時は `tests/app/` 存在かつ `tests/test_*.py` 0 件で `-s tests/app` を自動選択し、`src/` 存在時は `PYTHONPATH` 先頭へ付与します。失敗または 0 件時は `test_result["warning"]` と `EVIDENCE-EMIT: WARN` を記録し、`--verify-evidence` は exit `1`（`NG`）で停止します。

```bash
# 基本実行（既定 --decision auto・--decision-model gemini-decision-2・--target auto・キャッシュ ON）
python tools/dada_verify.py --phase 1 --target auto --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105

# 仕様修正時のスナップショット更新・禁止語検査（--decision off で外部通信抑止）
python -B tools/dada_verify.py --phase 1 --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --refresh-snapshot --forbid-terms "旧用語A,旧用語B" --decision off

# Phase 4（SWP6 5〜6章 report を既定包含）・証拠バンドル生成・整合確認
python -B tools/dada_verify.py --phase 4 --no-cache --decision off --emit-evidence --test-cmd "python -B -m unittest discover -s tests" --summary
python -B tools/dada_verify.py --verify-evidence --summary

# Phase 4 で報告書検証を明示除外する場合
python tools/dada_verify.py --phase 4 --skip-report --summary --decision1 off

# マイナ改訂時：変更ID（カンマ区切り可）の影響自動展開＋指摘優先表示
python tools/dada_verify.py --phase 2 --file docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md --profile swp6 --changed-ids REQ-002,TC-002 --focus-changed
```

---

## dada_check.py（基本機械チェッカ）

開発文書とソースコードの整合性を個別または一括で検査します。結果は `docs/process/check_report.md` に保存します（`--no-report` で抑止）。

> [!NOTE]
> **`--input` / `--file` / `--target` の適用対象外である理由（`TC-036`）**: `dada_check.py` は単一ファイルではなく、`SW105`・`SWP6`・`SW205`・`REV101`・`BUG101`・ソースツリー・テストコード一式の横断照合を行います。そのため、入力指定にはリポジトリルート指定の **`--root <path>`** を採用しており、単一ファイル向けオプションである `--input` / `--file` / `--target` の適用対象外としています。

- **v7.3.6 フェーズ認識・追補集計・未完了時制/状態検査**: `--phase {1,2,3,4,all}`（既定 `all`、`report` 未指定時は `last_phase_summary.md` の `## 次フェーズ` 優先参照）により、Phase 1〜3 での未到達フェーズ照合（Phase 2 の未同期 `TM101` 含む）・解決済 `TBD`・`SWP6` 5〜6 章空欄・表ヘッダ括弧の誤検知を抑止します。また `status` は `R-ADD` / `REV-ADD` / `B-ADD` / `BUG-ADD`（新 7 列表・旧 6 列表）も集計し、Phase 4 `report` は `SWP6` 全体（5 除外ガード）・`TM101`・状態ファイル（`impl_progress.md` / `last_phase_summary.md`）の未完了時制 8 語および非実在パス残存を `Mid` で検出します。

```bash
python tools/dada_check.py all --summary        # trace / lint / code / status の一括実行（report 除く）
python tools/dada_check.py trace --phase 2      # フェーズ境界を認識した対応照合（3者照合は phase 3/4/all）
python tools/dada_check.py lint --phase 2       # 規範文の曖昧語・指示語・TBD解消計画・表空欄・標準目次検査
python tools/dada_check.py code                 # UNIT実装・自動区分テストコード（tests/app/再帰含む）の有無・改ざん検査
python tools/dada_check.py status --open-only   # REV101 / BUG101（R-ADD/B-ADD含む）の未解決行のみ抽出
python tools/dada_check.py report --phase 4     # SWP6 5〜6章の完成度・Carry-over正当性・未実施文言検証
```

---

## eval_harness.py（多試行評価ハーネス）

エージェント定義の複数回試行評価を標準ライブラリのみで実行します。採点済みログ `eval_logs/` と生応答・作業領域 `eval_work/` を物理分離し、`--skip-existing` によるレジューム実行と局所リトライ（`FAIL (harness_error)` 記録）に対応しています。16,000 文字超応答のファイル参照自動切替、`decision2_first` 1 次採点（`>= 0.85` 合格 / `<= 0.15` 不合格 / 中間帯は上位 LLM Judge 委譲）、`--strip-markdown`（およびケース定義キー `strip_markdown`）による Markdown インライン装飾許容照合、および再集計時の既存 `## 未達への対応記録` 非破壊保持（重複なし追記）も行います。

- **終了コード**: `0` = 全ケース閾値達成 / `1` = 閾値未達・最低基準またはベースライン緩和違反・`eval_logs/` 混入 / `2` = 引数不正・分離違反・定義 JSON 不正

```bash
# 既定 decision2_first モードで評価実行し、レジュームおよび eval_report.md 更新を行う
python tools/eval_harness.py --cases docs/process/eval_cases.json --skip-existing --judge-mode decision2_first --summary

# 全試行を ev_batch モードで実行し、ベースライン緩和検査を有効にする
python tools/eval_harness.py --cases docs/process/eval_cases.json --baseline docs/process/eval_baseline.json --judge-mode ev_batch
```

---

## release_audit.py（安全・個人情報・機密監査 CLI）

配布・公開前のリポジトリと成果物を対象に、混入リスクのあるファイルを一括走査します。対象は個人ホーム絶対パス 3 種（`C:\Users\<実名>` / `/Users/<実名>` / `/home/<実名>`）と個人情報候補（電話番号・メール・12/13 桁連続番号）です。加えて機密ファイル（`.env` / `.env.local` / `*.pem`）・一時生成物（`__pycache__` / `.pyc`）・未署名スクリプト（`.bat` / `.ps1` / `.exe`）、および `scope="all"` / `scope="git-tracked"` 時の Git 追跡済み削除ファイル検知（`deleted_scan_status`、Git 不可時は `"warning_unavailable"` で安全継続）も検査し、生機密値は `***REDACTED***` へマスクして出力します。

- **終了コード**: `0` = 違反なし（Git 履歴走査未実施時の警告含む） / `1` = 混入違反あり / `2` = 存在しない `--root`・不正引数/スコープ・設定 JSON 破損
- **v7.3.6 安全誤検知抑止**: `scope="all"` かつ `.gitignore` 除外済み・未追跡・未ステージが Git で確定したローカル `.env` は `INFO` 枠（`ignored_sensitive_files`）へ分離します（`scope="dist"`・追跡済み `.env`・Git 判定不能時は安全側の `FAIL` を維持）。RFC 2606 予約テストドメイン（`example.invalid` / 末尾 `.invalid`）は既定抑止で、厳密検出時は `--strict-emails` を指定します。

```bash
# リポジトリ全体を監査（既定 scope=all / format=markdown）
python tools/release_audit.py --root . --scope all --summary

# 予約ドメインメールも厳密検出する場合
python -B tools/release_audit.py --root . --scope all --strict-emails --summary

# Git 履歴残留を JSON 形式で監査しファイル保存する
python tools/release_audit.py --root . --scope git-history --format json --output docs/process/audit_report.json
```

---

## setup_adapter.py（他ツール入口生成・環境診断 CLI）

Codex・Claude Code・Grok Build（旧 Cursor）・GitHub Copilot 向けに薄い入口ファイルを生成します。対象は `AGENTS.md` / `CLAUDE.md` / `.cursor/rules/dada.mdc` / `.github/copilot-instructions.md` で、正本（`.agents/AGENTS.md`・`.agents/skills/`）を参照する形式です。

既存ファイルには上書き保護が掛かります。また `check` サブコマンドは必須環境（Python 3.8+ / Git / `.gitignore` 必須除外 4 項目および先頭スラッシュなし `dist/` 誤除外検査）、v7.3.6 推奨 2 項目（`phase4_evidence.json` / `change_packet.md`：既定 `[WARN]`、`--strict-gitignore` 指定時は終了コード `1`）、および推奨環境（`janome` / `GEMINI_API_KEY`［生値非表示、状態ラベルのみ］）を区分診断します。

- **終了コード**: `0` = 正常（既存ファイル保護スキップ・推奨項目未導入警告含む） / `1` = `check` 時の必須項目欠落 / `2` = 不正引数・存在しない `--root`・IO エラー

```bash
# 必須・推奨環境を診断（APIキー生値は一切表示しない）
python tools/setup_adapter.py check --root . --summary

# クライアント自動判定で薄い入口ファイルを生成（既存ファイルは --force なしで保護スキップ）
python tools/setup_adapter.py generate --root . --client auto --summary

# 人間の明示承認後に特定クライアント入口ファイルを上書き再同期
python tools/setup_adapter.py generate --root . --client codex --force

# 実ファイルを変更せず予定操作のみ確認／既存入口ファイルがあるクライアントのみ対象
python tools/setup_adapter.py generate --root . --client auto --dry-run
python tools/setup_adapter.py generate --root . --client all --existing-only
```

---

## agent_def_check.py（エージェント定義検査 CLI）

開発対象が**エージェント定義**の場合に使用します。結果は `docs/process/agent_def_check_report.md` に保存します。

```bash
python tools/agent_def_check.py all --summary
python tools/agent_def_check.py all --skills-only --summary  # 従来型案件向け（skill/commandのみ）
python tools/agent_def_check.py skill      # AGENTS.md上限(12,288B)・4原則・SKILL.md frontmatter・死リンク検査
python tools/agent_def_check.py command    # 手順中のコマンド行と実スクリプト引数の整合検査
python tools/agent_def_check.py unit       # SW205「成果物パス」実在・UNIT-ID記載検査
python tools/agent_def_check.py eval       # SWP6 EV-ID網羅・Carry-over書式・単発(1回)試行禁止違反検査
```

---

## dada_metrics.py / dada_impact.py / dada_sync.py / dada_regression.py / dada_benchmark.py

```bash
# フェーズ計測・比較集計
python tools/dada_metrics.py start --phase 1 --dev-type minor_no_design --exec-mode gate
python tools/dada_metrics.py end --phase 1 --status done --changed-ids-count 1 --cli-calls 1 --subagent-count 1 --read-bytes 4096 --gate-waits 1
python tools/dada_metrics.py report --baseline-type initial --target-type minor_no_design --min-reduction 40.0 --summary

# 改訂影響解析・IDブロック抜粋・変更パケット出力・凍結保護（Worktree ではハッシュ比較へフォールバック）
python tools/dada_impact.py analyze --ids REQ-002 --summary
python tools/dada_impact.py extract --ids UNIT-001 --with-impact
python -B tools/dada_impact.py extract --ids REQ-009 --packet --depth 1 --max-bytes 40960 --summary
python tools/dada_impact.py check --ids REQ-002 --git-diff --summary

# 安全アップグレード（既定ドライラン・保護対象拒否・--sync-gitignore）
python -B tools/dada_upgrade.py --from <新版DADAパス> --to . --dry-run --summary
python -B tools/dada_upgrade.py --from <新版DADAパス> --to . --apply --sync-gitignore --summary

# TM101 トレーサビリティマトリクスの自動生成・差分検証（6 列構成・手動備考/Phase 5連携/H-XX 保護マージ）
python -B tools/dada_sync.py tm101 --root . --changed-ids REQ-016 --summary
python -B tools/dada_sync.py tm101 --root . --check --summary
python -B tools/dada_sync.py tm101 --root . --dry-run --summary

# 回帰ベースライン保存・文書デグレード検査・テスト件数/Carry-over 検査
python tools/dada_regression.py snapshot --version 1.0 --summary
python tools/dada_regression.py verify-docs --changed-ids REQ-002 --summary
python -B tools/dada_regression.py verify-docs --changed-ids auto --summary        # last_phase_summary.md 抽出・影響展開 ON
python -B tools/dada_regression.py verify-docs --changed-ids REQ-002 --no-expand-impact --summary
python tools/dada_regression.py verify-docs --scale major --summary  # Major 全面リベース時（--changed-ids all も可）
python tools/dada_regression.py verify-tests --impact-tcs TC-002 --summary

# コスト削減・改訂効果ベンチマーク
python tools/dada_benchmark.py --summary
python tools/dada_benchmark.py --compare-logs docs/process/sample_v70_metrics.jsonl docs/process/sample_v71_metrics.jsonl --degrade-log docs/process/sample_degrade_compare.json --min-revision-reduction 40.0
```

---

## asdoq_lint.py（ASDoQハイブリッド検査・`gemini-decision-2` 連携）

ASDoQ 6大品質特性と拡張違反例辞書 86 件（`tools/asdoq_dictionary.json`）に基づき、形態素解析（`janome` 任意）・図表規則・構造クロスリファレンス抽出を行い、疑義スライスへ圧縮します。

- **既定モデルと互換オプション**: `--decision`（互換 `--decision1`）の既定値は **`auto`**、使用モデル `--decision-model` の既定値は **`gemini-decision-2`**（互換 `gemini-decision-1` 指定可）です。明示抑止は `--decision off` / `--decision1 off` です。
- **3 段階フォールバック**: 第 1 段 API 正常判定 → 第 2 段強化ローカルルール選別（未設定・課金切れ・通信障害・`off` 時） → 第 3 段 fail-open 保持（応答欠落スライスを `retained_fail_open` として保持）。
- **複合 SHA-256 スライスキャッシュ**: 第 1 段の正常判定（`status == "ok"`）のみ、`docs/process/.verify_cache.json` の `slice_decision_cache` に 4 要素複合 SHA-256 キー（スライス本文・判定モデル・プロファイル・ルール版数 `v7.3.0-r1`）で保存します。第 2 段・第 3 段の結果は保存しません。
- **単一ファイル指定エイリアス**: `--input` / `--file` / `--target` のいずれか 1 つのみ指定できます（重複指定は終了コード `2`）。v7.3.5 では親見出し直下の導入文欠落ヒント検知（`missing_intro_sections` / `STRUCT-MISSING-INTRO`、`要確認`）に対応しています。

```bash
python tools/asdoq_lint.py --validate-dict
python tools/asdoq_lint.py --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105
python tools/asdoq_lint.py --input docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md --profile swp6 --phase 2
python tools/asdoq_lint.py --file docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --decision-model gemini-decision-1
python tools/asdoq_lint.py --target docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --decision off
```

---

## style_check.py / office_io.py / export_skillset.py / package_release.py

- **`style_check.py` / `office_io.py` 入力オプション統一とコード枠強調**: 両ツールとも単一ファイル入力として `--input` に加え、共通エイリアス **`--file`** および互換エイリアス **`--target`** を指定できます（同時指定不可、終了コード `2`）。また `office_io.py` の PDF / Word 出力では、コードブロックが薄灰色背景＋左アクセント枠線で描画され、PDF コピペ選択用の行末半角スペース（U+0020）が自動付与されます（PowerShell/Bash 行継続文字・空行は保護、無効化は `--no-pdf-code-trailing-space`）。
- **`package_release.py` 主要オプションと設定キー**: 基本の `--map`（設定 JSON と CLI での同一 `SRC:DST` 冪等重複を許容）・`--config`・`--preset end-user` に加え、他の AI開発ツール開発用入口ファイル 4 点（`AGENTS.md`・`CLAUDE.md`・`.cursor/rules/dada.mdc`・`.github/copilot-instructions.md`）および `.agents/DADA_VERSION` を自動除外します。さらに出力 ZIP 名（優先）または `cfg.output` ファイル名から抽出した小文字 `vX.Y.Z` が対象 4 文書（`site/index.html`, `docs/dist/README_DIST.md`, `docs/dist/manual.md`, `README.md`）に 1 回も含まれず旧版数のみ含まれる場合は `[WARN]` を標準エラーへ通知します（終了コードは変更しない）。さらに以下の拡張オプションと設定キーに対応しています。
  - `--fixed-output`（設定キー `fixed_output`）: 同一 SHA-256 の固定名 ZIP を同時出力します。
  - `--require-manual`（`require_manual`）: ZIP 直下へのマニュアル PDF 同梱を必須検証します。
  - `--forbid-unsigned-scripts`（`forbid_unsigned_scripts`）: `.bat` / `.ps1` / `.exe` の同梱を阻止します。
  - `--audit`（CLI フラグ）: ZIP 生成前に `release_audit.py` の安全監査および `.gitignore` の `dist/` 誤除外停止を実行します（通常実行時は `[WARN]` のみ）。
  - `--audit-config`（設定キー `audit_config`）: `release_audit.py` へ渡す設定 JSON を指定します（未指定時は `docs/dist/audit_config.json` を自動読込。ひな形は `docs/templates/dist/audit_config.example.json`）。

```bash
# 日本語推敲と意味保持検証（--input / --file / --target 共通）
python tools/style_check.py snapshot --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --summary
python tools/style_check.py lint --file docs/artifacts/SW105_ソフトウェア要求仕様書.md
python tools/style_check.py verify --target docs/artifacts/SW105_ソフトウェア要求仕様書.md

# Office文書・PDF 変換・差分パッチ（--input / --file / --target 共通）
python tools/office_io.py import --input <既存文書> --output <出力.md> --summary
python tools/office_io.py export --file <入力.md> --output docs/artifacts/office/<出力ファイル> --summary
python tools/office_io.py patch --base <既存Office文書> --target <改訂.md> --output <出力ファイル> --summary

# 単体スキルセット切り出し
python tools/export_skillset.py list
python tools/export_skillset.py export --set asdoq-reviewer --out ../my-reviewer --summary

# 配布用 ZIP パッケージ生成（固定名 ZIP・マニュアルPDF必須・未署名阻止・安全監査連携）
python tools/package_release.py --root . --output dist/app_v1.0.0.zip --dry-run
python tools/package_release.py --root . --output dist/app_v1.0.0.zip --fixed-output dist/app_latest.zip --require-manual --forbid-unsigned-scripts --audit
```

## 自動テストの実行（`tests/` と `tests_template/`）

- **案件共通・ツール単体回帰テスト**（ルート `README.md` を案件用へ差し替えた後も衝突・スキップなしで完走します）:
  ```bash
  python -m unittest discover -s tests
  ```
- **DADAProcess テンプレート本体保守テスト**（本体 `README.md`・分離ガイド・配布テンプレートの記載とリンクを検証します。配布 ZIP には含まれません）:
  ```bash
  python -m unittest discover -s tests_template
  ```

## ツールが使えない環境について

Python 非対応環境では各スキルの手動走査手順へフォールバックし、承認ゲート報告に未実行の事実を 1 行で明記してください。なお、**自律型は機械チェックの終了コード `0` を遷移必須条件（`.agents/AGENTS.md` 第6節）とするため、Python 非対応環境では自律遷移せず承認ゲート型へ切り替えます。**
