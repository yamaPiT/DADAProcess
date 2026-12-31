<!-- UNIT-013 (既存: UNIT-010) / REQ-002, REQ-003, REQ-004, REQ-006, REQ-007, REQ-008 | UNIT-006 / REQ-005 | UNIT-011 / REQ-003 | v7.3.2: UNIT-009 (REQ-007) | v7.3.3: UNIT-007 (REQ-004, REQ-008) | v7.3.4: UNIT-007 (REQ-006) | v7.3.6: UNIT-010 (REQ-009), UNIT-012 (REQ-011), UNIT-015 (REQ-014), UNIT-021 (REQ-020) -->

# DADA 改訂開発オンデマンドガイドライン (Revision Guide)

本ガイドラインは、Phase 0 で **Hotfix / Minor / Major の改訂開発**と判定されたときのみオンデマンドで読み込む手順正本です（新規開発では一切読み込まない）。改訂の実行および運用チェックリスト・計画回答時は、応答冒頭（開始・完了時）に思考過程 3 項目（**①現在地 ②判断の根拠 ③次の一手**）を明示する。

**目的別ジャンプ目次**

| やりたいこと | 読むべき節 |
| :--- | :--- |
| 改訂スケール 4 分岐・マイナ改訂宣言・統合ゲートを確認する | 第 1〜2 節 |
| 差分執筆・差分レビュー・`Carry-over` 厳格基準を確認する | 第 3〜4 節 |
| 改訂用 CLI（`dada_impact` / `dada_sync` / `dada_regression`）を引く | 第 5 節 |
| Hotfix 軽量反映・クローズ 5 点セット・同版追補 4 条件を確認する | 第 6〜7.3 節 |
| 上流 2 エージェント統合モード・クリーンリビルド手順を使う | 第 7.4〜8 節 |

## 1. Phase 0 改訂スケール 4 分岐判定基準

既存開発文書と利用者依頼から、以下の順で最も安全側の区分を決定する。判定不能のときは安全側の **Major** とする。

| 区分 | 判定条件 | 実行経路 |
| :--- | :--- | :--- |
| **Hotfix** | `SW105`・`SW205` の仕様変更不要な誤記修正や局所バグ修正 | Phase 4 → 5 |
| **Minor(設計無変更)** | 後方互換な小要求追加・オプション追加であり、`SW205` のユニット追加・公開IF変更・依存変更なし | Phase 1 → 2 → 4 → 5 |
| **Minor(軽微設計差分)** | 後方互換を保ったまま `SW205` へ小ユニット追加または局所的な設計差分を加える | Phase 1 → 2 → 3 → 4 → 5 |
| **Major** | 骨格変更、公開契約・保存形式の破壊的変更、認証方式等の全面置換、新規技術選定、または判定不能 | Phase 1 → 2 → 3 → 4 → 5（全工程） |

## 2. マイナ改訂判定宣言と Phase 1+2 統合ゲート（Minor 限定）

1. **冒頭明示宣言**: `Minor`（設計無変更／軽微設計差分）と判定したときは、応答冒頭で必ず次の形式を宣言する。
   - 「`マイナ改訂（Minor(設計無変更) / Minor(軽微設計差分)）と判定しました`」
   - 判定理由、変更セット（起点 ID・影響範囲 `UNIT`/`TC`）、凍結範囲、および改訂経路を列挙する。
2. **末尾進行表示の改訂欄**: 改訂実行中は、全応答末尾 1 行へ `| 改訂: <区分>` を付加する（例: `| 改訂: Minor(設計無変更)`）。
3. **Phase 1+2 統合ゲート（オプション）**: `Minor` 判定のときのみ利用可否を Product Owner へ確認する。
   - 利用者が統合ゲートを拒否または通常ゲートを指定したときは、即座に**通常ゲート（Phase 1 承認後に Phase 2 承認を別途取得）**へ切り替える。
   - **承認前実装の絶対禁止**: 統合ゲートが有効な間であっても、要求仕様差分とテスト仕様差分の承認前にコードや「仮ファイル」名目の実装・テストを生成・編集してはならない。

## 3. 変更セット駆動の差分執筆・差分レビュー・停止規則

