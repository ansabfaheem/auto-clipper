import os
from playwright.sync_api import sync_playwright

dest_dir1 = r"c:\Users\ansab\Desktop\AUTO CLIPPER\screenshots"
dest_dir2 = r"C:\Users\ansab\.gemini\antigravity\brain\138d1932-5a2c-496a-bbb4-3eb1f6f08e89"
os.makedirs(dest_dir1, exist_ok=True)
os.makedirs(dest_dir2, exist_ok=True)

def main():
    print("[SCREENSHOTS] Launching Chromium to capture localhost:8000...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 1100})
        
        # Navigate to localhost:8000
        page.goto("http://127.0.0.1:8000", wait_until="networkidle")
        
        # Switch to Stage 3 tab
        page.click("#tab-step-3")
        page.wait_for_timeout(800)
        
        # 1. Screenshot Podcast Mode
        p1 = os.path.join(dest_dir1, "01_stage3_podcast_mode.png")
        p1_art = os.path.join(dest_dir2, "01_stage3_podcast_mode.png")
        page.screenshot(path=p1, full_page=True)
        page.screenshot(path=p1_art, full_page=True)
        print("Captured 01_stage3_podcast_mode.png")
        
        # 2. Click Gaming Mode
        page.click(".mode-switch-btn[data-mode='gaming']")
        page.wait_for_timeout(800)
        p2 = os.path.join(dest_dir1, "02_stage3_gaming_mode_longform.png")
        p2_art = os.path.join(dest_dir2, "02_stage3_gaming_mode_longform.png")
        page.screenshot(path=p2, full_page=True)
        page.screenshot(path=p2_art, full_page=True)
        print("Captured 02_stage3_gaming_mode_longform.png")
        
        # 3. Click Short Clip
        page.click(".gaming-submode-btn[data-submode='short_clip']")
        page.wait_for_timeout(500)
        p3 = os.path.join(dest_dir1, "03_stage3_gaming_short_clip.png")
        p3_art = os.path.join(dest_dir2, "03_stage3_gaming_short_clip.png")
        page.screenshot(path=p3, full_page=True)
        page.screenshot(path=p3_art, full_page=True)
        print("Captured 03_stage3_gaming_short_clip.png")
        
        # 4. Click Long Form again and select Gameplay + Cam layout
        page.click(".gaming-submode-btn[data-submode='long_form']")
        page.wait_for_timeout(300)
        page.click(".gaming-layout-btn[data-layout='gaming_gameplay_cam']")
        page.wait_for_timeout(300)
        page.fill("#gaming-branding-text", "@GTA6_Highlights")
        page.wait_for_timeout(300)
        
        p4 = os.path.join(dest_dir1, "04_stage3_gaming_gameplay_cam.png")
        p4_art = os.path.join(dest_dir2, "04_stage3_gaming_gameplay_cam.png")
        page.screenshot(path=p4, full_page=True)
        page.screenshot(path=p4_art, full_page=True)
        print("Captured 04_stage3_gaming_gameplay_cam.png")
        
        browser.close()
        print("[SCREENSHOTS] All screenshots captured successfully!")

if __name__ == "__main__":
    main()
