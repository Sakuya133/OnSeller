# OnSeller

Aplikasi web analitik akuisisi seller marketplace di atas graph database Neo4j (Streamlit + Graph Data Science).

Final Project RSBP 2026, **Kelompok 5**.

| Nama | NRP | Bagian |
|---|---|---|
| Willy Marcelius | 5025241096 | Customer & Produk |
| Nathanael Oliver Amadhika Yuswana | 5025241109 | Funnel Marketing |
| Rennard Filbert Tanjaya | 5025241122 | Performa Seller |
| Ida Bagus Gde Dimas Sutha Maha | 5025241218 | Lead Routing, Jaringan Sales (GDS) |

## Fitur

- **Ringkasan Eksekutif**: KPI funnel, tren bulanan, konversi per channel, dan insight otomatis.
- **Funnel & Landing Page**: prioritas anggaran channel dan kombinasi channel × landing page yang bocor.
- **Jaringan Sales (SDR–SR)**: Degree, Betweenness, dan Louvain pada graf kolaborasi sales.
- **Performa Seller**: seller ber-GMV tinggi tapi review rendah dan sering terlambat; segmen dengan aktivasi terbaik.
- **Customer & Produk**: wilayah dan kategori yang butuh seller lokal; pola metode bayar dan cicilan.
- **Graph Explorer & Skema**: peta skema interaktif, jelajah alur, dan relasi bebas.
- **Katalog Query & Insight**: seluruh pertanyaan bisnis beserta Cypher-nya.
- **Simulasi Lead Routing**: rekomendasi pasangan SDR–SR untuk lead baru (Node Similarity, Jaccard).
- Setiap halaman menampilkan query yang dijalankan (*Lihat Cypher*) dan interpretasi hasil.

## Tech Stack

Python 3.11+, Streamlit, Neo4j 2026.x + Graph Data Science, driver resmi `neo4j`, Plotly, streamlit-agraph.

## Struktur Proyek

```
app.py              router, filter global, halaman Ringkasan
components.py       komponen UI bersama (KPI, tabel, grafik, graf)
db.py               koneksi Neo4j dan eksekusi query berparameter
pages/              satu file per halaman
queries/            semua Cypher, satu file per halaman (edit di sini)
scripts/            import_data.py, build_derived.py, check_db.py
data/               CSV Kaggle (tidak di-commit)
screenshot/         tangkapan layar tiap halaman
```

## Prasyarat

- Python 3.11 atau lebih baru
- Neo4j Desktop dengan instance berjalan dan plugin **Graph Data Science** terpasang
- CSV [Marketing Funnel](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) dan [Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) di folder `data/`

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

Isi `.env` (file ini di-ignore git):

| Variabel | Contoh | Keterangan |
|---|---|---|
| `NEO4J_URI` | `bolt://localhost:7687` | alamat instance Neo4j |
| `NEO4J_USER` | `neo4j` | pengguna |
| `NEO4J_PASSWORD` | `ganti-password-kamu` | password instance |

## Penggunaan

**1. Isi database (sekali saja, sekitar 2 menit).** Perintah ini mengosongkan node contoh dan mengimpor ulang dari CSV.

```bash
python scripts/import_data.py
python scripts/build_derived.py    # relasi COLLABORATED_WITH
python scripts/check_db.py         # harus menampilkan "DATABASE LENGKAP"
```

**2. Jalankan aplikasi.**

```bash
./jalankan.sh                      # Linux/macOS (Windows: jalankan.bat)
# atau manual:
streamlit run app.py
```

Buka http://localhost:8501.

**Mengubah query:** edit file di `queries/`, simpan, halaman terbuka memuat ulang sendiri.
Ubah satu file setiap kali. Tekan *Muat ulang data* di sidebar untuk melewati cache 10 menit.

**Memuat dump (alternatif import):** Neo4j Desktop → instance → *Load database from dump*.
Dump format Enterprise tidak bisa dimuat ke image Community di Docker.

```bash
neo4j-admin database dump neo4j --to-path=/folder/tujuan                       # buat dump
neo4j-admin database load neo4j --from-path=/folder/dump --overwrite-destination=true   # muat (instance Stop)
```

**Docker Compose** (matikan Neo4j Desktop dulu karena port 7687 sama):

```bash
docker compose up -d --build
docker compose exec app python scripts/import_data.py
docker compose exec app python scripts/build_derived.py
```

Aplikasi tidak punya login: pasang basic auth di reverse proxy sebelum dibuka ke internet.

## Schema Graf

```
(:Lead:MQL|:Deal)-[:CAME_FROM]->(:Channel:Paid|:Organic)
(:Lead)-[:LANDED_ON]->(:LandingPage)
(:Deal)-[:QUALIFIED_BY]->(:SDR)   (:Deal)-[:CLOSED_BY]->(:SR)   (:SDR)-[:COLLABORATED_WITH]->(:SR)
(:Deal)-[:IN_SEGMENT]->(:BusinessSegment)   (:Deal)-[:HAS_PROFILE]->(:BehaviourProfile)
(:Deal)-[:HAS_TYPE]->(:BusinessType)        (:Deal)-[:HAS_LEAD_TYPE]->(:LeadType)
(:Deal)-[:BECAME]->(:Seller)-[:SELLS]->(:Product)-[:IN_CATEGORY]->(:Category)
(:Customer)-[:PLACED]->(:Order)-[:CONTAINS {price, freight_value}]->(:Product)
(:Order)-[:FULFILLED_BY]->(:Seller)   (:Order)-[:PAID_WITH]->(:Payment)   (:Order)-[:HAS_REVIEW]->(:Review)
(:Order)-[:SHIPPED_TO]->(:City)   (:Seller|:Customer)-[:LOCATED_IN]->(:City)-[:IN_STATE]->(:State)
```

## Definisi Data

- **GMV**: total harga item order *delivered*, tanpa ongkir.
- **Hari closing**: `won_date` − `first_contact_date`; satu nilai negatif dikosongkan.
- **Wilayah pembeli**: dari alamat kirim (`SHIPPED_TO`), karena 39 customer punya alamat di lebih dari satu state.
- **Terlambat**: diterima setelah tanggal estimasi. **Telat serah**: seller menyerahkan ke kurir setelah `shipping_limit_date`.
- **Lead routing**: deal dengan skor sama dengan urutan ke-k ikut dihitung; satu pasangan minimal 2 deal mirip (diubah di sidebar).

## Keamanan

Kredensial hanya dari `.env`. Semua query bersifat baca dan berparameter, kecuali script di `scripts/` dan node sementara `:TempLead` di Lead Routing (selalu dihapus setelah dipakai). Aplikasi tidak menjalankan Cypher mentah dari input pengguna.

## Troubleshooting

| Gejala | Tindakan |
|---|---|
| Neo4j tidak bisa dihubungi | Start instance di Neo4j Desktop, cek `NEO4J_URI` |
| Password ditolak | Perbaiki `NEO4J_PASSWORD` di `.env`, jalankan ulang |
| Plugin GDS belum terpasang | Instance → Plugins → Graph Data Science → Restart |
| Halaman kosong atau error data | `python scripts/check_db.py`, impor ulang bila belum lengkap |
| Error sekali setelah menyimpan file | Muat ulang halaman browser |

## Penggunaan AI

AI (Claude Code, Anthropic) dipakai untuk membantu coding dan penulisan dokumen.
