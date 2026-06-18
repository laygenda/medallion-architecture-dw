import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import plotly.express as px

# 1. Konfigurasi Halaman Web Streamlit
st.set_page_config(page_title="Executive Sales Dashboard", page_icon="📊", layout="wide")

# Konfigurasi Database Target (Gold Layer)
DB_USER = 'postgres'
DB_PASSWORD = 'root'
DB_HOST = 'localhost'
DB_PORT = '5432'

# 2. Inisialisasi Koneksi (Dengan Caching untuk Performa Tinggi)
@st.cache_resource
def init_connection():
    return create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/gold_layer')

engine = init_connection()

# 3. Fungsi Ambil Data (Dengan Caching agar tidak loading ulang)
@st.cache_data
def load_data(query):
    return pd.read_sql_query(query, engine)

def main():
    # Judul Dashboard
    st.title("📊 Data Warehouse: Executive Sales & Product Dashboard")
    st.markdown("Dashboard interaktif ini mengambil data agregasi secara *real-time* dari **Gold Layer (Data Mart)**.")
    st.divider()

    try:
        # Menarik data dari SQL Views
        df_demo = load_data("SELECT * FROM vw_sales_demographics")
        df_trend = load_data("SELECT * FROM vw_product_trend")
        
        # ==========================================
        # BAGIAN 1: KPI (Key Performance Indicators)
        # ==========================================
        st.subheader("💡 Key Performance Indicators (KPI)")
        col1, col2, col3 = st.columns(3)
        
        total_revenue = df_demo['total_revenue'].sum()
        total_items = df_demo['total_items_sold'].sum()
        total_trx = df_demo['total_transactions'].sum()
        
        col1.metric("Total Pendapatan (Revenue)", f"${total_revenue:,.2f}")
        col2.metric("Total Item Terjual", f"{total_items:,.0f}")
        col3.metric("Total Transaksi", f"{total_trx:,.0f}")
        
        st.divider()
        
        # ==========================================
        # BAGIAN 2: Visualisasi Demografi
        # ==========================================
        st.subheader("🌍 Analisis Demografi Penjualan")
        
        # Membuat Bar Chart Interaktif dengan Plotly
        fig_demo = px.bar(
            df_demo, 
            x='country', 
            y='total_revenue', 
            color='gender', 
            barmode='group',
            title='Total Pendapatan Berdasarkan Negara dan Gender',
            labels={'country': 'Negara', 'total_revenue': 'Total Pendapatan ($)', 'gender': 'Jenis Kelamin'},
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        st.plotly_chart(fig_demo, use_container_width=True)
        
        st.divider()
        
        # ==========================================
        # BAGIAN 3: Visualisasi Tren Produk Interaktif
        # ==========================================
        st.subheader("📈 Tren Performa Produk")
        
        # Fitur Interaktif: Filter Tahun
        available_years = sorted(df_trend['year'].unique(), reverse=True)
        selected_year = st.selectbox("Pilih Tahun Analisis:", available_years)
        
        # Filter dataframe berdasarkan pilihan pengguna
        df_trend_filtered = df_trend[df_trend['year'] == selected_year]
        
        # Membuat Line Chart Interaktif
        fig_trend = px.line(
            df_trend_filtered, 
            x='month', 
            y='total_revenue', 
            color='product_category', 
            markers=True,
            title=f'Tren Pendapatan Bulanan per Kategori Produk (Tahun {selected_year})',
            labels={'month': 'Bulan', 'total_revenue': 'Total Pendapatan ($)', 'product_category': 'Kategori Produk'}
        )
        
        # Merapikan sumbu X agar menampilkan angka bulan 1-12
        fig_trend.update_xaxes(tickmode='linear', tick0=1, dtick=1)
        st.plotly_chart(fig_trend, use_container_width=True)

    except Exception as e:
        st.error(f"Gagal memuat data dari database: {e}")

if __name__ == '__main__':
    main()