- **影響抽出（必須確認）**: Phase 0 / 引継前に影響解析を実行し、起点 ID・依存先・上位依存元推移閉包・関連 `TC`・許可ファイル集合を特定し、`docs/process/last_phase_summary.md` へ変更セットと凍結範囲を書き出す。
- **作成役の差分執筆ルール**:
  - 変更セットと影響範囲の節・ユニットのみを差分更新し、凍結範囲の本文改変、削除、および「`...省略...`」「`以下同文`」等の省略記述を禁止する。
  - 廃止は `[廃止 vX.Y]` を明記し、欠番 ID を別要求名・別名義へ再利用することを禁止する。新規要求は常に新番号を発番する。
  - 参照先ひな形・文書が不在のときは推測補完で作成せず、即停止して欠損パスを報告する。
- **レビュー役の差分フォーカスルール**:
  - 指摘と根拠検証を変更 ID と影響境界へ集中し、無関係な凍結済み `REQ-ID` / `UNIT-ID` への趣味的書き直し要求や無断編集を出さない。
  - 変更内容と凍結範囲の間に**直接矛盾**を検知したときは、凍結範囲を独断修正せず `REVIEW: REJECTED` で停止し、**変更セット拡張または `Major` 昇格**を提案する。自己校正は最大 2 周（3 周目禁止）。

## 4. 全自動回帰と選択回帰（`Carry-over`）の厳格基準

- **全自動テスト 100% 実行必須**: `全自動回帰`（自動区分）および単体テスト全件は毎回実行し、前版件数以上・失敗 0・`skip` 0 件を必須とする。
- **選択回帰 (`Carry-over`) の適用資格**: 影響範囲外かつ `スモーク必須` 外の手動 `TC`、および影響範囲外の `EV-ID` に限り、前版 Pass 記録があるときのみ結果欄へ `Carry-over（vX.Y Pass / 影響なし）` と記載できる。書式欠落や自動区分・影響内・スモーク必須への適用は `High` とする。
- **`Minor(設計無変更)` 時の `SW205` 表同期と完了時ベースライン更新（必須）**:
  - `Minor(設計無変更)` で新規 `TC-ID` を追加したときは、Phase 4 完了時または次回 `SW205` 更新時に `SW205` のトレーサビリティ表へ当該 `TC-ID` を追記同期する。
  - Phase 4 完了ゲート通過直前（`context-reset` 直前）に `python tools/dada_regression.py snapshot --version <X.Y> --summary` を実行し、`docs/process/.regression_baseline.json`（文書・テスト・ワークスペース `files` ハッシュ）を最新化する。

## 5. 改訂用 CLI コマンド一覧（5 章 ACI 一致）

- 影響範囲解析（カンマ区切り可）: `python tools/dada_impact.py analyze --ids REQ-002 --summary`
- 凍結範囲違反検査（Worktree 等で `git diff` 不可時は `.regression_baseline.json` へ自動フォールバック）: `python tools/dada_impact.py check --ids REQ-002 --git-diff --summary`
- ベースライン保存（`files` ハッシュ含む）: `python tools/dada_regression.py snapshot --version 1.0 --summary`
- 文書デグレード検査（カンマ区切り可。v7.3.6 より既定で影響 ID 自動展開有効、`--no-expand-impact` で抑止、`--changed-ids auto` で `last_phase_summary.md` 抽出可。Major 全面リベース時は `--scale major` または `--changed-ids all`）: `python tools/dada_regression.py verify-docs --changed-ids REQ-002 --summary`
- `TM101` 自動生成・差分検査（v7.3.6）: `python -B tools/dada_sync.py tm101 --root . --check --summary`
- 差分変更パケット生成（v7.3.6）: `python -B tools/dada_impact.py extract --ids REQ-002 --packet --summary`
- 回帰・Carry-over検査（カンマ区切り可）: `python tools/dada_regression.py verify-tests --impact-tcs TC-002 --summary`
- **変更範囲優先統合検証（Phase 4 は既定で `report` と `SWP6` 文章品質を包含）**:
  - `python -B tools/dada_verify.py --phase 1 --target auto --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --changed-ids REQ-002 --focus-changed --decision1 auto`（既定 `auto`、外部通信抑止時は `--decision1 off`）
  - **ベースライン更新前のマイナ改訂 Phase 4 検証**: 変更セット内の既存 `UNIT-ID` が凍結改変 `High` と誤検知されないよう、`--changed-ids <起点REQ-ID>` または `--changed-ids auto`（`docs/process/last_phase_summary.md` の単一行 `変更セット:` から明記 ID を抽出・重複排除マージ）を付与する。
  - `python -B tools/dada_verify.py --phase 4 --changed-ids REQ-002 --summary`（または `--changed-ids auto`。`--phase 4` は既定で `SWP6` 5〜6章の `report` および文章品質検査を包含。報告書確定前の中間確認時のみ `--skip-report` を指定する）
