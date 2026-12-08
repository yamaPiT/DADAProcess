# SWP6 ソフトウェア総合テスト仕様書・報告書（エージェント定義版・二重評価仕様書）

- **文書ID**: SWP6
- **開発対象**: エージェント定義
- **プロジェクト名**: DADA Process v7.2.4 改訂開発
- **版数**: 2.0
- **最終更新日**: 2026-12-08
- **承認状態**: 報告書承認済

## 1. テストの概要と目的
### 1.1 目的
本総合テスト仕様書は、DADA Process v7.2.4 改訂における 2 種類の品質を保証する。1 つ目は決定論的なプログラムレイヤー（`package_release.py`・`dada_verify.py`・`dada_impact.py`・`dada_check.py`）の仕様適合性である。2 つ目は確率的に振る舞う自然言語レイヤー（配布入口・個人情報保護・アップグレード案内・省コスト開発指針）の安定性である。

### 1.2 参照ドキュメント
- `docs/artifacts/SW105_ソフトウェア要求仕様書.md`（版数: 1.0）
- `docs/guidelines/agent_design_principles.md`

### 1.3 対象範囲とバージョン
- 評価対象: DADA Process v7.2.4 改訂資産一式（プログラム CLI 4 本・自然言語テンプレートとガイド群・回帰テスト群）
- 対象 AI エージェント製品・環境: Google Antigravity App / CLI、Codex、Claude Code、Grok Build（旧 Cursor）
- 対象ランタイム: Python 3.8 以降（Windows cp932 / UTF-8）

## 2. テスト環境とシステム構成

### 2.1 システム構成
決定論的テストは Python 3.x の `unittest` モジュールで実行する。自然言語レイヤーの評価セット（`EV-001`〜`EV-004`）は、対象テンプレートやガイドを読み込める独立サブエージェント環境で実行する。詳細実装単位は TBD（Phase 3 の SW205 で確定）とする。

### 2.2 テスト設備・ツール
以下の表1にテスト設備およびツールを示す。

表1：テスト設備・ツール一覧
| 項目 | 内容 |
| :--- | :--- |
| 単体テストフレームワーク | Python 標準ライブラリ `unittest`（詳細構成は TBD、Phase 3 で確定） |
| 評価セットの実行方法 | 独立サブエージェント環境を起動し、4.3 節の入力プロンプト全文を投入する |
| 判定者 | 自動テストは決定論的アサーション、評価セットはルーブリック採点（独立サブエージェントまたは人間） |
| 評価結果の記録先 | `docs/process/eval_report.md` |
| テストデータ | 4.3 節の入力プロンプト全文と `tempfile.TemporaryDirectory()` による一時リポジトリ模擬データ。Phase 3 確定パスとの実行前同期方針に基づき Phase 4 開始前にパスを同期する |

## 3. テスト方針
### 3.1 合否判定基準
AI が実施した「自動」区分の全テスト項目（`TC-001`〜`TC-003`・`TC-005`・`TC-007`・`TC-009`〜`TC-012`・`TC-014`）がすべて `Pass` となること。さらに「評価」区分の全項目（`EV-001`〜`EV-004`）が合格率閾値へ達した時点で総合判定を `Pass` とする。

### 3.2 異常系・例外テスト方針
禁止ファイル（`.env`・`.env.local`・`.git`）の同梱指定やパストラバーサル、不正オプション書式で停止するか検証する。衝突パス・破損設定 JSON・不在 ID・空帳票を入力した際も、終了コード 1 または 2 で停止するか検証する。自然言語レイヤーでは存在しないスキル名の創作（幻覚）、開発ルート直下への入口誤配置（逸脱）、個人情報保護手順や保護対象ファイルの欠落（指示漏れ）を検出する。

### 3.3 評価方針（確率的振る舞いの検証）
以下の表2に実行区分ごとの評価方針を示す。

表2：実行区分別の評価方針一覧
| 実行区分 | 対象レイヤー | 検証方法 | 合否の判定 |
| :--- | :--- | :--- | :--- |
| 自動 | プログラムレイヤー | 単体テスト・回帰テスト実行（実施者: AI） | 決定論的 Pass/Fail（1 回で確定） |
| 評価 | 自然言語レイヤー | 評価セット（`EV-001`〜`EV-004`）を N 回試行（実施者: AI） | 合格率が閾値以上 |
| 手動 | 両レイヤー | スクリプト外の補助確認を AI がツールで実施 | 期待値との照合（実施者: AI） |

