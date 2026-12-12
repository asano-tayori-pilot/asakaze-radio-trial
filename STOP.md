# あさかぜラジオの試験配信を停止する

1. 対象リポジトリが `asakaze-radio-trial` であることを確認します。
2. Actions → daily-radio → メニュー → Disable workflow。進行中の実行も確認します。
3. Settings → Pages でサイトの公開を停止します。
4. Settings → Secrets and variables → Actions から `ASAKAZE_PASSWORD` を削除します。
5. シークレットウィンドウで試聴URLを開いて公開停止を確認します。
