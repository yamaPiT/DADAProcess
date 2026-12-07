# (REV101) アーキテクチャ設計レビュー記録表

【運用ルール】
1. **人間（Product Owner）**または**レビュアーエージェント**が、アーキテクチャ設計書（`SW205`）をレビューし、指摘事項を「指摘内容」列に記入します。指摘分類は **`[ASDoQ:特性-副特性]`** 形式で統一して記述します。
2. **AIエージェント**は、この記録表を読み込んで指摘箇所を修正し、「対応結果・修正内容」を追記して、ステータスを「解決済」または「Closed」に変更します。

## 第1周レビュー指摘一覧（2026-12-06 / Architecture Reviewer）

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 指摘内容 (人間が記入) | 対応結果・修正内容 (AIが記入) | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R001 | 2026-12-06 | `SW205` 3.2節 `UNIT-003`（戻り値・出力）、5.1節 表1（`--summary`） | **[High] `[ASDoQ:整合性-無矛盾性]`** `SW105` `REQ-003`・`SWP6` `TC-008` および `UNIT-003` 本文では CLI 実行時の 1 行要約出力が必須（既定動作）だが、5.1節 表1 では `--summary` を `フラグ / False`（「1 行要約を出力」）としており、未指定時に 1 行要約が出ない実装を誘発する矛盾がある。また `--dry-run` 時の予定一覧と 1 行要約の併用仕様も不明確。<br>**❌ Before**: `\| --summary \| フラグ / False \| 1 行要約 PACKAGE-RELEASE: OK ... 形式で標準出力へ出力 \|`<br>**✅ After**: 通常実行・`--dry-run` ともに末尾へ 1 行要約 `PACKAGE-RELEASE: OK \| mode=<build\|dry-run> \| ...` を標準出力へ必ず出力する仕様へ統一し、`--dry-run` 時は「同梱予定一覧＋1 行要約」、`--summary` 指定時は「一覧等を抑止し 1 行要約のみ出力（既定でも 1 行要約出力）」として 3.2節と 5.1節 表1 の矛盾を解消する。 | 版数 0.2 に反映。通常実行・`--dry-run` ともに末尾へ 1 行要約を必ず出力し、`--dry-run` は予定一覧＋1 行要約、`--summary` は詳細一覧抑止＋1 行要約のみ印字へ統一し、3.2 節と 5.1 節表 1 の整合を完了。 | 解決済 |
| R002 | 2026-12-06 | `SW205` 6章「配布除外確定定数（`UNIT-003`）」 | **[High] `[ASDoQ:整合性-一貫性]`** `SW105` 表3 の確定除外集合にある `.agents/AGENTS.md` と `*.pyc` が 6章の定数定義から欠落している。さらに `__pycache__` が `DEFAULT_EXCLUDED_ROOT_DIRS` に、`.env`・`.env.local`・`.DS_Store` が `DEFAULT_EXCLUDED_ROOT_FILES` に置かれており、サブディレクトリ配下（例: `tests/__pycache__/`）のキャッシュや一時ファイルの除外可否が曖昧である。<br>**❌ Before**: `DEFAULT_EXCLUDED_ROOT_DIRS`: `("tests_template", "scratch", ".git", "__pycache__")` / `DEFAULT_EXCLUDED_ROOT_FILES`: `("README.md", "LICENSE", ".env", ".env.local", ".DS_Store")`（`.agents/AGENTS.md` と `*.pyc` の定義なし）<br>**✅ After**: `.agents/AGENTS.md` を含む `DEFAULT_EXCLUDED_REL_FILES = (".agents/AGENTS.md",)`、ルート直下限定の `DEFAULT_EXCLUDED_ROOT_FILES = ("README.md", "LICENSE")`、全階層除外対象の `DEFAULT_EXCLUDED_DIR_NAMES = ("__pycache__", ".git")`・`DEFAULT_EXCLUDED_FILE_NAMES = (".env", ".env.local", ".DS_Store")`・`DEFAULT_EXCLUDED_SUFFIXES = (".pyc",)` に分離定義し、`SW105` 表3 と完全一致させる。 | 版数 0.2 に反映。6 章定数を `DEFAULT_EXCLUDED_REL_FILES`・ルート限定 `DEFAULT_EXCLUDED_ROOT_DIRS`/`ROOT_FILES`・全階層 `DEFAULT_EXCLUDED_DIR_NAMES`/`FILE_NAMES`/`SUFFIXES` へ分離定義し、`SW105` 表 3 と完全一致。 | 解決済 |
| R003 | 2026-12-06 | `SW205` 3.2節 `UNIT-002`（テストファイルパス・公開IF）、8.2節 表4（`TC-005〜TC-007`） | **[High] `[ASDoQ:保守性-持続可能性]`** `SW105` 表3 で `tests_template/` は配布 ZIP から除外され、`tests/` のみが案件環境に同梱される。`UNIT-002` のテストファイルパスへ `tests/test_v723_template_isolation.py` を配置すると、配布後の案件環境で `tests_template/` 不在による失敗や `unittest discover -s tests` の再帰実行を招く恐れがある。また `validate_template_guides`（`UNIT-002`）が `UNIT-004`〜`UNIT-006` のどの文書検査を担うかも未明記。<br>**❌ Before**: `テストファイルパス: tests/test_v723_template_isolation.py, tests_template/test_template_readme_and_guides.py`（`tests/` 内テストと `tests_template/` 不在時の分離境界・`validate_template_guides` 対象文書の明記なし）<br>**✅ After**: `TC-005`（ルート `README.md` 差し替え一時環境での `tests/` コピー実行検証）および `TC-006`（`tests_template/` 独立・破損検知）は `tests_template/` 側（または `tests/` 側に置く場合は `tests_template/` 非参照かつ自リポジトリ `tests/` を直接再帰呼び出ししない独立一時コピー構造のみとし、配布後単体で `Pass` すること）として境界を明記し、`validate_template_guides` の検査対象 4 ガイド（`antigravity_adapter.md`, `agent_def_phase_addon.md`, `revision_guide.md`, `phase5_evaluation_guide.md`）を `UNIT-002` に明示する。 | 版数 0.2 に反映。`TC-005`/`TC-006` 検証を `tests_template/test_template_readme_and_guides.py` へ統一し、`tests/` 内から `tests_template/` への参照と再帰実行を行わない構成を明記。`validate_template_guides` 対象 4 ガイドと表 4 の分離も完了。 | 解決済 |
| R004 | 2026-12-06 | `SW205` 3.2節 `UNIT-001`・`UNIT-003`（公開IF・入力仕様） | **[Mid] `[ASDoQ:整合性-一貫性]`** `SW105` 3.2節・5.1節および `SWP6` `TC-014` で要求される「UTF-8（BOM 有・BOM 無の両方を読込許容）」と「`cp932`/UTF-8 コンソール出力互換」の具体的実装設計が `UNIT-001`・`UNIT-003` に欠落している（`UNIT-001` は検証条件にも BOM 記載がなく、`UNIT-003` も目標記載のみ）。<br>**❌ Before**: `parse_markdown(md_text: str): 入力 Markdown 文字列（UTF-8）`（BOM 除去・`utf-8-sig` 読込および `cp932` 安全出力ヘルパの設計記載なし）<br>**✅ After**: `UNIT-001` のファイル読込（`encoding="utf-8-sig"`）および `parse_markdown` 冒頭の `\ufeff` 除去、ならびに `UNIT-003` の `README_DIST.md` / `LICENSE_DIST.txt` の BOM 許容読込（`utf-8-sig` または読込検証）と `sys.stdout.encoding`（`cp932` 環境での `errors="replace"` 安全印字／UTF-8 パイプ時の UTF-8 出力）方式を明記する。 | 版数 0.2 に反映。`UNIT-001` の `utf-8-sig` 読込・`parse_markdown` 先頭 `\ufeff` 除去と検証条件、および `UNIT-003` の `utf-8-sig` 読込検証と `cp932`/`UTF-8` 安全印字ヘルパ仕様を明記。 | 解決済 |
| R005 | 2026-12-06 | `SW205` 3.2節 `UNIT-001`（公開IF）・5章 | **[Mid] `[ASDoQ:目的適合性-目的明示性]`** `UNIT-001` のエラー・例外および検証条件で CLI エントリポイント `main` の終了コード `2` / `0` を参照しているのに、公開インターフェースの引数・戻り値欄に `main` が記載されていない。また `ADR-001` は DOCX 描画方式のみ具体化しており、同じ `TC-001` 対象の `export_md_to_pdf`・`export_md_to_pptx` における元番号 `marker` と `indent_level` の描画仕様が不足している。<br>**❌ Before**: 公開 IF に `main` 未記載、および `export_md_to_pdf` / `export_md_to_pptx` のリスト連番・インデント描画方式の具体記載なし<br>**✅ After**: `UNIT-001` 公開 IF に `main(argv: Optional[List[str]] = None) -> int`（既存サブコマンド維持・不在入力終了コード `2`）を追記し、5.2節等へ PDF（`indent_level` に応じた左インデント・`marker` プレフィックス・項目内 `\n`→`<br/>` 変換）および PPTX（`paragraph.level = indent_level`・`f"{marker} "` プレフィックス描画）の設計方針を追記する。 | 版数 0.2 に反映。`UNIT-001` 公開 IF に `main(argv)` を追記し、5.2 節に PDF・PPTX それぞれの元番号 `marker`・`indent_level`・`<br/>` 改行の描画仕様を明記。 | 解決済 |
| R006 | 2026-12-06 | `SW205` 3.2節 `UNIT-003`（エラー・例外）・4.2節 | **[Mid] `[ASDoQ:保守性-持続可能性]`** `collect_release_entries` と `build_release_zip` が異常時に送出する例外と `main` での終了コード `1`（検証・前提条件失敗）/`2`（不在ルート・引数不正・`OSError` 書込失敗）の切り分け方針が明記されていない。また原子的置換用の一時ファイル（出力先同一ディレクトリ生成時）が自己巻き込み除外対象かつ失敗時削除対象である旨の仕様が不足している。<br>**❌ Before**: `main` の終了コードのみ記載し、`collect_release_entries` / `build_release_zip` の例外型および一時ファイルの自己除外手順が未記載<br>**✅ After**: `ReleaseValidationError(Exception)`（終了コード `1`）と `FileNotFoundError` / `OSError` / `argparse` エラー（終了コード `2`）の例外分離を `UNIT-003` に明記し、`build_release_zip` が同一ディレクトリに生成する一時ファイル（例: `.tmp_release_*.zip`）を `collect_release_entries` の除外対象かつ `try/finally` 確実削除対象とする旨を追記する。 | 版数 0.2 に反映。`ReleaseValidationError`（終了コード `1`）と `FileNotFoundError`/`argparse`/`OSError`（終了コード `2`）の例外分離、および `.tmp_release_*.zip` の自己除外と `try/finally` 削除を `UNIT-003` と 7 章表 2 へ明記。 | 解決済 |

