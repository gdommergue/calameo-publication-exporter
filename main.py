import argparse
import asyncio
import os
import json
import time
from playwright.async_api import async_playwright
from downloader import download_book
from cleaner import clean_all_svgs
from converter import create_pdf_from_svgs

# --- Configuration ---
PAGE1_URL_PATTERN = "p1.svgz"
METADATA_URL_PATTERN = "https://d.calameo.com/pinwheel/viewer/book/get?bkcode="
COOKIE_BUTTON_SELECTOR = "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll"

async def scrape_urls(book_url: str):
    """
    Uses Playwright to navigate to the book URL and intercept the
    Page 1 URL and Metadata URL.
    """
    print(f"🔍 Navigating to {book_url}...")
    
    found_urls = {
        "page1_url": None,
        "metadata_url": None
    }

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        # Define request handler to intercept URLs
        def handle_request(request):
            if PAGE1_URL_PATTERN in request.url and found_urls["page1_url"] is None:
                print(f"🎯 Found Page 1 URL: {request.url}")
                found_urls["page1_url"] = request.url
            
            if METADATA_URL_PATTERN in request.url and found_urls["metadata_url"] is None:
                print(f"🎯 Found Metadata URL: {request.url}")
                found_urls["metadata_url"] = request.url

        page.on("request", handle_request)

        try:
            await page.goto(book_url)
            
            # Handle cookies if present
            try:
                cookie_button = page.locator(COOKIE_BUTTON_SELECTOR)
                if await cookie_button.is_visible(timeout=5000):
                    print("🍪 Accepting cookies...")
                    await cookie_button.click()
            except Exception:
                pass # Cookie banner might not appear or is different

            # Wait for network to settle or until we have both URLs
            # We'll poll for a bit
            for _ in range(20): # Wait up to 20 seconds
                if found_urls["page1_url"] and found_urls["metadata_url"]:
                    break
                await asyncio.sleep(1)
                
            # If still missing, scroll a bit to trigger loading
            if not found_urls["page1_url"]:
                print("Scrolling to trigger load...")
                await page.mouse.wheel(0, 1000)
                await asyncio.sleep(2)

        except Exception as e:
            print(f"❌ Error during scraping: {e}")
        finally:
            await browser.close()

    return found_urls

async def main():
    parser = argparse.ArgumentParser(description="Calameo Downloader 2025")
    parser.add_argument("--url", required=True, help="URL of the Calameo book")
    parser.add_argument("--output-dir", default="downloads", help="Directory to save downloads")
    args = parser.parse_args()

    # 1. Scrape URLs
    urls = await scrape_urls(args.url)
    
    if not urls["page1_url"] or not urls["metadata_url"]:
        print("❌ Failed to capture necessary URLs. Exiting.")
        return

    # 2. Fetch Metadata (to get book ID and page count)
    # We can use the metadata URL we found to fetch the JSON content directly
    import requests
    print("📦 Fetching metadata...")
    try:
        resp = requests.get(urls["metadata_url"])
        resp.raise_for_status()
        metadata_json = resp.json()
        
        book_id = metadata_json["content"]["id"]
        book_title = metadata_json["content"]["name"]
        num_pages = metadata_json["content"]["document"]["pages"]
        
        print(f"📘 Book: {book_title} (ID: {book_id}, Pages: {num_pages})")
        
        # Prepare metadata dict for downloader
        book_metadata = {
            "page1_url": urls["page1_url"],
            "num_pages": num_pages,
            "book_id": book_id,
            "title": book_title
        }
        
    except Exception as e:
        print(f"❌ Failed to fetch metadata content: {e}")
        return

    # 3. Setup Directories
    book_dir = os.path.join(args.output_dir, book_id)
    raw_svg_dir = os.path.join(book_dir, "raw_svgs")
    cleaned_svg_dir = os.path.join(book_dir, "cleaned_svgs")
    
    # 4. Download SVGs
    download_book(book_metadata, raw_svg_dir)
    
    # 5. Process SVGs (Cleanup & Normalization)
    clean_all_svgs(raw_svg_dir, cleaned_svg_dir)
    
    # 6. Convert to PDF
    pdf_path = os.path.join(book_dir, f"{book_id}.pdf")
    await create_pdf_from_svgs(cleaned_svg_dir, pdf_path, book_title)
    
    print(f"\n✨ All done! PDF saved to: {pdf_path}")

if __name__ == "__main__":
    asyncio.run(main())
