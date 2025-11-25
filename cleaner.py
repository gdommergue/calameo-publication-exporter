import os
import xml.etree.ElementTree as ET
from tqdm import tqdm

def clean_svg_file(svg_file_path: str, output_folder_path: str) -> None:
    """
    Removes <text> nodes containing specific target strings
    from an SVG file and saves the updated SVG to the output folder.
    """
    
    # --- 1. Read the SVG file ---
    try:
        with open(svg_file_path, 'rb') as f:
            svg_data = f.read()
    except Exception as e:
        print(f"Error: Failed to read file {svg_file_path} — {e}")
        return

    # --- 2. Process the SVG data ---
    root = None
    cleaned_svg_data = svg_data # Default to original data
    file_name = os.path.basename(svg_file_path)
    
    # Load target strings from configuration
    config_path = "cleanup_config.json"
    TARGET_STRINGS = []
    if os.path.exists(config_path):
        try:
            import json
            with open(config_path, "r", encoding="utf-8") as f:
                TARGET_STRINGS = json.load(f)
        except Exception as e:
            print(f"Warning: Failed to load {config_path} — {e}")
    
    if not TARGET_STRINGS:
        # Fallback or empty if file doesn't exist
        TARGET_STRINGS = []
    
    try:
        root = ET.fromstring(svg_data)
        ns = {'svg': 'http://www.w3.org/2000/svg'}
        
        # Get all text elements
        texts = root.findall(".//svg:text", ns) or root.findall(".//text")
        parent_map = {c: p for p in root.iter() for c in p}
        
        removed_count = 0
        for text_node in list(texts):
            text_content = ''.join(text_node.itertext()).strip().upper()
            
            if any(target in text_content for target in TARGET_STRINGS):
                parent = parent_map.get(text_node)
                if parent is not None:
                    parent.remove(text_node)
                    removed_count += 1
        
        if removed_count > 0:
            cleaned_svg_data = ET.tostring(root, encoding="utf-8")

    except Exception as e:
        print(f"Warning: Failed to process SVG file {file_name} — {e}")

    # --- 3. Write the cleaned SVG ---
    os.makedirs(output_folder_path, exist_ok=True)
    output_file_path = os.path.join(output_folder_path, file_name)

    try:
        with open(output_file_path, 'wb') as f:
            f.write(cleaned_svg_data)
    except Exception as e:
        print(f"Error: Failed to write output file to {output_file_path} — {e}")

def clean_all_svgs(input_dir: str, output_dir: str):
    """
    Cleans all SVG files in the input directory and saves them to the output directory.
    """
    svg_files = [
        os.path.join(input_dir, f) for f in os.listdir(input_dir)
        if f.lower().endswith(".svg") and os.path.isfile(os.path.join(input_dir, f))
    ]

    if not svg_files:
        print(f"❌ No SVG files found in {input_dir}")
        return

    print(f"Processing {len(svg_files)} SVGs from '{input_dir}' to '{output_dir}'...")
    
    for svg_file in tqdm(svg_files, unit="svg"):
        clean_svg_file(svg_file, output_dir)