- **連続マイナ改訂での版数固定テスト自壊防止**: 配布マニュアルや案内ページの版数検証では最新ヘッダの固定値比較を避け、更新履歴欄の参照や正規表現（例: `r"v\d+\.\d+\.\d+"`）を使用する。
- フェーズ開始・終了計測:
  - `python tools/dada_metrics.py start --phase 1 --dev-type minor_no_design --exec-mode gate`
  - `python tools/dada_metrics.py end --phase 1 --status done --changed-ids-count 1 --cli-calls 1`
  - `python tools/dada_metrics.py report --baseline-type initial --target-type minor_no_design --min-reduction 40.0 --summary`
- 改訂比較ベンチマーク: `python tools/dada_benchmark.py --compare-logs docs/process/sample_v70_metrics.jsonl docs/process/sample_v71_metrics.jsonl --degrade-log docs/process/sample_degrade_compare.json --min-revision-reduction 40.0 --summary`

## 6. Phase 5 ドキュメント系 Hotfix 軽量運用ルール

Phase 5 人間評価中に発生する、コード変更を伴わないマニュアル・`README.md`・`LICENSE` 等の文書微修正は、修正内容の性質に応じて以下の基準で切り分ける。

| 区分 | 対象となる修正内容 | `BUG101` 記録 | 必要な工程 |
| :--- | :--- | :--- | :--- |
| **BUG101 記録必須（Hotfix / Minor）** | 機能不具合、変換不具合（`tools/office_io.py` の出力崩れ等）、リンク切れ・アンカー切れ、仕様や数値の誤り、手順不整合、ならびに `SW105`・`SW205`・`SWP6` の仕様・条件・数値変更またはプログラムコード・テストコードの変更を伴う修正 | **必須** | `BUG101` 記録後に Hotfix（Phase 4→5）または `Minor` 改訂で修正・回帰検証 |
| **軽量反映可（ドキュメント系 Hotfix）** | プログラムコードおよびテストコードを変更せず、かつ `SW105`・`SW205`・`SWP6` の要件・条件・数値を変更しない、マニュアル・`README.md`・`LICENSE`・解説文書の誤字脱字修正、表現調整、体裁・レイアウト微修正 | **不要** | 対象文書を直接修正し、リンク・体裁を確認してコミット履歴へ変更内容を記録 |

### 軽量反映の適用手順と禁止事項
- **適用手順**: (1) 「コード無変更」かつ「`SW105`・`SW205`・`SWP6` の仕様・条件・数値無変更」を両方確認する。(2) 対象文書のみを直接修正し、相対リンク整合（Word/PDF 配布物がある場合は再生成）を確認してコミットする。
- **軽量反映の禁止事項**: 一見文書表現の微修正に見える修正であっても、`SW105`・`SW205`・`SWP6` の要件・条件・数値の変更、またはプログラムコード・テストコードの変更（`tools/office_io.py` の変換不具合修正を含む）を伴う場合は軽量反映を禁止し、必ず `BUG101` 記録（Hotfix）または `Minor` 改訂へ切り替える。

## 7. 実戦フィードバックに基づく改訂・Hotfix・クローズ規約

### 7.1 コード変更 Hotfix の独立レビュー・同期更新・状態遷移
- **独立レビューの必須化**: コード変更を伴う Hotfix であっても独立レビューを省略してはならない。コード差分は `code-reviewer`、テスト結果および `SWP6` 5〜6章は `test-reviewer` がそれぞれ独立確認する（該当成果物がない片方は省略理由を記録表へ明記する）。
- **同一変更単位の同期更新**: Hotfix および改訂修正では、`BUG101` と `SWP6`（テストマトリクス `TM101` 等を運用しているプロジェクトでは `TM101` も含む）を同一変更単位で同期更新する。
- **`REV101` / `BUG101` の状態遷移・`Closed` 責任者**:
  - 作成役が修正後に更新できる状態は **`解決済（再確認待ち）`** までとし、作成役自身による `Closed` 更新を禁止する。
  - レビュー役が再確認合格時に **`Closed`** へ更新する。外部レビューツール等でレビュー役が記録表ファイルを直接編集できない環境では、レビュー役の承認コメントを根拠リンク付きで記録表へ追記する。
