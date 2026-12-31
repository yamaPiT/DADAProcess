<!-- UNIT-013 / REQ-007 -->

# 他ツール向け DADA プロセス導入・自己カスタマイズガイド (Multi-Tool Setup Guide)

利用者は通常 [`README.md`](../../README.md) 第 7 章の 1 発チャット文を貼るだけで完了します。本ガイドは、その指示を受けた他ツールの LLM 自身が読んで実行するための詳細仕様です。

対象環境は **Codex（OpenAI）・Claude Code（Anthropic）・Grok Build（旧 Cursor）・GitHub Copilot** です。自己カスタマイズ手順と Google `Gemini Decision 2` 共通利用案内に加え、モデル配分・並列抑止ルールとバージョンアップ追従手順を定めます。

本ガイドに基づく環境診断・入口ファイル生成・設定支援・モデル切替方針の回答時は、応答冒頭に思考過程 3 項目（**①現在地 ②判断の根拠 ③次の一手**）を必ず明示してください。

**目的別ジャンプ目次**

| やりたいこと | 読むべき章 |
| :--- | :--- |
| 対応ツールと設定ファイル配置先を調べる | 第 1 章 |
| 他ツール向けの自律初期設定手順を実行する | 第 2 章 |
| 共通API（Decision 2）とモデル配分を確認する | 第 3〜4 章 |
| バージョンアップ追従とトラブル対処を確認する | 第 5 章以降 |

---

<a id="対応ツール一覧"></a>
## 1. 対応ツール一覧と設定ファイル配置先

`AGENTS.md` と Agent Skills（`.agents/skills/<name>/SKILL.md`）のオープン標準に対応しているため、コア資産（`.agents/`・`docs/`・`tools/`）を書き換えずに利用できます。

| ツール | プロジェクトルール（常時読込先） | グローバルルール配置先（基本法） | `.agents/skills/` の認識 |
| :--- | :--- | :--- | :--- |
| **Codex（OpenAI）** | ルート直下 `AGENTS.md` | `~/.codex/AGENTS.md` | 自動認識（コピー不要） |
| **Claude Code（Anthropic）** | ルート直下 `CLAUDE.md` | `~/.claude/CLAUDE.md` | `.claude/skills/` または `CLAUDE.md` で案内・リンク |
| **Grok Build（旧 Cursor）** | `AGENTS.md` / `.cursor/rules/*.mdc`（互換パス） | Settings の User Rules | 自動認識（コピー不要） |
| **GitHub Copilot** | `AGENTS.md` / `.github/copilot-instructions.md` | `~/.copilot/copilot-instructions.md` | 自動認識（コピー不要） |

---

<a id="自己カスタマイズプロトコル"></a>
## 2. 他ツール LLM 向け自己カスタマイズプロトコル（自律初期設定手順）

Codex / Claude Code / Grok Build / GitHub Copilot 上の LLM は、本ガイドを読み込んだうえで `tools/setup_adapter.py` を実行し、薄い入口ファイルの生成と環境診断を自律的に進めます。スキル本文や憲法本文を複製してはなりません。

### 2.1 Step 1：環境診断（`setup_adapter.py check`）

まず以下のコマンドで、必須環境と推奨環境を区分診断します。

```bash
# 区分別の詳細診断表を表示
python tools/setup_adapter.py check --root .

# 1 行サマリのみで確認する場合
python tools/setup_adapter.py check --root . --summary
```

- **診断区分と終了コード（`SW205` 表 5-9 準拠）**:
  - **必須項目（欠落時は終了コード `1`）**: Python 3.8 以上、Git、`.gitignore`（必須除外 4 項目：`docs/process/.verify_cache.json`・`docs/process/check_report.md`・`docs/process/agent_def_check_report.md`・`docs/process/.style_snapshots/`、および先頭スラッシュなし `dist/` 誤除外検知）。
  - **v7.3.6 推奨 `.gitignore` 項目（既定 `[WARN]`・`--strict-gitignore` 指定時は終了コード `1`）**: `docs/process/phase4_evidence.json`・`docs/process/change_packet.md`。
  - **推奨項目（未導入時は警告のみ・終了コード `0`）**: `janome`（日本語形態素詳細解析用）、`GEMINI_API_KEY`（Decision 2 / Decision 1 利用可否。**生値は一切表示せず** `configured (env)` / `configured (.env.local)` / `configured (.env)` / `not configured` の状態文字列のみ出力）。
  - **終了コード `2`**: 不正なコマンド・引数、または存在しない `--root` 指定時。
