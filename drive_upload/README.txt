OnSeller - Aplikasi Web Analitik Seller Marketplace Berbasis Graph Database
Final Project Rekayasa Sistem Berbasis Pengetahuan - Kelompok 5

ANGGOTA
  Rennard Filbert Tanjaya            5025241122   Performa Seller
  Ida Bagus Gde Dimas Sutha Maha     5025241218   Algoritma Graf (GDS)
  Nathanael Oliver Amadhika Yuswana  5025241109   Funnel Marketing
  Willy Marcelius                    5025241096   Customer & Produk

ISI FOLDER
  source_code.zip              kode aplikasi
  neo4j.dump                   dump database (cara paling cepat)
  import_onseller.cypher       skrip import dari CSV
  relasi_turunan.cypher        relasi FULFILLED_BY, COLLABORATED_WITH, dan setup GDS
  Laporan_FP_Kelompok5.pdf     laporan

KEBUTUHAN
  Neo4j 2026.x dengan plugin Graph Data Science (GDS), Python 3.11 atau lebih baru.

1. SIAPKAN NEO4J
   Buat instance di Neo4j Desktop, pasang plugin Graph Data Science.
   Lalu isi database dengan SALAH SATU cara di bawah.

   CARA A - muat dump (disarankan)
     Dump berformat "block": butuh Neo4j Desktop / Enterprise. Untuk Community, pakai CARA B.
     a. STOP instance.
     b. Di folder bin instance jalankan (database "neo4j" yang ada akan DITIMPA):
          neo4j-admin database load neo4j --from-path=<folder berisi neo4j.dump> --overwrite-destination=true
     c. Start instance.

   CARA B - import dari CSV
     a. Unduh dari Kaggle "Marketing Funnel by Olist" (olistbr/marketing-funnel-olist) dan
        "Brazilian E-Commerce Public Dataset by Olist" (olistbr/brazilian-ecommerce).
     b. Salin CSV berikut ke folder import/ milik instance:
          olist_marketing_qualified_leads_dataset.csv, olist_closed_deals_dataset.csv,
          olist_sellers_dataset.csv, olist_products_dataset.csv,
          product_category_name_translation.csv, olist_customers_dataset.csv,
          olist_orders_dataset.csv, olist_order_items_dataset.csv,
          olist_order_payments_dataset.csv, olist_order_reviews_dataset.csv
     c. WAJIB: file review memuat karakter backslash yang membuat LOAD CSV gagal.
        Di dalam folder import/ jalankan:
          python -c "import pathlib; p=pathlib.Path('olist_order_reviews_dataset.csv'); p.write_bytes(p.read_bytes().replace(b'\x5c', b'/'))"
     d. Dengan instance menyala, jalankan berurutan dari folder bin instance:
          cypher-shell -u neo4j -f <path>/import_onseller.cypher
          cypher-shell -u neo4j -f <path>/relasi_turunan.cypher
        PERHATIAN: baris pertama import_onseller.cypher MENGHAPUS seluruh isi database.

2. JALANKAN APLIKASI
   a. Ekstrak source_code.zip.
   b. Salin .env.example menjadi .env, isi NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD.
   c. pip install -r requirements.txt   (disarankan di dalam virtual environment)
   d. streamlit run app.py
   e. Buka http://localhost:8501
   Alternatif: ./jalankan.sh (Linux/macOS) atau jalankan.bat (Windows).

HALAMAN
  Ringkasan Eksekutif       KPI, tren MQL, konversi per channel
  Funnel & Landing Page     kebocoran channel x landing page, prioritas anggaran, jejak lead
  Jaringan Sales (SDR-SR)   ketergantungan, klaster, graf Louvain
  Performa Seller           seller bermasalah, aktivasi per segmen dan tipe lead
  Customer & Produk         pasokan cross-state, cicilan dan pembatalan
  Graph Explorer & Skema    peta skema, jejak per alur, relasi bebas
  Katalog Query & Insight   semua pertanyaan bisnis dan query-nya
  Simulasi Lead Routing     rekomendasi pasangan SDR-SR (Node Similarity)

Query bisnis ada di folder queries/.
