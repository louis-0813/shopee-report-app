# 蝦皮智取店 拍照回報工具

給一位蝦皮店到店（智取店）晚班兼職人員自己用的手機網頁 App。單人跑多家分店，每個項目拍照後傳 LINE 群組回報。用 iPhone（iOS 27）Safari 的「加入主畫面」當 App 使用，只有本人使用，不上架。

## 檔案與部署
- `index.html`：整個 App（HTML、CSS、JS 都在這一個檔案，沒有建置步驟、沒有外部套件）
- `apple-touch-icon.png`：主畫面圖示
- `schedule.json`：本週班表（App 讀取），`schedule.ics`：行事曆訂閱檔，`schedule-history.json`：最近 10 週的班（產生 ics 用）
- `tools/build_schedule.py`：把一週班表 JSON 寫成上面三個檔案，用法寫在檔案開頭
- 部署：GitHub Pages，main 分支根目錄。push 後 1–2 分鐘生效
- commit 訊息用版本號，例如 `v3.1.5`，之後依序往上加

## 一定要遵守的規則
- **所有日期時間一律用台灣時間（UTC+8），不看手機時區。** 程式用 `nowTP()` 取得「台灣牆上時間」的 Date，一律用 `getUTC*` 讀取。不要改用 `toLocale*` 或 `getHours()`
- 工作日以台灣時間凌晨 5 點換日（`workDay()`），但出勤回報的日期顯示當下的台灣日期
- 代號寫法：中文在前、代號放括號在後，例如 隔日到貨(NDD)、無包裝隔日到貨(FBS)、蝦皮特選(SCS)、店到家(HD)
- 浮水印：預設在照片左下角，**純白底（不透明）**黑字，格式 `MM/DD 區域 分店 晚`；**只有「上班回報」加上即時時間** `HH:mm`
- 滯留資訊預設印在照片**左上角**另一個框，同樣純白底；**只有「滯留日期表」和「滯留回報」印滯留框**，兩者共用同一份滯留資料（存在「滯留回報」底下）
- 兩個浮水印框都可以在預覽照片上用手指拖動，位置記在 `cfg.wmPos`，下一張沿用；「位置還原」回到預設角落
- 分店名稱要醒目：拍照視窗和預覽視窗都用大字橘色顯示分店，分店列的順序數字也放大
- 改預設值或資料結構時，**不能蓋掉使用者在手機上自己改過的設定**：把 `cfg.ver` 加 1，在對應的 `if (savedVer < N)` 區塊只補新東西、改需要改的欄位
- 介面文字用繁體中文，不用 emoji，不用驚嘆號

## 工作方式（和 Claude 合作）
- 一律用繁體中文回答
- 使用者問「某個功能在哪」「改這裡會影響哪裡」時，先用 codebase-memory-mcp 查（專案名 `shopee-report-app`，`index.html` 裡 `<script>` 的函式都有被索引），再打開相關段落確認；索引沒抓到的就直接讀檔案
- 改程式前先說要改什麼，等使用者說好再動手
- 改完照「測試方式」測試，測過再 commit 並 push 到 main，commit 訊息用下一個版本號
- 開工前先 `git pull`，本機可能落後 GitHub（排程任務會直接 push 班表）
- 有新的規則或決定，順便更新這份 CLAUDE.md

## 資料（全部存在手機本機）
- `localStorage['report.cfg']`：設定。`ver`（目前 6）、`name`、`branches`、`items`（拍照回報項目）、`flow`（作業流程）、`caption`、`showItem`、`wmPos`（`{main:[fx,fy], det:[fx,fy]}`，0～1 為框在可移動範圍內的位置，沒有就用預設左下／左上）
  - item：`{id, name, stamp?, detail?: 'box'|'each', detFrom?, link?}`。`detFrom` 表示滯留資料借用另一個項目（滯留日期表 `detFrom:'stay'`）；`stamp` 浮水印加時間；`detail` 有滯留欄位（box 第二欄叫裸箱，each 叫包裹）；`link` 對應流程步驟，該步驟跳過時照片也算完成；照片「存相簿」或「傳 LINE」任一步完成，就自動勾選該步驟
  - flow：`{id, name, start?, deadline?, must?, optional?, notes}`
