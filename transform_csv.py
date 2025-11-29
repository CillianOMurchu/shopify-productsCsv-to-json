# transform_csv.py
import pandas as pd
import json
import numpy as np

# 1. Define the input and output file names
INPUT_FILE = 'shopify-products.csv' 
OUTPUT_FILE = 'api_bulk_upload.json'
DEFAULT_STOCK = 5 # Set default stock quantity

# --- The Simplified Transformation Logic ---
try:
    # 2. Load the CSV file. Load all as strings initially for flexibility.
    df = pd.read_csv(INPUT_FILE, dtype=str)
    print(f"Loaded {len(df)} rows from {INPUT_FILE}")

    # 3. Rename and Prepare Columns
    
    df = df.rename(columns={
        'Title': 'name',
        'Body (HTML)': 'description',
        'Variant Price': 'price',
        'Published': 'isAvailable'
    })
    
    # Filter out rows that often represent redundant parent products (no handle is typical)
    # This assumes 'Handle' is present in your CSV.
    df = df[df['Handle'].notna()] 
    
    # --- Handle Stock Quantity (The key change) ---
    STOCK_COLUMNS = ['Variant Inventory Qty', 'Inventory Quantity', 'Stock']
    stock_col_match = next((col for col in STOCK_COLUMNS if col in df.columns), None)

    if stock_col_match:
        # If we find a stock column, use its data and fill any missing values with the default
        df['stockQuantity'] = pd.to_numeric(df[stock_col_match], errors='coerce').fillna(DEFAULT_STOCK)
        print(f"Using stock data from column: {stock_col_match}")
    else:
        # If no recognized stock column is found, set the default value
        df['stockQuantity'] = DEFAULT_STOCK
        print(f"WARNING: No recognized stock column found. Setting stockQuantity to default: {DEFAULT_STOCK}")
    
    # 4. Clean Data Types
    
    # Convert 'price' to a float
    df['price'] = pd.to_numeric(df['price'], errors='coerce')

    # Convert 'isAvailable' to boolean
    df['isAvailable'] = df['isAvailable'].astype(str).str.upper() == 'TRUE'

    # Ensure stock is an integer
    df['stockQuantity'] = df['stockQuantity'].astype(int)

    # Simple description cleanup
    df['description'] = df['description'].astype(str).str.replace('<br>', ' ', regex=False).str.strip()
    
    # 5. Final Column Selection and Validation
    REQUIRED_COLUMNS = ['name', 'description', 'price', 'stockQuantity', 'isAvailable']
    df = df[REQUIRED_COLUMNS]
    
    # Drop rows with critical missing data
    df = df.dropna(subset=['name', 'price'])

    # 6. Convert to JSON Array
    json_data = df.to_dict('records')

    # 7. Save the JSON data
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(json_data, f, indent=2)

    print(f"Successfully transformed {len(json_data)} products to {OUTPUT_FILE}")
    print("The file is ready for bulk upload.")

except FileNotFoundError:
    print(f"ERROR: File not found. Please ensure '{INPUT_FILE}' is in the current directory.")
except Exception as e:
    print(f"An error occurred during processing: {e}")