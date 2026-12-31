<!-- UNIT-014 / REQ-001, REQ-002, REQ-006, REQ-008, REQ-009 | v7.3.6: UNIT-010〜UNIT-016 (REQ-009〜REQ-015), UNIT-017〜UNIT-022 (REQ-016〜REQ-021) -->
# DADA プロセス 全体設計・技術詳細解説 (Architecture Overview)

本ガイドは、ルート `README.md` から分離・移管した **DADA（Document-and-Agent-Driven Agile）プロセス** の技術詳細・設計原則・運用ノウハウをまとめた正本リファレンスです。導入手順や日常の使い方は [`README.md`](../../README.md) を参照してください。

**目的別ジャンプ目次**

| やりたいこと | 読むべき章 |
| :--- | :--- |
| DADA の概要・7 つの仕組み・向き不向きを知る | 第 1 章 |
| フェーズ構成・3 層アーキテクチャを理解する | 第 2〜3 章 |
| 検証 CLI 体系・Decision 2・運用ノウハウを調べる | 第 4 章以降 |

---

## 1. DADAプロセスとは？

**DADA（Document-and-Agent-Driven Agile）** は、人間が読める開発文書を中心に置き、人間と AI が協同開発するワークフローです。**V字プロセス** を基本に、開発後の要求変更を反復的に受け入れる **アジャイルの反復性** を組み合わせています。

AI と長い対話を続けると、コンテキストの制約で過去の決定事項が抜け落ちます。AI がどこをどう変えたかも、コード差分だけでは人間から追いにくくなります。DADA では決定事項をコードより先にリポジトリ内の Markdown 文書へ確定します。その文書を **唯一の正本（Single Source of Truth）** として参照するため、認識のズレや手戻りを仕組みから防げます。

### 1.1 DADAプロセスを使う 4 つのメリット

- **実装前の手戻り防止**: 設計より先に総合テスト仕様を書き、テストで確認できない曖昧な要求を Phase 1 で解消できます。
- **精度とコストの両立**: 工程ごとのコンテキストリセット、決定論的スクリプト検証（LLM トークン 0）、および役割に応じたモデル層配分（上位推論層と軽量・高速層の使い分け）により、見落としと週間トークン／クオータ消費を抑えます。
- **改訂するほど効果が出る資産再利用**: マイナ改訂では凍結範囲を機械保護しつつ既存資産を再利用できます。Phase 4 完了時のベースライン自動更新と Worktree ハッシュ比較フォールバックも備えています（`v7.0` vs `v7.1.0` サンプル実測で経過時間 **49.8% 削減**・意図的デグレード **3/3 阻止**）。
- **共有・納品しやすい文書品質**: ASDoQ 品質モデル・`JP-Humanizer`・Office/PDF 変換を備え、MIT License で自社標準に合わせて調整できます。

### 1.2 DADAプロセスを支える 7 つの仕組み

**表1：DADAプロセスを支える 7 つの仕組み**

| 仕組み | 何をするか | 開発者にとっての良さ |
| :--- | :--- | :--- |
| **文書を正本にする** | 要求（`SW105`）・テスト（`SWP6`）・設計（`SW205`）を先に文書化します。承認ゲート型は人の確認、自律型は機械検証と自己レビューを関門にします。 | 仕様と実装のズレを防げます。「AI が何を変えたか分からない」不安を減らせます。 |
| **設計の前にテストを書く** | 設計書より先に総合テスト仕様（`SWP6`）を作ります。テストを書けない要求は曖昧と判断し、設計や実装の前（Phase 1）へ差し戻せます。 | 設計や実装をやり直す大きな手戻りを減らせます。完成状態の認識も初期に揃います。 |
| **工程ごとにコンテキストをリセットする** | フェーズ移行時は `docs/process/last_phase_summary.md` と承認済み文書だけを引き継ぎ、雑談や試行錯誤を切り離します。 | 対話が長くなっても AI の判断がブレにくくなります。履歴肥大化による忘却も防げます。 |
| **機械チェックをスクリプトに任せる** | ID 対応漏れ、曖昧語、文章ルール、構成整合の照合を `tools/dada_verify.py` をはじめとする Python スクリプトで検査します。 | LLM の読み落としを防げます。消費トークンと待ち時間も同時に削減できます。 |
| **役割分離と自己レビュー** | 各工程の後に AI が独立したレビュー役へ切り替わり、`REV101` や `BUG101` へ記録して修正します。 | 作成役の自己承認を防げます。人が文書を確認する前に基礎品質を底上げできます。 |
| **資産を活かした安全な反復改訂** | Phase 5 の動作確認で出た追加要望を `Hotfix` / `Minor` / `Major` へ仕分けます。Phase 4 完了時のベースライン自動更新や Worktree 向けハッシュ比較を含め、凍結範囲と全自動テスト回帰を機械検査します。 | デグレードを恐れずに継続改善できます。マイナ改訂を短い開発サイクルで回せます。 |
| **不変条件と手順の分離** | 必ず守る原則（不変条件）と作業手順を切り分けて定義しています。 | AI モデルの進歩に合わせて、品質担保を保ったまま処理効率を引き上げられます。 |

### 1.3 向いている場面・向かない場面

文書を残して進める分、作業の規模や目的に応じて向き・不向きがあります。

**表2：DADAプロセスの向き・不向き**

| 区分 | 場面 | 補足 |
| :--- | :--- | :--- |
| **向いている** | 中〜大規模の開発・長期保守するプロジェクト | 仕様や設計判断が文書に残るため、対話が長くなっても整合性を保てます。 |
| **向いている** | 品質や説明責任が重視される開発 | 要件・設計・テストの対応関係（`REQ` ↔ `UNIT` ↔ `TC`）と検証証拠を手元に残せます。 |
| **向いている** | 試作から段階的に育てる開発・エージェント定義開発 | 承認ゲート型で慎重に進める形も、自律型で素早く形にして改訂を重ねる形も選べます。 |
| **向かない** | 数十行の小さなスクリプトや見た目だけの微調整 | 5 段階の文書工程は重すぎるため、AI へ直接指示して直す方が手軽です。 |
| **向かない** | ゴールがまだ言葉にならない探索 | 何を作りたいかのメモが 1〜2 行書ける段階になってから DADA へ入れると安定します。 |

