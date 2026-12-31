<!-- UNIT-012 / REQ-005, REQ-006 | v7.3.2: UNIT-009 (REQ-002, REQ-003, REQ-007, REQ-008) | v7.3.3: UNIT-009 (REQ-009, REQ-010) | v7.3.5: UNIT-007 (REQ-002), UNIT-008 (REQ-004, REQ-005) -->
# エージェント・開発成果の配布標準ガイド（開発者・非エンジニア両対応）

本ガイドは、DADA プロセスで開発したプログラムやエージェント定義を、開発リポジトリから安全に切り出して配布するための**開発者向け標準手順書**です（**実際に開発が終わって配布する成果物 ZIP には含まれません**）。

**目的別ジャンプ目次**

| やりたいこと | 読むべき章 |
| :--- | :--- |
| チャット文だけで最短公開する（Step 1〜6） | 第 1 章 |
| 配布用・開発用の分離理由と個人情報 4 項目を確認する | 第 2 章 |
| 限定配布（P1）と一般公開（P2）・方式 R2 を比較する | 第 3 章 |
| 配布先での動かし方・CLI / SDK 例を確認する | 第 4 章 |
| ZIP 以外の取り出し手段・手動オプションを確認する | 第 5 章・付録 A / B |

> [!TIP]
> **このガイドを最初から全部読む必要はありません。**
> Antigravity App などの AI 開発ツールのチャット欄へ、次の 1 文を送るだけで、AI が本ガイドに沿って対話しながら公開手続きを進めてくれます。
> ```text
> docs/guidelines/agent_distribution_guide.md に沿って、この案件の開発成果を公開したいです。最初に必要な確認から案内してください。
> ```

技術解説や手動コマンドの詳細は第 2 章以降の補足・付録にまとめています。

```mermaid
flowchart LR
    S1["Step 1: 方針選択<br/>P1/P2 と Z1/Z2"] --> S2["Step 2: チャット1発目<br/>配布文書・公開資産を作成"]
    S2 --> S3["Step 3: チャット2発目<br/>監査と成果物取り出し"]
    S3 --> S4["Step 4〜6: 公開・検証<br/>Pages設定・配布・確認"]
```

**図1：開発成果を配布・公開する全体フロー**

---

## 1. クイックスタート：チャット文だけで配布・公開する（Step 1〜Step 6）

> [!NOTE]
> **Antigravity 以外の AI開発ツール（Codex・Claude Code・Grok Build・GitHub Copilot）で開発している方へ**
> 本ガイドのチャット文および Python ツール（`tools/release_audit.py`・`tools/package_release.py`・`tools/office_io.py`）は、どの AI開発ツールからでもそのまま利用できます。開発時に `tools/setup_adapter.py` が配置した DADA 開発用入口ファイル（`AGENTS.md`・`CLAUDE.md`・`.cursor/rules/dada.mdc`・`.github/copilot-instructions.md`）は `tools/package_release.py` が自動除外するため、配布 ZIP への誤混入や構成 Z2 の `--map` 衝突は起きません。

### Step 1：最初に決めること 2 つ（配布パターン・ZIP 構成）

作業を始める前に、次の 2 つだけを決めます。

**① 非エンジニア向け配布パターンを選択する（P1 / P2）**

- **パターン P1（限定配布）**: 社内や特定顧客へ OneDrive / SharePoint / Google Drive の閲覧専用フォルダで配る。GitHub 公開設定は不要です。
- **パターン P2（一般公開）**: **GitHub Pages（GitHub が無償で提供する簡易 Web サイト公開機能）** を使い、一般利用者向けにダウンロードボタンと取扱説明書だけを置いた日本語の案内ページを公開して配る。（注）GitHub Free プランでは Public リポジトリが必要です。公開方式は **R1**（開発リポジトリを Public 化）か **R2**（配布専用 Public リポジトリへ転送・推奨）を選びます。

**② ZIP 構成を選択する（Z1 / Z2）**

まず、2 つの ZIP 構成の違いを示します。

- **構成 Z1（シンプル配布構成：プログラム本体／Antigravity 専用）**: 配布用の入口ファイルを同梱せず、プログラム本体や作成スキル（`.agents/skills/`）をはじめとする最小限の成果物だけをまとめる標準の ZIP 構成です。
- **構成 Z2（マルチ AI開発ツール対応構成）**: Z1 の中身に、**Antigravity・Codex・Claude Code・Grok Build・GitHub Copilot** 用の入口ファイル（`AGENTS.md` 等）と `release_config.json` を追加します。解凍直後から安全に自動起動できる ZIP 構成です。

次に、開発したものと配布先に合わせて選びます。

- **配布物が通常のプログラムの場合**: **構成 Z1** を選びます（どの AI開発ツールで開発した場合も同じです）。
- **配布物が AI の動作が必要なスキルを含むエージェント定義の場合**:
  - 配布先が **Antigravity のみ** の場合: **構成 Z1** を選びます（構成 Z2 でも動作します）。
  - 配布先に **Codex・Claude Code・Grok Build・GitHub Copilot** を含む場合: **構成 Z2** を選びます。Codex や Claude Code で開発し、同じ AI開発ツール利用者へ配る場合もこちらです。

