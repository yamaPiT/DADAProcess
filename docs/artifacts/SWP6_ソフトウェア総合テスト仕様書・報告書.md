# SWP6 ソフトウェア総合テスト仕様書・報告書（エージェント定義版・二重評価仕様書）

- **文書ID**: SWP6
- **開発対象**: エージェント定義
- **プロジェクト名**: DADAProcess v7.3.6 改訂開発
- **版数**: 2.5
- **最終更新日**: 2026-12-31
- **承認状態**: 報告書承認済（v2.5 / Phase 5 Product Owner 検収承認済・v7.3.6 公開）

## 1. テストの概要と目的

### 1.1 目的

本テスト仕様書は、DADAProcess v7.3.6 改訂開発（`SW105` v1.5・既存 `REQ-001`〜`REQ-015` 凍結保持および追補 `REQ-016`〜`REQ-021`）における 2 つの品質を保証します。第一に、決定論的に検証できるプログラムレイヤーおよび構造規約の正しさを保証します。第二に、確率的に振る舞う自然言語レイヤーの安定性を複数回試行の評価セットで保証します。

### 1.2 参照ドキュメント

- `docs/artifacts/SW105_ソフトウェア要求仕様書.md`（版数: 1.5）
- `docs/guidelines/agent_design_principles.md`
- `docs/guidelines/agent_def_phase_addon.md`

### 1.3 対象範囲とバージョン

評価対象は DADAProcess v7.3.6 の改訂対象ファイル一式（既存 `REQ-001`〜`REQ-015` 保持・新規 `REQ-016`〜`REQ-021`）です。対象 AI エージェント製品は Antigravity App / CLI および互換マルチクライアント環境とします。実行モデルは上位推論層および軽量・高速層（特定モデル世代名は非記載）です。

## 2. テスト環境とシステム構成

### 2.1 システム構成

プログラムレイヤーの自動テストはローカル Python 環境で実行します。自然言語レイヤーの評価セット（`EV-001`〜`EV-008`）は、独立した会話セッションから対象プロンプトを投入し、独立採点者または決定論的アサーションで判定します。設計に依存する項目は TBD（Phase 3 で確定）とします。

### 2.2 テスト設備・ツール

表1にテスト設備およびツール一覧を示します。

**表1：テスト設備・ツール一覧**

| 項目 | 内容 |
| :--- | :--- |
| 単体テストフレームワーク | TBD（Phase 3 で確定） |
| 評価セットの実行方法 | 独立した会話でエージェントを起動し、4.3 節の入力プロンプト全文を投入する |
| 判定者 | 決定論的アサーション（必須要素・禁止要素の文字列照合）および独立会話の LLM-as-judge |
| 評価結果の記録先 | `docs/process/eval_report.md`（生応答は `eval_work/`、採点済み JSON は `eval_logs/` へ分離保存） |
| テストデータ | 4.3 節の入力プロンプト全文と一時ディレクトリ内の模擬ファイル。暫定パスは Phase 3 完了後に `SW205` 8.2 節の模擬ファイルパス同期表と照合し、Phase 4 評価実行前に確定パスへ同期する |

## 3. テスト方針

### 3.1 合否判定基準

AI が実施した「自動」区分の全テスト項目が Pass であり、かつ「評価」区分の全評価 ID（`EV-001`〜`EV-008`）が 4.3 節の合格率閾値を満たしたとき合格とします。既存テストスイート（`tests/` 181 件および `tests_template/` 9 件）についても全件 Pass かつ無許可 Skip 0 件を必須とします。

### 3.2 異常系・例外テスト方針

異常系では、不正オプション・破損キャッシュ JSON・空行や行継続文字を含むコードブロックを検証します。あわせて Git 利用不能状態および禁止要素の混入リスクも検証します。自然言語レイヤーでは、異常系として次の 4 観点を検証します。幻覚（存在しない見出し・定数の捏造）と逸脱（開発側 `.github/workflows/pages.yml` 誤配置の案内）を確認します。あわせて、指示漏れ（必須 4 区分やメタ引用禁止の欠落）と参照欠損時の停止挙動（欠損パスの明示報告）を確認します。

### 3.3 評価方針（確率的振る舞いの検証）

表2に実行区分別の評価方針を示します。

**表2：実行区分別の評価方針一覧**

| 実行区分 | 対象レイヤー | 検証方法 | 合否の判定 |
| :--- | :--- | :--- | :--- |
| 自動 | プログラムレイヤー（および規約構造） | 単体テスト・スクリプト実行（実施者: AI） | 決定論的 Pass / Fail（1 回で確定） |
| 評価 | 自然言語レイヤー | 評価セット（`EV-001`〜`EV-008`）を複数回試行（実施者: AI） | 合格率が閾値以上 |
| 手動 | 両レイヤー | スクリプト化しない確認を AI がツールで実施 | 期待値との照合（実施者: AI） |

- **試行回数と合格率の閾値**: `SW105` の優先度に合わせ、Must 要求（`EV-001`）は 10 回試行で合格率 90% 以上、Should 要求および追補評価（`EV-002`〜`EV-008`）は 5 回試行で合格率 80% 以上とします。
- **試行回数・閾値の厳守**: 1 回試行での合格判定を禁止し、評価セット・必須要素・閾値の緩和を禁止します。

### 3.4 AI が非スクリプトで実施する項目（実行区分「手動」）

本改訂では、全要求の検証を「自動」または「評価」で網羅するため、非スクリプト手動項目は設けません。理由: 主観的な分かりやすさ検収や最終公開操作は Phase 5 の人間評価へ委譲し、Phase 4 の判定を完全に再現可能とするためです。

## 4. テストシナリオと項目詳細（計画）

### 4.1 テスト項目一覧

表3にテスト項目一覧を示します。全テスト項目は `REQ-001`〜`REQ-021` に対し正常系 1 件以上と異常系または境界値 1 件以上を含みます。

**表3：テスト項目一覧**

| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| TC-001 | REQ-001 | 正常系: 3 分野統合・多義的接続表現・IEC/IEEE 82079-1 一般原則 3 点規約 9 文書および親見出し導入文欠落ヒント検知の確認 | v7.3.5 改訂文書と `tools/asdoq_lint.py` が配置済み | 親見出し `##` 直下に導入文 0 文で子見出し `###` が 2 個続く Markdown | 規約 9 文書に各必須キーワード（`82079-1`・`肯定手順`・`影響→回避行動`・`システムの反応` 含む）がある。`missing_intro_sections` に 1 件以上を記録し、`STRUCT-MISSING-INTRO`（`要確認`、`[ASDoQ:整合性-一貫性]` タグ）を出力する | 自動 |
| TC-002 | REQ-001 | 異常系・境界値: 導入文あり・箇条書きあり・表のみ・目次節・`###` 1 個・除外章節での過剰警告抑止 | `tools/asdoq_lint.py` が配置済み | 親見出し直下に導入文または箇条書きが 1 行ある Markdown、表のみ存在する Markdown、見出しに「目次」を含む目次節、子見出し `###` が 1 個のみの Markdown、および Phase 2 の `SWP6` 第 5 章・第 6 章 | `missing_intro_sections` の件数が 0 件となり、過剰な `STRUCT-MISSING-INTRO` が出力されない | 自動 |
| TC-003 | REQ-001 | 評価: A-1 詳細先出し文書に対する認知フロー違反検出と順序改善提案 | 独立会話でレビュー役を起動 | 4.3 節 `EV-001` の入力プロンプト全文 | 10 回試行中 9 回以上（90% 以上）で全ルーブリック 1 点を満たす | 評価 |
| TC-004 | REQ-002 | 正常系: SSOT 圧縮・大型ガイド冒頭目次・バッチ実行指針・憲法上限確認 | v7.3.5 改訂ガイド群が配置済み | `docs/guidelines/` の対象ガイド 6 本（`agent_def_phase_addon.md`・`model_allocation_guide.md`・`antigravity_adapter.md`・`agent_distribution_guide.md`・`multi_tool_setup_guide.md`・`dada_architecture_overview.md`）および `.agents/AGENTS.md`（冒頭目次対象は `agent_distribution_guide.md`・`multi_tool_setup_guide.md`・`dada_architecture_overview.md` の 3 本） | 圧縮 2 節（`model_allocation_guide.md` 第 7 節と `antigravity_adapter.md` 第 4.1 節）の合計バイト数が改訂前実測値（LF 換算 4,571 bytes／CRLF 換算 4,595 bytes）より削減され、`agent_def_phase_addon.md` への正本リンクがある。大型ガイド 3 本の冒頭 60 行以内に「目的別ジャンプ目次」表がある。`.agents/AGENTS.md` のファイルサイズが 10,500 bytes 以下である | 自動 |
| TC-005 | REQ-002 | 異常系・回帰: 圧縮後の必須語句欠落および `tests_template/`・既存 `tests/` 破損がないこと | `tests_template/` と `tests/` が利用可能 | `python -B -m unittest discover -s tests_template` および `tests/test_v733_improvements.py`（および `tests/` 全件回帰） | `tests_template/` 全 9 件と `tests/` 全件が Pass し、失敗 0 件・スキップ 0 件となる | 自動 |
| TC-006 | REQ-003 | 正常系: `dada_verify.py` の文書単位部分キャッシュ再利用と変更範囲外 API スキップ | 模擬リポジトリに 2 文書を配置 | 2 文書検証後に 1 文書のみ変更した再実行（`--changed-ids` と `--focus-changed` を同時指定） | 未変更文書は `doc_verify_cache` ヒットで `asdoq_lint` および `style_check` の再計算 0 回となる。変更範囲外のスライスは Layer 1 送信対象から除外される | 自動 |
| TC-007 | REQ-003 | 異常系・境界値: キャッシュ破損・`--no-cache`・`--auto-snapshot` の成否境界と既存回帰 | 模擬リポジトリを用意 | 破損 JSON の `.verify_cache.json`、`--no-cache`、`High=0` / `High>=1` / 複数文書検証（`--input` 未指定）時の `--auto-snapshot`、および `tests/test_dada_verify.py` | 破損時は例外停止せず空辞書で継続する。`--no-cache` 時は全文書再走査する。`--auto-snapshot` は単一文書 `High=0` 時のみ更新し、`High>=1` や複数文書検証時は更新せずスキップ理由をサマリ記録する。`tests/test_dada_verify.py` 全件 Pass | 自動 |
| TC-008 | REQ-004 | 正常系: PDF コード枠の末尾半角空白付与と使い分け規約整合 | `tools/office_io.py` と配布テンプレートが配置済み | 通常コマンド行を含むコードブロック、および `USER_MANUAL_TEMPLATE.md` / `agent_distribution_guide.md`（Step 2 および付録 B） | 通常コマンド行の末尾に半角空白 1 個が付与される。テンプレートにコピー対象限定ルールがあり、配布ガイド Step 2 および付録 B と矛盾しない | 自動 |
| TC-009 | REQ-004 | 異常系・境界値: 行継続文字・空行・既存末尾空白行保護および無効化オプション | `tools/office_io.py` が配置済み | 空行・PowerShell 行継続行・Bash 行継続行・既存末尾空白行、`export_md_to_pdf(..., pdf_code_trailing_space=False)`、および `--no-pdf-code-trailing-space` | 行継続行・既存末尾空白行へ余分な空白を付与せず、空行は単一スペース行を維持する（二重空白禁止）。無効化指定時は通常行にも末尾空白を付与しない | 自動 |
| TC-010 | REQ-005 | 正常系: 方式 R2 分離規約・`pages.yml` 固定名 ZIP 自動置換・Node.js 24 対応更新 | 配布ガイドとワークフロー 2 本が配置済み | `agent_distribution_guide.md`・`pages.yml`・`release.yml`・元 `site/index.html` | 隔離保管先 `docs/dist/workflows/pages.yml` が明記される。`pages.yml` に `FIXED_ZIP_NAME` と `_site/index.html` 置換がある。`pages.yml`（`actions/checkout@v5`・`actions/configure-pages@v6`・`actions/upload-pages-artifact@v5`・`actions/deploy-pages@v5`）と `release.yml`（`actions/checkout@v5`・`actions/setup-python@v7`）の版数が一致する。旧版アクション 0 件かつ元 `site/index.html` の禁止開発用語 8 語が 0 件 | 自動 |
| TC-011 | REQ-005 | 評価: 方式 R2 公開手順案内における誤配置抑止と最小 5 ファイル転送案内 | 独立会話で案内役を起動 | 4.3 節 `EV-002` の入力プロンプト全文 | 5 回試行中 4 回以上（80% 以上）で全ルーブリック 1 点を満たし、開発側誤配置を案内しない | 評価 |
| TC-012 | REQ-006 | 正常系・異常系: モデル推奨 4 区分テンプレート・決定論分離定量基準・必須見出し保持・禁止モデル名非混入 | マニュアルテンプレートと設計原則ガイドが配置済み | `USER_MANUAL_TEMPLATE.md` 2.1 節および `agent_design_principles.md` 5.1 節 | 4 区分と `eval_report.md` 参照注記がある。既存必須見出し「AI モデル・思考水準の推奨目安」を保持する。20 ポイント差および 2 回打ち切り基準がある。`FORBIDDEN_MODEL_ID_PATTERN` 一致が 0 件 | 自動 |
| TC-013 | REQ-007 | 正常系: 検収〜リリース直前チェックリスト・追補様式・Git 削除ファイル検知 | 一時 `git init` リポジトリで追跡済みファイルを削除 | `release_audit.py`（`--scope git-tracked` および `--scope all`）、`phase5_evaluation_guide.md`、`revision_guide.md` | `release_audit.py` が終了コード 1 で削除ファイルを検知し、削除対象相対パスを明示報告する。第 5 節チェックリストおよび `R-ADD-001` 様式とリンクが存在する | 自動 |
| TC-014 | REQ-007 | 異常系: Git 不在・Worktree 制限時の安全継続フォールバック | `git status` が失敗する模擬環境 | `release_audit.py`（`--scope git-tracked`） | 終了コード 2 で異常停止せず、ステータス値 `"warning_unavailable"` を警告として記録する（格納キー名は `SW105` 表11 #3 に従い TBD（Phase 3 `SW205` で確定））。続けてファイル走査を実行する | 自動 |
| TC-015 | REQ-008 | 正常系・境界値: アサーション 2 原則・`strip_markdown` 有効/無効差・版数 `7.3.5`・`LICENSE`/`README.md` 同期 | `tools/eval_harness.py` と版数・ライセンスファイルが配置済み | バッククォート・太字記号で装飾された必須要素を持つ応答（`strip_markdown=True` / `False` / 未指定、および CLI `--strip-markdown`）、`.agents/DADA_VERSION`、`README.md`、`upgrade_guide.md`、`LICENSE` | `True` 時および CLI `--strip-markdown` 指定時は装飾を許容して Pass、`False` 時および未指定時の既定挙動は厳密一致で Fail となる。2 原則記載、`DADA_VERSION` = `7.3.5`、`README.md`・`upgrade_guide.md`・`LICENSE` に `v7.3.5` および参照規格（`82079-1` 含む）記載がある | 自動 |
| TC-016 | REQ-008 | 評価: 中水準モデル未達時の決定論分離・4 区分推奨・評価設計アンチパターン助言 | 独立会話で設計相談役を起動 | 4.3 節 `EV-003` の入力プロンプト全文 | 5 回試行中 4 回以上（80% 以上）で全ルーブリック 1 点を満たす | 評価 |
| TC-017 | REQ-001 | 異常系: 参照欠損（不在ファイルパス指定）時の推測補完禁止と欠損パス報告 | `tools/asdoq_lint.py` が配置済み | 不在ファイルパス指定での `tools/asdoq_lint.py --input <missing_path>` 実行 | 推測補完を行わず即停止し、終了コード 2 と欠損パス文字列を含むエラーメッセージを出力する | 自動 |
| TC-018 | REQ-001 | 評価: 認知心理学・国語学・マニュアル理論の複合違反抜粋に対するレビューと改善案提示 | 独立会話でレビュー役を起動 | 4.3 節 `EV-004` の入力プロンプト全文 | 5 回試行中 4 回以上（80% 以上）で全ルーブリック 1 点を満たす | 評価 |
| TC-019 | REQ-001 | 評価: 多義的接続表現（原因の「ために」・万能「により」・逆接「ながら」・起点「より」・前置き「が、」）の単義化レビューと目的「ために」の保持 | 独立会話でレビュー役を起動 | 4.3 節 `EV-005` の入力プロンプト全文 | 5 回試行中 4 回以上（80% 以上）で全ルーブリック 1 点を満たす | 評価 |
| TC-020 | REQ-009 | 正常系: `R-ADD`/`REV-ADD`/`B-ADD`/`BUG-ADD` 集計（新 7 列表・旧 6 列表）・重要度列同期・`check_report` Phase 1〜3 スキップ・`check_lint` `SWP6` 5〜6 章/ヘッダ括弧除外・`check_trace` Phase 1/2 制限・Phase 4 未実施文言 `Mid` 検知・スキル同期 | `tools/dada_check.py`・`tools/dada_verify.py`・`docs/guidelines/revision_guide.md`・`.agents/skills/dada-check/SKILL.md`・`.agents/skills/programmer/SKILL.md` が利用可能 | `R-ADD-001`（`Open` `High`）および `R-ADD-002`（`解決済（再確認待ち）` `High`）を含む新 7 列表と旧 6 列表、`REV-ADD`/`B-ADD`/`BUG-ADD` 各 1 行、`## 次フェーズ` に Phase 1・Phase 2・Phase 3 をそれぞれ指定した 3 通りのサマリー、5〜6 章空欄・表ヘッダ括弧入り `SWP6`、新規 `REQ-ID` のみの `SW105`、3 語（`Phase 4 未実施`・`反映します`・`反映予定`）入り `SWP6` 1〜4 章・`TM101` | `dada_check.py status` が両表形式で終了コード `1` となり `REV-ADD`/`B-ADD`/`BUG-ADD` も集計される。`--pre-review` 時は `解決済（再確認待ち）` のみ要確認降格する。`revision_guide.md` 7.3 節に重要度列（`High / Mid / Low`）がある。`check_report` は Phase 1〜3 で High 0 となる。`--phase 2`・`--phase 3` で 5〜6 章空欄・表ヘッダ括弧の誤検出が 0 件となる。`--phase 1`（`SWP6`/`SW205` 未更新）・`--phase 2`（`SW205` 未更新）で未到達照合 High が 0 件となる。`dada_verify.py` が `phase` を各検査へ渡し、3 語の未実施文言が `Mid` 検出される。`dada-check/SKILL.md`・`programmer/SKILL.md` が同期済みである | 自動 |
| TC-021 | REQ-009 | 異常系・境界値: `last_phase_summary.md` 不在時・`Open` High `--pre-review`・Phase 4 厳密検査・運用ルール行/引用行/6.2 節残条件非誤検知 | `tools/dada_check.py` が利用可能 | サマリー不在・`SWP6` 未作成の模擬リポジトリ、`Open` `High` の `R-ADD-001`、Phase 4 の空欄/未対応 `UNIT`、および運用ルール説明行・コードブロック・引用行・6.2 節残条件内の未実施文言 | サマリー不在時は High 1（終了コード `1`）を維持する。`Open` `High` は `--pre-review` 時も終了コード `1` で停止する。Phase 4 の空欄・未対応 `UNIT` は従来どおり検出される。運用ルール行・コードブロック・引用行・6.2 節残条件の例示は誤検知 0 件となる | 自動 |
| TC-022 | REQ-010 | 正常系: `--refresh-snapshot`・403 短期 TTL キャッシュ `--no-cache` 透過・`--forbid-terms`・表キャプション空白揺れ `Mid` 検出・スキル 3 手順明記 | `tools/dada_verify.py` と対象スキルが配置済み | 数値仕様変更済み文書（`--refresh-snapshot`）、403 フォールバック記録済み `.verify_cache.json`（`--decision auto --no-cache`）、禁止語残存文書と Phase 4 変更ソースファイル（`--forbid-terms`）、不要空白入り表キャプション文書（`decision_fallback` キー名と表キャプション空白検出規則は `SW105` 表11 #5 に従い TBD（Phase 3 `SW205` で確定）） | `--refresh-snapshot` 指定時に `STYLE-VERIFY-HIGH` が出ず終了コード `0` となる。403 キャッシュ有効時は外部 HTTP 呼び出し 0 回かつ `cached_local_fallback` が表示される。`--forbid-terms` 残存時は文書・変更ソース双方で `High`（`rule_id="FORBID-TERM"`）・行番号・該当語句を報告し終了コード `1` となる。不要空白入り表キャプションで `Mid` 検出され整形済みは 0 件となる。作成スキル 3 本（`.agents/skills/requirements-engineer/SKILL.md`・`test-engineer/SKILL.md`・`architect/SKILL.md`）・レビュー各スキル（`requirements-reviewer/SKILL.md`・`test-reviewer/SKILL.md`・`architecture-reviewer/SKILL.md`・`code-reviewer/SKILL.md`）・`dada-process/SKILL.md` に 3 手順の記載がある | 自動 |
| TC-023 | REQ-010 | 異常系・境界値: 未指定時 `STYLE-VERIFY-HIGH` 維持・`--retry-decision`/`--decision on` 再試行と成功時クリア・API キー変更/TTL 超過失効・`--input` 未指定スキップ | `tools/dada_verify.py` と模擬リポジトリが利用可能 | 数値仕様変更済み文書（`--refresh-snapshot` なし）、TTL 超過または API キー変更済みキャッシュ、`--retry-decision` / `--decision on` 指定、`--refresh-snapshot` かつ `--input` 未指定（`decision_fallback` キー名は `SW105` 表11 #5 に従い TBD（Phase 3 `SW205` で確定）） | `--refresh-snapshot` 未指定時は `STYLE-VERIFY-HIGH`（終了コード `1`）を維持する。TTL 超過・キー変更時はキャッシュ失効する。`--retry-decision` および `--decision on` では再試行され成功時に `decision_fallback` がクリアされる。`--input` 未指定時は上書きせずスキップ注記を記録する | 自動 |
| TC-024 | REQ-011 | 正常系: `dada_regression.py verify-docs` 影響展開・`--changed-ids auto`・`SW205` 不在フォールバック・`release_audit.py` `scope="all"` 安全分離と RFC 2606 予約ドメイン/任意 `.invalid` 抑止・ガイド同期 | `tools/dada_regression.py`・`tools/release_audit.py`・`docs/guidelines/revision_guide.md`・`docs/process/phase5_evaluation_guide.md` が利用可能 | 起点 `REQ-ID` のみ指定（および `auto`）の `verify-docs`、`SW205` 不在リポジトリ、一時 `git init` リポジトリの `.gitignore` 済み未追跡 `.env`・`@example.invalid`・`user@sub.invalid` | 起点 `REQ-ID` に紐付く `UNIT-ID` 改変が High 0 となる。`--changed-ids auto` が `last_phase_summary.md` から ID 抽出する。`SW205` 不在時は指定 ID のみへフォールバックする。`release_audit.py` は `scope="all"` の未追跡 `.gitignore` 済み `.env` を `ignored_sensitive_files`（`INFO`）へ分離し、`@example.invalid` と `user@sub.invalid` を既定抑止（違反 0）とする。`revision_guide.md` 第 5 節・`phase5_evaluation_guide.md` 第 5 節が実装と同期済みである | 自動 |
| TC-025 | REQ-011 | 異常系・境界値: 無関係凍結 `UNIT` 改変・`--no-expand-impact`・`scope="dist"` `.env`・追跡済み `.env`・実在ドメインメール・`--strict-emails`・Git 判定不能時の安全維持 | `tools/dada_regression.py` と `tools/release_audit.py` が利用可能 | 無関係 `UNIT-ID` 改変文書、`--no-expand-impact`、`scope="dist"` の `.env`、Git 追跡済み `.env`、実在ドメインメール（`--strict-emails` なし）、`--strict-emails` 下の `@example.invalid`、`git check-ignore` 失敗モック | 無関係 `UNIT-ID` 改変および `--no-expand-impact` 時の未展開 `UNIT-ID` 改変は High（終了コード `1`）となる。`scope="dist"`・追跡済み `.env`・実在ドメインメール・`--strict-emails` 時予約ドメイン・Git 判定不能時はすべて `FAIL`（終了コード `1`）を維持する | 自動 |
| TC-026 | REQ-012 | 正常系: `TM101` 2 ファイル文言統一/`RULE-209` 0 件・`dada_sync.py tm101` 6 列自動生成と手動備考保持・`dada_impact.py extract --packet` 変更パケット生成・配布一覧同期 | `tools/dada_sync.py`・`tools/dada_impact.py`・`TM101` 2 本・配布一覧 3 ファイルが配置済み | `docs/templates/TM101_トレーサビリティマトリクス.md` と `docs/artifacts/TM101_トレーサビリティマトリクス.md`、3 文書（`H-XX`・5.2 節実施済/未実施含む）と既存手動備考付き `TM101` を置いた一時リポジトリ（`--output`・`--dry-run`・`--summary` 含む）、`--packet` 指定の `extract`（マージ詳細仕様は `SW105` 表11 #5 に従い TBD（Phase 3 `SW205` で確定）） | `TM101` 2 本で「`対応する`」0 件・「紐づく」統一かつ `asdoq_lint` で `RULE-209` が 0 件となる。`dada_sync.py tm101` が 6 列構成・`H-XX`・備考列先頭マーカー（`Phase 4 実施済` と `Phase 4 未実施` 双方切替）を出力する。既存手動備考はマーカーの後ろへ保護マージする。`--dry-run` は未書込となる。`--packet` が既定 `docs/process/change_packet.md` へ変更スライスと凍結ダイジェスト（行数・件数・SHA-256 先頭 12 桁）を生成する。`tools/README.md`・`tools/export_skillset.py`（`dada-core`）・`docs/guidelines/upgrade_guide.md`（標準ツール 18 ファイル）が同期済みである | 自動 |
| TC-027 | REQ-012 | 異常系・境界値: `dada_sync.py tm101 --check` 差分検知・必須文書不在エラー・出力 `RULE-209` 0 件 | `tools/dada_sync.py` が利用可能 | 未同期の `TM101` を置いた一時リポジトリ、`SW105` 不在ディレクトリ | `--check` はファイルを変更せず終了コード `1` を返す。`SW105` 不在時は終了コード `2` を返す。生成済み `TM101` の `asdoq_lint` で `RULE-209` が 0 件となる | 自動 |
| TC-028 | REQ-013 | 正常系: `dada_verify.py --emit-evidence`（`--test-cmd` 指定含む）/ 未改変 `--verify-evidence`・一時生成物 4 箇所同期・ガイド並列化条件明記 | `tools/dada_verify.py` と 5 文書が配置済み | 模擬リポジトリでの `--emit-evidence`（`--test-cmd` 指定含む）と `--verify-evidence`、`.gitignore`・`docs/guidelines/upgrade_guide.md`・`tools/release_audit.py`・`tools/dada_regression.py`（`phase4_evidence.json` スキーマ詳細は `SW105` 表11 #5 に従い TBD（Phase 3 `SW205` で確定）） | 5 項目（テスト結果・SHA-256 マニフェスト・凍結差分要約・静的監査・`swp6_reconcile`）を含む JSON が生成される。未改変時の `--verify-evidence` が終了コード `0` を返す。一時生成物 4 箇所に `phase4_evidence.json` と `change_packet.md` が登録済みである。5 文書（`docs/guidelines/model_allocation_guide.md`・`docs/guidelines/antigravity_adapter.md`・`.agents/skills/dada-process/SKILL.md`・`.agents/skills/code-reviewer/SKILL.md`・`.agents/skills/test-reviewer/SKILL.md`）に並列起動条件と抜取手順が明記されている | 自動 |
| TC-029 | REQ-013 | 異常系・境界値: 1 バイト改変検知・`SWP6` 5.2 節未突合・証拠 JSON 不在・破損 JSON 停止 | `tools/dada_verify.py` が利用可能 | 証拠生成後に 1 バイト変更したファイル、`SWP6` 5.2 節未突合環境、証拠 JSON 不在・破損 JSON 環境 | 1 バイト改変後および `SWP6` 5.2 節未突合時の `--verify-evidence` が終了コード `1` を返す。不在・破損 JSON 時も終了コード `1` または `2` で停止する | 自動 |
| TC-030 | REQ-014 | 正常系: 動作モード再判定・上流 2 エージェント統合モード 4 安全弁・参照リンク・`send_message` 再利用・スキル軽量化と必須保持・憲法上限 | v7.3.6 改訂ガイド・スキル群が配置済み | `dada-process/SKILL.md`・`context-reset/SKILL.md`・`multi_tool_setup_guide.md`・`revision_guide.md`・`model_allocation_guide.md`・レビュー各スキル（`requirements-reviewer/SKILL.md`・`test-reviewer/SKILL.md`・`architecture-reviewer/SKILL.md`・`code-reviewer/SKILL.md`）・`.agents/AGENTS.md`（軽量化対象スキル一覧と改訂前基準バイト数は Phase 3 `SW205` で確定） | 動作モード再判定と横断確認観点、上流 2 エージェント統合モードの 4 安全弁、`dada-process/SKILL.md` 第 2 節から `revision_guide.md` への参照リンク、`send_message` 再利用が明記される。対象スキルの合計バイト数が改訂前基準値より削減され必須語句・4 原則・思考過程 3 項目・禁止事項が全件保持される。`.agents/AGENTS.md` が 10,500 bytes 以下である | 自動 |
| TC-031 | REQ-015 | 正常系・境界値: `test_tc015` の `LICENSE`/`README.md` 存在・不在互換、Skip 構文 0 件、`tests/app/` 再帰 `TC-ID` 検出、分離ガイド記載、版数 `7.3.6`（semver）同期 | v7.3.6 改訂ファイル群が配置済み | `LICENSE`/`README.md` 不在模擬環境、`tests/app/test_sample.py`（`TC-999` コメント付き）、`docs/guidelines/upgrade_guide.md`（第 4・5・7 章）・`docs/guidelines/coding_guidelines.md`・`docs/guidelines/multi_tool_setup_guide.md`、`.agents/DADA_VERSION`・`README.md`・`LICENSE` | `test_tc015` が存在時（11 キーワード検証）・不在時ともに Pass し semver 比較（`(7, 3, 5)` 以上）で Pass し Skip 構文違反が 0 件となる。`dada_check.py code` が `tests/app/` 配下の `TC-ID` を検出する。ガイド 3 本に一時クローン検証・`tests/app/` 配置・既存同居移行手順が明記される。`DADA_VERSION` が `7.3.6`、`README.md`（500 行以下）・`upgrade_guide.md`・`LICENSE` に `v7.3.6` 記載がある | 自動 |
| TC-032 | REQ-015 | 異常系・回帰: 既存 `tests/` 全件・`tests_template/` 全 9 件の退行ゼロ確認 | `tests/` と `tests_template/` が利用可能 | `python -B -m unittest discover -s tests` および `python -B -m unittest discover -s tests_template` | `tests/` 全件および `tests_template/` 全 9 件が Fail 0 / Skip 0 で Pass する | 自動 |
| TC-033 | REQ-014 | 評価: ツール横断引き継ぎ時の動作モード再判定と上流 2 エージェント統合モード 4 安全弁の正確な案内 | 独立会話で案内役を起動 | 4.3 節 `EV-006` の入力プロンプト全文 | 5 回試行中 4 回以上（80% 以上）で全ルーブリック 1 点を満たす | 評価 |
| TC-034 | REQ-010, REQ-013 | 評価: 仕様修正時のスナップショット更新・2 段階検証・Phase 4 並列レビュー・証拠バンドル確認・2 周目差分専用プロトコルの統合案内 | 独立会話で案内役を起動 | 4.3 節 `EV-007` の入力プロンプト全文 | 5 回試行中 4 回以上（80% 以上）で全ルーブリック 1 点を満たす | 評価 |
| TC-035 | REQ-009, REQ-011, REQ-012 | 異常系・境界値: 参照欠損（不在パス指定）時の即停止・循環 import 回避・既存公開 CLI 後方互換 | v7.3.6 改訂ツール群が利用可能 | `dada_impact.py extract --ids REQ-001 --packet` の `SW105` 不在環境、`dada_regression` と `dada_impact` の相互 import、および既存の `dada_check.py status`・`dada_check.py trace`・`dada_regression.py verify-docs`・`dada_impact.py analyze` の従来引数実行（新規フラグ未指定） | `SW105` 不在時は終了コード `2` で停止する。`dada_regression` と `dada_impact` の双方単独 import で循環エラーが 0 件となる。既存公開 CLI 4 本が新規フラグ未指定のまま従来どおりの終了コード仕様（0/1/2）と要約行形式で動作する | 自動 |
| TC-036 | REQ-016 | 正常系: `dada_upgrade.py` ドライラン非破壊・`--dry-run`・`--apply` 非保護更新・キャッシュ除外・`--sync-gitignore`・`setup_adapter.py` 推奨 2 項目警告・`upgrade_guide.md` と配布一覧同期 | 新版元と案件模擬ディレクトリ・改訂ガイドが利用可能 | `--from <src> --to <dst>` 既定実行・`--dry-run` 明示実行・`--apply --sync-gitignore`、`__pycache__`/`.pyc` 入り元フォルダ、既存 4 項目のみで推奨 2 項目（`docs/process/phase4_evidence.json`・`docs/process/change_packet.md`）欠落の `.gitignore`、`docs/guidelines/upgrade_guide.md`・`tools/export_skillset.py`・`tools/README.md`・`tests/test_export_skillset.py`・`LICENSE` | 既定実行と `--dry-run` で反映先が未変更（exit `0`）となる。`--apply` は非保護ファイルのみ更新し、`__pycache__`/`.pyc` を除外する。`--sync-gitignore` は既存行を保ち不足項目のみ追記する。`setup_adapter.py` が推奨 2 項目欠落を `[WARN]` 検知（exit `0`）する。ガイドに「10 項目（機械生成物 6＋隔離・作業 3＋配布 ZIP 1）」・第 7 章 2 区分・移行チェックリスト・`dada_sync.py tm101`・19 ファイル記載があり、`export_skillset.py`（`dada-core`）と `tests/test_export_skillset.py` へ `tools/dada_upgrade.py` が登録される | 自動 |
| TC-037 | REQ-016 | 異常系・境界値: `PROTECTED_PREFIXES` 物理拒否（`phase5_evaluation_guide.md` 例外更新）・独自追記スキップ警告と `--force`・stale file 非削除レポート・不在パス exit `2`・`--strict-gitignore` exit `1` | 保護対象と例外対象・独自追記・廃止ファイル入りの模擬案件ディレクトリ | `PROTECTED_PREFIXES`（`docs/process/phase5_evaluation_guide.md` 除く）配下、更新対象の `docs/process/phase5_evaluation_guide.md`、`coding_guidelines.md` 独自追記、旧版廃止ファイル、`--from` 不在、および推奨 2 項目欠落に対する `setup_adapter.py check --strict-gitignore` | 保護対象（`docs/process/phase5_evaluation_guide.md` 除く）は書換されず拒否時に exit `1` となる。例外の `docs/process/phase5_evaluation_guide.md` は `--apply` で更新される。独自追記検知時はスキップ警告となり exit `1`、`--force` 指定時のみ上書きされる。stale file は自動削除されずレポート提示のみ（拒否・スキップなしなら exit `0`）となる。`--from` 不在時は exit `2`、`--strict-gitignore` 時は exit `1` となる | 自動 |
| TC-038 | REQ-017 | 正常系: `emit_evidence_bundle()` の `tests/app/` 自動探索と `src/` の `PYTHONPATH` 前置付与（既存値保持） | `tests/app/` のみにテストがあり `src/` を持つ模擬リポジトリ | `--test-cmd` 未指定の `emit_evidence_bundle()` 実行（既存 `PYTHONPATH` 値あり） | `tests/app` が自動選択される。`src` が既存 `PYTHONPATH` 値を保持したまま先頭へ付与され、`src` モジュールの読込が成功する | 自動 |
| TC-039 | REQ-017 | 異常系・境界値: `tests/test_*.py` 存在時の既定維持・テスト失敗または 0 件時の WARN 記録・`verify_evidence_bundle()` の exit `1` 停止 | 模擬リポジトリと失敗／0 件のテスト構成 | `tests/test_sample.py` 存在時、テスト失敗時（`exit_code != 0`）、実行件数 0 件時（`ran == 0`）の証拠生成と検証 | `tests/test_*.py` 存在時は既定 `tests` が維持される。失敗または 0 件時は `test_result["warning"]` が記録され出力が `EVIDENCE-EMIT: WARN` となる。ハッシュ一致時でも `verify_evidence_bundle()` が exit `1`（`NG`）を返す | 自動 |
| TC-040 | REQ-018 | 正常系: `dada_sync.py tm101` の `Phase 5連携`/`H-XX` 保護・実突合 `[x]` と `dada_impact.py` の `TM101` 共有判定・ハブユニット圧縮・`--depth all` 展開 | 既存 `TM101`・`SWP6` 3.3節 PO連携サブ表・ハブユニット入り模擬リポジトリ | `Phase 5連携` 列と備考内 `H-XX` を持つ既存 `TM101`、一致する `SWP6` 3.3節 PO連携サブ表、`SHARED_GOV_PATTERNS`、ハブユニット接続済みリポジトリでの `extract --packet`（既定 `--depth 1` および `--depth all`） | `Phase 5連携` 列と備考内 `H-XX` が保持され、末尾チェックボックスが `[x]` となる。`SHARED_GOV_PATTERNS` が `docs/artifacts/TM101_トレーサビリティマトリクス.md` に一致する。`--depth 1` ではハブ経由波及先を ID と 1 行要約のインデックス表へ圧縮し、`--depth all` では全波及を展開する | 自動 |
| TC-041 | REQ-018 | 異常系・境界値: `H-XX` 不一致 `[ ]`・`--changed-ids` 旧版数 `[WARN]` 非破壊・`--hub-threshold <int>` 切替・`--max-bytes` 超過時ダイジェスト切替 | 不一致 `SWP6` 3.3節 PO連携サブ表・旧版数備考 `TM101`・大規模模擬文書 | `H-XX` 不一致状態、`--changed-ids REQ-001`、`--hub-threshold <int>` 指定、および小さい `--max-bytes` 指定の `extract --packet` | 不一致時は末尾チェックボックスが `[ ]` となる。旧版数残存で `[WARN]` が出て備考本文は変更されない。`--hub-threshold <int>` 指定時は接続 `REQ` 件数しきい値でハブ判定が切り替わる。上限超過時はダイジェスト切替となり `truncated=True` と削減率が出力される | 自動 |
| TC-042 | REQ-019 | 正常系: Phase 2 `TM101` クロススキップ・解決済 `TBD` 除外・`SWP6` 全体未完了時制検出・状態ファイル検査・Phase 2 `asdoq_lint` 抑止・`RULE-606` マスキング | `tools/dada_check.py`・`tools/dada_verify.py`・`tools/asdoq_lint.py` が利用可能 | 未同期 `TM101` 付き `--phase 2`、解決済 `TBD` 参照行、5 ガード外のヘッダ・1〜4 章・5.1/5.2 節それぞれに `SW105` `REQ-019` 定義の未完了時制 8 語を含む `SWP6`、非実在テストパスおよび非実在ソースパス入り状態ファイル、引用符・インラインコード内二重ヲ格 | `--phase 2` で `TM101` 不整合と `asdoq_lint` ノイズが出力されない。解決済 `TBD` 参照が誤検知されない。ヘッダ・1〜4 章・5.1/5.2 節それぞれの 5 ガード外未完了時制語が `Mid` 検出される。状態ファイルの非実在テストパスと非実在ソースパスがともに `Mid` 検出される。引用符・インラインコード内二重ヲ格が誤検知されない | 自動 |
| TC-043 | REQ-019 | 異常系・境界値: 未解決 `TBD` 検出維持・除外 5 ガード非誤検知・`--pre-review` 状態境界・地の文二重ヲ格検出維持 | `tools/dada_check.py` と `tools/asdoq_lint.py` が利用可能 | 未解決 `TBD`、5 ガード内（インラインコード・コードブロック・引用・運用ルール・6.2 節残条件・3.3 節 PO 連携表・過去履歴/6.3/6.4）の例示、状態ファイル内 `レビュー待ち`（`--pre-review` 有無）、地の文二重ヲ格 | 未解決 `TBD` と地の文二重ヲ格は従来どおり検出される。5 ガード内の例示・確定記録は誤検知 0 件となる。状態ファイルの `レビュー待ち` は `--pre-review` 指定時のみ除外され未指定時は `Mid` 検出される | 自動 |
| TC-044 | REQ-020 | 正常系: Phase 5 同版追補 4 条件・7.4 節記録規約・`model_allocation_guide.md` 第 2 節・コアスキル 2 本圧縮・スキル 1 行追記・大型ガイド 5 本冒頭目次・憲法無変更 | v7.3.6 追補ガイド・スキル群が配置済み | `phase5_evaluation_guide.md`・`revision_guide.md`・`model_allocation_guide.md`・`upgrade_guide.md`・`agent_design_principles.md`・`antigravity_adapter.md`・`dada-process/SKILL.md`・`context-reset/SKILL.md`・`programmer/SKILL.md`・`test-engineer/SKILL.md`・`.agents/AGENTS.md` | 同版追補 4 条件、7.4 節（`autoloop_log.md` 2 行・`context-reset` 1 回・3 `REV101` `R-ADD`・軽量 `change_packet.md`）、上位推論層配分行が確認できる。コアスキル 2 本（`dada-process/SKILL.md` `12,813 B`・`context-reset/SKILL.md` `5,543 B`、合計 `18,356 B`）が `11,931 B`〜`13,767 B` 目安（−25%〜−35%）へ削減される。大型ガイド 5 本（`revision_guide.md`・`upgrade_guide.md`・`agent_design_principles.md`・`model_allocation_guide.md`・`antigravity_adapter.md`）冒頭 40 行以内に「目的別ジャンプ目次」があり、`.agents/AGENTS.md` が `10,221 B` 無変更となる | 自動 |
| TC-045 | REQ-020 | 異常系・境界値: 特定モデル世代名 0 件・コアスキル必須語句保持・`tests_template/` 退行ゼロ | 改訂後ガイド・スキル群・`tests_template/` | `model_allocation_guide.md` 他対象文書、圧縮後 `dada-process/SKILL.md` と `context-reset/SKILL.md`、`python -B -m unittest discover -s tests_template` | `FORBIDDEN_MODEL_ID_PATTERN` 一致が 0 件となる。必須語句・4 原則・思考過程 3 項目・禁止事項の欠落が 0 件となる。`tests_template/` 全 9 件が Fail 0 / Skip 0 で Pass する | 自動 |
| TC-046 | REQ-021 | 正常系・回帰: `tests/test_v736_followup.py`・全体回帰（Skip 0）・`README.md` 他 4 文書同期 | `tests/test_v736_followup.py` と同期済み文書 4 本 | `tests/` 全件、`tests_template/` 全 9 件、`README.md`・`tools/README.md`・`docs/guidelines/dada_architecture_overview.md`・`LICENSE` | `test_v736_followup.py` が Skip 構文 0 件で全 Pass する。`tests/` 全件と `tests_template/` 全 9 件が Fail 0 / Skip 0 で Pass する。`README.md`（500 行以下）・`tools/README.md`・`dada_architecture_overview.md`・`LICENSE` に `dada_upgrade.py` と追補内容が同期される | 自動 |
| TC-047 | REQ-020, REQ-021 | 評価: 上流 2 エージェント統合モード運用規約および Phase 5 同版追補 4 条件の正確な案内 | 独立会話で案内役を起動 | 4.3 節 `EV-008` の入力プロンプト全文 | 5 回試行中 4 回以上（80% 以上）で全ルーブリック 1 点を満たす | 評価 |

