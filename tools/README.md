<!-- UNIT-016 / REQ-003, REQ-004, REQ-005 -->
# tools（決定論的検証・計測・回帰・変換ツール群）

`tools/` には、DADAプロセスの開発文書・ソースコード・エージェント定義・改訂影響・Office文書を**決定論的に検証・計測・変換**するスクリプトを配置しています。

**すべて Python 3.8 以降の標準ライブラリのみで基本動作します**（API キー未設定時および `--decision1 off` 抑止時は外部通信なし）。`janome`・Office入出力用ライブラリ・`GEMINI_API_KEY`（既定 `--decision1 auto` で自動有効化、課金切れ時はローカルへ自動切替）は任意拡張です。

| 終了コード | 意味 |
| :---: | :--- |
| `0` | 合格（High 指摘なし・目標閾値達成） |
| `1` | 要対応（High 指摘あり・基準未達・デグレード検出） |
| `2` | 実行エラー（ファイル不在・引数不正・破損データ・APIキー未設定） |

## ツール一覧

| ツール | 対象・役割 | 主な使用場面 |
| :--- | :--- | :--- |
| `dada_verify.py` | 統合機械検証（ID整合・文書リント・エージェント定義・ASDoQ辞書・AI-Slop・改訂回帰を一括実行） | 各 Phase ゲート前・執筆後の検証（最優先） |
| `dada_check.py` | ID照合・曖昧語/空欄走査・コード対応・帳票残件・SWP6報告書検証 | 個別検査および Phase 4 ゲート前（`report`） |
| `agent_def_check.py` | エージェント定義の frontmatter・リンク切れ・コマンド引数整合・UNITパス・`eval_report.md` 検証 | 開発対象がエージェント定義のとき |
| `dada_metrics.py` | フェーズごとの経過秒数・コスト指標の記録（`start` / `end`）および区分間比較（`report`） | フェーズ所要時間の計測・改訂効果比較 |
| `dada_impact.py` | `SW105`↔`SW205`↔`SWP6`↔実装の双方向推移閉包解析・凍結範囲変更違反検知 | マイナ改訂の開始時・ファイル編集後の境界検査 |
| `dada_regression.py` | 前版ベースライン比較による文書デグレード・欠番再利用・テスト数減退/`Carry-over` 検査 | 改訂版リリース（`snapshot`）と改訂時回帰検証 |
| `dada_benchmark.py` | 憲法サイズ・読込バイト数・CLI回数の7指標検証、および v7.0 vs v7.1.0 改訂ベンチマーク比較 | プロセス資産の軽量性・改訂削減率の監査 |
| `asdoq_lint.py` + `asdoq_dictionary.json` | 拡張違反例辞書86件・日本語形態素解析・図表規則・構造抽出・`gemini-decision-1`（任意）連携 | ASDoQ文書レビュー Step 1（単体・DADA共用） |
| `style_check.py` | 日本語 AI-Slop 検出（`lint`）・推敲前後の意味保持検証（`snapshot` / `verify`） | 文書執筆・推敲の前後 |
| `office_io.py` | Office文書・PDF（`.docx` / `.xlsx` / `.pptx` / `.pdf`）と Markdown の相互変換・差分反映 | Office形式入出力・単体編集 |
| `export_skillset.py` | 4種のスキルセット（`dada-core` / `office-suite` / `jp-humanizer` / `asdoq-reviewer`）の切り出し | 他プロジェクトへの単体機能移植 |
| `package_release.py` | DADA 開発用資産・Worktree `.git` ファイルを除外し、`--map`・`--config`・`--preset` でクリーンな配布 ZIP を生成 | 開発成果のエンドユーザー配布パッケージ作成 |

> [!IMPORTANT]
> LLM に全IDの照合や網羅走査を任せると「取りこぼし」「虚偽の完了報告」「トークン浪費」が起きます。**機械的に確定する検査は必ずスクリプトへ委譲し、AI は仕様の妥当性や設計判断に思考を集中させます。**

---

## dada_verify.py（統合機械検証 CLI / v7.2.5）

1 回のコマンド実行で `dada_check`・`agent_def_check`・`asdoq_lint`・`style_check` を連結実行し、長大段落（`STRUCT-LONG-PARA`）・1行詰め込み（`STRUCT-DENSE-FIELD`）の直交重複排除にも対応します。`--decision1` の既定値は **`auto`**（`GEMINI_API_KEY` が設定されていれば `gemini-decision-1` を自動利用し、未設定時や課金切れ・利用不可時は警告を出してローカル判定へ自動切替、明示抑止したいときは `--decision1 off`）です。`--target`（既定 `auto`、`program` / `agent` 指定可）により従来型プログラム案件では `agent_def_check` を自動スキップし、対象切替時もキャッシュ汚染を防ぎます。`--changed-ids` はカンマ・スペース混在指定と `REQ`/`UNIT`/`TC`/`EV` 混在を許容し、`dada_impact` の影響展開結果（関連 `UNIT`/`TC`/`EV`）を自動引き渡しして `DOC-DEGRADE` 誤検知を防ぎます。`context-reset` 時など特定 Phase 完了時は `--phase <1|2|3|4>` を指定して未着手フェーズの誤警報を防げます。`docs/process/.verify_cache.json` の SHA-256 キャッシュ再利用は**既定 ON**（未変更文書の再走査と再通信を省略、強制フル実行時は `--no-cache`、`--reuse-cache` も後方互換維持）であり、さらに `--include-report` で `SWP6` 5〜6 章（`dada_check.py report` 相当）も 1 コマンドで統合検証できます。結果は標準出力と `docs/process/check_report.md` へ出力します。

