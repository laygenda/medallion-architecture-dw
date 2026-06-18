import pandas as pd
from sqlalchemy import create_engine, text

# 1. Konfigurasi Database
DB_USER = 'postgres'
DB_PASSWORD = 'root'
DB_HOST = 'localhost'
DB_PORT = '5432'

# Koneksi ke Silver (Source) dan Gold (Target)
engine_silver = create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/silver_layer')
engine_gold = create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/gold_layer')

def build_dim_customer():
    print("Membangun: dim_customer...")
    df_info = pd.read_sql_table('clean_cust_info', engine_silver)
    df_az12 = pd.read_sql_table('clean_cust_az12', engine_silver)
    df_loc = pd.read_sql_table('clean_loc_a101', engine_silver)
    
    # Ekstraksi Kunci Bisnis Numerik agar Join kebal terhadap error string
    df_info['match_id'] = df_info['cst_id'].astype(str).str.extract(r'(\d+)')[0].astype(float)
    df_az12['match_id'] = df_az12['CID'].astype(str).str.extract(r'(\d+)')[0].astype(float)
    df_loc['match_id'] = df_loc['CID'].astype(str).str.extract(r'(\d+)')[0].astype(float)
    
    # Melakukan Left Join
    df_cust = pd.merge(df_info, df_az12[['match_id', 'BDATE', 'GEN']], on='match_id', how='left')
    df_cust = pd.merge(df_cust, df_loc[['match_id', 'CNTRY']], on='match_id', how='left')
    
    # Penanganan Null
    df_cust['GEN'] = df_cust['GEN'].fillna('Unknown')
    df_cust['CNTRY'] = df_cust['CNTRY'].fillna('Unknown')
    
    df_cust.drop(columns=['match_id'], inplace=True, errors='ignore')
    df_cust.insert(0, 'customer_sk', range(1, 1 + len(df_cust)))
    return df_cust

def build_dim_product():
    print("Membangun: dim_product...")
    df_prd = pd.read_sql_table('clean_prd_info', engine_silver)
    df_cat = pd.read_sql_table('clean_px_cat_g1v2', engine_silver)
    
    df_prd['cat_link_id'] = df_prd['prd_key'].astype(str).str[:5].str.replace('-', '_').str.upper()
    df_cat['ID'] = df_cat['ID'].astype(str).str.strip().str.upper()
    
    df_prd_final = pd.merge(df_prd, df_cat, left_on='cat_link_id', right_on='ID', how='left')
    
    # Penanganan Null Kategori
    df_prd_final['CAT'] = df_prd_final['CAT'].fillna('Unknown')
    df_prd_final['SUBCAT'] = df_prd_final['SUBCAT'].fillna('Unknown')
    
    df_prd_final.drop(columns=['cat_link_id', 'ID'], inplace=True, errors='ignore')
    df_prd_final.insert(0, 'product_sk', range(1, 1 + len(df_prd_final)))
    
    # ====================================================================
    # PERBAIKAN KRUSIAL: EKSTRAKSI PRODUCT KEY (Mencegah product_sk -1)
    # Tujuan: Mengubah 'BI-RB-BK-R93R-62' menjadi 'BK-R93R-62'
    # ====================================================================
    df_prd_final['match_prd_id'] = df_prd_final['prd_key'].astype(str).apply(
        lambda x: '-'.join(x.split('-')[2:]) if len(x.split('-')) >= 3 else x
    ).str.upper().str.strip()
    
    return df_prd_final

def build_dim_date():
    print("Membangun: dim_date (Date Dimension)...")
    date_range = pd.date_range(start='2000-01-01', end='2030-12-31')
    df_date = pd.DataFrame(date_range, columns=['full_date'])
    
    df_date['date_key'] = df_date['full_date'].dt.strftime('%Y%m%d').astype(int)
    df_date['year'] = df_date['full_date'].dt.year
    df_date['month'] = df_date['full_date'].dt.month
    df_date['day'] = df_date['full_date'].dt.day
    df_date['quarter'] = df_date['full_date'].dt.quarter
    df_date['day_name'] = df_date['full_date'].dt.day_name()
    
    cols = ['date_key', 'full_date', 'year', 'quarter', 'month', 'day', 'day_name']
    return df_date[cols]