## 合格項目の検証根拠（第1周）

1. **全体構造・非循環依存（DAG）と 1 ユニット 1 責務（C1/C2）**: 合格
   - 根拠引用（`SW205` 3.1節・図1）: 「`UNIT-001`・`UNIT-002`・`UNIT-003`・`UNIT-005`・`UNIT-006` は相互に独立し、`UNIT-004`（案内文書同期）のみが `UNIT-002`・`UNIT-003`・`UNIT-005` の仕様へ依存する非循環構造（DAG）とする。」
2. **ロジックと I/O 分離・後方互換方針（C2）**: 合格
   - 根拠引用（`SW205` 3.2節 `UNIT-001`）: 「`MdBlock.items` 読取側には 3 要素タプルと 4 要素タプル双方を受理する互換ヘルパー `_unpack_list_item(item)` により、既存呼び出し元の破壊を防ぐ。」および純粋ロジック `parse_markdown` / `_tokenize_inline_md` / `collect_release_entries` の分離。
3. **アーキテクチャ決定記録（ADR）の捨てた選択肢と理由（C1/C2）**: 合格
   - 根拠引用（`SW205` 8.1節 `ADR-001`〜`ADR-003`）: `ADR-001`「捨てた選択肢: Word XML の `w:numPr` へ独自連番定義を動的生成する方式（テンプレートごとに `numbering.xml` 構造が異なり破損リスクが高いため不採用）。」、`ADR-002`「捨てた選択肢: `tests/` 内に残して `unittest.skipTest` で条件スキップする方式」、`ADR-003`「捨てた選択肢: `export_skillset.py` へのサブコマンド混載」。