- `localStorage['report.day']`：當日紀錄。`visits[分店id] = {items, tasks, locked, intake}`
  - 滯留資料：`items[id].detail = {rows: [{date, box, bare, reason}]}`，每個日期一筆；原因預設「無合適櫃位」「錯店」
  - `tasks[流程id]` 為 `true`（完成）或 `'skip'`
  - `intake = {box, bare}`：司機進貨數
  - `intakeBy = {ndd, scs, std}`，各為 `{box, bare}`：隔日到貨(NDD)、蝦皮特選(SCS)、標準配送的進貨量，只記錄、不對帳、不算進進貨量公式，會列在「複製進貨量」文字裡
  - item 紀錄的 `taken`：`true` 表示真的拍過；只因填滯留資料而建立的紀錄是 `false`，清單仍顯示「未拍」
  - `notified`：已跳過的提醒
- `localStorage['report.sched']`：上次讀到的 `schedule.json`，離線時用
- `localStorage['report.att']`：出勤歷史，key 是日期，`{start, end, rest}`，時間是 4 位數如 `1830`
- IndexedDB `report-photos`：當天上班回報、離店回報的浮水印照片，給進離店單合成用，換日清除

## 功能
- 分店切換、各店進度分開
- 作業流程（10 步，有截止時間的在右邊標時間，可跳過的有跳過鈕）與拍照回報清單（11 項）分開兩塊
- 拍照或選相簿 → 自動壓浮水印 → 透過 iOS 分享選單「存到相簿」和「傳到 LINE」，兩步都做才算完成。相簿照片讀 EXIF 拍攝時間；照片不是今天這個班拍的（以凌晨 5 點換日）會跳紅字提醒，也不拿來填出勤時間
- 上班時間取第一家分店的上班回報；同一家重拍或改時間會更新，手動填過（`day.startManual`）就不動
- 滯留日期表、滯留回報：逐日期新增滯留紀錄（兩項共用），印在照片左上角，也會加在複製文字裡
- 當日進貨量 =（司機進貨物流箱＋裸箱）−（滯留回報的物流箱＋裸箱）；下方另有隔日到貨(NDD)、蝦皮特選(SCS)、標準配送 3 組箱／裸欄位，只記錄
- 截止提醒：頁首固定顯示下一個截止；截止前 30、10 分鐘和截止當下跳大字視窗並嗶聲；超過 1 小時不再跳，紅框與頁首也不再顯示。每家分店都適用同樣的截止時間，各自計算。只有 App 開著才有效（網頁 App 無法背景推播）
- 出勤回報：固定格式文字可複製或傳 LINE；出勤紀錄可看每月總工時（休息時間填分鐘數會扣除）
- 進離店單合成：2–4 張照片，每種張數兩種版面
- 離店時提醒鎖門錄影 2 秒，並列出未完成項目
- 今日總覽：頁面最上方 4 張數字卡（完成分店、今日進貨、今日滯留、本月工時）。分店依今天班表；沒有班表時算今天有紀錄的分店。進貨只算有填司機進貨的分店，滯留取各店「滯留回報」
- 作業流程與拍照清單上方各有分段進度條，完成時由左往右填滿（只切換 class，不重建元素，才有動畫）
- 出勤紀錄有每月長條圖：一天一條，今天用強調色，上方虛線最低 8 小時

