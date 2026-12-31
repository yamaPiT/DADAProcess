# docs/process/ ディレクトリについて

DADAプロセスの**状態管理・計測記録・文脈復元**を担うファイルを格納します。会話をまたいでも作業をやり直さず続きから再開するため、状態をファイルへ外部化しています。

## 格納ファイル

| ファイル | 役割 | 更新者・タイミング |
| :--- | :--- | :--- |
| `last_phase_summary.md` | **フェーズ間**の引き継ぎサマリー・承認済み文書状態 | `context-reset` 実行時にAIが更新 |
| `impl_progress.md` | **Phase 4** のユニット別実装・全テスト項目進捗台帳 | Phase 4 の実装・検証ごとにAIが更新 |
| `check_report.md` | 統合機械検証（`dada_verify.py` / `dada_check.py`）結果 | 検証実行時に自動出力（Git管理対象外） |
| `agent_def_check_report.md` | エージェント定義検査（`agent_def_check.py`）結果 | 検証実行時に自動出力（Git管理対象外） |
| `phase_metrics.jsonl` | フェーズ別経過秒数・コスト指標ログ（`dada_metrics.py`） | 計測コマンド実行時に追記（Git管理対象外） |
| `.regression_baseline.json` | 文書・テストの改訂前ベースライン（`dada_regression.py`） | リリース単位の `snapshot` で保存 |
| `revision_benchmark_report.md` | v7.0 互換指標・改訂コスト比較レポート（`dada_benchmark.py`） | `--compare-logs` 指定時に出力 |
| `autoloop_log.md` | **自律型**の自律ゲート判定・遷移ログ | 自律型で各 Phase 末にAIが1行追記 |
| `eval_report.md` | **エージェント定義**の評価セット複数回試行記録と合格率 | Phase 4 評価実施時にAIが更新 |
| `eval_cases.json` | **エージェント定義**の評価セット定義 JSON（`tools/eval_harness.py` 入力） | Phase 4 評価準備時にAIが作成・更新 |
| `.verify_cache.json` | 統合機械検証・Decision 2 スライスキャッシュ（`dada_verify.py` / `asdoq_lint.py`） | 検証実行時に自動更新（Git管理対象外） |
| `.style_snapshots/` | `style_check.py` 意味保持検証スナップショット | 推敲・検証時に自動保存（Git管理対象外） |
| `phase4_evidence.json` | Phase 4 証拠バンドル（テスト結果・SHA-256 マニフェスト・静的監査・`swp6_reconcile`） | `dada_verify.py --emit-evidence` 実行時に出力（Git管理対象外） |
| `change_packet.md` | マイナ改訂用「差分変更パケット」（変更スライス・凍結範囲ダイジェスト） | `dada_impact.py extract --packet` 実行時に出力（Git管理対象外） |
| `phase5_evaluation_guide.md` | Phase 5 人間評価ガイド（推奨・改修クローズ 5 点セット・リリース直前チェックリスト・同版追補 4 条件） | 検収・リリース準備・同版追補判断時 |

## 運用ルール

1. **ゲート通過時のコンテキスト・リセット**: AI は承認ゲートまたは自律ゲート通過直後に `last_phase_summary.md` を更新し、次フェーズへは前フェーズのサマリーと承認済み文書パスのみを引き継ぎます。
2. **中断・再起動耐性**: Phase 4 が中断した場合は、`impl_progress.md` の未着手ユニットと「次にやること」から再開します。
3. **人間による確認**: 人間が状態ファイルを編集する必要はありません（確認の推奨のみ）。特に自律型完走後は `autoloop_log.md`、エージェント定義開発後は `eval_report.md`（単発1回試行は禁止）、改訂時は `revision_benchmark_report.md` を確認してください。
4. **環境別の引継方式**: ツール自動起動環境では独立サブエージェント（方式A）、IDE 手動環境では承認ゲート型なら新規チャット（方式B）、自律型なら同一会話の論理リセット（方式C）で継続します。