---

### Step 2（チャット 1 発目）：配布用文書・取扱説明書・公開用資産を AI に作らせる

次のチャット文をそのまま貼り付けて送信してください。`[配布パターン]` と `[ZIP 構成]` の 2 箇所だけ Step 1 で決めた値へ書き換えます（まだコミットしない指示を含んでいます）。

```text
配布標準ガイド（docs/guidelines/agent_distribution_guide.md）に従い、
この案件の配布用文書・取扱説明書・公開用資産を一括で作成してください。
まだコミット・プッシュはしないでください。

- 配布パターン: [P1 限定配布 または P2 一般公開]
- ZIP 構成: [Z1 通常プログラム・Antigravity専用 または Z2 マルチAI開発ツール対応]

作成・更新してほしいもの:
1. 開発者向け（ルート直下）: README.md と LICENSE を案件に合わせて整備する。
   ※ パターン P2（一般公開）または配布用ページ URL がある場合は、非エンジニアが開発リポジトリを
   誤って開いたときの案内として、ルート README.md の冒頭 1 行目に
   「一般利用者向けダウンロード・導入ページはこちら（公開 URL）」の誘導リンクを必ず配置する。
2. 配布用（docs/dist/ に隔離作成）:
   - docs/dist/README_DIST.md（DADA 開発用語を入れず、第 4 章の動かし方と
     個人情報保護 4 項目を必ず明記する）
   - docs/dist/LICENSE_DIST.txt（ライセンス本文。既存 DADA スキルを同梱する場合は
     第三者ライセンス表示も保持する）
   - docs/templates/dist/USER_MANUAL_TEMPLATE.md から利用者向け取扱説明書を作り、
     第 3 章（6 ステップ構成・ターミナル起動の独立・コピー＆ペースト＋Enter 案内）、
     第 4 章「<ツール名>の基本的な使い方」（作業フォルダ相対パス省略説明・GUI / プログラム起動手順、
     および管理者付録の CLI・SDK）、個人情報保護 4 項目を含めたうえで、
     コピー＆ペースト対象（コマンドやチャット例文）のみトップレベルのコードブロックで記述し
     （手順図解・画面遷移・フォルダ構成は Markdown 表または Mermaid 図・画像で記述）、
     tools/office_io.py で docs/dist/manual.pdf へ PDF 変換する
     （PDF 上で薄灰色背景・枠線付きボックスとして強調表示される。長いコマンド行は 75〜80 桁で折り返す）
3. 構成 Z2 の場合のみ:
   - docs/templates/dist/ の AGENTS_DIST.md / CLAUDE_DIST.md / cursor_rules.mdc と
     release_config.example.json を docs/dist/ へコピーし、案件向けに調整する
     （release_config.example.json は docs/dist/release_config.json として保存）
4. パターン P2（一般公開）の場合のみ:
   - 公開方式 R1 のとき: docs/templates/dist/workflows/release.yml と pages.yml を .github/workflows/ へ作成する
   - 公開方式 R2（開発 Private ＋ 配布 Public・推奨）のとき: 開発用 Private リポジトリの .github/workflows/ に
     pages.yml を置かず（HTTP 404 失敗防止）、docs/dist/workflows/pages.yml へ隔離保管し Public 配布リポジトリへ転送する
     （pages.yml は Node.js 24 対応アクション版数を採用し、ステージング時の _site/index.html 内にある相対リンクを
     FIXED_ZIP_NAME の固定名 ZIP リリース直リンクへ自動置換する。/docs 丸ごと公開は厳禁）
   - docs/templates/dist/site/index.html を site/index.html へコピーして案件向けに書き換える
     （禁止開発用語 8 語: GitHub・リポジトリ・クローン・ブランチ・PR・コミット・マージ・Actions を
     コメント内も含め 0 件にする）

完了後、作成・更新したファイル一覧と、人間が確認・決定すべき箇所（権利者名、
ライセンス種別、学習利用オフ案内、連絡先、公開 URL）を箇条書きで報告してください。
```

AI から報告が返ってきたら、確認箇所をチェックして気になるところを直します。

---

### Step 3（チャット 2 発目）：安全監査のうえ「開発成果だけ」を取り出す

開発リポジトリから DADA 本体資産を除いた成果物だけを取り出します。

`tools/package_release.py` は `docs/dist/release_config.json` があれば自動で読み込み（構成 Z2）、なければ標準構成（構成 Z1）で動作するため、**構成 Z1・Z2 共通の 1 つのチャット文**で実行できます。AI が安全監査（`tools/release_audit.py`）と配布 ZIP 自動生成（`tools/package_release.py`）を実行します。