## 班表
- 店長每週日下午在 LINE 群組相簿貼下週班表（Excel 截圖，橫列是人名、直欄是日期，格子寫「分店/分店」和時間）。LINE 相簿沒有 API，使用者手動把圖存到 Google 雲端硬碟「蝦皮班表」資料夾（帳號 a0975865749）
- 每週日晚上由 Claude 排程任務讀最新的圖，只抽出本人那一列，跑 `tools/build_schedule.py` 後 commit「班表 M/D–M/D」並 push。`schedule.json` 不放姓名
- 表頭「包裹重新分配門市」→ `redistribute`，「沒有隔日到貨門市」→ `no_ndd`；臨時加班放 `extra`
- App 開啟或回到前景時抓 `schedule.json`：今天有班就自動新增缺少的分店（名稱「區域 簡稱」）、沒選分店時切到第一間、分店列依班表順序排並標號；不在 `redistribute` 的分店第一次進入時自動跳過流程 f10（包裹重新分配），可按復原
- 「本週班表」視窗可用 webcal 訂閱 `schedule.ics` 到 iPhone 行事曆
- 上傳班表用 iPhone 捷徑「上傳班表」（使用者自己在手機上建，不在 repo 裡）：接收分享的圖片，沒有輸入時改成選取照片，改名為「班表 yyyy-MM-dd HHmm」後存到 Google 雲端硬碟「蝦皮班表」資料夾。App 在「本週班表」視窗和設定裡有按鈕，用 `shortcuts://run-shortcut?name=上傳班表` 叫出捷徑。名稱若改，按鈕網址要一起改

## 晚班作業流程（預設）
1. 打包隔日到貨(NDD)、無包裝隔日到貨包裹(FBS)，20:00 前，務必完成
2. 上架黑箱(蝦皮特選SCS、無包裝隔日到貨FBS)，20:30 前，務必完成
3. 打包蝦皮特選(SCS)、店到家(HD)，21:00 前，可跳過
4. 上架隔日到貨包裹(NDD)，21:30 前，務必完成
5. 上架店到家包裹(HD)，21:00–23:00，可跳過
6. 打包標準配送包裹
7. 寄件櫃清空，可跳過
8. 上架一般包裹（無合適或無材積包裹切換手動，停留 11 分鐘）
9. 包裹重新分配，可跳過
10. 門市清潔

## 測試方式
沒有自動測試。改完用 Playwright（Python）開 `index.html`，模擬 iPhone 尺寸（393×852），把 `navigator.share` 換成假函式，用 `page.clock` 固定時間，並把瀏覽器時區設成 UTC，確認仍顯示台灣時間。iPhone 實機的相機、相簿與分享選單只能由使用者自己確認。

這台 Windows 電腦沒有裝 Python 和 Playwright（要裝得下載套件，先問使用者）。沒裝時改用 Node.js 內建的 WebSocket，透過 Chrome DevTools Protocol 跑本機 Chrome（`--headless=new --remote-debugging-port`）做同樣的事：`Emulation.setDeviceMetricsOverride` 393×852、`Emulation.setTimezoneOverride` UTC、注入腳本固定 `Date`、換掉 `navigator.share`，拖曳用 `Input.dispatchMouseEvent`／`Input.dispatchTouchEvent`。headless 合成 2048 px JPEG 可能超過 1 秒，等待時間要留夠。CLAUDE.md 是 CRLF 換行，用腳本比對文字時要先處理 `\r\n`

## 待討論、尚未做
- 每日回報紀錄（使用者說先不做）
- 作業流程 01、02、03 寫著要拍照回傳群組，但拍照清單沒有對應項目，還沒確認要不要加
- 「上傳班表」捷徑（2026-12-06 建到一半）：使用者 iPhone 的捷徑內容是「從分享表單接收影像，若沒有輸入：要求照片」→「格式化 目前的日期」→「設定 捷徑輸入 名稱為 班表 格式化的日期」→「將 已重新命名的項目 儲存到…」（英文動作名 Save File）。Google 雲端硬碟不能在捷徑裡預先指定資料夾，所以要打開「詢問儲存位置」，每次手動選 Drive › 蝦皮班表。還沒確認：第一次實際上傳有沒有成功、「格式化」是否已設成自訂格式 yyyy-MM-dd HHmm、名稱「班表」後面有沒有空格、最後的「顯示通知」還沒加
- 帶使用者操作 iPhone 時，只講他截圖裡實際出現的名稱；他的 iPhone 有些動作顯示英文（例如 Save File），沒看過的選單先請他截圖，不要猜
