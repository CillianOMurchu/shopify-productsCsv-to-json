import pandas as pd
import json
import argparse
import logging
from typing import List, Dict, Optional
from bs4 import BeautifulSoup

# Constants
STOCK_COLUMNS = ['Variant Inventory Qty', 'Inventory Quantity', 'Stock']
DEFAULT_STOCK = 5
NEEDED_COLUMNS = [
    'Handle', 'Title', 'Body (HTML)', 'Variant Price', 'Published',
    'Image Src', 'Image Alt Text', 'Image Position'
] + STOCK_COLUMNS


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='[%(levelname)s] %(message)s'
    )


def load_dataframe(input_file: str) -> pd.DataFrame:
    sample_cols = pd.read_csv(input_file, nrows=0).columns.tolist()
    usecols = [col for col in NEEDED_COLUMNS if col in sample_cols]
    logging.info(f"Loading columns: {usecols}")
    df = pd.read_csv(input_file, dtype=str, usecols=usecols)
    logging.info(f"Loaded {len(df)} rows from {input_file}")
    return df


def to_bool(val: Optional[str]) -> bool:
    if val is None:
        return False
    return str(val).strip().lower() in {"true", "1", "yes"}


def clean_html(html_text: Optional[str]) -> str:
    if pd.isna(html_text) or not html_text:
        return ""
    text = BeautifulSoup(str(html_text), "html.parser").get_text(
        separator=" ").strip()
    # Replace literal escaped newlines with spaces
    text = text.replace('\\n', ' ').replace('\n', ' ').replace('\r', ' ')
    # Optionally condense multiple spaces into one
    text = ' '.join(text.split())
    return text


def normalize_stock(df: pd.DataFrame, default_stock: int) -> pd.DataFrame:
    stock_col_match = next(
        (col for col in STOCK_COLUMNS if col in df.columns), None)
    if stock_col_match:
        df['stockQuantity'] = pd.to_numeric(
            df[stock_col_match], errors='coerce').fillna(default_stock)
        logging.info(f"Using stock data from column: {stock_col_match}")
    else:
        df['stockQuantity'] = default_stock
        logging.warning(
            "No recognized stock column found. Using default stock.")
    df['stockQuantity'] = df['stockQuantity'].astype(int)
    return df


def normalize_images(df: pd.DataFrame) -> pd.DataFrame:
    df['imageSrc'] = df.get('imageSrc', pd.Series(
        [''] * len(df))).fillna('').astype(str)
    df['imageAlt'] = df.get('imageAlt', pd.Series(
        [''] * len(df))).fillna('').astype(str)
    df['imagePosition'] = pd.to_numeric(df.get('imagePosition', pd.Series(
        [999] * len(df))), errors='coerce').fillna(999).astype(int)
    return df


def safe_strip(val) -> str:
    if isinstance(val, str):
        return val.strip()
    return ''


def group_products(df: pd.DataFrame) -> List[Dict]:
    products = []

    for handle, group in df.groupby('Handle'):
        product = {}
        # Pick first row sorted by imagePosition for stable name/desc
        group_sorted = group.sort_values(by='imagePosition')
        row = group_sorted.iloc[0]

        product['name'] = row['name']
        product['description'] = row['description']
        product['price'] = row['price']
        product['isAvailable'] = bool(row['isAvailable'])

        # Sum stockQuantity across variants
        product['stockQuantity'] = int(group_sorted['stockQuantity'].sum())

        # Build images list
        images = []
        image_rows = group_sorted[group_sorted['imageSrc'] != ""].drop_duplicates(subset=[
                                                                                  'imageSrc'])

        for _, img_row in image_rows.iterrows():
            images.append({
                "src": safe_strip(img_row['imageSrc']),
                "alt": safe_strip(img_row['imageAlt']),
                "position": int(img_row['imagePosition'])
            })

        images = sorted(images, key=lambda x: x['position'])
        product['images'] = images

        products.append(product)

    logging.info(f"Processed {len(products)} products.")
    return products


def main(input_file: str, output_file: str, default_stock: int):
    setup_logging()
    try:
        df = load_dataframe(input_file)

        # Rename relevant columns
        df = df.rename(columns={
            'Title': 'name',
            'Body (HTML)': 'description',
            'Variant Price': 'price',
            'Published': 'isAvailable',
            'Image Src': 'imageSrc',
            'Image Alt Text': 'imageAlt',
            'Image Position': 'imagePosition'
        })

        # Filter out rows without handle (invalid product rows)
        df = df[df['Handle'].notna()]

        # Normalize stock quantities
        df = normalize_stock(df, default_stock)

        # Clean and convert columns
        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df = df.dropna(subset=['price'])
        df['isAvailable'] = df['isAvailable'].apply(to_bool)
        df['description'] = df['description'].apply(clean_html)

        # Normalize image data
        df = normalize_images(df)

        # Group by product handle and build product list for JSON
        products = group_products(df)

        # Write JSON output
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(products, f, indent=2, ensure_ascii=False)

        logging.info(
            f"Successfully exported {len(products)} products to {output_file}")

    except FileNotFoundError:
        logging.error(f"File not found: {input_file}")
    except pd.errors.EmptyDataError:
        logging.error(f"No data found in {input_file}")
    except Exception as e:
        logging.error(f"An unexpected error occurred: {e}")
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="Transform Shopify CSV to JSON product upload format")
    parser.add_argument(
        '--input', '-i', default='shopify-products.csv', help="Input CSV file path")
    parser.add_argument(
        '--output', '-o', default='api_bulk_upload.json', help="Output JSON file path")
    parser.add_argument('--default-stock', '-s', type=int,
                        default=DEFAULT_STOCK, help="Default stock quantity")
    args = parser.parse_args()
    main(args.input, args.output, args.default_stock)
