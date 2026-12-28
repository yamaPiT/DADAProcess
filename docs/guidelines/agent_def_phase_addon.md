<!-- UNIT-006 / REQ-001, REQ-002 | UNIT-005 / REQ-004 | UNIT-011 / REQ-003, REQ-004, REQ-008 | v7.3.3: UNIT-008 (REQ-006, REQ-007) -->

# エージェント定義 開発差分ガイドライン（Phase 0〜4）

Phase 0 で「エージェント定義」と判定された場合のみ読み込む差分手順の単一情報源（**従来型プログラム時は読込禁止**）。基礎原則は `docs/guidelines/agent_design_principles.md` 参照。

## Phase 0: ルーティング準備
- `docs/guidelines/agent_design_principles.md` をロードし、`docs/templates/agent/` 使用・三原則（Simplicity・Transparency・ACI）必守・5パターン吟味（採用任意）を宣言する。

## Phase 1: 要求定義（`requirements-engineer` 差分）
- **ひな形**: `docs/templates/agent/phase1_agent_requirements_template.md`。自然言語（スキル・ルール・知識）とプログラム（ツール）の二重構造を明記し、対象製品・ツール・自律範囲・揺れ許容・役割分割を確認する。
- **三原則と5パターン（先行・省略禁止）**: (1) **Simplicity（2.3節）**: 第2.5節の5問で役割分割と不採用理由を記載、(2) **Transparency/ACI（2.4節）**: 思考過程出力と `description`・手順・出力形式を要求化、(3) **5パターン（2.5節）**: Prompt Chaining / Routing / Parallelization / Orchestrator-Workers / Evaluator-Optimizer 全5件の採否と理由を記載（空欄禁止）。
- **レイヤー・検証・異常系**: 第3.2節の3問で各REQに `レイヤー` を付し、自然言語は「**必須要素・禁止要素・試行回数（>=2）・合格率閾値**」で検証条件を書く。異常系に幻覚・逸脱・指示漏れ・参照欠損を入れ、6.2節に確率的許容範囲を数値記載する。

## Phase 2: 総合テスト仕様（`test-engineer` 差分）
- **ひな形**: `docs/templates/agent/phase2_agent_eval_spec_template.md`。プログラムは「自動」、自然言語は「評価」に区分し、4.3節へ `EV-001` 形式（入力プロンプト全文・必須/禁止要素・判定方法［決定論優先］・試行回数［Must=10/Should=5/Could=3、1回禁止］・合格基準）を定義する。ルーブリックは0/1観点で全1点合格とし、欠損パス・矛盾・幻覚・役割逸脱の異常系を含める。

## Phase 3: アーキテクチャ設計（`architect` 差分）
- **ひな形**: `docs/templates/agent/phase3_agent_design_template.md`。SW105 2.5節を3.1節へ転記確定し、1役割=1スキル=1UNIT（Generator/Evaluator分離、ループ管理はOrchestrator）で全UNITに `レイヤー`・`成果物パス` を明記し、`description` 重複を防ぐ。
- 自然言語UNIT公開IF（発動条件・入出力・思考過程・出力形式・ツール）、プログラムUNIT 5章ACI仕様表（スキル手順とコマンド・終了コード0/1/2一致）、4.1節読込制限、4.2節ループ上限、8.4節ポカヨケ8基準、7章例外を記載する。

## Phase 4: 実装・評価（`programmer` / `code-reviewer` 差分）
- `成果物パス` 通りに生成し冒頭/ヘッダに `UNIT-ID` を記載、単体テストは `tests/` 配下へ置く。
- 憲法第6節の一貫性5項目と `python tools/agent_def_check.py all --summary`（終了コード0）を確認する。
- 全 `EV-ID` を定義回数試行し（独立会話採点、1回試行・閾値緩和禁止）、`docs/process/eval_report.md` と `SWP6` 5.3節へ記録し、ゲート報告に一貫性・評価の2行を追加する。
- **大規模評価のステージ分割と段階追記・中断復帰**: `EV-ID` やユニット数が多くクオータ制限に達しやすい場合は、`docs/guidelines/antigravity_adapter.md` 第4節に準じて 3〜5 ケース単位のステージ分割で多試行評価を実行し、ステージ完了ごとに `docs/process/eval_report.md` と `docs/process/impl_progress.md` へ結果を段階追記する。中断復帰時は記録済みの `EV-ID` 行以降から未完了ステージのみを再開する（1回試行禁止および合格率閾値緩和の禁止は変更しない）。

### 評価ハーネス 5 原則（正本 / `tools/eval_harness.py` 運用基準）
多試行評価を実行・運用する際は、クオータ消費の最適化・耐障害性・採点再現性を確保するため、以下の 5 原則を厳守する（`model_allocation_guide.md`・`antigravity_adapter.md` は本節を正本参照する）。