```bash
# 基本実行（既定 --decision1 auto・--target auto・キャッシュ ON）
python tools/dada_verify.py --phase 1 --target auto --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --decision1 auto

# 強制フル実行・Phase 4 報告書統合検証・外部APIを使わない場合
python tools/dada_verify.py --phase 4 --include-report --no-cache --summary --decision1 off

# マイナ改訂時：変更ID（カンマ区切り可）の影響自動展開＋指摘優先表示
python tools/dada_verify.py --phase 2 --input docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md --profile swp6 --changed-ids REQ-002,TC-002 --focus-changed --decision1 auto
```

---

## dada_check.py（基本機械チェッカ）

開発文書とソースコードの整合性を個別または一括で検査します。結果は `docs/process/check_report.md` に保存します（`--no-report` で抑止）。

```bash
python tools/dada_check.py all --summary   # trace / lint / code / status の一括実行（report 除く）
python tools/dada_check.py trace           # REQ ↔ TC ↔ UNIT の対応・循環依存・幻覚ID検査
python tools/dada_check.py lint            # 規範文の曖昧語・指示語・TBD解消計画・表空欄・標準目次検査
python tools/dada_check.py code            # UNIT実装・自動区分テストコードの有無・テスト改ざん検査
python tools/dada_check.py status          # REV101 / BUG101 の未解決行確認
python tools/dada_check.py status --open-only  # 解決済みを除き未解決行のみコンパクト抽出
python tools/dada_check.py report          # SWP6 5〜6章の完成度・Carry-over正当性検証（Phase 4専用）
```

- **`code` の照合切り替え**: 従来型 `SW205` ではソースツリー走査または `実装ファイルパス` / `テストファイルパス` 欄を参照します。エージェント定義 `SW205` で `成果物パス` が宣言された場合は宣言パスを直接照合します（`.agents/`・`tools/` は除外対象ディレクトリのため）。テストコードは `tests/` 配下に配置してください。
- **`report` の厳選規則**: `TC-001`〜全件が `Pass` / `Fail` であること、および `Carry-over（vX.Y Pass / 影響なし）` が「自動」区分 TC に使われていないことを検査します。

---

## agent_def_check.py（エージェント定義検査 CLI）

開発対象が**エージェント定義**の場合に使用します。結果は `docs/process/agent_def_check_report.md` に保存します。

```bash
python tools/agent_def_check.py all --summary
python tools/agent_def_check.py skill      # AGENTS.md上限(12,288B)・4原則・SKILL.md frontmatter・死リンク検査
python tools/agent_def_check.py command    # 手順中のコマンド行と実スクリプト引数の整合検査
python tools/agent_def_check.py unit       # SW205「成果物パス」実在・UNIT-ID記載検査
python tools/agent_def_check.py eval       # SWP6 EV-ID網羅・Carry-over書式・単発(1回)試行禁止違反検査
```

- 拡張子を持たないディレクトリ名、生成前前提の `docs/artifacts/`、および記入例行は死リンク検査から除外しています。

---

## dada_metrics.py（フェーズ計測・比較集計 CLI）

各フェーズの所要秒数とプロセスオーバーヘッド（サブエージェント数・読込バイト数・ゲート待ち回数）を `docs/process/phase_metrics.jsonl` へ記録し、初回開発と改訂開発を比較します。

```bash
python tools/dada_metrics.py start --phase 1 --dev-type minor_no_design --exec-mode gate
python tools/dada_metrics.py end --phase 1 --status done --changed-ids-count 1 --cli-calls 1 --subagent-count 1 --read-bytes 4096 --gate-waits 1
python tools/dada_metrics.py report --baseline-type initial --target-type minor_no_design --min-reduction 40.0 --summary
```

- `--min-reduction` 指定時に経過時間削減率またはオーバーヘッド総合削減率が未達の場合、終了コード `1` を返します。

---

## dada_impact.py / dada_regression.py（改訂影響解析・多層デグレード防止 CLI）

マイナ改訂時に「どこまでが影響範囲か」を推移閉包で特定し、コードと開発文書双方のデグレードを終了コード `1`（High）で阻止します。

