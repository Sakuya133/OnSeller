"""Daftar semua pertanyaan bisnis beserta query-nya, untuk halaman Katalog."""
from queries import customer_product as cp
from queries import funnel, lead_routing, sales_network, seller_performance


def _item(anggota, judul, pertanyaan, teknik, halaman, file, query, tab=0, insight=None):
    d = {"anggota": anggota, "judul": judul, "pertanyaan": pertanyaan, "teknik": teknik,
         "halaman": halaman, "file": file, "query": query, "tab": tab}
    if insight:
        d |= {"params": {}, "insight": insight}
    return d


F, S, C = "pages/1_Funnel_Marketing.py", "pages/4_Performa_Seller.py", "pages/5_Customer_Produk.py"
QF, QS, QC = "queries/funnel.py", "queries/seller_performance.py", "queries/customer_product.py"

KATALOG = [
    _item("Gusde", "Q1 · Rekomendasi pasangan SDR–SR",
          "Untuk lead baru dengan profil X, pasangan SDR–SR mana yang paling cocok?",
          "GDS Node Similarity (Jaccard)", "pages/3_Lead_Routing.py", "queries/lead_routing.py",
          [lead_routing.BUAT_TEMPLEAD, *lead_routing.PROYEKSI, lead_routing.REKOMENDASI,
           *lead_routing.BERSIHKAN]),
    _item("Gusde", "Q2 · Ketergantungan dan klaster sales",
          "Sales mana yang jadi tumpuan tim, dan klaster apa yang terbentuk?",
          "GDS Degree, Betweenness, Louvain", "pages/2_Jaringan_Sales.py",
          "queries/sales_network.py",
          [*sales_network.SETUP, sales_network.RANKING, sales_network.KLASTER]),
    _item("Nathanael", "P1 · Kebocoran channel × landing page",
          "Kombinasi channel dan landing page mana yang paling bocor?",
          "Agregasi pola graf", F, QF, [funnel.KEBOCORAN], 0,
          lambda r: f"Konversi terendah: {r.channel} + {r.landing_page[:8]} "
                    f"({r.conversion_rate_pct}% dari {r.total_mql} MQL)."),
    _item("Nathanael", "P2 · Prioritas anggaran channel",
          "Channel mana yang diprioritaskan dari konversi dan kecepatan closing?",
          "Agregasi + skor efisiensi", F, QF, [funnel.PRIORITAS], 1,
          lambda r: f"Skor efisiensi tertinggi: {r.channel} ({r.skor_efisiensi})."),
    _item("Rennard", "P1 · Seller bermasalah",
          "Seller ber-GMV tinggi mana yang reviewnya rendah, dan bagaimana beban ongkirnya?",
          "Traversal dan agregasi", S, QS, [seller_performance.SELLER_BERMASALAH], 0,
          lambda r: f"Audit pertama: seller {r.seller_id[:8]} (GMV R$ {r.total_gmv}, "
                    f"review {r.avg_review})."),
    _item("Rennard", "P2 · Segmen dan tipe lead",
          "Segmen dan tipe lead mana yang paling aktif dan sehat setelah closing?",
          "Traversal dan agregasi", S, QS, [seller_performance.SEGMEN], 1,
          lambda r: f"Aktivasi tertinggi: {r.segmen} | {r.lead_type} ({r.persen_aktif}%)."),
    _item("Willy", "P1 · Rekrut seller lokal",
          "Wilayah dan kategori mana yang perlu seller lokal?",
          "Traversal lokal vs cross-state", C, QC, [cp.CROSS_STATE], 0,
          lambda r: f"Review cross-state terendah: {r.kategori} di {r.wilayah_customer} "
                    f"({r.avg_review_cross_state})."),
    _item("Willy", "P2 · Pembayaran dan cicilan",
          "Kombinasi mana yang AOV-nya paling tinggi, dan mana yang rawan batal?",
          "Agregasi Order–PaymentMethod–Product", C, QC, [cp.PEMBAYARAN], 1,
          lambda r: f"AOV tertinggi: {r.kategori} di {r.wilayah_customer} "
                    f"(R$ {r.avg_order_value})."),
]
