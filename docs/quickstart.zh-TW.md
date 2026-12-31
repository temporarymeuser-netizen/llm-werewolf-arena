# 六人局快速入門

[免安裝對局回放](https://temporarymeuser-netizen.github.io/llm-werewolf-arena/#replay) · [評測儀表板](https://temporarymeuser-netizen.github.io/llm-werewolf-arena/#benchmark)

網站使用六局固定腳本的公開投票紀錄。回放時可以先猜狼人，再揭曉角色。下載的 JSON 包含示範角色答案，請在體驗後再查看。網站不會要求 API Key。

在目前的原始碼根目錄執行 `python examples/demo.py`，只需 Python 3.11 以上，不需安裝套件或設定金鑰。示範會在暫存目錄跑六局，核對基準，並印出席位勝率與模擬裁判的一致率。結束後自動清除暫存戰報。

若已有安裝新版程式與本機戰報，可執行 `werewolf-arena --chart reports/RUN_ID` 查看分陣營圖表。用 `werewolf-arena --offline --audit-judges reports/RUN_ID/game-0001.json` 檢查模擬裁判。A、B 代表兩個裁判，1、2 代表原始與反轉的角色列表。n 是雙方都給分的席位數。沒有共同評分時顯示 n/a。詳見[裁判分析](judge-audit.md)。請勿公開 audit.json。

使用 Python 3.11 以上版本與 Git。在 Windows PowerShell 執行以下指令。若已下載原始碼，直接在專案根目錄從建立虛擬環境開始。以下新指令需要目前分支的原始碼，v0.1.0 安裝檔尚未包含配對實驗和成本估算。

```powershell
git clone https://github.com/temporarymeuser-netizen/llm-werewolf-arena.git
cd llm-werewolf-arena
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m werewolf_arena --offline --games 2 --seed 42 --quiet
```

macOS 或 Linux 請在專案根目錄執行以下指令。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m werewolf_arena --offline --games 2 --seed 42 --quiet
```

## 讀懂第一份結果

預設六席包含兩名狼人、一名預言家、一名女巫與兩名村民。離線模式使用固定策略，不需要金鑰，也不會呼叫裁判。兩局都會看到 `Winner: wolves`，最後一行為 `offline  4/12 (33.3%)`。同一支程式控制雙方，每局只有兩個狼人席位獲勝。這裡計算席位勝率，無法據此判斷語言模型的能力。

每次執行會建立不同的 reports 子目錄。將 RUN_ID 換成剛才印出的資料夾名稱。第一行只讀取統計，第二行另跑三對、共六局離線實驗。

```powershell
.\.venv\Scripts\python.exe -m werewolf_arena --public-summary reports/RUN_ID
.\.venv\Scripts\python.exe -m werewolf_arena --offline --pairs 3 --seed 42 --quiet
```

檢查第二次執行的 `leaderboard.json` 中的 `paired` 欄位，與[公開基準](../benchmarks/paired-control.json)比對。若發現差異，請使用[實驗回饋表](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/issues/new?template=reproduction.yml)。請勿上傳完整戰報、私訊、提示詞或憑證。

## 離線比較裁判重評結果

若只想比較同一位裁判重評時的波動，請先用上方配對實驗產生的目錄執行以下離線指令。這個步驟不會呼叫付費模型。

```powershell
.\.venv\Scripts\python.exe -m werewolf_arena --offline --repeatability reports/RUN_ID
```

每個裁判以原始和反轉順序各評兩次。same 是同序重評的平均絕對分差，cross 是跨順序的平均絕對分差，gap 為兩者之差（cross 減 same）。相同種子的對局會先合併，只有一個有效種子時，標準誤顯示 n/a。請勿分享含裁判文字的 study.json。詳見[研究方法](judge-audit.md#repeatability-across-deals)。

## 設定金鑰並開始付費測試

先確認你有權使用範例中的玩家和裁判模型，並確認費率。每位玩家依自己的可見資訊做多次決策。裁判在結束後另行接收完整事件，包含私密行動與真人文字。兩者都可能計費。請先取得參與者同意。

以下 PowerShell 指令會遮蔽輸入，不會把金鑰寫進指令歷史。請在新的終端機中執行，避免覆蓋已設定的環境變數。只有要開始付費測試時才執行。

```powershell
$key = Read-Host 'OpenAI API key' -AsSecureString
try {
    $env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $key).Password
    .\.venv\Scripts\python.exe -m werewolf_arena --config examples/arena.toml --games 1 --quiet
} finally {
    Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
    $key.Dispose()
}
```

金鑰在執行期間會存在程序環境中。請勿把金鑰貼進 TOML、Git 或公開討論。若裁判失敗，已完成的對局結果仍會保留。請先檢查模型存取權和用量，再決定是否重新評分。參閱[實驗與費用說明](../benchmarks/README.md)。
