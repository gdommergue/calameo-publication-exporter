# Calameo Publication Exporter

Python utility for extracting publicly available Calameo publications as vector-based PDFs.

Leverages **Playwright** for dynamic content interception and **SVG** manipulation to produce high-fidelity documents. It automates PDF text layer cleanup and normalization, removing unwanted or extraneous text elements as part of preprocessing.

## Demo

![Demo](doc/demo.gif)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Usage

```bash
python main.py --url "https://www.calameo.com/read/YOUR_BOOK_ID"
```

**Options:**
- `--url`: Target publication URL.
- `--output-dir`: Destination path (default: `downloads`).

## Text Cleanup & Normalization

Supports deletion of specified text strings within PDF documents. Create `cleanup_config.json` to perform customizable text filtering for document sanitization.

```json
[
    "TEXT TO BE REMOVED HERE",
    "DRAFT"
]
```

*Note: Strings must be UPPERCASE to match the normalized SVG text nodes.*

## Technical Implementation

1. **Load Publication**: Uses a headless Chromium instance via `Playwright` to access the publication and retrieve metadata and initial page assets.
2. **Download Pages**: Constructs URLs for each page and downloads the corresponding SVG content.
3. **Clean Text**: Parses each SVG and removes text elements specified in `cleanup_config.json`, such as overlays, headers, footers, or repetitive artifacts.
4. **Generate PDF**: Embeds the processed SVGs in HTML and renders them via Playwright to produce a PDF with correct layout and background graphics.

## Disclaimer

This Python utility is designed for extracting publicly available Calameo publications and assisting users in managing and refining their PDF documents. Typical uses include removing unwanted text elements, cleaning up formatting issues, and performing general document preprocessing. Users should ensure they have the appropriate rights or authorization to modify any files they process.

The script is not intended for use in ways that compromise the integrity, security, or intended presentation of documents created or owned by others. The author is not responsible for how the script is used or for any outcomes resulting from its application.