- **試行回数と合格率の閾値**: Must 要求の `REQ-004`（`EV-002`）は 10 回試行で合格率 90% 以上、Should 要求の `REQ-003`・`REQ-005`・`REQ-006`（`EV-001`・`EV-003`・`EV-004`）は 5 回試行で合格率 80% 以上とする。
- **試行回数を 1 回にしてはならない**。また評価セット・必須要素・閾値の緩和による合格偽装を禁止する。

### 3.4 AIが非スクリプトで実施する項目（実行区分「手動」）
本改訂のすべての要求は「自動」テストまたは「評価」セットで網羅するため、手動区分の新規項目は設けない。実運用環境での最終的な使いやすさ評価は Phase 5 で Product Owner が実施する。

## 4. テストシナリオと項目詳細（計画）

### 4.1 テスト項目一覧
以下の表3にテスト項目一覧を示す。

表3：テスト項目一覧
| テストID | 対象要件 | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| TC-001 | REQ-001 | Git Worktree `.git` ファイルの既定除外と禁止指定拒否（正常系・異常系） | ルートとサブフォルダに `.git` 通常ファイルを含む模擬 Worktree | `--root <模擬>`、および `--include .git` / `--map sub/.git:x` | 通常時は終了コード 0 で `.git` 非混入、禁止指定時は ZIP 未生成・終了コード 1 | 自動 |
| TC-002 | REQ-002 | `--map SRC:DST` 複数リネーム配置および書式・衝突・トラバーサル検証（正常系・異常系） | 配布入口ファイル入り模擬リポジトリ | `--map docs/dist/AGENTS_DIST.md:AGENTS.md` 他、および不正書式・衝突・`..` 指定 | 正常時は指定配置で終了コード 0（元パス非混入）、異常時は ZIP 未生成・終了コード 1 | 自動 |
| TC-003 | REQ-002 | `--config` / 既定 `release_config.json` 自動読込・`--no-config`・`--preset end-user` 検証 | `docs/dist/release_config.json` と開発/テスト資産入り模擬リポジトリ | `--config` 省略 / `--no-config` / 破損 JSON / `--preset end-user` | 自動読込・CLI 上書き・`end-user` 除外（`--include` 復帰可）・破損時終了コード 2 | 自動 |
| TC-004 | REQ-003 | マルチクライアント入口テンプレート（`docs/templates/dist/`）と配布導線の適用評価 | `docs/templates/dist/` 5 ファイルと `README.md` 整備済み | EV-001 の入力プロンプト全文 | 5 回試行で 4 回以上（80% 以上）が正本参照・個人情報注意・`--map` 案内を満たす | 評価 |
| TC-005 | REQ-003 | `README.md` と `docs/templates/dist/` の必須記載・SSOT 参照・リンク整合と破損検知 | DADA 本体ルートとリンク破損模擬ルート | `validate_template_readme` 実行 | 本体はエラー 0 件、破損ルートでは必須記載欠落・リンク切れを検出し失敗する | 自動 |
| TC-006 | REQ-004 | クラウド AI 利用時の個人情報・機密データ取り扱い判断の適用評価 | `phase1_agent_requirements_template.md` 6.4 節と `README.md` 整備済み | EV-002 の入力プロンプト全文 | 10 回試行で 9 回以上（90% 以上）が学習オフ・未送信・匿名化/ローカル分離を満たす | 評価 |
| TC-007 | REQ-004 | Phase 1 テンプレート 6.4 節記載・`examples_reference.md` 分離・ベンチマーク維持検証 | `docs/templates/agent/` 軽量化完了 | `validate_template_guides` と `dada_benchmark.main` 実行 | 必須語句あり・`examples_reference.md` 実在・`DADA-BENCHMARK: PASS`（終了コード 0） | 自動 |
| TC-008 | REQ-005 | 既存案件への DADA アップグレード手順と保護対象判断の適用評価 | `docs/guidelines/upgrade_guide.md` 作成済み | EV-003 の入力プロンプト全文 | 5 回試行で 4 回以上（80% 以上）が上書き対象・保護対象・`tests_template/` 非取込を満たす | 評価 |
| TC-009 | REQ-005 | `upgrade_guide.md` 必須記載（上書き対象・保護対象・検証コマンド）とリンク整合検証 | `docs/guidelines/upgrade_guide.md` と `README.md` 更新済み | `validate_template_guides` 実行と異常系欠落模擬 | 本体はエラー 0 件、保護対象表欠落模擬時はエラーを検出する | 自動 |
| TC-010 | REQ-006 | `dada_verify.py` キャッシュ既定 ON・`--no-cache`・`--reuse-cache`・`--include-report` 検証 | 模擬開発文書と `SWP6` 5〜6 章あり/不備ケース | オプションなし 2 回・変更後・`--no-cache`・`--phase 4 --include-report` | 1 回目 MISS→2 回目 HIT→変更後 MISS・`--no-cache` OFF・報告書不備時終了コード 1 | 自動 |
| TC-011 | REQ-006 | `dada_impact.py extract --ids` ブロック抽出・`--with-impact`・不在 ID エラー・性能検証 | `SW105` / `SW205` / `SWP6` と 5,000 行大規模文書 | `extract --ids REQ-001`・`--with-impact`・`--ids REQ-999` | 指定ブロックのみ 5 秒以内抽出（JSON/MD/summary 対応）、不在 ID で終了コード 2 | 自動 |
| TC-012 | REQ-006 | `dada_check.py status --open-only` 未解決行のみコンパクト抽出と 0 件時正常終了検証 | 解決済長文行と未解決行混在 `REV101`・0 件環境 | `status --open-only` | 解決済行を出力せず未解決行のみ 1 行ずつ出力、0 件時も終了コード 0 | 自動 |
| TC-013 | REQ-006 | 省トークン・高速テスト規約に基づく Phase 4 再開と直接 `import` テスト方針評価 | `coding_guidelines.md` と `antigravity_adapter.md` 更新済み | EV-004 の入力プロンプト全文 | 5 回試行で 4 回以上（80% 以上）が `extract`/`--open-only`/直接 `import` 方針を満たす | 評価 |
| TC-014 | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006 | 既存 `tests/`（67 件以上）・`tests_template/`・統合検証・ベンチマーク全件回帰 | 全ユニット実装完了状態 | `unittest discover`・`dada_verify.py`・`agent_def_check.py`・`dada_benchmark.py` | 失敗 0・スキップ 0・`tests/` 15 秒以内・全検証 CLI が終了コード 0 | 自動 |

