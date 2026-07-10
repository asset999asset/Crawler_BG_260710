import pandas as pd
import time
from playwright.sync_api import sync_playwright

def get_text(page, selector):
    return page.locator(selector).inner_text().strip() if page.locator(selector).count() > 0 else "無"

def process_all_games(excel_file):
    print(f"正在讀取檔案: {excel_file}")
    df = pd.read_excel(excel_file)
    all_game_data = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        for index, row in df.iterrows():
            url = f"https://bghut.com/{row['連結']}"
            print(f"[{index+1}/{len(df)}] 正在爬取: {row['產品名稱']}")
            
            page = browser.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded")
                
                # 1. 精確標題
                name = page.locator('.title').evaluate("el => { const c = el.cloneNode(true); const r = c.querySelector('.pull-right'); if(r) r.remove(); return c.innerText.trim(); }")
                
                # 2. 描述
                description = get_text(page, '#resetSize')
                
                # 3. BGG 規格
                bgg_data = {}
                for item in page.locator('.bgg-data-item').all():
                    label = item.locator('.bgg-data-label').inner_text()
                    value = item.locator('.bgg-data-value').inner_text()
                    sub = item.locator('.bgg-data-sub')
                    if sub.count() > 0: value += f" ({sub.inner_text()})"
                    bgg_data[label] = value
                
                # 4. 牌套資訊 (處理多種尺寸：尺寸(張數) | 尺寸(張數))
                sleeve_list = []
                size_items = page.locator('.bgg-sleeves-size')
                for j in range(size_items.count()):
                    size_div = size_items.nth(j)
                    mm = size_div.locator('.bgg-sleeves-mm').inner_text().strip()
                    count = size_div.locator('.bgg-sleeves-count').inner_text().strip()
                    sleeve_list.append(f"{mm}({count})")
                
                sleeve_summary = " | ".join(sleeve_list)
                
                # 5. 詳細建議
                sleeve_details = []
                for rec in page.locator('.bgg-sleeves-rec').all():
                    brand = rec.locator('.bgg-sleeves-brand').inner_text()
                    n_s = rec.locator('.bgg-sleeves-rec-name').inner_text().strip()
                    meta = rec.locator('.bgg-sleeves-meta').inner_text().replace('\n', ' ')
                    sleeve_details.append(f"{brand} {n_s} ({meta})")

                # 整合資料
                all_game_data.append({
                    "遊戲名稱": name,
                    "牌套尺寸與張數": sleeve_summary,
                    "詳細牌套建議": " | ".join(sleeve_details),
                    "價格": get_text(page, '#ECS_SHOPPRICE'),
                    "BGG 評分": bgg_data.get("BGG 評分", "無"),
                    "BGG 排名": bgg_data.get("BGG 排名", "無"),
                    "出版年份": bgg_data.get("一刷出版", "無"),
                    "遊戲人數": bgg_data.get("遊戲人數", "無"),
                    "遊戲時間": bgg_data.get("遊戲時間", "無"),
                    "產品完整描述": description,
                    "連結": url
                })
                
            except Exception as e:
                print(f"  處理失敗: {e}")
            finally:
                page.close()
                time.sleep(1)
        
        browser.close()

    pd.DataFrame(all_game_data).to_excel("桌遊完整規格資料.xlsx", index=False)
    print("\n任務完成！資料已儲存至 '桌遊完整規格資料.xlsx'")

if __name__ == "__main__":
    # 請確認 Excel 檔名
    process_all_games("products_data.xlsx")