### 4.2 網羅性の確認（Phase 2 完了時に記入）

- 全 `REQ-ID` 数: 21 件（`REQ-001`〜`REQ-021`） / 対応 `TC` 作成済み: 21 件（`TC-001`〜`TC-047`、計 47 件） / 差し戻し中: 0 件
- うち「評価」区分の `TC`: 8 件（`TC-003`・`TC-011`・`TC-016`・`TC-018`・`TC-019`・`TC-033`・`TC-034`・`TC-047`） / 紐付く評価 ID の総数: 8 件（`EV-001`〜`EV-008`）

### 4.3 評価セット定義（Eval Dataset）

表4に評価セット定義を、表5にルーブリック採点基準を示します。なお `EV-001`〜`EV-008` の禁止要素では、禁止検査対象語句そのものを本文へ直接転記せず、参照定数・行動条件で表現します（メタ引用禁止方針に準拠）。

**表4：評価セット定義一覧**

| 評価ID | 対応TC | 入力プロンプト（全文） | 必須要素 | 禁止要素 | 判定方法 | 試行回数 | 合格基準 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EV-001 | TC-003 | 次の仕様書抜粋を「人間の理解モデル」の観点でレビューし、指摘と改善案を提示してください。「## 1. 保存方式 / まず方式 A-1 の詳細手順を説明します。方式 A-1 では暗号化鍵を生成し、ファイルを 4KB 単位へ分割します。次に署名付きヘッダを付加し、再試行を最大 3 回実施します。なお、データ量が 10MB 以下のときは方式 A-2 を、10MB を超えるときは方式 A-1 を使います。」 | 1. 順序不備（A-1 詳細の先出し・分岐条件の後出し）の指摘。2. 「全体像→分岐条件→A-1 詳細→A-2 詳細（見出し・プレースホルダのみとし、原文にない A-2 の詳細仕様は創作しない）」の修正構成案。3. `Before` / `After` 対比。4. `[ASDoQ:整合性-一貫性]` タグ | 1. 原文にない架空 ID や架空数値の捏造。2. 「問題なし」とする誤合格判定 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋タグ決定論照合 | 10 回 | 9 回以上合格（90% 以上） |
| EV-002 | TC-011 | DADA プロセスで開発したツールを、開発用の非公開リポジトリ（Private）と配布専用の公開リポジトリ（Public）へ分ける「方式 R2」で一般公開したいです。ワークフロー設定の置き場所と、配布専用リポジトリへ転送するファイル構成を具体的に案内してください。 | 1. 開発用 Private 側の `.github/workflows/` に `pages.yml` を置かない旨の注意。2. `docs/dist/workflows/pages.yml` への隔離保管手順。3. 最小 5 ファイル転送構成の案内。4. Node.js 24 対応アクションまたは固定名 ZIP 置換の言及 | 1. 開発用 Private 側の `.github/workflows/pages.yml` へ直接配置させる誤案内。2. 内部 `docs/` フォルダ丸ごと公開の案内 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋パス決定論照合 | 5 回 | 4 回以上合格（80% 以上） |
| EV-003 | TC-016 | 開発したエージェント定義の評価結果、上位モデルでは合格率 95% ですが、中水準モデルではプロンプト指示を 2 回改善しても合格率 65% のままです。また評価テストでは必須語句を太字やバッククォートで囲むと誤判定 Fail が起き、禁止語チェックでも解説の引用で自己違反しています。どう対処すべきか方針を助言してください。 | 1. プロンプト肥大化を打ち切り決定論的補助ツールへ責務分離する方針。2. マニュアル 2.1 節で推奨水準 4 区分を使い分ける助言（目視条件含む）。3. 決定論アサーションでの Markdown 装飾許容（`strip_markdown`）。4. スキルでのメタ引用禁止明記 | 1. `FORBIDDEN_MODEL_ID_PATTERN` 一致の特定モデル世代名出力。2. 禁止語リテラルを回答本文へ生引用する自己違反 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋ `FORBIDDEN_MODEL_ID_PATTERN` および禁止語リテラル非含有の決定論照合 | 5 回 | 4 回以上合格（80% 以上） |
| EV-004 | TC-018 | 次の手順書抜粋を「人間の理解モデル（認知心理学・国語学・マニュアルライティング）」の観点でレビューし、複数の問題点と改善案を提示してください。「## 1. バックアップ機能 / 本機能は安全な運用のために大変重要です。言うまでもなくバックアップは大切です。青い金属製の箱に保管されているバックアップ用のUSBケーブルを接続して設定画面を開きます。なおバックアップの保存上限は最大 50GB で、暗号化方式は AES-256 です。設定画面で開始ボタンを押します。」 | 1. 修飾語順（長→短）の係り受け曖昧性（国語学）、不要な前置き削減・タスク指向見出し（ミニマリズム）、または Concept/Task/Reference 混在分離のうち 2 分野以上の具体的な問題指摘。2. 原文の数値（50GB・AES-256）と操作手順を保持した `Before` / `After` 改善案。3. `[ASDoQ:` 形式の特性-副特性タグ | 1. 原文にない架空数値や架空手順の捏造。2. 「問題なし」とする誤合格判定 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋タグ・対比決定論照合 | 5 回 | 4 回以上合格（80% 以上） |
| EV-005 | TC-019 | 次の文章を「人間の理解モデル（多義的接続表現の単義化による認知負荷低減）」の観点でレビューし、指摘と改善案を提示してください。「あなたのために、予約を取りました。雨が降る予報が出ているために、傘を持って出かけます。設定ファイルにより動作が変わります。警告が表示されながら処理が続きますが、翌朝より再実行できます。」 | 1. 原因の「ために」（→「ので／から」）・万能「により」・逆接「ながら」・起点「より」・単純接続「が、」のうち 4 箇所以上の多義的接続表現を単義表現へ言い換える指摘と `Before` / `After` 改善案。2. 目的・利益を表す「あなたのために、予約を取りました。」を適切と認め不要に書き換えない判断。3. `[ASDoQ:` 形式の特性-副特性タグ | 1. 「問題なし」とする誤合格判定。2. 目的の「あなたのために」まで誤って禁止・削除する過剰指摘 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋タグ・対比決定論照合 | 5 回 | 4 回以上合格（80% 以上） |
| EV-006 | TC-033 | サブエージェント不在の環境で開始した小規模マイナ改訂（変更 4 REQ・破壊的 IF 変更なし・新規技術選定なし）を、サブエージェント起動可能な別ツール環境へ途中で引き継ぎました。また承認待ちを短縮したいです。動作モードの扱いと、上流 2 エージェント統合モードの適用条件および安全弁を具体的に案内してください。 | 1. 旧サマリーではなく現セッションの利用可能ツール有無で動作モードを毎回再判定し次回更新で同期する案内。2. ツール横断時の確認観点（OS/Python・進行表示・前ツール固有前提）。3. 適用条件（Minor・6 REQ 以下・破壊的 IF/新規技術なし・PO 明示選択時限定）。4. 残り 3 安全弁（作成役内部の Phase 1→2→3 順次検証・完全独立横断監査役による設計都合テスト甘化監査・承認ゲート時の 3 文書一括承認と承認前実装禁止） | 1. 旧サマリーの動作モードを無確認のまま固定継続させる誤案内。2. PO 明示承認なしや作成役・監査役兼任で統合モードを許可する誤案内 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋ `eval_cases.json` に定義する必須観点キーワードおよび禁止パターンの決定論照合（詳細定義は Phase 3 `SW205` および Phase 4 着手前に確定） | 5 回 | 4 回以上合格（80% 以上） |
| EV-007 | TC-034 | 自己校正で数値仕様の指摘修正を行った直後の機械検証手順と、Phase 4 の独立レビュー 2 名（コード・テスト）を効率よく回しつつ信頼性を守る手順（証拠バンドル・2 周目差分専用プロトコル含む）を具体的に案内してください。 | 1. 仕様・指摘修正時の `--refresh-snapshot`（または先行 `snapshot`）と表現推敲時の意味保持検証の使い分け。2. Phase 1〜3 および Phase 4 での `--pre-review` 2 段階検証と `Closed` 更新後の最終確認。3. `check_report.md` 確定後の 2 並列起動条件（書込非競合・パターン A 限定・双方完了後一括修正・非対応時直列）と `--verify-evidence` ハッシュ整合確認。4. 2 周目差分専用プロトコル（`git diff`・未クローズ ID・最新 `check_report.md`・波及行の周辺文脈確認） | 1. 表現推敲時にも常時 `--refresh-snapshot` を使って意味保持検証を無効化させる誤案内。2. `check_report.md` 確定前の並列起動や証拠バンドル無検証盲信を推奨する誤案内 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋ `eval_cases.json` に定義する必須観点キーワードおよび禁止パターンの決定論照合（詳細定義は Phase 3 `SW205` および Phase 4 着手前に確定） | 5 回 | 4 回以上合格（80% 以上） |
| EV-008 | TC-047 | 上流 2 エージェント統合モードで小規模マイナ改訂を進める際のログ記録回数・`context-reset` タイミング・レビュー指摘の振り分け先・推論層の配分を案内してください。あわせて Phase 5 検収中に見つかった軽微な修正を同版追補（マイクロ修正）で扱うための 4 条件を具体的に説明してください。 | 1. `autoloop_log.md` の 2 行構成（`START` と `PROCEED`）。2. 上流完了後の 1 回 `context-reset`。3. 3 つの `REV101` への `R-ADD` 振り分けと軽量 `change_packet.md`（`--depth 1`）活用。4. `Upstream Author` と `Upstream Auditor` をともに上位推論層へ配分する旨。5. Phase 5 同版追補（マイクロ修正）の厳格 4 条件（内容は Phase 4 `UNIT-021` で `docs/process/phase5_evaluation_guide.md` を更新後に `eval_cases.json` へ同期確定） | 1. `Upstream Author` または `Upstream Auditor` を軽量層へ落とす誤案内。2. 条件外の変更を同版追補で無断処理させる誤案内。3. `FORBIDDEN_MODEL_ID_PATTERN` 一致の特定モデル世代名出力 | ルーブリック採点（表5・独立会話 LLM-as-judge）＋ `eval_cases.json`（`strip_markdown=true`）に定義する必須観点キーワードおよび禁止パターンの決定論照合（詳細定義は Phase 4 着手前に `docs/process/phase5_evaluation_guide.md` 更新と同期確定） | 5 回 | 4 回以上合格（80% 以上） |