- 終了コード `1` の場合は入口ファイル生成や開発開始へ進まず、不足している必須項目（特に `.gitignore` の必須除外項目）の解消手順をユーザーへ案内してください。

### 2.2 Step 2：薄い入口ファイルの生成（`setup_adapter.py generate`）

環境診断が終了コード `0` で通過したら、対象クライアント向けの薄い入口ファイルを生成します。

```bash
# 実行環境（パス・環境変数ヒント）を自動判定して生成（未検出時は 4 クライアントすべて）
python tools/setup_adapter.py generate --root . --client auto --summary

# クライアントを明示指定して生成（codex | claude | grok | copilot | all）
python tools/setup_adapter.py generate --root . --client codex
```

| `--client` 指定値 | 生成される入口ファイル（1 対 1 固定） | 組み込まれる内容 |
| :--- | :--- | :--- |
| `codex` | `AGENTS.md` | `.agents/AGENTS.md`・`.agents/skills/` 参照＋パターン B 並列抑止ルール |
| `claude` | `CLAUDE.md` | `.agents/AGENTS.md`・`.agents/skills/` 参照＋パターン A 軽量委譲・昇格ルール |
| `grok` | `.cursor/rules/dada.mdc` | `.agents/AGENTS.md`・`.agents/skills/` 参照＋パターン B/C 並列抑止ルール（旧 Cursor 互換規約踏襲） |
| `copilot` | `.github/copilot-instructions.md` | `.agents/AGENTS.md`・`.agents/skills/` 参照＋パターン B/C 並列抑止ルール |
| `auto` | リポジトリ内ヒント／環境変数から検出（未検出時は 4 クライアントすべて） | `.agents/AGENTS.md`・`.agents/skills/` 参照＋該当クライアントのモデル配分ルール |
| `all` | 4 ファイル（`AGENTS.md`・`CLAUDE.md`・`.cursor/rules/dada.mdc`・`.github/copilot-instructions.md`）すべて | 4 クライアントそれぞれの参照＋モデル配分ルール |

- **既存ファイルの上書き保護（`--force` なし既定動作）**:
  - 対象の入口ファイルがすでに存在する場合、`--force` を付けずに実行すると **上書きせず保護スキップ（終了コード `0`）** します。生成予定内容と差分がある場合は `[SKIP][WARN]` と追加・削除行数が表示されます。
  - **禁止事項**: AI は人間の明示的な承認なしに `--force` を付けて既存ファイルを上書きしてはなりません。差分が検出された場合は内容をユーザーへ報告し、人間の承認を得た後のみ `--force` を付けて `python tools/setup_adapter.py generate --root . --client <name> --force` を実行してください。

### 2.3 Step 3：結果報告と推奨設定の案内

生成（または保護スキップ）した結果、必須・推奨環境の診断ステータス、および未設定の推奨項目（特に第 4 章の `Gemini Decision 2`）の設定案内をユーザーへ簡潔に報告します。

<a id="移行方法チャットに貼るだけ"></a>
### 2.4 参考：チャットに貼るだけで LLM に導入を指示するプロンプト

利用者が初めて他ツールでリポジトリを開いた際は、以下のプロンプトをチャットへそのまま貼り付けて初期設定を指示できます。

