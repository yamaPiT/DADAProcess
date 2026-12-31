---
name: dada-check
description: 開発文書（SW105/SWP6/SW205）とソースコードの機械的な検証を、統合機械検証CLIおよび決定論的スクリプトへ委譲する手順です。ID対応照合、曖昧語・空欄走査、未実装検出をコマンド実行で行います。
---

<!-- UNIT-010 (既存: UNIT-002) / REQ-001, REQ-002, REQ-003 | v7.3.6: UNIT-010 (REQ-009) -->

# 機械チェック (DADA Check)

ID照合・曖昧語・空欄・図表規則・AI-Slop・未実装・`Skip` 構文7種監査を決定論的スクリプトへ委譲します。開始・完了時に思考過程（①現在地 ②判断の根拠 ③次の一手）と末尾進行表示1行を出力します。

## 1. コマンド（詳細オプションは `tools/README.md` 参照）
- **統合検証（最優先・キャッシュ ON / `--decision auto` 既定）**:
  `python -B tools/dada_verify.py --phase <1|2|3|4|all> --input <パス> --profile <sw105|swp6|sw205|general> --decision auto`
  （`--input` と `--file` は同一エイリアス。`--target` には `auto`/`program`/`agent` のみ指定。外部通信抑止時は `--decision off` / 互換 `--decision1 off`、既定モデル `gemini-decision-2`）
- **Phase 4 統合（既定で `report` 包含、中間確認のみ `--skip-report`）**:
  `python -B tools/dada_verify.py --phase 4 --decision auto --summary`
- **個別検査**: `dada_check.py report` は **Phase 4 専用**（Phase 1〜3 は `dada_verify.py --phase N` を使い、単独実行時も `last_phase_summary.md` でスキップ判定）。`dada_check.py` は `--root` 採用のため `--input`/`--file`/`--target` 対象外。
  - `python -B tools/dada_check.py report` / `status --open-only --summary`
  - `python -B tools/dada_impact.py extract --ids <ID...>`
  - エージェント定義時のみ: `python -B tools/agent_def_check.py all --summary`

## 2. 終了コード分岐（要約文面ではなく終了コードで判定）
- `0`: High 指摘なし → 内容検証・ゲート判定へ進む。
- `1`: High 指摘あり → `docs/process/check_report.md` を修正し再実行（同一 High 2回連続未解消で停止報告）。
- `2`: 実行エラー → 推測補完せず標準エラーを修正（実行不能時のみ手動走査・未実行明記）。

## 3. 禁止事項・自己チェック
- 機械は形式のみ検証（妥当性は AI が判断）。未実行の虚偽「OK」報告・High 隠蔽・レポート全文二重出力・`GEMINI_API_KEY` 生文字列出力・`--decision off` / `--decision1 off` 抑止時の外部通信を禁止。
- [ ] 終了コード（0/1/2）を確認し、`check_report.md` パスと要約1行のみ報告したか
