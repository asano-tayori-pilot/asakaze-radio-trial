# セットアップ（約15分・費用なし・カード登録なし）
前提: GitHubアカウント。公開リポジトリ（Public）を使う。「あさの便り」とは別のリポジトリを新規に作る。
1. 新しいPublicリポジトリを作り、このフォルダの中身（`.github` を含む）をアップロードする。
2. パスワードを新しく生成する（例: `python3 -c "import secrets;a='abcdefghjkmnpqrstuvwxyz23456789';print('-'.join(''.join(secrets.choice(a) for _ in range(4)) for _ in range(4)))"`）。
3. Settings → Secrets and variables → Actions
   - Secrets: `ASAKAZE_PASSWORD`（上のパスワード）, `CONTACT`（連絡先メール）
   - Variables（確認できたものだけ）: `GATE_APPROVED=true`（Gateの社内試験配信を承認済みの場合）, `PREF_APPROVED=true`（大分県の利用確認後）, `PREF_RSS_URL`（県の公式RSSのURL・任意）
4. Settings → Pages → Source を「GitHub Actions」にする。
5. Actions → daily-radio → Run workflow。成功すると `https://<ユーザー名>.github.io/<リポジトリ名>/` で公開される。
   ※ 現在はGateの公開見出し・公開メタ情報を対象とし、大分県は利用確認後に有効化します。記事が足りない回は前回版を維持します。
6. QR: `pip install "qrcode[pil]"` → `python tools/make_qr.py <URL> <出力フォルダ>`。配布資料にはURLのみのQRを使う。パスワード入りのローカル確認用画像を作る場合は `--private-qr` を追加し、パスワードは標準入力で渡す。
7. 動作確認: `ASAKAZE_PASSWORD` を環境変数に設定して `python tools/verify_site.py <URL>`、`python tools/check_payload.py <URL>`、シークレットウィンドウで再生。
8. 予備音声: 上と同じ環境変数を使い `python tools/export_backup.py <URL> ./backup-audio`（`backup-audio/` はコミットしない）。
定期実行: 毎朝4:30(JST)。GitHubの混雑で遅れることがある。更新が間に合わなければ Run workflow を手動で押す。失敗した回は公開が切り替わらず、前回版が日付つきで残る。