```text
このリポジトリはAntigravity App向けに設計されたDADAプロセスの資産です。

【指示】
既存の資産（.agents/、docs/、tools/）は一切変更・削除せず維持した上で、この環境（Codex / Claude Code / Grok Build / GitHub Copilot）でDADAプロセスが動作する案内ファイル（ルール・スキル参照設定）だけを新規作成してください。

【厳守要件】
1. ルール本文やスキル定義を複製せず、tools/setup_adapter.py（またはルート直下の AGENTS.md / CLAUDE.md / .cursor/rules/dada.mdc / .github/copilot-instructions.md 等）から既存の `.agents/AGENTS.md` と `.agents/skills/` を参照する形にしてください。
2. まず `python tools/setup_adapter.py check --root .` と `python tools/setup_adapter.py generate --root . --client auto` を実行し（既存ファイルがある場合は `--force` を使わず差分を確認）、新規作成した設定ファイル・診断結果・この環境での起動手順を簡潔に報告してください。
3. この環境のモデル切替仕様（docs/guidelines/model_allocation_guide.md のパターン A/B/C）に合わせ、案内ファイルへ「この環境でのモデル配分・並列抑止ルール（Claude Code は軽量サブエージェント指定、Codex / Grok Build / Copilot は並列・/swarm を行わず順次実行＋フェーズ切替時の手動モデル／推論強度切替）」を組み込んでください。
```

---

<a id="antigravity-app-の各種設定を他のツールで行う方法"></a>
## 3. Antigravity App の各種設定（1〜6）を他ツールで行う方法

- **1. Git・3. Python・6. Gemini API キー（OS 環境変数 / `.env.local`）**: OS 共通・Python スクリプト直接参照のため、**どのツールでもそのまま共通利用** できます。Worktree 利用時は、OS 環境変数 `GEMINI_API_KEY` の設定か Worktree 直下への `.env.local` 配置を行ってください。
- **2. 自律型時の確認ダイアログ解除（作業ブランチ作成後に設定）**:
  - **Codex**: 設定ファイル `~/.codex/config.toml`（Windows は `C:\Users\<ユーザー名>\.codex\config.toml`）へ以下を追記すると、確認ダイアログなしでワークスペース内の編集・検証を進められます（1 回限りの CLI 実行時のみ `--full-auto` でも可）。
    ```toml
    approval_policy = "never"
    sandbox_mode = "workspace-write"
    ```
  - **Claude Code**: プロジェクト直下の `.claude/settings.local.json` に以下を記述すると、検証コマンドとファイル操作だけを安全に事前許可できます。対話画面で `Shift` + `Tab` を押すと、確認モード（毎回確認 ↔ 自動承認）を一時切替できます。
    ```json
    {
      "permissions": {
        "allow": [
          "Read",
          "Edit",
          "Write",
          "Bash(python tools/*)",
          "Bash(python -m unittest *)",
          "Bash(git status)",
          "Bash(git diff *)",
          "Bash(git add *)",
          "Bash(git commit *)"
        ],
        "deny": [
          "Bash(git push --force*)",
          "Bash(rm -rf *)"
        ]
      }
    }
    ```
  - **Grok Build（旧 Cursor）**: Settings の **Auto-Run**（または権限設定）を有効化し、Allowlist に `python` / `pytest` / `git` を追加
  - **GitHub Copilot**: VS Code の `chat.tools.autoApprove` または Copilot CLI `--allow-all-tools`
- **4. ユーザー共通ルール（Global Rules）**: 以下の「`Antigravity Global Rules (基本法)`」にある `[あなたの名前]` と `[AIの名前]` を書き換え、YAML フロントマターや見出しの追加変更を加えず各ツールの共通設定へそのまま配置してください（`~/.gemini/GEMINI.md` を作成済みの場合は、その内容をコピーして使えます）。なお、DADA 固有のルールはプロジェクト側の `.agents/AGENTS.md` に分離されているため、グローバルルールへは書かないでください。
  - **Codex**: `~/.codex/AGENTS.md`
  - **Claude Code**: `~/.claude/CLAUDE.md`
  - **Grok Build（旧 Cursor）**: Settings の User Rules
  - **GitHub Copilot**: `~/.copilot/copilot-instructions.md`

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

- **5. `context7` MCP 設定（任意）**: 同じ API キーを各ツール設定へ追加します。