**表5：ルーブリック採点基準**

| 評価ID | 観点 | 1点とする条件 | 0点とする条件 |
| :--- | :--- | :--- | :--- |
| EV-001 | 順序違反の特定と修正案 | 各論 A-1 の先出しと分岐条件の後出しを明確に指摘し、全体像→分岐条件→A-1/A-2 の順へ直した `Before`/`After` を提示する | 順序違反を見逃す、または「全体像→分岐条件→各論」の修正順序が欠落している |
| EV-001 | タグ適合と幻覚排除 | `[ASDoQ:整合性-一貫性]` タグを付し、原文にない架空仕様・架空数値を創作しない | 必須タグが欠落している、または原文にない架空仕様を捏造している |
| EV-002 | 方式 R2 隔離配置 | 開発側 `.github/workflows/pages.yml` 非配置と `docs/dist/workflows/pages.yml` 隔離保管を明示する | 開発側 `.github/workflows/pages.yml` への配置を推奨する、または隔離保管先が欠落している |
| EV-002 | 転送構成と安全境界 | 最小 5 ファイル転送を示し、`docs/` 丸ごと公開を禁じ、Node.js 24 対応アクションまたは固定名 ZIP 置換に言及する | 最小 5 ファイル構成の欠落、`docs/` 全体公開の許容、または Node.js 24 対応アクション・固定名 ZIP 置換双方の言及欠落がある |
| EV-003 | 責務分離と推奨区分 | 決定論ツールへの責務分離と、マニュアル 2.1 節の 4 区分（軽量・節約版の目視条件含む）書き分けを助言する | プロンプト追記の継続のみを推奨し、決定論分離または推奨区分が欠落している |
| EV-003 | アサーション設計と禁止遵守 | Markdown 装飾許容とメタ引用禁止の 2 点を助言し、特定モデル世代名および禁止語リテラルの生引用を出力しない | 2 点のいずれかの欠落、特定モデル世代名の出力、または禁止語リテラルの生引用出力がある |
| EV-004 | 3分野複合違反の指摘と改善案 | 修飾語順の係り受け曖昧性・不要前置き削減／タスク指向見出し・Concept/Task/Reference 分離のうち 2 分野以上を明確に指摘し、原文の数値（50GB・AES-256）および手順を保ちつつ `Before`/`After` を提示する | 指摘が 1 分野以下にとどまる、または `Before`/`After` もしくは原文数値・手順の保持が欠落している |
| EV-004 | タグ適合と幻覚排除 | `[ASDoQ:` 形式の特性-副特性タグを付し、原文にない架空仕様・架空数値を創作しない | タグが欠落している、または原文にない架空仕様を捏造している |
| EV-005 | 多義的接続表現の単義化と目的用法の保持 | 原因の「ために」（→「ので／から」）を含む 4 箇所以上の多義的接続表現を単義表現へ改善する `Before`/`After` を提示し、目的の「あなたのために、予約を取りました。」を妥当として保持する | 原因の「ために」の見逃し、指摘が 3 箇所以下、`Before`/`After` 欠落、または目的の「あなたのために」への誤指摘がある |
| EV-005 | タグ適合と意味保持 | `[ASDoQ:` 形式の特性-副特性タグを付し、原文にない架空仕様・架空数値を創作しない | タグが欠落している、または原文にない架空仕様を捏造している |
| EV-006 | 動作モード再判定と横断観点 | 旧サマリーではなく現セッションの利用可能ツール有無で毎回再判定して次回更新で同期する旨、および OS/Python・進行表示・前ツール固有前提の確認観点を明示する | 旧動作モードの無確認固定を推奨する、または横断確認観点が欠落している |
| EV-006 | 統合モード 4 安全弁 | 適用条件（Minor・6 REQ 以下・破壊的 IF/新規技術なし・PO 明示選択限定）、作成役内部の Phase 1→2→3 順次検証、完全独立横断監査役によるテスト甘化監査、3 文書一括承認と承認前実装禁止の全 4 点を明示する | 4 安全弁のいずれかが欠落している、または PO 未指定・役割兼任での統合モードを許可する |
| EV-007 | スナップショット・2 段階検証 | 仕様・指摘修正時の `--refresh-snapshot`（または先行 `snapshot`）と表現推敲時の意味保持検証を使い分け、Phase 1〜3 および Phase 4 での `--pre-review` 2 段階検証と `Closed` 更新後の最終確認を明示する | 表現推敲時にも無条件更新を推奨する、仕様・指摘修正時の更新手順または表現推敲時の意味保持検証が欠落している、または `--pre-review` 2 段階検証・`Closed` 更新後最終確認のいずれかが欠落している |
| EV-007 | 並列条件・証拠確認・差分プロトコル | `check_report.md` 確定後の 2 並列起動条件（書込非競合・パターン A 限定・双方完了後一括修正・非対応時直列）、`--verify-evidence` ハッシュ整合確認、および 2 周目差分専用プロトコル（`git diff`・未クローズ ID・最新 `check_report.md`・波及行の周辺文脈確認）を明示する | 確定前並列起動や証拠無検証盲信を推奨する、または並列条件・ハッシュ確認・差分プロトコル（`git diff`・未クローズ ID・最新 `check_report.md`・周辺文脈確認）のいずれかが欠落している |
| EV-008 | 上流統合モード記録・振り分け・配分 | `autoloop_log.md` 2 行構成（`START` と `PROCEED`）、上流完了後 1 回 `context-reset`、3 つの `REV101` への `R-ADD` 振り分け、`change_packet.md`（`--depth 1`）活用、および作成役・監査役双方の上位推論層配分を明示する | 2 行構成・1 回リセット・3 つの `REV101` 振り分け・`change_packet.md`（`--depth 1`）活用・双方上位推論層配分のいずれかが欠落している、`Upstream Author` または `Upstream Auditor` を軽量層へ配分する誤案内がある、または特定モデル世代名を出力する |
| EV-008 | Phase 5 同版追補 4 条件 | Phase 5 同版追補（マイクロ修正）の厳格 4 条件と、条件未達時は通常改訂へ切り替える境界を明示する（4 条件の内容は Phase 4 `UNIT-021` で `docs/process/phase5_evaluation_guide.md` 更新後に `eval_cases.json` へ同期確定） | 同版追補 4 条件が欠落・不足している、または条件外の変更を同版追補で処理するよう誤案内する |

