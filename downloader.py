import os
import requests
from tqdm import tqdm

def download_book(metadata: dict, output_dir: str):
    """
    Downloads all SVG pages for the book based on metadata.
    """
    page1_url = metadata["page1_url"]
    num_pages = metadata["num_pages"]
    
    print(f"Downloading {num_pages} pages to '{output_dir}'...")
    
    os.makedirs(output_dir, exist_ok=True)
    
    # We'll use a session for connection pooling
    session = requests.Session()
    
    downloaded_files = []
    
    for i in tqdm(range(1, num_pages + 1), unit="page"):
        page_url = page1_url.replace("p1.svgz", f"p{i}.svgz")
        filename = os.path.join(output_dir, f"p{i:05d}.svg")
        
        # Skip if already exists (simple resume logic)
        if os.path.exists(filename):
            downloaded_files.append(filename)
            continue

        try:
            r = session.get(page_url, timeout=10)
            if r.status_code == 200:
                with open(filename, "wb") as f:
                    f.write(r.content)
                downloaded_files.append(filename)
            else:
                print(f"⚠️ Failed to download page {i} (status {r.status_code})")
        except Exception as e:
            print(f"⚠️ Error downloading page {i}: {e}")

    return downloaded_files
