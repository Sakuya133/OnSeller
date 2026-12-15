# OnSeller

Aplikasi web analitik seller marketplace berbasis graph database (Streamlit + Neo4j + GDS).
Final Project RSBP, Kelompok 5.

## Isi
| Halaman | Penanggung jawab | File query | Teknik |
|---|---|---|---|
| Ringkasan Eksekutif | bersama | `queries/ringkasan.py` | agregasi |
| Funnel & Landing Page | Nathanael | `queries/funnel.py` (P1/P2 masih sementara) | traversal, skor gabungan |
| Jaringan Sales | Gusde | `queries/sales_network.py` | Degree, Betweenness, Louvain |
| Performa Seller | Rennard | `queries/seller_performance.py` | traversal, agregasi |
| Customer & Produk | Willy | `queries/customer_product.py` (sementara) | traversal, agregasi |
| Graph Explorer & Skema | bersama | `queries/explorer.py` | introspeksi, subgraf |
| Katalog Query & Insight | bersama | `queries/katalog.py` | daftar semua pertanyaan |
| Simulasi Lead Routing | Gusde | `queries/lead_routing.py` | Node Similarity (Jaccard) |

## Menjalankan secara lokal
Butuh Python 3.11+, Neo4j 2026.x, dan plugin Graph Data Science.

1. Di Neo4j Desktop: buat instance, pasang plugin **Graph Data Science**, lalu Start.
2. Jalankan `./jalankan.sh` (Linux/macOS) atau klik dua kali `jalankan.bat` (Windows).
   Pertama kali, script membuat `.env`: isi `NEO4J_PASSWORD`, lalu jalankan lagi.
3. Isi database dengan salah satu cara di bawah (cukup sekali).
4. Buka http://localhost:8501