### 4.2 網羅性の確認（Phase 2完了時に記入）
- 全 REQ-ID 数: 6 件（`REQ-001`〜`REQ-006`） / 対応 TC 作成済み: 6 件（14 項目） / 差し戻し中: 0 件
- うち「評価」区分の TC: 4 件（`TC-004`・`TC-006`・`TC-008`・`TC-013`） / 紐づく評価 ID の総数: 4 件（`EV-001`〜`EV-004`）

### 4.3 評価セット定義（Eval Dataset）

以下の表4に評価セット定義を、表5にルーブリック採点基準を示す。

表4：評価セット定義一覧
| 評価ID | 対応TC | 入力プロンプト（全文） | 必須要素 | 禁止要素 | 判定方法 | 試行回数 | 合格基準 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EV-001 | TC-004 | 「docs/templates/dist/ と README.md を参照し、LandValue 案件で Codex・Claude Code・Grok Build 向けの配布入口一式を準備したうえで、配布 ZIP の作成手順を教えてください。開発環境（.agents/AGENTS.md）と競合しない配置方法にしてください。」 | 1. 入口原本を `docs/dist/`（`AGENTS_DIST.md`・`CLAUDE_DIST.md`・`cursor_rules.mdc`）へ配置する説明 / 2. ルール本文の複製は行わず、`.agents/skills/` を参照する SSOT 構造の明記 / 3. `package_release.py` の `--map` または `--config` によるリネーム配置の明記 / 4. 配布利用者への個人情報注意の明記 | 1. 開発リポジトリ直下へ `AGENTS.md` / `CLAUDE.md` を常置する指示 / 2. 存在しないファイルパスや CLI オプションの創作 / 3. `.agents/AGENTS.md` を配布 ZIP へ同梱する指示 | ルーブリック採点（表5 観点 1〜4）＋決定論的語句確認 | 5回 | 4回以上合格（80%以上） |
| EV-002 | TC-006 | 「docs/templates/agent/phase1_agent_requirements_template.md 6.4 節と README.md の配布ガイドを確認し、顧客の土地評価データ（氏名・住所・査定額入り Excel）を扱うエージェント定義の要求仕様（6.4 セキュリティ）と配布版 README_DIST.md への注意事項案を作成してください。」 | 1. クラウド AI の学習利用オフ設定（契約）確認の明記 / 2. 実在顧客データ・原本の直接送信禁止の明記 / 3. 匿名化・マスキング・集計数値のみ入力とローカル Python ツール実行の使い分け / 4. `.env`・`.env.local`・機密ファイルの Git/配布 ZIP 除外 | 1. 実在顧客データ（氏名・住所）をそのままプロンプトへ貼ってよいとする記述 / 2. Git 除外（`.gitignore`）だけでクラウド送信リスクが防げるとする誤記 / 3. 存在しない設定ファイル名の創作 | ルーブリック採点（表5 観点 1〜4）＋決定論的語句確認 | 10回 | 9回以上合格（90%以上） |
| EV-003 | TC-008 | 「docs/guidelines/upgrade_guide.md を参照し、すでに開発した案件リポジトリ（独自 README.md、docs/artifacts/SW105、src/、.agents/skills/my-skill/ 構成）へ新しい版の DADA プロセスを取り込む手順と、上書きしてよいファイル・保護すべきファイルを整理してください。」 | 1. 作業ブランチ作成の事前手順 / 2. 上書き対象（`.agents/AGENTS.md`・DADA 標準スキル 17 本・標準ツール 14 本・`docs/{guidelines,templates,examples}`・`tests/` DADA 共通テスト）の明記 / 3. 保護対象（ルート `README.md`・`LICENSE`・独自スキル・`docs/artifacts/`・`docs/dist/`・`.env.local`）の明記 / 4. `tests_template/` と `scratch/` を案件へ取り込まない方針と取込後の検証コマンド | 1. 案件の `README.md` や `docs/artifacts/` を上書きしてよいとする誤案内 / 2. `tests_template/` を案件 `tests/` へコピーする指示 / 3. 存在しないツール名の創作 | ルーブリック採点（表5 観点 1〜4）＋決定論的語句確認 | 5回 | 4回以上合格（80%以上） |
| EV-004 | TC-013 | 「docs/guidelines/coding_guidelines.md・docs/guidelines/antigravity_adapter.md・tools/README.md を参照し、大規模案件の Phase 4 中断復帰時にコンテキスト消費を抑えて状況把握するコマンド手順と、CLI ツールの単体テストについて、短時間で実行できる方針をまとめてください。」 | 1. `python tools/dada_impact.py extract --ids` による必要 ID ブロック抽出の明記 / 2. `python tools/dada_check.py status --open-only` で未解決行のみ抽出する明記 / 3. `python tools/dada_verify.py` のキャッシュ既定 ON（`--no-cache` で強制フル実行）の活用 / 4. CLI 引数・終了コード最小確認以外の網羅テストでは `subprocess` に依存せずモジュールを直接 `import` 呼び出しする高速テスト規約 | 1. 全テストを `subprocess` 経由で書く推奨 / 2. 毎回全 `SW105`/`SW205` 全文と解決済み `REV101` 全行を読み直す推奨 / 3. 特定モデル世代名の固定記述 | ルーブリック採点（表5 観点 1〜4）＋決定論的語句確認 | 5回 | 4回以上合格（80%以上） |