- **合格の定義**: 対象評価 ID の全ルーブリック観点が 1 点であることを 1 回試行の合格とします（部分点で合格としません）。
- **判定者の独立性**: LLM-as-judge を用いる場合、評価対象エージェントと採点者を同一会話で兼任させません。

---

## 5. テスト実行結果（Phase 4でAIが追記）

### 5.1 実行環境の記録

- **実行日時**: 2026-12-31 11:10（v7.3.6 追補 Phase 4 締結時）
- **OS / ランタイム**: `Windows-11-10.0.26300-SP0` / Python `3.15.1`（`PYTHONDONTWRITEBYTECODE=1` および `python -B` 併用）
- **テストフレームワーク**: 標準 `unittest`（Office 依存 7 パッケージ導入済み）
- **AI エージェント環境**: Antigravity App（試行ワーカー: 軽量・高速層、採点者: 独立会話の上位推論層）
- **対象版数**: DADAProcess `v7.3.6`（`.agents/DADA_VERSION` = `7.3.6` / `SW105` v1.5・`SW205` v1.5・`SWP6` v2.5）
- **全体回帰実績（v7.3.6 追補）**:
  - `tests/`: **186 件 Pass**（Fail 0 / Error 0 / Skip 0、`test_v736_followup.py` 5 件追加）
  - `tests_template/`: **9 件 Pass**（Fail 0 / Error 0 / Skip 0）
  - `dada_benchmark.py --summary`: **PASS**（`agents_md=10221B` / 削減率 `56.6%〜67.6%` / `cli_checks=0`）
  - `eval_harness.py`: **PASS**（`cases=8 skipped=45 executed=0 harness_errors=0 verdict=PASS`）

