"""OnSeller: menu navigasi dan halaman Ringkasan Eksekutif (beranda)."""
from datetime import date
from pathlib import Path

import plotly.express as px
import streamlit as st

import components as ui
from components import angka
from db import baca
from queries import ringkasan as q

st.set_page_config(page_title="OnSeller", page_icon="📦", layout="wide")

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]


def insight_lonjakan(tren):
    """Bandingkan konversi sebelum dan sesudah bulan dengan lonjakan lead terbesar."""
    naik = tren.lead.diff()
    if len(tren) < 3 or not naik.max() > 0:
        return None
    i = int(naik.idxmax())
    sebelum, sesudah = tren.iloc[:i], tren.iloc[i:]
    k1 = 100 * sebelum.deal.sum() / sebelum.lead.sum()
    k2 = 100 * sesudah.deal.sum() / sesudah.lead.sum()
    tahun, bulan = tren.bulan.iloc[i].split("-")[:2]
    return (f"Lonjakan MQL terbesar mulai {BULAN[int(bulan) - 1]} {tahun}: konversi "
            f"{angka(k1, 1)}% sebelumnya menjadi {angka(k2, 1)}% sesudahnya.")


def kartu_insight(f, channel, profil):
    """Tiga temuan utama, dihitung dari data yang sedang difilter."""
    satu, dua, tiga = st.columns(3)
    rata = 100 * f["total_deal"] / f["total_lead"]

    besar = channel[(channel.lead >= max(30, 0.025 * f["total_lead"]))
                    & ~channel.channel.isin(["unknown", "other"])]
    # "Jauh di bawah" = konversi kurang dari 80% rata-rata.
    bocor = besar[besar.konversi_persen < 0.8 * rata].nsmallest(2, "konversi_persen")
    teks = " dan ".join(f"**{r.channel}** ({angka(r.konversi_persen, 2)}%)"
                        for r in bocor.itertuples())
    if len(channel) < 2:
        temuan = "Pilih lebih dari satu channel untuk membandingkan."
    elif teks:
        temuan = f"{teks} jauh di bawah rata-rata {angka(rata, 2)}%."
    else:
        temuan = "Tidak ada channel besar yang jauh di bawah rata-rata pada filter ini."
    satu.error(f"**Kebocoran funnel & channel**\n\n{temuan}")

    unknown = channel[channel.channel == "unknown"]
    dua.warning("**Blindspot atribusi marketing**\n\n"
                + (f"{angka(unknown.lead.iloc[0])} MQL berorigin *unknown* menghasilkan "
                   f"{angka(unknown.deal.iloc[0])} deal ({angka(unknown.konversi_persen.iloc[0], 2)}%). "
                   "Perbaiki pelacakan UTM." if len(unknown) else
                   "Channel *unknown* tidak termasuk dalam filter ini."))

    cukup = profil[profil.deal >= 20]
    tiga.info("**Bottleneck siklus closing**\n\n"
              + (f"Profil **{cukup.profil.iloc[-1]}** butuh rata-rata "
                 f"{angka(cukup.hari.iloc[-1], 1)} hari, dibanding **{cukup.profil.iloc[0]}** "
                 f"{angka(cukup.hari.iloc[0], 1)} hari." if len(cukup) > 1 else
                 "Data profil pada filter ini belum cukup untuk dibandingkan."))


