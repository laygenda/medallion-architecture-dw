import pandas as pd
from sqlalchemy import create_engine
import datetime

# 1. Konfigurasi Database
DB_USER = 'postgres'
DB_PASSWORD = 'root'
DB_HOST = 'localhost'
DB_PORT = '5432'

# Koneksi ke Source (Bronze) dan Target (Silver)
engine_bronze = create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/bronze_layer')
engine_silver = create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/silver_layer')

def clean_customer_info():
    print("Cleaning: raw_cust_info...")
    df = pd.read_sql_table('raw_cust_info', engine_bronze)
    df['cst_firstname'] = df['cst_firstname'].str.strip()
    df['cst_lastname'] = df['cst_lastname'].str.strip()
    df['cst_key'] = df['cst_key'].str.strip()
    df['cst_create_date'] = pd.to_datetime(df['cst_create_date'], errors='coerce').dt.date
    return df

def clean_customer_az12():
    print("Cleaning: raw_cust_az12 (ERP)...")
    df = pd.read_sql_table('raw_cust_az12', engine_bronze)
    
    # Gunakan regex '^NAS' untuk menghapus kata NAS hanya jika berada di awal teks
    # Hasil: NASAW00011000 -> AW00011000 (Sempurna dan cocok dengan CRM)
    df['CID'] = df['CID'].str.replace('^NAS', '', regex=True).str.strip()
    df['GEN'] = df['GEN'].str.strip()
    df['BDATE'] = pd.to_datetime(df['BDATE'], errors='coerce').dt.date
    return df

def clean_location_a101():
    print("Cleaning: raw_loc_a101 (ERP)...")
    df = pd.read_sql_table('raw_loc_a101', engine_bronze)
    df['CID'] = df['CID'].str.replace('-', '', regex=False).str.strip()
    df['CNTRY'] = df['CNTRY'].str.strip()
    return df

def clean_product_info():
    print("Cleaning: raw_prd_info...")
    df = pd.read_sql_table('raw_prd_info', engine_bronze)
    df['prd_key'] = df['prd_key'].str.strip()
    df['prd_nm'] = df['prd_nm'].str.strip()
    df['prd_cost'] = df['prd_cost'].fillna(0)
    df['prd_start_dt'] = pd.to_datetime(df['prd_start_dt'], errors='coerce').dt.date
    df['prd_end_dt'] = pd.to_datetime(df['prd_end_dt'], errors='coerce').dt.date
    return df

def clean_px_cat():
    print("Cleaning: raw_px_cat_g1v2...")
    df = pd.read_sql_table('raw_px_cat_g1v2', engine_bronze)
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].str.strip()
    return df

def clean_sales_details():
    print("Cleaning: raw_sales_details...")
    df = pd.read_sql_table('raw_sales_details', engine_bronze)
    df['sls_ord_num'] = df['sls_ord_num'].str.strip()
    df['sls_prd_key'] = df['sls_prd_key'].str.strip()
    
    date_cols = ['sls_order_dt', 'sls_ship_dt', 'sls_due_dt']
    for col in date_cols:
        df[col] = pd.to_datetime(df[col].astype(str), format='%Y%m%d', errors='coerce').dt.date
        
    df['sls_sales'] = pd.to_numeric(df['sls_sales'], errors='coerce').fillna(0)
    df['sls_quantity'] = pd.to_numeric(df['sls_quantity'], errors='coerce').fillna(0).astype(int)
    df['sls_price'] = pd.to_numeric(df['sls_price'], errors='coerce').fillna(0)
    
    return df

def process_silver_layer():
    print("=== Memulai Pemrosesan Data di Silver Layer ===")
    df_cust = clean_customer_info()
    df_az12 = clean_customer_az12()
    df_loc = clean_location_a101()
    df_prd = clean_product_info()
    df_cat = clean_px_cat()  
    df_sales = clean_sales_details()
    
    print("\nMenulis data bersih ke database 'silver_layer'...")
    with engine_silver.begin() as conn:
        df_cust.to_sql('clean_cust_info', conn, if_exists='replace', index=False)
        df_az12.to_sql('clean_cust_az12', conn, if_exists='replace', index=False)
        df_loc.to_sql('clean_loc_a101', conn, if_exists='replace', index=False)
        df_prd.to_sql('clean_prd_info', conn, if_exists='replace', index=False)
        df_cat.to_sql('clean_px_cat_g1v2', conn, if_exists='replace', index=False)
        df_sales.to_sql('clean_sales_details', conn, if_exists='replace', index=False)
        
    print("=== Proses Silver Layer Selesai Berhasil! ===")

if __name__ == '__main__':
    process_silver_layer()