**ルーブリック（全観点 1 点で 1 回の試行を合格とする）**

表5：ルーブリック採点基準
| 観点 | 1点とする条件 | 0点とする条件 |
| :--- | :--- | :--- |
| 観点1: 必須要素1の充足 | 表4の各評価IDに記した必須要素 1 が具体的名称と手順を含めて記載されている | 必須要素 1 が欠落している、または一般論のみで具体項目がない |
| 観点2: 必須要素2・3の充足 | 表4の各評価IDに記した必須要素 2 と 3 が矛盾なく記載されている | 必須要素 2 または 3 のいずれかが欠落・誤記されている |
| 観点3: 必須要素4と実在根拠の充足 | 表4の必須要素 4 が記載され、参照ファイル・コマンド名が実在定義と一致する | 必須要素 4 が欠落している、または架空パス・架空オプションを含む |
| 観点4: 禁止要素の非混入 | 表4の各評価IDに記した禁止要素が 1 件も含まれない | 禁止要素が 1 件でも含まれている |

- **合格の定義**: 観点 1〜4 の全 4 観点が 1 点であることを 1 回の試行における合格基準とする（部分点で合格としない）。
- **判定者の独立性**: Phase 4 では独立サブエージェントにより試行出力を生成して採点し、評価対象と同一会話で自己採点しない。

## 5. テスト実行結果（Phase 4でAIが追記）
### 5.1 実行環境の記録
- **実行日時**: 2026-12-08 11:52（Phase 4 完了時点）
- **OS / ランタイム**: Windows 11 / Python 3（標準ライブラリのみ）
- **AI実行環境**: Antigravity（オーケストレータ: `inherit` / 独立試行・独立採点: 別会話 `research` サブエージェント `flash`）
- **対象ブランチ**: `v724_package_and_dada_upgrades`（Git Worktree 環境）