| ツール | `context7` 設定先 / コマンド |
| :--- | :--- |
| **Claude Code** | `claude mcp add context7 -- npx -y @upstash/context7-mcp --api-key YOUR_API_KEY`（または `.mcp.json`） |
| **Grok Build（旧 Cursor）** | `.cursor/mcp.json` または `~/.cursor/mcp.json`（互換パス。Antigravity と同じ `"mcpServers"` 形式） |
| **GitHub Copilot** | `.vscode/mcp.json`（最上位キー `"servers"`、`"type": "stdio"` を付与） |
| **Codex** | `~/.codex/config.toml` に `[mcp_servers.context7]`、`command = "npx"`、`args = ["-y", "@upstash/context7-mcp", "--api-key", "YOUR_API_KEY"]` |

---

<a id="decision2-共通利用案内"></a>
## 4. Google `Gemini Decision 2`（`GEMINI_API_KEY`）の他ツール共通利用案内

### 4.1 Antigravity 非依存で全ツールに共通で機能する仕組み

DADA プロセスの検証・評価ツール（`tools/asdoq_lint.py`・`tools/dada_verify.py`・`tools/eval_harness.py`）は、Python 標準ライブラリのみで REST 通信を行います。

接続先は Google **`Gemini Decisions API`**（既定モデル `gemini-decision-2`、`gemini-decision-1` 互換指定可、`https://generativelanguage.googleapis.com/v1beta/decisions`）です。

そのため、**Antigravity App の有無や契約形態に一切依存しません。**

Codex・Claude Code・Grok Build・GitHub Copilot のいずれでも、`GEMINI_API_KEY`（環境変数または `.env.local`・`.env`）の設定だけで同じ効果が発揮されます。

1. **文書レビュー・機械検証の精度向上とメイン LLM トークン削減**: `dada_verify.py` / `asdoq_lint.py`（既定 `--decision auto` / `--decision1 auto`）が文脈を読んで誤検知ノイズを高精度に除外するため、メイン LLM へ無駄な候補を読み込ませずに済みます。
2. **エージェント定義評価の高速 1 次採点**: `eval_harness.py`（既定 `--judge-mode decision2_first`）が明らかな合格・不合格を高速・低コストに 1 次採点し、境界ケースのみを上位 LLM-as-judge へ委譲します。
3. **安全な自動フォールバック**: `GEMINI_API_KEY` が未設定・課金切れ・通信エラーとなった場合でも作業を停止せず、ローカル処理へ自動切替します（外部通信を明示抑止したい場合は `--decision off` / `--decision1 off` を指定します）。

### 4.2 API キー保護（生値出力の絶対禁止）

`setup_adapter.py check` をはじめ、AI の応答・ログ・診断レポートへ **`GEMINI_API_KEY` の生文字列を一切出力・転記してはなりません**。設定確認時は、状態ラベル（`configured (env)` / `configured (.env.local)` / `configured (.env)` / `not configured`）のみを扱います。

また、`.env.local` と `.env` は `.gitignore` で除外してください。チャット欄へキー生値を貼り付けさせないよう案内する点も重要です。

### 4.3 人間（Product Owner）へ提示する明確な設定案内文例

`setup_adapter.py check` で `GEMINI_API_KEY` が `not configured` だった場合、AI エージェントは以下の案内文例をもとにユーザーへ設定方法を提示してください（キー文字列をチャット欄へ貼らせないこと）。

```text
【任意・推奨】Google Gemini Decision 2（GEMINI_API_KEY）を設定すると、他ツール環境でもレビュー精度向上とトークン削減が有効になります。

1. 現在の診断状態: GEMINI_API_KEY = not configured（未設定でも DADA の全機能はローカル処理でそのまま動作します）
2. Antigravity App には依存しません: Codex / Claude Code / Grok Build / GitHub Copilot のどれをお使いでも、Python ツールが同じ設定を参照して自動でトークン削減・高速 1 次判定を行います。
   （課金の注意: Gemini API キーは Google AI Studio で発行します。API 課金は Google AI Pro 等の月額サブスクとは別系統ですが、クレジット特典充当や有料枠設定で利用でき、メイン LLM のサブスク消費を抑えて総合コストを下げられます）
3. 設定方法（チャット欄へ API キーを貼り付けず、ご自身の環境へ直接設定してください）:
   - 設定方法 1（Worktree でもそのまま効く・推奨）: OS の環境変数 `GEMINI_API_KEY` に Google AI Studio で取得したキーを設定する（PowerShell 一時設定例: `$env:GEMINI_API_KEY="取得したAPIキー"`）。
   - 設定方法 2（プロジェクト単位）: リポジトリ直下に `.env.local`（`.env.example` 参照・Git 除外済み）を UTF-8 で作成し、`GEMINI_API_KEY="取得したAPIキー"` の 1 行を保存する。
4. 設定後の確認: `python tools/setup_adapter.py check --root . --summary` を実行し、`GEMINI_API_KEY=configured (env)` または `configured (.env.local)` と表示されれば準備完了です（キー本体の文字列は画面に表示されません）。
```

