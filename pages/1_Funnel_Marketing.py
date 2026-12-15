"""Funnel Marketing (Nathanael)."""
from datetime import date

import plotly.express as px
import streamlit as st

import components as ui
from components import angka
from db import baca
from queries import funnel as q
from queries import ringkasan

st.set_page_config(page_title="Funnel & Landing Page", layout="wide")
ui.judul("Funnel Marketing & Audit Landing Page", "Nathanael")
P1, P2, AUDIT = ("Pertanyaan 1: kebocoran", "Pertanyaan 2: prioritas anggaran",
                 "Audit landing page & jejak")
tampilan = ui.pilih_tampilan([P1, P2, AUDIT], "tab_funnel")


def kebocoran():
    ui.pertanyaan("Kombinasi channel iklan dan landing page mana yang mengalami kebocoran paling "
                  "parah (pengunjung tinggi tetapi tingkat deal rendah atau waktu closing molor), "
                  "sehingga perlu segera diaudit atau didesain ulang?",
                  "Agregasi pola graf MQL–Channel–LandingPage–SR")
    with ui.aman():
        df = baca(q.KEBOCORAN)
    ui.tabel(df, height="content")
    data = df.assign(kombinasi=df.channel + " + " + df.landing_page.str[:8])
    fig = px.bar(data, x="conversion_rate_pct", y="kombinasi", orientation="h",
                 color="rekomendasi_kebijakan", text="conversion_rate_pct", labels=ui.LABEL,
                 hover_data=["total_mql", "total_deal", "avg_days_to_close"],
                 title="Conversion rate per kombinasi (15 terendah, minimal 50 MQL)")
    fig.update_yaxes(categoryorder="array", categoryarray=list(data.kombinasi)[::-1])
    ui.grafik(fig)
    ui.show_cypher(q.KEBOCORAN, file="queries/funnel.py")


def prioritas():
    ui.pertanyaan("Channel promosi mana yang seharusnya diprioritaskan anggarannya jika dinilai "
                  "dari gabungan conversion rate dan kecepatan closing, bukan hanya dari ramainya "
                  "pendaftar?",
                  "Skor efisiensi = 10 × conversion rate ÷ rata-rata hari closing")
    with ui.aman():
        df = baca(q.PRIORITAS)
    ui.tabel(df, height="content")
    fig = px.bar(df, x="channel", y="skor_efisiensi", color="kebijakan_anggaran",
                 text="skor_efisiensi", labels=ui.LABEL, title="Skor efisiensi per channel",
                 hover_data=["total_mql", "conversion_rate_pct", "avg_days_to_close"])
    fig.update_xaxes(categoryorder="array", categoryarray=list(df.channel))
    ui.grafik(fig)
    ui.show_cypher(q.PRIORITAS, file="queries/funnel.py")


def audit():
    with ui.aman():
        ui.filter_channel(baca(ringkasan.DAFTAR_CHANNEL).nama.tolist())
        rentang = baca(ringkasan.RENTANG_TANGGAL).iloc[0]
    awal, akhir = date.fromisoformat(rentang.awal), date.fromisoformat(rentang.akhir)
    tanggal = ui.rentang_tanggal("Tanggal kontak pertama", awal, akhir)
    params = {"awal": tanggal[0], "akhir": tanggal[1], "channel": ui.channel()}
    min_lead = st.sidebar.slider("Minimal MQL per landing page", 10, 300, 100, 10)
    batas = st.sidebar.slider("Jumlah sampel jejak", 5, 30, 10)
    ui.pertanyaan("Landing page mana yang paling laku dan paling sepi, bidang usaha apa yang "
                  "terlaris, dan bagaimana jejak lead sampai menjadi seller?",
                  "Traversal graf Channel–Lead–LandingPage–Deal–Seller–Order")
    kiri, kanan = st.columns([3, 2])
    with kiri:
        st.subheader("Performa landing page")
        sisi = st.radio("Urutkan", ["Paling laku", "Paling sepi (leaky)"], horizontal=True)
    p_lp = {**params, "min_lead": min_lead, "urut": "laku" if sisi == "Paling laku" else "sepi"}
    with ui.aman():
        lp = baca(q.AUDIT_LP, p_lp)
        segmen = baca(q.TOP_SEGMEN, params)
        jejak = baca(q.JEJAK, {**params, "batas": batas})
    with kiri:
        if lp.empty:
            st.info("Tidak ada landing page dengan MQL sebanyak itu. Turunkan batas di sidebar.")
        else:
            ui.tabel(lp)
    with kanan:
        st.subheader("Top 10 bidang usaha (closed deals)")
        fig = px.bar(segmen, x="deal", y="segmen", orientation="h", text="deal", labels=ui.LABEL,
                     color_discrete_sequence=[ui.UNGU])
        fig.update_yaxes(autorange="reversed")
        ui.grafik(fig)
    st.subheader("Sampel jejak konversi ujung ke ujung (MQL → Deal → Seller)")
    st.caption("Diurutkan dari seller dengan GMV terbesar.")
    if jejak.empty:
        st.info("Tidak ada deal pada filter ini.")
    else:
        ui.tabel(jejak.assign(profil=jejak.profil.str.join(", ")))
    if len(lp):
        u = lp.iloc[0]
        ui.interpretasi(
            f"Landing page **{u.landing_page}** (channel utama {u.channel_utama}) berada di urutan "
            f"pertama daftar *{sisi.lower()}*: {angka(u.deal)} deal dari {angka(u.mql)} MQL "
            f"({angka(u.konversi_persen, 2)}%).")
    ui.show_cypher(q.AUDIT_LP, q.TOP_SEGMEN, q.JEJAK, params={**p_lp, "batas": batas},
                   file="queries/funnel.py")


{P1: kebocoran, P2: prioritas, AUDIT: audit}[tampilan]()
