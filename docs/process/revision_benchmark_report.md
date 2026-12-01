# DADA ベースライン・改訂コスト比較ベンチマーク結果 (dada_benchmark.py)

- 計測対象ルート: `C:/Users/mail2/.gemini/antigravity/worktrees/DADAProcess/dada_minor_revision_cost`
- 総合判定: **PASS**

## 1. v7.0 互換 7 指標比較
| 指標ID | 評価指標 | v6.1.0 基準値 | 現在実測値 | 削減率 | 目標閾値 | 判定 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `agents_md_bytes` | .agents/AGENTS.md サイズ | 37876B | 11127B | 70.6% | <= 12288 B | PASS |
| `phase1_prog_write` | Phase 1 執筆読込合計（従来型） | 126875B | 43325B | 65.8% | >= 50.0% 削減 | PASS |
| `phase1_prog_review` | Phase 1 レビュー読込合計（従来型） | 119264B | 40625B | 65.9% | >= 50.0% 削減 | PASS |
| `phase1_agent_write` | Phase 1 執筆読込合計（エージェント） | 174335B | 70795B | 59.4% | >= 50.0% 削減 | PASS |
| `phase3_prog_write` | Phase 3 執筆読込合計（従来型） | 129449B | 44272B | 65.8% | >= 50.0% 削減 | PASS |
| `phase4_prog_write` | Phase 4 執筆読込合計（従来型） | 117432B | 35388B | 69.9% | >= 50.0% 削減 | PASS |
| `cli_checks_per_phase` | 1フェーズのCLI検証回数 | 10回 | 4回 | 60.0% | <= 5 回 | PASS |

## 2. サンプル課題マイナ改訂コスト比較（v7.0 vs v7.1.0）
- 判定: **PASS**（目標閾値 `>= 40.0%`）

| 比較項目 | v7.0 | v7.1.0 | 削減率 |
| :--- | :---: | :---: | :---: |
| 合計経過秒数 | 266.0秒 | 133.5秒 | 49.8% |
| オーバーヘッド総合削減率（算術平均） | - | - | 77.1% |
| オーバーヘッド (subagent_count) | 7 | 2 | 71.4% |
| オーバーヘッド (read_bytes) | 114039 | 7616 | 93.3% |
| オーバーヘッド (gate_waits) | 3 | 1 | 66.7% |

## 3. 3 種意図的デグレード検出力比較（v7.0 vs v7.1.0）
- 判定: **PASS**（阻止数: v7.0=`0/3`, v7.1.0=`3/3`）

| デグレード種別 | v7.0 終了コード | v7.1.0 終了コード |
| :--- | :---: | :---: |
| `frozen_req_edit_exit` | 0 | 1 |
| `test_count_drop_exit` | 0 | 1 |
| `frozen_file_edit_exit` | 0 | 1 |

DADA-BENCHMARK: PASS | agents_md=11127B | reduction=59.4%~69.9% | cli_checks=4 | rev_elapsed_red=49.8% | rev_overhead_red=77.1% | degrade=3/3