4. **事前棚卸し反映・`SWP6` TBD 解消・`REQ↔UNIT` トレーサビリティ（C3）**: 合格
   - 根拠引用（`SW205` 1.2節・8.2節 表3/表4・8.3節 表5）: 1.2節「OS・Python ランタイム: `Windows-11-10.0.26300-SP0` / Python `3.15.1`」「未導入パッケージ: `janome`・`pytest`」「Word 標準テンプレート実測（`docs/templates/office/Normal.dotm`）: `List Number` なし、`List Bullet` なし、`Heading 1` 自動番号あり」、8.2節 表3「テストフレームワーク | Python 標準ライブラリ `unittest`」「単一リグレッションコマンド（案件共通） | `python -m unittest discover -s tests`」。
5. **`REQ-004`（`UNIT-005`）・`REQ-005`（`UNIT-006`）のガイドライン設計（C1/C3）**: 合格
   - 根拠引用（`SW205` 3.2節 `UNIT-005`・`UNIT-006`）: `UNIT-005`「特定モデル世代名および固有モデル ID が 0 件であり、異常系一時コピー検証で欠落・混入時に失敗検知できること。」、`UNIT-006`「既存の 4 分岐判定基準・変更セット保護・全自動回帰・`Carry-over` 厳格基準を変更せず追記する。」
