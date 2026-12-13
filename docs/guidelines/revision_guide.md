<!-- UNIT-013 (既存: UNIT-010) / REQ-002, REQ-003, REQ-004, REQ-006, REQ-007, REQ-008 | UNIT-006 / REQ-005 -->

# DADA 改訂開発オンデマンドガイドライン (Revision Guide)

本ガイドラインは、Phase 0 で **Hotfix / Minor / Major の改訂開発**と判定されたときのみオンデマンドで読み込む手順正本です（新規開発では一切読み込まない）。改訂の実行および運用チェックリスト・計画回答時は、応答冒頭（開始・完了時）に思考過程 3 項目（**①現在地 ②判断の根拠 ③次の一手**）を明示する。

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
- 文書デグレード検査（カンマ区切り可）: `python tools/dada_regression.py verify-docs --changed-ids REQ-002 --summary`
- 回帰・Carry-over検査（カンマ区切り可）: `python tools/dada_regression.py verify-tests --impact-tcs TC-002 --summary`
- 変更範囲優先統合検証（`--target auto` で従来型時は `agent_def_check` 自動スキップ、`--changed-ids` 影響展開＋カンマ区切り対応）: `python tools/dada_verify.py --phase 1 --target auto --input docs/artifacts/SW105_ソフトウェア要求仕様書.md --profile sw105 --changed-ids REQ-002 --focus-changed --decision1 auto`（既定 `auto`、外部通信抑止時は `--decision1 off`）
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

## 禁止事項
- 新規開発（`initial`）フェーズでの本ガイドライン読込、および承認前ソース・テストファイル（「仮ファイル」含む）の作成。
- 凍結範囲の無断改変・省略記載、欠番 ID の再利用、不在参照の推測補完。
- 自動区分・スモーク必須・影響範囲内テストへの `Carry-over` 適用、自己校正 3 周目突入（最大 2 周）、同一テスト 5 回以上連続失敗時の強行継続。
