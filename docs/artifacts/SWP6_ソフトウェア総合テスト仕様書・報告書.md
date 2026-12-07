# SWP6 ソフトウェア総合テスト仕様書・報告書

- **文書ID**: SWP6
- **プロジェクト名**: DADAProcess v7.2.3 改訂（office_io 変換不具合修正・テスト分離・配布標準化・大規模運用ガイド拡充）
- **版数**: 1.1
- **最終更新日**: 2026-12-07
- **承認状態**: 報告書承認済

## 1. テストの概要と目的
### 1.1 目的
本テストは、DADAProcess v7.2.3 改訂における要求仕様書（`SW105` 版数 `1.0`）の全要件（`REQ-001`〜`REQ-005`）の充足確認を目的とする。さらに、既存機能にデグレードが生じていないことも検証する。

### 1.2 参照ドキュメント
- `docs/artifacts/SW105_ソフトウェア要求仕様書.md`（版数: 1.0）

### 1.3 対象範囲とバージョン
- **対象システム**: DADAProcess v7.2.3 改訂対象モジュールおよびガイドライン・運用文書一式
  - Office・PDF 変換機能（`tools/office_io.py`）
  - 自動テスト分離構成（`tests/`・`tests_template/`）
  - 汎用配布 ZIP 生成 CLI（`tools/package_release.py`）と配布・運用文書（`README.md`・`tools/README.md`・`docs/guidelines/antigravity_adapter.md`・`docs/guidelines/agent_def_phase_addon.md`・`docs/guidelines/revision_guide.md`・`docs/process/phase5_evaluation_guide.md`）
- **対象外**: `SW105` 1.2 節で対象外とした以下の 4 領域
  - `.agents/AGENTS.md` および DADA 標準工程スキル（`dada-process`・`requirements-engineer`・`test-engineer`・`architect`・`programmer`）
  - `tools/dada_*.py`・`tools/asdoq_*.py`・`tools/style_check.py`・`tools/agent_def_check.py`・`tools/export_skillset.py`
  - `tools/office_io.py` の Excel 変換機能と既存 Mermaid 図形レイアウトアルゴリズム
  - 非対象テスト 58 件の検証ロジック

## 2. テスト環境とシステム構成
### 2.1 システム構成
Phase 2 の時点では設計（`SW205`）が未確定である。実行ディレクトリ構成およびモジュール配置の詳細は TBD（Phase 3 で確定する）とする。

### 2.2 テスト設備・ツール
以下の表1にテスト設備およびツールを示す。

表1：テスト設備・ツール一覧
| 項目 | 内容 |
| :--- | :--- |
| テストフレームワーク | TBD（Phase 3 で確定する） |
| 単一リグレッションコマンド | TBD（Phase 3 で確定する） |
| テストデータ | 変換試験用 Markdown、疑似案件リポジトリ、文書差し替え・破損検証用の一時ディレクトリ一式 |

## 3. テスト方針
### 3.1 合否判定基準
AI が実施する全自動テストおよび既存回帰テストのすべてが Pass（失敗 0 件・エラー 0 件・スキップ 0 件）となり、かつ各 `TC-ID` の期待される出力と完全一致した場合のみ合格とする。

### 3.2 異常系・例外テスト方針
- 存在しないファイル・ディレクトリの指定、必須配布文書欠損、機密ファイル追加指定、パストラバーサルおよびルート外シンボリックリンク指定時の異常終了コード（`1` または `2`）と生成物非残存を確認する。
- 不完全な Markdown 記法や混在リスト入力時に例外クラッシュが発生しない境界耐性を確認する。
- ルート `README.md` 差し替えおよび必須見出し欠損によるテンプレート分離テストの正負両方向の検知動作を確認する。

### 3.3 AIが非スクリプトで実施する項目（実行区分「手動」）
本改訂の全テスト項目は Python テストスクリプトによる自動検証で合否を客観判定できるため、手動区分項目は 0 件とする。理由: DOCX・PDF・PPTX の変換結果解析、ZIP エントリ検査、テストランナー実行、および文書記載検査のすべてを機械的に再現検証できるためである。

## 4. テストシナリオと項目詳細（計画）
以下の表2にテストシナリオと項目詳細一覧を示す。

