import pandas as pd
from sqlalchemy import create_engine
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Konfigurasi Database Target (Gold Layer)
DB_USER = 'postgres'
DB_PASSWORD = 'root'
DB_HOST = 'localhost'
DB_PORT = '5432'

engine_gold = create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/gold_layer')

def visualize_data():
    print("=== Memulai Proses Visualisasi Data ===")
    
    # 1. Visualisasi Demografi Penjualan (Bar Chart)
    print("Mengambil data vw_sales_demographics...")
    df_demo = pd.read_sql_query("SELECT * FROM vw_sales_demographics LIMIT 10", engine_gold)
    
    plt.figure(figsize=(10, 6))
    # Membuat Bar Chart Pendapatan per Negara berdasarkan Gender
    sns.barplot(data=df_demo, x='country', y='total_revenue', hue='gender', palette='viridis')
    plt.title('Total Pendapatan (Revenue) Berdasarkan Negara dan Gender', fontsize=14, fontweight='bold')
    plt.xlabel('Negara', fontsize=12)
    plt.ylabel('Total Pendapatan ($)', fontsize=12)
    plt.tight_layout()
    plt.savefig('sales_demographics_chart.png') # Menyimpan grafik sebagai gambar
    print("=> Grafik demografi berhasil disimpan sebagai 'sales_demographics_chart.png'")
    
    # 2. Visualisasi Tren Produk (Line Chart)
    print("Mengambil data vw_product_trend...")
    df_trend = pd.read_sql_query("""
        SELECT product_category, year, month, total_revenue 
        FROM vw_product_trend 
        WHERE year = 2013 -- Fokus pada satu tahun untuk tren yang jelas
        ORDER BY month
    """, engine_gold)
    
    plt.figure(figsize=(12, 6))
    # Membuat Line Chart Tren Pendapatan per Bulan berdasarkan Kategori
    sns.lineplot(data=df_trend, x='month', y='total_revenue', hue='product_category', marker='o', linewidth=2)
    plt.title('Tren Pendapatan Bulanan per Kategori Produk (Tahun 2013)', fontsize=14, fontweight='bold')
    plt.xlabel('Bulan', fontsize=12)
    plt.ylabel('Total Pendapatan ($)', fontsize=12)
    plt.xticks(range(1, 13)) # Menampilkan bulan 1-12
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.tight_layout()
    plt.savefig('product_trend_chart.png') # Menyimpan grafik sebagai gambar
    print("=> Grafik tren berhasil disimpan sebagai 'product_trend_chart.png'")
    
    print("=== Proses Visualisasi Selesai! ===")

if __name__ == '__main__':
    visualize_data()