"""Potongan tampilan dan bantuan yang dipakai semua halaman."""
import html
import os
from contextlib import contextmanager
from datetime import date

import streamlit as st
from neo4j.exceptions import AuthError, DriverError, Neo4jError
from streamlit_agraph import Config, Edge, Node, agraph

from db import baca, run_query

WARNA = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2",
         "#B279A2", "#EECA3B", "#FF9DA6", "#9D755D", "#BAB0AC"]
HIJAU, MERAH, UNGU = "#10B981", "#F43F5E", "#4F46E5"
SKALA = ["#93C5FD", "#2563EB", "#1E1B4B"]  # nilai rendah tetap terlihat di latar putih

# Nama kolom dari database -> judul yang enak dibaca (dipakai tabel dan grafik).
LABEL = {
    "id": "Sales", "role": "Peran", "total_deal": "Total deal", "partner": "Jumlah partner",
    "betweenness": "Betweenness", "klaster": "Klaster", "segmen_teratas": "Segmen teratas",
    "sdr": "SDR", "sr": "SR", "deals": "Deal bersama", "deal_mirip": "Deal mirip",
    "rata_similarity": "Rata-rata kemiripan", "median_closing_hari": "Median closing (hari)",
    "skor_gabungan": "Skor gabungan", "mql_id": "MQL ID", "skor": "Skor", "cocok": "Atribut yang sama",
    "closing_days": "Hari closing", "segmen": "Segmen", "segmen_utama": "Segmen utama",
    "lead_type": "Lead type", "origin": "Origin", "profil": "Profil", "channel": "Channel",
    "channel_utama": "Channel utama", "landing_page": "Landing page", "lead": "Lead", "mql": "MQL",
    "deal": "Deal", "konversi_persen": "Konversi (%)", "lead_gagal": "Lead gagal",
    "avg_closing": "Rata-rata closing (hari)", "seller_id": "Seller ID", "seller": "Seller",
    "total_order": "Total order", "total_gmv": "GMV (R$)", "gmv": "GMV (R$)",
    "rasio_ongkir_persen": "Rasio ongkir (%)", "avg_review": "Rata-rata review",
    "total_closing": "Closing", "seller_aktif": "Seller aktif", "persen_aktif": "Aktif (%)",
    "avg_hari_closing": "Hari closing", "gmv_per_seller_aktif": "GMV/seller aktif",
    "state": "State", "kategori": "Kategori", "persen_lintas_state": "Dari luar state (%)",
    "skor_prioritas": "Skor prioritas", "metode": "Metode bayar", "tenor": "Tenor",
    "rata_nilai_belanja": "Rata-rata belanja (R$)", "persen_batal": "Batal (%)", "status": "Status",
    "sales": "SDR → SR", "hari": "Hari closing", "order_delivered": "Order terkirim",
    "jenis": "Jenis bisnis", "bulan": "Bulan", "jumlah": "Jumlah", "pasangan": "Pasangan",
    "kombinasi": "Kombinasi", "label": "Label", "properti": "Properti", "relasi": "Relasi",
    "nilai": "Nilai", "arah": "Arah", "node": "Node", "ke": "Ke", "dari": "Dari",
    "anggota": "Anggota", "judul": "Query", "teknik": "Teknik",
    "order_telat": "Order terlambat", "persen_terlambat": "Terlambat (%)",
    "persen_telat_serah": "Telat serah (%)", "telat_akibat_seller": "Akibat seller",
    "konversi_channel_lain": "Konversi di channel lain (%)", "dugaan": "Dugaan penyebab",
    "review_lokal": "Review lokal", "review_lintas": "Review lintas",
    "total_mql": "Total MQL", "conversion_rate_pct": "Konversi (%)",
    "avg_days_to_close": "Rata-rata hari closing", "median_days_to_close": "Median hari closing",
    "skor_efisiensi": "Skor efisiensi", "rekomendasi_kebijakan": "Rekomendasi",
    "kebijakan_anggaran": "Kebijakan anggaran", "wilayah_customer": "Wilayah",
    "persen_cross_state": "Cross-state (%)", "rasio_ongkir_cross": "Ongkir cross (%)",
    "rasio_ongkir_lokal": "Ongkir lokal (%)", "avg_review_cross_state": "Review cross",
    "avg_review_lokal": "Review lokal", "fokus_temuan": "Fokus temuan",
    "metode_bayar": "Metode bayar", "avg_order_value": "AOV (R$)",
    "lonjakan_aov_cicilan": "Lonjakan AOV", "avg_tenor_cicilan": "Rata-rata tenor",
    "persen_multi_payment": "Multi payment (%)", "peran": "Peran", "sales_id": "Sales",
    "cluster": "Klaster", "jumlah_partner": "Partner", "deal_ditangani": "Deal ditangani",
    "persen_ketergantungan": "Ketergantungan (%)", "weighted_degree": "Weighted degree",
    "median_hari_closing": "Median hari closing", "declared_revenue": "Declared revenue",
    "jumlah_sdr": "Jumlah SDR", "jumlah_sr": "Jumlah SR", "deal_internal": "Deal internal",
    "deal_pasangan_terkuat": "Deal pasangan terkuat", "persen_dominasi_pasangan": "Dominasi (%)",
    "total_similarity": "Total kemiripan", "median_hari_mirip": "Median hari (mirip)",
    "total_deal_pasangan": "Deal pasangan", "median_hari_pasangan": "Median hari (pasangan)",
    "skor_rekomendasi": "Skor rekomendasi", "median_closing": "Median closing (hari)",
    "cluster_sdr": "Klaster SDR", "cluster_sr": "Klaster SR",
}