6. **Mermaid 10 ノード上限・図下表上・段落分割・可読性（C5）**: 合格
   - 根拠引用（`SW205` 3.1節 図1・4.2節 図2・5.1節 表1〜8.3節 表5）: 図1（6 ノード）および図2（4 参加者）はともに 10 ノード以下で図下キャプション（`図1：ソフトウェア全体構成とユニット間依存関係` / `図2：配布 ZIP 生成 CLI（UNIT-003）の処理シーケンス図`）、表1〜表5 はすべて表上キャプション。

## 総合判定（第1周）

- **判定**: **REVIEW: REJECTED**（High: 3 件 / Mid: 3 件 / Low: 0 件）
- **差し戻し理由**: `R001`（`--summary` 仕様矛盾）、`R002`（6章 `.agents/AGENTS.md`・`*.pyc` 除外定数欠落）、`R003`（`tests/test_v723_template_isolation.py` 配布後失敗・再帰リスク）の High 3 件、および `R004`〜`R006` の Mid 3 件を解消するため、`architect` へ差し戻す。

---

## 第2周レビュー確認結果（2026-12-06 / Architecture Reviewer）

第 1 周指摘 `R001`〜`R006` の `SW205`（版数 0.2）への反映内容、および `check_report.md`（`DADA-VERIFY: OK | High=0 / Mid=0 / 要確認=0`）と `SW105`（版数 1.0）・`SWP6`（版数 1.0）との突合結果を以下に示す。新規指摘は 0 件である。

1. **R001 解消確認（`UNIT-003` / 5.1節 表1 出力仕様の整合）**: 合格
   - 根拠引用（`SW205` 3.2節 `UNIT-003`・5.1節 表1）: 「`main`: 終了コード `0` を返し、通常実行・`--dry-run` ともに末尾へ 1 行要約 `PACKAGE-RELEASE: OK | mode=<build|dry-run> | included=<N> | excluded=<M> | output=<zip_path>` を必ず出力する。`--dry-run` 時は同梱予定一覧（`INCLUDE: <rel_path>`）に続けて 1 行要約を出し、`--summary` 指定時は一覧出力を抑止して 1 行要約だけ印字する。」および表1 `--summary` 行「同梱予定一覧（`INCLUDE:` 行）の詳細出力を抑止し、1 行要約だけ標準出力へ印字（未指定時も 1 行要約は末尾へ出力）」。
2. **R002 解消確認（6章 配布除外確定定数と `SW105` 表3 の完全一致）**: 合格
   - 根拠引用（`SW205` 6章 `UNIT-003`）: 「`DEFAULT_EXCLUDED_REL_FILES`: `(".agents/AGENTS.md",)`」「`DEFAULT_EXCLUDED_DIR_NAMES`: `("__pycache__", ".git")`（全階層除外対象のディレクトリ名）」「`DEFAULT_EXCLUDED_FILE_NAMES`: `(".env", ".env.local", ".DS_Store")`（全階層除外対象のファイル名）」「`DEFAULT_EXCLUDED_SUFFIXES`: `(".pyc",)`（全階層除外対象の拡張子）」。