```text
配布する成果物の安全監査と配布 ZIP 作成を行ってください（構成 Z1 / Z2 共通・PYTHONDONTWRITEBYTECODE=1 と python -B を併用）。
1. python -B tools/release_audit.py --root . --scope all --summary を実行し、
   個人情報・秘密情報・Git 追跡済み削除ファイル・未署名実行ファイル（.bat / .ps1 / .exe）の混入がないか確認する
   （Git 履歴も確認可能なら --scope git-history も実行する。なお scope="all" 時は .gitignore 済み未追跡 .env が INFO 分離され、
   追跡済み .env や scope="dist"・判定不能時は安全側の FAIL 維持）。
   違反が見つかった場合は ZIP を作らずに報告して停止してください。
2. SW205 を確認し、既存 DADA スキルへの依存がある場合だけ同梱対象（--include または
   docs/dist/release_config.json の include）へ追加する。
3. docs/dist/release_config.json がある場合（構成 Z2）はその設定（--preset end-user・--map 等）を
   読み込み、ない場合（構成 Z1）は標準構成で、python -B tools/package_release.py の --dry-run により
   DADA 本体資産（tools/dada_upgrade.py・dada_sync.py を含む tools/dada_*.py）・.agents/DADA_VERSION・
   開発用入口ファイル 4 点・.git・.env.local が除外された同梱一覧を確認してください。
4. 問題なければ、--forbid-unsigned-scripts・--audit（マニュアル PDF がある場合は --require-manual、
   独自除外設定がある場合は --audit-config docs/dist/audit_config.json も）を
   有効にして dist/ へ本番 ZIP を生成してください（一般公開 P2 や固定名配布が必要な場合は
   バージョン付 ZIP と固定名 ZIP（--fixed-output）を同時生成する）。
   ※ .gitignore へ出力先 dist/ を追記するときは、docs/dist/ まで無視されないよう必ず先頭スラッシュ付きの /dist/ を指定してください。
5. 結果の SHA-256、出力ファイルパス、および解凍直後の構成を報告してください。
```

※ ZIP ではなくフォルダのまま取り出したい場合は、第 5 章（手段 M2 / M3）を使ってください。

---

### Step 4（パターン P2 の一般公開時のみ）：GitHub Pages を有効化する

パターン P1（限定配布）の方は Step 4 を飛ばして Step 5 へ進んでください。**GitHub Pages**（GitHub が無償で提供する簡易 Web サイト公開機能）をパターン P2（一般公開）で使うときだけ、**操作 A → 続けて操作 B の順**で、それぞれ **初回 1 回のみ** 設定を行います。

**【操作 A：GitHub（ブラウザ）で行う設定（初回 1 回のみ）】**

1. 公開方式 R1（開発リポジトリを Public 化）または R2（配布専用 Public リポジトリを作成）を準備する。
2. 対象リポジトリの **`Settings`** → **`Pages`** を開く。
3. **`Build and deployment`** の **`Source`** で **「GitHub Actions」** を選択する。

**【操作 B：AI開発ツール（Antigravity など）のチャットで行う設定（操作 A に続けて初回 1 回のみ）】**

4. 操作 A が終わったら、そのまま続けてチャットへ次を貼り付けて送信します。

```text
Step 2 で作成した .github/workflows/pages.yml・site/index.html・docs/dist/manual.pdf の
差分を確認し、問題なければ main ブランチへコミットして GitHub（origin）へプッシュしてください。
```

- **このチャットで行われること**: Step 2 で作成した 3 ファイル（`.github/workflows/pages.yml`・`site/index.html`・`docs/dist/manual.pdf`）を `main` ブランチへ送ります。数分待つと自動公開が完了し、同じ `Settings` → `Pages` 画面の上部に公開 URL（`https://<owner>.github.io/<repo>/`）が表示されます。

> [!CAUTION]
> **仕様書や設計書など内部資料の公開事故を防ぐため、操作 A では必ず「GitHub Actions」を選んでください。**
> フォルダを直接公開する設定（`docs` フォルダ全体の公開など）を選ぶと、内部資料まで外部から閲覧できてしまいます。上の **操作 A → 操作 B** の手順どおりに進めれば、公開用ページとマニュアル PDF だけが安全に公開されます。

---

### Step 5：配布・リリースを実行する（初回公開・バージョンアップ共通）

初回公開も、2 回目以降の改訂（バージョンアップ）も同じ手順で配布できます。

- **パターン P1（限定配布）**:
  - **初回配布**: 閲覧専用の共有フォルダ（OneDrive / SharePoint / Google Drive）へ、①最新版 ZIP、②`docs/dist/manual.pdf`、③空の `旧バージョン/` フォルダの 3 点を置きます。
  - **改訂配布（2 回目以降）**: 共有フォルダ内の旧版 ZIP と旧 PDF を `旧バージョン/` へ移動してから、Step 3 で作り直した最新版 ZIP と更新済み `docs/dist/manual.pdf` を差し替えます。
- **パターン P2（一般公開）**:
  - 改訂時は先に `site/index.html` の更新履歴や `docs/dist/manual.pdf` の更新内容を `main` ブランチへ反映しておきます。そのうえで、次のいずれかでリリースを起動します。
  - **AI チャットで起動（推奨）**: `[vX.Y.Z]` を今回のバージョン番号に書き換えて送信します。