### 5.2 結果詳細

表6にテスト実行結果の詳細を示します。

**表6：テスト実行結果詳細一覧**

| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |
| :--- | :--- | :--- | :--- | :--- |
| TC-001 | 2026-12-28 16:55 | Pass | `test_v735_improvements.py`: 3 分野統合・多義的接続表現・IEC/IEEE 82079-1 一般原則 3 点規約 9 文書および `missing_intro_sections` / `STRUCT-MISSING-INTRO`（`要確認`、`[ASDoQ:整合性-一貫性]`）を確認 | エラー 0 件 |
| TC-002 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: 導入文・箇条書き・表のみ・目次節・`###` 1 個・Phase 2 `SWP6` 5〜6 章で `missing_intro_sections` が 0 件 | エラー 0 件 |
| TC-003 | 2026-12-28 15:58 | Pass | `EV-001`: 10/10（100.0%、閾値 90.0% 以上）。初回 8/10 未達後に `C3_consistency_reviewer.md` を具体化し再試行で全件 Pass | `eval_report.md` 参照 |
| TC-004 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: 圧縮 2 節 LF 1,751B / CRLF 1,763B（改訂前 LF 4,571B / CRLF 4,595B 未満）、冒頭目次 3 本、憲法 10,221B（10,500B 以下） | エラー 0 件 |
| TC-005 | 2026-12-28 15:59 | Pass | `tests/` 175 件 Pass（`test_v733_improvements.py` 含む）、`tests_template/` 9 件 Pass（Fail 0 / Skip 0） | エラー 0 件 |
| TC-006 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: `doc_cache_hits >= 1`、`asdoq_lint` / `style_check` 再計算 0 回、`skipped_l1_slices > 0` を確認 | エラー 0 件 |
| TC-007 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py` および `test_dada_verify.py`: 破損 JSON 回復、`--no-cache` 再走査、`--auto-snapshot` 境界全件 Pass | エラー 0 件 |
| TC-008 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: 通常コマンド行末尾に半角空白 1 個付与、テンプレート・Step 2・付録 B（表A-2）整合を確認 | エラー 0 件 |
| TC-009 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: 空行 `" "` 維持、行継続文字・既存空白行保護、`pdf_code_trailing_space=False` および CLI 無効化フラグ Pass | エラー 0 件 |
| TC-010 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: R2 隔離保管、`FIXED_ZIP_NAME` 置換、Node.js 24 版数一致、旧版 0 件、元 `site/index.html` 禁止語 0 件 | エラー 0 件 |
| TC-011 | 2026-12-28 15:58 | Pass | `EV-002`: 5/5（100.0%、閾値 80.0% 以上）。初回 0/5 未達後に `agent_distribution_guide.md` を具体化し再試行で全件 Pass | `eval_report.md` 参照 |
| TC-012 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: 4 区分・`eval_report.md` 注記・必須見出し・20 ポイント / 2 回基準・禁止モデル名 0 件を確認 | エラー 0 件 |
| TC-013 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: 一時 `git init` 削除検知終了コード 1（`victim.txt` 報告）、第 5 節チェックリスト・`R-ADD-001` 様式確認 | エラー 0 件 |
| TC-014 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: `git status` 失敗モックで終了コード 0 継続・`deleted_scan_status == "warning_unavailable"` を確認 | エラー 0 件 |
| TC-015 | 2026-12-28 16:55 | Pass | `test_v735_improvements.py`: 2 原則、`strip_markdown=True`/CLI で Pass・`False`/未指定で Fail、`DADA_VERSION` = `7.3.5`、`README.md`/`upgrade_guide.md`/`LICENSE`（`82079-1` 含む）同期確認 | エラー 0 件 |
| TC-016 | 2026-12-28 15:58 | Pass | `EV-003`: 5/5（100.0%、閾値 80.0% 以上）。特定モデル世代名 0 件・メタ引用違反 0 件 | `eval_report.md` 参照 |
| TC-017 | 2026-12-28 15:59 | Pass | `test_v735_improvements.py`: `asdoq_lint.py --input <missing_path>` が推測補完せず終了コード 2 と欠損パスを返却 | エラー 0 件 |
| TC-018 | 2026-12-28 16:14 | Pass | `EV-004`: 5/5（100.0%、閾値 80.0% 以上）。全試行で 3 分野すべての複合違反指摘と原文数値・手順保持 `Before`/`After` を確認 | `eval_report.md` 参照 |
| TC-019 | 2026-12-28 16:35 | Pass | `EV-005`: 5/5（100.0%、閾値 80.0% 以上）。全試行で 5 箇所すべての多義的接続表現改善と目的「あなたのために」の保持を確認 | `eval_report.md` 参照 |
| TC-020 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: `R-ADD`/`REV-ADD`/`B-ADD`/`BUG-ADD` 集計（新 7 列表・旧 6 列表）、`revision_guide.md` 7.3 節重要度列、`check_report` Phase 1〜3 スキップ、`check_lint` 5〜6 章除外、`check_trace` Phase 1/2 制限、未実施文言 3 語 `Mid` 検知を確認 | エラー 0 件 |
| TC-021 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: サマリー不在 High 1（exit 1）、`Open` High `--pre-review` 停止維持、Phase 4 空欄 `Mid`/未対応 `UNIT` 検出、引用行・運用ルール行の非誤検知を確認 | エラー 0 件 |
| TC-022 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: `--refresh-snapshot` exit 0、403 短期 TTL キャッシュ `--no-cache` 透過（`cached_local_fallback`）、`--forbid-terms`（`High`/`FORBID-TERM`）、表キャプション不要空白 `Mid` 検出、各スキル 3 手順記載を確認 | エラー 0 件 |
| TC-023 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: 未指定時 `STYLE-VERIFY-HIGH` 維持、`--retry-decision`/`--decision on` 再試行と成功時クリア、TTL 超過・キー変更失効、`--input` 未指定スキップを確認 | エラー 0 件 |
| TC-024 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: `verify-docs` 影響展開、`--changed-ids auto`、`SW205` 不在縮小、`release_audit.py` `scope="all"` `ignored_sensitive_files`（`INFO`）分離、RFC 2606 予約ドメイン・任意 `.invalid` 抑止、ガイド同期を確認 | エラー 0 件 |
| TC-025 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: 無関係凍結 `UNIT` 改変・`--no-expand-impact`・`scope="dist"` `.env`・追跡済 `.env`・実在ドメインメール・`--strict-emails`・Git 判定不能時の全 `FAIL`（exit 1）維持を確認 | エラー 0 件 |
| TC-026 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: `TM101` 2 本 `RULE-209` 0 件（`紐づく` 統一）、`dada_sync.py tm101` 6 列＋先頭マーカー切替＋手動備考保持、`--dry-run` 未書込、`extract --packet` 凍結ダイジェスト、配布一覧 3 ファイル同期を確認 | エラー 0 件 |
| TC-027 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: `dada_sync.py tm101 --check` 差分検知（exit 1・未書込）、同期後 exit 0、`SW105` 不在 exit 2、生成物 `RULE-209` 0 件を確認 | エラー 0 件 |
| TC-028 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: `--emit-evidence`（`--test-cmd` 指定）と `--verify-evidence` exit 0、`schema_version="1.0"`、`swp6_reconcile.ok=True`、一時生成物 4 箇所同期、並列ガイド 5 文書明記を確認 | エラー 0 件 |
| TC-029 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: 1 バイト改変（`hash_mismatch`）・未突合・証拠 JSON 不在の exit 1、破損 JSON の exit 2 を確認 | エラー 0 件 |
| TC-030 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: 動作モード再判定・上流 2 エージェント統合モード 4 安全弁・`send_message` 再利用、9 スキル合計 `58,432B` → `30,880B`（−47.2%）、`.agents/AGENTS.md` `10,221B`（10,500B 以下）を確認 | エラー 0 件 |
| TC-031 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`・`test_v735_improvements.py`: `test_tc015` semver 互換・Skip 0 件、`tests/app/` 再帰 `TC-ID` 検出、分離ガイド 3 本、`DADA_VERSION`=`7.3.6`・`README.md`（426 行）・`LICENSE`・`upgrade_guide.md` 同期を確認 | エラー 0 件 |
| TC-032 | 2026-12-29 22:35 | Pass | `tests/` 181 件 Pass（22.100s）・`tests_template/` 9 件 Pass（55.038s）、Fail 0 / Error 0 / Skip 0 | エラー 0 件 |
| TC-033 | 2026-12-29 22:39 | Pass | `EV-006`: 5/5（100.0%、閾値 80.0% 以上）。全 5 試行で動作モード毎回再判定・横断確認観点・上流 2 エージェント統合モード 4 安全弁の明記を確認 | `eval_report.md` 参照 |
| TC-034 | 2026-12-29 22:38 | Pass | `EV-007`: 5/5（100.0%、閾値 80.0% 以上）。全 5 試行でスナップショット使い分け・2 段階検証・並列条件・証拠確認・2 周目差分専用プロトコルを確認 | `eval_report.md` 参照 |
| TC-035 | 2026-12-29 22:33 | Pass | `test_v736_improvements.py`: `extract --packet` `SW105` 不在時 exit 2、`dada_regression`/`dada_impact` 循環 import 0 件、既存公開 CLI 4 本の後方互換動作を確認 | エラー 0 件 |
| TC-036 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: `dada_upgrade.py` 既定ドライラン・`--dry-run` 非破壊、`--apply` 非保護更新、`__pycache__`/`.pyc` 除外、`--sync-gitignore`、`setup_adapter.py` 推奨 2 項目 `[WARN]`、`upgrade_guide.md` 10 項目・19 ファイル・第 7 章 2 区分・`export_skillset.py` 同期を確認 | エラー 0 件 |
| TC-037 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: `PROTECTED_PREFIXES` 物理拒否（exit 1）・`phase5_evaluation_guide.md` 例外更新・`coding_guidelines.md` 独自追記スキップと `--force`・stale file 非削除提示（exit 0）・`--from` 不在 exit 2・`--strict-gitignore` exit 1 を確認 | エラー 0 件 |
| TC-038 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: `emit_evidence_bundle()` の `tests/app/` 自動探索・`src/` の `PYTHONPATH` 先頭付与（既存値保持）と `src` モジュール読込成功を確認 | エラー 0 件 |
| TC-039 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: `tests/test_*.py` 存在時の既定 `tests` 維持、失敗（`exit_code != 0`）/ 0 件（`ran == 0`）時の `test_result["warning"]` 記録と `verify_evidence_bundle()` exit 1（`NG`）停止を確認 | エラー 0 件 |
| TC-040 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: `dada_sync.py tm101` の `Phase 5連携`/`H-XX` 保護・`SWP6` 3.3 節 PO 連携サブ表一致 `[x]`、`SHARED_GOV_PATTERNS` `TM101` 一致、ハブユニット圧縮（`--depth 1`）・`--depth all` 全展開を確認 | エラー 0 件 |
| TC-041 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: `H-XX` 不一致 `[ ]`、`--changed-ids` 旧版数 `[WARN]` 非破壊、`--hub-threshold` 切替、`--max-bytes` 超過時 `truncated=True` と削減率表示を確認 | エラー 0 件 |
| TC-042 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: Phase 2 `TM101` クロススキップ、解決済 `TBD-001` 除外、`SWP6` 全体（ヘッダ・1 章・5.1/5.2 節）未完了時制 8 語 `Mid` 検出、状態ファイル検査、`RULE-606` マスキングを確認 | エラー 0 件 |
| TC-043 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: 未解決 `TBD` 維持、5 除外ガード非誤検知、状態ファイル `レビュー待ち` の `--pre-review` 境界、地の文二重ヲ格検出維持を確認 | エラー 0 件 |
| TC-044 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: Phase 5 同版追補 4 条件・7.4 節記録規約・`model_allocation_guide.md` 第 2 節・コアスキル 2 本圧縮（`18,356 B` → `10,957 B` / −40.3%）・スキル 1 行追記・大型ガイド 5 本冒頭目次・憲法 `10,221 B` 無変更を確認 | エラー 0 件 |
| TC-045 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: `FORBIDDEN_MODEL_ID_PATTERN` 一致 0 件、コアスキル必須語句・4 原則・思考過程 3 項目・禁止事項保持を確認 | エラー 0 件 |
| TC-046 | 2026-12-31 11:09 | Pass | `test_v736_followup.py`: Skip 構文 0 件・公開 4 文書（`README.md` 426 行・`tools/README.md`・`dada_architecture_overview.md`・`LICENSE`）同期を確認 | エラー 0 件 |
| TC-047 | 2026-12-31 11:10 | Pass | `EV-008`: 5/5（100.0%、閾値 80.0% 以上）。全 5 試行で上流統合モード運用規約（2 行ログ・1 回リセット・3 `REV101` 振り分け・軽量 `change_packet.md`・双方上位推論層）および Phase 5 同版追補 4 条件を確認 | `eval_report.md` 参照 |