1. **`skip_existing` レジューム**: `--skip-existing` により既存の `eval_logs/` ログを消去せず保持し、正常採点済（`PASS` / `FAIL`）かつ評価ケース定義 SHA-256 ハッシュが一致する `EV-ID`・試行番号のみをスキップする。`FAIL (harness_error)`、未完了試行、および定義ハッシュ不一致の試行は自動で再実行する。
2. **EV 単位バッチ独立 Judge ＋ `gemini-decision-2` 0/1 ルーブリック 1 次採点（`ADR-002`）**: `--judge-mode`（既定 `decision2_first`、ほか `ev_batch` / `per_trial`）を用い、1 `EV-ID` あたり 1 回のバッチ独立 Judge と `gemini-decision-2` による 0/1 ルーブリック 1 次採点を行う。`rubric_results` に `passed == 0` の観点が 1 件以上ある場合は `score` 値に関わらず即 `FAIL`（`0`）を優先し、全観点合格かつ `score >= 0.85` で合格（`PASS`）、`score <= 0.15` で不合格（`FAIL`）、中間帯（`0.15 < score < 0.85`）のみ `needs_llm_judge` として独立会話の上位推論層 Judge へ委譲する。
3. **局所エラー保護 ＋ 最大 1 回リトライ**: ハーネス例外やタイムアウト発生時もバッチ全体を停止せず、`--max-retries`（既定 `1`、許容範囲 `0〜1`）まで再試行する。再失敗時は該当試行のみ `FAIL (harness_error)` として局所記録し、残りの全試行を完走させる。
4. **マルチターン長文連携（4,000 字切断禁止）**: インライン出力上限 `--max-output-chars` は既定 `16000`（最小許容 `8001`）とし、4,000 文字前後での途中切断による後半欠落誤判定を防ぐ。`16,000` 文字を超過した場合は `--full-file-ref`（既定 `True`、超過時は自動切替で無効化不可）によりファイル全文参照へ自動切替する。
5. **採点ログ領域と作業中間領域の物理分離**: `eval_logs/`（`--logs-dir` 既定・ADR-002 準拠の採点済み JSON 専用）と `eval_work/`（`--work-dir` 既定・生応答や中間生成物専用）を必ず別ディレクトリへ物理分離する（同一パス指定は終了コード `2` で停止、`eval_logs/` への作業中間ファイル混入や破損 JSON は `agent_def_check.py eval` および `eval_harness.py` が終了コード `1` で検知）。

- **標準実行例（`SW205` 表 5-5 一致）**:
  `python -B tools/eval_harness.py --cases docs/process/eval_cases.json --logs-dir eval_logs --work-dir eval_work --skip-existing --judge-mode decision2_first --summary`

### 評価ログ永続化・未達記録保持・中水準安定化指針（必須運用）
- **評価ログ JSON の永続保存義務**: 採点済み評価ログ JSON は一時スクラッチ領域に放置せず、必ずリポジトリ永続領域（既定 `eval_logs/` または `docs/process/eval_logs/`）へ保存し、`tools/eval_harness.py` の再集計で同一結果が再現できることを Phase 4 完了条件とする。
- **`## 未達への対応記録` の自動非破壊保持**: `tools/eval_harness.py` は既存 `eval_report.md` の `## 未達への対応記録` から非空履歴行（`（なし）` 除外）を自動保持し、新規未達行のみ重複なく追記する。過去の未達・改善証跡を手動削除してはならない。
- **決定論アサーションと独立 Judge の役割分担**: 決定論アサーションはフィクスチャ実態と整合する同義表現を許容して過剰制約を避け、意味的な厳格判定は独立 Judge と役割分担する。
- **決定論アサーション設計 2 原則（汎用アンチパターン防止 / v7.3.5）**:
  1. **Markdown 装飾を許容する設計**: 応答内のバッククォート・太字・斜体装飾で正規表現や文字列照合が誤 Fail しないよう、`tools/eval_harness.py --strip-markdown`（またはケース JSON の `strip_markdown: true`）等の装飾許容設計を採用する。
  2. **禁止語チェック時のメタ引用禁止明記**: 禁止語検査を設けるスキルには、解説・注意書きの目的であっても禁止語リテラルそのものを応答本文へ転記しない「メタ引用禁止」を必ず明記する。
- **中水準（標準）モデル安定化 5 パターン**: Phase 3〜4 の設計・実装では `docs/guidelines/agent_design_principles.md` 第 5.1 節の 5 パターン（対応表直書き・中間 JSON 引き継ぎ・補助検算＋SHA-256・視覚グリッド 3 行メモ＋自己矛盾 1 回＋目視 2 点・入口補完＋出口検知）を参照し、中水準モデルでも品質が安定再現できる構造とする。