工程ごとに文書で区切る **ウォーターフォール型の見通しやすさ** と、実動作を踏まえて仕様から素早く直せる **アジャイル型の反復性** を掛け合わせた枠組みです。さらに、**Spec-Driven Development（仕様駆動開発）** と **Context Engineering** の実践手順も内蔵しています（参考: IPA [ESPR Ver.2.0](https://www.ipa.go.jp/archive/publish/secbooks20071119.html)）。

---

## 2. Antigravity 標準エージェントと DADA エージェントの詳細メカニズム

DADA プロセスは、Google Antigravity App に内蔵された標準エージェントを置き換える別製品ではありません。**「Antigravity 標準エージェント（実行エンジン）」の上に、「DADA の憲法・スキル群（工程・規律・品質ゲート）」を載せて動かす二層構造** です。

**表3：Antigravity 標準エージェントと DADA エージェントの役割分担**

| 層 | 正体 | 主な責務 |
| :--- | :--- | :--- |
| **実行エンジン層（Antigravity 標準エージェント）** | App に標準搭載された AI 本体・ツール群（ファイル読書き・コマンド実行・`invoke_subagent`・Worktree 管理・権限サンドボックス） | ユーザーとの対話、ファイルの読み書き、スクリプト実行、独立サブエージェントの起動、安全な承認確認 |
| **工程・規律層（DADA エージェント／スキル群）** | `.agents/AGENTS.md`（ワークスペース憲法）＋ `.agents/skills/`（17 本の専門スキル）＋ `tools/`（決定論的検証ツール） | Phase 0〜5 の工程進行、4 原則の強制、ID 体系、レビュー役と作成役の役割分離、機械検証の終了コード判定 |

### 2.1 協調動作のメカニズム

1. **起動とルール注入**: チャットで「DADAプロセスで開発を開始してください」と伝えると、Antigravity 標準エージェントが `.agents/AGENTS.md`（不変条件正本）と `.agents/skills/dada-process/SKILL.md` を読み込みます。この読み込みにより、標準エージェントが DADA オーケストレーターとして振る舞います。
2. **役割の切り替え（ペルソナ純化）**: Phase ごとに `requirements-engineer`・`test-engineer`・`architect`・`programmer` や、各レビュー用スキル（`requirements-reviewer`・`test-reviewer`・`architecture-reviewer`・`code-reviewer`）をオンデマンドで読み込み、作成役とレビュー役を分離します。
3. **アテンション・リセットとサブエージェント委譲**: Antigravity App では工程移行や定型実装時に `invoke_subagent` で独立したサブエージェントを起動できます。過去の雑談や試行錯誤を切り離し、`docs/process/last_phase_summary.md` と承認済み文書パスだけを渡すことで、判断のブレとトークン消費を抑えます。
4. **機械検証との結合**: 標準エージェントは自身の推論だけで合格と宣言せず、`tools/dada_verify.py` や `tools/asdoq_lint.py` といった決定論的 Python ツールをコマンド実行し、終了コード `0` を確認してから次のゲートへ進みます。
5. **他ツールへの移植性**: 規律層（`.agents/`・`docs/`・`tools/`）はオープン標準の Markdown と Python 標準ライブラリで構成されています。そのため Codex・Claude Code・Grok Build・GitHub Copilot 上でも同じ工程・規律を再現できます（詳細: [`multi_tool_setup_guide.md`](multi_tool_setup_guide.md)）。

---

## 3. 開発文書の品質と効率を高める 7 つの工夫（技術詳細）

人間にとっての読みやすさと、AI の低コスト・高精度な処理を両立させるための **7 つの工夫** の技術詳細です。

**表4：7 つの工夫と担当資産一覧**

| # | 工夫のポイント | 担当スキル・ツール・ガイドライン |
| :---: | :--- | :--- |
| **①** | **Markdown 正本＋指示 1 つで Office / PDF 変換・差分編集** | [`.agents/skills/office-document/`](../../.agents/skills/office-document/SKILL.md) ＋ [`tools/office_io.py`](../../tools/office_io.py) |
| **②** | **文書の目次・Office 書式・社内用語ルールの会社標準化** | [`docs/templates/`](../templates/README.md) ＋ [`docs/templates/office/`](../templates/office/README.md) ＋ [`tools/asdoq_dictionary.json`](../../tools/asdoq_dictionary.json) |
| **③** | **意味・数値を 100% 保ったまま AI-Slop を除去（`JP-Humanizer`）** | [`.agents/skills/JP-Humanizer/`](../../.agents/skills/JP-Humanizer/SKILL.md) ＋ [`tools/style_check.py`](../../tools/style_check.py) |
| **④** | **ASDoQ 6大品質特性の三層ロード＋反証駆動レビュー・図表規則** | [`.agents/skills/asdoq-reviewer/`](../../.agents/skills/asdoq-reviewer/SKILL.md) ＋ [`asdoq_checklist.md`](asdoq_checklist.md) |
| **⑤** | **3層ハイブリッド検証（統合CLI＋形態素解析＋`gemini-decision-2`）** | [`tools/dada_verify.py`](../../tools/dada_verify.py) ＋ [`tools/asdoq_lint.py`](../../tools/asdoq_lint.py) ＋ [`tools/dada_check.py`](../../tools/dada_check.py) ＋ [`tools/dada_benchmark.py`](../../tools/dada_benchmark.py) |
| **⑥** | **ポータブルコア層とモデル配分・Antigravity 最適化アダプター層の分離** | [`model_allocation_guide.md`](model_allocation_guide.md) ＋ [`antigravity_adapter.md`](antigravity_adapter.md) |
| **⑦** | **マイナ改訂のコスト最適化・多層デグレード防止・省コスト運用** | [`revision_guide.md`](revision_guide.md) ＋ [`tools/dada_metrics.py`](../../tools/dada_metrics.py) ＋ [`tools/dada_impact.py`](../../tools/dada_impact.py) ＋ [`tools/dada_regression.py`](../../tools/dada_regression.py) ＋ [`tools/package_release.py`](../../tools/package_release.py) |

### 3.1 工夫①：デフォルトは Markdown（`.md`）、指示で Office 文書・PDF へ変換

開発中はトークン節約と Git 差分追跡のため `docs/artifacts/*.md` で進行します。納品・社内承認時は、チャットで指示するだけで [`tools/office_io.py`](../../tools/office_io.py) が `.docx` / `.xlsx` / `.pptx` / `.pdf` を `docs/artifacts/office/` 配下へ出力します。Mermaid 図も編集可能なネイティブ Office 図形へ変換でき、表帳票は `BUG101.xlsx` / `SWP6.xlsx` へ出力可能です。

### 3.2 工夫②：開発文書・Office 文書の書式や用語ルールを「会社標準」に設定

1. **Markdown 目次の標準化（[`docs/templates/`](../templates/README.md)）**: 企業フォーマット（例: `MyCompany_SRS.md` や [`IEEE29148_2018_SRS.md`](../templates/IEEE29148_2018_SRS.md)）を配置し、起動時に指定します。
2. **Office デザインの標準化（[`docs/templates/office/`](../templates/office/README.md)）**: 既定の `Normal.dotm` / `Blank.potx` / `template_sheet.xlsx` の差し替え（`python tools/office_io.py init-templates`）、`--template` 指定、既存 Excel/Word の書式・数式を壊さない `patch` 更新を選べます。
3. **社内表記ルールの登録（[`tools/asdoq_dictionary.json`](../../tools/asdoq_dictionary.json)）**: Python を書き換えずに末尾 4 配列（`custom_ng_rules` / `custom_ok_terms` / `disabled_rule_ids` / `corporate_conformance_rules`）または `--custom-dict` で独自ルールを追加できます。

### 3.3 工夫③：文体から「AIっぽさ（AI-Slop）」と長大段落を除去する意味保持推敲

`JP-Humanizer`（大賀愛一郎氏の[『yomiyasu』](https://github.com/nanaism/yomiyasu)と逆瀬川氏の[Qiita 7万記事分析](https://nyosegawa.com/posts/qiita-writing-before-after-ai/)を参考に統合）と [`tools/style_check.py`](../../tools/style_check.py) を使います。推敲は以下の 3 段階で行います。

1. `snapshot` で元の意味（数値・ID・条件・否定極性・見出し・表構造）を記録する。
2. `lint`（長大段落・1 行詰め込み検出を含む）と局所推敲を行う。
3. `verify` で意味保持を機械検証する。

PO 指示による仕様更新・レビュー指摘修正・承認確定後は `snapshot` を再取得し、純粋な表現推敲時のみ既存スナップショットに対して `verify` を実行します。

### 3.4 工夫④：ASDoQ文書品質モデル（三層ロード）と段落分割・図表ルール

システム開発文書品質研究会（ASDoQ）の **6 大品質特性（`C1`〜`C6`）** を用い、読み込み量を三層で切り替えます。

- **執筆時**: [`asdoq_writing_rules.md`](asdoq_writing_rules.md)（1 段落 1 トピック・3〜4 文 / 目安 200 字空行分割・サブ箇条書き展開・助詞保持）。
- **通常レビュー時**: 軽量 [`asdoq_checklist.md`](asdoq_checklist.md) ＋ 文書種別ごとの重点 2〜4 特性。
- **厳密校正指示時のみ**: フル版 [`asdoq_model_markdown.md`](asdoq_model_markdown.md)。

`asdoq_lint.py` は頻出偽陽性 5 パターン（`①現在地` の丸数字ラベル・下一段動詞・熟語接尾「時」・かぎ括弧引用・表セル境界 `|`）を抑止します。Mermaid 図は **10 ノード以下（超過時は `[接続N]` 分割）**、**図は直下・表は直上キャプション** で統一し、`sequenceDiagram` のメッセージ／`Note` 行や `flowchart` 引用ラベル内の括弧を除外してノード数誤検知を抑止します。

### 3.5 工夫⑤：3層ハイブリッド検証（形態素解析 ＋ `gemini-decision-2` ＋ 3段階フォールバック）

レビュー開始時に必ず決定論的プログラム（`dada_verify.py` / `asdoq_lint.py` / `dada_check.py`）が前処理を行い、「本当に怪しい箇所だけ」を 3 段階で絞り込んでからメイン LLM へ渡します。

1. **Layer 0：決定論的プログラム解析 ＋ 形態素解析による「疑義スライス」抽出【LLMトークン 0】**
   - Python スクリプトが辞書 86 件で曖昧語・主語欠落検出と ID 照合・図表チェックを行います。さらに **`janome`（日本語形態素解析）を用いた複合名詞・専門用語の抽出** も実行します（未導入時は標準ライブラリの正規表現抽出へ自動切替）。
   - この処理により「明らかな正常箇所」を除外し、文書全体の **50% 以下の「疑義スライス（前後文脈つき抜粋）」と構造クロスリファレンス表** だけを切り出します。
2. **Layer 1：`gemini-decision-2`（既定 `--decision auto` / 互換 `--decision1 auto`）による文脈ベースの誤検知除去【出力トークン `$0`】**
   - **結論：`gemini-decision-2` を利用することで、文書レビューのレビュー性能（精度）と省トークン効率の両方が明確に向上します。**
   - Layer 0 が抽出した疑義スライスを Google の `gemini-decision-2`（`--decision-model gemini-decision-1` 互換指定可）へバッチ送信し、前後文脈から「ルールに引っかかっただけの妥当な表現（誤検知ノイズ）」を確率判定でふるい落とします。
3. **Layer 2：メイン LLM 専門レビュアー（C1〜C6）による反証駆動レビュー【最小トークン】**
   - Layer 1 を通過した「真の違反候補」と、文書種別ごとの重点 2〜4 特性だけを読み込んでレビューするため、メイン LLM の思考負担と消費トークンを抑えつつ高い指摘精度を実現します。

#### 3.5.1 なぜ前段で形態素解析（`janome`）を動かすのか？

いきなり LLM や `gemini-decision-2` に文書全文を投げてしまうと、専門用語や固有名詞の言い回し・表記ゆれを文脈ごとに一から判定しなければならず、入力トークンとノイズが膨らみます。そこで先に Layer 0 で形態素解析を実行し、**「意味の単位となる複合名詞や技術用語（表記が揺れている名詞句）」を機械的に切り出しておきます**。この前処理により、問題候補の抽出精度を高めつつ、`gemini-decision-2` やメイン LLM が判断する情報量を極小化しています。

#### 3.5.2 `gemini-decision-2` 動作モード比較表

**表5：`--decision` / `--decision1` 実行モードの比較**

| 比較観点 | `--decision off`（ローカル完結モード） | `--decision auto`（**既定**／APIキー有なら自動有効） | `--decision on`（明示有効・キー必須） |
| :--- | :--- | :--- | :--- |
| **レビュー性能への影響** | 文字列・パターン中心で選別するため、文脈上問題ない記述も「誤検知候補」として残りやすい | 前後文脈を読み、確率スコア（`0.00`〜`1.00`）で誤検知ノイズを高精度に除外するため、**真の指摘に集中できレビュー精度が向上** | `auto` と同じく文脈判定で誤検知を除外（キー未設定時は終了コード `2` で停止） |
| **メイン LLM トークン** | Layer 0 圧縮で 50% 以下へ削減 | 誤検知ノイズ除去との合算で、全読込比 **最大約 50%〜70% 削減**（期待値） | `auto` と同等 |
| **動作条件とフォールバック** | 常にローカル完結・外部通信なし（1 秒未満・完全無料） | `GEMINI_API_KEY` 設定時のみ外部連携。未設定・**課金切れ**・レート制限・通信失敗時は即座に第 2 段ローカルモードへ自動切替 | `GEMINI_API_KEY` 必須（未設定時は終了コード `2` で停止。キー設定済み時の課金切れ・失敗時は第 2 段ローカルへ自動切替） |
| **使用モデル** | API 不使用 | 既定 `gemini-decision-2`（`--decision-model gemini-decision-1` 互換指定可） | `auto` と同等 |
| **費用** | 完全無料 | **出力トークン課金 `$0`**（無料枠・従量枠の最新条件は公式ドキュメントを参照） | `auto` と同等 |

#### 3.5.3 Layer 1 の 3 段階フォールバックと複合 SHA-256 スライスキャッシュ

`tools/asdoq_lint.py` の Layer 1 判定は、可用性と見逃し防止を両立するため次の **3 段階フォールバック** で動作します。

- **第 1 段（API 正常判定）**: `GEMINI_API_KEY` 設定時に `gemini-decision-2`（または互換 `gemini-decision-1`）へ REST 通信し、確率判定（`noul` / `choice` / `score`）を行います。一時的な通信エラーは最大リトライ回数まで再試行し、課金切れ・クオータ超過・権限不可といった非リトライ応答（HTTP 400 系キーワード含む）は即時第 2 段へ切り替えます。
- **第 2 段（強化ローカルルール選別）**: API キー未設定・課金切れ・通信障害・`--decision off` 指定時は、警告を出力して作業を止めず、`janome`（または標準ライブラリ代替）と決定論的ルールによるローカル選別へ切り替えます。
- **第 3 段（fail-open 保持）**: API 応答から対象スライスの回答が欠落したケースや判定不能な疑義スライスは、誤って棄却せず `retained_fail_open` として保持し、後段のメイン LLM へ確実に引き継ぎます。

**複合 SHA-256 スライスキャッシュ設計**:
- 保存先は `docs/process/.verify_cache.json` の `slice_decision_cache` です（強制再検証時は `--no-cache`、後方互換 `--reuse-cache` 維持）。
- キャッシュキーは **4 要素の複合 SHA-256**（①スライス本文 `text`、②判定モデル名 `model`、③文書プロファイル名 `profile`、④ルール版数 `rule_version` = `v7.3.0-r1`）で算出します。
- **保存ポリシー**: 第 1 段の正常判定（`status == "ok"`）のみをキャッシュへ永続化します。第 2 段（ローカル代替）・第 3 段（fail-open 保持）の結果はキャッシュ汚染を防ぐため保存しません。
- **v7.3.6 プリフライト・フェーズ認識・403 短期 TTL キャッシュ**:
  - HTTP 403 等の通信不可状態は `.verify_cache.json` の `decision_fallback`（既定 TTL `3600` 秒・`api_key_hash` 先頭 16 文字）へ記録し、`--decision auto` 時は `--no-cache` でも再通信を抑止します（再試行は `--retry-decision` または `--decision on`）。
  - `dada_verify.py` は `--phase` を `check_trace` / `check_lint` / `check_report` へ渡し未到達フェーズ誤検知を抑止します。さらに `--refresh-snapshot`（仕様修正時の意味基準更新）・`--forbid-terms`（旧用語残存 `High`）・表キャプション不要空白 `Mid` 検出に対応します。
- 公式仕様: [Gemini Decisions API ガイド](https://aistudio.google.com/docs/decisions-api) / [API キー管理画面](https://aistudio.google.com/api-keys)

### 3.6 工夫⑥：ポータブルコア層とモデル配分・Antigravity アダプター層の分離

`.agents/skills/` はツール非依存に保ちます。全環境共通のモデル役割配分（サンドイッチ構造・2 回失敗自動昇格・ASDoQ 非並列原則）は [`model_allocation_guide.md`](model_allocation_guide.md)、Antigravity 固有の並列化や省クオータ `/swarm` 規約は [`antigravity_adapter.md`](antigravity_adapter.md) に分離しています。

Phase 4 の仕様確定済み定型実装・探索は、対応環境で軽量・高速層の `invoke_subagent` 委譲を既定推奨とします。**ASDoQ 6 特性レビューおよび独立 `UNIT` 3 個以下の小規模 Phase 4 は `/swarm` 対象外** として、単一の上位推論層（または軽量 `invoke_subagent`）で実施します。

ユーザーが明示的に `/swarm` を指示した大規模 Phase 4（独立 `UNIT` 4 個以上）のみ、次の 4 制約＋2 回失敗時昇格で省クオータ実行します。内訳は軽量ワーカー上限 2〜4 体、`dada_impact.py extract` スライス配布、ボード 1〜2 行要約です。

**Phase 4 独立レビュー 2 並列・証拠バンドル・2 周目再利用（v7.3.6）**:
- `check_report.md` 確定後（書込非競合・パターン A 限定・双方完了後一括修正・非対応時直列）、`code-reviewer`（`BUG101` 専用）と `test-reviewer`（`REV101_Test` 専用）を 2 並列で起動できます。
- `dada_verify.py --emit-evidence` / `--verify-evidence`（`docs/process/phase4_evidence.json`）でテスト結果・SHA-256 マニフェスト・`swp6_reconcile` の整合を確認し、重複フルテスト再実行を省いて抜取監査に集中します。
- 第 2 周再確認は新規起動せず既存サブエージェントを `send_message` で再利用し、差分・未クローズ ID・最新 `check_report.md` のみを検査します。

#### 環境別のサブエージェント起動時モデル切替可否・非対応時の弊害と安全な代替運用

他環境へ DADA プロセスを移植する際は、**「親セッションからサブエージェント起動時に別モデル（軽量・高速層）へ切り替えられるか」** に応じて運用を切り替える必要があります（詳細基準: [`model_allocation_guide.md`](model_allocation_guide.md)）。

**表6：環境別のサブエージェント起動時モデル切替可否**

| 環境 | サブエージェント起動時の動的モデル切替 | 非対応・固定設定時の挙動と弊害 | 推奨される安全な代替運用 |
| :--- | :---: | :--- | :--- |
| **Antigravity App** | **可**（`invoke_subagent` / `/swarm`） | —（Phase 4 定型 `UNIT` 実装・探索を軽量・高速層へ自動委譲し、2 回失敗時のみ上位へ昇格） | 大規模 Phase 4 のみ明示 `/swarm`（4 制約適用）、通常時は軽量 `invoke_subagent` を活用 |
| **Claude Code** | **可**（エージェント定義側で指定） | モデル指定を省略すると親の上位モデルを継承し消費増 | サブエージェント定義へ軽量モデル層を指定し、監査役のみ上位層を維持 |
| **Codex（OpenAI）** | **制約あり**（起動設定／推論強度切替中心） | 動的切替なしでサブエージェント並列を多用すると、**親と同じ上位モデルがワーカー数分複製され、固定文書重複読込と相まってトークン消費・クオータが急増** | Phase 4 の無制限並列・`/swarm` を控え、`context-reset` 方式 B（新規チャット切替）時に手動でモデル／推論強度を切り替え、`dada_impact.py extract` で最小読込 |
| **Grok Build（旧 Cursor）** | **制約あり**（チャット・設定単位が中心） | 同上（上位モデル複製実行によるクオータ急増リスク） | 同上（順次実行＋3〜5 ユニット段階実装＋方式 B 手動モデル切替） |
| **GitHub Copilot** | **制約あり**（セッション単位モデル選択中心） | 同上（上位モデル複製実行によるクオータ急増リスク） | 同上（順次実行＋方式 B 手動モデル切替＋`dada_impact.py extract` 最小読込） |

> [!WARNING]
> **モデル切替に非対応な環境で並列サブエージェントや `/swarm` をそのまま動かす弊害**: 軽量・高速層へ逃がせない状態で並列化すると、親と同じ高コストな上位モデルがワーカー数分そのまま複製実行されます。憲法・設計書の重複読込分だけ **合計トークン使用量と週間クオータ消費がむしろ爆増** します。非対応環境では並列展開を控え、フェーズ切替（`context-reset` 方式 B）ごとの手動モデル・推論強度切替と `dada_impact.py extract` による抜粋読込を徹底してください。

### 3.7 工夫⑦：マイナ改訂のコスト最適化・多層デグレード防止・省コスト運用

初版完成後に人が実動作を確認して行う変更の多くは、既存資産を再利用できる **マイナ改訂** です。

1. **改訂スケール 4 分岐・マイナ改訂宣言・Minor 限定統合ゲート（[`revision_guide.md`](revision_guide.md)）**:
   - Phase 0 で `Hotfix` / `Minor(設計無変更)` / `Minor(軽微設計差分)` / `Major` を判定し、`Minor` 時は変更セットと凍結範囲を明示します。
   - **`Minor` 限定の `Phase 1+2 統合ゲート（オプション）`** により、要求差分と総合テスト仕様差分を 1 回で承認できます（承認前の仮実装は厳禁。`revision_guide.md` は改訂時のみ読み込むため新規開発は軽量のままです）。
   - **小規模マイナ改訂向け「上流 2 エージェント統合モード（オプション / v7.3.6）」**: 4 つの安全弁（`Minor`・変更 `REQ` 6 件以下・破壊的 IF/新規技術なし・PO 明示選択限定／一貫作成役内部の Phase 1→2→3 順次検証／完全独立横断監査役によるテスト甘化監査／3 文書一括承認と承認前実装禁止）をすべて満たす場合のみ、上流 6 体 → 2 体へ集約できます。
   - **`TM101` 自動生成・差分変更パケット・安全アップグレード・導入先分離（v7.3.6）**: [`tools/dada_upgrade.py`](../../tools/dada_upgrade.py) で保護対象書込拒否・非破壊ドライラン既定の安全更新ができ、[`tools/dada_sync.py`](../../tools/dada_sync.py) で 6 列 `TM101`（`Phase 5連携`/`H-XX` 保護・実突合）を決定論生成できます。[`tools/dada_impact.py`](../../tools/dada_impact.py) の `extract --packet` は `--depth 1` 既定でハブユニット経由波及先を圧縮し、上限（既定 `40,960 B`）超過時は `truncated=True` ダイジェストへ切替えます。導入先案件では本体テストを原則コピーせず、案件テストは `tests/app/` へ分離します（[`upgrade_guide.md`](upgrade_guide.md)）。
   - Phase 5 で見つかった文書表現のみの軽微修正は、`BUG101` 記録を省いたドキュメント系 Hotfix として軽量反映できます。
2. **改訂に強い初回資産と省トークン・差分フォーカス処理**:
   - 初版から不変 ID 方針（廃止時は `[廃止 vX.Y]` で欠番再利用禁止）と回帰区分を持たせ、改訂時は変更範囲へ集中します。
   - [`tools/dada_verify.py`](../../tools/dada_verify.py) は SHA-256 キャッシュ既定 ON（強制再検証は `--no-cache`）と `--target auto|program|agent`（プログラム時の `agent_def_check` 自動スキップ）を備えています。さらに `--phase 4` の `report` 既定包含（除外 `--skip-report`）、カンマ区切り ID 正規化、影響 `UNIT`/`TC` の自動展開、`--changed-ids --focus-changed` に対応します。加えて [`tools/dada_impact.py`](../../tools/dada_impact.py) の `extract --ids` と [`tools/dada_check.py`](../../tools/dada_check.py) の `status --open-only` で読込バイト数を抑えます。
3. **コード・文書・テストの多層デグレード防止（[`tools/dada_impact.py`](../../tools/dada_impact.py)・[`tools/dada_regression.py`](../../tools/dada_regression.py)）**:
   - 影響の推移閉包と 3 色 DFS による有向閉路限定検知（DAG 合流での循環偽陽性解消）で、凍結範囲の無断変更・省略記法・欠番再利用を阻止します。Worktree 環境では `.regression_baseline.json` の `files` ハッシュ比較へ自動フォールバックします。
   - 全自動テスト 100% 回帰と厳格な `Carry-over` 条件も検査します（意図的デグレード 3 種比較で 3/3 阻止済み）。Phase 4 完了ゲートでの `dada_regression.py snapshot` 自動更新と `Minor(設計無変更)` 時の `SW205` 表同期も標準化しています。
   - DADA 本体の保守テストは `tests_template/` へ分離しており、案件用 `README.md` 差し替え後も案件テスト（`tests/`）は衝突なく完走します。
4. **計測 CLI と改訂効果の可視化（[`tools/dada_metrics.py`](../../tools/dada_metrics.py)・[`tools/dada_benchmark.py`](../../tools/dada_benchmark.py)）**:
   - フェーズ経過秒数・サブエージェント数・読込バイト数・ゲート待ち回数を `docs/process/phase_metrics.jsonl` へ記録し、改訂コスト削減率を実測比較できます。サンプル課題 `csv_stats` の実測では経過時間 **49.8% 削減**・オーバーヘッド **77.1% 削減** です（[`docs/process/revision_benchmark_report.md`](../process/revision_benchmark_report.md)）。
5. **配布パッケージ生成と既存案件アップグレードの標準化**:
   - [`tools/package_release.py`](../../tools/package_release.py) と [`docs/templates/dist/`](../templates/dist/README.md) により、DADA 開発資産や Worktree の `.git` ファイルを自動除外した配布 ZIP を生成できます（詳細: [`agent_distribution_guide.md`](agent_distribution_guide.md)）。
   - 既存案件リポジトリへ新しい版の DADA プロセスを取り込む手順と保護対象リストは [`upgrade_guide.md`](upgrade_guide.md) にまとめています。

---

<a id="作業ブランチ"></a>
## 4. 作業ブランチと Worktree の詳細運用

**開発を始める前に必ず作業ブランチを切り、完成・確認後にマージする運用を徹底してください。** 失敗してもブランチ作成前またはマージ前の版へ安全に戻せます。

### 4.1 方法 W1：Antigravity App のチャット上部プルダウン「Work in a New Worktree」を使う（最も手軽・推奨）

**結論：チャット上部のブランチ選択プルダウンから「Work in a New Worktree」を選んで会話を始める操作は、Git で新しい作業ブランチを切って切り替える操作と「等価」です。**

- **なぜ作業ブランチ作成と等価なのか（仕組み）**: 「Work in a New Worktree」を選ぶと、Antigravity が Git の `worktree` 機能で **新しい作業ブランチを自動作成** します。同時に、元のフォルダ（`main` 側）とは **分離された専用の作業フォルダ（Worktree）** をその会話へ割り当てます。つまり、手作業でブランチを切って切り替えるのと同じ安全性を、プルダウン選択だけで得られます。
- **何が嬉しいのか**:
  1. `main` ブランチを一切汚さずに新しいブランチ上で設計・実装・テストを進められます。
  2. 別チャットや既存の作業ディレクトリとファイルが衝突しないため、並行作業や試行錯誤が安全です。
  3. 開発完了後は通常のブランチと同じ手順で `main` へマージでき、失敗した場合は Worktree ごと破棄するだけで綺麗に元へ戻せます。
- **具体的な進め方**:
  1. **開発前**: チャット上部のブランチ選択プルダウンから **「Work in a New Worktree」** を選び、その状態で開発を依頼します。
  2. **成功後**: 動作確認と Phase 5 の人間評価が終わったら、`README.md` と `LICENSE` を整えたうえでチャットで次のように依頼します（GitHub 利用時は続けてプッシュします）。
     ```text
     この Worktree の作業ブランチを main（元のブランチ）へマージしてください。
     ```
  3. **失敗・やり直し時**: 元の `main` に影響を残さず破棄したいときは、チャットで次のように依頼します。
     ```text
     この開発は破棄して、元のブランチの状態に戻してください。
     ```

> [!WARNING]
> **Worktree 利用時の `.env.local` と未追跡ファイルに関する注意**: `.env.local`（`GEMINI_API_KEY` 記載）や `node_modules`・Python 仮想環境といった未追跡ファイルは `.gitignore` 対象です。新しい Worktree へは自動複製されません（作成直後は **存在しない** 仕様です）。
> 1. **API キー（おすすめ）**: OS の環境変数 `GEMINI_API_KEY` を設定しておくと、どの Worktree からもそのまま自動認識されます（個別に使う場合は新しい Worktree 直下へ `.env.local` をコピー）。
> 2. **未追跡の依存パッケージ**: Phase 3 の事前棚卸しで Worktree 直下の `node_modules` や仮想環境の有無を確認し、Phase 4 開始時に展開してください（例: `npm ci`）。なお、サンドボックス環境で `git diff` が制限される場合も `tools/dada_impact.py check` は `.regression_baseline.json` のファイルハッシュ比較へ自動フォールバックします。

### 4.2 方法 W2：既存のワークスペース上でチャット指示によりブランチを切る

「Work in a New Worktree」を使わず通常のワークスペースを開いている場合でも、Git コマンドを手打ちせず Antigravity App のチャットへ日本語で頼めます。

- **開発前**:
  ```text
  Git が未初期化なら初期化し、今回の開発用の作業ブランチを切って切り替えてください。
  ```
- **成功後**: `README.md`・`LICENSE` を整えた後、次を入力します（GitHub 利用時はプッシュ）。
  ```text
  作業ブランチの変更を確認し、問題なければ main ブランチへマージしてください。
  ```
- **マージ前のやり直し**:
  ```text
  この開発は失敗しました。作業ブランチを切る前の状態に戻してください。
  ```
- **マージ後の巻き戻し**:
  ```text
  マージ後に不具合が見つかりました。マージ前の版に戻してください。
  ```

> [!WARNING]
> 履歴を書き換える操作（`reset --hard` や force push）は危険を伴います。AI の提案範囲を確認してから実行してください。

---

## 5. トークン最適化とプロンプトキャッシュ設計

DADA プロセスは、コンテキスト肥大による精度低下とクオータ消費を抑えるため、次の設計原則を徹底しています。

- **憲法圧縮＋スキル軽量化＋オンデマンド分離**: `.agents/AGENTS.md` を常時注入目標 `10,500 bytes` 以下（実測 `10,221 bytes` / 上限 `12,288 bytes`）に保ち、詳細手順は必要時のみ読み込みます。v7.3.6 では機械検証と重複するチェックリスト記述を整理し、対象 9 スキル合計を **`58,432 B` → `30,880 B`（`−27,552 B` / −47.2%）** へ軽量化し、さらに追補でコアスキル 2 本（`dada-process/SKILL.md`・`context-reset/SKILL.md`）を **`18,356 B` → `10,957 B`（`−7,399 B` / −40.3%）** へ圧縮しました。
- **静的プレフィックス先頭固定（プロンプトキャッシュ最適化）**: 変化しないルール・承認済み仕様をプロンプト先頭へ固定配置し、差分ログや検証出力を末尾へ配置することで、各 LLM プロバイダのプロンプトキャッシュ命中率を高めます。
- **統合検証とキャッシュ・ID 抽出・差分実行**: `dada_verify.py` が複数ツールを 1 プロセスで実行します。SHA-256 キャッシュ既定 ON（強制時は `--no-cache`）と `--changed-ids --focus-changed` で再走査を抑え、さらに `dada_impact.py extract --ids` と `dada_check.py status --open-only` で読込バイト数を最小化します。
- **モデル性能に依存しない構造**: ID 照合・曖昧語走査・意味保持検査をスクリプトへ外出しし、スケルトン記入・`❌`/`✅` 例示・ループ上限（自己校正 2 周・同テスト失敗 5 回で停止）で低コストモデルでも品質の下限を保証します。
- **不変条件と手順の分離**: 原則・ゲート・ID 体系・機械検証（不変条件）は常に絶対とし、作業ステップ（手順）は性能の高いモデルや `Autonomous` 指示時に統合・最適化できる構造です。

---

## 6. 開発・運用を使いこなす 17 のコツ

1. **起動指示とテンプレート指定**: 要件が曖昧なときは「壁打ちから始める」、規格準拠なら「`IEEE29148_2018` に従って」と伝えます（見本集: [`docs/examples/prompts_usage.md`](../examples/prompts_usage.md)）。
2. **帳票による非同期コラボ**: 修正要望はチャットだけでなく `docs/artifacts/REV101_*.md` へ直接書いても伝わります。運用中のバグは `BUG101_バグ管理表.md` に書くと Phase 4 へ戻って修正します。
3. **トレーサビリティ・マトリクス（推奨）**: `python -B tools/dada_sync.py tm101 --root .`（差分検証は `--check`）で `REQ` ↔ `UNIT` ↔ `TC` の 6 列対応表を手動備考を保ったまま自動生成できます。
4. **手元での機械検証・証拠バンドル・改訂効果の計測**: `python tools/dada_verify.py --phase <1..4> --summary`（Phase 4 は既定で報告書も検証、証拠出力は `--emit-evidence`・整合検証は `--verify-evidence`）で品質を確認できます。改訂時は `dada_impact.py`（`extract --packet` 含む） / `dada_regression.py`（`--changed-ids auto` 含む）でデグレードを防ぎ、`dada_metrics.py report` や `dada_benchmark.py --compare-logs` で時間・コスト削減率を数値で確認できます（詳細: [`tools/README.md`](../../tools/README.md)）。
5. **長い Phase 4 の中断耐性と省クオータ段階実行**: 実装進捗は `docs/process/impl_progress.md` に記録されるため、会話が切れても「実装進捗台帳の続きから再開して」で続行できます。複数ユニットの段階実行や最小読込再開の運用手順は [`antigravity_adapter.md`](antigravity_adapter.md) 第 4 節を参照してください。
6. **厳密な ASDoQ 校正**: 通常は軽量チェックリストで短時間に走りますが、「**ASDoQ文書品質モデルに基づき厳密にレビューして**」と指定するとフル版で徹底監査します。
7. **マイナ改訂のスケール判定・統合オプション・デグレード防止**: `Hotfix` / `Minor(設計無変更)` / `Minor(軽微設計差分)` / `Major` の 4 分岐を自動判定します。`Minor` 時のみ **`Phase 1+2 統合ゲート`**、および 4 安全弁を満たす小規模改訂時のみ **「上流 2 エージェント統合モード（オプション）」** を選択できます。凍結範囲（変更セット外 ID・ファイル）と全自動テストは機械的に保護されます。
8. **Phase 5 評価ガイドの活用（任意）**: [`docs/process/phase5_evaluation_guide.md`](../process/phase5_evaluation_guide.md) に沿って動作確認できます。総合テストは Phase 4 完了済みのため、`SWP6` への追記は不要です。
9. **What を伝え How は任せる**: 目的・制約・期待入出力を伝えると、AI が設計書に合わせて最適な実装構造を選べます。
10. **スラッシュコマンド併用（承認ゲート型・自律型のどちらでも併用可／人間が入力して起動）**:
    - スラッシュコマンドは AI が自動起動するものではなく、**人間がチャット欄の先頭に入力して呼び出す指示ショートカット**です（承認ゲート型・自律型のどちらでも併用でき、フェーズ開始前や承認後の次フェーズ依頼時に使います）。
    - **`/grill-me`**（主に **承認ゲート型の Phase 1 開始前〜壁打ち時** に有効：仕様の抜け漏れや前提条件を質問形式で先に詰めたいとき）
      ```text
      /grill-me この機能要望について要件の曖昧さを質問形式で詰めて、SW105 の材料を整理してください
      ```
    - **`/goal`**（**自律型の完走**、または **承認ゲート型で長い Phase 4 を最後までやり切りたいとき** に有効：目標達成まで検証・修正をやり抜かせたいとき）
      ```text
      /goal 承認済みの SW205 と SWP6 に基づき Phase 4 の実装と全テスト合格まで完走してください
      ```
    - **`/swarm`**（**大規模 Phase 4 で並列化を明示指示したいときのみ**：独立 `UNIT` が 4 個以上あるときの並列実装用。起動条件と他環境での代替は 17 番を参照）
      ```text
      /swarm 承認済みの SW205 と SWP6 に基づき、独立している UNIT-001〜UNIT-006 を省クオータ制約に沿って並列実装してください
      ```
11. **実行プロファイル切替**: 高性能モデルで手順が細かく感じるときは「Autonomous プロファイルで進めて」と指示すると、不変条件を保ったまま手順を統合できます。
12. **他ツールへの移植**: Codex / Claude Code / Grok Build（旧 Cursor） / GitHub Copilot でもそのまま使えます（手順: [`multi_tool_setup_guide.md`](multi_tool_setup_guide.md)）。
13. **自社文書フォーマットの利用**: [`docs/templates/`](../templates/README.md) へ自社テンプレートを置き、チャットでパスを指定します（`SW105`/`REQ` の ID 規則は保持）。
14. **開発前後の作業ブランチ徹底**: 開発前にブランチを切り、問題なければマージ、失敗なら巻き戻します（手順: 第 4 章 [`#作業ブランチ`](#作業ブランチ)）。
15. **自律型時の確認ダイアログ解除**: Antigravity App チャット欄右下の権限プリセット（`Request Review` / `Default` / `Auto` / `Turbo`）の選び方は `README.md` 第 3 章を参照してください。
16. **モデルの思考レベル（Thinking Level）の使い分け（原則手動切替・特定モデル世代に非依存）**:
    - 思考深度（`low` / `medium` / `high` / `xhigh`）は **原則として人間が UI やコマンド設定から手動で切り替えます**（承認ゲート型ならフェーズ移行時や新規チャット開始時が目安です）。定型チェックや定型実装は `low`〜`medium`、要件整理・設計・反証駆動レビュー（Layer 2）は `high`〜`xhigh` が目安です。
    - **他社の開発環境での扱い**: Codex は起動設定の推論強度（`reasoning_effort`）、Claude Code は拡張思考設定やモデル切替で対応できます。Grok Build や GitHub Copilot では「推論重視モデル」と「高速モデル」の切替で同じ運用ができます（細かな調整機能がない環境でも既定設定で動作します）。
17. **Antigravity `/swarm` の明示利用・対象外ルールと週間クオータ管理（自動適用される範囲と手動指示が必要な範囲）**:
    - **`/swarm` 自体の起動は自動ではありません**（未指示の自動起動は禁止されており、**人間がチャットで `/swarm` を明示指示したときのみ**実行します）。通常 Phase 4 の軽量 `invoke_subagent` 委譲や、`/swarm` 指示時の対象外チェック・4 制約・2 回失敗昇格は AI がルールに基づき自動適用します（[`model_allocation_guide.md`](model_allocation_guide.md) 準拠）。
    - **ASDoQ 6 特性レビューおよび独立 `UNIT` 3 個以下の小規模 Phase 4 は `/swarm` 対象外**です（対象外規模で指示された場合は固定費増を事前警告し、単一または軽量 `invoke_subagent` を提案します）。独立 `UNIT` 4 個以上の大規模 Phase 4 で明示指示された場合のみ、軽量ワーカー（上限 2〜4 体）・`dada_impact.py extract` スライス配布・ボード 1〜2 行要約の 4 制約＋2 回失敗時の上位層昇格で実行します。
    - **他社の開発環境での扱い**: `/swarm` は Antigravity 固有機能のため、Codex・Claude Code・Grok Build・GitHub Copilot ではそのまま使えません。Claude Code はエージェント定義での軽量サブエージェント指定で代替します。Codex・Grok Build・Copilot は順次実行＋`context-reset` 方式 B（新規チャット時の手動切替）で安全に代替します（詳細: 本ガイド 3.6 節・[`multi_tool_setup_guide.md`](multi_tool_setup_guide.md)）。