def build_fact_sales(dim_cust, dim_prd):
    print("Membangun: fact_sales...")
    df_sales = pd.read_sql_table('clean_sales_details', engine_silver)
    
    df_sales['sls_cust_id'] = df_sales['sls_cust_id'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    dim_cust['cst_id'] = dim_cust['cst_id'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    
    df_sales['sls_prd_key'] = df_sales['sls_prd_key'].astype(str).str.strip().str.upper()
    
    # 1. Look up Customer SK
    df_fact = pd.merge(df_sales, dim_cust[['cst_id', 'customer_sk']], left_on='sls_cust_id', right_on='cst_id', how='left')
    df_fact['customer_sk'] = df_fact['customer_sk'].fillna(-1).astype(int)
    
    # ====================================================================
    # 2. Look up Product SK (MENGGUNAKAN 'match_prd_id' YANG SUDAH DIEKSTRAK)
    # ====================================================================
    df_fact = pd.merge(df_fact, dim_prd[['match_prd_id', 'product_sk']], left_on='sls_prd_key', right_on='match_prd_id', how='left')
    df_fact['product_sk'] = df_fact['product_sk'].fillna(-1).astype(int)
    
    # Date Lookups
    df_fact['order_date_key'] = pd.to_datetime(df_fact['sls_order_dt'], errors='coerce').dt.strftime('%Y%m%d').fillna(0).astype(int)
    df_fact['ship_date_key'] = pd.to_datetime(df_fact['sls_ship_dt'], errors='coerce').dt.strftime('%Y%m%d').fillna(0).astype(int)
    df_fact['due_date_key'] = pd.to_datetime(df_fact['sls_due_dt'], errors='coerce').dt.strftime('%Y%m%d').fillna(0).astype(int)
    
    fact_columns = [
        'sls_ord_num', 'customer_sk', 'product_sk', 
        'order_date_key', 'ship_date_key', 'due_date_key',
        'sls_sales', 'sls_quantity', 'sls_price'
    ]
    return df_fact[fact_columns]

def process_gold_layer():
    print("=== Memulai Pemrosesan Data di Gold Layer (Star Schema) ===")
    dim_customer = build_dim_customer()
    dim_product = build_dim_product()
    dim_date = build_dim_date()
    fact_sales = build_fact_sales(dim_customer, dim_product)
    
    print("\nMenulis tabel Dimensi dan Fakta ke database 'gold_layer'...")
    with engine_gold.begin() as conn:
        # ====================================================================
        # PERBAIKAN: CASCADE DROP
        # Menghapus tabel lama beserta View (Data Mart) yang bergantung padanya
        # agar Pandas to_sql bisa menulis ulang dengan aman.
        # ====================================================================
        conn.execute(text("DROP TABLE IF EXISTS dim_customer CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS dim_product CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS dim_date CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS fact_sales CASCADE"))
        
        dim_customer.to_sql('dim_customer', conn, if_exists='replace', index=False)
        
        # Buang kolom bantu agar tabel dimensi rapi
        dim_product_to_sql = dim_product.drop(columns=['match_prd_id'], errors='ignore')
        dim_product_to_sql.to_sql('dim_product', conn, if_exists='replace', index=False)
        
        dim_date.to_sql('dim_date', conn, if_exists='replace', index=False)
        fact_sales.to_sql('fact_sales', conn, if_exists='replace', index=False, chunksize=1000)
        
    print("=== Proses Gold Layer Selesai Berhasil! ===")

if __name__ == '__main__':
    process_gold_layer()