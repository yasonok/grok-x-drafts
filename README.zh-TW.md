# grok-x-drafts

給一個主題（可以附來源原文），產生 X 貼文草稿。只出草稿，不會發文。

英文版：[README.md](README.md)。

## 這是什麼

把長文壓成短貼文，最容易出事的地方是數字和說法。主詞被換掉、數字被四捨五入、某個人的經驗變成通則，貼出去就收不回來。這個工具把檢查寫成程式，草稿一出來就標出哪幾條沒過。

- 草稿裡的數字必須在來源原文裡找得到。
- 來源寫的是「導航上顯示的時間乘以 1.6，再加上 5 分鐘」，草稿不能寫成「門到門要乘 1.6」，主詞要留著。
- 有來源就要交代這是文章裡的說法，不能寫成通用事實，也不能寫「我實測」。
- 沒有來源時不給數字、不給統計。
- 預設 200 字以內，hashtag 最多 2 個，不寫「見圖」「如上圖」。
- 程式裡沒有登入、發文、上傳或排程的程式碼，測試會掃原始碼擋掉。

## 怎麼裝

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

執行本身只用到 Python 標準庫。`requirements.txt` 裡的 pytest 和 ruff 是跑測試和檢查語法用的。

## 怎麼用

```bash
python -m grok_x_drafts.cli "出門旅行前省錢的小技巧"
python -m grok_x_drafts.cli "交通時間怎麼抓" --source article.txt --count 2
python -m grok_x_drafts.cli "主題" --source - --out drafts.md
```

金鑰從環境變數 `XAI_API_KEY` 讀，模型用 `XAI_MODEL`（預設 `grok-4`），端點用 `XAI_BASE_URL`（預設 `https://api.x.ai/v1`）。沒設定金鑰會直接報錯，不會偷偷連出去。

輸出檔最後有一段「---依據---」，附原文摘錄供人工核對，那段不是要發的正文。