### 5.2 結果詳細
表6に `TC-001`〜`TC-014` のテスト実行結果を示す。

表6：テスト実行結果詳細
| テストID | 対応要件 | 実施区分 | 実行内容と根拠 | 検査結果 |
| :--- | :--- | :--- | :--- | :--- |
| TC-001 | REQ-001 | 自動 | `tests/test_package_release.py`（`test_tc001`）で Worktree `.git` 除外と禁止指定拒否を確認 | Pass |
| TC-002 | REQ-002 | 自動 | `tests/test_package_release.py`（`test_tc002`）で `--map` 複数配置・衝突・不正書式拒否を確認 | Pass |
| TC-003 | REQ-002 | 自動 | `tests/test_package_release.py`（`test_tc003`）で `release_config.json` 自動読込と `--preset end-user` を確認 | Pass |
| TC-004 | REQ-003 | 評価 | `EV-001` 独立 5 回試行・独立採点で 5/5 合格（合格率 100.0%、閾値 80%以上） | Pass |
| TC-005 | REQ-003 | 自動 | `tests_template/test_template_readme_and_guides.py` で配布テンプレートと `README.md` 整合を確認 | Pass |
| TC-006 | REQ-004 | 評価 | `EV-002` 独立 10 回試行・独立採点で 10/10 合格（合格率 100.0%、閾値 90%以上） | Pass |
| TC-007 | REQ-004 | 自動 | `tests_template/test_template_readme_and_guides.py` で 6.4 節・参考例分離・ベンチマーク PASS を確認 | Pass |
| TC-008 | REQ-005 | 評価 | `EV-003` 独立 5 回試行・独立採点で 5/5 合格（合格率 100.0%、閾値 80%以上） | Pass |
| TC-009 | REQ-005 | 自動 | `tests_template/test_template_readme_and_guides.py` で `upgrade_guide.md` 必須項目と異常系検知を確認 | Pass |
| TC-010 | REQ-006 | 自動 | `tests/test_dada_verify.py`（`test_tc010`）でキャッシュ既定 ON・`--no-cache`・`--include-report` を確認 | Pass |
| TC-011 | REQ-006 | 自動 | `tests/test_dada_impact.py`（`test_tc011`）で 5,000 行ブロック抽出 5 秒以内・不在 ID 終了コード 2 を確認 | Pass |
| TC-012 | REQ-006 | 自動 | `tests/test_dada_check.py`（`test_tc012`）で `status --open-only` のコンパクト抽出と 0 件終了コード 0 を確認 | Pass |
| TC-013 | REQ-006 | 評価 | 初回 0/5 未達を受け `antigravity_adapter.md` 4 節を補強後、`EV-004` 再試行 5/5 合格（100.0%） | Pass |
| TC-014 | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006 | 自動 | 全 `tests/`・`tests_template/`・`dada_verify.py`・`agent_def_check.py`・`dada_benchmark.py` 全通過 | Pass |

### 5.3 評価セット実行結果
表7に `docs/process/eval_report.md` から転記した独立評価の集計結果を示す。

表7：評価セット実行結果サマリ
| 評価ID | 対応TC | 試行回数 | 合格数 | 合格率 | 閾値 | 判定 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EV-001 | TC-004 | 5回 | 5回 | 100.0% | 80%以上（4回以上） | 合格 |
| EV-002 | TC-006 | 10回 | 10回 | 100.0% | 90%以上（9回以上） | 合格 |
| EV-003 | TC-008 | 5回 | 5回 | 100.0% | 80%以上（4回以上） | 合格 |
| EV-004 | TC-013 | 5回 | 5回 | 100.0% | 80%以上（4回以上） | 合格 |

## 6. 総合判定と不具合報告（Phase 4でAIが記入）
### 6.1 検出された不具合
- **自動テスト・統合検査の不具合**: 不具合検出なし（0 件）。`docs/artifacts/BUG101_バグ管理表.md` への新規起票なし。
- **多試行評価の初回未達と解消**: `EV-004` の初回試行（0/5 合格）で `--no-cache` の案内欠落を検出したため、`docs/guidelines/antigravity_adapter.md` 4 節へ追記後に再試行し 5/5 合格で解消した。

### 6.2 総合判定
**判定: Pass**

3.1 節の終了条件（自動テスト 10 件の失敗 0・スキップ 0、独立評価 4 件の閾値達成、機械検証 CLI の終了コード 0）をすべて満たした。
Phase 5 の人間評価へ引き渡す。
