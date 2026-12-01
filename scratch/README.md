# scratch/ — テンプレートメンテ用スクリプト

本ディレクトリは **DADAプロセス本体の保守者向け** です（このテンプレートを使ってソフトウェアやエージェント定義を開発するときは使用しません。利用者向けの正式なツール自動テストは `tests/` 配下にあります）。

リポジトリルートから、追加パッケージなし（Python 3 標準ライブラリのみ）で実行します。

```bash
python scratch/linkcheck.py
python scratch/anchorcheck.py
python scratch/regress.py
python scratch/test_asdoq_reviewer.py
python scratch/update_readme.py
```

Windows コンソールで文字化けする場合は、実行前に `$env:PYTHONIOENCODING = "utf-8"` を設定してください。

## スクリプト一覧

| ファイル | 目的 | 実行タイミング |
| :--- | :--- | :--- |
| `linkcheck.py` | Markdown 内のリポジトリパス参照実在検査 | `README.md`・スキル・ガイドライン改訂後 |
| `anchorcheck.py` | 同一ファイル内 `#アンカー` の解決検査 | 目次・見出し・HTML `<a id>` 改訂後 |
| `regress.py` | `tools/dada_check.py` の最小スモーク確認 | `dada_check.py` 改訂後（公式回帰は `tests/`） |
| `test_asdoq_reviewer.py` | ASDoQレビュー機構・辞書・`export_skillset.py`・`README.md` 整合検証（15件） | ASDoQ関連や `README.md` 改訂後 |
| `update_readme.py` | `README.md` 内の Global Rules 引用ブロック一括置換 | Global Rules テンプレート改訂時 |

> [!NOTE]
> `README.md` では日本語・絵文字見出しのアンカー互換を保つため `<a id="...">` を維持しています。見出しを改訂しても既存の HTML id アンカーは削除しないでください。
