import os
import sys
import zipfile
import requests
import io
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "real")
os.makedirs(DATA_DIR, exist_ok=True)

CSV_OUTPUT_PATH = os.path.join(DATA_DIR, "online_retail_II.csv")

URLS = [
    "https://archive.ics.uci.edu/static/public/352/online+retail.zip",
    "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip",
    "https://raw.githubusercontent.com/datagy/data/main/online_retail_II.csv",
    "https://raw.githubusercontent.com/datasets/online-retail-dataset/master/data/online_retail.csv"
]

COLUMN_ALIASES = {
    "Customer ID": "CustomerID",
    "Price": "UnitPrice",
    "Invoice": "InvoiceNo",
}

def _normalize_schema(df):
    """Normalizes DataFrame columns using predefined aliases.

    Args:
        df (pd.DataFrame): The input dataframe to normalize.

    Returns:
        pd.DataFrame: The dataframe with renamed columns matching standard schema.
    """
    return df.rename(columns=COLUMN_ALIASES)

def download_and_extract():
    """Downloads and extracts the real online retail dataset from fallback URLs.

    Checks if the dataset already exists. If not, iterates through a list of public
    URLs to download, extract, normalize, and save the dataset as a CSV file.

    Returns:
        str: The absolute file path to the prepared CSV dataset.

    Raises:
        SystemExit: If all download sources fail and the dataset does not exist locally.
    """
    if os.path.exists(CSV_OUTPUT_PATH) and os.path.getsize(CSV_OUTPUT_PATH) > 1000000:
        csv_size = os.path.getsize(CSV_OUTPUT_PATH)
        print(f"Dataset already exists at: {CSV_OUTPUT_PATH} ({csv_size:,} bytes)")
        return CSV_OUTPUT_PATH

    print("Attempting to download real retail dataset...")
    success = False

    for url in URLS:
        try:
            print(f"Trying: {url} ...")
            resp = requests.get(url, stream=True, timeout=60)
            if resp.status_code == 200:
                content = resp.content
                print(f"Downloaded {len(content):,} bytes from {url}")

                if url.endswith(".zip"):
                    with zipfile.ZipFile(io.BytesIO(content)) as z:
                        namelist = z.namelist()
                        print(f"Zip contents: {namelist}")
                        for fname in namelist:
                            if fname.endswith(".xlsx"):
                                excel_path = os.path.join(DATA_DIR, fname)
                                z.extract(fname, DATA_DIR)
                                print(f"Extracted Excel file: {excel_path}. Converting to CSV...")
                                xl = pd.ExcelFile(excel_path)
                                target_sheets = [s for s in xl.sheet_names if "2010-2011" in s] or xl.sheet_names
                                sheet_dfs = [_normalize_schema(pd.read_excel(xl, sheet_name=sheet)) for sheet in target_sheets]
                                combined = pd.concat(sheet_dfs, ignore_index=True)
                                combined.to_csv(CSV_OUTPUT_PATH, index=False)
                                print(f"Saved normalized CSV: {CSV_OUTPUT_PATH} with {len(combined):,} rows")
                                success = True
                                break
                            elif fname.endswith(".csv"):
                                z.extract(fname, DATA_DIR)
                                extracted_csv = os.path.join(DATA_DIR, fname)
                                df_csv = _normalize_schema(pd.read_csv(extracted_csv))
                                df_csv.to_csv(CSV_OUTPUT_PATH, index=False)
                                if extracted_csv != CSV_OUTPUT_PATH and os.path.exists(extracted_csv):
                                    os.remove(extracted_csv)
                                success = True
                                break
                elif url.endswith(".csv"):
                    df_csv = _normalize_schema(pd.read_csv(io.BytesIO(content)))
                    df_csv.to_csv(CSV_OUTPUT_PATH, index=False)
                    success = True
                    break
                
                if success:
                    break
        except Exception as e:
            print(f"Failed from {url}: {e}")

    if not success or not os.path.exists(CSV_OUTPUT_PATH):
        print("ERROR: Automatic download of public dataset failed.")
        print("Please manually download UCI Online Retail II from:")
        print("  https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip")
        print(f"And place the extracted file or converted CSV at: {CSV_OUTPUT_PATH}")
        sys.exit(1)

    print(f"Verification: Successfully prepared real dataset at {CSV_OUTPUT_PATH}")
    df_check = pd.read_csv(CSV_OUTPUT_PATH, nrows=5)
    print("Columns:", df_check.columns.tolist())
    print("Head:\n", df_check.head(2))
    return CSV_OUTPUT_PATH

if __name__ == "__main__":
    download_and_extract()