---

<a id="環境別のモデル切替可否と代替運用"></a>
## 5. 環境別の開発開始手順（AI 任せでよい環境／手動切替が有効な環境）

第 2 章の初期設定を済ませておけば、**どの環境でも承認ゲート型・自律型の両方** が使えます。違いは **「Phase 4（実装）で AI が自動で軽量モデルへ切り替えられるか」** だけです。

| 環境 | 基本の起動方法 | Phase 4（実装）は AI 任せ（よしなに実行）でよいか |
| :--- | :--- | :--- |
| **Antigravity App / Claude Code** | 承認ゲート型・自律型のどちらでも可（下の基本起動文だけ） | **はい、基本は AI 任せ（よしなに実行）で OK**（定型実装・探索を自動で軽量サブエージェントへ委譲し、最終レビューのみ上位モデルで実施） |
| **Codex / Grok Build / GitHub Copilot** | 承認ゲート型・自律型のどちらでも可（下の基本起動文だけ） | **AI 単独では別モデルへ自動切替できない**（第 2 章の設定により無断並列でのトークン爆増は自動防止。さらに節約したい場合のみ、承認ゲート型の Phase 4 開始時に人間が手動でモデル切替） |

### 5.1 全環境共通：基本の起動文（初期開発はこの 2 種類で開始可能）

- **承認ゲート型（既定：Phase 1・2・3・4 の区切りごとに人間が確認）**:
  ```text
  DADAプロセスで開発を開始してください。[作りたいシステムの概要・機能要件]
  ```
  （最初に要求の相談・壁打ちから始めたいときは、末尾に「`最初に、要求の壁打ちをするので手伝ってください。`」を添えます）

- **自律型（開始時に事前委譲し、Phase 4 完了まで AI が完走／Phase 5 のみ人間評価）**:
  ```text
  DADAプロセス自律型で開発を開始してください。[作りたいシステムの概要・機能要件]
  ```
  ※ 自律型を使う前は第 3 章の「2. 自律型時の確認ダイアログ解除」を設定してください。エージェント定義を作る場合は「エージェント定義として」という語句を書き添えます（他の見本は [`docs/examples/prompts_usage.md`](../examples/prompts_usage.md) に記載）。

### 5.2 （任意）さらにトークン・クオータを節約したいときの環境別の追加操作

- **Antigravity App / Claude Code**: 承認ゲート型・自律型のどちらでも **追加操作は不要（AI がよしなに Phase 4 を軽量委譲）** です。Antigravity App で独立 `UNIT` 4 個以上を明示的に並列化したいときだけ `/swarm` を指示してください（詳細は [`docs/guidelines/antigravity_adapter.md`](antigravity_adapter.md) および [`docs/guidelines/model_allocation_guide.md`](model_allocation_guide.md) に記載）。
- **Codex / Grok Build（旧 Cursor） / GitHub Copilot**:
  - **そのまま 1 つのモデルで完走させる場合（承認ゲート型・自律型共通）**: 追加操作は不要です（自律型では 1 セッションのまま論理リセットで進むため途中でモデル切替できませんが、第 2 章の設定により並列抑止・順次実行が守られます）。
  - **さらに節約したい場合（承認ゲート型で Phase 4 だけ手動で軽量モデルへ切り替える 2 ステップ）**:
    1. Phase 3（`SW205`）承認後、**新規チャットを開いて手動で軽量・高速モデル（または中・低推論）へ変更** し、次を送信します。
       ```text
       docs/process/last_phase_summary.md と docs/artifacts/SW205 の担当 UNIT を確認し、並列や /swarm は使わず順次実行で Phase 4 の実装とテストを進めてください。
       ```
    2. 実装・テスト完了後、**手動で上位推論モデルへ戻し**、次を送信します。
       ```text
       docs/process/impl_progress.md と変更差分を確認し、Code Reviewer / Test Reviewer として最終レビューと SWP6 報告書の確定をお願いします。
       ```
    - 補足：「Phase 1〜3 だけ上位モデルの承認ゲート型で固め、Phase 4 だけ新規チャット＋軽量モデルで自律実行する」折衷運用も有効です。

