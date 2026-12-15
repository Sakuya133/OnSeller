"""Customer & Produk (Willy)."""
import plotly.express as px
import streamlit as st

import components as ui
from db import baca
from queries import customer_product as q

st.set_page_config(page_title="Customer & Produk", layout="wide")
ui.judul("Customer & Produk", "Willy")
P1, P2 = "Pertanyaan 1: rekrut seller lokal", "Pertanyaan 2: pembayaran & cicilan"
tampilan = ui.pilih_tampilan([P1, P2], "tab_customer")


def rekrut():
    ui.pertanyaan("Kombinasi wilayah pelanggan dan kategori produk mana yang permintaannya tinggi "
                  "tetapi masih didominasi pasokan seller luar wilayah (cross-state) dengan beban "
                  "ongkir tinggi dan review lebih rendah dibanding transaksi lokal?",
                  "Perbandingan jalur pasokan lokal vs cross-state (State–Order–Product–Seller)")
    with ui.aman():
        df = baca(q.CROSS_STATE)
    ui.tabel(df, height="content")
    data = df.assign(kombinasi=df.wilayah_customer + " | " + df.kategori)
    fig = px.bar(data, x=["avg_review_cross_state", "avg_review_lokal"], y="kombinasi",
                 orientation="h", barmode="group", labels={"value": "Rata-rata review",
                 "variable": "", "kombinasi": "Wilayah | kategori"},
                 title="Review cross-state vs lokal", height=600)
    fig.update_yaxes(categoryorder="array", categoryarray=list(data.kombinasi)[::-1])
    ui.grafik(fig)
    ui.show_cypher(q.CROSS_STATE, file="queries/customer_product.py")


def pembayaran():
    ui.pertanyaan("Kombinasi wilayah pelanggan, kategori produk, dan metode pembayaran mana yang "
                  "nilai belanja rata-ratanya (AOV) paling tinggi beserta tenor cicilan dan "
                  "multi-payment-nya, serta metode mana yang paling sering memicu pembatalan?",
                  "Agregasi Order–PaymentMethod–Product (minimal 30 order per kombinasi)")
    with ui.aman():
        df = baca(q.PEMBAYARAN)
    ui.tabel(df, height="content")
    data = df.assign(kombinasi=df.wilayah_customer + " | " + df.kategori + " | " + df.metode_bayar)
    for fokus, kolom, judul in (("Top AOV & Cicilan", "avg_order_value",
                                 "Rata-rata nilai order (R$)"),
                                ("Top Risiko Batal", "persen_batal", "Risiko batal (%)")):
        bagian = data[data.fokus_temuan == fokus]
        fig = px.bar(bagian, x=kolom, y="kombinasi", orientation="h", text=kolom,
                     labels=ui.LABEL, title=judul, color_discrete_sequence=[ui.UNGU])
        fig.update_yaxes(categoryorder="array", categoryarray=list(bagian.kombinasi)[::-1])
        ui.grafik(fig)
    ui.show_cypher(q.PEMBAYARAN, file="queries/customer_product.py")


{P1: rekrut, P2: pembayaran}[tampilan]()