Cara manual kalau tidak mau memakai script:
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # isi NEO4J_PASSWORD
streamlit run app.py
```

## Saat demo
- **Mengubah query di tempat:** buka file di `queries/`, ubah, simpan. Halaman yang sedang dibuka
  memuat ulang sendiri. Ubah satu file setiap kali.
- **Menunjukkan query:** bagian *Lihat Cypher* di tiap halaman menampilkan query yang dijalankan
  beserta baris `:param` yang bisa disalin ke Neo4j Browser.
- **Mengubah angka ambang dan bobot:** lewat slider di sidebar, tanpa mengedit kode.
- **Data di database berubah:** tekan *Muat ulang data* di bawah sidebar (hasil di-cache 10 menit).

## Kalau ada masalah
| Pesan / gejala | Yang dilakukan |
|---|---|
| Neo4j tidak bisa dihubungi | Start instance di Neo4j Desktop, cek `NEO4J_URI` di `.env` |
| Password Neo4j ditolak | Perbaiki `NEO4J_PASSWORD` di `.env`, jalankan ulang aplikasi |
| Plugin GDS belum terpasang | Instance → Plugins → Graph Data Science → Restart |
| Database masih kosong / versi lama | `python scripts/import_data.py` lalu `python scripts/build_derived.py` |
| Error sekali tepat setelah menyimpan file | Muat ulang halaman di browser |

## Mengisi database

### Cara A: import dari CSV Kaggle
Unduh [Marketing Funnel](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) dan
[Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), ekstrak semua
CSV ke folder `data/`, lalu:
```bash
python scripts/import_data.py      # sekitar 2 menit
python scripts/build_derived.py    # relasi COLLABORATED_WITH
python scripts/check_db.py         # cek versi, schema, jumlah node
```
Script import menghapus node contoh (MQL-001, S-001, dan sejenisnya) kalau ada.

### Cara B: load dump
Di Neo4j Desktop: instance, lalu **Load database from dump**, pilih file `neo4j.dump`.
Lewat terminal (instance harus di-Stop dulu):
```bash
neo4j-admin database load neo4j --from-path=/folder/berisi/dump --overwrite-destination=true
```
Membuat dump untuk dibagikan:
```bash
neo4j-admin database dump neo4j --to-path=/folder/tujuan
```
Dump dari Neo4j Desktop (Enterprise, format `block`) tidak bisa di-load ke image Community di
Docker. Untuk Docker pakai Cara A.

## Deploy dengan Docker Compose
Matikan dulu Neo4j Desktop (port 7687 dan 7474 sama).
```bash
cp .env.example .env               # ganti NEO4J_PASSWORD (minimal 8 karakter)
docker compose up -d --build
docker compose exec app python scripts/import_data.py     # butuh CSV di data/
docker compose exec app python scripts/build_derived.py
```

### Nginx + HTTPS
Aplikasi tidak punya login, jadi pasang basic auth sebelum dibuka ke internet.
```bash
sudo apt install nginx apache2-utils certbot python3-certbot-nginx
sudo htpasswd -c /etc/nginx/.htpasswd onseller
```
`/etc/nginx/sites-available/onseller`:
```nginx
server {
    listen 80;
    server_name onseller.example.com;   # ganti dengan domain kamu

    location / {
        auth_basic "OnSeller";
        auth_basic_user_file /etc/nginx/.htpasswd;
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;      # WebSocket Streamlit
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }
}
```
```bash
sudo ln -s /etc/nginx/sites-available/onseller /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d onseller.example.com
```

## Schema graf
```
(:Lead:MQL|:Deal)-[:CAME_FROM]->(:Channel:Paid|:Organic)
(:Lead)-[:LANDED_ON]->(:LandingPage)
(:Deal)-[:QUALIFIED_BY]->(:SalesRep:SDR)        (:Deal)-[:CLOSED_BY]->(:SalesRep:SR)
(:Deal)-[:IN_SEGMENT]->(:BusinessSegment)       (:Deal)-[:HAS_PROFILE]->(:BehaviourProfile)
(:Deal)-[:HAS_TYPE]->(:BusinessType)            (:Deal)-[:HAS_LEAD_TYPE]->(:LeadType)
(:Deal)-[:BECAME]->(:Seller)-[:SELLS]->(:Product)-[:IN_CATEGORY]->(:Category)
(:Customer)-[:PLACED]->(:Order)-[:CONTAINS {price, freight_value, seller_id}]->(:Product)
(:Order)-[:FULFILLED_BY]->(:Seller)             (:Order)-[:PAID_WITH]->(:Payment)
(:Order)-[:HAS_REVIEW]->(:Review)
(:Order)-[:SHIPPED_TO]->(:City)                 (alamat kirim order itu)
(:Seller|:Customer)-[:LOCATED_IN]->(:Location:City)-[:IN_STATE]->(:Location:State)
(:SDR)-[:COLLABORATED_WITH {deals}]->(:SR)      (turunan)
```
Catatan: `:MQL` hanya untuk lead yang belum menjadi deal; total MQL = semua `:Lead`.
Channel Paid: paid_search, display, other_publicities. Organic: organic_search, social, email,
referral, direct_traffic. unknown dan other hanya berlabel `:Channel`.

## Keputusan data yang perlu diketahui
- **GMV** = total harga item pada order *delivered*, tanpa ongkir.
- **Hari closing** = `won_date` − `first_contact_date`. Satu deal bernilai negatif (menang sebelum
  kontak pertama) dikosongkan, jadi tidak ikut rata-rata.
- **Wilayah pembeli** diambil dari alamat kirim (`SHIPPED_TO`). Ada 39 customer dengan alamat di
  lebih dari satu state, sehingga `LOCATED_IN` akan menghitung order mereka dua kali.
- **Terlambat** = paket diterima setelah tanggal estimasi. **Telat serah** = seller menyerahkan ke
  kurir setelah `shipping_limit_date`. Keduanya dibandingkan per tanggal, bukan per jam.
- **Lead routing:** deal yang skornya sama dengan urutan ke-k ikut dipakai, dan satu pasangan butuh
  minimal 2 deal mirip (bisa diubah di sidebar).
- **Dugaan penyebab kebocoran** (Funnel P2): halaman yang sama dilihat pada channel lain (minimal
  sebanyak batas lead di sidebar). Di sana juga di bawah rata-rata: *desain halaman*; di sana baik:
  *iklan / audiens channel*. Ini petunjuk, bukan bukti sebab-akibat.
- **Review lokal vs lintas** (Customer P1): rata-rata review order dari seller se-state dengan
  pembeli dibanding dari luar state. Selisih 0,1 ke atas dianggap berarti.

## Deklarasi penggunaan AI
Kode aplikasi, script import, dan README ini disusun dengan bantuan Claude Code (Anthropic).
_Kelompok: lengkapi bagian mana yang ditulis atau diperiksa sendiri._