```text
リリース用タグ [vX.Y.Z]（例: 初回テストは v0.1.0、正式版は v1.0.0、改訂時は v1.1.0）を作成し、
GitHub（origin）へプッシュしてください。
```

  - **GitHub 画面から手動起動**: リポジトリ画面の **`Actions`** タブ → 左側の `Release Package` → 右側の **`Run workflow`** ボタンを押す（必要に応じて `release_tag` を入力）。
  - **改訂時の注意**: 既存タグは再利用せず、必ず新しいバージョン番号を付けてください。固定名 ZIP（`*_latest.zip`）と公開 URL は変わらないため、利用者への URL 再案内は不要です。
  - **方式 R2（配布専用 Public リポジトリ）でのバージョンアップ標準手順**:
    - 開発用 Private リポジトリの `.github/workflows/` には `pages.yml` を配置せず（Pages 未設定による HTTP 404 失敗の防止）、**`docs/dist/workflows/pages.yml` へ隔離保管**したうえで配布専用 Public リポジトリへ最小 5 ファイルのみ転送します。配布専用リポジトリ直下 `README.md` は `docs/dist/README_DIST.md` の先頭へ「公開ページ誘導リンク 1 行」を付与します。
    - 最小 5 ファイル転送チェックリスト:
      1. `.github/workflows/pages.yml`（開発側の `docs/dist/workflows/pages.yml` から Public 配布側へ配置。Node.js 24 対応アクション版数を採用し、ステージング時 `_site/index.html` の `./downloads/app_latest.zip` を `FIXED_ZIP_NAME` で固定名 ZIP リリース直リンクへ自動置換する）
      2. `LICENSE`（配布用 `LICENSE_DIST.txt` から配置）
      3. `README.md`（`docs/dist/README_DIST.md` 先頭に公開ページ誘導リンク 1 行を付与）
      4. `docs/dist/manual.pdf`（事前検査済み）
      5. `site/index.html`（禁止開発用語 8 語 0 件・最新版数反映済み）
    - **PDF 生成・事前レイアウト検査**: `tools/office_io.py export` は `--format` を取らず出力拡張子で自動判定します。公開前に必ず `inspect` で `warnings=0` を確認してください。
      ```bash
      python -B tools/office_io.py export --input docs/dist/manual.md --output docs/dist/manual.pdf --summary
      python -B tools/office_io.py inspect --input docs/dist/manual.pdf
      ```
    - **方式 R2 バージョンアップ用チャット例文**:
      ```text
      docs/guidelines/agent_distribution_guide.md の方式 R2 手順に従い、vX.Y.Z を公開してください。
      1. manual.pdf を office_io.py export（--format 不要）で生成し、inspect で warnings=0 を確認する。
      2. package_release.py の版数同期 [WARN] が 0 件であることと安全監査（audit）合格を確認する。
      3. 配布専用 Public リポジトリへ最小 5 ファイル（README.md 冒頭誘導リンク付与）のみ転送し、
         vX.Y.Z タグ＋gh release create でアセット 3 点を公開する。
      ```
  - **Worktree・サンドボックス環境の運用注意**:
    - 一時クローン先は親ディレクトリが参照不能になりやすいため、ツール所定のスクラッチ領域または OS 一時ディレクトリ（完了後削除）を使用します。
    - Worktree 環境では `.git` 参照がワークスペース外を指すため `release_audit.py` の履歴走査が `warning_unavailable` になります。通常クローンまたは CI 側で `--scope git-history` を実行して担保し、`main` マージ時はメインリポジトリ側（`git -C <main-repo>`）で操作してください。
  - **方式 R1（既存開発リポジトリ公開）の補足**:
    - 既存リポジトリに同名タグ（例: `v4.8.0`）が既にある場合は、上書きせず新しいタグ（例: `v5.0.0`）を発行するか、`Actions` タブの `Release Package` から `workflow_dispatch`（`Run workflow`）を手動起動してください。
    - 初回 Pages 設定（Step 4 操作 A）より先にワークフローが走って失敗した場合は、操作 A 完了後に `Actions` タブ → `Deploy Download Page` → **`Run workflow`**（または再実行）を行ってください。
    - `.github/workflows/release.yml` では `__pycache__` 誤検知防止のため `PYTHONDONTWRITEBYTECODE: "1"` と `python -B` を既定にしています。従来型プログラム案件で `unittest` を回す場合は、**(パターン A・導入先分離構成推奨)** `python -B -m unittest discover -s tests/app`（または `-p "test_<project>*.py"`）で実行するか、**(パターン B・全件回帰)** Office 依存 7 パッケージ（`python-docx openpyxl python-pptx pypdf pdfplumber reportlab pillow`）を導入してから `python -B -m unittest discover -s tests` を実行してください。

---

### Step 6：公開後の受け入れ検証を行う

利用者へ URL や共有フォルダを案内する前に、必ず次の 4 点を確認します。

1. **Actions 完了確認（P2 のみ）**: リリース用とページ公開用のワークフローがどちらも緑色（成功）になり、アセット 3 点（固定名 ZIP・版付 ZIP・マニュアル PDF）が公開されたか確認する。
2. **未ログイン確認（P2 のみ）**: ブラウザを**シークレットウィンドウ（GitHub 未ログイン状態）**で開き、公開 URL が認証なしで表示されるか確認する。
3. **ワンクリック取得・展開確認**: ZIP を取得し、Windows の **「右クリック → すべて展開」** で展開して、直下に `README.md`・`LICENSE`・マニュアル PDF・必要ファイルが揃っているか確認する。
4. **PDF 表示品質確認**: マニュアル PDF を開き、長いコマンド行が右端で見切れていないか全ページを目視確認する。

