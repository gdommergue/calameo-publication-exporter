import os
import glob
import asyncio
from playwright.async_api import async_playwright

import xml.etree.ElementTree as ET

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
@page {{
  size: {page_width} {page_height};
  margin: 0;
}}
body {{
  margin: 0;
  padding: 0;
  background: white;
  display: flex;
  flex-direction: column;
  align-items: center;
}}
.page {{
  width: {page_width};
  height: {page_height};
  page-break-after: always;
  border: none;
  overflow: hidden;
}}
iframe {{
  width: 100%;
  height: 100%;
  border: none;
}}
</style>
</head>
<body>
{iframes}
</body>
</html>
"""

def get_svg_dimensions(svg_path: str):
    """
    Extracts width and height from an SVG file.
    Returns a tuple (width, height) as strings with units (e.g., "210mm", "297mm")
    or pixel values if units are missing.
    Defaults to A4 ("210mm", "297mm") if extraction fails.
    """
    try:
        tree = ET.parse(svg_path)
        root = tree.getroot()
        
        # Try width/height attributes first
        width = root.get("width")
        height = root.get("height")
        
        if width and height:
            return width, height
            
        # Fallback to viewBox
        viewBox = root.get("viewBox")
        if viewBox:
            _, _, w, h = viewBox.split()
            return f"{w}px", f"{h}px"
            
    except Exception as e:
        print(f"Warning: Could not extract dimensions from {svg_path}: {e}")
        
    return "210mm", "297mm"

def build_html_with_iframes(svg_dir: str, output_html: str, title: str = "Document"):
    """Build a master HTML that embeds each SVG file as an iframe."""
    svg_files = sorted(glob.glob(os.path.join(svg_dir, "*.svg")))
    if not svg_files:
        print(f"No .svg files found in {svg_dir}")
        return False

    print(f"Found {len(svg_files)} SVG files for PDF generation.")

    # Determine page size from the first SVG
    first_svg = svg_files[0]
    page_width, page_height = get_svg_dimensions(first_svg)
    print(f"Using page size: {page_width} x {page_height}")

    iframe_tags = []
    for svg_file in svg_files:
        abs_path = os.path.abspath(svg_file)
        file_url = f"file://{abs_path}"
        iframe_tags.append(f'<iframe class="page" src="{file_url}"></iframe>')

    html_content = HTML_TEMPLATE.format(
        title=title, 
        iframes="\n".join(iframe_tags),
        page_width=page_width,
        page_height=page_height
    )

    with open(output_html, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"✅ Generated master HTML: {output_html}")
    return True

async def render_pdf(html_path: str, output_pdf: str):
    """Render the HTML file to a PDF using Playwright."""
    print(f"Rendering PDF to {output_pdf}...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        file_url = f"file://{os.path.abspath(html_path)}"
        await page.goto(file_url)
        # Wait a bit for iframes to load. 
        # Ideally we'd wait for network idle or specific events, but a fixed sleep is safer for local files.
        await page.wait_for_timeout(5000) 

        await page.pdf(
            path=output_pdf,
            print_background=True,
            prefer_css_page_size=True,
        )

        await browser.close()

    print(f"✅ PDF created: {output_pdf}")

async def create_pdf_from_svgs(svg_dir: str, output_pdf_path: str, title: str):
    """
    Orchestrates the creation of the PDF from SVGs in a directory.
    """
    # Create a temporary HTML file in the same directory as the PDF
    output_dir = os.path.dirname(output_pdf_path)
    temp_html = os.path.join(output_dir, "temp_master.html")
    
    if build_html_with_iframes(svg_dir, temp_html, title):
        await render_pdf(temp_html, output_pdf_path)
        # Optional: remove temp html
        # os.remove(temp_html)
