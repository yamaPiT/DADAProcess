<!-- UNIT-014 (既存: UNIT-006) / REQ-001, REQ-002, REQ-006, REQ-008, REQ-009 | v7.3.2: UNIT-009 (REQ-008) | v7.3.5: UNIT-009 (REQ-008) | v7.3.6: UNIT-016 (REQ-015), UNIT-022 (REQ-021) -->
# DADA Process：開発文書を中心に置いたAI駆動開発プロセステンプレート

![GitHub release (latest by date)](https://img.shields.io/github/v/release/yamaPiT/DADAProcess?label=最新バージョン)
![GitHub last commit](https://img.shields.io/github/last-commit/yamaPiT/DADAProcess?label=最終更新)

**「AI に実装は任せても、何を作るかと最終的な良し悪しは人間が握る」**

本リポジトリは **Google Antigravity App** を主対象に、**DADA（Document-and-Agent-Driven Agile）プロセス** を提供する開発テンプレートです。Codex / Claude Code / Grok Build（旧 Cursor） / GitHub Copilot でも利用できます。

---

## 目次

1. [はじめに（全体像・標準エージェントとの関係）](#1-はじめに)
2. [使い方（Step 1〜5）](#2-使い方step-15)
3. [初期設定（AI開発ツール共通・LLM推奨モデル設定）](#3-初期設定)
4. [4つの使い方（フロー図・自律ゲート）](#4-4つの使い方)
5. [品質と効率を高める7つの工夫](#5-品質と効率を高める7つの工夫)
6. [単体スキル利用（Office・日本語推敲・ASDoQレビュー）](#6-単体スキル利用)
7. [Antigravity以外のAI開発ツールでDADAプロセスを使う](#7-antigravity以外のai開発ツールでdadaプロセスを使う)
8. [開発成果の配布](#8-開発成果の配布)
9. [リポジトリ構成・詳細ガイド一覧](#9-リポジトリ構成詳細ガイド一覧)
10. [ライセンス・著作権表示](#10-ライセンス著作権表示)

---

## 1. はじめに

チャット任せの AI 開発では、対話が長くなるほど「仕様忘れ・手戻り・修正時のデグレード」が起きやすくなります。DADA プロセスは、**要求仕様書（`SW105`）・総合テスト仕様書・報告書（`SWP6`）・アーキテクチャ設計書（`SW205`）** を正本（SSOT）に据えます。文書中心の進め方で、V字プロセスの見通しやすさとアジャイルの反復性を両立できます。

### 1.1 Phase 0〜5 の全体像

| Phase | 名称 | 主な作業内容 | 主な成果物 |
| :---: | :--- | :--- | :--- |
| **Phase 0** | 初期判定 | 作るもの（プログラム／エージェント定義）、進め方（承認ゲート型／自律型）、変更規模を宣言する | 判定宣言 |
| **Phase 1** | 要求定義 | 壁打ちを通じて要件を固め、要求仕様書を作成・自己レビューする | `SW105` / `REV101_Requirements` |
| **Phase 2** | 総合テスト仕様 | 設計より先に合格基準となる総合テスト計画を作る | `SWP6`（1〜4章） / `REV101_Test` |
| **Phase 3** | アーキテクチャ設計 | 要求とテスト計画を満たす構成・モジュール・インターフェースを設計する | `SW205` / `REV101_Design` |
| **Phase 4** | 実装・総合テスト報告 | 実装・単体テスト・総合テスト（エージェント定義時は複数回評価）を完遂し、報告書を確定する | コード一式 / `SWP6`（5〜6章） / `BUG101` |
| **Phase 5** | 人間評価 | 人間が完成品と報告書を確認し、実動作の良否判断・仕上げ・次期改訂を決める | 承認 / 次ループ |

### 1.2 DADAプロセスを使う 4 つのメリット

- **実装前の手戻り防止**: 設計より先に総合テスト仕様を書き、**テストで確認できない曖昧な要求を、設計や実装に入る前の Phase 1 で洗い出して解消できます**。
- **精度とコストの両立**: 工程ごとのコンテキストリセット、決定論的スクリプト検証、役割に応じたモデル層配分で、見落としとクオータ消費（契約プランごとの AI 利用枠・回数上限の消費）を抑えます。
- **改訂するほど効果が出る資産再利用**: 凍結範囲を機械保護しつつ既存資産を再利用でき、継続改善を安全に回せます。
- **共有・納品しやすい文書品質**: ASDoQ 品質モデル・`JP-Humanizer`・Office/PDF 変換を標準搭載し、自社標準へ調整できます。

### 1.3 Antigravity 標準エージェントと DADA エージェントの関係

DADA は Antigravity App 内蔵の標準エージェントを置き換える別製品ではありません。**標準エージェントを「実行エンジン」とし、その上に DADA の憲法とスキル群を「工程・規律・品質ゲート」として載せて動かします**。

| 実体 | 主な役割 |
| :--- | :--- |
| **Antigravity のコーディングエージェント達** | 人間との対話、コーディング、デバッグ、テスト実行、ファイル操作、コマンド実行、サブエージェント起動、Worktree 管理 |
| **DADA のエージェント定義** | 開発プロセスの管理、各アクティビティの実行、開発文書の執筆役とレビュー役の分離、品質モデルや各種規約への準拠（ASDoQ 文書品質モデル、エージェント設計ノウハウ、コーディング規約など）、自作ツールによる AI 使用量削減 |

協調動作の詳しい仕組み・向き不向き・7 つの仕組みは [`docs/guidelines/dada_architecture_overview.md`](docs/guidelines/dada_architecture_overview.md) を参照してください。

---

## 2. 使い方（Step 1〜5）

準備は **GitHub（推奨）** と **ZIP 解凍** の 2 通りで、その後の **Step 2〜5** は共通です。

### Step 1：PC にリポジトリ（開発用のフォルダ）を用意する

- **GitHub で始める（推奨）**: [テンプレートページ](https://github.com/yamaPiT/DADAProcess) の **`Use this template`** → **`Create a new repository`** で自分のリポジトリを作成し、緑色 **`Code`** ボタンの URL をクローンします。
  ```bash
  git clone <コピーしたURL>
  ```
- **ZIP で始める**: **`Code`** → **`Download ZIP`** で解凍し、フォルダ名をプロジェクト名へ変更してから Git を初期化します（Git 必須：[公式サイト](https://git-scm.com/downloads)）。
  ```bash
  git init
  git add .
  git commit -m "Initial commit from DADA Template"
  ```

### Step 2〜5：開発の開始と仕上げ

| Step | 内容 | ポイント |
| :---: | :--- | :--- |
| **Step 2** | **Antigravity で開く** | [Antigravity App](https://antigravity.google/download) の「New Project」→「Add Folder」で対象フォルダを開き、`Local Mode` を選択します。 |
| **Step 3** | **作業ブランチを切る** | Antigravity App のチャット上部プルダウンで **「Work in a New Worktree」** を選ぶと、`main` を汚さず安全に作業できます。詳細・`.env.local` や未追跡ファイルの注意点は [`dada_architecture_overview.md#作業ブランチ`](docs/guidelines/dada_architecture_overview.md#作業ブランチ) を参照してください。 |
| **Step 4** | **DADA を起動する** | 下の起動用チャット文を送信します。AI が Phase 0 判定（対象・モード・スケール）を宣言して開始します（例集: [`docs/examples/prompts_usage.md`](docs/examples/prompts_usage.md)）。 |
| **Step 5** | **開発完了後の仕上げ** | 開発者向け（ルート直下 `README.md` / `LICENSE`）と配布向け（`docs/dist/README_DIST.md` / `LICENSE_DIST.txt`）の 2 系統を整えます。成果物の取り出しと公開手順は [`docs/guidelines/agent_distribution_guide.md`](docs/guidelines/agent_distribution_guide.md) を参照してください。差分に `.env.local` や秘密鍵がないことを確認し、`main` へマージ・プッシュします。 |

Step 4（起動）・Step 3 のマージ・Step 5 のプッシュは、チャットでそのまま依頼できます。

```text
# Step 4: 概要が決まっている場合
DADAプロセスで開発を開始してください。[作りたい概要]

# Step 4: 仕様相談（壁打ち）から始めたい場合
DADAプロセスで開発を開始してください。最初に、要求の壁打ちをするので手伝ってください。

# Step 3〜5: 作業ブランチを main へマージして GitHub へ反映するとき
作業ブランチの変更内容を確認し、問題なければ main ブランチへマージしてください。
続けて main ブランチを GitHub（origin）へプッシュしてください。
```

> [!TIP]
> Step 5 で 2 系統の `README` / `LICENSE` を AI に初稿作成させる際は、いきなりコミットさせず「人間が確認すべき箇所を報告して」と添えると品質が安定します。

### 補足：DADA プロセス自身のバージョンアップ（必要時のみ・全AI開発ツール共通の案内）

GitHub 上の DADA プロセスに新版が公開されたときに、すでに進行中・完了済みの自分のプロジェクトへ新版を取り込む**別手順**です（新規開発の Step 1〜5 とは独立しています）。お使いの AI 開発ツールによって手順が異なるため、以下に該当する方を選んで進めてください。

- **Antigravity をお使いの場合**: [`docs/guidelines/upgrade_guide.md`](docs/guidelines/upgrade_guide.md) 第 1 章のチャット指示例を使って取り込んでください（`tools/dada_upgrade.py` が案件資産を保護しつつ DADA 本体と `.gitignore` を安全に更新します）。
- **Antigravity 以外の AI 開発ツール（Codex / Claude Code / Grok Build / GitHub Copilot）をお使いの場合**: DADA 本体の更新に加えて、リポジトリ直下の入口ファイル（`AGENTS.md` / `CLAUDE.md` 等）の点検・追従が必要です。本体更新から追従・検証までをまとめた **[7.2 DADAプロセスがGitHubでバージョンアップした場合の、他のAI開発ツールでの追従](#72-dadaプロセスがgithubでバージョンアップした場合の他のai開発ツールでの追従)** のチャット例文を使ってください。

---

## 3. 初期設定

DADA プロセスを最初に使うときに、「2. 使い方」の Step 1 で PC にリポジトリを用意した後に行う初期設定です。一度設定すれば、今後の別リポジトリでの開発でもそのまま有効です（`.env.local` へ置く場合と一部ツール単位の設定を除きます）。

| 設定項目 | AI開発ツール | 必須 / 推奨 | 目的と最小設定手順（できるようになること・メリット） |
| :--- | :---: | :---: | :--- |
| **Git** | Antigravity・Codex・Claude Code・Grok Build・Copilot すべてで共通 | **必須** | 変更履歴を安全に残し、失敗しても即座に元へ戻せます。[Git公式サイト](https://git-scm.com/downloads) から導入し、`git --version` を確認します（導入後は App 再起動）。 |
| **自動実行ポリシー** | Antigravity・Codex・Grok Build のようにツールごとに異なる | **自律型で必須** | 自律型で確認ダイアログ待ちが起きなくなり完走できます。Antigravity App はチャット欄右下で承認ゲート型 **`Default`**／自律型 **`Auto`** 推奨です。 |
| **Python 3.8+** | Antigravity・Codex・Claude Code・Grok Build・Copilot すべてで共通 | **推奨** | LLM トークン消費ゼロの機械検証・評価・配布自動化ツールが動きます（標準ライブラリのみ。Windows は `Add python.exe to PATH` を必ず有効化）。 |
| **Global Rules** | Antigravity・Codex・Grok Build のようにツールごとに異なる | **推奨** | 呼称・日本語原則・安全基準を全案件で統一できます。Antigravity は `~/.gemini/GEMINI.md` へ配置します。 |
| **`context7` (MCP)** | Antigravity・Codex・Grok Build のようにツールごとに異なる | **推奨** | 外部ライブラリの最新公式仕様を正確に引けます。[context7.com](https://context7.com/) でキーを取得し、各ツールの MCP 設定へ登録します。 |
| **Gemini Decision 2** | Antigravity・Codex・Claude Code・Grok Build・Copilot すべてで共通 | **推奨（未設定可）** | 誤検知ノイズを除去してレビュー精度を高め、メイン LLM の消費枠を節約できます。既定 **`--decision auto`**（互換 **`--decision1 auto`**）。`GEMINI_API_KEY` 未設定や障害時はローカル判定で継続します。 |

Codex / Claude Code / Grok Build / GitHub Copilot を使う方は、[7. Antigravity以外のAI開発ツールでDADAプロセスを使う](#7-antigravity以外のai開発ツールでdadaプロセスを使う) を参照してください。

### 3.1 開発環境のインストール（全AI開発ツール共通）

ターミナルで次のコマンドを 1 つずつ実行し、Git と Python のバージョン番号が表示されるか確認します。

```bash
# Gitのバージョン確認
git --version

# Pythonのバージョン確認
python --version
```

バージョン番号が表示されない場合は未インストールです。以下の手順で導入してから、ターミナルと AI開発ツールを開き直して再確認してください。

- **Git**: [Git公式サイト](https://git-scm.com/downloads) からインストーラーを入手して導入します。
- **Python（3.8 以降・推奨 3.11 以降）**: [Python公式サイト](https://www.python.org/downloads/) から導入します。Windows では Microsoft Store 版を避け、インストーラー最初の画面下部にある **`Add python.exe to PATH`** に必ずチェックを入れてください。

拡張機能を使う案件では、必要に応じて追加パッケージも導入します。

```bash
# 任意（日本語の複合名詞抽出精度を向上）
pip install janome

# 任意（Office / PDF 入出力を使う場合のみ）
pip install python-docx openpyxl python-pptx pypdf pdfplumber reportlab pillow lxml
```

### 3.2 `GEMINI_API_KEY` の効果（全AI開発ツール共通）

**`GEMINI_API_KEY` の入手・課金体系・他のAI開発ツール併用メリット**:
- **発行先と課金の正確な仕組み**: API キーは [Google AI Studio](https://aistudio.google.com/api-keys) で発行します。Gemini API の課金（無料枠／従量課金・プリペイド有料枠）は、個人向け月額サブスク（**Google AI Pro** や Ultra）とは**別系統**です。ただし、Google AI Pro / Ultra 契約者は AI Studio 経由で API 用クレジット特典を充当できる場合があります。安定運用・業務利用では、入力データが学習利用されない有料枠（Billing 有効化）を推奨します。
- **他のAI開発ツールのサブスク消費を抑えて総合コストを削減**: `GEMINI_API_KEY` は Antigravity に依存しません。**Codex・Claude Code・Grok Build・GitHub Copilot** でも同じ Python ツールが共通で参照します。出力トークン課金 `$0` の `gemini-decision-2` が誤検知ノイズを前段で取り除きます。その後でメイン LLM（ChatGPT・Claude・Grok）へ渡すため、各 AI開発ツールのサブスク枠・クオータ消費を抑えて総合コスト削減と高速化につながります（未設定でも動作するため導入は任意です）。

`GEMINI_API_KEY` は Worktree でもそのまま有効になる **OS 環境変数（推奨）** か、プロジェクト直下の **`.env.local`**（[`.env.example`](.env.example) 参照・Git 除外済）へ設定します。

```env
GEMINI_API_KEY="ここに取得したAPIキーを貼り付け"
```

- **外部通信なしを強制したい場合**: チャットや CLI で `--decision off`（互換 `--decision1 off`）を指定します。
- **3 段階フォールバックと複合 SHA-256 キャッシュ仕様**: [`docs/guidelines/dada_architecture_overview.md`](docs/guidelines/dada_architecture_overview.md) を参照してください。

### 3.3 Global Rules と `context7` の設定例（Antigravity 例）

`~/.gemini/GEMINI.md` にユーザー共通の基本法を置くと、どのプロジェクトでも呼称・日本語原則・安全基準が揃います（DADA 固有ルールはプロジェクト側の `.agents/AGENTS.md` に分離済。他のAI開発ツールの配置先は [7. Antigravity以外のAI開発ツールでDADAプロセスを使う](#7-antigravity以外のai開発ツールでdadaプロセスを使う) を参照）。

```markdown
# Antigravity Global Rules (基本法)
- **呼称**: ユーザーは「[あなたの名前]」、AI は「[AIの名前]」と呼び合います。
- **言語**: 対話・思考・出力はすべて日本語で行います。
- **安全**: 削除・重要上書きなど破壊的操作の前に必ず承認を得ます。
- **優先順位**: ワークスペースに `.agents/AGENTS.md` があれば特別法として優先します。
```

`context7` を使う場合は、`~/.gemini/config/mcp_config.json` へ以下を追記します（他のAI開発ツールの書式は [`multi_tool_setup_guide.md`](docs/guidelines/multi_tool_setup_guide.md) を参照）。

```json
{
  "mcpServers": {
    "context7": {
      "command": "npx",
      "args": ["-y", "@upstash/context7-mcp", "--api-key", "YOUR_API_KEY"]
    }
  }
}
```

### 3.4 LLM推奨モデル設定と DADA のモデル自動切替

- **Antigravity App の推奨設定**: 言語モデルを自動的に切り替える **Orchestrator** 設定が最適です。計画・設計・レビューの **Planner（上位推論層・思考水準 `High` 推奨）** と、実装・テスト実行の **Executor（高速・高効率層・思考水準 `High` 推奨）** を組み合わせます。品質と速度・省クオータを両立できます（無料の最軽量モデルは複雑な実装で品質が落ちやすいため非推奨）。
- **DADA 内部の自動切替と `/swarm`**: DADA のスキルはモデル名を固定せず、「上位推論層／軽量・高速層」の抽象区分でモデルを使い分けます。さらに、軽量モデルの使用時に 2 回連続で失敗すると、上位モデルへ自動昇格します。大規模 Phase 4 で明示指示した `/swarm` も、軽量モデルを使うエージェントの上限を 2〜4 体に設定して動作させます（エージェントを増やしすぎるとトークンの消費が速くなります）。特定の言語モデルを指定して使用したい場合は、個人の `~/.gemini/GEMINI.md` へ希望モデルを 1 行添えてください。
- **他のAI開発ツール移植時**: Claude Code はサブエージェント単位でモデル分離できます。動的切替に制約がある Codex・Grok Build・GitHub Copilot では、無断並列を抑止します。代わりにフェーズ切替（新規チャット）時に人間がモデルや推論強度を手動切替します（詳細: [`model_allocation_guide.md`](docs/guidelines/model_allocation_guide.md) / [`antigravity_adapter.md`](docs/guidelines/antigravity_adapter.md)）。

---

## 4. 4つの使い方

DADA プロセスは、**「作るもの（2 種類）」×「作り方（2 種類）」** の組み合わせで **4 通り** の動作をします。

- **作るもの（2 種類）**:
  - **従来型のプログラム（P）**: Python・TypeScript・C・Java をはじめとするプログラミング言語で書きます。決まった手順どおりに正確に動作します。
  - **エージェント定義（A）**: 自然言語で書くスキル・知識・判断手順（＋補助ツール）です。AI が動かすため、文脈判断や例外処理を伴う複雑な業務に対応できます。
- **作り方（2 種類）**:
  - **承認ゲート型（既定）**: 人間が要求を出すと、AI が要求定義・テスト設計・設計・実装・デバッグ・テストを進めます。工程の要所要所で人間が確認・承認します。**人間が開発チームを率い、AI が手足になって働くイメージ**です。
  - **自律型**: 人間が要求を出すと、AI が最終成果物に加えて要求仕様書・設計書・テスト仕様書・報告書まで一気に作り切ります。**協力会社に発注し、完成品と文書一式をまとめて検収するイメージ**です。

| | **承認ゲート型（既定）**：区切りごとに人が確認 | **自律型**：Phase 4 まで一気に完走し人の確認は Phase 5 だけ |
| :--- | :--- | :--- |
| **従来型プログラム（P）** | **P開発承認ゲート型**：品質と安全性を握る本格開発 | **P開発自律型**：明確な要求を一気に形にする開発 |
| **エージェント定義（A）** | **A開発承認ゲート型**：スキルと道具を確認しながら作る | **A開発自律型**：手順書・道具・評価一式を一気に作る |

### 4.1 作るものと作り方に迷ったとき

作るもの（プログラム？エージェント定義？）や作り方（承認ゲート型？自律型？）に迷ったときは、以下をお読みください。

また、そもそも DADA プロセスが適さない開発もあります。その場合は、Web の AI チャットで相談したり自分でコーディングしたりして、臨機応変に開発することをお勧めします。

- **作るものを迷ったとき**:
  - **従来型のプログラム**: 決まり切った手順どおりに動かしたい処理。
  - **エージェント定義**: 規則や例外処理が多く、これまでコンピュータ化が難しいと見なされてきた処理。
- **作り方を迷ったとき**:
  - **承認ゲート型**: ①要求が固まっておらず壁打ちから始めたい、②要求が複雑、③開発プロセスを自分でグリップして品質や安全性を重視したい。
  - **自律型**: ①要求が単純・明確で AI へぶれない指示を出せる、②自律型でも AI が要求仕様書・設計書・テスト仕様書・報告書を作るので、開発後に文書を読んで確認すればよい場合。
- **DADA プロセスが適さないとき**:
  - 素早く成果を得たく、品質や安全性への関心が低いとき。
  - AI 使用量の削減が絶対条件の場合。
  - すでに出来上がったプログラムのソースコードだけをごく一部手早く改訂したいとき（要求や設計への影響がなく、デグレードが起きないことが分かっている場合）。

### 4.2 全体フロー図（承認ゲート型）

各フェーズで作成担当の AI エージェントが開発文書や成果物を作成し、**機械検証ツールとレビュー担当の AI エージェント** による独立検証を通してから人間の承認へ進みます。

```mermaid
flowchart TD
    P0("Phase 0: 初期判定<br/>AIが対象・作り方・規模を宣言") --> P1("Phase 1: 要求定義<br/>作成AI → 機械検証＋レビューAI")
    P1 -->|人間の承認・リセット| P2("Phase 2: 総合テスト仕様<br/>作成AI → 機械検証＋レビューAI")
    P2 -->|人間の承認・リセット| P3("Phase 3: アーキテクチャ設計<br/>作成AI → 機械検証＋レビューAI")
    P3 -->|人間の承認・リセット| P4("Phase 4: 実装・総合テスト報告<br/>作成AI → 機械検証＋レビューAI")
    P4 -->|人間の承認・リセット| P5("Phase 5: 人間評価<br/>人間が実動作と開発文書を確認・検収")
    P1 -.-> D1["📘 要求仕様書 (SW105)<br/>📋 レビュー記録表 (REV101)"]
    P2 -.-> D2["📘 総合テスト仕様書 (SWP6 計画)<br/>📋 レビュー記録表 (REV101)"]
    P3 -.-> D3["📘 アーキテクチャ設計書 (SW205)<br/>📋 レビュー記録表 (REV101)"]
    P4 -.-> D4["📦 成果物 ＋ 📘 総合テスト報告書 (SWP6 結果)<br/>📋 バグ管理表 (BUG101) / レビュー記録表"]
    P5 -.->|改訂ループ| P1

    classDef phase fill:#EBF3FA,stroke:#1B365D,stroke-width:2px,color:#1B365D
    classDef doc fill:#FEF3C7,stroke:#B45309,stroke-width:2.5px,color:#78350F
    class P0,P1,P2,P3,P4,P5 phase
    class D1,D2,D3,D4 doc
```

**図1：DADAプロセス（承認ゲート型）の全体フロー**

**自律型との違い**: 自律型でも作る文書・機械検証・独立レビュー・最終の **Phase 5（人間評価）** はすべて同じです。異なるのは、**各フェーズ末の「人間承認」を次の自律ゲート 6 条件による自動判定へ置き換え、Phase 4 完了まで一気に完走する点**だけです。

### 4.3 自律ゲートの要点（放任ではありません）

自律型でも AI は各 Phase 末で次の 6 条件をすべて満たしたときのみ進み、根拠を `docs/process/autoloop_log.md` へ記録します。**条件が満たされなかった場合、AI は自律実行を中断して人間へエスカレーション（確認依頼）します。**

- ①自律型の明示、②統合検証 `dada_verify.py` 終了コード `0`、③自己校正 2 周以内・残 High 0
- ④完了条件充足、⑤（エージェント定義時）`eval_report.md` 閾値達成、⑥必須停止条件 9 項目に非該当

**Phase 5 の人間評価は常に必須**です。

> [!WARNING]
> 人命・金銭・法令に関わる開発や、PC 操作の自動実行に不安がある場合は自律型を使わず、**承認ゲート型** と `Default` / `Request Review` を使ってください。

### 4.4 反復ループとテストの考え方

- **テストは 2 層のみ**: 単体テストと総合テストのみを置き、実施と報告書記入は Phase 4 で AI が完了します。
- **エージェント定義の品質保証**: 自然言語指示は出力がわずかに揺れるため、1 回の成功ではなく複数回試行した合格率（`docs/process/eval_report.md`）で合否を判定します。
- **開発後の改訂**: Phase 5 の確認で見つかった不具合は `Hotfix`、小変更は `Minor`、全面変更は `Major` として次のループへ安全に回せます（詳細: [`docs/guidelines/revision_guide.md`](docs/guidelines/revision_guide.md)）。

---

## 5. 品質と効率を高める7つの工夫

各工夫の狙いと効果の要約です。技術詳細・コマンド引数は [`docs/guidelines/dada_architecture_overview.md`](docs/guidelines/dada_architecture_overview.md) および [`tools/README.md`](tools/README.md) を参照してください。

1. **Markdown 正本＋指示 1 つで Office / PDF 変換**: 開発中は軽量で差分管理しやすい `.md` で進め、納品や承認時だけ Word / Excel / PowerPoint / PDF へ変換・差分反映します（Mermaid 図の編集可能図形化や、PDF コード枠のコピー選択性改善にも対応）。
2. **文書目次・Office 書式・社内用語の会社標準化**: 企業テンプレートや自社辞書を差し込むだけで、Python 本体を編集せずに社内標準へ合わせられます。
3. **意味・数値を保った日本語推敲（`JP-Humanizer`）**: 推敲前後のスナップショット比較により、数値・ID・条件・否定極性を変えずに不自然な AI 文体・長大段落・多義的接続表現を整えます。
4. **人間の理解モデルと ASDoQ 6 大品質特性の三層ロード**: 認知心理学・国語学・マニュアル理論（ISO/IEC/IEEE 26514 / DITA・IEC/IEEE 82079-1 一般原則）を組み込んだ執筆・反証レビューと図表規則を三層で使い分け、分かりやすさとトークン消費を両立します。
5. **3 層ハイブリッド検証と差分キャッシュ・フェーズ認識**: 決定論的解析・文書単位部分キャッシュ・変更範囲フォーカスで疑義箇所だけを絞り込み、`gemini-decision-2`（既定 `auto`）で誤検知を除いたうえで、メイン LLM が真の違反候補に集中します。`--phase` による未到達フェーズ誤検知抑止、403 短期 TTL キャッシュ（`--no-cache` 透過）、`--refresh-snapshot`、`--forbid-terms` にも対応します。
6. **モデル役割配分と並列レビュー・軽量化・Antigravity アダプター分離**: ツール非依存のコア資産を守りつつ、定型実装は軽量層・設計監査は上位層へ配分し、精度差が出る処理は決定論ツールへ責務分離します。Phase 4 独立レビュー 2 名並列・証拠バンドル（`--emit-evidence` / `--verify-evidence`）・2 周目 `send_message` 再利用・軽量なスキル設計も標準化しています（[`model_allocation_guide.md`](docs/guidelines/model_allocation_guide.md) / [`antigravity_adapter.md`](docs/guidelines/antigravity_adapter.md)）。
7. **マイナ改訂の最適化・多層デグレード防止・安全アップグレード**: 変更規模を 4 分岐で判定し、凍結範囲・欠番再利用・テスト減退・意図しない削除ファイル混入を機械的に阻止します（サンプル実測で経過時間 49.8% 削減）。`dada_upgrade.py` による非破壊アップグレード（保護対象書込拒否・ドライラン既定）、`dada_sync.py` による `TM101` 自動生成と `Phase 5連携`/`H-XX` 保護、`change_packet.md` のハブユニット圧縮（`--depth 1`）、上流 2 エージェント統合モード、導入先 `tests/app/` 分離規約にも対応します。

---

## 6. 単体スキル利用

開発工程を回さず、次の 3 スキルだけを使うこともできます。

- **Office 編集だけ使う**:
  ```text
  DADAプロセスの開発工程は使わず、office-document スキル単体で作業してください。
  「[対象ファイル]」を読み込んで、構成相談の編集または .docx/.pptx 変換をお願いします。
  ```
- **日本語推敲（`JP-Humanizer`）だけ使う**:
  ```text
  DADAプロセスの開発工程は使わず、JP-Humanizer スキル単体で作業してください。
  「[対象.md]」の意味・数値・ID・否定極性を変えずに自然な日本語へ推敲し、検証まで確認してください。
  ```
- **ASDoQ 文書レビューだけ使う**:
  ```text
  DADAプロセスの開発工程は使わず、asdoq-reviewer スキル単体で作業してください。
  「[対象.md]」を ASDoQ の品質基準と tools/asdoq_lint.py でレビューし、改善案を提示してから修正してください。
  ```

別リポジトリへ単体スキルセットを切り出す場合は次のコマンドを使います。

```bash
python tools/export_skillset.py list
python tools/export_skillset.py export --set office-suite --out ../DADA-Office-Suite
python tools/export_skillset.py export --set jp-humanizer --out ../JP-Humanizer-Skill
python tools/export_skillset.py export --set asdoq-reviewer --out ../my-reviewer
```

---

## 7. Antigravity以外のAI開発ツールでDADAプロセスを使う

`AGENTS.md` と `.agents/skills/` のオープン標準に対応しているため、Codex / Claude Code / Grok Build（旧 Cursor） / GitHub Copilot でもコア資産を書き換えずに利用できます。**`Gemini Decision 2`（`GEMINI_API_KEY`）は Antigravity に依存せず全 AI開発ツールで共通利用でき**、同じレビュー精度向上とトークン削減が得られます。

利用者は下のチャット文を貼るだけで完了します。裏側の詳細手順（他のAI開発ツールの LLM 自身が読んで実行するための仕様書）は [`docs/guidelines/multi_tool_setup_guide.md`](docs/guidelines/multi_tool_setup_guide.md) にまとめています。

### 7.1 他のAI開発ツールの LLM に自律セットアップさせる 1 発指示文

**事前準備**: この指示を出す前に、[2. 使い方（Step 1）](#2-使い方step-15) の手順で、DADA プロセスを自分の PC へクローン（または ZIP 解凍＋`git init`）しておく必要があります。用意したフォルダを使いたい AI開発ツールで開き、チャットへそのまま貼り付けてください。

```text
docs/guidelines/multi_tool_setup_guide.md を読み、既存の .agents/・docs/・tools/ を変更せずにこの環境向けの初期設定を行ってください。
1. python tools/setup_adapter.py check --root . で必須・推奨環境（GEMINI_API_KEY は生値を表示せず状態のみ）を診断する。
2. python tools/setup_adapter.py generate --root . --client auto を実行し、薄い入口ファイルのみ生成する（既存ファイルは --force を使わず差分を確認して報告する）。
3. 診断結果・生成ファイル・起動方法と、未設定の推奨項目（Gemini Decision 2 等）の設定案内を簡潔に報告してください。
```

### 7.2 DADAプロセスがGitHubでバージョンアップした場合の、他のAI開発ツールでの追従

本節は **Codex / Claude Code / Grok Build / GitHub Copilot** 向けのバージョンアップ手順です。Antigravity をお使いの場合は [2. 使い方の補足](#補足dada-プロセス自身のバージョンアップ必要時のみ全ai開発ツール共通の案内)（`upgrade_guide.md` 第 1 章）の手順で進めてください。

Antigravity 以外の AI開発ツールは DADA 本体の `.agents/AGENTS.md` を直接読めないため、リポジトリ直下の「道案内ファイル（入口ファイル）」経由で DADA を動かしています。DADA 本体が更新された際は、本体の取り込みとあわせて道案内ファイルが古いままにならないよう点検・同期します。

案件フォルダを開いた AI開発ツールのチャットへ、次をそのまま貼り付けてください（本体更新・入口点検・検証まで一括で進み、入口の上書きが必要な場合のみ AI が差分を示して承認を求めます。詳細: [`docs/guidelines/upgrade_guide.md`](docs/guidelines/upgrade_guide.md)）。

```text
docs/guidelines/upgrade_guide.md を読み、GitHub（https://github.com/yamaPiT/DADAProcess.git）の最新版へ
この案件の DADA プロセスを安全に更新し、他ツール設定の追従と検証まで実施してください。

1. 作業ブランチ上で最新版を一時取得し、まず新版側の python -B <一時取得先>/tools/dada_upgrade.py --from <一時取得先> --to . --dry-run で非破壊ドライラン差分を確認する（保護対象拒否・独自追記ガード・stale file を報告）。
2. 問題なければ --apply --sync-gitignore で DADA 本体と .gitignore 推奨 10 項目のみ安全適用する（coding_guidelines.md 等の独自追記は --force せず差分マージを確認する）。
3. 第 8 章に従い、既存入口ファイルの互換確認と python -B tools/setup_adapter.py check --root .（入口の上書きが必要な場合は --force を使う前に差分を提示して承認待ち）を行う。
4. PYTHONDONTWRITEBYTECODE=1 と python -B を併用して upgrade_guide.md 第 7.1 章（導入先案件向け: 版数確認・tests/app/・--skills-only 等）および python -B tools/release_audit.py --root . --scope all --summary を実行し、結果を報告してください。
```

---

## 8. 開発成果の配布

DADA で開発した成果物（従来型プログラム、エージェント定義）は、開発リポジトリを今後の改訂用に手元へ残したまま、**成果物だけを切り出して配布**します（`package_release.py` が DADA 本体・`tools/dada_*.py`・`.agents/DADA_VERSION`・開発用入口ファイルを自動除外し、`release_audit.py` が安全監査を実行）。配布時には配布用ページの開設・インストールマニュアル作成・個人情報混入監査も必要になりますが、チャット欄へ次の 1 文を送るだけで対話しながら進められます。

```text
docs/guidelines/agent_distribution_guide.md に沿って、この案件の開発成果を公開したいです。最初に必要な確認から案内してください。
```

仕組みや詳細な手順を知りたい方は、[エージェント・開発成果の配布標準ガイド（開発者・非エンジニア両対応）](docs/guidelines/agent_distribution_guide.md) を参照してください。

---

## 9. リポジトリ構成・詳細ガイド一覧

| パス | 役割 | 主な中身 |
| :--- | :--- | :--- |
| [`.agents/AGENTS.md`](.agents/AGENTS.md) | ワークスペース憲法 | 常時読込の不変条件正本（`10,500 bytes` 以下目標 / 上限 `12,288B`） |
| [`.agents/DADA_VERSION`](.agents/DADA_VERSION) | 版数正本 | 導入済み DADA プロセスの版数正本（`dada_verify.py --version` で確認可能） |
| [`.agents/skills/`](.agents/skills/) | Agent Skills（17本） | 工程・レビュー・単体スキル（`dada-process`, `asdoq-reviewer`, `JP-Humanizer`, `office-document` ほか） |
| [`docs/guidelines/`](docs/guidelines/README.md) | オンデマンドガイド | 全体設計・配布・他ツール・更新・ASDoQ・モデル配分・改訂手順 |
| [`docs/templates/`](docs/templates/README.md) | ひな形一式 | `IEEE29148_2018_SRS.md`, [`agent/`](docs/templates/agent/README.md), [`dist/`](docs/templates/dist/README.md), [`office/`](docs/templates/office/README.md) |
| [`docs/examples/`](docs/examples/README.md) | プロンプト見本 | [`prompts_usage.md`](docs/examples/prompts_usage.md) |
| [`docs/process/`](docs/process/README.md) | 状態・計測・キャッシュ | `last_phase_summary.md`, `impl_progress.md`, `eval_report.md`, `docs/process/.verify_cache.json`, `phase4_evidence.json`, `change_packet.md` |
| [`docs/artifacts/`](docs/artifacts/) | 開発成果物・帳票 | `SW105` / `SWP6` / `SW205` / `REV101_*` / `BUG101` / `TM101` |
| [`tools/`](tools/README.md) | 決定論的ツール群 | 検証・評価・安全監査・他ツール設定・安全更新・配布自動化ツール一式（`dada_verify.py`, `dada_upgrade.py`, `dada_sync.py`, `eval_harness.py`, `release_audit.py`, `setup_adapter.py` ほか全 19 ファイル） |
| [`tests/`](tests/) | 案件共通自動テスト | ルート `README.md` 置換後も衝突せず完走する回帰テスト（`unittest`・導入先案件のテストは `tests/app/` 分離推奨） |
| [`tests_template/`](tests_template/) | 本体保守テスト | 本テンプレートの `README.md`・ガイド・配布テンプレートを検証（案件配布対象外） |
| [`.env.example`](.env.example) | 環境変数ひな形 | `.env.local` コピー元（Git 除外対象） |

| 知りたい内容 | 参照ガイド |
| :--- | :--- |
| DADA の仕組み・標準エージェント連携・7つの工夫詳細・17のコツ・Worktree・トークン設計 | [`docs/guidelines/dada_architecture_overview.md`](docs/guidelines/dada_architecture_overview.md) |
| 配布 ZIP・非エンジニア向け Pages/Releases・安全監査・個人情報保護 | [`docs/guidelines/agent_distribution_guide.md`](docs/guidelines/agent_distribution_guide.md) |
| Codex / Claude Code / Grok Build / Copilot 導入・`setup_adapter.py`・Decision 2 案内 | [`docs/guidelines/multi_tool_setup_guide.md`](docs/guidelines/multi_tool_setup_guide.md) |
| 既存案件へのバージョンアップ手順・保護対象リスト | [`docs/guidelines/upgrade_guide.md`](docs/guidelines/upgrade_guide.md) |
| 全環境共通のモデル配分・2回失敗昇格・ASDoQ 非並列原則 | [`docs/guidelines/model_allocation_guide.md`](docs/guidelines/model_allocation_guide.md) |
| Antigravity 向けの省クオータ `/swarm`・段階実行・非対応切替 | [`docs/guidelines/antigravity_adapter.md`](docs/guidelines/antigravity_adapter.md) |
| マイナ改訂のスケール判定・凍結保護・差分手順 | [`docs/guidelines/revision_guide.md`](docs/guidelines/revision_guide.md) |
| 検証・評価・監査・変換・配布 CLI リファレンス | [`tools/README.md`](tools/README.md) |

---

## 10. ライセンス・著作権表示

DADA プロセス（ワークスペースルール・スキル定義・ガイドライン・テンプレート・検証／評価／監査／配布スクリプト一式）は [MIT License](LICENSE)（`Copyright (c) 2026 YAMAMOTO Masaki (yamaPiT)`）の下で公開しています。

再配布や派生作成の際は [LICENSE](LICENSE) と以下の第三者著作物表示を保持してください。

- **ASDoQ システム開発文書品質モデル（ASDoQ ドキュメントライセンス: ADL 1.1）**:
  - 対象: `docs/guidelines/asdoq_*.md`, `tools/asdoq_dictionary.json`, `.agents/skills/asdoq-reviewer/`
  - 原著作物: 『システム開発文書品質モデル Ver. 2.0a』（© システム開発文書品質研究会（ASDoQ）） / [ADL 1.1](https://asdoq.jp/licence/ADL-1.1.pdf) / [著作物取扱規則](https://asdoq.jp/rule.html)。DADA 向けの抜粋・翻案・一部改訂による派生著作物です。
- **日本語推敲スキル `JP-Humanizer`（原著作物『yomiyasu』・MIT License）**:
  - 対象: `.agents/skills/JP-Humanizer/`, `tools/style_check.py`（[原著作物](https://github.com/nanaism/yomiyasu) / [解説記事](https://zenn.dev/algoartis/articles/0b1c731881b25c) / `Copyright (c) 2026 Aiichiro Oga (nanaism)` / 全文: [`.agents/skills/JP-Humanizer/LICENSE.md`](.agents/skills/JP-Humanizer/LICENSE.md)）。
- **参考文献・参照規格**:
  - 逆瀬川（`@gyakuse`）『[生成AI以前と以後でエンジニアの文章はどう変わったのか](https://nyosegawa.com/posts/qiita-writing-before-after-ai/)』
  - 情報処理推進機構（IPA）『[ESPR Ver.2.0：組込みソフトウェア向け開発プロセスガイド](https://www.ipa.go.jp/archive/publish/secbooks20071119.html)』
  - Anthropic『[Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)』 / IEEE Std 29148-2018
  - 認知心理学（先行オーガナイザー・認知負荷理論）・国語学（情報構造・修飾語順・多義的接続表現の単義化）・ISO/IEC/IEEE 26514 / OASIS DITA / IEC/IEEE 82079-1（JIS Z 82079-1） / ミニマリズム理論（執筆・レビュー基準として参照）。
- **外部パッケージ／API**: `tools/*.py`・`tests/*.py`・`tests_template/*.py` は Python 3.8 以降の標準ライブラリのみで基本動作します。任意導入する `janome` や Office ライブラリ、API（`gemini-decision-2`, `gemini-decision-1`, `context7`）には各提供元の規約が適用されます。
- **リポジトリ名変更のお知らせ**: 本リポジトリは **`AntigravityTemplate`** から **`DADAProcess`** へ名称変更しました（`https://github.com/yamaPiT/DADAProcess`）。既存クローンは `git remote set-url origin https://github.com/yamaPiT/DADAProcess.git` で更新できます。