3. **R003 解消確認（`UNIT-002` テスト分離境界・配布後非衝突・4ガイド検証対象明示）**: 合格
   - 根拠引用（`SW205` 3.2節 `UNIT-002`・8.2節 表4）: `UNIT-002` 後方互換方針「配布対象 `tests/` 内から `tests_template/` への参照と再帰実行を行わず、配布後の案件環境単独でも全件合格する。」、`validate_template_guides`「4 ガイド（`docs/guidelines/antigravity_adapter.md`・`agent_def_phase_addon.md`・`revision_guide.md`・`docs/process/phase5_evaluation_guide.md`）検査用のリポジトリルートパス」、表4 `TC-005〜TC-006 | REQ-002 | UNIT-002 | tests_template/test_template_readme_and_guides.py`。
4. **R004 解消確認（`TC-014` BOM 付き UTF-8 読込許容・`cp932`/UTF-8 コンソール出力互換）**: 合格
   - 根拠引用（`SW205` 3.2節 `UNIT-001`・`UNIT-003`）: `UNIT-001`「`parse_markdown`: 冒頭で先頭 BOM `\ufeff` を除去し、戻り値型 `Tuple[Dict[str, str], List[MdBlock]]` で返す。」「`export_md_to_docx` / `export_md_to_pdf` / `export_md_to_pptx`: `encoding="utf-8-sig"` で読込み」、`UNIT-003`「標準出力・標準エラーには安全印字ヘルパー（`cp932` 非 UTF-8 端末では置換 `errors="replace"`、UTF-8 端末・パイプでは UTF-8 文字列出力）を適用する。」
5. **R005 解消確認（`UNIT-001` `main` 公開 IF 追加・PDF/PPTX リスト描画仕様）**: 合格
   - 根拠引用（`SW205` 3.2節 `UNIT-001`・5.2節）: `UNIT-001`「`main(argv: Optional[List[str]] = None) -> int`: CLI サブコマンド引数列」、5.2節「PDF リスト描画（`export_md_to_pdf`）は `indent` に応じた左インデント（`"&nbsp;&nbsp;" * indent`）と元番号プレフィックス（番号付きのときは `f"{marker} "`、箇条書きのときは `"• "`）を付け、`escape(clean_inline_md(itm)).replace("\n", "<br/>")` で項目内改行を描画する。」「PPTX リスト描画（`_group_blocks_into_slides` / `export_md_to_pptx`）は番号付きのときに `f"{marker} {clean_inline_md(itm)}"`、箇条書きのときに `clean_inline_md(itm)` を生成し、`paragraph.level = min(max(indent, 0), 4)` へ階層を設定する。」
6. **R006 解消確認（`UNIT-003` 例外型分離・`.tmp_release_*.zip` 自己除外と削除）**: 合格
   - 根拠引用（`SW205` 3.2節 `UNIT-003`・7章 表2 #4〜#8）: `UNIT-003`「`ReleaseValidationError(Exception)`: 配布前提条件・禁止同梱・不正パス違反を表す検証例外クラス」「`build_release_zip` は `try / finally` における一時ファイル `.tmp_release_*.zip` の確実な削除によって不完全 ZIP を残さない。」
7. **全 `TC-001`〜`TC-014` 実行可能性・構造・可読性（C1/C2/C3/C5）**: 合格
   - 根拠引用（`SW205` 3.1節 図1・4.2節 図2・8.1節 `ADR-001`〜`ADR-003`・8.2節 表3〜表4）: 非循環 DAG（6 ユニット）、10 ノード上限内の図1（6 ノード）・図2（4 参加者）の図下キャプション、表1〜表5の表上キャプション、全 `TC-001`〜`TC-014` の担当ユニット・検証対象ファイル割当が完結している。

## 総合判定（第2周）

- **判定**: **REVIEW: APPROVED**（残 High: 0 件 / Mid: 0 件 / Low: 0 件）
- **所見**: `R001`〜`R006` がすべて適切に解消され、`SW105`（1.0）・`SWP6`（1.0）および実環境棚卸し結果との整合性、全 `TC-001`〜`TC-014` の実行・観測可能性、ASDoQ 重点特性を満たしているため、Phase 3 承認ゲートへの提出を承認する。
