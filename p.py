import math
import time
import random
import pandas as pd  # 匯入 pandas
from playwright.sync_api import sync_playwright

def crawl_all_products():
    all_data = []  # 用來存放所有產品的列表
    
    with sync_playwright() as p:
        # 啟動瀏覽器
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        base_url_template = "https://bghut.com/category-23-b0-min0-max0-attr0-{}-goods_id-DESC.html"
        
        # 前往第一頁取得總記錄數
        first_url = base_url_template.format(1)
        page.goto(first_url, wait_until="networkidle")

        # 1. 自動計算總頁數
        total_text = page.locator('div.row.text-center strong').first.inner_text()
        total_records = int(total_text)
        items_per_page = 24
        total_pages = math.ceil(total_records / items_per_page)
        
        print(f"總計 {total_records} 個產品，共 {total_pages} 頁，開始爬取...\n")

        # 2. 開始逐頁遍歷
        for page_num in range(1, total_pages + 1):
            print(f"正在處理第 {page_num} / {total_pages} 頁...")
            
            if page_num > 1:
                page.goto(base_url_template.format(page_num), wait_until="networkidle")
            
            form = page.locator('form[name="compareForm"]')
            items = form.locator('div.col-ss-6')
            count = items.count()

            # 3. 提取該頁資料
            for i in range(count):
                item = items.nth(i)
                
                # 名稱
                img = item.locator('img')
                name = img.get_attribute('alt') or '無名稱'
                
                # 價格
                price = item.locator('span.text-danger')
                price_text = price.inner_text().strip() if price.count() else '無價格'
                
                # 連結
                link_tag = item.locator('.ec-img-wrap a')
                link = link_tag.get_attribute('href') if link_tag.count() > 0 else '無連結'
                
                # 將資料存入字典並加入列表
                all_data.append({
                    "產品名稱": name,
                    "價格": price_text,
                    "連結": link
                })
            
            time.sleep(random.uniform(1, 2))
            print("-" * 50)

        browser.close()

    # 4. 匯出 Excel
    if all_data:
        df = pd.DataFrame(all_data)
        file_name = "products_data.xlsx"
        df.to_excel(file_name, index=False)
        print(f"爬取完成！已成功匯出 {len(all_data)} 筆資料至 {file_name}")
    else:
        print("未抓取到任何資料。")

if __name__ == "__main__":
    crawl_all_products()