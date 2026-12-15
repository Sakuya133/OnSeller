"""Performa Seller (Rennard)."""
import plotly.express as px
import streamlit as st

import components as ui
from db import baca
from queries import seller_performance as q

st.set_page_config(page_title="Performa Seller", layout="wide")
ui.judul("Performa Seller", "Rennard")
P1, P2 = "Pertanyaan 1: seller bermasalah", "Pertanyaan 2: segmen & tipe lead"
tampilan = ui.pilih_tampilan([P1, P2], "tab_seller")


def bermasalah():
    ui.pertanyaan("Seller mana dengan GMV tinggi pada pesanan delivered yang rata-rata skor "
                  "review-nya ≤ 3, dan seberapa besar rasio ongkir terhadap harga produk pada "
                  "transaksi mereka?",
                  "Agregasi graf Order–Seller–Review (skor dirata-rata per order)")
    with ui.aman():
        df = baca(q.SELLER_BERMASALAH)
    ui.tabel(df, height="content")
    data = df.assign(seller=df.seller_id.str[:8])
    fig = px.bar(data, x="seller", y="total_gmv", color="rasio_ongkir_persen", labels=ui.LABEL,
                 hover_data=["total_order", "avg_review"], title="GMV seller ber-review rendah",
                 color_continuous_scale=ui.SKALA)
    fig.update_xaxes(type="category")
    ui.grafik(fig)
    ui.show_cypher(q.SELLER_BERMASALAH, file="queries/seller_performance.py")


def segmen():
    ui.pertanyaan("Segmen bisnis dan tipe lead mana yang memiliki waktu closing tercepat "
                  "sekaligus tingkat aktivasi dan performa jualan terbaik (GMV dan review tinggi), "
                  "dibandingkan segmen dengan proporsi seller pasif tertinggi?",
                  "Traversal Segment–Deal–Seller–Order (minimal 5 closing per kelompok)")
    with ui.aman():
        df = baca(q.SEGMEN)
    ui.tabel(df, height=565)
    data = df.assign(kelompok=df.segmen + " | " + df.lead_type)
    fig = px.scatter(data, x="avg_hari_closing", y="persen_aktif", size="total_closing",
                     color="avg_review", hover_name="kelompok", labels=ui.LABEL,
                     hover_data=["total_gmv", "seller_aktif"],
                     title="Kecepatan closing vs aktivasi (ukuran = jumlah closing)",
                     color_continuous_scale=ui.SKALA)
    ui.grafik(fig)
    ui.show_cypher(q.SEGMEN, file="queries/seller_performance.py")


{P1: bermasalah, P2: segmen}[tampilan]()
