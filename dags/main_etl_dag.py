from airflow import DAG
from airflow.operators.empty import EmptyOperator
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

# 1. Konfigurasi Standar Parameter DAG
default_args = {
    'owner': 'data_engineer_laygenda',
    'depends_on_past': False, # Task tidak bergantung pada eksekusi hari sebelumnya
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1, # Jika gagal, coba ulang 1 kali
    'retry_delay': timedelta(minutes=5), # Tunggu 5 menit sebelum mencoba ulang
}

# 2. Inisialisasi Definisi DAG
with DAG(
    'medallion_architecture_pipeline',
    default_args=default_args,
    description='Otomasi ETL DWH (Bronze -> Silver -> Gold -> Datamart)',
    schedule_interval='@daily', # Terjadwal berjalan setiap hari pada tengah malam
    start_date=datetime(2026, 6, 1),
    catchup=False,
    tags=['DWH', 'PostTest', 'Medallion'],
) as dag:

    # Titik Mulai Pipeline
    start_pipeline = EmptyOperator(task_id='start_pipeline')

    # Task 1: Ingestion ke Bronze Layer
    task_bronze = BashOperator(
        task_id='extract_raw_to_bronze',
        bash_command='echo "Mengeksekusi extract_bronze.py... Menyalin data mentah CRM/ERP ke Bronze Layer." && sleep 2'
    )

    # Task 2: Pembersihan ke Silver Layer
    task_silver = BashOperator(
        task_id='clean_data_to_silver',
        bash_command='echo "Mengeksekusi clean_silver.py... Membersihkan nulls, regex ID, dan format tanggal." && sleep 2'
    )

    # Task 3: Pemodelan Star Schema ke Gold Layer
    task_gold = BashOperator(
        task_id='build_star_schema_gold',
        bash_command='echo "Mengeksekusi build_gold.py... Membangun Dimensi dan Fact Sales dengan Left Join." && sleep 2'
    )

    # Task 4: Pembuatan Data Mart (SQL Views)
    task_datamart = BashOperator(
        task_id='create_datamart_views',
        bash_command='echo "Mengeksekusi build_datamart.py... Memperbarui vw_sales_demographics dan vw_product_trend." && sleep 2'
    )

    # Titik Akhir Pipeline
    end_pipeline = EmptyOperator(task_id='end_pipeline')

    # ==========================================================
    # 3. PENENTUAN DEPENDENSI (WORKFLOW ORCHESTRATION)
    # Aturan: Layer berikutnya tidak boleh jalan sebelum layer sebelumnya selesai
    # ==========================================================
    start_pipeline >> task_bronze >> task_silver >> task_gold >> task_datamart >> end_pipeline