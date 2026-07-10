import pandas as pd
import requests
import os
import time
import re
from playwright.sync_api import sync_playwright

def clean_filename(name):
    """統一處理檔名，符號轉底線"""
    name = re.sub(r'[^a-zA-Z0-9\u4e00-\u9fa5]', '_', str(name))
    name = re.sub(r'_+', '_', name).strip('_')
    return name

def get_text(page, selector):
    return page.locator(selector).inner_text().strip() if page.locator(selector).count() > 0 else "無"

def download_image(img_url, folder_path):
    try:
        if not img_url.startswith("http"):
            img_url = f"https://bghut.com/{img_url}"
        
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(img_url, headers=headers, stream=True)
        
        if response.status_code == 200:
            # 取得原始檔名並清理
            filename = os.path.basename(img_url.split('?')[0])
            save_path = os.path.join(folder_path, filename)
            with open(save_path, 'wb') as f:
                f.write(response.content)
            return True
    except Exception as e:
        print(f"  圖片下載錯誤: {e}")
    return False

def process_games(excel_file):
    # 修正：使用 read_excel 讀取 xlsx 檔案
    print(f"正在讀取檔案: {excel_file}")
    df = pd.read_excel(excel_file)
    all_game_data = []

    if not os.path.exists("遊戲圖片庫"):
        os.makedirs("遊戲圖片庫")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        for index, row in df.iterrows():
            url = row['連結']
            raw_name = str(row['產品名稱'])
            game_name = clean_filename(raw_name)
            folder_path = os.path.join("遊戲圖片庫", game_name)
            
            if not os.path.exists(folder_path):
                os.makedirs(folder_path)

            print(f"[{index+1}/{len(df)}] 正在處理: {raw_name}")
            page = browser.new_page()
            try:
                full_url = f"https://bghut.com/{url}"
                page.goto(full_url, wait_until="domcontentloaded")
                
                # ... (其他抓取邏輯) ...
                
                # 3. 抓取圖片 (擴大範圍以涵蓋新舊結構)
                # 這裡同時找 rel="zoom1", id="zoom1", 以及 class="MagicZoom"
                try:
                    # 給予 3 秒等待圖片容器出現
                    page.wait_for_selector('a[rel="zoom1"], a#zoom1, a.MagicZoom', timeout=3000)
                    
                    # 選取所有符合條件的連結
                    images = page.locator('a[rel="zoom1"], a#zoom1, a.MagicZoom')
                    count = images.count()
                    print(f"  偵測到 {count} 個圖片連結點...")
                    
                    for i in range(count):
                        # 優先抓取 href，若為空則抓取 img 的 src
                        img_link = images.nth(i).get_attribute('href')
                        if not img_link:
                            img_link = images.nth(i).locator('img').get_attribute('src')
                        
                        if img_link:
                            download_image(img_link, folder_path)
                            
                except Exception as e:
                    print(f"  [提示] {raw_name} 圖片抓取時發生問題: {e}")
            finally:
                page.close()
                time.sleep(1)
        
        browser.close()

    pd.DataFrame(all_game_data).to_excel("爬蟲結果.xlsx", index=False)
    print("\n所有任務完成！資料已儲存至 '爬蟲結果.xlsx'")

if __name__ == "__main__":
    # 務必確認你的 Excel 檔案確切檔名
    target_file = "products_data.xlsx"
    if os.path.exists(target_file):
        process_games(target_file)
    else:
        print(f"錯誤：找不到檔案 '{target_file}'，請確認是否在同目錄下。")