- **`SWP6` 6.2 節 `Conditional Pass`（`条件付きPass` 許容）**:
  - 実機環境や外部アカウント確認等の任意・実機確認事項が残る場合は、`SWP6` 6.2 節に `判定: Conditional Pass`（`条件付きPass` 許容）と必須の **「残る条件」欄** を記載できる。ただし **自動区分および評価区分の必須テストが全件 Pass** であり、かつ **「残る条件」欄が非空** であることを必須要件とする。

### 7.2 Phase 5 改修クローズ 5 点セット
Phase 5 人間評価で発見された不具合の改修（Hotfix / Minor）をクローズする際は、以下 5 点をすべて完了条件とする（[phase5_evaluation_guide.md](../process/phase5_evaluation_guide.md) 第 4 節と統一）。
1. **`BUG101` 更新**: `docs/artifacts/BUG101_バグ管理表.md` に原因・修正内容を追記し、`解決済（再確認待ち）`（レビュー役再確認後に `Closed`）へ更新する。
2. **全回帰テスト再実行**: 単体テストおよび自動回帰テスト全件を再実行し、全 Pass（無許可 `Skip` 0 件）を確認する。
3. **`SWP6` 該当 `TC`・6.3 節反映**: `docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md` の該当 `TC` 結果と 6.3 節（および必要時の 6.2 節判定）へ反映する。
4. **進捗・引継ファイル更新**: `docs/process/impl_progress.md` と `docs/process/last_phase_summary.md` を最新化する。
5. **検証 CLI 5 本の実行**: `tools/style_check.py`、`tools/dada_verify.py`、`tools/dada_check.py`、`tools/agent_def_check.py`（**エージェント定義時のみ**）、`tools/dada_regression.py snapshot` を実行し異常 0 件とベースライン最新化を確認する。

### 7.3 検収〜リリース直前チェックリストと追補レビュー記録様式（v7.3.5）
- **検収承認〜リリース直前チェックリスト（正本参照）**: 文書クローズ同期・`git status --short` での意図しない削除（`D`）検知・最終監査確認の正本は [phase5_evaluation_guide.md](../process/phase5_evaluation_guide.md) 第 5 節を参照すること（SSOT 集約）。
- **Phase 5 同版追補（マイクロ修正）4 条件（正本参照）**: 版数を上げずに局所修正を行う場合の厳格 4 条件と最小差分手順は [phase5_evaluation_guide.md](../process/phase5_evaluation_guide.md) 第 6 節を参照すること。
- **同一改訂サイクル内の追補レビュー追記様式（`REV101`）**: 1 回の改訂サイクル内で追加要求や追補レビューが発生した場合は、既存指摘 ID を上書き・欠番再利用せず、`R-ADD-001` 形式の連番で `REV101_*.md` 末尾へ追記する。

| 指摘ID | 発生日 | 対象ドキュメント・箇所 | 重要度 | 指摘内容（追補） | 対応結果・修正内容 | ステータス |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| R-ADD-001 | YYYY-MM-DD | （追補対象・節） | High / Mid / Low | （`[ASDoQ:特性-副特性]` / `❌ Before` / `✅ After`） | （作成役は `解決済（再確認待ち）` 止め） | Open / 解決済（再確認待ち） / Closed |

## 7.4 小規模マイナ改訂向け「上流 2 エージェント統合モード（オプション）」（v7.3.6）

既定は Phase 1 → 2 → 3 のフェーズ分離維持とする。ただし以下の **4 つの安全弁をすべて満たす場合のみ**、上流サブエージェント数を 6 体 → 2 体へ集約できる（`.agents/AGENTS.md` ではなく本節を正本とする）。

