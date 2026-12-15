"""Simulasi Lead Routing (Gusde)."""
import threading

import plotly.express as px
import streamlit as st

import components as ui
from components import angka
from db import baca, run_query
from queries import lead_routing as q

st.set_page_config(page_title="Lead Routing", layout="wide")
ui.judul("Simulasi Lead Routing", "Gusde")
ui.pertanyaan(
    "Untuk lead baru dengan origin, segmen bisnis, tipe bisnis, dan profil perilaku tertentu, "
    "pasangan SDR–SR mana yang paling cocok berdasarkan kemiripan dengan deal sukses, pengalaman "
    "pasangan, dan median hari closing?",
    "GDS Node Similarity (Jaccard), filtered",
    "1. Lead baru dibuat sementara (`:TempLead`) dan disambungkan ke node fiturnya.\n"
    "2. 30 deal paling mirip diambil dengan Jaccard.\n"
    "3. Skor = Σ kemiripan × (1 + ln(1 + deals)) ÷ (1 + median hari ÷ 30).\n"
    "4. Proyeksi dan node sementara selalu dihapus lagi.")

CONTOH = {"segmen": "home_decor", "profil": "cat", "tipe": "reseller", "channel": "organic_search"}


@st.cache_resource
def kunci():
    """Nama TempLead dan proyeksi dipakai bersama, jadi permintaan dilayani bergantian."""
    return threading.Lock()


def bersihkan():
    for langkah in q.BERSIHKAN:
        run_query(langkah, write=True)


def rekomendasi(fitur):
    with kunci():
        bersihkan()  # sisa proses yang terputus
        try:
            run_query(q.BUAT_TEMPLEAD, fitur, write=True)
            for langkah in q.PROYEKSI:
                run_query(langkah)
            return run_query(q.REKOMENDASI)
        finally:
            bersihkan()


def isi(nilai):
    """Isi form sekaligus jalankan (tombol contoh dan kosongkan)."""
    for nama, v in nilai.items():
        st.session_state[f"lead_{nama}"] = v
    st.session_state.fitur = dict(nilai)


with ui.aman():
    opsi = baca(q.OPSI).to_dict("records")[0]

a, b, _ = st.columns([1, 1, 4])
a.button("Isi contoh", on_click=isi, args=(CONTOH,))
b.button("Kosongkan", on_click=isi, args=(dict.fromkeys(CONTOH),))

with st.form("lead"):
    kolom = st.columns(4)
    isian = {nama: k.selectbox(label, opsi[nama], index=None, key=f"lead_{nama}",
                               placeholder="(tidak diisi)")
             for k, (nama, label) in zip(kolom, [("channel", "Origin / channel"),
                                                  ("segmen", "Segmen bisnis"),
                                                  ("profil", "Profil perilaku"),
                                                  ("tipe", "Tipe bisnis")])}
    if st.form_submit_button("Cari pasangan sales", type="primary"):
        st.session_state.fitur = isian

fitur = st.session_state.get("fitur")
if not fitur or not any(fitur.values()):
    st.info("Isi atribut lead baru lalu tekan **Cari pasangan sales**, atau tekan **Isi contoh**.")
else:
    with ui.aman(), st.spinner("Menghitung Node Similarity..."):
        df = rekomendasi({nama: fitur.get(nama) for nama in CONTOH})
    if df.empty:
        st.warning("Tidak ada deal historis yang cukup mirip (similarity minimal 0,1).")
    else:
        t = df.iloc[0]
        st.success(f"Pasangan optimal: **SDR {t.sdr} → SR {t.sr}**")
        ui.kpi_row([("Skor rekomendasi", angka(t.skor_rekomendasi, 3)),
                    ("Deal mirip", angka(t.deal_mirip)),
                    ("Total deal pasangan", angka(t.total_deal_pasangan)),
                    ("Median hari pasangan", angka(t.median_hari_pasangan, 1))])
        st.subheader("Top 5 pasangan SDR–SR")
        ui.tabel(df)
        data = df.assign(pasangan=df.sdr + " → " + df.sr)
        fig = px.bar(data, x="skor_rekomendasi", y="pasangan", orientation="h", labels=ui.LABEL,
                     text="skor_rekomendasi", color_discrete_sequence=[ui.UNGU],
                     hover_data=["deal_mirip", "total_similarity", "median_hari_mirip"],
                     title="Skor rekomendasi")
        fig.update_yaxes(categoryorder="array", categoryarray=list(data.pasangan)[::-1])
        ui.grafik(fig)

ui.show_cypher(q.BUAT_TEMPLEAD, *q.PROYEKSI, q.REKOMENDASI, *q.BERSIHKAN, params=fitur or CONTOH,
               file="queries/lead_routing.py")
