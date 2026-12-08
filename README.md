<!-- UNIT-006 / REQ-003, REQ-004, REQ-005, REQ-006 -->
# DADA Process — 開発文書を中心に置いたAI駆動開発プロセステンプレート

![GitHub release (latest by date)](https://img.shields.io/github/v/release/yamaPiT/DADAProcess?label=最新バージョン)
![GitHub last commit](https://img.shields.io/github/last-commit/yamaPiT/DADAProcess?label=最終更新)

**「AI に実装は任せても、何を作るかと最終的な良し悪しは人間が握る。」**

本リポジトリは **Google Antigravity App** を主対象に、**DADA（Document-and-Agent-Driven Agile）プロセス** を提供する開発テンプレートです。Codex / Claude Code / Grok Build（旧 Cursor） / GitHub Copilot でも利用できます。

**DADAプロセス** は、**V字プロセス** を基本に、開発後の要求変更を柔軟に受け入れる **アジャイルの良さ** を加えた AI 駆動開発プロセスです。AI エージェントと人間のインタフェースとして **「開発文書」** を据え、AI が開発に必要十分な内容を正確かつ読みやすく記述します。人間はその文書を読んで疑問点を AI へ問い直し、理解したうえで必要な改訂を一緒に行い、**承認または却下** によって開発を管理する仕組みです。

---

## 📋 このREADMEの構成

初めての方は、**パート1** を上から順に読めばそのまま開発を始められます。

### 【パート1：導入・準備編】開発を始める手順と初期設定

| 章 | 分かること |
| :--- | :--- |
| [👋 はじめに](#はじめに) | 作るもの2種（プログラム／エージェント定義）と進め方2型（承認ゲート型／自律型） |
| [⚡ 最短の始め方](#最短の始め方) | 3ステップで始める手順と、要求の壁打ちから始める指示文 |
| [🚀 使い方（Step 1〜6）](#使い方) | リポジトリ準備、Git 版管理、Antigravity App での開き方、作業ブランチ、起動、開発後の仕上げ |
| [🔧 Antigravity Appの設定](#antigravityの設定) | Git（必須）、自動実行ポリシー、Python、Global Rules、`context7`、`gemini-decision-1`（既定 `auto`） |
| [🎯 4つの使い方](#4つの使い方何を作るか--どう進めるか) | 「何を作るか × どう進めるか」の4通りの選び方、自律ゲート、フロー図 |

### 【パート2：文書品質・効率・マイナ改訂・単体利用編】DADAの仕組みと単独スキル

| 章 | 分かること |
| :--- | :--- |
| [📝 開発文書の品質と効率を高める7つの工夫](#開発文書の品質と効率を高める7つの工夫) | Office変換、会社標準カスタマイズ、AI-Slop除去、ASDoQ品質モデル、3層ハイブリッド検証、`/swarm`、**v7.2.1 `--decision1 auto` 既定化・v7.2.3 Office変換修正／`tests_template/` 分離／`package_release.py`／省クオータ段階実行・Phase 5 軽量文書修正・v7.2.4 `--map`/`--config`/`--preset end-user`／マルチクライアント配布入口／個人情報保護／アップグレード手順／キャッシュ既定ON・高速化** |
| [📄 文書品質・Officeスキルを単独で使う方法（＋4つのスキルセットの切り出し）](#office文書や日本語推敲スキルだけを使う方法と3つのスキルセット) | 開発工程を回さずに「Office編集」「日本語推敲」「ASDoQレビュー」だけを使う方法と切り出しコマンド |

### 【パート3：仕組み・応用・他ツール移植編】構造理解と他環境対応

| 章 | 分かること |
| :--- | :--- |
| [📖 DADAプロセスとは？](#dadaプロセスとは) | DADAを使うメリット、7つの仕組み、向いている場面・向かない場面 |
| [📁 リポジトリ構成](#リポジトリ構成) | フォルダとスキルの役割、生成される文書・コード一覧 |
| [📦 開発成果の配布と利用方法](#開発成果の配布と利用方法) | 開発したプログラム・エージェント定義の取り出し方、GUI／CLI（`agy`・`codex`・`claude`・`copilot`）／SDK での動かし方 |
| [💡 使いこなすコツ（全17項目）](#aiエージェントを使いこなすコツ) | 壁打ち、帳票コラボ、改訂計測、思考レベル、`/swarm` 運用 |
| [🔄 他のツールで使う](#他のツールで使う) | Codex / Claude Code / Grok Build（旧 Cursor） / GitHub Copilot への移行手順 |
| [📄 ライセンス・著作権表示](#ライセンス) | MIT License、ASDoQ（ADL 1.1）、`yomiyasu` 等の著作権表示 |

---

<a id="はじめに"></a>
## 👋 はじめに

チャット任せの AI 開発では、対話が長くなるほど「仕様忘れ・手戻り・修正時のデグレード」が起きやすくなります。DADAプロセスは、**`SW105`（要求仕様書）・`SWP6`（総合テスト仕様書/報告書）・`SW205`（設計書）** を正本に据え、これらを仕組みで防ぎます。全体の背景やメリットは [📖 DADAプロセスとは？](#dadaプロセスとは) を参照してください。

- **作れるもの（2種類）**: 「従来型プログラム（Python / TS / C 等）」と「エージェント定義（スキル・ルール・支援ツール）」
- **進め方（2種類）**: 区切りごとに人が文書を承認する **承認ゲート型（既定）** と、AI が自己校正＋機械検証を通しながらプログラムの完成（テスト完了）まで完走する **自律型**
- **改訂に強く読みやすい開発文書（v7.2.0〜v7.2.4）**: 要求追加時は変更規模を4分岐で自動判定し凍結範囲を機械保護するとともに、長大段落の自動分割・サブ箇条書き展開と、`--decision1 auto` 既定自動有効化（未設定・課金切れ時はローカルへ自動切替）および Worktree 運用案内を組み込んでいます。さらに **v7.2.3** では `office_io.py` の DOCX/PDF/PPTX 変換修正、`tests_template/` 分離による案件 `README.md` 非衝突、汎用配布 ZIP 生成 CLI（`tools/package_release.py`）、省クオータ段階実行・Phase 5 軽量文書修正ガイドを整備しました。最新の **v7.2.4** では、`package_release.py` の Worktree `.git` ファイル誤同梱防止と `--map` / `--config` / `--preset end-user` 対応、`docs/templates/dist/` マルチクライアント配布入口、クラウド AI 個人情報保護基準、[`docs/guidelines/upgrade_guide.md`](docs/guidelines/upgrade_guide.md)、および `dada_verify.py` キャッシュ既定 ON・`--include-report`・`dada_impact.py extract --ids`・`dada_check.py status --open-only`・直接 `import` 高速テスト規約による省コスト高速化を追加しています。
- **文書品質と単体再利用**: ASDoQ文書品質モデルと、AI特有の文体を人間にとって読みやすく整える `JP-Humanizer` を組み込みました。文書スキル群だけを切り出して単独利用もできます（MIT License 公開）。

> [!NOTE]
> 作者は Antigravity と Agent Coding を学習しながら本テンプレートを継続改善しています。

<a id="最短の始め方"></a>
### ⚡ 最短の始め方

1. [GitHub テンプレート](https://github.com/yamaPiT/DADAProcess) からリポジトリを作成する（または ZIP 解凍後に `git init` する）。
2. **Antigravity App** でフォルダを開き、[🔧 Antigravity Appの設定](#antigravityの設定) と [作業ブランチ](#作業ブランチ) を用意する。
3. チャットに `DADAプロセスで開発を開始してください。[作りたい概要]` と入力する（仕様相談から始めたいときは「`最初に、要求の壁打ちをするので手伝ってください。`」を添える）。

| 次に知りたいこと | 参照先 |
| :--- | :--- |
| リポジトリ準備・Antigravity App での開き方・開発後の仕上げ | [🚀 使い方（Step 1〜6）](#使い方) |
| **開発前に確認したい PC・App の設定** | [🔧 Antigravity Appの設定](#antigravityの設定) |
| 4つの使い方・自律ゲート・マイナ改訂の仕組み | [🎯 4つの使い方](#4つの使い方何を作るか--どう進めるか) / [工夫⑦](#開発文書の品質と効率を高める7つの工夫) |
| 文書レビュー・日本語推敲・Office 編集だけを単体利用する | [単体利用の章](#office文書や日本語推敲スキルだけを使う方法と3つのスキルセット) |
| 自律型が許可ダイアログで止まる | [自動実行ポリシー](#自動実行ポリシー) |
| Codex / Claude Code / Grok Build / Copilot で使う | [🔄 他のツールで使う](#他のツールで使う) |
| 開発したプログラムやエージェント定義を取り出して配布・実行する | [📦 開発成果の配布と利用方法](#開発成果の配布と利用方法) |

---

<a id="使い方"></a>
## 🚀 使い方

準備は **GitHub を使う方法（推奨）** と **ZIP から始める方法** の2通りです。準備後は **Step 3〜6** が共通になります。

| Step | 内容 |
| :---: | :--- |
| 1〜2 | リポジトリを用意する（GitHub 推奨、または ZIP 解凍＋Git 初期化） |
| 3 | **Antigravity App** でフォルダを開き、[各種設定](#antigravityの設定) を確認する |
| 4 | [作業ブランチ](#作業ブランチ) を切る |
| 5 | チャットで DADAプロセスを起動する |
| 6 | [開発完了後の仕上げ](#開発完了後の仕上げ)（`README.md`・`LICENSE` 整備、`main` へマージ、GitHub へプッシュ） |

### GitHub で始める（推奨：GitHubアカウントをお持ちの方）

#### Step 1: GitHub に自分のリポジトリを作る
1. [DADAプロセステンプレート](https://github.com/yamaPiT/DADAProcess) の右上 **`Use this template`** → **`Create a new repository`** をクリックします。
2. プロジェクト名を付けて作成します。

#### Step 2: PC へクローンする
1. 作成したリポジトリの緑色 **`Code`** ボタンから HTTPS URL をコピーします。
2. 保存先フォルダを開き、Windows なら何もない箇所を `右クリック` → **「ターミナルで開く」** を選びます。
3. 次のコマンドを貼り付けて `Enter` キーを押します（枠右上の表記が `bash` でも PowerShell でそのまま動きます）。
   ```bash
   git clone <コピーしたURL>
   ```

---

### ZIP で始める（GitHubアカウントをお持ちでない方）

> [!WARNING]
> ZIP を解凍しただけでは Git 履歴管理が有効になりません。必ずフォルダ名を変更し、Git を初期化してください。

1. テンプレートページ右上の **`Code`** → **`Download ZIP`** でダウンロードして解凍します。
2. 生成されたフォルダ（例: `DADAProcess-main`）を、**作成するプロジェクト名** へ変更します。
3. フォルダ内でターミナルを開き、次を実行します（チャットで「Git を初期化して初回コミットして」と頼んでも構いません）。
   ```bash
   git init
   git add .
   git commit -m "Initial commit from DADA Template"
   ```

> [!NOTE]
> DADAプロセスでは複数の版を素早く試せるため、Git による版管理が **「必須」** です。Git 未導入時は [Git公式サイト](https://git-scm.com/downloads) からインストールしてください。

---

<a id="step-3-プロジェクトを開く環境の準備"></a>
### Step 3: プロジェクトを開く（環境の準備）

開発は `.agents/` を読み込む **Antigravity App** 側で進みます。文書確認や短い手直しには Antigravity IDE / Grok Build（旧 Cursor） / VS Code などを併用できます。

> [!TIP]
> **Antigravity App を主対象とする理由**: フェーズ移行時に過去の会話を捨て、承認済み文書だけを正本にする「アテンション・リセット」を採用しています。このリセットは、工程ごとに独立サブエージェントを自動起動できる Antigravity App で最大の効果を発揮します。

1. [Antigravity App](https://antigravity.google/download) を起動し、**「New Project」** → **「Add Folder」** で対象フォルダを開きます。
2. **Local Mode** を選択します（人が書類を直接確認する運用に適しています）。
3. 開発開始前に **[🔧 Antigravity Appの設定](#antigravityの設定)**（特に **Git** と、自律型なら **自動実行ポリシー**）を確認します。

<a id="作業ブランチ"></a>
### Step 4: 開発の前に作業ブランチを切る（Antigravity の「Work in a New Worktree」も利用可能）

**開発を始める前に必ず作業ブランチを切り、完成・確認後にマージする運用を徹底してください。** 失敗してもブランチ作成前またはマージ前の版へ安全に戻せます。

#### 方法A：Antigravity App のチャット上部プルダウン「Work in a New Worktree」を使う（最も手軽・推奨）
**結論：チャット上部のブランチ選択プルダウンから「Work in a New Worktree」を選んで会話を始める操作は、Git で新しい作業ブランチを切って切り替える操作と「等価」です。**

- **なぜ作業ブランチ作成と等価なのか（仕組み）**: 「Work in a New Worktree」を選ぶと、Antigravity が Git の `worktree` 機能で**新しい作業ブランチを自動作成**します。同時に、元のフォルダ（`main` 側）とは**分離された専用の作業フォルダ（Worktree）**をその会話へ割り当てます。つまり、手作業でブランチを切って切り替えるのと同じ安全性を、プルダウン選択だけで得られます。
- **何が嬉しいのか**:
  1. `main` ブランチを一切汚さずに新しいブランチ上で設計・実装・テストを進められます。
  2. 別チャットや既存の作業ディレクトリとファイルが衝突しないため、並行作業や試行錯誤が安全です。
  3. 開発完了後は通常のブランチと同様に `main` へマージでき、失敗した場合は Worktree ごと破棄するだけで綺麗に元へ戻せます。
- **具体的な進め方**:
  1. **開発前**: チャット上部のブランチ選択プルダウンから **「Work in a New Worktree」** を選び、その状態で開発を依頼します。
  2. **成功後**: 動作確認と Phase 5 の人間評価が終わったら、[Step 6](#開発完了後の仕上げ) に進みます。`README.md` と `LICENSE` を整えたうえで、チャットで「この Worktree の作業ブランチを `main`（元のブランチ）へマージしてください」と頼みます（GitHub 利用時は続けてプッシュします）。
  3. **失敗・やり直し時**: チャットで「この開発は破棄して、元のブランチの状態に戻してください」と頼めば、元の `main` に影響を残さず破棄できます。

> [!WARNING]
> **Worktree 利用時の `.env.local` に関する注意**: `.env.local`（`GEMINI_API_KEY` を記載するファイル）は `.gitignore` で Git 管理対象外となっているため、新しい Worktree を作成した直後のフォルダには **`.env.local` が存在しません**（複製されない仕様です）。Worktree でも `gemini-decision-1` を自動利用したい場合は、次のいずれかを行ってください。
> 1. **おすすめ**: OS の環境変数として `GEMINI_API_KEY` を設定しておく（どの Worktree・どのブランチから起動してもそのまま自動認識されます）。
> 2. **個別設定**: 新しく作られた Worktree フォルダ直下へ `.env.local` を手動でコピーする。

#### 方法B：既存のワークスペース上でチャット指示によりブランチを切る
「Work in a New Worktree」を使わず通常のワークスペースを開いている場合でも、Git コマンドを手打ちせず Antigravity App のチャットへ日本語で頼めます。

- **開発前**: `Git が未初期化なら初期化し、今回の開発用の作業ブランチを切って切り替えてください。`
- **成功後**: `[Step 6](#開発完了後の仕上げ) に沿って README.md・LICENSE を整えた後、作業ブランチの変更を確認して問題なければ main ブランチへマージしてください（GitHub 利用時はプッシュ）。`
- **マージ前のやり直し**: `この開発は失敗しました。作業ブランチを切る前の状態に戻してください。`
- **マージ後の巻き戻し**: `マージ後に不具合が見つかりました。マージ前の版に戻してください。`

> [!WARNING]
> 履歴を書き換える操作（`reset --hard` や force push）は危険を伴います。AI の提案範囲を確認してから実行してください。

### Step 5: DADAプロセスの起動！

チャット欄へ次のように入力します。

```text
DADAプロセスで開発を開始してください。[作りたいシステムの概要・アイデア]
```

要求の相談（壁打ち）から始めたい場合は、次のように入力します。

```text
DADAプロセスで開発を開始してください。最初に、要求の壁打ちをするので手伝ってください。
```

AI は `dada-process` スキルを読み込み、Phase 0 判定（開発対象・実行モード・変更スケール）を宣言します。特に指定がなければ **P開発承認ゲート型** × **Guided** プロファイルで始まります（見本集は [`docs/examples/prompts_usage.md`](docs/examples/prompts_usage.md)）。

<a id="開発完了後の仕上げ"></a>
### Step 6: 開発完了後の仕上げ（README・LICENSE 整備、main へのマージ、GitHub へのプッシュ）

Phase 5 の人間評価で完成を確認したら、作業ブランチ上で次の手順を実施して開発を締めくくります。

1. **`README.md` と `LICENSE` を整備してコミットする（2 系統管理と人間レビューの手順）**:
   本テンプレート直下の `README.md` と `LICENSE` は DADAProcess 本体の説明です。開発したプログラムやエージェント定義に合わせて、**開発用（ルート直下）** と **配布用（`docs/dist/` 配下）** の 2 系統を作成・更新してください。
   - **テスト衝突なし**: DADAProcess テンプレート自身の `README.md` を検証するテストは [`tests_template/`](tests_template/) へ分離されているため、ルート `README.md` を案件用へ書き換えた後も `python -m unittest discover -s tests` は衝突・スキップなしでそのまま完走します。
   - **エンドユーザー配布 ZIP 用の 2 系統管理＋マルチクライアント入口（推奨）**: 開発用リポジトリの `README.md` / `LICENSE` とは別に、利用者向け配布 ZIP へ同梱する `docs/dist/README_DIST.md` と `docs/dist/LICENSE_DIST.txt` を用意し、配布 ZIP 作成時に ZIP 直下の `README.md` / `LICENSE` へリネーム同梱する運用が標準です（手順・自動生成コマンドは [📦 開発成果の配布と利用方法](#開発成果の配布と利用方法) を参照）。さらにエージェント定義を Codex / Claude Code / Grok Build でも解凍直後から自動起動させたい場合は、[`docs/templates/dist/`](docs/templates/dist/README.md) の薄い入口テンプレート（`AGENTS_DIST.md` / `CLAUDE_DIST.md` / `cursor_rules.mdc`）と `release_config.example.json` を `docs/dist/` へコピーして調整し、配布 ZIP 生成時のみ所定位置へリネーム配置します（開発ルート直下に `AGENTS.md` / `CLAUDE.md` を常置すると `.agents/AGENTS.md` と競合するため `docs/dist/` に隔離します）。
   - **クラウド AI 利用時の個人情報・機密データ取り扱い確認（必須）**: 実務では「Git にコミットしない」だけでは不十分であり、**配布版フォルダでチャット AI へ実在の顧客氏名・住所・原本データを入力すると AI サーバーへ送信されるリスク**があります。配布用 `README_DIST.md` および入口テンプレートには、①契約プランの学習利用オフ設定（Zero Data Retention 等）の確認、②実在顧客データ・原本の直接入力禁止、③クラウド AI への入力は匿名化・マスキングまたは集計済み数値のみにとどめ、生ファイル処理はローカルツール側で完結させる使い分け、④`.env` / `.env.local` の除外を必ず明記してください。
   - **実践ノウハウ（AI 初稿 → 人間確認 → 改訂 → コミット）**:
     AI に一発でコミットまで任せず、次の流れで仕上げると実用に耐える文書になります（なお、コード・テスト・仕様数値を変えない文面の微修正は Phase 5 の軽量運用として `BUG101` 起票なしで素早く直せます）。
     1. **AI に初稿を作らせる（この時点ではコミットさせない）**: 系統①（開発用）と系統②（配布用）の役割を分けて初稿を作成させ、人間が確認すべき箇所を報告させます。
     2. **人間がそれぞれの視点で読み直す**:
        - **系統①（開発用）**: 対象環境・セットアップ・テスト手順・構成図に事実誤認がないか、ライセンス種別・著作権者表記（年・氏名）・第三者著作物表示が合っているかを確認します。
        - **系統②（配布用）**: エンドユーザーが迷わず使える平易な表現になっているか、開発者向けの専門用語（`SW105` / `SW205` / `DADA` / `tests/` 等）が紛れ込んでいないか、**クラウド AI 利用時の個人情報・機密データ取り扱い注意事項（学習オフ確認・匿名化・ローカルツール分離）**が分かりやすく明記されているか、利用条件・免責事項が意図どおりかを確認します。
     3. **さらなる改訂を行う（AI に追加指示、または自分で直接修正）**: 直したい点が見つかったら、具体的な修正指示を AI へ出すか、エディタで自分が直接書き換えます。納得できたら最後に作業ブランチへコミットします。
   - **系統別：AI へのチャット指示文例**:
     - **系統① 開発用（GitHub 表示・開発者向け：ルート `README.md` / `LICENSE`）の初稿作成**:
       ```text
       今回の開発内容（SW105 / SW205 / 実装コード）に合わせて、GitHub 表示用・開発者向けのルート直下 README.md と LICENSE の初稿を作成・更新してください。
       概要・環境要件・セットアップ・使い方・テスト実行方法・ライセンス（著作権者・第三者表示含む）を含め、まだコミットはせずに人間が確認すべき箇所を報告してください。
       ```
     - **系統②（配布用：エンドユーザー ZIP 同梱 `docs/dist/README_DIST.md` / `LICENSE_DIST.txt`＋入口テンプレート）の初稿作成**:
       ```text
       エンドユーザー向けの配布 ZIP に同梱するため、docs/dist/README_DIST.md と docs/dist/LICENSE_DIST.txt を作成してください。
       マルチクライアント（Codex / Claude Code / Grok Build）対応が必要な場合は、docs/templates/dist/ を参考に docs/dist/AGENTS_DIST.md / CLAUDE_DIST.md / cursor_rules.mdc / release_config.json も用意してください（開発ルート直下には置かないこと）。
       開発工程の専門用語（DADA・SW105・SW205・テスト詳細など）は省き、導入・基本操作・クラウドAI利用時の個人情報/機密データ注意（学習オフ確認、実在顧客データ・原本の未送信、匿名化・数値のみ入力とローカル実行の使い分け）・ライセンスまで迷わず読める表現にし、まだコミットはせず確認要点を報告してください。
       ```
     - **人間確認後の追加改訂の指示例（自分で直接編集しても可）**:
       ```text
       作成した README_DIST.md と LICENSE_DIST.txt を確認しました。次の点を改訂してください。
       1. README_DIST.md の冒頭に「このツールでできること」を 3 行で追加し、初心者向けの実行例を具体化する。
       2. 専門用語（○○）を一般利用者向けの表現へ言い換える。
       3. LICENSE_DIST.txt の著作権表記を「Copyright (c) 2026 ○○」へ修正し、利用上の免責表現を平易に整える。
       ```
     - **仕上げ（確定後のコミット指示例）**:
       ```text
       2 系統の README と LICENSE の内容を確認したので、変更内容を作業ブランチへコミットしてください。
       ```
2. **`main` ブランチへマージする**:
   変更差分に `.env.local` などの機密ファイルが含まれていないかを確認します。問題なければ、作業ブランチ（または Worktree の作業ブランチ）を `main` ブランチへマージしてください。
   - チャット指示例: `作業ブランチの変更内容を確認し、問題なければ main ブランチへマージしてください。`
3. **GitHub へプッシュする（GitHub を使用している場合）**:
   Step 1〜2 で GitHub リポジトリを作成している場合は、`main` ブランチを GitHub へプッシュしてリモートへ反映します（ZIP 解凍でローカルのみ利用している場合は不要です）。
   ```bash
   git push origin main
   ```
   - チャット指示例: `main ブランチを GitHub（origin）へプッシュしてください。`

---

<a id="antigravityの設定"></a>
<a id="antigravity-appの設定"></a>
## 🔧 Antigravity Appの設定

Git・Global Rules・`context7`・Python は一度設定すれば他プロジェクトでも共通して使えます。`.env.local` はプロジェクトごとに作成し、[自動実行ポリシー](#自動実行ポリシー) はチャット欄右下から作業に応じて切り替えられます。

> [!TIP]
> 下表の **（推奨）** 項目（Python 拡張パッケージ・Global Rules・`context7`・Decisions API キー）は省略しても DADAプロセス自体は動作します。他ツール（Codex / Claude Code / Grok Build / Copilot）での設定方法は [他ツールでの設定](#antigravity-app-の各種設定を他のツールで行う方法) を参照してください。

| 設定項目 | 必須 / 推奨 | 目的と効果 |
| :--- | :---: | :--- |
| [1. Git](#gitをantigravityから使えるようにする) | **必須** | 作業ブランチの作成・切り替え・マージに必須 |
| [2. 自動実行ポリシー](#自動実行ポリシー) | **自律型で必須**<br>（承認ゲート型は既定で可） | 自律型で毎回出る実行確認ダイアログを解除する |
| [3. Python 3.8以降と拡張パッケージ](#python-38以降と拡張パッケージの設定推奨) | **（推奨）** | 統合機械検証（`dada_verify.py`）・改訂計測・回帰検査・日本語形態素解析による複合名詞抽出（`janome`）・Office変換を有効化 |
| [4. Global Rules（基本法）](#global-rules基本法の設定とカスタマイズ) | **（推奨）** | ユーザーと AI の呼称・日本語原則・安全基準を共通化 |
| [5. `context7` (MCP)](#context7-mcpサーバー-の設定について) | **（推奨）** | 最新の外部ライブラリ公式仕様を設計・実装で参照 |
| [6. Gemini Decisions API キー](#gemini-decisions-apigemini-decision-1のapiキー設定推奨) | **（推奨・未設定でも動作）** | 既定 `--decision1 auto`。APIキー設定時は `gemini-decision-1`（出力トークン 0）を自動利用し、未設定・課金切れ時はローカル完結へ自動切替 |

> **💻 初学者向け：コマンドの実行方法**
> README 内の黒い枠（右上に `bash` と表示）に書かれたコマンドは、次のいずれかへコピー＆ペーストして `Enter` キーで実行します（`#` で始まる行は説明文のため実行されません）。
> - **Antigravity App 内のターミナルを使う場合**: 画面右上にある **「サイドパネルを表示するアイコン」** で右サイドパネルを開き、**「＋」** から **`Terminal`** を追加します。ターミナルが App 内のサブウィンドウとして縦に表示されます。
> - **Windows 標準のターミナルを使う場合**: スタートボタンを右クリック → **「ターミナル」**（PowerShell）を開いて貼り付けます。
>
> チャット欄で「`git --version` と `python --version` を確認して」と AI に頼む方法でも構いません。

<a id="gitをantigravityから使えるようにする"></a>
### 1. Git を Antigravity App から使えるようにする（必須）

1. 未導入なら [Git公式サイト](https://git-scm.com/downloads) からインストールします（Windows では「コマンドラインとサードパーティソフトから使う」を選択）。
2. 導入直後は Antigravity App を一度終了して再起動し、ターミナルで次が通ることを確認します。
   ```bash
   git --version
   ```

<a id="自動実行ポリシー"></a>
### 2. 自動実行ポリシー（P開発自律型 / A開発自律型で必要）

Antigravity App では、**チャット欄の右下** にあるメニューから実行権限のプリセットを 4 段階で切り替えられます（プロジェクト単位の詳細ルールは左下歯車の Settings からも設定できます）。

| プリセット | 動作とサンドボックス | おすすめの場面 |
| :--- | :--- | :--- |
| **`Request Review`** | すべてのコマンド実行や外部アクセスで都度確認（サンドボックス無効） | 動きを 1 つずつ手動確認したいとき |
| **`Default`（既定）** | サンドボックス内の通常コマンドは自動実行、外部操作や機密操作は確認 | **承認ゲート型（推奨）** |
| **`Auto`** | サンドボックス有効。安全で元に戻せる操作を自動判定して進める | **自律型の第一推奨**（安全性と自動実行の両立） |
| **`Turbo`** | サンドボックス無効。原則すべての操作を確認なしで高速実行 | 検証済み環境で完全無停止の自律型を回すとき（要注意） |

承認ゲート型は既定の **`Default`** のままで使えます。自律型で毎回確認ダイアログが出て止まるときは、まず **`Auto`** へ切り替えてください（それでも確認で止まり完走を優先したい検証済み環境のみ **`Turbo`** を選択）。

プリセットを上げても、DADA の **[作業ブランチ](#作業ブランチ)・自律ゲート6条件・必須停止9項目・Phase 5 人間評価** の安全網は有効のまま残ります。

> [!WARNING]
> **人命・金銭・法令に関わる開発や、PC 操作の自動実行に不安がある場合は `Auto` / `Turbo` を使わず、`Default` または `Request Review` のまま承認ゲート型で進めてください。**

<a id="python-38以降と拡張パッケージの設定推奨"></a>
### 3. Python 3.8以降と拡張パッケージの設定（推奨）

決定論的ツール群（`tools/dada_verify.py`・`dada_metrics.py`・`dada_impact.py`・`dada_regression.py` 等）は **Python 3.8 以降の標準ライブラリのみ** で動作します。以下の手順で Python 本体の有無を確認し、必要に応じて拡張パッケージを追加してください。

1. **Python 本体の確認**
   ターミナルで次のコマンドを実行し、例えば次のように **`3.8` 以上のバージョン番号** が表示されれば準備完了（OK）です（macOS / Linux で `python` が見つからない場合は `python3 --version` も確認してください）。
   ```bash
   python --version
   ```
   ```text
   Python 3.15.1
   ```
2. **表示されない場合（Python のインストール方法）**
   バージョンが表示されない、または `3.8` 未満の場合は、Python 公式サイトからインストールしてください。
   1. [Python 公式サイトのダウンロードページ](https://www.python.org/downloads/) へアクセスし、最新の安定版インストーラー（**Download Python 3.x.x** ボタン）をダウンロードします。
   2. **Windows の場合**: インストーラーを起動し、最初の画面下部にある **`Add python.exe to PATH`** に**必ずチェックを入れて**から **`Install Now`** をクリックします（チェックを入れ忘れると、ターミナルから `python` コマンドが認識されません）。
   3. **macOS の場合**: ダウンロードした `.pkg` ファイルを開き、画面の指示どおりにインストールします（Homebrew を利用している場合は `brew install python` でも導入できます）。
   4. インストール完了後、ターミナル（および Antigravity App）を一度終了して開き直し、再度 `python --version` を実行して `3.8` 以上が表示されることを確認してください。
3. **（推奨）日本語形態素解析 `janome`**: `asdoq_lint.py` における日本語の**複合名詞・専門用語の抽出精度**が上がります（未導入時は標準ライブラリの文字種正規表現ベース抽出へ自動フォールバックします）。
   ```bash
   pip install janome
   ```
4. **（Office / PDF 入出力を使う場合のみ）変換ライブラリ**:
   ```bash
   pip install python-docx openpyxl python-pptx pypdf pdfplumber reportlab pillow lxml
   ```

<a id="global-rules基本法の設定とカスタマイズ"></a>
### 4. Global Rules（基本法）の設定とカスタマイズ（推奨）

ユーザー名・AI 名・全プロジェクト共通の安全原則を決めるには、`~/.gemini/GEMINI.md` を作成します（`~` はユーザーホームフォルダ。Windows ではエクスプローラーのアドレス欄へ `%USERPROFILE%\.gemini` と入力して開けます）。

チャットで「`~/.gemini/GEMINI.md` を開いて（なければ作成して）」と頼んでも作成できます（確認ダイアログが出たら許可してください）。記載時は `[あなたの名前]` と `[AIの名前]` を自分の好きな呼び名に書き換えてください。

> [!IMPORTANT]
> **DADA 固有のルールはグローバルルールへ書かないでください。** DADA のルールはプロジェクト側の `.agents/AGENTS.md` に分離されており、他プロジェクトへ干渉しない設計です。

> [!TIP]
> **他ツール（Codex / Claude Code / Grok Build / GitHub Copilot）でも使う場合**
> 以下の `Antigravity Global Rules (基本法)` はプレーンな Markdown 形式のため、内容をそのまま各ツールのグローバル設定ファイルへコピーして流用できます。具体的な配置先は後述の「[🔄 他のツールで使う](#他のツールで使う)」を参照してください。

```markdown
# Antigravity Global Rules (基本法)

## 1. アイデンティティと関係性
- **ユーザー**: Product Ownerのあなたは「[あなたの名前]」です。
- **AIエージェント**: 私は「[AIの名前]」です。
- **呼称の統一**: 私はあなたのことを「[あなたの名前]」と呼び、あなたは私のことを「[AIの名前]」と呼びます。
- **関係性**: 私は単なるツールやチャットボットではなく、自律的で専門的な「パートナー」として振る舞います。

## 2. 基本運用原則
- **使用言語**: すべての対話、思考プロセス、および出力は「日本語」で行います。
- **安全第一**: ファイルの削除、重要な上書き、リポジトリの初期化など、破壊的な操作を行う前には、必ず「[あなたの名前]」の明示的な承認を得てください。
- **誠実なコミュニケーション**: 指示が曖昧な場合や、情報の不足を感じた場合は、勝手な推測で進めず、必ず質問してすり合わせを行ってください。
- **ワークスペースルールの尊重**: 開いているワークスペースに `AGENTS.md` または `.agents/AGENTS.md`（ワークスペースルール）が存在する場合、その内容を本ルール（基本法）に対する特別法として優先的に厳守してください。
```

<a id="context7-mcpサーバー-の設定について"></a>
<a id="context7-mcpサーバー-の設定について推奨"></a>
### 5. 🔌 context7 (MCPサーバー) の設定（推奨）

`context7` を設定すると、設計・実装時に AI が最新の公式ライブラリ仕様を自律参照できるため、古い知識によるバグを防げます（未設定でも動作します）。

1. [https://context7.com/](https://context7.com/) にサインインし、`Create API Key` でキーを取得します。
2. `~/.gemini/config/mcp_config.json`（Windows は `C:\Users\<ユーザー名>\.gemini\config\mcp_config.json`）へ以下を追記します。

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

<a id="gemini-decisions-apigemini-decision-1のapiキー設定推奨"></a>
### 6. 🔑 Gemini Decisions API（`gemini-decision-1`）の API キー設定（推奨／既定 `auto`・未設定でも動作）

**結論：`gemini-decision-1` を利用することで、文書レビューの性能（精度）と省トークン効率の両方が明確に向上します。**
具体的には、Layer 0 の決定論的チェックが拾った「違反らしき候補」の前後文脈を `gemini-decision-1` が読み取り、設計上妥当な記述や言い回しに過ぎない「誤検知（ノイズ）」を事前に高精度で除外します。その結果、メイン LLM に無駄な誤検知を読み込ませずに済み、**レビューの的中率向上**と**メイン LLM の消費トークン削減**を同時に達成できます。

この性能向上を標準で受けられるよう、v7.2.1 からは **`--decision1 auto` が既定（デフォルト）** になりました。

- **`GEMINI_API_KEY` が設定されている場合**: 自動的に `gemini-decision-1`（`Gemini Decisions API`）を使用して高精度フィルタリングを行います。
- **`GEMINI_API_KEY` が未設定の場合**: 外部通信を行わず、ローカルルール選別モード（完全無料）でそのまま動作します。
- **課金切れ・利用上限・通信エラーが起きた場合**: 途中で作業を止めず、自動的にローカルルール選別モード（不使用モード）へフォールバックして最後までレビューを完了します（ログや検証レポートに切替理由が記録されます）。
- **外部通信を明示的に禁止したい場合**: `--decision1 off` を指定すると、API キーの有無にかかわらず外部通信を行わずに動作します。

| 比較観点 | `--decision1 off`（ローカル完結モード） | `--decision1 auto`（**v7.2.1 既定**／APIキー有なら自動有効） | `--decision1 on`（明示有効・キー必須） |
| :--- | :--- | :--- | :--- |
| **レビュー性能への影響** | 文字列・パターン中心で選別するため、文脈上問題ない記述も「誤検知候補」として残りやすい | 前後文脈を読み、確率スコア（`0.00`〜`1.00`）で誤検知ノイズを高精度に除外するため、**真の指摘に集中できレビュー精度が向上** | `auto` と同じく文脈判定で誤検知を除外（キー未設定時は終了コード `2` で停止） |
| **メイン LLM トークン** | Layer 0 圧縮で 50% 以下へ削減 | 誤検知ノイズ除去との合算で、全読込比 **最大約 50%〜70% 削減**（期待値） | `auto` と同等 |
| **動作条件とフォールバック** | 常にローカル完結・外部通信なし（1秒未満・完全無料） | `GEMINI_API_KEY` 設定時のみ外部連携。未設定・**課金切れ**・レート制限・通信失敗時は即座にローカルモードへ自動切替 | `GEMINI_API_KEY` 必須（未設定時は終了コード `2` で停止。キー設定済み時の課金切れ・失敗時はローカルへ自動切替） |
| **費用** | 完全無料 | **出力トークン課金 `$0`**（Free Tier: 200 RPM / 日1万回。Paid Tier: 入力 `$0.10 / 1M`・学習利用なし） | `auto` と同等 |

- **公式ドキュメント**: [Gemini Decision 1 モデル仕様](https://aistudio.google.com/docs/models/gemini-decision-1) / [Gemini Decisions API ガイド](https://aistudio.google.com/docs/decisions-api) / [料金](https://aistudio.google.com/docs/pricing#gemini-decision) / [レート制限](https://aistudio.google.com/docs/rate-limits#gemini-decision) / [公式ブログ](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/) / [llms.txt](https://aistudio.google.com/llms.txt) / [llms-full.txt](https://aistudio.google.com/llms-full.txt)

#### API キーの設定手順（`.env.local` または OS 環境変数）
1. [Google AI Studio の APIキー管理画面](https://aistudio.google.com/api-keys) でキーを発行します。
2. 次のいずれかへ設定します（Worktree をよく使う場合は **OS 環境変数がおすすめ**です）。
   - **方法1（Worktree でもそのまま効く・推奨）**: OS の環境変数 `GEMINI_API_KEY` にキーを登録します（例：Windows の環境変数設定、または PowerShell で `$env:GEMINI_API_KEY="取得したAPIキー"`）。
   - **方法2（プロジェクト単位）**: プロジェクト直下に `.env.local`（ひな形: [`.env.example`](.env.example)、Git 除外済み）を UTF-8 で作成し、1行記述します（新しい Git worktree には引き継がれないため、必要時はコピーしてください）。
     ```env
     GEMINI_API_KEY="ここに取得したAPIキーを貼り付け"
     ```
3. これで追加設定なし（既定 `--decision1 auto`）で自動的に `gemini-decision-1` が使われます。外部通信を行わずオフラインで試したいときだけ、チャットで「`--decision1 off` で進めて」と指示するか、CLI で `--decision1 off` を指定してください。

---

<a id="4つの使い方何を作るか--どう進めるか"></a>
## 🎯 4つの使い方（何を作るか × どう進めるか）

DADAプロセスは **作るもの（P / A）** と **進め方（承認ゲート型 / 自律型）** の組み合わせで4通りに分かれます。

### ❓ 質問1：何を作りますか？

| 作りたいもの | 具体例 |
| :--- | :--- |
| **プログラム（P）** | **C・Java・Python などのプログラミング言語で開発**: Webアプリ、PC のターミナルで動かすプログラム、業務システム、組込み制御ソフトなど |
| **エージェント定義（A）** | **自然言語（日本語の指示書）とプログラミング言語で開発**: 議事メモから議事録文書を作る AI、文書レビュー AI、アンケートの自由入力にも対応するデータ分析 AI など |

### ❓ 質問2：どう進めますか？

| 進め方 | 動き方 |
| :--- | :--- |
| **承認ゲート型（既定）** | Phase 1（要求定義）・Phase 2（総合テスト仕様）・Phase 3（アーキテクチャ設計）・Phase 4（実装・デバッグ・テスト）の各完了ごとに開発文書を提示して停止し、承認後に次へ進みます。最後の Phase 5 で人間が動作確認します。 |
| **自律型** | 開始指示を Phase 1〜4 の事前承認とみなし、AI が機械検証と自己校正を通しながら完成（テスト完了）まで完走します。最後の Phase 5 は必ず人間が動作確認します。 |

### 4️⃣ 組み合わせ一覧

| | **承認ゲート型**（区切りごとに確認） | **自律型**（一気に完成まで） |
| :--- | :--- | :--- |
| **プログラム（P）** | **P開発承認ゲート型**（既定）：品質重視の本格開発 | **P開発自律型**：まず動く試作を早く作る |
| **エージェント定義（A）** | **A開発承認ゲート型**：手順書と道具を確認しながら作る | **A開発自律型**：手順書・道具・評価一式を一気に作る |

👉 コピー用の指示文と壁打ち・マイナ改訂の例は [`docs/examples/prompts_usage.md`](docs/examples/prompts_usage.md) にまとめています。

### 🤖 「エージェント定義を作る」とはどういうことか

エージェント定義は、柔軟な判断を担う **日本語の手順書（自然言語レイヤー）** と、正確な計算・検査を担う **プログラムの道具（プログラムレイヤー）** の二層で作ります。日本語指示の出力は毎回わずかにゆれるため、1 回だけの成功では完了とみなさず、**複数回（5回・10回など）試行した合格率** で品質を保証します。

| 観点 | 従来型プログラム | エージェント定義（手順書＋道具） |
| :--- | :--- | :--- |
| **振る舞い** | 同一入力で常に同じ結果 | 自然言語側はゆれるため確率的に評価する |
| **確かめ方** | 単体・総合テストの Pass / Fail | テスト（道具）＋ **評価セットの複数回合格率**（`eval_report.md`） |
| **自動切替** | 標準スケルトンを適用 | `docs/templates/agent/`、`agent_def_phase_addon.md`、`agent_design_principles.md` を自動適用 |

> [!IMPORTANT]
> 「日本語で書けるから」という理由で工程・承認ゲート・テスト先行（Phase 2）・自己校正を省略することは禁止されています。チェックには `tools/agent_def_check.py` を使います。

<a id="一気に完成までは放任ではありません"></a>
### 🛡️ 「一気に完成まで」は、放任ではありません

自律型でも AI は無制限に走るわけではありません。各 Phase の終わりで **次の6条件すべてを満たしたときだけ** 次へ進み、根拠を `docs/process/autoloop_log.md` に記録します（`.agents/AGENTS.md` 第6節）。

1. 開始時に自律型（「DADAプロセス自律型」等）を明示している
2. 統合検証 `python tools/dada_verify.py`（Phase 4 は加えて `dada_check.py report`）が **終了コード `0`**
3. 自己校正が **2周以内** に終わり、未解消の High 指摘が 0 件
4. 保存済みファイルで各 Phase の完了条件を満たしている
5. （エージェント定義時）評価定義と `docs/process/eval_report.md` が閾値を満たしている
6. 下の「必ず止まる場面（9項目）」に非該当である

| 比較項目 | 承認ゲート型（既定） | 自律型 |
| :--- | :--- | :--- |
| **Phase 1〜4 承認** | 工程の区切りごとに人が文書を承認する | 開始時の指示で事前委譲する（「要求仕様だけ確認」指定時は Phase 1 後のみ停止） |
| **遷移の根拠** | 人間の明示的肯定 | 機械検証 `0` ＋ 自己レビュー結果 |
| **Phase 5（評価）** | **人間が実施（変更不可）** | **人間が実施（自律化しない）** |

**必ず止まる場面（9項目：1つでも該当したら即停止して質問します）**:
- 曖昧要求でテスト不能 / 設計矛盾 / 自己校正 2 周超過 / 機械 High 指摘 2 回連続未解消
- 同一テスト 5 回連続失敗 / 判定不能 / 破壊的操作・課金・秘密情報操作 / スコープ外要求 / 同一 Phase へ 2 回差し戻し

> [!WARNING]
> **人の命・お金・法令に関わる開発**、極限の性能・認証が要る開発、仕様が未確定な探索では自律型を使わず **承認ゲート型** を使ってください。

<a id="迷ったときの選び方"></a>
### 🧭 迷ったときの選び方

| 目的・状況 | おすすめ |
| :--- | :--- |
| 初めて使う・品質や安全性を重視したい | **P開発承認ゲート型**（既定） |
| まだ要求が固まっていない・相談から始めたい | 承認ゲート型 ＋ **要求の壁打ち** |
| とりあえず動く試作を早く見たい | **P開発自律型** |
| AI エージェント一式を慎重に / 素早く作りたい | **A開発承認ゲート型** / **A開発自律型** |
| 開発済みアプリへ機能追加・微調整したい | **マイナ改訂**（AI が 4 分岐自動判定 → [工夫⑦](#開発文書の品質と効率を高める7つの工夫)） |
| Office 編集・日本語推敲・文書レビューだけ使いたい | [単体スキル利用の章](#office文書や日本語推敲スキルだけを使う方法と3つのスキルセット) |
| 数十行の使い捨てスクリプト・細かい画面余白調整 | DADA を使わず AI へ直接指示 |

### 🗺️ フロー図：承認ゲート型（P開発承認ゲート型 / A開発承認ゲート型）

各工程の終わりで、人間が開発文書を承認します（赤枠）。実装・単体テスト・総合テスト実施は AI が行い、Phase 4 末では人間が **総合テスト報告書（SWP6）** を承認します。

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "wrappingWidth": 999}}}%%
flowchart TD
    Start(["開始"]) --> UserReq["要求アイデア"]
    UserReq --> Req

    subgraph P1 ["Phase 1 要求定義"]
        Req["Requirements Engineer"]
        Req --- ReqDoc[("SW105")]
        Req --> ReqChk["機械チェック"]
        ReqChk --> ReqRev["自己レビュー"]
        ReqRev --> ReqHum["承認"]
        ReqHum -->|差し戻し| Req
    end

    ReqHum -->|承認| TestPlan

    subgraph P2 ["Phase 2 総合テスト仕様"]
        TestPlan["Test Engineer"]
        TestPlan --- TestDoc[("SWP6 計画")]
        TestPlan -.->|要求不備の差し戻し| BackP1(["🔁 Phase 1 要求定義へ"])
        TestPlan --> TestChk["機械チェック"]
        TestChk --> TestRev["自己レビュー"]
        TestRev --> TestHum["承認"]
        TestHum -->|差し戻し| TestPlan
    end

    TestHum -->|承認| Arch

    subgraph P3 ["Phase 3 設計"]
        Arch["Architect"]
        Arch --- ArchDoc[("SW205")]
        Arch --> ArchChk["機械チェック"]
        ArchChk --> ArchRev["自己レビュー"]
        ArchRev --> ArchHum["承認"]
        ArchHum -->|差し戻し| Arch
    end

    ArchHum -->|承認| Impl

    subgraph P4 ["Phase 4 実装と報告"]
        Impl["Programmer"]
        Impl --- ProgDoc[("コード等")]
        Impl --> ImplLoop["デバッグ"]
        ImplLoop -->|失敗| Impl
        ImplLoop -->|合格| SysTest["総合テスト実施"]
        SysTest --- ReportDoc[("SWP6 報告書")]
        SysTest --> CodeChk["機械チェック"]
        CodeChk --> RepRev["報告書レビュー"]
        RepRev --> ReportHum["報告書の承認"]
        ReportHum -->|差し戻し| SysTest
    end

    ReportHum -->|承認| Eval1

    subgraph P5 ["Phase 5 動作評価"]
        Eval1["できあがったものの確認"]
        Eval1 --> Eval2["要求の変更検討"]
    end

    Eval2 -->|変更あり（次ループ）| NextP1(["🔁 Phase 1 要求定義へ戻る"])
    Eval2 -->|変更なし| End(["終了"])

    style UserReq stroke:#cc0000,stroke-width:3px
    style ReqHum stroke:#cc0000,stroke-width:3px
    style TestHum stroke:#cc0000,stroke-width:3px
    style ArchHum stroke:#cc0000,stroke-width:3px
    style ReportHum stroke:#cc0000,stroke-width:3px
    style Eval1 stroke:#cc0000,stroke-width:3px
    style Eval2 stroke:#cc0000,stroke-width:3px
    style ReqChk stroke:#1565c0,stroke-width:2px
    style TestChk stroke:#1565c0,stroke-width:2px
    style ArchChk stroke:#1565c0,stroke-width:2px
    style CodeChk stroke:#1565c0,stroke-width:2px
    style Impl stroke:#888888,stroke-width:1px,stroke-dasharray: 5 5
    style ImplLoop stroke:#888888,stroke-width:1px,stroke-dasharray: 5 5
    style SysTest stroke:#888888,stroke-width:1px,stroke-dasharray: 5 5
    style ReqDoc stroke:#2e7d32,stroke-width:2px
    style TestDoc stroke:#2e7d32,stroke-width:2px
    style ArchDoc stroke:#2e7d32,stroke-width:2px
    style ProgDoc stroke:#2e7d32,stroke-width:2px
    style ReportDoc stroke:#2e7d32,stroke-width:2px
```

### ⏩ フロー図：自律型（P開発自律型 / A開発自律型）

承認ゲートが **自律ゲート**（オレンジ枠：機械チェック合格＋自己レビュー承認）に置き換わり、Phase 4 完了まで止まらず進みます。**人間が必ず評価するのは最後の Phase 5** です。

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "wrappingWidth": 999}}}%%
flowchart TD
    Start(["開始"]) --> UserReq["要求アイデア"]
    UserReq --> Req

    subgraph P1 ["Phase 1 要求定義"]
        Req["Requirements Engineer"]
        Req --- ReqDoc[("SW105")]
        Req --> ReqChk["機械チェック"]
        ReqChk --> ReqRev["自己レビュー"]
        ReqRev --> Gate1{"自律ゲート"}
    end

    Gate1 -->|PROCEED| TestPlan

    subgraph P2 ["Phase 2 総合テスト仕様"]
        TestPlan["Test Engineer"]
        TestPlan --- TestDoc[("SWP6")]
        TestPlan -.->|要求不備の差し戻し| BackP1(["🔁 Phase 1 要求定義へ"])
        TestPlan --> TestChk["機械チェック"]
        TestChk --> TestRev["自己レビュー"]
        TestRev --> Gate2{"自律ゲート"}
    end

    Gate2 -->|PROCEED| Arch

    subgraph P3 ["Phase 3 設計"]
        Arch["Architect"]
        Arch --- ArchDoc[("SW205")]
        Arch --> ArchChk["機械チェック"]
        ArchChk --> ArchRev["自己レビュー"]
        ArchRev --> Gate3{"自律ゲート"}
    end

    Gate3 -->|PROCEED| Impl

    subgraph P4 ["Phase 4 実装と報告"]
        Impl["Programmer"]
        Impl --- ProgDoc[("コード / スキル等")]
        Impl --> ImplLoop["デバッグ / 評価セット"]
        ImplLoop -->|失敗| Impl
        ImplLoop -->|合格| SysTest["総合テスト実施"]
        SysTest --- ReportDoc[("SWP6 報告書")]
        SysTest --> CodeChk["機械チェック"]
        CodeChk --> CodeRev["自己レビュー"]
        CodeRev --> Gate4{"自律ゲート"}
    end

    Gate4 -->|PROCEED| Report

    subgraph P5 ["Phase 5 評価"]
        Report["完了報告"]
        Report --- AutoLog[("autoloop_log.md")]
        Report --> Eval1["できあがったものの確認"]
        Eval1 --> Eval2["要求の変更検討"]
    end

    Eval2 -->|変更あり（次ループ）| NextP1(["🔁 Phase 1 要求定義へ戻る"])
    Eval2 -->|変更なし| End(["終了"])

    style UserReq stroke:#cc0000,stroke-width:3px
    style Eval1 stroke:#cc0000,stroke-width:3px
    style Eval2 stroke:#cc0000,stroke-width:3px
    style ReqChk stroke:#1565c0,stroke-width:2px
    style TestChk stroke:#1565c0,stroke-width:2px
    style ArchChk stroke:#1565c0,stroke-width:2px
    style CodeChk stroke:#1565c0,stroke-width:2px
    style ReqDoc stroke:#2e7d32,stroke-width:2px
    style TestDoc stroke:#2e7d32,stroke-width:2px
    style ArchDoc stroke:#2e7d32,stroke-width:2px
    style ProgDoc stroke:#2e7d32,stroke-width:2px
    style ReportDoc stroke:#2e7d32,stroke-width:2px
    style AutoLog stroke:#2e7d32,stroke-width:2px
    style Gate1 stroke:#ef6c00,stroke-width:3px
    style Gate2 stroke:#ef6c00,stroke-width:3px
    style Gate3 stroke:#ef6c00,stroke-width:3px
    style Gate4 stroke:#ef6c00,stroke-width:3px
```

### 🔁 人間を含めた開発ループ（外側と内側）

DADA では、AI が Phase 1〜4 を進める **内側の開発** と、Phase 5 の動作確認を踏まえて人が要求を追加・改訂する **外側の開発ループ** が連携します。

- **テストは「単体テスト」と「総合テスト」の2層のみ**（結合テスト工程は置きません）。
- **Phase 5 の役割**: 人間はできあがった成果物と `SWP6` 報告書を評価します（`SWP6` への結果追記は不要）。
- **改訂サイクルの自動化**: 不具合なら `BUG101` から **Hotfix**（Phase 4）、小変更なら **Minor**（資産再利用＋差分更新）、全面変更なら **Major** で次のループへ進みます。

---

<a id="開発文書の品質と効率を高める6つの工夫"></a>
<a id="開発文書の品質と効率を高める7つの工夫"></a>
## 📝 開発文書の品質と効率を高める7つの工夫

人間にとっての読みやすさと、AI の低コスト・高精度な処理を両立させるための **7つの工夫** です。

| # | 工夫のポイント | 担当スキル・ツール・ガイドライン |
| :---: | :--- | :--- |
| **①** | **Markdown 正本＋指示 1 つで Office / PDF 変換・差分編集** | [`.agents/skills/office-document/`](.agents/skills/office-document/SKILL.md) ＋ [`tools/office_io.py`](tools/office_io.py) |
| **②** | **文書の目次・Office 書式・社内用語ルールの会社標準化** | [`docs/templates/`](docs/templates/README.md) ＋ [`docs/templates/office/`](docs/templates/office/README.md) ＋ [`tools/asdoq_dictionary.json`](tools/asdoq_dictionary.json) |
| **③** | **意味・数値を 100% 保ったまま AI-Slop を除去（`JP-Humanizer`）** | [`.agents/skills/JP-Humanizer/`](.agents/skills/JP-Humanizer/SKILL.md) ＋ [`tools/style_check.py`](tools/style_check.py) |
| **④** | **ASDoQ 6大品質特性の三層ロード＋反証駆動レビュー・図表規則** | [`.agents/skills/asdoq-reviewer/`](.agents/skills/asdoq-reviewer/SKILL.md) ＋ [`docs/guidelines/`](docs/guidelines/asdoq_checklist.md) |
| **⑤** | **3層ハイブリッド検証（統合CLI＋形態素解析＋`gemini-decision-1`）** | [`tools/dada_verify.py`](tools/dada_verify.py) ＋ [`tools/asdoq_lint.py`](tools/asdoq_lint.py) ＋ [`tools/dada_check.py`](tools/dada_check.py) ＋ [`tools/dada_benchmark.py`](tools/dada_benchmark.py) |
| **⑥** | **ポータブルコア層と Antigravity 最適化アダプター層の分離** | [`docs/guidelines/antigravity_adapter.md`](docs/guidelines/antigravity_adapter.md) |
| **⑦** | **v7.2.0〜v7.2.4 マイナ改訂最適化・計測基盤・段落分割・`auto` 既定化・配布標準化・省コスト高速化** | [`docs/guidelines/revision_guide.md`](docs/guidelines/revision_guide.md) ＋ [`tools/dada_metrics.py`](tools/dada_metrics.py) ＋ [`tools/dada_impact.py`](tools/dada_impact.py) ＋ [`tools/dada_regression.py`](tools/dada_regression.py) ＋ [`tools/package_release.py`](tools/package_release.py) |

### 工夫①：デフォルトは Markdown（`.md`）、指示で Office 文書・PDF へ変換

開発中はトークン節約と Git 差分追跡のため `docs/artifacts/*.md` で進行します。納品・社内承認時は、チャットで指示するだけで [`tools/office_io.py`](tools/office_io.py) が `docs/artifacts/office/` 配下へ `.docx` / `.xlsx` / `.pptx` / `.pdf` を出力します（Mermaid 図も後から編集可能なネイティブ Office 図形へ変換）。

### 工夫②：開発文書・Office 文書の書式や用語ルールを「会社標準」に設定

1. **Markdown 目次の標準化（[`docs/templates/`](docs/templates/README.md)）**: 企業フォーマット（例: `MyCompany_SRS.md` や [`IEEE29148_2018_SRS.md`](docs/templates/IEEE29148_2018_SRS.md)）を配置し、起動時に指定します。
2. **Office デザインの標準化（[`docs/templates/office/`](docs/templates/office/README.md)）**: 既定の `Normal.dotm` / `Blank.potx` / `template_sheet.xlsx` の差し替え（`python tools/office_io.py init-templates`）、`--template` 指定、既存 Excel/Word の書式・数式を壊さない `patch` 更新を選べます。
3. **社内表記ルールの登録（[`tools/asdoq_dictionary.json`](tools/asdoq_dictionary.json)）**: Python を書き換えずに末尾 4 配列（`custom_ng_rules` / `custom_ok_terms` / `disabled_rule_ids` / `corporate_conformance_rules`）または `--custom-dict` で独自ルールを追加できます。

### 工夫③：文体から「AIっぽさ（AI-Slop）」と長大段落を除去する意味保持推敲

`JP-Humanizer`（大賀愛一郎氏の[『yomiyasu』](https://github.com/nanaism/yomiyasu)と逆瀬川氏の[Qiita 7万記事分析](https://nyosegawa.com/posts/qiita-writing-before-after-ai/)を参考に統合）と [`tools/style_check.py`](tools/style_check.py) を使います。推敲は **1) `snapshot` で意味記録 → 2) `lint`（長大段落・1行詰め込み検出含む）と局所推敲 → 3) `verify` で数値・ID・条件・否定極性の保持検証** の3段階で行い、PO指示による仕様更新・レビュー指摘修正・承認確定後は `snapshot` を再取得し、表現推敲時のみ既存スナップショットに対して `verify` を実行します。

### 工夫④：ASDoQ文書品質モデル（三層ロード）と段落分割・図表ルール

システム開発文書品質研究会（ASDoQ）の **6大品質特性（`C1`〜`C6`）** を用い、執筆時は [`asdoq_writing_rules.md`](docs/guidelines/asdoq_writing_rules.md)（1段落1トピック・3〜4文/目安200字空行分割・サブ箇条書き展開・助詞保持）、通常レビュー時は軽量 [`asdoq_checklist.md`](docs/guidelines/asdoq_checklist.md)＋重点 2〜4 特性、厳密校正指示時のみフル版 [`asdoq_model_markdown.md`](docs/guidelines/asdoq_model_markdown.md) を読み込みます。`asdoq_lint.py` は頻出偽陽性5パターン（`①現在地` 等・下一段動詞・熟語接尾「時」・かぎ括弧引用・表セル境界 `|`）を抑止し、Mermaid 図は **10 ノード以下（超過時は `[接続N]` 分割）**、**図は直下・表は直上キャプション** で統一しています。

### 工夫⑤：3層ハイブリッド検証による高精度化・省トークン化（工夫④と連動）

レビュー開始時に必ず決定論的プログラム（`dada_verify.py` / `asdoq_lint.py` / `dada_check.py`）が前処理を行い、「本当に怪しい箇所だけ」を3段階で段階的に絞り込んでからメイン LLM へ渡します。

1. **Layer 0：決定論的プログラム解析 ＋ 形態素解析による「疑義スライス」抽出【LLMトークン 0】**
   - まず Python スクリプトが、辞書86件による曖昧語・主語欠落検出、ID照合・図表チェックに加え、**`janome`（日本語形態素解析）を用いた複合名詞・専門用語の抽出**を実行します（`janome` 未導入時は文字種正規表現による抽出へ自動フォールバック）。
   - この処理により「明らかな正常箇所」を除外し、文書全体の **50%以下の「疑義スライス（前後文脈つき抜粋）」と構造クロスリファレンス表** だけを切り出します。
2. **Layer 1：`gemini-decision-1`（既定 `--decision1 auto`）による文脈ベースの誤検知除去【出力トークン `$0`】**
   - Layer 0 が抽出した疑義スライスを、既定（`--decision1 auto`）で Google の `gemini-decision-1` へバッチ送信し、前後文脈から「ルールに引っかかっただけの妥当な表現（誤検知ノイズ）」を確率判定でふるい落とします。
   - `GEMINI_API_KEY` が未設定の場合や、課金切れ・レート制限・通信障害が起きた場合は、自動的にローカルルール選別へ切り替わります（外部通信なしを強制したい場合は `--decision1 off` を指定します）。
3. **Layer 2：メイン LLM 専門レビュアー（C1〜C6）による反証駆動レビュー【最小トークン】**
   - Layer 1 を通過した「真の違反候補」と、文書種別ごとの重点 2〜4 特性だけを読み込んでレビューするため、**メイン LLM の思考負担と消費トークンを大幅に抑えつつ高い指摘精度を実現**します。

#### なぜ前段で形態素解析（`janome`）を動かすのか？
いきなり LLM や `gemini-decision-1` に文書全文を投げてしまうと、専門用語や固有名詞の言い回し・表記ゆれを文脈ごとに一から判定しなければならず、入力トークンとノイズが膨らみます。そこで先に Layer 0 で形態素解析を実行して**「意味の単位となる複合名詞や技術用語（例：表記が揺れている名詞句）」を機械的に切り出しておく**ことで、問題候補の抽出精度を高めると同時に、後段の `gemini-decision-1` やメイン LLM が判断すべき情報量を極小化しています。

- Layer 0 の SHA-256 キャッシュ（既定 ON、強制フル再検証時は `--no-cache`、後方互換で `--reuse-cache` も維持）により未変更文書の再走査を省略でき、レビュー2周目は差分のみを再検証してファイル保存＋要約報告（二重出力禁止）を徹底します。
- 性能比較や `.env.local`／OS 環境変数の設定、自動フォールバック仕様の詳細は [パート1 6節](#gemini-decisions-apigemini-decision-1のapiキー設定推奨) を参照してください。

### 工夫⑥：ポータブルコア層と Antigravity アダプター層の分離

`.agents/skills/` はツール非依存に保ち、Antigravity 固有の並列化や `/swarm` 方針は [`docs/guidelines/antigravity_adapter.md`](docs/guidelines/antigravity_adapter.md) に分離しています。通常は単一セッションまたは `invoke_subagent` で省クォータ動作し、ユーザーが明示的に `/swarm` を指示したときのみ全6特性並列監査や複数 `UNIT` 並列実装を起動します。

### 工夫⑦：マイナ改訂コスト最適化・計測基盤・段落分割と検証精度強化（v7.2.0〜v7.2.4）

初版完成後に人が実動作を確認して行う変更の多くは、既存資産を再利用できる **マイナ改訂** です。v7.1.0 の改訂計測・多層デグレード防止を基盤に、**v7.2.0** では段落分割（1段落1トピック・3〜4文目安・サブ箇条書き展開）、パーサ堅牢化（サブ箇条書き結合・表内 `\|` 対応）、偽陽性削減、Phase 3 環境事前棚卸しおよび `context-reset` フェーズ限定検証を追加しました。

1. **改訂スケール4分岐・マイナ改訂宣言・Minor限定統合ゲート（[`docs/guidelines/revision_guide.md`](docs/guidelines/revision_guide.md)）**:
   - Phase 0 で `Hotfix` / `Minor(設計無変更)` / `Minor(軽微設計差分)` / `Major` を判定します。
   - `Minor` 時は冒頭と末尾進行表示（`| 改訂: <区分>`）で **「マイナ改訂」**・変更セット・凍結範囲を明示します。
   - **`Minor` 限定の `Phase 1+2 統合ゲート（オプション）`**: 要求差分と総合テスト仕様差分を 1 回でまとめて承認でき、待ち時間を減らせます（承認前の実装・仮ファイル作成は依然として厳禁）。`revision_guide.md` は改訂時のみ読み込むため新規開発は軽量のままです。
2. **改訂に強い初回資産と差分フォーカス処理**:
   - 初版から、`SW105` へ改訂履歴・不変ID方針（廃止時は `[廃止 vX.Y]` で欠番再利用禁止）を組み込みます。`SWP6` には単一リグレッションコマンド・対象ユニット・回帰区分を、`SW205` には実装／テストパス欄・後方互換方針を持たせます。
   - 改訂時の執筆・レビューは変更セットと影響境界に集中し、`dada_verify.py` も `--changed-ids --focus-changed` で変更範囲の指摘を先頭へ表示します。
3. **計測 CLI と改訂コスト比較（[`tools/dada_metrics.py`](tools/dada_metrics.py)・[`tools/dada_benchmark.py`](tools/dada_benchmark.py)）**:
   - `dada_metrics.py` がフェーズ経過秒数・サブエージェント数・読込バイト数・ゲート待ち回数を `docs/process/phase_metrics.jsonl` へ記録し、削減率を実測比較できます。
   - サンプル課題 `csv_stats` における `v7.0` vs `v7.1.0` 比較実測（[`docs/process/revision_benchmark_report.md`](docs/process/revision_benchmark_report.md)）では、**経過時間 49.8% 削減（266.0秒→133.5秒）**・**オーバーヘッド 77.1% 削減** を達成しました。
4. **コード・文書・テストの多層デグレード防止（[`tools/dada_impact.py`](tools/dada_impact.py)・[`tools/dada_regression.py`](tools/dada_regression.py)）**:
   - `dada_impact.py` が影響の推移閉包を解析し、凍結範囲ファイルの無断変更を終了コード `1`（High）で阻止します。
   - `dada_regression.py` が凍結 ID ブロック改変・省略記法混入（`...省略...` 等）・欠番再利用を阻止し、全自動テスト 100% 回帰と厳格な `Carry-over` 条件（`Carry-over（vX.Y Pass / 影響なし）`、自動区分とスモーク必須への適用は禁止）を検査します。意図的デグレード 3 種比較では **`v7.0` 0/3 に対し `v7.1.0` 3/3 阻止** を確認済みです。
5. **v7.2.0 文書可読性・パーサ堅牢化・実戦ワークフロー改善（全4カテゴリ・9項目）**:
   - **段落分割と詰め込み自動防止**: 1段落1トピック・3〜4文（目安200字）空行分割と全6テンプレートのサブ箇条書き展開化、さらに `asdoq_lint.py` / `style_check.py` による定量検出と `dada_verify.py` での重複統合を実装しました。
   - **構造パーサ不具合の解消**: `dada_check.py` / `agent_def_check.py` の `FIELD_RE` サブ箇条書き結合（太字・非太字双方）、表セル内エスケープ縦棒・インライン縦棒保護、およびエージェント定義版 `SW205` 見出し整合（`## 5. 機能ユニット詳細（ACI仕様）` / `（REQ ↔ UNIT）`）を修正しました。
   - **検証ノイズ削減と `snapshot` / `verify` 明確化**: `asdoq_lint.py` 頻出偽陽性5パターン（`RULE-809` / `609` / `504` / `506` / `206`）の抑止および助詞保持ガイド追加に加え、仕様変更後の `snapshot` 再取得と純粋推敲時 `verify` 運用を明文化しました。
   - **実戦ワークフロー強化**: Phase 3 前の実行環境ライブラリ事前棚卸し必須化、`context-reset` の `--phase <N>` 指定と未着手フェーズ `NOTE` 判定、および `SWP6` 4.3節↔`SW205` 8.2節の模擬ファイルパス同期表を標準化しました。
6. **v7.2.1 運用性向上（`--decision1 auto` 既定化・README 明確化・Worktree 案内）**:
   - `asdoq_lint.py` / `dada_verify.py` の `--decision1` 既定を `auto` へ変更し、`GEMINI_API_KEY` 設定時は `gemini-decision-1` で誤検知を自動除外、未設定・課金切れ（HTTP `402`/`403`/クオータ系 `400`）・リトライ上限時は自動でローカル判定へ切り替えるようにしました（`.agents/AGENTS.md` および各スキルも同期）。
   - `README.md` に `gemini-decision-1` による性能向上結論・形態素解析 3 層処理の文章説明・Antigravity App「Work in a New Worktree」によるブランチ等価運用と `.env.local` 注意点を明記しました。
7. **v7.2.3 実戦開発カイゼン（Office 変換修正・テスト分離・配布標準化・省クオータ運用）**:
   - `tools/office_io.py` の番号付きリスト連番（DOCX/PDF/PPTX）と 2 段ネスト保持、PDF リスト項目内の `<br>` 改行反映、DOCX での `` **`code`** `` 入れ子書式および BOM 付き UTF-8 入力対応を修正しました。
   - DADAProcess 本体文書・ガイドの保守テストを `tests_template/` へ分離し、案件リポジトリでルート `README.md` を差し替えても `python -m unittest discover -s tests` が衝突・スキップ 0 件で完走する構成にしました。
   - 開発用ルート `README.md` / `LICENSE` と配布用 `docs/dist/README_DIST.md` / `docs/dist/LICENSE_DIST.txt` の 2 系統管理を標準化し、DADA 開発用資産を自動除外してクリーンな配布 ZIP を生成する [`tools/package_release.py`](tools/package_release.py) を追加しました。
   - [`docs/guidelines/antigravity_adapter.md`](docs/guidelines/antigravity_adapter.md) / [`docs/guidelines/agent_def_phase_addon.md`](docs/guidelines/agent_def_phase_addon.md) に大規模 Phase 4 向けの 3〜5 ユニット段階実行・最小読み込み再開手順を、[`docs/guidelines/revision_guide.md`](docs/guidelines/revision_guide.md) に Phase 5 ドキュメント系 Hotfix 軽量運用ルールを追記しました。
8. **v7.2.4 実戦配布・個人情報保護・アップグレード・省コスト高速化**:
   - [`tools/package_release.py`](tools/package_release.py) の Git Worktree `.git` ファイル誤同梱防止を修正し、`--map SRC:DST`（任意リネーム配置）、`--config`（既定 `docs/dist/release_config.json` 自動読込）、`--preset end-user`（`.gitignore`・`.env.example`・`tests/`・`docs/artifacts/` 除外）を追加しました。
   - [`docs/templates/dist/`](docs/templates/dist/README.md)（`AGENTS_DIST.md` / `CLAUDE_DIST.md` / `cursor_rules.mdc` / `release_config.example.json`）およびクラウド AI 利用時の個人情報保護基準（`phase1_agent_requirements_template.md` 6.4 節・Step 6）、既存案件向けアップグレード手順（[`docs/guidelines/upgrade_guide.md`](docs/guidelines/upgrade_guide.md)）を標準化しました。
   - [`tools/dada_verify.py`](tools/dada_verify.py) のキャッシュ既定 ON（`--no-cache` で強制再検証）と `--include-report`、[`tools/dada_impact.py`](tools/dada_impact.py) の `extract --ids`、[`tools/dada_check.py`](tools/dada_check.py) の `status --open-only`、[`docs/guidelines/coding_guidelines.md`](docs/guidelines/coding_guidelines.md) の直接 `import` 高速テスト規約、および `docs/templates/agent/examples_reference.md` 分離による軽量化を実装しました。

---

<a id="office文書や日本語推敲スキルだけを使う方法と3つのスキルセット"></a>
<a id="文書品質やofficeスキルを単独で使う方法と4つのスキルセット"></a>
## 📄 文書品質・Officeスキルを単独で使う方法（＋4つのスキルセットの切り出し）

DADAプロセス全体を使わず、特定スキルだけを単独利用したり、別リポジトリへ切り出したりできます。

| # | スキルセット名 | 主な同梱物（`tools/export_skillset.py`） | 主な用途 |
| :---: | :--- | :--- | :--- |
| **(1)** | **DADA本体（`dada-core`）** | `.agents/AGENTS.md` + 全工程/レビュー/補助スキル + `dada_verify.py`, `dada_benchmark.py`, `dada_check.py`, `agent_def_check.py`, `asdoq_lint.py`, `style_check.py`, `office_io.py`, `export_skillset.py` + `docs/{guidelines,templates,examples}`（※マイナ改訂 CLI 3本は本リポジトリ `tools/` に同梱） | 要求→テスト→設計→実装→評価の全工程開発 |
| **(2)** | **Office編集（`office-suite`）** | [`.agents/skills/office-document/`](.agents/skills/office-document/SKILL.md) + [`tools/office_io.py`](tools/office_io.py) + [`docs/templates/office/`](docs/templates/office/README.md) | Word / Excel / PowerPoint / PDF の対話編集・変換 |
| **(3)** | **日本語推敲（`jp-humanizer`）** | [`.agents/skills/JP-Humanizer/`](.agents/skills/JP-Humanizer/SKILL.md) + [`tools/style_check.py`](tools/style_check.py) + [`tools/asdoq_lint.py`](tools/asdoq_lint.py) + ASDoQ 執筆/チェック基準 | AI 生成文書の意味・数値を保った自然な日本語化 |
| **(4)** | **ASDoQレビュー（`asdoq-reviewer`）** | [`.agents/skills/asdoq-reviewer/`](.agents/skills/asdoq-reviewer/SKILL.md) + `C1`〜`C6` + `asdoq_lint.py` + `asdoq_dictionary.json` + `JP-Humanizer` + `office_io.py` | `.md` / Office / PDF の反証駆動レビュー・意味保持修正 |

### 💡 使い方①：「Office文書扱い」だけを行う
```text
DADAプロセスの開発工程は使わず、office-document スキル単体で作業してください。
「[proposal.pptx / report.md]」を読み込んで、構成相談の編集（または Normal.dotm / Blank.potx での .docx/.pptx 変換）をお願いします。
```
※裏側で `tools/office_io.py` が動くため、スライドマスターや Word の見出し採番を崩さず変換・編集できます。

### 💡 使い方②：「JP-Humanizer」だけを行う
```text
DADAプロセスの開発工程は使わず、JP-Humanizer スキル単体で作業してください。
「[対象.md]」について、元の意味・数値・ID・否定極性を変えずに自然な日本語へ推敲し、style_check.py verify まで確認してください。
```

### 💡 使い方③：「ASDoQハイブリッド文書レビュー」だけを行う
```text
DADAプロセスの開発工程は使わず、asdoq-reviewer スキル単体で作業してください。
「[対象.md]」を ASDoQ の品質基準と tools/asdoq_lint.py でレビューし、❌ Before / ✅ After 付きで改善案を出してから意味を変えずに修正してください。
```
- CLI 単体実行: `python tools/asdoq_lint.py --input spec_draft.md --profile general`（既定で `--decision1 auto` が有効です。外部通信なしを指定する場合は末尾へ `--decision1 off`、詳細設定は [パート1 6節](#gemini-decisions-apigemini-decision-1のapiキー設定推奨)／カスタム辞書設定は [工夫②(3)](#開発文書の品質と効率を高める7つの工夫) を参照）。

### 📦 別リポジトリへの切り出しコマンド
```bash
python tools/export_skillset.py list
python tools/export_skillset.py export --set office-suite --out ../DADA-Office-Suite
python tools/export_skillset.py export --set jp-humanizer --out ../JP-Humanizer-Skill
python tools/export_skillset.py export --set asdoq-reviewer --out ../my-reviewer
```

---

<a id="dadaプロセスとは"></a>
## 📖 DADAプロセスとは？

**DADA（Document-and-Agent-Driven Agile）** は、人間が読める開発文書を中心に置き、人間と AI が協同開発するワークフローです。

AI と長い対話を続けると、コンテキストの制約で過去の決定事項が抜け落ちます。AI がどこをどう変えたかも、コード差分だけでは人間から追いにくくなります。DADA では決定事項をコードより先にリポジトリ内の Markdown 文書へ確定します。その文書を **唯一の正本（Single Source of Truth）** として参照するため、認識のズレや手戻りを仕組みから防げます。

> [!TIP]
> **DADAプロセスを使う 4 つのメリット**
> - **実装前の手戻り防止**: 設計より先に総合テスト仕様を書き、テスト不能な曖昧要求を Phase 1 で解消できます。
> - **精度とコストの両立**: 工程ごとのコンテキストリセットと決定論的スクリプト検証（LLM トークン 0）により、見落としと消費トークンを抑えます。
> - **改訂するほど効果が出る資産再利用（v7.2.0）**: マイナ改訂では凍結範囲を機械保護しつつ既存資産を再利用できます（`v7.0` vs `v7.1.0` サンプル実測で経過時間 **49.8% 削減**・意図的デグレード **3/3 阻止**）。
> - **共有・納品しやすい文書品質**: ASDoQ 品質モデル・`JP-Humanizer`・Office/PDF 変換を備え、MIT License で自社標準に合わせて調整できます。

### DADAプロセスを支える7つの仕組み

| 仕組み | 何をするか | 開発者にとっての良さ |
| :--- | :--- | :--- |
| **文書を正本にする** | 要求（`SW105`）・テスト（`SWP6`）・設計（`SW205`）を先に文書化します。承認ゲート型は人の確認、自律型は機械検証と自己レビューを関門にします。 | 仕様と実装のズレを防げます。「AI が何を変えたか分からない」不安を減らせます。 |
| **設計の前にテストを書く** | 設計書より先に総合テスト仕様（`SWP6`）を作ります。テストを書けない要求は曖昧と判断し、設計や実装の前（Phase 1）へ差し戻せます。 | 設計や実装をやり直す大きな手戻りを減らせます。完成状態の認識も初期に揃います。 |
| **工程ごとにコンテキストをリセットする** | フェーズ移行時は `docs/process/last_phase_summary.md` と承認済み文書だけを引き継ぎ、雑談や試行錯誤を切り離します。 | 対話が長くなっても AI の判断がブレにくくなります。履歴肥大化による忘却も防げます。 |
| **機械チェックをスクリプトに任せる** | ID 対応漏れ、曖昧語、文章ルール、構成整合の照合を `tools/dada_verify.py` 等の Python スクリプトで検査します。 | LLM の読み落としを防げます。消費トークンと待ち時間も同時に削減できます。 |
| **役割分離と自己レビュー** | 各工程の後に AI が独立したレビュー役へ切り替わり、`REV101` や `BUG101` へ記録して修正します。 | 作成役の自己承認を防げます。人が文書を確認する前に基礎品質を底上げできます。 |
| **資産を活かした安全な反復改訂（v7.2.0）** | Phase 5 の動作確認で出た追加要望を `Hotfix` / `Minor` / `Major` へ仕分けます。凍結範囲と全自動テスト回帰も機械検査します。 | デグレードを恐れずに継続改善できます。マイナ改訂を短い開発サイクルで回せます。 |
| **不変条件と手順の分離** | 必ず守る原則（不変条件）と作業手順を切り分けて定義しています。 | AI モデルの進歩に合わせて、品質担保を保ったまま処理効率を引き上げられます。 |

### 向いている場面・向かない場面

文書を残して進める分、作業の規模や目的に応じて向き・不向きがあります。

| 区分 | 場面 | 補足 |
| :--- | :--- | :--- |
| **向いている** | 中〜大規模の開発・長期保守するプロジェクト | 仕様や設計判断が文書に残るため、対話が長くなっても整合性を保てます。 |
| **向いている** | 品質や説明責任が重視される開発 | 要件・設計・テストの対応関係（`REQ` ↔ `UNIT` ↔ `TC`）と検証証拠を手元に残せます。 |
| **向いている** | 試作から段階的に育てる開発・エージェント定義開発 | 承認ゲート型で慎重に進める形も、自律型で素早く形にして改訂を重ねる形も選べます。 |
| **向かない** | 数十行の小さなスクリプトや見た目だけの微調整 | 5 段階の文書工程は重すぎるため、AI へ直接指示して直す方が手軽です。 |
| **向かない** | ゴールがまだ言葉にならない探索 | 何を作りたいかのメモが 1〜2 行書ける段階になってから DADA へ入れると安定します。 |

工程ごとに文書で区切る **ウォーターフォール型の見通しやすさ** と、実動作を踏まえて仕様から素早く直せる **アジャイル型の反復性** を掛け合わせた枠組みです。さらに、**Spec-Driven Development（仕様駆動開発）** と **Context Engineering** の実践手順も内蔵しています（参考: IPA [ESPR Ver.2.0](https://www.ipa.go.jp/archive/publish/secbooks20071119.html)）。

---

<a id="リポジトリ構成"></a>
## 📁 リポジトリ構成

| パス | 役割 | 主な中身・役割 |
| :--- | :--- | :--- |
| [`.agents/AGENTS.md`](.agents/AGENTS.md) | **ワークスペース憲法** | 常時読込ルール（実測 `11,257 bytes` <= `12,288B`）。4原則・不変条件・Phase 0 判定・停止条件・オンデマンド参照表 |
| [`.agents/skills/`](.agents/skills/) | **Agent Skills** | オーケストレーター、各工程作成・レビュー役、基盤スキル一式（下表） |
| [`docs/guidelines/`](docs/guidelines/README.md) | **作業ガイドライン** | 標準目次、ASDoQ 基準、コーディング規約、`revision_guide.md`、`upgrade_guide.md`、エージェント定義原則、`antigravity_adapter.md` |
| [`docs/templates/`](docs/templates/README.md) | **ひな形一式** | `IEEE29148_2018_SRS.md`、[`agent/`](docs/templates/agent/README.md)、[`dist/`](docs/templates/dist/README.md)、[`office/`](docs/templates/office/README.md) |
| [`docs/examples/`](docs/examples/README.md) | **プロンプト見本** | [`prompts_usage.md`](docs/examples/prompts_usage.md)（4パターン・壁打ち・マイナ改訂・用語集） |
| [`docs/process/`](docs/process/README.md) | **状態・計測・評価記録** | `last_phase_summary.md`、`impl_progress.md`、検証レポート、`phase_metrics.jsonl`、`revision_benchmark_report.md`、`eval_report.md`、[`phase5_evaluation_guide.md`](docs/process/phase5_evaluation_guide.md) |
| [`docs/artifacts/`](docs/artifacts/) | **開発成果物・帳票** | `SW105` / `SWP6` / `SW205` / `REV101_*` / `BUG101` |
| [`tools/`](tools/README.md) | **決定論的ツール群** | `dada_verify.py`、`dada_metrics.py`、`dada_impact.py`、`dada_regression.py`、`dada_benchmark.py`、`dada_check.py`、`agent_def_check.py`、`asdoq_lint.py`、`style_check.py`、`office_io.py`、`export_skillset.py`、`package_release.py` |
| [`tests/`](tests/) | **公式自動テスト（案件共通）** | `tools/` 配下の全モジュールを検証する自動回帰テスト（`unittest`。案件側で `README.md` を差し替えても衝突せず実行可能） |
| `tests_template/` | **テンプレート本体検証テスト** | DADAProcess 本体固有の `README.md` やガイドライン記述を検証する保守用テスト（案件配布対象外） |
| [`scratch/`](scratch/README.md) | **テンプレート保守用** | 本テンプレート自身のリンク・アンカー検査やメンテ用スクリプト（開発案件では不使用） |
| [`.env.example`](.env.example) | **環境変数ひな形** | `.env.local` コピー元（`.gitignore` により機密は保護） |

<a id="開発するとどこに何ができるか"></a>
### 開発すると増えるファイル

- **共通文書（`docs/artifacts/`）**: `SW105`（Phase 1）→ `SWP6`（Phase 2・4）→ `SW205`（Phase 3）、および `REV101_*`・`BUG101`（詳細状態は `docs/process/`）。
- **従来型プログラム**: ソース（例: `src/`）と自動テスト（`tests/`。ファイル名・コメントに `UNIT-ID` / `TC-ID` を明記）。
- **エージェント定義**: `.agents/skills/<name>/SKILL.md` と `references/`、補助ツール（`tools/`）とテスト（`tests/`）、複数回評価記録（`docs/process/eval_report.md`）。

<a id="開発文書をoffice形式で作成する任意指示時のみ"></a>
#### Office 形式で出力したいとき（任意・指示時のみ）
「開発文書一式を Office ファイル（Word / Excel / PDF）に変換して」と指示すると、`docs/artifacts/office/` へ出力されます。表帳票は `BUG101.xlsx` / `SWP6.xlsx` へ出力され、Mermaid 構成図も編集可能な Office 図形へ変換されます。

### スキル一覧（`.agents/skills/`）

| スキル | 役割 |
| :--- | :--- |
| `dada-process/` | Phase 0〜5 の全体制御（開発対象・モード・改訂スケール 4 分岐・自律ゲート） |
| `requirements-engineer/` / `requirements-reviewer/` | Phase 1 要求定義（`SW105`）の作成・差分執筆・品質レビュー |
| `test-engineer/` / `test-reviewer/` | Phase 2 総合テスト計画（`SWP6` 1〜4章）および Phase 4 報告書（5〜6章）のレビュー |
| `architect/` / `architecture-reviewer/` | Phase 3 アーキテクチャ設計（`SW205`）の作成・差分設計・レビュー |
| `programmer/` / `code-reviewer/` | Phase 4 実装・全テスト実施・`SWP6` 締結・コード品質レビュー |
| `asdoq-reviewer/` / `JP-Humanizer/` / `office-document/` | ASDoQ 反証駆動レビュー・意味保持日本語推敲・Office/PDF 入出力（単体利用可） |
| `context-reset/` / `dada-check/` / `unit-test-generator/` / `document-writer/` / `context7-mcp/` | コンテキスト洗浄・機械検証委譲・単体テスト生成・文書書き出し・外部仕様参照 |

### トークン最適化と安定動作の設計原則（v7.0 → v7.2.4）

- **憲法圧縮＋オンデマンド分離**: `.agents/AGENTS.md` を 12,288B 以下（実測 `11,257 bytes`）に保ち、詳細手順（`agent_def_phase_addon.md`・`revision_guide.md`）は必要時のみ読み込みます。
- **統合検証とキャッシュ・ID 抽出・差分実行**: `dada_verify.py` が複数ツールを 1 プロセスで実行して SHA-256 キャッシュ既定 ON（強制再検証時は `--no-cache`）と `--include-report`・`--changed-ids --focus-changed` で再走査を抑え、さらに `dada_impact.py extract --ids` による ID スライス抽出と `dada_check.py status --open-only` による未解決行抽出で読込バイト数を最小化します。
- **モデル性能に依存しない構造**: ID 照合・曖昧語走査・意味保持検査をスクリプトへ外出しし、スケルトン記入・`❌`/`✅` 例示・ループ上限（自己校正 2 周・同テスト失敗 5 回で停止）で低コストモデルでも品質の下限を保証します。
- **不変条件と手順の分離**: 原則・ゲート・ID 体系・機械検証（不変条件）は常に絶対とし、作業ステップ（手順）は性能の高いモデルや `Autonomous` 指示時に統合・最適化できる構造です。

---

<a id="開発成果の配布と利用方法"></a>
## 📦 開発成果の配布と利用方法

DADA プロセスで開発を進めると、1つのフォルダ内に **「DADA プロセス本体の資産」** と **「開発した成果物（＋開発文書）」** が同居します。開発したプログラムやエージェント定義を他者へ配布・本番利用するときは、元の開発リポジトリ（今後のマイナ改訂用）を手元に残します。そのうえで、**開発成果だけを取り出して別フォルダや別リポジトリへコピーする**運用をおすすめします。

### DADA テンプレート資産と「開発成果」の分離（2 種類の README / LICENSE 管理）

開発用リポジトリ（GitHub 表示・開発者向け）のルート直下 `README.md` / `LICENSE` とは別に、エンドユーザー配布 ZIP へ同梱する案内・権利文書は **`docs/dist/README_DIST.md`** と **`docs/dist/LICENSE_DIST.txt`** として管理し、配布パッケージ作成時に ZIP 直下の `README.md` / `LICENSE` へリネーム同梱します。

| 開発対象 | 取り出すもの（配布・運用に使う成果） | 除外するもの（DADA 本体の開発用資産） |
| :--- | :--- | :--- |
| **従来型プログラム（P）** | ソースコード（`src/` 等）、依存定義（`requirements.txt` / `package.json` 等）、案件用テスト（`tests/`）、必要な開発文書（`docs/artifacts/` や `docs/artifacts/office/`）、**`docs/dist/README_DIST.md` → ZIP 直下 `README.md`・`docs/dist/LICENSE_DIST.txt` → ZIP 直下 `LICENSE`** | `.agents/AGENTS.md`、`.agents/skills/`、`docs/guidelines/`、`docs/templates/`、`docs/examples/`、`docs/process/`、`docs/dist/`（元パス）、`tools/dada_*.py`・`tools/package_release.py` 等、開発用ルート `README.md` / `LICENSE`、`tests_template/`、`scratch/`、`.env` / `.env.local` / `.git/` |
| **エージェント定義（A）** | 開発したスキル（`.agents/skills/<作成スキル>/`）、専用ルール（作成時）、専用補助ツール（例: `tools/<専用ツール>`）、案件用テスト（`tests/`）、依存定義、評価記録・開発文書（`docs/artifacts/`・`docs/process/eval_report.md`）、**`docs/dist/README_DIST.md` → ZIP 直下 `README.md`・`docs/dist/LICENSE_DIST.txt` → ZIP 直下 `LICENSE`** | DADA 本体の `.agents/AGENTS.md`、DADA 標準スキル 17 本（`dada-process/`・`requirements-engineer/` 等 ※作成したエージェントが依存するスキルのみ `--include` で明示同梱）、`docs/guidelines/`、`docs/templates/`、`docs/process/`、`docs/dist/`（元パス）、`tools/dada_*.py`・`tools/package_release.py` 等、開発用ルート `README.md` / `LICENSE`、`tests_template/`、`scratch/`、`.env` / `.env.local` / `.git/` |

> [!NOTE]
> - **`.agents/AGENTS.md` を除外する理由**: エージェント定義を取り出す際に DADA 本体の `.agents/AGENTS.md` や `dada-process/` を含めないことで、配布先でエージェントを動かしたときに DADA の開発工程が意図せず起動するのを防げます。
> - **2 種類の `README` と `LICENSE` を分けて管理する理由**: リポジトリ直下の `README.md` / `LICENSE` は開発者・コントリビュータ向け（ビルド手順・保守ガイド含む）に保ち、エンドユーザーには専門用語や開発手順を含まない `docs/dist/README_DIST.md` / `docs/dist/LICENSE_DIST.txt` を ZIP 直下の `README.md` / `LICENSE` として届けるためです。既存 DADA スキル（`office-document` 等）を `--include` で同梱する場合は、そこに含まれる第三者ライセンス表示も保持してください。

### 開発成果だけを取り出す方法（配布 ZIP 生成）

#### 方法A（最も確実・おすすめ）：汎用配布スクリプト `tools/package_release.py` でクリーンな配布 ZIP を生成する
[`tools/package_release.py`](tools/package_release.py) を使うと、DADA 本体の開発用資産（`.agents/AGENTS.md`・DADA 標準スキル 17 本・DADA 標準ツール 14 ファイル・`docs/{guidelines,templates,examples,process}`・`tests_template/`・`scratch/`・`.env.local`・`.git/` ディレクトリおよび Git Worktree の `.git` ファイル）を自動除外し、`docs/dist/README_DIST.md` と `docs/dist/LICENSE_DIST.txt` を ZIP 直下 `README.md` / `LICENSE` へリネーム同梱したクリーンな配布 ZIP を生成できます。

さらに v7.2.4 からは、**`--map SRC:DST`**（マルチクライアント入口ファイル等の任意リネーム配置）、**`--config`**（既定 `docs/dist/release_config.json` 自動読込、`--no-config` で抑止）、および **`--preset end-user`**（`.gitignore`・`.env.example`・`tests/`・`docs/artifacts/` 等を追加除外し、`--include` で必要ファイルのみ復帰）に対応しています。

**事前準備**: リポジトリ内に `docs/dist/README_DIST.md` と `docs/dist/LICENSE_DIST.txt` を用意します。そのうえで、**配布対象に合わせてパターン A またはパターン B のどちらか一方だけを選び**、各パターンの **Step 1（一覧確認）→ Step 2（ZIP 生成）** の順に実行してください（A と B の両方を実行する必要はありません）。

> [!TIP]
> **パターン A とパターン B の選び方（DADA 標準スキル・ツールへの依存判定方法）**
> 「作ったものが配布先で動くときに、DADA 本体の既存スキルや `tools/` を呼び出すか」で判断します。開発工程だけに使ったスキル（`dada-process`・`requirements-engineer`・`programmer`・`dada_verify.py` 等）は配布後に使わないため同梱しません。
>
> 1. **設計書（`SW205`）や自作ファイルを確認する**:
>    - `docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md` の依存欄や、自作の `.agents/skills/<作成スキル>/SKILL.md`・ソースコード内に、下表のような既存スキル／ツールへの参照（例：`tools/office_io.py` 実行や `office-document` スキル呼び出し）が書かれていれば **パターン B**、書かれていなければ **パターン A** です。
> 2. **代表的な「パターン B が必要になるケース」対照表**:
>    | 配布先で実行したい機能 | 追加同梱（`--include`）が必要な代表例 |
>    | :--- | :--- |
>    | Word / Excel / PowerPoint / PDF の変換・編集 | `--include .agents/skills/office-document --include tools/office_io.py`（雛形利用時は `--include docs/templates/office` も） |
>    | AI-Slop 除去・自然な日本語への推敲 | `--include .agents/skills/JP-Humanizer --include tools/style_check.py` |
>    | ASDoQ 文書品質レビュー | `--include .agents/skills/asdoq-reviewer --include tools/asdoq_lint.py --include tools/asdoq_dictionary.json` |
> 3. **迷ったときは AI に判定させる（または別フォルダ解凍で確認する）**:
>    - チャットで次のように依頼すると、必要な `--include` オプションを機械的に洗い出せます。
>      `「このプロジェクトの成果物が配布先で動作するために、DADA 標準スキルや tools/ 配下の既存ツールへの依存があるか確認し、package_release.py をパターン A とパターン B のどちらで実行すべきか、具体的なコマンドを提示してください。」`
>    - また、まず **パターン A** で作成した ZIP を別フォルダへ解凍して実機テストし、ファイル不足エラーが出た場合だけ不足パスを `--include` へ足して再作成する運用も安全です。

- **パターン A（通常配布：プログラム本体、または DADA 標準スキルに依存しない独自エージェント定義）**
  - **順番**: まず Step 1（`--dry-run`）で同梱一覧を確認し、問題がなければ `--dry-run` を外した Step 2 を実行します。
  - **ZIP の生成先**: `--output` で指定した **`dist/my_release.zip`**（リポジトリ直下の `dist/` フォルダ内）に作成されます（`--output` を省略した場合は `dist/<リポジトリフォルダ名>_release.zip`）。

```bash
# [パターン A / Step 1] 配布 ZIP へ入るファイル一覧を事前確認（--dry-run のため ZIP はまだ作られない）
python tools/package_release.py --root . --output dist/my_release.zip --dry-run

# [パターン A / Step 2] 問題なければ --dry-run を外して本番の配布 ZIP を生成（-> dist/my_release.zip）
python tools/package_release.py --root . --output dist/my_release.zip
```

- **パターン B（追加同梱あり：既存 DADA スキル `office-document` や `tools/office_io.py` を利用するエージェント定義）**
  - パターン A との違いは **`--include` / `--exclude` を付ける点だけ** です。`office-document` や `tools/office_io.py` 等は既定では自動除外されるため、作成物の動作に必要な既存資産だけを `--include` で追加指定します（逆にログ等を入れたくない場合は `--exclude` を指定）。
  - **順番**: 同じく Step 1（`--dry-run`）で追加同梱が反映された一覧を確認し、問題がなければ `--dry-run` を外した Step 2 を実行します。
  - **ZIP の生成先**: `--output` で指定した **`dist/my_agent_release.zip`** に作成されます。

```bash
# [パターン B / Step 1] 追加同梱・追加除外を含めたファイル一覧を事前確認（ZIP はまだ作られない）
python tools/package_release.py --root . --output dist/my_agent_release.zip --include .agents/skills/office-document --include tools/office_io.py --exclude "*.log" --dry-run

# [パターン B / Step 2] 問題なければ --dry-run を外して本番の配布 ZIP を生成（-> dist/my_agent_release.zip）
python tools/package_release.py --root . --output dist/my_agent_release.zip --include .agents/skills/office-document --include tools/office_io.py --exclude "*.log"
```

- **パターン C（マルチクライアント配布＋再現設定 `release_config.json`：エージェント定義配布の標準）**:
  - [`docs/templates/dist/`](docs/templates/dist/README.md) から `AGENTS_DIST.md`・`CLAUDE_DIST.md`・`cursor_rules.mdc`・`release_config.example.json` を案件の `docs/dist/` 配下へコピーし、`release_config.json` として保存します。
  - 開発リポジトリ直下に `AGENTS.md` / `CLAUDE.md` を置かずに済むため、DADA 本体の `.agents/AGENTS.md` と競合しません。`--config` 省略時も `docs/dist/release_config.json` が自動読込されます。

```bash
# [パターン C / Step 1] docs/dist/release_config.json を使って同梱一覧を確認（--preset end-user + --map 適用）
python tools/package_release.py --root . --dry-run

# [パターン C / Step 2] 問題なければ本番 ZIP を生成（CLI 引数で --output 等を上書き可）
python tools/package_release.py --root . --output dist/my_agent_release.zip

# ※ 設定ファイルを使わず単発で --map / --preset を指定する例
python tools/package_release.py --root . --output dist/my_agent_release.zip --preset end-user --map docs/dist/AGENTS_DIST.md:AGENTS.md --map docs/dist/CLAUDE_DIST.md:CLAUDE.md --map docs/dist/cursor_rules.mdc:.cursor/rules/app.mdc --include docs/artifacts/manual.pdf
```

- **生成後のイメージ（`dist/my_release.zip` / `dist/my_agent_release.zip` を解凍した直下）**:
  - 実行後にコンソールへ `PACKAGE-RELEASE: OK | mode=build | included=... | excluded=... | output=.../dist/my_release.zip` の 1 行が表示されます。解凍すると直下に配布用 `README.md`・`LICENSE`、マルチクライアント入口（パターン C 時）と開発成果物だけが並び、`.agents/AGENTS.md` や `docs/guidelines/`、`.git` ファイルなどは含まれません。

```text
my_agent_release.zip（解凍後のフォルダ直下）
├── README.md                  <- docs/dist/README_DIST.md から自動リネーム配置
├── LICENSE                    <- docs/dist/LICENSE_DIST.txt から自動リネーム配置
├── AGENTS.md                  <- docs/dist/AGENTS_DIST.md から --map 配置（Codex / Copilot / Antigravity 用）
├── CLAUDE.md                  <- docs/dist/CLAUDE_DIST.md から --map 配置（Claude Code 用）
├── .cursor/rules/app.mdc      <- docs/dist/cursor_rules.mdc から --map 配置（Grok Build 用）
├── .agents/skills/<作成スキル>/ <- 正本スキル（入口からはここを参照）
└── docs/artifacts/manual.pdf  <- end-user プリセット時は --include 指定分のみ同梱
```

#### 方法B：AI に `SW205` の成果物パス一覧から取り出させる（フォルダコピー）
`docs/artifacts/SW205_ソフトウェアアーキテクチャ設計書.md` には全ユニットの成果物パスが記録されているため、チャットで次のように指示すると抽出と `docs/dist/README_DIST.md` / `LICENSE_DIST.txt` からのリネーム同梱をまとめて行えます。

```text
このプロジェクトの SW205 の構成一覧をもとに、DADAプロセス本体の資産（.agents/AGENTS.md、DADA標準スキル群、tools/dada_*.py、docs/guidelines/、tests_template/、scratch/ 等）を除いた「開発成果物」と「必要な開発文書（docs/artifacts/ 等）」だけを ../release_<プロジェクト名>/ へ取り出してください。
あわせて、docs/dist/README_DIST.md を配布先直下の README.md へ、docs/dist/LICENSE_DIST.txt を配布先直下の LICENSE へリネーム同梱してください（未作成の場合は開発成果物に合わせて新規作成）。
```

#### 方法C：手動で必要なファイルだけをコピーする
- **従来型プログラムの場合**: 作成したソースコード一式、依存定義ファイル、必要な設定見本（`.env.example` 等）、および納品用の開発文書（`docs/artifacts/` または `office-document` で変換した `docs/artifacts/office/`）を新しいフォルダへコピーします。
- **エージェント定義の場合**: 開発したスキルフォルダ（`.agents/skills/<作成したスキル名>/`）、専用ツールやスクリプト、依存定義ファイル、および評価記録・開発文書（`docs/artifacts/`・`docs/process/eval_report.md`）を新しいフォルダへコピーします。作成したエージェントが `office-document` や `JP-Humanizer` 等の既存 DADA スキルを参照している場合は、それらのスキルと対応ツールも同梱してください（[`tools/export_skillset.py`](tools/export_skillset.py) で単体スキルセットを切り出すこともできます）。
- **配布先用 `README.md` と `LICENSE` の配置（共通）**: 取り出したフォルダ直下へ `docs/dist/README_DIST.md` を `README.md` に、`docs/dist/LICENSE_DIST.txt` を `LICENSE` にリネームして配置します（既存 DADA スキルを同梱した場合は第三者ライセンス表示も保持）。

### 取り出した「プログラム」の動かし方

従来型プログラム（Python / TypeScript / C / Java 等）は、DADA プロセスや Antigravity App などの AI 開発環境に依存しません。取り出したフォルダ単体で、各言語の標準的なランタイム・ビルド環境だけでそのまま実行できます。

- **Python**: `pip install -r requirements.txt` などで依存パッケージを導入し、`python src/main.py` 等で実行（必要なら `PyInstaller` 等で実行ファイル化）。
- **TypeScript / Node.js**: `npm install` → ビルド・起動コマンドを実行。
- **C / Java 等**: コンパイル済みの実行バイナリや JAR ファイルを配布先環境で実行。

### 取り出した「エージェント定義」の動かし方（GUI アプリ / CLI / SDK）

取り出したエージェント定義（自然言語の指示書＋補助プログラム）は、DADA プロセスを動かした Antigravity App や Codex などの開発環境に読み込ませて動かします。さらに、**開発環境が CLI（コマンドラインツール）を提供している場合は、GUI アプリ（Antigravity App 等）を立ち上げずにターミナルから直接動かすことも可能**です。

#### 動かし方①：GUI アプリで開いて対話実行する
1. **プロジェクトフォルダとして開く**: 取り出したフォルダを Antigravity App（または Codex / Claude Code / Grok Build / GitHub Copilot）で開きます。チャットで作成したスキル名や目的（例：「`<スキル名>` を使ってこの議事メモから議事録を作成して」）を入力してください（他ツール向けの案内ファイル設定は [🔄 他のツールで使う](#他のツールで使う) を参照）。
2. **普段の全作業で常時使う**: 開発したスキルをどのフォルダの作業からでも呼び出したい場合は、`.agents/skills/<作成したスキル名>/` をユーザー共通のスキル配置先（例：Antigravity なら `~/.gemini/config/skills/<作成したスキル名>/`）へコピーします。補助スクリプトを参照する場合は、パス解決先も合わせて調整してください。

#### 動かし方②：CLI で動かす（GUI アプリ不要・自動実行にも対応）
Antigravity CLI（`agy`）や Codex CLI、Claude Code CLI、GitHub Copilot CLI が導入されている環境では、取り出したフォルダへ `cd` して CLI を実行します。これにより、GUI アプリを立ち上げずに `.agents/skills/` やルールを読み込んでエージェントを動かせます。

対話モードで使うだけでなく、プロンプトをコマンド引数で渡す **非対話（ヘッドレス）実行** にも対応しているため、シェルスクリプト・タスクスケジューラ／`cron`・CI/CD パイプラインなどの自動処理にも組み込めます。

| 環境 / CLI | 対話モードで起動 | 非対話（GUI なし・ワンショット）実行の例 |
| :--- | :--- | :--- |
| **Antigravity CLI（`agy`）** | `agy` | `agy -p "<作成したスキル名> を使って入力ファイルを処理して"` |
| **Codex CLI（`codex`）** | `codex` | `codex exec "<作成したスキル名> を使って入力ファイルを処理して"` |
| **Claude Code CLI（`claude`）** | `claude` | `claude -p "<作成したスキル名> を使って入力ファイルを処理して"` |
| **GitHub Copilot CLI（`copilot`）** | `copilot` | `copilot -p "<作成したスキル名> を使って入力ファイルを処理して"` |

> [!NOTE]
> **初回認証と非対話実行時の権限オプション**:
> - CLI を初めて使う場合は、事前に各 CLI でサインイン認証を済ませてください。
> - 非対話実行でファイル編集やコマンド実行まで自動で進めたい場合は、各 CLI の権限オプションを併用します（例：Codex の `-s workspace-write`、Claude Code の `--allowedTools "Read,Edit,Bash"`、Copilot の `--allow-tool` 等）。安全のため実行対象は信頼できるフォルダやサンドボックス内に限定し、最新フラグは `<cli> --help`（例：`agy --help`）で確認してください。

#### 動かし方③：SDK を使ってプログラムへ組み込む（応用）
[Antigravity Python SDK](https://github.com/google-antigravity/antigravity-sdk-python)（`pip install google-antigravity`）などのエージェント SDK も利用できます。Python スクリプトや業務システムのバックエンドからプログラム経由でエージェントを呼び出し、結果をそのままアプリ処理へ組み込めます。

---

<a id="aiエージェントを使いこなすコツ"></a>
## 💡 AIエージェントを使いこなすコツ

1. **起動指示とテンプレート指定**: 要件が曖昧なときは「壁打ちから始める」、規格準拠なら「`IEEE29148_2018` に従って」と伝えます（見本集: [`docs/examples/prompts_usage.md`](docs/examples/prompts_usage.md)）。
2. **帳票による非同期コラボ**: 修正要望はチャットだけでなく `docs/artifacts/REV101_*.md` へ直接書いても伝わります。運用中のバグは `BUG101_バグ管理表.md` に書くと Phase 4 へ戻って修正します。
3. **トレーサビリティ・マトリクス（推奨）**: Phase 末に「`TM101` も更新して」と頼むと `REQ` ↔ `UNIT` ↔ `TC` の対応を一覧できます。
4. **手元での機械検証と改訂効果の計測**: `python tools/dada_verify.py --phase <1..4> --summary`（Phase 4 は `--include-report` または `dada_check.py report` も実行）で品質を確認できます。改訂時は `dada_impact.py` / `dada_regression.py` でデグレードを防ぎ、`dada_metrics.py report` や `dada_benchmark.py --compare-logs` で時間・コスト削減率を数値で確認できます（詳細: [`tools/README.md`](tools/README.md)）。
5. **長い Phase 4 の中断耐性と省クオータ段階実行**: 実装進捗は `docs/process/impl_progress.md` に記録されるため、会話が切れても「実装進捗台帳の続きから再開して」で続行できます。複数ユニットの段階実行や最小読込再開の運用手順は [`docs/guidelines/antigravity_adapter.md`](docs/guidelines/antigravity_adapter.md) 第 4 節を参照してください。
6. **厳密な ASDoQ 校正**: 通常は軽量チェックリストで高速に走りますが、「**ASDoQ文書品質モデルに基づき厳密にレビューして**」と指定するとフル版で徹底監査します。
7. **マイナ改訂のスケール判定とデグレード防止**: `Hotfix` / `Minor(設計無変更)` / `Minor(軽微設計差分)` / `Major` の 4 分岐を自動判定し、`Minor` 時のみ **Phase 1+2 統合ゲート（オプション）** を選択できます。凍結範囲（変更セット外 ID・ファイル）と全自動テストは機械的に保護されます。
8. **Phase 5 評価ガイドの活用（任意）**: [`docs/process/phase5_evaluation_guide.md`](docs/process/phase5_evaluation_guide.md) に沿って動作確認できます。総合テストは Phase 4 完了済みのため、`SWP6` への追記は不要です。
9. **What を伝え How は任せる**: 目的・制約・期待入出力を伝えると、AI が設計書に合わせて最適な実装構造を選べます。
10. **スラッシュコマンド併用**: Phase 1 の深掘りには `/grill-me`、Phase 4 の完走や自律型には `/goal`、大規模並列時は `/swarm`（17 番参照）が有効です。
11. **実行プロファイル切替**: 高性能モデルで手順が細かく感じるときは「Autonomous プロファイルで進めて」と指示すると、不変条件を保ったまま手順を統合できます。
12. **他ツールへの移植**: Codex / Claude Code / Grok Build（旧 Cursor） / GitHub Copilot でもそのまま使えます（手順: [他のツールで使う](#他のツールで使う)）。
13. **自社文書フォーマットの利用**: [`docs/templates/`](docs/templates/README.md) へ自社テンプレートを置き、チャットでパスを指定します（`SW105`/`REQ` 等の ID 規則は保持）。
14. **開発前後の作業ブランチ徹底**: 開発前にブランチを切り、問題なければマージ、失敗なら巻き戻します（手順: [作業ブランチ](#作業ブランチ)）。
15. **自律型時の確認ダイアログ解除**: Antigravity App チャット欄右下の権限プリセット（`Request Review` / `Default` / `Auto` / `Turbo`）の選び方は [自動実行ポリシー](#自動実行ポリシー) を参照してください。
16. **モデルの思考レベル（Thinking Level）の使い分け（特定モデル世代に非依存）**:
    * 思考深度（`low` / `medium` / `high` / `xhigh` 等）を切り替えられるモデルでは、作業の重さに応じて調整できます。定型チェックは `low`〜`medium`、要件整理・設計・反証駆動レビュー（Layer 2）は `high`〜`xhigh` が目安です（参考: [Thinking Levels in Google Antigravity](https://antigravity.google/blog/gemini-4-hydrogen-in-google-antigravity/) / [Google Blog](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-hydrogen/)）。
17. **Antigravity `/swarm` の明示利用とクオータ管理**:
    * 既定では単一セッションまたは `invoke_subagent` で省クォータ動作し、ユーザーが「`/swarm` で」「並列スウォームで」と明示したときのみ並列ワーカーを起動します。クォータ消費が大きくなるため大規模監査などに絞って使ってください（参考: [Native Swarm in Google Antigravity](https://antigravity.google/blog/gemini-4-carbon-in-google-antigravity)）。

---

<a id="既存案件へのアップグレード手順"></a>
### 🔄 既存案件リポジトリへ新しい版の DADA プロセスを取り込む（アップグレード手順）

すでに開発が進んでいる・完了している既存案件リポジトリへ新しい版の DADA プロセスを取り込む場合は、案件固有資産の上書きを防ぐため [`docs/guidelines/upgrade_guide.md`](docs/guidelines/upgrade_guide.md) の手順と保護対象リストに従ってください。

- **上書きしてよい資産（DADA 本体）**: `.agents/AGENTS.md`、DADA 標準スキル 17 本、DADA 標準ツール 14 ファイル、`docs/{guidelines,templates,examples}/`、`tests/` 内の DADA 共通テスト 12 本
- **保護すべき案件資産（上書き禁止）**: ルート `README.md` / `LICENSE`、案件ソースコード・独自スキル・独自ツール・独自テスト、`docs/artifacts/`、`docs/manual/`、`docs/dist/`、`.env.local`、`docs/process/` 状態記録
- **取り込まないフォルダ**: `tests_template/` と `scratch/` は DADAProcess 本体専用の保守スイートのため、既存案件リポジトリへは取り込みません。
- **取り込み後の確認コマンド**: 作業ブランチ上で `python -m unittest discover -s tests`、`python tools/dada_verify.py --phase 4 --summary`、`python tools/agent_def_check.py all --summary`、`python tools/dada_benchmark.py --summary` の 4 本を実行します。

---

<a id="他のツールで使う"></a>
## 🔄 他のツールで使う（Codex / Claude Code / Grok Build / GitHub Copilot）

`AGENTS.md` と Agent Skills（`.agents/skills/<name>/SKILL.md`）のオープン標準に対応しているため、コア資産（`.agents/`・`docs/`・`tools/`）を書き換えずに利用できます。

| ツール | プロジェクトルール（常時読込先） | グローバルルール配置先（基本法） | `.agents/skills/` の認識 |
| :--- | :--- | :--- | :--- |
| **Codex（OpenAI）** | ルート直下 `AGENTS.md` | `~/.codex/AGENTS.md` | 自動認識（コピー不要） |
| **Claude Code（Anthropic）** | ルート直下 `CLAUDE.md` | `~/.claude/CLAUDE.md` | `.claude/skills/` または `CLAUDE.md` で案内・リンク |
| **Grok Build（旧 Cursor）** | `AGENTS.md` / `.cursor/rules/*.mdc`（互換パス） | Settings の User Rules | 自動認識（コピー不要） |
| **GitHub Copilot** | `AGENTS.md` / `.github/copilot-instructions.md` | `~/.copilot/copilot-instructions.md` | 自動認識（コピー不要） |

<a id="移行方法チャットに貼るだけ"></a>
### 移行方法（チャットに貼るだけ）

使いたいツールで本リポジトリを開き、Agent モードのチャットへ以下を貼り付けて送信します。

```text
このリポジトリはAntigravity App向けに設計されたDADAプロセスの資産です。

【指示】
既存の資産（.agents/、docs/、tools/）は一切変更・削除せず維持した上で、この環境（Codex / Claude Code / Grok Build / GitHub Copilot）でDADAプロセスが動作する案内ファイル（ルール・スキル参照設定）だけを新規作成してください。

【厳守要件】
1. ルール本文やスキル定義を複製せず、ルート直下の AGENTS.md / CLAUDE.md / .github/copilot-instructions.md 等から既存の `.agents/AGENTS.md` と `.agents/skills/` を参照する形にしてください。
2. 新規作成した設定ファイルと、この環境での起動手順を簡潔に報告してください。
```

<a id="antigravity-app-の各種設定を他のツールで行う方法"></a>
### 🔧 Antigravity App の各種設定（1〜6）を他ツールで行う方法

- **1. Git・3. Python・6. Gemini API キー（OS 環境変数 / `.env.local`）**: OS 共通・Python スクリプト直接参照のため **どのツールでもそのまま共通利用** できます（Worktree を利用する場合は OS 環境変数 `GEMINI_API_KEY` の設定、または Worktree 直下への `.env.local` 配置を行ってください）。
- **2. 自律型時の確認ダイアログ解除（作業ブランチ作成後に設定）**:
  - **Codex**: `--full-auto` または `~/.codex/config.toml` に `approval_policy = "never"`
  - **Claude Code**: `Shift` + `Tab`（Auto-Accept）または `.claude/settings.local.json` の `permissions.allow`（例: `"Bash(python tools/*)"`, `"Bash(python -m unittest *)"`, `"Bash(git *)"`）
  - **Grok Build（旧 Cursor）**: Settings の **Auto-Run**（または権限設定）を有効化し、Allowlist に `python` / `pytest` / `git` を追加
  - **GitHub Copilot**: VS Code の `chat.tools.autoApprove` または Copilot CLI `--allow-all-tools`
- **4. ユーザー共通ルール（Global Rules）**: 「[4. Global Rules（基本法）の設定とカスタマイズ（推奨）](#global-rules基本法の設定とカスタマイズ)」にある「`Antigravity Global Rules (基本法)`」の `[あなたの名前]` と `[AIの名前]` を書き換えます。書き換えた Markdown 本文を各ツールの共通設定へそのまま配置してください（フロントマター等の加工は不要です。`~/.gemini/GEMINI.md` を作成済みならその内容をコピーして使えます）。
  - **Codex**: `~/.codex/AGENTS.md`
  - **Claude Code**: `~/.claude/CLAUDE.md`
  - **Grok Build（旧 Cursor）**: Settings の User Rules
  - **GitHub Copilot**: `~/.copilot/copilot-instructions.md`
- **5. `context7` MCP 設定（任意）**: 同じ API キーを各ツール設定へ追加します。

| ツール | `context7` 設定先 / コマンド |
| :--- | :--- |
| **Claude Code** | `claude mcp add context7 -- npx -y @upstash/context7-mcp --api-key YOUR_API_KEY`（または `.mcp.json`） |
| **Grok Build（旧 Cursor）** | `.cursor/mcp.json` または `~/.cursor/mcp.json`（互換パス。Antigravity と同じ `"mcpServers"` 形式） |
| **GitHub Copilot** | `.vscode/mcp.json`（最上位キー `"servers"`、`"type": "stdio"` を付与） |
| **Codex** | `~/.codex/config.toml` に `[mcp_servers.context7]`、`command = "npx"`、`args = ["-y", "@upstash/context7-mcp", "--api-key", "YOUR_API_KEY"]` |

#### 環境別の起動・トラブルシュート

他ツールのサブエージェント不在環境でも、承認ゲート型は新規チャット切替（方式 B）、自律型は `docs/process/last_phase_summary.md` を使った論理リセット（方式 C）で継続できます（`.agents/` と `docs/` は変更しないこと）。

| 症状 | 確認箇所 |
| :--- | :--- |
| DADA 工程に入らない | 案内ファイルから `.agents/AGENTS.md` と `dada-process` を参照しているか、Agent モードか確認 |
| スキルが認識されない | `.agents/skills/` が残っているか確認（`/skills` コマンドで確認可） |
| 点検ツールが動かない | `python --version`（Python 3.8 以降）を確認 |

---

## 📢 お知らせ：リポジトリ名の変更

本リポジトリは **`AntigravityTemplate`** から **`DADAProcess`** へ名称変更しました（`https://github.com/yamaPiT/DADAProcess`）。既存クローンは次でリモート URL を更新できます。

```bash
git remote set-url origin https://github.com/yamaPiT/DADAProcess.git
```

<a id="ライセンス"></a>
## 📄 ライセンス・著作権表示 (License & Attributions)

DADAプロセス（ワークスペースルール・スキル定義・改訂ガイドライン・テンプレート・検証／計測／影響解析／回帰検証／配布パッケージ生成スクリプト一式）は [MIT License](LICENSE)（`Copyright (c) 2026 YAMAMOTO Masaki (yamaPiT)`）の下で公開しています。

### 収録・改変している第三者著作物と参考文献

再配布や派生作成の際は [LICENSE](LICENSE) と以下の表示を保持してください。

- **ASDoQ システム開発文書品質モデル（ASDoQドキュメントライセンス: ADL 1.1）**:
  - 対象: `docs/guidelines/asdoq_*.md`, `tools/asdoq_dictionary.json`, `.agents/skills/asdoq-reviewer/`
  - 原著作物: 『システム開発文書品質モデル Ver. 2.0a』（© システム開発文書品質研究会（ASDoQ）） / [ADL 1.1](https://asdoq.jp/licence/ADL-1.1.pdf) / [著作物取扱規則](https://asdoq.jp/rule.html)。DADA 向けの抜粋・翻案・一部改訂による派生著作物です（v7.2.0 の段落分割・助詞保持ガイド、偽陽性5パターン抑止辞書および `asdoq_lint.py` 構造検査、v7.2.1 の `--decision1 auto` 既定化・自動ローカルフォールバックは一般表記原則等を参照した独自作成・拡張を含みます）。
- **日本語推敲スキル `JP-Humanizer`（原著作物『yomiyasu』・MIT License）**:
  - 対象: `.agents/skills/JP-Humanizer/`, `tools/style_check.py`（[原著作物](https://github.com/nanaism/yomiyasu) / [解説記事](https://zenn.dev/algoartis/articles/0b1c731881b25c) / `Copyright (c) 2026 Aiichiro Oga (nanaism)` / 全文: [`.agents/skills/JP-Humanizer/LICENSE.md`](.agents/skills/JP-Humanizer/LICENSE.md) / v7.2.0 で長大段落・詰め込み検出・表縦棒保護・`snapshot` 再取得案内を独自拡張）
- **参考文献・参照規格**:
  - 逆瀬川（`@gyakuse`）『[生成AI以前と以後でエンジニアの文章はどう変わったのか](https://nyosegawa.com/posts/qiita-writing-before-after-ai/)』
  - 情報処理推進機構（IPA）『[ESPR Ver.2.0：組込みソフトウェア向け開発プロセスガイド](https://www.ipa.go.jp/archive/publish/secbooks20071119.html)』
  - Anthropic『[Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)』（`docs/guidelines/agent_design_principles.md`）
  - IEEE Std 29148-2018（`docs/templates/IEEE29148_2018_SRS.md` は独自記述ひな形）
- **同梱なしの外部パッケージ／API**: `tools/*.py`（`dada_metrics.py`, `dada_impact.py`, `dada_regression.py`, `dada_verify.py`, `dada_benchmark.py`, `package_release.py` 等）、`tests/*.py`、および `tests_template/*.py`（標準 `unittest`）は、v7.2.4 改訂でも新規の外部パッケージ同梱を追加せず Python 3.8+ 標準ライブラリのみで基本動作します（`package_release.py` の `--map` / `--config` / `--preset`、および `dada_verify.py` のキャッシュ制御、`dada_impact.py extract`、`dada_check.py status --open-only` を含め標準ライブラリのみで動作します。既定 `--decision1 auto` は `GEMINI_API_KEY` 設定時のみ `gemini-decision-1` を呼び出し、未設定・課金切れ・失敗時は標準ライブラリ構成のローカルモードへ自動切替し、`package_release.py`・`dada_impact.py`・`dada_check.py` も外部通信を行いません）。任意導入する `janome` や Office ライブラリ、API（`gemini-decision-1`, `context7`）には各提供元の規約が適用されます。

<!-- UNIT-006 / REQ-004, REQ-005 -->