def beranda():
    st.title("Ringkasan Eksekutif Akuisisi Seller")
    st.caption("Dari marketing lead sampai performa penjualan, di atas graph database Neo4j.")

    with ui.aman():
        rentang = baca(q.RENTANG_TANGGAL).iloc[0]
    awal, akhir = date.fromisoformat(rentang.awal), date.fromisoformat(rentang.akhir)
    pilih = ui.rentang_tanggal("Tanggal kontak pertama", awal, akhir)
    params = {"awal": pilih[0], "akhir": pilih[1], "channel": ui.channel()}

    with ui.aman():
        f = baca(q.KPI_FUNNEL, params).to_dict("records")[0]
        if not f["total_lead"]:
            st.warning("Tidak ada lead pada filter ini.")
            return
        gmv = baca(q.KPI_GMV, params).to_dict("records")[0]
        tren = baca(q.TREN_BULANAN, params)
        channel = baca(q.PER_CHANNEL, params)
        profil = baca(q.PROFIL_CLOSING, params)

    lead, deal = f["total_lead"], f["total_deal"]
    konversi = 100 * deal / lead
    ui.kpi_row([
        ("Total MQL masuk", angka(lead), f"{pilih[0]:%d/%m/%Y} – {pilih[1]:%d/%m/%Y}"),
        ("Closed deals (seller)", angka(deal), f"{f['segmen_aktif']} segmen bisnis"),
        ("Conversion rate", f"{angka(konversi, 2)}%", f"{angka(lead - deal)} MQL belum terkonversi"),
        ("Hari closing (median / rata-rata)",
         f"{angka(f['median_closing'])} / {angka(f['rata_closing'], 1)}" if deal else "-",
         f"terlama {angka(f['maks_closing'])} hari" if deal else None),
    ])
    ui.kpi_row([
        ("Seller funnel sudah berjualan", angka(f["seller_aktif"]), f"dari {angka(deal)} deal"),
        ("GMV marketplace (delivered)", f"R$ {angka(gmv['gmv_total'])}", "semua seller & tanggal"),
        ("GMV dari seller funnel", f"R$ {angka(gmv['gmv_funnel'])}",
         f"{angka(100 * gmv['gmv_funnel'] / gmv['gmv_total'], 1)}% dari GMV marketplace"),
    ])
    kartu_insight(f, channel, profil)

    kiri, kanan = st.columns([3, 2])
    with kiri:
        st.subheader("Tren MQL vs closed deals bulanan")
        st.caption(insight_lonjakan(tren) or "Jumlah per bulan kontak pertama.")
        data = tren.rename(columns={"lead": "MQL", "deal": "Closed deal"})
        ui.grafik(px.bar(data, x="bulan", y=["MQL", "Closed deal"], barmode="group",
                         color_discrete_sequence=["#C7D2FE", ui.UNGU],
                         labels={"bulan": "Bulan", "value": "Jumlah", "variable": ""}))
    with kanan:
        st.subheader("Conversion rate per channel")
        st.caption(f"Hijau = di atas rata-rata {angka(konversi, 2)}%, merah = di bawahnya.")
        data = channel.sort_values("konversi_persen")
        data["posisi"] = data.konversi_persen.map(
            lambda k: "atas" if k >= round(konversi, 2) else "bawah")
        fig = px.bar(data, x="konversi_persen", y="channel", orientation="h", color="posisi",
                     color_discrete_map={"atas": ui.HIJAU, "bawah": ui.MERAH},
                     hover_data=["lead", "deal"], text="konversi_persen", labels=ui.LABEL)
        fig.update_traces(texttemplate="%{x:.2f}%")
        fig.update_layout(showlegend=False)
        fig.update_yaxes(categoryorder="array", categoryarray=list(data.channel))
        ui.grafik(fig)

    with st.expander("Tabel konversi per channel"):
        ui.tabel(channel)

    st.subheader("Jelajahi analisis")
    for kolom, (judul_grup, halaman) in zip(st.columns(len(HALAMAN)), HALAMAN.items()):
        with kolom.container(border=True):
            st.markdown(f"**{judul_grup}**")
            for p in halaman:
                if p.title != "Ringkasan Eksekutif":
                    st.page_link(p)

    ui.show_cypher(q.KPI_FUNNEL, q.KPI_GMV, q.TREN_BULANAN, q.PER_CHANNEL, q.PROFIL_CLOSING,
                   params=params, file="queries/ringkasan.py")


HALAMAN = {
    "Analitik Bisnis": [
        st.Page(beranda, title="Ringkasan Eksekutif", icon="📊", default=True),
        st.Page("pages/1_Funnel_Marketing.py", title="Funnel & Landing Page", icon="📣"),
        st.Page("pages/2_Jaringan_Sales.py", title="Jaringan Sales (SDR–SR)", icon="🕸️"),
        st.Page("pages/4_Performa_Seller.py", title="Performa Seller", icon="🏪"),
        st.Page("pages/5_Customer_Produk.py", title="Customer & Produk", icon="🛒"),
    ],
    "Graph & Penalaran": [
        st.Page("pages/6_Graph_Explorer.py", title="Graph Explorer & Skema", icon="🔎"),
        st.Page("pages/7_Katalog_Query.py", title="Katalog Query & Insight", icon="📚"),
        st.Page("pages/3_Lead_Routing.py", title="Simulasi Lead Routing", icon="🧭"),
    ],
}
BERFILTER_CHANNEL = {"Ringkasan Eksekutif"}

# Nilai filter channel dan form lead dipertahankan saat pindah halaman.
for kunci in list(st.session_state):
    if kunci == "channel" or str(kunci).startswith("lead_"):
        st.session_state[kunci] = st.session_state[kunci]

st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")
halaman = st.navigation(HALAMAN)
ui.gaya_global()
status = ui.cek_database()
if halaman.title in BERFILTER_CHANNEL:
    with ui.aman():
        ui.filter_channel(baca(q.DAFTAR_CHANNEL).nama.tolist())
halaman.run()
ui.kotak_status(status)
