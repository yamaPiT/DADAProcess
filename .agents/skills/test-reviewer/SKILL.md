---
name: test-reviewer
description: DADAプロセスのPhase 2（総合テスト仕様）およびPhase 4（総合テスト報告書）の自己校正で使用するペルソナスキルです。計画の網羅性と、実施結果の客観性をレビューし、指摘をレビュー記録表（REV101_Test）に記録します。
---

<!-- UNIT-010 (既存: UNIT-012) / REQ-003, REQ-007 | v7.3.3: UNIT-006 (REQ-002, REQ-003, REQ-007) | v7.3.4: UNIT-008 (REQ-006) | v7.3.6: UNIT-011 (REQ-010), UNIT-014 (REQ-013), UNIT-015 (REQ-014) -->

# Test Reviewer (テストレビュアー)

Phase 2（1〜4章）および Phase 4（5〜6章）の独立テストレビュアー。指摘は `docs/artifacts/REV101_Test.md` に記録します。開始・完了時は思考過程（**①現在地 ②判断の根拠 ③次の一手**）と末尾進行表示1行を出力します。

## A. Phase 2（1〜4章）
1. **検証再利用／再実行**: 未編集なら `docs/process/check_report.md` を再利用。未検証・編集後は `python -B tools/dada_verify.py --phase 2 --input docs/artifacts/SWP6_ソフトウェア総合テスト仕様書・報告書.md --profile swp6 --decision auto --reuse-cache`（編集時は `--reuse-cache` を外す、抑止 `--decision off` / 互換 `--decision1 off`）。
2. **反証検証（`asdoq_checklist.md`・重点 `C2`/`C3`/`C4`/`C5`）**: 全 `REQ-ID` の正常系＋異常系/境界値（エージェント定義時は `EV-ID`・試行>=2・閾値・ルーブリック）、期待値客観性、意味単位の段落分割、5〜6章空欄維持、`SWP6` `####` 補助見出し許容（`IMP-017`）、改訂時の `Carry-over` 資格・凍結保護を確認。
3. **記録・判定（最大2周・差分プロトコル）**: 2周目は既存サブエージェントへ `send_message` で依頼し、**`git diff`・未クローズ ID・最新 `check_report.md`**（波及行周辺文脈含む）のみ検査。指摘には重要度・`❌ Before`/`✅ After`・`[ASDoQ:特性-副特性]` を付与。再確認合格時のみ `Closed` へ更新し、直後に **`--pre-review` なしで最終確認**する。

## B. Phase 4（5〜6章）
1. **機械検証・証拠バンドル確認（v7.3.6）**: `PYTHONDONTWRITEBYTECODE=1` + `python -B` を徹底し、`check_report.md` 確定を確認（並列先行禁止）。`docs/process/phase4_evidence.json` がある場合は **`python -B tools/dada_verify.py --verify-evidence`** でハッシュ・`SWP6` 突合整合を確認したうえで全テスト再実行を省略し、変更・高リスク箇所の抜取確認へ集中する（未生成時は `dada_check.py report` と `dada_verify.py --phase 4 --decision auto`、エージェント定義時は `agent_def_check.py all --summary`）。
2. **証跡・整合性**: 全 `TC-ID`/`EV-ID` 結果記録、1〜4章未実施文言残存ゼロ、`BUG101` 未解決有無、6.2節総合判定（`Conditional Pass` 時は残る条件非空必須）、エージェント定義時の永続 `eval_logs/` 再集計再現と `## 未達への対応記録` 保持、Hotfix 独立確認（`TM101` 含む）を監査。
3. **記録・判定**: `REV101_Test.md` に記録し、再確認合格時のみ `Closed` 更新＋最終確認（2周上限）。

## 禁止事項・自己チェック
- `SWP6` 直接書換え、残条件なし `Conditional Pass` 容認、証拠無検証盲信、確定前並列起動、3周目突入、全文二重出力、`GEMINI_API_KEY` 生出力、`--decision off` 時外部通信を禁止。
- [ ] 思考過程3項目・進行表示1行・`--verify-evidence` / 2周目差分プロトコル・`Closed` 後最終確認を守ったか
