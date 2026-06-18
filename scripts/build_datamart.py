from sqlalchemy import create_engine, text

# Konfigurasi Database Target (Gold Layer)
DB_USER = 'postgres'
DB_PASSWORD = 'root'
DB_HOST = 'localhost'
DB_PORT = '5432'

engine_gold = create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/gold_layer')

def create_data_marts():
    print("=== Membangun Data Mart (SQL Views) di Gold Layer ===")
    
    with engine_gold.begin() as conn:
        # 1. View Analisis Demografi Pelanggan & Geografi (Diperbarui dengan LEFT JOIN)
        print("Membuat View: vw_sales_demographics...")
        conn.execute(text("""
            CREATE OR REPLACE VIEW vw_sales_demographics AS
            SELECT 
                COALESCE(c."CNTRY", 'Unknown') AS country,
                COALESCE(c."GEN", 'Unknown') AS gender,
                COUNT(DISTINCT f.sls_ord_num) AS total_transactions,
                SUM(f.sls_quantity) AS total_items_sold,
                SUM(f.sls_sales) AS total_revenue
            FROM fact_sales f
            LEFT JOIN dim_customer c ON f.customer_sk = c.customer_sk
            GROUP BY COALESCE(c."CNTRY", 'Unknown'), COALESCE(c."GEN", 'Unknown')
            ORDER BY total_revenue DESC;
        """))
        
        # 2. View Analisis Tren Performa Produk per Tahun/Bulan (Diperbarui dengan LEFT JOIN)
        print("Membuat View: vw_product_trend...")
        conn.execute(text("""
            CREATE OR REPLACE VIEW vw_product_trend AS
            SELECT 
                COALESCE(p."CAT", 'Unknown') AS product_category,
                d.year,
                d.month,
                SUM(f.sls_quantity) AS total_quantity,
                SUM(f.sls_sales) AS total_revenue
            FROM fact_sales f
            LEFT JOIN dim_product p ON f.product_sk = p.product_sk
            LEFT JOIN dim_date d ON f.order_date_key = d.date_key
            WHERE d.year > 2000 -- Filter data anomali (seperti tahun 9999) jika ada
            GROUP BY COALESCE(p."CAT", 'Unknown'), d.year, d.month
            ORDER BY d.year DESC, d.month DESC, total_revenue DESC;
        """))
        
    print("=== Data Mart Selesai Dibangun! ===")

if __name__ == '__main__':
    create_data_marts()