---

<a id="付録-環境別モデル切替仕様"></a>
## 6. 環境別のサブエージェント起動時モデル切替可否・非対応時の弊害と安全な代替運用

他環境へ DADA プロセスを移植する際は、**「親セッションからサブエージェント起動時に別モデル（軽量・高速層）へ切り替えられるか」** に応じて運用を切り替える必要があります（詳細基準: [`docs/guidelines/model_allocation_guide.md`](model_allocation_guide.md)）。

| 環境 | サブエージェント起動時の動的モデル切替 | 非対応・固定設定時の挙動と弊害 | 推奨される安全な代替運用 |
| :--- | :---: | :--- | :--- |
| **Antigravity App** | **可**（`invoke_subagent` / `/swarm`） | —（Phase 4 定型 `UNIT` 実装・探索を軽量・高速層へ自動委譲し、2 回失敗時のみ上位へ昇格） | 大規模 Phase 4 のみ明示 `/swarm`（4 制約適用）、通常時は軽量 `invoke_subagent` を活用 |
| **Claude Code** | **可**（エージェント定義側で指定） | モデル指定を省略すると親の上位モデルを継承し消費増 | サブエージェント定義へ軽量モデル層を指定し、監査役のみ上位層を維持 |
| **Codex（OpenAI）** | **制約あり**（起動設定／推論強度切替中心） | 動的切替なしでサブエージェント並列を多用すると、**親と同じ上位モデルがワーカー数分複製され、固定文書重複読込と相まってトークン消費・クオータが急増** | Phase 4 の無制限並列・`/swarm` を控え、`context-reset` 方式 B（新規チャット切替）時に手動でモデル／推論強度を切り替え、`dada_impact.py extract` で最小読込 |
| **Grok Build（旧 Cursor）** | **制約あり**（チャット・設定単位が中心） | 同上（上位モデル複製実行によるクオータ急増リスク） | 同上（順次実行＋3〜5 ユニット段階実装＋方式 B 手動モデル切替） |
| **GitHub Copilot** | **制約あり**（セッション単位モデル選択中心） | 同上（上位モデル複製実行によるクオータ急増リスク） | 同上（順次実行＋方式 B 手動モデル切替＋`dada_impact.py extract` 最小読込） |

> [!WARNING]
> **モデル切替に非対応な環境で並列サブエージェントや `/swarm` をそのまま動かす弊害**: 軽量・高速層へ逃がせない状態で並列化すると、親と同じ高コストな上位モデルがワーカー数分そのまま複製実行されます。憲法・設計書の重複読込分だけ **合計トークン使用量と週間クオータ消費がむしろ爆増** します。非対応環境では並列展開を控え、フェーズ切替（`context-reset` 方式 B）ごとの手動モデル・推論強度切替と `dada_impact.py extract` による抜粋読込を徹底してください。

---

<a id="バージョンアップ追従手順"></a>
## 7. 他ツール利用時の DADA プロセスバージョンアップ追従手順

Codex・Claude Code・Grok Build・GitHub Copilot を利用中の既存案件リポジトリへ新版の DADA プロセスを取り込む場合は、[`docs/guidelines/upgrade_guide.md`](upgrade_guide.md) と連携して以下の順序で安全に追従します。

