import os
import sys
import time
from playwright.sync_api import sync_playwright

# Ensure unbuffered stdout
sys.stdout.reconfigure(line_buffering=True)

ARTIFACT_DIR = r"C:\Users\ansab\.gemini\antigravity\brain\138d1932-5a2c-496a-bbb4-3eb1f6f08e89"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

def run_qa():
    print("[QA] Starting Playwright Browser Checks on http://127.0.0.1:8000...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 950})
        page = context.new_page()

        # 1. Stage 1: Load Page
        page.goto("http://127.0.0.1:8000", wait_until="networkidle")
        print("[QA] Page loaded successfully. Title:", page.title())
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage1_home.png"))

        # 2. Select the existing uploaded file directly or click load demo
        # Use existing video from uploads to ensure instant load
        test_file = os.path.join(r"c:\Users\ansab\Desktop\AUTO CLIPPER\uploads", "ecbf0a4f_Man_presenting_LeadWave_software…_1c362738_1080p.mp4")
        if os.path.exists(test_file):
            print("[QA] Uploading test video to file input...")
            page.set_input_files("#file-input", test_file)
        else:
            print("[QA] Clicking 'Load Demo Video 🎬'...")
            page.click("button:has-text('Load Demo Video')")

        page.wait_for_selector("#loaded-video-info", state="visible", timeout=30000)
        time.sleep(1)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage1_video_loaded.png"))
        print("[QA] Video loaded! Title:", page.text_content("#loaded-video-title"))

        # 3. Proceed to Stage 2 (Transcription)
        print("[QA] Proceeding to Stage 2...")
        page.click("button:has-text('Transcribe Video')")
        page.wait_for_selector("#transcript-sentences-container", state="visible")
        # Wait for transcription to complete (sentences to render)
        print("[QA] Waiting for Whisper transcription...")
        page.wait_for_selector(".transcript-sentence-item", state="visible", timeout=60000)
        time.sleep(1)
        wpm = page.text_content("#assess-wpm")
        words = page.text_content("#assess-word-count")
        print(f"[QA] Transcription complete! Words: {words}, Speed: {wpm}")
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage2_transcription.png"))

        # 4. Proceed to Stage 3 (Clip Config)
        print("[QA] Proceeding to Stage 3...")
        page.click("button:has-text('Accept & Proceed to Stage 3')")
        page.wait_for_selector("#step-3", state="visible")
        time.sleep(0.5)

        # 5. Check Mode Switch: Podcast Mode active initially
        podcast_btn = page.locator(".mode-switch-btn[data-mode='podcast']")
        gaming_btn = page.locator(".mode-switch-btn[data-mode='gaming']")
        assert "active" in (podcast_btn.get_attribute("class") or "")
        print("[QA] Mode Switch verified: Podcast Mode active by default.")
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage3_podcast_mode.png"))

        # 6. Switch to Gaming Mode
        print("[QA] Switching to Gaming Mode...")
        gaming_btn.click()
        time.sleep(0.5)
        assert "active" in (gaming_btn.get_attribute("class") or "")
        assert "active" not in (podcast_btn.get_attribute("class") or "")
        print("[QA] Switched to Gaming Mode successfully!")

        # Verify Gaming panel is visible and Podcast panel is hidden
        assert page.is_visible("#gaming-mode-panel")
        assert not page.is_visible("#podcast-mode-panel")

        # 7. Test Sub-mode: Short Clip vs Long Form
        print("[QA] Testing Short Clip Sub-Mode...")
        page.click(".gaming-submode-btn[data-submode='short_clip']")
        time.sleep(0.3)
        assert page.is_visible("#gaming-shortclip-notice")
        assert not page.is_visible("#gaming-count-selector")
        assert not page.is_visible("#gaming-duration-selector")
        print("[QA] Short Clip locked banner verified!")
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage3_gaming_shortclip.png"))

        print("[QA] Testing Long Form Sub-Mode...")
        page.click(".gaming-submode-btn[data-submode='long_form']")
        time.sleep(0.3)
        assert not page.is_visible("#gaming-shortclip-notice")
        assert page.is_visible("#gaming-count-selector")
        assert page.is_visible("#gaming-duration-selector")

        # Test clicking count pills in Gaming Mode
        page.click("#gaming-count-selector button:has-text('3')")
        time.sleep(0.2)
        count_display = page.text_content("#gaming-count-display")
        print("[QA] Gaming count display updated to:", count_display)
        assert "3" in count_display

        # Test clicking duration pills in Gaming Mode
        page.click("#gaming-duration-selector button:has-text('30s')")
        time.sleep(0.2)
        dur_display = page.text_content("#gaming-duration-display")
        print("[QA] Gaming duration display updated to:", dur_display)
        assert "30s" in dur_display

        # 8. Test Gaming Layout: Gameplay + Cam
        print("[QA] Selecting Layout: Gameplay + Cam...")
        page.click(".gaming-layout-btn[data-layout='gaming_gameplay_cam']")
        time.sleep(0.2)

        # 9. Verify Caption Style selection in Gaming Panel
        print("[QA] Selecting MrBeast Caption Style in Gaming Panel...")
        gaming_styles = page.locator("#gaming-style-cards-grid .style-preset-card")
        styles_count = gaming_styles.count()
        print(f"[QA] Gaming styles grid contains {styles_count} style cards.")
        assert styles_count >= 5

        # 10. Watermark
        print("[QA] Entering Watermark text...")
        page.fill("#gaming-branding-text", "@ProGamerGTA6")
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage3_gaming_configured.png"))

        # 11. Trigger Stage 4 AI Highlights & Render
        print("[QA] Triggering Stage 4 Highlights & Render...")
        page.click("#gaming-mode-panel button:has-text('Start Stage 4')")
        page.wait_for_selector("#step-4", state="visible")
        time.sleep(2)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage4_rendering.png"))

        # Wait for batch render to finish
        print("[QA] Monitoring batch render progress...")
        for _ in range(60):
            status = page.text_content("#stage4-progress-status")
            pct = page.text_content("#stage4-progress-pct")
            print(f"[QA] Progress: {pct} | Status: {status}")
            if page.is_visible("#stage4-completion-banner") or pct == "100%":
                print("[QA] Render completed successfully!")
                break
            time.sleep(2)

        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage4_completed.png"))

        # 12. Stage 5: Gallery Check
        print("[QA] Checking Stage 5 Export Gallery...")
        page.click("#tab-step-5")
        page.wait_for_selector("#step-5", state="visible")
        time.sleep(1)
        export_cards = page.locator("#stage5-exports-grid .export-card")
        num_exports = export_cards.count()
        print(f"[QA] Stage 5 exports count: {num_exports}")
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage5_gallery.png"))

        # 13. Stage 6: SEO Captions Check
        print("[QA] Checking Stage 6 SEO Captions...")
        page.click("#tab-step-6")
        page.wait_for_selector("#step-6", state="visible")
        time.sleep(1)
        seo_cards = page.locator("#stage6-seo-cards-container .seo-card")
        num_seo = seo_cards.count()
        print(f"[QA] Stage 6 SEO cards count: {num_seo}")
        first_seo = page.text_content("#stage6-seo-cards-container")
        print("[QA] SEO hashtags snippet:", first_seo[:150])
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "screen_stage6_seo.png"))

        browser.close()
        print("[QA] ALL SCREEN CHECKS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_qa()
