import pandas as pd
from sqlalchemy import create_engine
import os

# 1. Konfigurasi Database PostgreSQL
DB_USER = 'postgres'
DB_PASSWORD = 'root'
DB_HOST = 'localhost' 
DB_PORT = '5432'
DB_NAME = 'bronze_layer'

# Membuat engine koneksi ke database dengan opsi pool_pre_ping untuk stabilitas koneksi
engine = create_engine(
    f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}',
    pool_pre_ping=True
)

# 2. Path folder base data source
DATA_DIR = r'C:\Users\laygenda surya putra\Documents\KULIAH\Semester 4\Data Werehouse\Praktikum\CODE\PostTest_DWH\data\data source'

# 3. Dictionary pemetaan dengan menyertakan sub-folder
files_to_load = {
    os.path.join('source_crm', 'cust_info.csv'): 'raw_cust_info',
    os.path.join('source_crm', 'prd_info.csv'): 'raw_prd_info',
    os.path.join('source_crm', 'sales_details.csv'): 'raw_sales_details',
    os.path.join('source_erp', 'CUST_AZ12.csv'): 'raw_cust_az12',
    os.path.join('source_erp', 'LOC_A101.csv'): 'raw_loc_a101',
    os.path.join('source_erp', 'PX_CAT_G1V2.csv'): 'raw_px_cat_g1v2'
}

def load_to_bronze():
    print("=== Memulai proses ekstraksi ke Bronze Layer ===")
    
    # Menggunakan context manager 'with' agar koneksi dipastikan terbuka dan ter-commit dengan aman
    with engine.connect() as conn:
        for relative_path, table_name in files_to_load.items():
            file_path = os.path.join(DATA_DIR, relative_path)
            file_name = os.path.basename(relative_path)
            
            if os.path.exists(file_path):
                print(f"Membaca {file_name}...")
                
                # Menambahkan engine='python' untuk mengantisipasi spasi pada path direktori Windows
                df = pd.read_csv(file_path, engine='python')
                
                # Cek apakah dataframe kosong sebelum di-load
                if df.empty:
                    print(f"[WARNING] File {file_name} terbaca kosong di Python!")
                    continue
                
                # Memuat DataFrame ke PostgreSQL dengan parameter yang lebih aman
                df.to_sql(
                    name=table_name, 
                    con=conn, 
                    schema='public', 
                    if_exists='replace', 
                    index=False,
                    chunksize=1000  # Mengirim data per 1000 baris untuk memastikan penulisan
                )
                
                print(f"[SUCCESS] {file_name} -> '{table_name}'. Total data teresktrak: {len(df)} baris.")
            else:
                print(f"[ERROR] File tidak ditemukan di rute: {file_path}")
                
    print("=== Proses Bronze Layer Selesai! ===")

if __name__ == '__main__':
    load_to_bronze()