---

## 2. 補足 1（技術情報）：配布の基本設計と「なぜ分けるのか」

> [!NOTE]
> **ここから先（第 2 章〜付録）は技術解説・補足情報です。** 通常の手順は第 1 章のチャット文だけで完了できます。

開発リポジトリには、**「DADA プロセス本体の資産」** と **「開発した成果物（＋開発文書）」** が同居しています。配布時は元の開発リポジトリ（今後のマイナ改訂用）を手元に残し、開発成果だけを取り出します。

### 2.1 Workspace 用と配布用の 2 系統 `README` / `LICENSE` 管理

開発リポジトリ直下には開発者・保守者向けの `README.md` と `LICENSE` を置きます。利用者へ渡す専用文書は **`docs/dist/README_DIST.md`** と **`docs/dist/LICENSE_DIST.txt`** に分けて管理し、ZIP 生成時に直下の `README.md` / `LICENSE` へ自動で名前を変えて同梱します。

**表1：開発対象別の「取り出すもの」と「除外するもの」**

| 開発対象 | 取り出すもの（配布・運用に使う成果） | 除外するもの（DADA 本体の開発用資産） |
| :--- | :--- | :--- |
| **従来型プログラム** | ソースコード（`src/` 配下）、依存定義（`requirements.txt` / `package.json`）、案件用テスト（`tests/app/` または案件用 `tests/`）、必要な開発文書（`docs/artifacts/` や `docs/artifacts/office/`）、**`docs/dist/README_DIST.md` → ZIP 直下 `README.md`・`docs/dist/LICENSE_DIST.txt` → ZIP 直下 `LICENSE`** | `.agents/AGENTS.md`、`.agents/DADA_VERSION`、DADA 開発用入口ファイル（`AGENTS.md`・`CLAUDE.md`・`.cursor/rules/dada.mdc`・`.github/copilot-instructions.md`）、`.agents/skills/`、`docs/guidelines/`、`docs/templates/`、`docs/examples/`、`docs/process/`（一時生成物 `phase4_evidence.json`・`change_packet.md` 含む）、`docs/dist/`（元パス）、`tools/dada_*.py`（`dada_upgrade.py`・`dada_sync.py` 含む）・`tools/package_release.py`、開発用ルート `README.md` / `LICENSE`、`tests_template/`、`scratch/`、`.env` / `.env.local` / `.git/` |
| **エージェント定義** | 開発したスキル（`.agents/skills/<作成スキル>/`）、専用ルール（作成時）、専用補助ツール（例: `tools/<専用ツール>`）、案件用テスト（`tests/app/` または案件用 `tests/`）、依存定義、評価記録・開発文書（`docs/artifacts/`・`docs/process/eval_report.md`）、**`docs/dist/README_DIST.md` → ZIP 直下 `README.md`・`docs/dist/LICENSE_DIST.txt` → ZIP 直下 `LICENSE`** | DADA 本体の `.agents/AGENTS.md`、`.agents/DADA_VERSION`、DADA 開発用入口ファイル（`AGENTS.md`・`CLAUDE.md`・`.cursor/rules/dada.mdc`・`.github/copilot-instructions.md`）、DADA 標準スキル 17 本（`dada-process/` ほか ※依存スキルのみ明示同梱）、`docs/guidelines/`、`docs/templates/`、`docs/process/`（一時生成物含む）、`docs/dist/`（元パス）、`tools/dada_*.py`（`dada_upgrade.py`・`dada_sync.py` 含む）・`tools/package_release.py`、開発用ルート `README.md` / `LICENSE`、`tests_template/`、`scratch/`、`.env` / `.env.local` / `.git/` |

> [!NOTE]
> 配布先へ DADA 本体の `.agents/AGENTS.md` や `dada-process/`、開発用入口ファイルが混ざると、利用者が起動したときに開発工程（Phase 0〜5）が誤って動き出します。この誤起動を防ぐため、`tools/package_release.py` はこれらを既定で自動除外します。

### 2.2 なぜ配布用ファイルを `docs/dist/` に隔離するのか（2 つの衝突防止）

1. **開発用 `README.md` を書き換えてもテストが壊れない**: DADA テンプレート自身の `README.md` を点検するテストは `tests_template/` へ分離済です。そのため、ルート `README.md` を案件用へ書き換えても `python -B -m unittest discover -s tests`（導入先分離構成では `-s tests/app`）は衝突・スキップなしで完走します。
2. **開発中の AI ルールと配布先用の AI ルールがぶつからない**: 配布用入口ひな形（`AGENTS_DIST.md` / `CLAUDE_DIST.md` / `cursor_rules.mdc`）を開発ルート直下へ `AGENTS.md` として直接置くと、開発側のルールと競合します。開発中は `docs/dist/` に隔離し、ZIP 生成時だけ `--map` で所定位置へ配置します（Codex 等で開発時に `setup_adapter.py` が生成した開発用入口ファイルは `tools/package_release.py` が自動除外するため衝突しません）。

### 2.3 個人情報・機密データの保護（流出 3 ケースと必須記載 4 項目）

