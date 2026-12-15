# OnSeller

Aplikasi web analitik seller marketplace berbasis graph database: dari marketing lead hingga performa penjualan (Streamlit + Neo4j + Graph Data Science).

Final Project Rekayasa Sistem Berbasis Pengetahuan 2026, **Kelompok 5**, Departemen Teknik Informatika ITS.

| Nama | NRP | Bagian |
|---|---|---|
| Willy Marcelius | 5025241096 | Customer & Produk |
| Nathanael Oliver Amadhika Yuswana | 5025241109 | Funnel Marketing |
| Rennard Filbert Tanjaya | 5025241122 | Performa Seller |
| Ida Bagus Gde Dimas Sutha Maha | 5025241218 | Algoritma Graf (GDS) |

## Fitur

- **Ringkasan Eksekutif**: KPI (MQL, deal, konversi, waktu closing), tren bulanan, konversi per channel.
- **Funnel & Landing Page**: kebocoran channel × landing page, prioritas anggaran channel, jejak end-to-end MQL → seller.
- **Jaringan Sales (SDR–SR)**: Degree dan Betweenness Centrality, klaster Louvain, ranking ketergantungan.
- **Simulasi Lead Routing**: rekomendasi pasangan SDR–SR untuk lead baru (Node Similarity, Jaccard).
- **Performa Seller**: seller ber-GMV tinggi dengan review rendah; aktivasi seller per segmen dan tipe lead.
- **Customer & Produk**: pasokan cross-state per wilayah–kategori; nilai belanja cicilan dan risiko batal per metode bayar.
- **Graph Explorer & Skema**: peta skema interaktif, jejak per alur.
- **Katalog Query & Insight**: seluruh pertanyaan bisnis beserta Cypher-nya.
- Tombol *Lihat Cypher* di tiap halaman menampilkan query yang dijalankan.

## Tech Stack

Python 3.11+, Streamlit, Neo4j 2026.x dengan plugin Graph Data Science, driver resmi `neo4j`, Plotly, streamlit-agraph.

## Struktur Proyek

```
app.py              router halaman dan Ringkasan Eksekutif
components.py       komponen UI bersama
db.py               koneksi Neo4j, query berparameter
pages/              satu file per halaman
queries/            semua Cypher, satu file per halaman
drive_upload/       paket pengumpulan: dump, skrip import, laporan
laporan/            sumber LaTeX laporan
```

## Prasyarat

- Python 3.11 atau lebih baru
- Neo4j Desktop (Enterprise 2026.x) dengan plugin **Graph Data Science**

## Instalasi

```bash
git clone https://github.com/Sakuya133/OnSeller.git
cd OnSeller
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

## Konfigurasi

Isi `.env` (di-ignore git):

| Variabel | Contoh | Keterangan |
|---|---|---|
| `NEO4J_URI` | `bolt://localhost:7687` | alamat instance Neo4j |
| `NEO4J_USER` | `neo4j` | pengguna |
| `NEO4J_PASSWORD` | `ganti-password-kamu` | password instance |

## Mengisi Database

Pilih salah satu. Detail lengkap ada di `drive_upload/README.txt`.

**A. Muat dump (tercepat).** Stop instance, lalu:

```bash
neo4j-admin database load neo4j --from-path=drive_upload --overwrite-destination=true
```

**B. Import dari CSV.** Unduh
[Marketing Funnel](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) dan
[Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), salin 10 CSV
yang dipakai ke folder `import/` milik instance, dan ganti karakter backslash di
`olist_order_reviews_dataset.csv` dengan `/`. Lalu, dengan instance menyala:

```bash
cypher-shell -u neo4j -f drive_upload/import_onseller.cypher     # MENGHAPUS seluruh isi database
cypher-shell -u neo4j -f drive_upload/relasi_turunan.cypher      # FULFILLED_BY, COLLABORATED_WITH, GDS
```

Hasil yang benar: 8.000 Lead (842 Deal), 32 SDR, 22 SR, 3.557 Seller, 27 State, 32.951 Product,
99.441 Customer dan Order, 98.410 Review.

## Penggunaan

```bash
./jalankan.sh                      # Linux/macOS (Windows: jalankan.bat)
# atau manual:
streamlit run app.py
```

Buka http://localhost:8501.

**Mengubah query saat demo:** edit file di `queries/`, simpan, halaman terbuka memuat ulang sendiri.
Ubah satu file setiap kali.

## Schema Graf

```
(:Lead:MQL|:Deal)-[:CAME_FROM]->(:Channel:Paid|:Organic)    (:Lead)-[:LANDED_ON]->(:LandingPage)
(:Deal)-[:QUALIFIED_BY]->(:SalesRep:SDR)    (:Deal)-[:CLOSED_BY {won_date, closing_days}]->(:SalesRep:SR)
(:SDR)-[:COLLABORATED_WITH {deals, avg_closing_days, median_closing_days, declared_revenue}]->(:SR)
(:Deal)-[:IN_SEGMENT]->(:BusinessSegment)   (:Deal)-[:HAS_PROFILE]->(:BehaviourProfile)
(:Deal)-[:HAS_TYPE]->(:BusinessType)        (:Deal)-[:BECAME]->(:Seller)-[:SELLS]->(:Product)
(:Customer)-[:PLACED]->(:Order)-[:CONTAINS {price, freight_value, seller_id}]->(:Product)
(:Order)-[:FULFILLED_BY {items, price, freight_value}]->(:Seller)
(:Order)-[:PAID_WITH {payment_value, payment_installments, payment_sequential}]->(:PaymentMethod)
(:Order)-[:HAS_REVIEW]->(:Review)
(:Seller|:Customer)-[:LOCATED_IN]->(:State)
```

Setiap deal tetap berlabel `:MQL`. `closing_days` negatif dikecualikan dari perhitungan waktu closing.

## Keamanan

Kredensial hanya dari `.env`. Semua query hanya membaca dan berparameter; satu-satunya penulisan
adalah node sementara `:TempLead` di Lead Routing, yang selalu dihapus setelah dipakai. Aplikasi
tidak menjalankan Cypher mentah dari input pengguna.

## Troubleshooting

| Gejala | Tindakan |
|---|---|
| Neo4j tidak bisa dihubungi | Start instance di Neo4j Desktop, cek `NEO4J_URI` |
| Password ditolak | Perbaiki `NEO4J_PASSWORD` di `.env`, jalankan ulang |
| Plugin GDS belum terpasang | Instance → Plugins → Graph Data Science → Restart |
| Halaman kosong atau jumlah data tidak cocok | Cek jumlah di bagian *Mengisi Database*, impor ulang |
| Error sekali setelah menyimpan file | Muat ulang halaman browser |

## Penggunaan AI

AI (Claude Code, Anthropic) dipakai untuk membantu coding dan penulisan dokumen.
