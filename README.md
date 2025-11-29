
# Shopify CSV to JSON Converter

This repository provides a script to convert an exported CSV file from Shopify into a readable, usable JSON format for uploading to a database such as Supabase or any other backend.

## Features
- Converts Shopify-exported CSV files to JSON.
- Output JSON is suitable for direct database import or API upload.

## Files
- `shopify-products.csv`: Example exported CSV from Shopify.
- `transform_csv.py`: Python script to convert the CSV to JSON.

## Usage
1. Export your product data from Shopify as a CSV file.
2. Place the CSV file in this directory (or update the script to point to your file).
3. Run `transform_csv.py` to generate a JSON file from the CSV.
4. Use the resulting JSON to upload to your database (e.g., Supabase).

## Requirements
- Python 3.x
- pandas (install with `pip install pandas`)

## Purpose
This project streamlines the process of converting Shopify product exports into a format suitable for modern databases and backend services.