情報流出は「Git にコミットしない」だけでは防げず、①チャット欄への直接入力、②AI が参照する `docs/` 配下への混入、③テスト用ダミーファイルへの実在データ混入の 3 ケースで起きます。

配布用 `docs/dist/README_DIST.md`・入口ファイル・利用者向けマニュアルには、次の **必須 4 項目** を必ず明記してください。

1. **契約・学習利用オフ**: 契約プランの学習利用オフ設定（Zero Data Retention）の事前確認。
2. **実在原本の入力禁止**: 実在する個人情報や機密原本をチャットや添付ファイルで直接入力しない。
3. **匿名化とローカル分離**: クラウド AI への入力は匿名化・マスキング・集計数値にとどめ、生ファイル処理はローカルツール側で完結させる使い分け。
4. **機密・外部共有除外**: `.env` / `.env.local` や顧客原本ファイルを外部共有・配布フォルダへ残さない除外管理。

---

## 3. 補足 2：非エンジニア配布パターン・ひな形・安全チェック

### 3.1 配布パターンの比較（P1：限定配布 vs P2：一般公開）

**表2：非エンジニア向け配布パターン選択基準**

| 項目 | パターン P1：限定配布（秘匿性重視） | パターン P2：一般公開（広く配布） |
| :--- | :--- | :--- |
| **主な配布基盤** | OneDrive / SharePoint / Google Drive の**閲覧専用フォルダ** | **GitHub Releases 固定直リンク** ＋ **GitHub Pages（無料 Web 公開機能）の案内ページ** |
| **利用者のアカウント要件** | 社内アカウントまたは共有リンク閲覧権限（編集権限なし） | **GitHub アカウント不要**（未ログインで取得可能） |
| **配置物の 3 点セット** | ①最新版 ZIP、②マニュアル PDF、③`旧バージョン/` フォルダ | ①固定名 ZIP（`*_latest.zip`）、②版付 ZIP（`*_vX.Y.Z.zip`）、③マニュアル PDF |
| **更新時の運用** | 旧版を `旧バージョン/` へ移し、最新版 ZIP と PDF を差し替え | タグ（`v*`）プッシュでアセット 3 点とページを自動更新（URL 不変） |
| **向いている案件** | 社内限定ツール、顧客固有業務、機密ルールを含む案件 | オープンソース配布、社外パートナーや不特定多数への公開案件 |

> [!WARNING]
> **非推奨：非エンジニアへ「GitHub Releases 画面」を直接案内しない**
> 「GitHub Releases 画面」とは、`https://github.com/yamaPiT/DADAProcess` のような GitHub の Web リポジトリ画面から開く一覧ページ（例：`https://github.com/<owner>/<repo>/releases`）のことです。英語 UI が中心で、下部に **`Source code (zip)`** という紛らわしい自動リンクが並びます。誤って開くと配置変換やマニュアル同梱のない生ソースが落ちて動かないため、一般公開（P2）では必ず `site/index.html` の日本語案内ページだけを案内してください。

**窓口分離ルール**: 開発者向けルート `README.md` の冒頭 1 行目に、公開ページへの誘導リンクを置きます。利用者向け `site/index.html` からは、開発用語 8 語（`GitHub`・`リポジトリ`・`クローン`・`ブランチ`・`PR`・`コミット`・`マージ`・`Actions`）を完全に排除します。

### 3.2 `docs/templates/dist/` のひな形 4 点と初心者向け用語解説

通常の開発（Phase 1〜4）直後には、配布ページやワークフローはまだ作られておらず、`docs/templates/dist/` に「ひな形（見本）」だけが置かれています。第 1 章 Step 2 のチャット文で AI に作成・調整させます。

**表3：`docs/templates/dist/` に最初からあるひな形 4 点の役割**

| ひな形（最初からあるもの） | Step 2 で AI が作る先 | 何をしてくれるか |
| :--- | :--- | :--- |
| **リリース自動化レシピ**<br>（`docs/templates/dist/workflows/release.yml`） | `.github/workflows/release.yml` | タグ送信や手動実行をきっかけに、検証・安全監査・ZIP 生成を行い、固定名 ZIP・版付 ZIP・PDF の 3 点を公開する |
| **公開ページ自動配信レシピ**<br>（`docs/templates/dist/workflows/pages.yml`） | `.github/workflows/pages.yml` | `site/` 配下と最新マニュアル PDF だけを選び、GitHub Pages（無料 Web 公開機能）へ自動公開する |
| **一般利用者向け日本語ダウンロード画面**<br>（`docs/templates/dist/site/index.html`） | `site/index.html` | 開発用語ゼロの日本語案内ページ。大きなボタン 2 つ（ZIP・PDF）、導入 3 ステップ、更新履歴を表示する |
| **一般利用者向け取扱説明書のひな形**<br>（`docs/templates/dist/USER_MANUAL_TEMPLATE.md`） | `docs/dist/` で編集 → `docs/dist/manual.pdf` | 標準 7 章＋管理者付録のマニュアル雛形。PDF 化して ZIP 直下と公開ページへ載せる |