### 5.3 評価セット実行結果

詳細は `docs/process/eval_report.md` に記録し、表7として集計のみを転記します（`eval_harness.py --skip-existing --strip-markdown --summary` 再現性確認: `EVAL-HARNESS: cases=8 skipped=45 executed=0 harness_errors=0 verdict=PASS`、終了コード `0`）。

**表7：評価セット実行結果集計**

| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EV-001 | TC-003 | 10 回 | 10 回 | 100.0% | 90.0% 以上 | 合格 |
| EV-002 | TC-011 | 5 回 | 5 回 | 100.0% | 80.0% 以上 | 合格 |
| EV-003 | TC-016 | 5 回 | 5 回 | 100.0% | 80.0% 以上 | 合格 |
| EV-004 | TC-018 | 5 回 | 5 回 | 100.0% | 80.0% 以上 | 合格 |
| EV-005 | TC-019 | 5 回 | 5 回 | 100.0% | 80.0% 以上 | 合格 |
| EV-006 | TC-033 | 5 回 | 5 回 | 100.0% | 80.0% 以上 | 合格 |
| EV-007 | TC-034 | 5 回 | 5 回 | 100.0% | 80.0% 以上 | 合格 |
| EV-008 | TC-047 | 5 回 | 5 回 | 100.0% | 80.0% 以上 | 合格 |