def angka(x, desimal=0):
    """Format angka gaya Indonesia: 1.234,56"""
    return f"{x:,.{desimal}f}".replace(",", "#").replace(".", ",").replace("#", ".")


@contextmanager
def aman():
    """Tampilkan error database dengan rapi, aplikasi tidak crash."""
    try:
        yield
    except (Neo4jError, DriverError) as e:
        st.error(f"Gagal mengambil data dari Neo4j. Pastikan database sudah di-Start.\n\n`{e}`")
        st.stop()


def judul(teks, pemilik=None):
    st.title(teks)
    if pemilik:
        st.caption(f"Penanggung jawab: {pemilik}")


def pertanyaan(teks, algoritma, cara_baca=None):
    st.markdown(f"**Pertanyaan bisnis:** {teks}")
    st.caption(f"Algoritma / teknik: {algoritma}")
    if cara_baca:
        with st.expander("Cara membaca halaman ini"):
            st.markdown(cara_baca)


def rentang_tanggal(label, awal, akhir):
    pilih = st.sidebar.date_input(label, (awal, akhir), awal, akhir, format="DD/MM/YYYY")
    if len(pilih) != 2:
        st.info("Pilih juga tanggal akhirnya di sidebar.")
        st.stop()
    return pilih


def pilih_tampilan(daftar, kunci):
    """Tab di atas halaman. Halaman Katalog bisa meminta tab tertentu lewat session_state."""
    if "buka_tab" in st.session_state:
        st.session_state[kunci] = daftar[st.session_state.pop("buka_tab")]
    return st.radio("Tampilan", daftar, key=kunci, horizontal=True, label_visibility="collapsed")


def pilih_banyak(label, opsi):
    return st.sidebar.multiselect(label, opsi, placeholder="Semua")


def filter_channel(daftar):
    """Filter channel yang nilainya ikut terbawa saat pindah halaman."""
    st.sidebar.multiselect("Filter channel", daftar, placeholder="Semua channel", key="channel",
                           help="Berlaku di Ringkasan dan tab audit landing page.")


def channel():
    return st.session_state.get("channel", [])


def gaya_global():
    """Di layar laptop teks kartu KPI membungkus ke baris baru, tidak dipotong "..."."""
    st.html("""<style>
    [data-testid="stMetricValue"] { font-size: 1.8rem; }
    [data-testid^="stMetric"] * {
        white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
    }
    </style>""")


def kpi_row(items):
    """items = [(label, nilai) atau (label, nilai, keterangan), ...]"""
    for kolom, (label, nilai, *ket) in zip(st.columns(len(items)), items):
        kolom.metric(label, nilai, delta=ket[0] if ket else None, delta_color="off",
                     delta_arrow="off", border=True, height="stretch")


def tabel(df, **kwargs):
    """Tabel dengan judul kolom yang ramah dan format angka Indonesia."""
    gaya = df.style.format(precision=2, thousands=".", decimal=",", na_rep="-")
    st.dataframe(gaya, hide_index=True, placeholder="-",
                 column_config={k: LABEL[k] for k in df.columns if k in LABEL}, **kwargs)


def grafik(fig):
    fig.update_layout(separators=",.", margin=dict(t=50, l=0, r=0, b=0))
    st.plotly_chart(fig)


def interpretasi(teks):
    st.info(f"**Interpretasi.** {teks}")


def legenda(items):
    """items = [(teks, warna), ...] ditampilkan sebagai keterangan warna graf."""
    st.markdown("&nbsp;&nbsp;&nbsp;".join(
        f"<span style='color:{warna}'>●</span> {html.escape(teks)}" for teks, warna in items),
        unsafe_allow_html=True)