- **`.github` の場所**: ご自身の PC のローカルリポジトリ（作業フォルダ／ワークツリー）直下に置く隠しフォルダ `.github/workflows/` のことです。
- **`.yml` を「利用する」とは**: 手元で実行するプログラムではなく、`.github/workflows/` に置いて GitHub へ送っておくと、GitHub のクラウド側が条件に応じて自動処理を実行する設定ファイルです。
- **`v*` タグ送信と `workflow_dispatch` 手動実行**: タグ送信は `v0.1.0` のような印を付けて GitHub へ送る操作です（AI チャットへ依頼可能）。手動実行は GitHub の **`Actions`** タブ → 左のワークフロー名 → 右の **`Run workflow`** を押して起動する操作です。

### 3.3 公開・配布前の必須安全チェック項目

Step 3 の安全監査（`tools/release_audit.py`）では、表4の 5 項目を重点確認します。

**表4：公開・配布前の必須安全チェック項目**

| 確認項目 | 確認内容 | 検出時の対処 |
| :--- | :--- | :--- |
| **`docs/target/` 実案件データ** | `private/` や `samples/` に実在顧客データ・原本がないか | 削除し、架空サンプル（`example.com`・ゼロ埋め番号）へ置換 |
| **秘密情報（`.env` / 鍵）** | `.env`・`.env.local`・`*.pem`・API キー文字列の有無 | 即削除、`.gitignore` 登録、漏洩疑い時はキー再発行 |
| **一時生成物・未署名実行ファイル** | `__pycache__`・`.pyc`・`.bat` / `.ps1` / `.exe` の有無 | キャッシュ削除、配布対象からの除外 |
| **個人ホームパス・個人情報** | 実名入りホームパス・電話番号・メール・12/13桁番号 | `<user>` をはじめとする抽象表現や架空値へ置換 |
| **Git 履歴残留確認** | `--scope git-history` や `git log --all --stat` で過去混入確認 | 履歴書き換え、または方式 R2 の新規 Public リポジトリへ転送 |

---

## 4. 補足 3：取扱説明書へ必ず記載する「基本的な使い方（配布先での動かし方）」

本章の起動手順は、第 1 章 Step 2 のチャット文で **利用者向け取扱説明書（`docs/dist/manual.pdf` および `docs/dist/README_DIST.md`）へ必ず書き込まれます**。一般利用者向け本文には GUI 起動手順だけを平易に書き、CLI / SDK 手順は管理者付録へ分けます。

### 4.1 従来型プログラムの動かし方

従来型プログラム（Python / TypeScript / C / Java）は、DADA プロセスや AI 開発環境に依存せず、各言語の標準ランタイムだけで動作します。

- **Python**: `pip install -r requirements.txt` で依存を導入し、`python src/main.py` を実行します（配布形式によっては `PyInstaller` 実行ファイル化）。
- **TypeScript / Node.js**: `npm install` を実行し、ビルド・起動コマンドを実行します。
- **C / Java**: コンパイル済みの実行バイナリや JAR ファイルを配布先環境で実行します。

### 4.2 エージェント定義の動かし方（GUI アプリ / CLI / SDK）

1. **GUI アプリで対話実行（一般利用者向け）**: 展開したフォルダを Antigravity App や他社クライアント（Codex / Claude Code / Grok Build / GitHub Copilot）で開きます。チャット欄へスキル名や目的を入力します（設定案内: [`multi_tool_setup_guide.md`](multi_tool_setup_guide.md)）。全作業で常時使う場合は `.agents/skills/<作成スキル名>/` をユーザー共通配置先（例：Antigravity なら `~/.gemini/config/skills/<作成スキル名>/`）へコピーします。
2. **CLI で実行（管理者向け・自動実行にも対応）**: 展開したフォルダへ `cd` し、対話または非対話で起動します（初回サインイン必須）。

**表5：CLI 実行コマンド一覧**

| 環境 / CLI | 対話モード起動 | 非対話（GUI なし・ワンショット）実行の例 |
| :--- | :--- | :--- |
| **Antigravity CLI（`agy`）** | `agy` | `agy -p "<スキル名> を使って入力ファイルを処理して"` |
| **Codex CLI（`codex`）** | `codex` | `codex exec "<スキル名> を使って入力ファイルを処理して"` |
| **Claude Code CLI（`claude`）** | `claude` | `claude -p "<スキル名> を使って入力ファイルを処理して"` |
| **GitHub Copilot CLI（`copilot`）** | `copilot` | `copilot -p "<スキル名> を使って入力ファイルを処理して"` |

※ ファイル編集やコマンド実行を自動化するときは権限オプションを併用します（例：Codex `-s workspace-write`、Claude Code `--allowedTools "Read,Edit,Bash"`、Copilot `--allow-tool`）。最新フラグは `<cli> --help` で確認し、信頼できるフォルダ内でのみ使ってください。