表2：テストシナリオと項目詳細一覧
| テストID | 対象要件 | 対象ユニット | シナリオ | 前提条件 | 入力データ | 期待される出力 | 実行区分 | 回帰区分 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| TC-001 | REQ-001 | TBD（Phase 3 で確定する） | 番号付きリスト連番・途中開始・2段ネストの DOCX・PDF・PPTX 変換 | Python 3.8+ および `python-docx`・`reportlab`・`python-pptx` 導入済み | `1.`・`2.`・`3.` 項目、`4.`・`5.` 途中開始項目、および親・子 2 段ネストを含む Markdown | 3 形式すべてで `1.` への固定化がなく親・子の元番号を保持し、2 段ネストの子項目が親項目より深いインデント階層で出力されること | 自動 | 全自動回帰 |
| TC-002 | REQ-001 | TBD（Phase 3 で確定する） | PDF リスト項目内の `<br>` 改行タグ反映 | `reportlab` および `pdfplumber`（または `pypdf`）導入済み | `<br>`・`<br/>`・`<br />` 入りの箇条書きと番号付きリストを含む Markdown | 出力 PDF テキスト上で改行位置が複数行へ分割され、`\n` 文字列のまま連結されないこと | 自動 | 全自動回帰 |
| TC-003 | REQ-001 | TBD（Phase 3 で確定する） | DOCX 太字とインラインコード入れ子記法の正規化 | `python-docx` 導入済み | `**\`code\`**` および `**前文 \`code\` 後文**` を含む Markdown | 出力 DOCX 段落テキストにバッククォートが 0 文字であり、`前文`・`code`・`後文` 全ランが `bold=True` かつ `code` のランのみ等幅フォント設定となること | 自動 | 全自動回帰 |
| TC-004 | REQ-001 | TBD（Phase 3 で確定する） | 不在入力ファイル指定および不完全記法・混在リストの境界耐性 | `tools/office_io.py` 実行可能環境 | 不在パス、閉じ `**` や閉じバッククォート欠落行、箇条書きと番号付きリスト連続混在 Markdown | 不在パス指定は終了コード `2` で出力ファイル未生成となり、不完全記法・混在リスト入力は例外なく終了コード `0` で変換完了すること | 自動 | 全自動回帰 |
| TC-005 | REQ-002 | TBD（Phase 3 で確定する） | ルート `README.md` 差し替え環境での `tests/` 衝突解消検証 | 一時コピー先リポジトリおよび実リポジトリ | ルート `README.md` を「案件独自タイトル・独自本文」へ全面差し替えした環境 | `python -m unittest discover -s tests` が双方で失敗 0 件・エラー 0 件・スキップ 0 件・終了コード `0`、15 秒以内で完走すること | 自動 | 全自動回帰 |
| TC-006 | REQ-002 | TBD（Phase 3 で確定する） | `tests_template/` の独立実行および `README.md` 破損時の失敗検知 | DADAProcess 本体リポジトリおよび一時破損検証環境 | 正常本体リポジトリ、および必須見出し・相対リンクを意図的に削除した一時リポジトリ | 本体リポジトリで `python -m unittest discover -s tests_template` がスキップ 0 件・終了コード `0`、破損一時環境で終了コード `1` 以上を返すこと | 自動 | 全自動回帰 |
| TC-007 | REQ-002 | TBD（Phase 3 で確定する） | 既存自動テスト 58 件の全自動回帰・非デグレード検証 | リポジトリルート直下 | `tests/` 配下の既存テスト（`README.md` 検証 2 件を除く 58 件） | 既存 58 件すべてが Pass（失敗 0 件・スキップ 0 件・終了コード `0`）となること | 自動 | 全自動回帰 |
| TC-008 | REQ-003 | TBD（Phase 3 で確定する） | 汎用配布 ZIP 生成 CLI によるクリーン配布 ZIP 生成と自己巻き込み防止 | Python 3.8+ 標準ライブラリ環境、疑似案件リポジトリ | `docs/dist/README_DIST.md`・`LICENSE_DIST.txt`・案件スキル・ツール・`docs/artifacts/`・`tests/`・DADA 資産群一式（出力先はルート配下指定も含む） | 終了コード `0`・5 秒以内で ZIP が生成され、1 行要約出力、ZIP 直下に `README.md`・`LICENSE` と案件資産のみ存在し、DADA 除外対象と自己 ZIP の混入が 0 件であること | 自動 | 全自動回帰 |
| TC-009 | REQ-003 | TBD（Phase 3 で確定する） | 配布 ZIP 生成 CLI のドライランおよび追加同梱・追加除外オプション動作 | Python 3.8+ 標準ライブラリ環境、疑似案件リポジトリ | ドライラン指定、および `tools/office_io.py` 追加同梱・案件内一時ファイル追加除外の指定 | ドライラン時は ZIP 未生成で予定一覧と除外件数を出力し終了コード `0` となること。追加同梱・追加除外指定時は ZIP 内エントリが指定どおり増減すること | 自動 | 全自動回帰 |
| TC-010 | REQ-003 | TBD（Phase 3 で確定する） | 配布 ZIP 生成 CLI の異常系（欠損・機密同梱・不正パス・引数不正・書込失敗） | Python 3.8+ 標準ライブラリ環境、異常系用一時ディレクトリ | `README_DIST.md` 欠損、`LICENSE_DIST.txt` 欠損、成果物 0 件、`.env`・`.env.local`・`.git/` 追加指定、`..` 参照、ルート外シンボリックリンク、不在ルート、不正 CLI 引数、書込不可出力先 | 欠損・0 件・禁止追加同梱・不正パスは終了コード `1`、不在ルート・不正引数・書込失敗は終了コード `2` で終了すること。全ケースで標準エラーへ原因が出力され、出力先に不完全・破損 ZIP と一時ファイルが残らないこと | 自動 | 全自動回帰 |
| TC-011 | REQ-002, REQ-003 | TBD（Phase 3 で確定する） | `README.md`・`tools/README.md` の構成案内・2 系統管理・リンク整合検証 | 更新後リポジトリ文書一式 | `README.md`（構成表・Step 6・配布節・配布除外一覧）および `tools/README.md` | `README.md` と `tools/README.md` に `tests_template/` 案内（役割・実行手順）、2 系統管理案内、および `package_release.py` 利用手順が記載され、全相対リンクとアンカーが有効であること | 自動 | 全自動回帰 |
| TC-012 | REQ-004 | TBD（Phase 3 で確定する） | 大規模 Phase 4 省クオータ段階実行・中断復帰ガイド記載および制約検証 | 更新後ガイドライン一式および一時コピー検証ディレクトリ | `docs/guidelines/antigravity_adapter.md`・`agent_def_phase_addon.md`・`README.md`、および異常系検証用一時コピー文書（特定モデル名混入・必須語句欠落） | `README.md`「使いこなすコツ」5 番のリンクと必須語句が揃い、特定モデル名非混入・1 回試行禁止・閾値緩和禁止の維持を確認できること。また、異常系一時文書では検証テストが失敗（終了コード `1` 以上）すること | 自動 | 全自動回帰 |
| TC-013 | REQ-005 | TBD（Phase 3 で確定する） | Phase 5 ドキュメント系 Hotfix 軽量運用ルール記載および禁止歯止め検証 | 更新後ガイドライン一式および一時コピー検証ディレクトリ | `docs/guidelines/revision_guide.md`・`docs/process/phase5_evaluation_guide.md`、および異常系検証用一時コピー文書（禁止条件欠落） | `revision_guide.md` の対比表・除外条件と `phase5_evaluation_guide.md` 第 3 節対応表・リンクが揃うこと。また、異常系一時文書では検証テストが失敗（終了コード `1` 以上）すること | 自動 | 全自動回帰 |
| TC-014 | REQ-001, REQ-003 | TBD（Phase 3 で確定する） | BOM 付き UTF-8 入力と `cp932`/UTF-8 コンソール出力互換検証 | Python 3.8+ 環境および `cp932`/UTF-8 標準出力シミュレーション環境 | UTF-8（BOM 有・BOM 無）の変換対象 Markdown・`README_DIST.md`・`LICENSE_DIST.txt`、および `cp932`/UTF-8 パイプ出力条件 | BOM 有無の両方で読込完了すること。また、`cp932` 環境下で `package_release.py` がエンコード例外なく標準出力へ印字でき、UTF-8 端末およびパイプ出力では文字化けせず出力されること | 自動 | 全自動回帰 |

