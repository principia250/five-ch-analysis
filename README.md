# five-ch-analysis

5ch のプログラマー板をローカルでスクレイプし、Sudachi で名詞を集計するプロジェクトです。
[デモページ](https://principia250.github.io/five-ch-analysis/)

## セットアップ

```bash
pip install -r requirements-dev.txt
```

## CLI

```bash
five-ch scrape --days 1   # 昨日を含む N 日分を取得
five-ch analyze           # SQLite の posts から語彙を集計
five-ch export            # 集計結果を JSON 出力
five-ch run --days 7      # 上記を一括実行
```

### 初回実行

初回実行時は過去ログに格納されたスレッドを網羅的に取得します。処理件数が多くなる事を防ぐためデータ取得対象のスレッド数を`--kako-initial-limit`で制限します。

```bash
five-ch scrape --days 30 --kako-initial-limit 100
```

### 2回目以降実行

二回目以降は過去ログのスレッドを最低限取得するので`--kako-initial-limit`を指定する必要はありません。


## テスト

```bash
pytest
```

CI（GitHub Actions）は pytest のみ。本番 5ch には接続しません。

## 設定

| ファイル | 内容 |
|----------|------|
| `config/user_dict.csv` | Sudachi ユーザー辞書（18 列 CSV、ヘッダーなし）。下記 `ubuild` で `user_dict.dic` を作ると `analyze` が読み込む |
| `config/normalize_rules.tsv` | 表記ゆれの置換 |
| `config/stop_terms.txt` | 集計から除外する語（不適切ワード）。`stop_terms.txt.sample` をコピーしてローカル編集（gitignore） |
| `config/stop_generic.txt` | 機能語・ノイズ名詞（`こと` など）。 |

ユーザー辞書のビルド:

```bash
five-ch build-user-dict
```
