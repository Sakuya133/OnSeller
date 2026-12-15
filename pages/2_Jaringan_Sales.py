"""Jaringan Sales (Gusde): ketergantungan dan klaster SDR-SR."""
import plotly.express as px
import streamlit as st

import components as ui
from db import baca, run_query
from queries import sales_network as q

st.set_page_config(page_title="Jaringan Sales", layout="wide")
ui.judul("Jaringan Kolaborasi Sales (SDR–SR)", "Gusde")
RANK, GRAF = "Ketergantungan & klaster", "Graf Louvain"
tampilan = ui.pilih_tampilan([RANK, GRAF], "tab_sales")
ui.pertanyaan("SDR/SR mana yang menjadi titik ketergantungan dalam jaringan kolaborasi sales, "
              "dan klaster kolaborasi SDR–SR apa yang terbentuk?",
              "GDS Degree Centrality (berbobot), Betweenness Centrality, Louvain (berbobot)")

with ui.aman():
    if not run_query(q.SUDAH_DIHITUNG).siap.iloc[0]:  # database baru: hitung sekali
        for langkah in q.SETUP:
            run_query(langkah, write=True)
        st.cache_data.clear()


def ranking():
    with ui.aman():
        df = baca(q.RANKING)
        klaster = baca(q.KLASTER)
    st.subheader("Ranking ketergantungan sales")
    ui.tabel(df, height="content")
    data = df.assign(anggota=df.peran + " " + df.sales_id)
    fig = px.bar(data, x="anggota", y="persen_ketergantungan", color="rekomendasi_kebijakan",
                 labels=ui.LABEL, hover_data=["deal_ditangani", "betweenness", "cluster"],
                 title="Persentase deal yang ditangani (15 teratas)")
    fig.update_xaxes(categoryorder="array", categoryarray=list(data.anggota))
    ui.grafik(fig)
    st.subheader("Profil klaster")
    ui.tabel(klaster)
    ui.show_cypher(*q.SETUP, q.RANKING, q.KLASTER, file="queries/sales_network.py")


def graf():
    with ui.aman():
        sisi = baca(q.GRAF)
    nodes = {}
    for r in sisi.itertuples():
        nodes["SDR " + r.sdr] = (r.cluster_sdr, r.btw_sdr, "dot", "SDR", r.sdr)
        nodes["SR " + r.sr] = (r.cluster_sr, r.btw_sr, "square", "SR", r.sr)
    cluster = sorted({c for c, *_ in nodes.values()})
    warna = {c: ui.WARNA[i % len(ui.WARNA)] for i, c in enumerate(cluster)}
    maks = max(b for _, b, *_ in nodes.values()) or 1
    minimal = st.slider("Tampilkan garis dengan deal bersama minimal", 1,
                        int(sisi.deals.max()), 2)
    st.caption("Warna = klaster Louvain, ukuran = betweenness, bulat = SDR, kotak = SR, "
               "tebal garis = jumlah deal bersama.")
    ui.legenda([(f"Klaster {c}", warna[c]) for c in cluster])
    ui.draw_graph(
        [{"id": i, "color": warna[c], "size": 12 + 26 * b / maks, "shape": bentuk,
          "label": sales, "title": f"{peran} {sales} | klaster {c}"}
         for i, (c, b, bentuk, peran, sales) in nodes.items()],
        [{"source": "SDR " + r.sdr, "target": "SR " + r.sr, "width": 1 + r.deals / 3, "title": f"{r.deals} deal"}
         for r in sisi[sisi.deals >= minimal].itertuples()],
        directed=False, tinggi=680)
    st.subheader("Pasangan SDR–SR")
    ui.tabel(sisi[["sdr", "sr", "deals", "median_closing", "cluster_sdr", "cluster_sr"]].head(15))
    ui.show_cypher(q.GRAF, file="queries/sales_network.py")


{RANK: ranking, GRAF: graf}[tampilan]()