3. **SDK でプログラムへ組み込む（開発者向け応用）**: [Antigravity Python SDK](https://github.com/google-antigravity/antigravity-sdk-python)（`pip install google-antigravity`）に代表される SDK を使うと、Python スクリプトや業務バックエンドから直接エージェントを呼び出せます。

---

## 5. 補足 4：ZIP 以外の取り出し手段（手段 M2 / M3）

通常は第 1 章 Step 3 の ZIP 生成（手段 M1：`tools/package_release.py`）を使いますが、フォルダのまま取り出したい場合だけ以下を選びます。

- **手段 M2（AI にフォルダ抽出させる）**: 次のチャット文を貼り付けます。

```text
PYTHONDONTWRITEBYTECODE=1 と python -B を併用して事前に release_audit.py --root . --scope all --summary の合格を確認したうえで、
SW205 の構成一覧から、DADA 本体資産（.agents/AGENTS.md・.agents/DADA_VERSION・DADA 標準スキル群・
tools/dada_*.py［dada_upgrade.py・dada_sync.py 含む］・docs/guidelines/・docs/process/・tests_template/・scratch/）を除いた成果物
（案件テストは tests/app/ を保持）だけを ../release_<プロジェクト名>/ へ取り出してください。
あわせて docs/dist/README_DIST.md を README.md へ、docs/dist/LICENSE_DIST.txt を
LICENSE へリネーム同梱してください。
```
- **手段 M3（手動コピー）**: ソースコード・作成スキル・専用ツール・依存定義・必要文書を手動で別フォルダへコピーし、直下に `README.md` と `LICENSE` をリネーム配置します（既存 DADA スキル依存時は `tools/export_skillset.py` も利用可）。

---

## 付録：開発者・AI 向け技術リファレンス（手動実行・設定詳細）

> [!NOTE]
> 通常は第 1 章のチャット文で AI へ任せれば完結します。本付録は、コマンドを手動実行したいときや `release_config.json` を直接調整したいときだけ参照してください（既存 DADA スキル依存時は `SW205` 記載に基づき AI が `--include` へ自動追加します）。

### 付録 A：`tools/package_release.py` の主なオプションと設定キー

基本オプションは、①配置先を変える `--map SRC:DST`、②設定読込の `--config`（既定 `docs/dist/release_config.json` 自動読込、`--no-config` で抑止）、③開発補助や `docs/artifacts/` を追加除外する `--preset end-user` です。安全公開向けオプションは次のとおりです。

**表A-1：安全公開向け CLI オプションおよび `release_config.json` 対応キー**

| CLI オプション | `release_config.json` キー | 型 / 動作 | 失敗時終了コード |
| :--- | :--- | :--- | :--- |
| `--fixed-output <パス>` | `fixed_output`（文字列 / `null`） | `--output` と同一 SHA-256 の固定名 ZIP を同時出力する | `2`（空パス・不正値時） |
| `--require-manual` | `require_manual`（真偽値 `true`/`false`） | ZIP 直下にマニュアル PDF（`*.pdf`）が 1 件以上あるか必須検証する | `1`（PDF 不在時は停止） |
| `--forbid-unsigned-scripts` | `forbid_unsigned_scripts`（真偽値 `true`/`false`） | 未署名スクリプト（`.bat` / `.ps1` / `.exe`）の同梱を拒否する | `1`（対象列挙し停止） |
| `--audit` | （CLI フラグとして指定） | 生成前に `tools/release_audit.py`（`scope="all"`）を実行し、違反時は停止する | `1`（監査違反・`.gitignore` 誤除外時） |
| `--audit-config <パス>` | `audit_config`（文字列 / `null`） | `--audit` 時に `release_audit.py` へ渡す設定 JSON（未指定時は `docs/dist/audit_config.json` を自動読込） | `2`（不在・JSON 破損時） |

### 付録 B：手動実行コマンド例と解凍後構成

```bash
# 安全監査（全体 / Git 履歴）
python -B tools/release_audit.py --root . --scope all --summary
python -B tools/release_audit.py --root . --scope git-history --summary

# 構成 Z1（通常プログラム／Antigravity 専用エージェント定義）
python -B tools/package_release.py --root . --output dist/my_release.zip --dry-run
python -B tools/package_release.py --root . --output dist/my_release.zip

# 構成 Z2（マルチクライアント配布＋再現設定 docs/dist/release_config.json）
python -B tools/package_release.py --root . --dry-run
python -B tools/package_release.py --root . --output dist/my_agent_v1.0.0.zip \
  --fixed-output dist/my_agent_latest.zip \
  --require-manual --forbid-unsigned-scripts --audit
```

**表A-2：解凍後のフォルダ直下構成（構成 Z2 の例）**

| パス | 配置元 | 備考 |
| :--- | :--- | :--- |
| `README.md` | `docs/dist/README_DIST.md` | 自動配置 |
| `LICENSE` | `docs/dist/LICENSE_DIST.txt` | 自動配置 |
| `AGENTS.md` | `docs/dist/AGENTS_DIST.md` | `--map` 配置 |
| `CLAUDE.md` | `docs/dist/CLAUDE_DIST.md` | `--map` 配置 |
| `.cursor/rules/app.mdc` | `docs/dist/cursor_rules.mdc` | `--map` 配置 |
| `.agents/skills/<作成スキル>/` | 正本スキル | 入口ファイルから参照 |
| `manual.pdf` | 公開用マニュアル PDF | `--require-manual` 検証対象 |

※ 利用者向けマニュアルでは、コピー＆ペースト対象以外の構成説明や手順図解にコードブロックを使わず、上表のように Markdown 表または Mermaid 図・画像を使用します。