1. **厳格な適用条件**: `Minor` 改訂かつ変更 `REQ` 6 件以下・破壊的 IF 変更なし・新規技術選定なし・**Product Owner の明示選択時のみ**適用する。条件外や未指定時は既定のフェーズ分離工程を実行する。
2. **一貫作成役 1 体内部の順次検証強制**: 単一コンテキストで `SW105` → `--phase 1` 検証 → `SWP6`（1〜4 章）→ `--phase 2` 検証 → `SW205` → `--phase 3` 検証の順を必ず守り、上流を飛ばして先に設計書を書かない。
3. **完全独立横断監査役 1 体（役割分離厳守）**: 作成役と別コンテキストの上位推論層が、3 文書＋文書間整合＋ASDoQ 品質＋「設計都合によるテスト甘化がないか」を最大 2 周で反証監査する（兼任禁止）。
4. **承認ゲート時の一括承認・承認前実装禁止**: 承認ゲート型では「上流 3 文書一括承認」として PO 合意を得てから Phase 4 へ進み、承認前のコード・仮ファイル作成を厳禁とする。

**上流統合モードの記録・監査・リセット運用規約（v7.3.6 追補）**:
- **`autoloop_log.md` 記録（2 行）**: 自律型では上流統合区間の開始時に `START` 行、監査合格・ゲート通過時に `PROCEED` 行の計 **2 行** を記録する。
- **上流完了後の `context-reset`（1 回）**: Phase 1・2・3 ごとではなく、上流 3 文書すべての監査合格・承認後に **`context-reset` を 1 回** 実行し、`docs/process/last_phase_summary.md` を Phase 4 着手向けへ更新する。
- **3 つの `REV101` への `R-ADD` 振り分け**: 横断監査役（`Upstream Auditor`）の指摘は、該当文書に応じて `REV101_Requirements.md` / `REV101_Test.md` / `REV101_Design.md` の 3 ファイルへ **`R-ADD-NNN`** 連番で振り分け記録する。
- **軽量 `change_packet.md`（`--depth 1`）活用**: `Upstream Auditor` へ渡す入力には、全文ではなく `python -B tools/dada_impact.py extract --ids <変更REQ-ID> --packet --depth 1` で生成した軽量 `docs/process/change_packet.md`（ハブ経由波及圧縮済）を優先活用する。

## 8. 要件原点クリーンリビルド手順（`IMP-001` / v7.3.4）

既存の `SW105` を要件原点として、コードや設計を白紙から再構築する場合は、以下の手順で保全と初期化を行う。

1. **事前保全（必須・破壊的操作前確認）**: 初期化前に現在の状態を必ず `git commit` およびタグ（例: `pre-rebuild-vX.Y`）または退避ブランチへ保全する。Product Owner の明示承認なしに履歴や旧成果物を削除してはならない。
2. **保全対象（初期化しないファイル）**:
   - 原点となる `docs/artifacts/SW105_ソフトウェア要求仕様書.md`
   - 外部連携・設定資産（`.env.local`・`.gitignore`・配布設定等）
3. **初期化対象（クリーンリビルド時にリセットするファイル）**:
   - `docs/process/.regression_baseline.json`（ベースラインリセット。再構築後の Phase 4 完了時に `dada_regression.py snapshot` で再生成する）
   - 旧 `docs/artifacts/REV101_Requirements.md` / `REV101_Test.md` / `REV101_Design.md`（テンプレート状態へ戻す）
   - 旧 `docs/artifacts/BUG101_バグ管理表.md`（テンプレート状態へ戻す）
   - 旧 `docs/process/impl_progress.md` / `docs/process/eval_report.md`（該当案件分をリセット）
   - 旧 `docs/artifacts/SWP6_*` / `SW205_*` / `TM101_*`（Phase 2〜3 で原点 `SW105` から再作成）
4. **ベースライン再生成と検証**: リビルド中は `--scale major`（または初回同様ベースラインなし）で検証し、Phase 4 完了ゲート通過直前に `python -B tools/dada_regression.py snapshot --version <新X.Y> --summary` で新ベースラインを保存する。

## 禁止事項
- **参照・記録時の個人ホーム絶対パス転記禁止**: レビュー記録（`REV101_*.md`）や報告書・進捗台帳へ、Worktree の `.git` 参照パスなど個人ユーザー名を含む実ホーム絶対パスを転記してはならない（相対パスまたは `<repo-root>` 表記を用いる）。
- 新規開発（`initial`）フェーズでの本ガイドライン読込、および承認前ソース・テストファイル（「仮ファイル」含む）の作成。
- 凍結範囲の無断改変・省略記載、欠番 ID の再利用、不在参照の推測補完。
- 自動区分・スモーク必須・影響範囲内テストへの `Carry-over` 適用、自己校正 3 周目突入（最大 2 周）、同一テスト 5 回以上連続失敗時の強行継続。