```bash
# 変更起点 ID（カンマ区切り可）から関連 UNIT・ファイル・TC を抽出（3色DFSで有向閉路のみ循環検知）
python tools/dada_impact.py analyze --ids REQ-002 --summary

# 指定 ID ブロックのみを SW105/SW205/SWP6 からスライス抽出（省トークン再開用）
python tools/dada_impact.py extract --ids UNIT-001 --with-impact

# 変更対象外の凍結ファイルが改変されていないか検査（Worktree 等で git 不可時は .regression_baseline.json へ自動フォールバック）
python tools/dada_impact.py check --ids REQ-002 --git-diff --summary

# リリース版のスナップショット保存（docs/tests に加えてワークスペース files ハッシュも保存）
python tools/dada_regression.py snapshot --version 1.0 --summary

# 凍結IDブロック改変・省略マーカー混入・[廃止]欠番再利用・変更ID内条件脱落を検査
python tools/dada_regression.py verify-docs --changed-ids REQ-002 --summary

# 全自動テスト件数維持・skip/無効化不在・Carry-over資格を検査
python tools/dada_regression.py verify-tests --impact-tcs TC-002 --summary
```

---

## dada_benchmark.py（コスト削減・改訂効果ベンチマーク）

`.agents/AGENTS.md` サイズ（12,288B以下）・主要5フェーズ読込削減率（50%以上）・CLI検証回数（5回以下）の 7 指標を検証します。`--compare-logs` と `--degrade-log` を渡すと、`docs/process/revision_benchmark_report.md` を出力します。

```bash
python tools/dada_benchmark.py --summary
python tools/dada_benchmark.py --compare-logs docs/process/sample_v70_metrics.jsonl docs/process/sample_v71_metrics.jsonl --degrade-log docs/process/sample_degrade_compare.json --min-revision-reduction 40.0
```

---

## asdoq_lint.py（ASDoQハイブリッド検査・`gemini-decision-1` 連携）

ASDoQ 6大品質特性と拡張違反例辞書 86 件（`tools/asdoq_dictionary.json`）に基づき、形態素解析（`janome` 任意）・図表規則・構造クロスリファレンス抽出を行い、全文の 50% 以下の疑義スライスへ圧縮します。既定の `--decision1 auto`（`.env.local` 等に `GEMINI_API_KEY` 設定時）では `gemini-decision-1` で誤検知を自動除去します（出力トークン 0、未設定・課金切れ時はローカル判定へ自動切替、明示抑止は `--decision1 off`）。

```bash
python tools/asdoq_lint.py --validate-dict
python tools/asdoq_lint.py --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105
python tools/asdoq_lint.py --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --decision1 off
```

---

## style_check.py / office_io.py / export_skillset.py

```bash
# 日本語推敲と意味保持検証（3ステップ。仕様変更・承認確定後は snapshot を再取得し、純粋推敲時のみ verify を実行）
python tools/style_check.py snapshot --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --summary
python tools/style_check.py lint --input docs/artifacts/SW105_ソフトウェア要求仕様書.md
python tools/style_check.py verify --input docs/artifacts/SW105_ソフトウェア要求仕様書.md

# Office文書・PDF 変換・差分パッチ（詳細: .agents/skills/office-document/SKILL.md）
python tools/office_io.py import --input <既存文書> --output <出力.md> --summary
python tools/office_io.py export --input <入力.md> --output docs/artifacts/office/<出力ファイル> --summary
python tools/office_io.py patch --base <既存Office文書> --input <改訂.md> --output <出力ファイル> --summary

# 単体スキルセット切り出し（一覧確認 / 抽出）
python tools/export_skillset.py list
python tools/export_skillset.py export --set asdoq-reviewer --out ../my-reviewer --summary

# 配布用 ZIP パッケージ生成（ドライラン確認 / 設定自動読込 / リネーム配置・プリセット）
python tools/package_release.py --root . --output dist/release.zip --dry-run
python tools/package_release.py --root . --config docs/dist/release_config.json --preset end-user --summary
python tools/package_release.py --root . --output dist/release.zip --map docs/dist/AGENTS_DIST.md:AGENTS.md --include tools/office_io.py --exclude "*.log"
```

## 自動テストの実行（`tests/` と `tests_template/`）

- **案件共通・ツール単体回帰テスト**（Step 6 でルート `README.md` を案件用へ差し替えた後も衝突・スキップなしで完走します）:
  ```bash
  python -m unittest discover -s tests
  ```
- **DADAProcess テンプレート本体保守テスト**（本体 `README.md`・ガイドラインの記載とリンクを検証します。配布 ZIP には含まれません）:
  ```bash
  python -m unittest discover -s tests_template
  ```

## ツールが使えない環境について

Python 非対応環境では各スキルの手動走査手順へフォールバックし、承認ゲート報告に未実行の事実を 1 行で明記してください。なお、**自律型は機械チェックの終了コード `0` を遷移必須条件（`.agents/AGENTS.md` 第6節）とするため、Python 非対応環境では自律遷移せず承認ゲート型へ切り替えます。**