### 網羅性の確認（Phase 2完了時に記入）
- 全REQ-ID数: 5件 / 対応TC作成済み: 5件 / 差し戻し中: 0件

---

## 5. テスト実行結果（Phase 4でAIが追記）
### 5.1 実行環境の記録
- **実行日時**: 2026-12-06 17:38 (JST)
- **OS / Python**: Windows-11-10.0.26300-SP0 / Python 3.15.1 (`unittest`)
- **主要パッケージ**: `python-docx`・`reportlab`・`python-pptx`・`pypdf`・`pdfplumber`・`openpyxl`
- **対象版数**: DADAProcess v7.2.3 (`UNIT-001`〜`UNIT-006`)
- **スイート実測値**: `python -m unittest discover -s tests -v` で 67 件実行・失敗 0 件・エラー 0 件・スキップ 0 件（7.896 秒）。`python -m unittest discover -s tests_template -v` で 4 件実行・失敗 0 件・エラー 0 件・スキップ 0 件（17.313 秒）。

### 5.2 結果詳細
表3にテスト実行結果の詳細を示す。

表3：テスト実行結果詳細一覧
| テストID | 実行日時 | 検査結果 | 実際の出力・エラー | 備考 |
| :--- | :--- | :--- | :--- | :--- |
| TC-001 | 2026-12-06 | Pass | `Ran 5 tests in 1.518s` の内数で DOCX・PDF・PPTX の連番・途中開始 `4.`・`5.` と 2 段ネストインデントを検証し一致。エラー 0 件。 | `tests/test_office_io_v723.py` (`UNIT-001`) |
| TC-002 | 2026-12-06 | Pass | 出力 PDF テキスト上で `<br>`・`<br/>`・`<br />` の改行位置が複数行へ分割され `\n` 文字列残存が 0 件と確認。エラー 0 件。 | `tests/test_office_io_v723.py` (`UNIT-001`) |
| TC-003 | 2026-12-06 | Pass | 出力 DOCX 段落でバッククォート 0 文字・全ラン `bold=True`・コード部のみ等幅フォント適用を確認。エラー 0 件。 | `tests/test_office_io_v723.py` (`UNIT-001`) |
| TC-004 | 2026-12-06 | Pass | 不在入力で終了コード `2` と出力未生成、不完全記法と混在リストで終了コード `0` の完走を確認。エラー 0 件。 | `tests/test_office_io_v723.py` (`UNIT-001`) |
| TC-005 | 2026-12-06 | Pass | ルート `README.md` 差し替え一時リポジトリの `tests/` で 67 件 Pass・スキップ 0 件・15 秒以内完走を確認。エラー 0 件。 | `tests_template/test_template_readme_and_guides.py` (`UNIT-002`) |
| TC-006 | 2026-12-06 | Pass | 本体 `tests_template/` でスキップ 0 件・終了コード `0`、見出し・リンク削除の一時環境で失敗検知を確認。エラー 0 件。 | `tests_template/test_template_readme_and_guides.py` (`UNIT-002`) |
| TC-007 | 2026-12-06 | Pass | `tests/` 配下に `tests_template` 実行依存とスキップ装飾子が存在せず、実スイートで 58 件以上 Pass・0 スキップを確認。エラー 0 件。 | `tests_template/test_template_readme_and_guides.py` (`UNIT-002`) |
| TC-008 | 2026-12-06 | Pass | `Ran 4 tests in 1.923s` の内数で直下 `README.md`・`LICENSE` 配置、DADA 資産・自己 ZIP 除外 0 混入、5 秒以内生成を確認。エラー 0 件。 | `tests/test_package_release.py` (`UNIT-003`) |
| TC-009 | 2026-12-06 | Pass | ドライランで ZIP 未生成・予定一覧出力、`--include`・`--exclude` 指定どおりのエントリ増減を確認。エラー 0 件。 | `tests/test_package_release.py` (`UNIT-003`) |
| TC-010 | 2026-12-06 | Pass | 欠損・0 件・機密追加・`..`・外部リンクで終了コード `1`、不在ルート・不正引数・書込不可で `2`、一時ファイル 0 残存を確認。エラー 0 件。 | `tests/test_package_release.py` (`UNIT-003`) |
| TC-011 | 2026-12-06 | Pass | `README.md`・`tools/README.md` の案内必須語句、2 系統説明、`package_release.py` 手順、全相対リンク有効性を確認。エラー 0 件。 | `tests_template/test_template_readme_and_guides.py` (`UNIT-002`, `UNIT-004`) |
| TC-012 | 2026-12-06 | Pass | 3〜5 ユニット段階実行・最小読込再開・モデル名非混入・1 回試行禁止維持と異常系失敗検知を確認。エラー 0 件。 | `tests_template/test_template_readme_and_guides.py` (`UNIT-005`) |
| TC-013 | 2026-12-06 | Pass | `revision_guide.md` 対比表・除外条件、`phase5_evaluation_guide.md` 対応表・リンク整合と異常系失敗検知を確認。エラー 0 件。 | `tests_template/test_template_readme_and_guides.py` (`UNIT-006`) |
| TC-014 | 2026-12-06 | Pass | BOM 有無 UTF-8 入力の変換完走、`cp932` 非 UTF-8 環境と UTF-8 パイプ出力での `package_release.py` 例外 0 件を確認。エラー 0 件。 | `tests/test_office_io_v723.py`, `tests/test_package_release.py` (`UNIT-001`, `UNIT-003`) |

## 6. 総合判定と不具合報告（Phase 4でAIが記入）
### 6.1 検出された不具合
Phase 4 の総合テスト実施時点で未解決の不具合は 0 件である（`BUG101` の Open 新規バグ 0 件）。

### 6.2 総合判定
**判定: Pass**
全 14 項目の総合テストケース（`TC-001`〜`TC-014`）、`tests/` 全 67 件、および `tests_template/` 全 4 件のすべてが失敗 0 件・エラー 0 件・スキップ 0 件で完了したため合格と判定する。