def _literal(v):
    """Nilai Python -> literal Cypher, supaya bisa disalin ke Neo4j Browser."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, date):
        return f"date('{v.isoformat()}')"
    if isinstance(v, str):
        return "'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_literal(x) for x in v) + "]"
    return str(v)


def show_cypher(*queries, params=None, file=None, catatan=None):
    """Tampilkan query yang persis dijalankan, plus parameternya."""
    with st.expander("Lihat Cypher"):
        if file:
            st.caption(f"Query bisa diedit di `{file}`; halaman memuat ulang sendiri setelah disimpan.")
        if catatan:
            st.caption(catatan)
        if params:
            st.caption("Parameter (jalankan dulu di Neo4j Browser sebelum query di bawahnya):")
            st.code("\n".join(f":param {k} => {_literal(v)};" for k, v in params.items()),
                    language="cypher")
        for q in queries:
            st.code(q.strip(), language="cypher")


def draw_graph(nodes, edges, directed=True, tinggi=600, fisika=True):
    """Gambar graf interaktif; hasilnya id node yang diklik (atau None).

    nodes = [{id, label, color, size, shape, title}], edges = [{source, target, label, width}].
    fisika=False kalau node sudah diberi posisi tetap (x, y).
    """
    config = Config(height=tinggi, directed=directed, groups={})
    config.width = "100%"
    if not directed:  # bawaan library ("none") ditolak vis.js
        config.edges = {"arrows": {"to": {"enabled": False}}}
    # Tolak-menolak antar node diperbesar supaya graf tidak bertumpuk.
    config.physics = {"enabled": fisika, "solver": "forceAtlas2Based", "minVelocity": 1,
                      "forceAtlas2Based": {"gravitationalConstant": -60, "springLength": 100,
                                           "damping": 0.8, "avoidOverlap": 0.8},
                      "stabilization": {"iterations": 1500, "fit": True}}
    return agraph(
        nodes=[Node(id=n["id"], label=n.get("label", n["id"]), color=n.get("color", WARNA[0]),
                    size=n.get("size", 15), title=n.get("title", n["id"]),
                    shape=n.get("shape", "dot"),
                    **{k: n[k] for k in ("x", "y", "font") if k in n}) for n in nodes],
        edges=[Edge(source=e["source"], target=e["target"], label=e.get("label", ""),
                    title=e.get("title", ""), width=e.get("width", 1), color="#CBD5E1",
                    dashes=e.get("dashes", False),
                    **({"font": e["font"]} if "font" in e else {}))
               for e in edges],
        config=config,
    )


@st.cache_data(ttl=30, show_spinner=False)
def status_db():
    return run_query("""
        RETURN COUNT { (:Lead) } AS lead, COUNT { (:Deal) } AS deal, COUNT { (:Order) } AS pesanan,
               COUNT { ()-[:FULFILLED_BY]->() } AS dipenuhi,
               COUNT { ()-[:COLLABORATED_WITH]->() } AS kolaborasi, gds.version() AS gds
    """).to_dict("records")[0]


def _gagal(pesan):
    st.error(pesan)
    st.stop()


def cek_database():
    """Pastikan Neo4j siap; kalau belum, jelaskan cara memperbaikinya lalu berhenti."""
    if not os.getenv("NEO4J_PASSWORD"):
        _gagal("File `.env` belum diisi. Salin `.env.example` menjadi `.env`, isi password, "
               "lalu jalankan ulang aplikasi.")
    try:
        s = status_db()
    except AuthError:
        _gagal("Password Neo4j ditolak. Perbaiki `NEO4J_PASSWORD` di `.env`, lalu jalankan ulang "
               "aplikasi.")
    except (Neo4jError, DriverError) as e:
        if "gds." in str(e):
            _gagal("Plugin **Graph Data Science** belum terpasang. Di Neo4j Desktop: instance → "
                   "Plugins → pasang GDS → Restart.")
        _gagal(f"Neo4j tidak bisa dihubungi. Apakah instance sudah di-Start?\n\n`{e}`")
    if not s["lead"]:
        _gagal("Database masih kosong. Muat dump, atau jalankan `import_onseller.cypher` lalu "
               "`relasi_turunan.cypher`.")
    if not s["dipenuhi"] or not s["kolaborasi"]:
        _gagal("Relasi turunan (FULFILLED_BY / COLLABORATED_WITH) belum ada. Jalankan "
               "`relasi_turunan.cypher`.")
    return s


def kotak_status(s):
    """Info dataset dan status koneksi di bawah sidebar."""
    with st.sidebar:
        st.divider()
        st.caption(f"**Dataset Olist** · {angka(s['lead'])} MQL · {angka(s['deal'])} deal · "
                   f"{angka(s['pesanan'])} order")
        st.caption(f":green[●] Neo4j terhubung · GDS {s['gds']}")
        if st.button("Muat ulang data", help="Kosongkan cache setelah data di database berubah."):
            st.cache_data.clear()
            st.rerun()
