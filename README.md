# NMS Healthcare Sales Tool

Nippon Medical School の疾患領域別の研究活動を、公開 PubMed メタデータだけで確認するローカル Python プロトタイプです。

## 重要: データガバナンス

このリポジトリは **公開論文メタデータだけ** を扱います。患者データ、電子カルテ、病院内部ファイル、非公開医師リスト、API キー、パスワード、アクセストークンは入れないでください。検索後に生成される CSV / Excel は `outputs/` に保存されますが、Git にはコミットしない設定です。

## GitHub に入るべき中身

以下の `.py` ファイルには実装コードが入っています。

- `disease_keywords.py` - 日本語/英語の疾患キーワードを PubMed 用英語検索語に変換
- `normalize_departments.py` - affiliation 文字列から診療科名を正規化
- `scoring.py` - 透明な研究活動スコアを計算
- `pubmed_search.py` - PubMed クエリ構築、ESearch/EFetch、XML パース、CSV/Excel 出力、CLI
- `app.py` - Streamlit UI
- `verify_install.py` - ファイルが空でないことと基本動作を確認する検証スクリプト
- `tests/test_core.py` - コア機能の unit tests

GitHub や VS Code で `.py` が空に見える場合は、まず以下を実行してください。

```bat
git pull origin main
python verify_install.py
```

## 機能

- 日本語疾患キーワード入力に対応
- 日本語臨床語を英語 PubMed query terms に変換
- Nippon Medical School 系 affiliation terms で PubMed 検索
- 診療科名をルールベースで正規化
- first/last author、NMS affiliation、直近年、疾患一致、診療科正規化による透明なスコア計算
- pandas DataFrame へのパース
- CSV / Excel 出力
- Streamlit UI
- CLI 実行
- 全件取得モード（安全上限付き）
- NotebookLM 用 Excel 複数シート / Markdown 要約出力
- ローカル検証スクリプトと unit tests

## Anaconda base でのセットアップ

Anaconda Prompt を開いて実行します。

```bat
cd C:\Users\tears\Desktop\GitHub\nms-healthcare-sales-tool
conda activate base
python --version
python -m pip install -r requirements.txt
python verify_install.py
```

Python 3.11 compatible を目標にしていますが、Anaconda base の Python 3.12 系でも依存関係が入れば動作する想定です。

## Streamlit アプリ起動

```bat
python -m streamlit run app.py
```

表示された URL をブラウザで開きます。通常は以下です。

```text
http://localhost:8501
```

右上の **Deploy** は、Streamlit Community Cloud へ公開したい場合だけ使います。ローカル利用では押さなくてよいです。

## CLI で検索する例

```bat
python pubmed_search.py --keyword 悪性腫瘍 --start-year 2021 --end-year 2026 --retmax 5 --export
```

`--export` を付けると `outputs/` に CSV と Excel が保存されます。

## テスト

```bat
python -m unittest discover -s tests -v
```

## Python から使う例

```python
from pubmed_search import export_results, search_pubmed

results, query_components = search_pubmed(
    search_keyword="悪性腫瘍",
    start_year=2021,
    end_year=2026,
    retmax=25,
)
print(query_components.final_query)
print(results.head())
export_results(results, disease_area="Malignant tumors", start_year=2021, end_year=2026)
```

## VS Code で見る手順

```bat
cd C:\Users\tears\Desktop\GitHub\nms-healthcare-sales-tool
code .
```

VS Code が開いたら、左側 Explorer から `app.py` などを開いてください。推奨拡張は `.vscode/extensions.json` に入っています。