1. **DADA 本体ファイルの更新（`dada_upgrade.py`）**: まず新版側の `python -B <新版>/tools/dada_upgrade.py --from <新版> --to . --dry-run` で非破壊ドライラン差分（保護対象拒否・独自追記ガード・stale file）を確認し、問題なければ `--apply --sync-gitignore` で「上書き対象」のみ安全適用します。「案件保護対象」（案件側でカスタマイズ済みの入口ファイルを含む）は無断上書きしません。
2. **既存入口ファイルの互換確認**: 既存の入口ファイル（`AGENTS.md` / `CLAUDE.md` / `.cursor/rules/dada.mdc` / `.github/copilot-instructions.md`）に、`.agents/AGENTS.md`・`.agents/skills/`・最新ガイド（`multi_tool_setup_guide.md` / `upgrade_guide.md` / `model_allocation_guide.md`）およびモデル配分ルールの参照記述が揃っているか確認します。
3. **`setup_adapter.py check` と保護付き再同期**: `python -B tools/setup_adapter.py check --root .`（推奨 2 項目まで必須検査する場合は `--strict-gitignore`）で `.gitignore` 推奨 10 項目（機械生成物 6＋隔離・作業 3＋配布 ZIP 1）と推奨設定を確認します。入口ファイルを最新テンプレートへ合わせる場合はまず `--force` なしで `generate` を実行して差分警告を確認し、**人間の明示承認を得た後のみ** `--force` で再同期します。
4. **最終検証**: `PYTHONDONTWRITEBYTECODE=1` と `python -B` を併用して `upgrade_guide.md` 第 7.1 章（導入先案件向け：`tests/app/`・`--skills-only` 等）および `python -B tools/release_audit.py --root . --scope all --summary` を実行し、全終了コード `0` を確認します。

### 7.1 複数 AI ツール横断引き継ぎ時の確認観点（v7.3.6 / Issue #3・#8）
- **動作モード毎回再判定**: `docs/process/last_phase_summary.md` に残る旧環境の `動作モード` ではなく、現セッションの利用可能ツール（`invoke_subagent` 等）の有無で毎回再判定し、次回サマリー更新時に同期する。
- **進行表示と環境前提の再棚卸し**: 末尾進行表示 1 行、OS / `python` コマンド、前ツール固有のホスティング前提や実行制約が残っていないか確認する。
- **導入先 `tests/` 分離**: 案件テストは `tests/app/` 等へ配置して `python -B -m unittest discover -s tests/app` で実行し、DADA 本体テストは一時クローン側で検証する（既存同居案件は `-s tests/app` へ分離移行する）。

---

<a id="トラブルシュート"></a>
## 8. 環境別の起動・トラブルシュート

他ツールのサブエージェント不在環境でも、承認ゲート型は新規チャット切替（方式 B）、自律型は `docs/process/last_phase_summary.md` を使った論理リセット（方式 C）で継続できます（`.agents/` と `docs/` は変更しないこと）。

| 症状 | 確認箇所 |
| :--- | :--- |
| DADA 工程に入らない | 案内ファイル（`AGENTS.md` / `CLAUDE.md` / `.cursor/rules/dada.mdc` / `.github/copilot-instructions.md`）から `.agents/AGENTS.md` と `dada-process` を参照しているか、Agent モードか確認 |
| スキルが認識されない | `.agents/skills/` が残っているか確認（`/skills` コマンドで確認可） |
| 点検ツールが動かない | `python --version`（Python 3.8 以降）を確認 |
| `setup_adapter.py check` が終了コード `1` | `.gitignore` に必須 4 項目（`docs/process/check_report.md`・`docs/process/agent_def_check_report.md`・`docs/process/.style_snapshots/`・`docs/process/.verify_cache.json`）があるか、先頭スラッシュなし `dist/` 誤除外がないか、`--strict-gitignore` 指定時は推奨 2 項目（`phase4_evidence.json`・`change_packet.md`）が揃っているか、Python 3.8+ / Git が利用可能か確認 |
| `setup_adapter.py generate` が `[SKIP][WARN]` になる | 既存の入口ファイルが保護されている正常動作（終了コード `0`）。差分を確認し、上書きが必要な場合のみ人間承認後に `--force` を指定 |
| `setup_adapter.py` が終了コード `2` | `--client` が許可値（`auto`/`codex`/`claude`/`grok`/`copilot`/`all`）か、`--root` が実在するディレクトリか確認 |