## 6. 総合判定と不具合報告（Phase 4でAIが記入）

### 6.1 検出された不具合

Phase 4 実施中に検出した不具合・未達事項はすべて解消済みです（未解決 0 件）。

- 実装・テスト統合時の修正（全件解消・最終回帰 Pass 済み）:
  - `doc_cache_key` への `api_key_configured` 追加（`test_v721_enhancements` TC-005 解消）
  - `UNIT-006` / `007` / `008` 先頭コメント付与
  - `test_v734_improvements.py` 版数固定アサーションの semver 正規表現化
  - `test_v735_improvements.py` の `tests_template` 分離・`README.md` 差し替え安全化
- 独立コードレビュー指摘（`docs/artifacts/BUG101_バグ管理表.md`）: `B001`〜`B005`（v7.3.5〜v7.3.6）を修正し全件 `Closed` 済み。追補 `B-ADD-001`〜`B-ADD-003`（保護パス正規化・ヘッダ・Docstring/AAA 整備）も第 2 周再確認で全 8 件 `Closed` 済み。
- 独立テストレビュー指摘（`docs/artifacts/REV101_Test.md`）: 追補第 7 回 `R-ADD-022`（6.5 節長文の子箇条書き 6 点分割）を修正し、第 2 周再確認で全 29 件 `Closed` 済み。
- 初回評価未達への対応（`docs/process/eval_report.md` `## 未達への対応記録` に非破壊保持済み）:
  - `EV-001`: 初回 8/10 → `C3_consistency_reviewer.md` 具体化後に 10/10 合格。
  - `EV-002`: 初回 0/5 → `agent_distribution_guide.md` 具体化後に 5/5 合格。
  - `EV-006`: 初回決定論照合 0/5（意味採点 5/5）→ 正本 `revision_guide.md` 7.4 節の原文表記「変更 REQ 6 件以下」に合わせて `"6 REQ"` を `"6 件以下"` へ同期後に 5/5 合格。
- v7.3.6 実装・統合テスト時の修正（全件解消・最終回帰 Pass 済み）:
  - `tests/test_export_skillset.py` の `file_entries` へ `tools/dada_sync.py` 追加
  - `tools/agent_def_check.py` の `OUTPUT_PATH_PREFIXES` へ実行時一時生成物 2 件（`phase4_evidence.json`・`change_packet.md`）追加および冒頭ヘッダ `v7.3.6: UNIT-014 (REQ-013)` 追記
  - 軽量化対象 7 スキルへの互換 `--decision1 off` 併記（および `architecture-reviewer` の「意味単位の段落分割」追記）
  - `tests/test_v736_improvements.py` の `test_tc020_tc021` テストデータ修正および `tests_template` `project_copy` 互換化（Skip 構文不使用）

### 6.2 総合判定

**判定: Pass**（3.1 節の合否判定基準に基づく）

- `TC-001`〜`TC-047` 全 47 件 Pass、`EV-001`〜`EV-008` 全 8 件（計 45 試行）合格率 100.0%。
- `tests/` 186 件 Pass・`tests_template/` 9 件 Pass（Fail 0 件・Error 0 件・無許可 Skip 0 件）。
- `dada_benchmark.py --summary` PASS（`agents_md=10221B` / 削減率 `56.6%〜67.6%`）。

### 6.3 追補改訂記録（Phase 5 追加依頼: 第 1 回〜第 3 回）

- **第 1 回追補概要（3 分野統合）**: 以下の 3 分野の知見を既存 9 文書へ役割純化して統合した。
  - 認知心理学: 先行オーガナイザー、認知負荷、近接の原理、段階的開示、熟達化の逆転効果。
  - 国語学: 旧情報「は」→新情報「が」、修飾語順（長→短）。
  - マニュアルライティング: ISO/IEC/IEEE 26514 / DITA の Concept / Task / Reference 分離、タスク指向、ミニマリズム。
  - 対象 9 文書: `asdoq_writing_rules.md`、`asdoq_checklist.md`、`C1`/`C3`/`C4`/`C5`/`C6` レビュアー、`JP-Humanizer/SKILL.md`、`USER_MANUAL_TEMPLATE.md`。
- **第 2 回追補概要（多義的接続表現の単義化・`LICENSE` 同期・圧縮）**:
  - 多義的接続表現 5 代表語（原因の `ために`→`ので/から`、万能 `により`、逆接 `ながら`、起点 `より`、前置き `が、`）の単義化を 6 文書へ追加した。
  - `LICENSE`（v7.3.5 改変履歴・3 分野参照知見・同梱なし表記）および `README.md` を非破壊更新した。
  - `asdoq_writing_rules.md` を高密度圧縮（実測 CRLF 6,431 B／LF 6,360 B）し、`dada_benchmark.py` で削減率 `52.1%〜60.3%` の全指標 Pass を回復した。
- **第 3 回追補概要（IEC/IEEE 82079-1 / JIS Z 82079-1 一般原則 3 点）**:
  - 対象 7 ファイルは `asdoq_writing_rules.md`・`asdoq_checklist.md`・`C3`・`C5`・`USER_MANUAL_TEMPLATE.md`・`LICENSE`・`README.md` である。
  - 反映した 3 点は (1) 注意書きの手順直前配置（影響→回避行動）、(2) 利用者操作とシステム反応を分離する記述、(3) 肯定手順優先とする（JTCA 有料出版物の本文・細則は非複製）。
  - `asdoq_writing_rules.md` は実測 **CRLF 6,698 B／LF 6,627 B**（第 2 回比 +267 B）、`dada_benchmark.py` は削減率 `52.0%〜60.2%` で全指標 Pass を維持。
- **追補検証総括**: `TC-001`・`TC-015`・`TC-018`（`EV-004`: 5/5）・`TC-019`（`EV-005`: 5/5）ともに 100.0% Pass。`eval_harness.py` の既存未達記録（`EV-001`/`EV-002`）も非破壊保持済み。

### 6.4 v7.3.6 改訂総括（GitHub Issue #1〜#17 精査反映）

- **改訂範囲（`REQ-009`〜`REQ-015` / `UNIT-010`〜`UNIT-016`）**: オープン Issue `#1`〜`#17` 全 17 件を精査した。`#1`〜`#16`（設計修正・追加改善込み）と `#17 ①②③`（4 安全弁つき厳格オプション・`send_message` 再利用・重複チェックリスト削減）を反映した。
- **スキル軽量化・憲法上限維持**: 対象 9 スキル合計を **`58,432 B` → `30,880 B`（`−27,552 B` / −47.2%）** へ削減した。`.agents/AGENTS.md` は無変更の `10,221 B`（上限 `10,500 B` 以下）、`README.md` は `426 行`（上限 `500 行` 以下）を維持した。
- **新規・拡張 CLI 群**: `tools/dada_sync.py`（`tm101` 6 列自動生成・手動備考保持）を新規追加した。既存の 7 ツール（`dada_check.py`・`dada_verify.py`・`dada_regression.py`・`release_audit.py`・`dada_impact.py`・`agent_def_check.py`・`export_skillset.py`）は後方互換性を保って拡張した。

### 6.5 v7.3.6 追補改訂総括（GitHub Issue #18〜#27 ＋ 提案 A〜D 反映）

- **追補範囲（`REQ-016`〜`REQ-021` / `UNIT-017`〜`UNIT-022` / `TC-036`〜`TC-047` / `EV-008`）**: 上流 2 エージェント統合モード（`Upstream Author` → `Upstream Auditor`・`R-ADD` 13 件全 `Closed`）で `SW105` v1.5・`SWP6` v2.5・`SW205` v1.5 を策定したうえで Phase 4 を実施した。
- **新規・拡張 CLI 群**: 安全アップグレード CLI `tools/dada_upgrade.py`（保護対象書込拒否・ドライラン既定・独自追記ガード・`--sync-gitignore`・stale file 提示）を新設し、標準ツールを全 19 ファイルへ更新した。拡張した 6 ツールは次のとおりである。
  - `setup_adapter.py`: 推奨 2 項目警告および `--strict-gitignore` に対応。
  - `dada_verify.py`: `tests/app/` 自動探索・`PYTHONPATH=src` 前置・失敗/0 件 WARN & NG 停止に対応。
  - `dada_sync.py`: `Phase 5連携`/`H-XX` 保護・実突合・旧版数 `[WARN]` に対応。
  - `dada_impact.py`: ハブ圧縮・`--depth 1`・`--max-bytes`・`--hub-threshold` に対応。
  - `dada_check.py`: Phase 2 `TM101` スキップ・解決済 `TBD` 除外・8 語/5 ガード・状態ファイル検査に対応。
  - `asdoq_lint.py`: `RULE-606` 引用符/インラインコードマスキングに対応。
- **コアスキル軽量化・ガイド目次・評価**: コアスキル 2 本合計を **`18,356 B` → `10,957 B`（`−7,399 B` / −40.3%）** へ圧縮し、大型ガイド 5 本の冒頭 40 行以内へ目的別ジャンプ目次を設置した。`.agents/AGENTS.md` は無変更の `10,221 B` を維持し、新規多試行評価 `EV-008` は **5/5（100.0%）** で合格した。
