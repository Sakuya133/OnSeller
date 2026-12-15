"""Katalog Query & Insight: semua pertanyaan bisnis di satu tempat."""
import pandas as pd
import streamlit as st

import components as ui
from db import baca
from queries.katalog import KATALOG

st.set_page_config(page_title="Katalog Query", layout="wide")
ui.judul("Katalog Query & Insight")
st.markdown("Semua pertanyaan bisnis beserta teknik dan query-nya. Saat demo: edit file query, "
            "simpan, lalu tekan **Jalankan query** lagi.")
ui.tabel(pd.DataFrame(KATALOG)[["anggota", "judul", "teknik"]])

for i, item in enumerate(KATALOG):
    with st.container(border=True):
        st.markdown(f"#### {item['anggota']} · {item['judul']}")
        st.markdown(item["pertanyaan"])
        st.caption(f"Teknik: {item['teknik']} · File: `{item['file']}`")
        kiri, kanan = st.columns([1, 3])
        if kiri.button("Buka visualisasi ➡️", key=f"buka_{i}"):
            st.session_state.buka_tab = item.get("tab", 0)
            st.switch_page(item["halaman"])
        # Query GDS terdiri dari beberapa langkah, jadi hanya dijalankan di halaman visualnya.
        if "params" in item and kanan.button("Jalankan query", key=f"jalan_{i}"):
            with ui.aman():
                df = baca(item["query"][0], item["params"])
            if df.empty:
                st.warning("Tidak ada hasil.")
            else:
                st.success(item["insight"](next(df.itertuples())))
                ui.tabel(df.head(15))
        ui.show_cypher(*item["query"], params=item.get("params"), file=item["file"])
