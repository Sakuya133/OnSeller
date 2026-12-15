"""Graph Explorer & Skema: peta label, jejak per alur, dan relasi bebas (read-only)."""
import pandas as pd
import streamlit as st

import components as ui
from components import angka
from db import baca
from queries import explorer as q

st.set_page_config(page_title="Graph Explorer", layout="wide")
ui.judul("Graph Explorer & Skema Neo4j")
PETA, ALUR, BEBAS = "Peta skema", "Jelajah per alur", "Relasi bebas"
tampilan = st.radio("Tampilan", [PETA, ALUR, BEBAS], horizontal=True, label_visibility="collapsed")

INDUK = {"Lead", "SalesRep", "Location", "Channel"}
JENIS = ["Deal", "MQL", "SDR", "SR", "Seller", "Order", "Product", "Customer", "PaymentMethod",
         "Review", "Channel", "LandingPage", "City", "State", "Category", "BusinessSegment",
         "BehaviourProfile", "BusinessType", "LeadType", "Lead", "SalesRep", "Location",
         "Paid", "Organic"]
WARNA_JENIS = {j: ui.WARNA[i % len(ui.WARNA)] for i, j in enumerate(JENIS)}
# Posisi tetap di peta skema: marketing di kiri, tim sales di atas, penjualan di kanan.
POSISI = {
    "SalesRep": (-60, -300), "SDR": (-190, -200), "SR": (70, -200),
    "MQL": (-440, -130), "Lead": (-270, -100), "Deal": (-60, 0),
    "Paid": (-500, -10), "Organic": (-500, 90), "Channel": (-350, 40), "LandingPage": (-400, 220),
    "LeadType": (-240, 160), "BusinessSegment": (-150, 280), "BehaviourProfile": (20, 290),
    "BusinessType": (100, 160),
    "Seller": (150, 0), "Product": (260, -140), "Category": (260, -290), "Order": (380, 0),
    "Review": (450, -150), "PaymentMethod": (540, -10), "Customer": (480, 150),
    "City": (270, 180), "State": (220, 300), "Location": (390, 300),
}
# Properti yang dipakai sebagai nama node, dicoba berurutan.
KUNCI = ["name", "type", "code", "landing_page_id", "sdr_id", "sr_id", "payment_type", "score", "category",
         "seller_id", "customer_id", "product_id", "order_id", "mql_id"]


def nama_jenis(labels):
    """Satu nama per node: label yang paling spesifik."""
    for khusus in ("Deal", "MQL", "SDR", "SR", "City", "State", "Channel"):
        if khusus in labels:
            return khusus
    return sorted(labels)[0]


def hierarki(labels):
    """[Deal, Lead] -> ':Lead:Deal' (induk ditulis dulu)."""
    return ":" + ":".join(sorted(labels, key=lambda x: (x not in INDUK, x)))


def nama_node(jenis, prop):
    for k in KUNCI:
        if k in prop:
            if k == "score":
                return f"skor {prop[k]}"
            # ID acak 32 karakter cukup ditampilkan 8 huruf pertama; nama ditampilkan utuh.
            hex32 = k in ("seller_id", "customer_id", "product_id", "order_id", "mql_id")
            return str(prop[k])[:8] if hex32 else str(prop[k])
    return jenis


def gambar(df):
    """Gambar subgraf hasil query; klik node untuk melihat detailnya."""
    nodes, edges = {}, {}
    for r in df.itertuples():
        for id_, labels, prop in ((r.a_id, r.a_label, r.a_prop), (r.b_id, r.b_label, r.b_prop)):
            jenis = nama_jenis(labels)
            nodes[id_] = {"id": id_, "label": nama_node(jenis, prop), "color": WARNA_JENIS[jenis],
                          "size": 16, "title": hierarki(labels), "jenis": jenis,
                          "labels": labels, "prop": prop}
        edges[(r.a_id, r.tipe, r.b_id)] = {"source": r.a_id, "target": r.b_id, "title": r.tipe,
                                           "label": r.tipe if len(df) <= 60 else ""}
    ui.kpi_row([("Node tampil", len(nodes)), ("Relasi tampil", len(edges))])
    ui.legenda([(j, WARNA_JENIS[j]) for j in sorted({n["jenis"] for n in nodes.values()})])
    klik = ui.draw_graph(list(nodes.values()), list(edges.values()))
    if klik not in nodes:
        st.caption("Klik sebuah node untuk melihat label, properti, dan hubungannya.")
        return
    n = nodes[klik]
    with st.container(border=True):
        st.markdown(f"**{hierarki(n['labels'])}** · {n['label']}")
        kiri, kanan = st.columns(2)
        with kiri:
            ui.tabel(pd.DataFrame({"properti": list(n["prop"]),
                                   "nilai": [str(v) for v in n["prop"].values()]}))
        with kanan:
            ui.tabel(pd.DataFrame(
                [{"relasi": tipe, "arah": "ke" if a == klik else "dari",
                  "node": nodes[b if a == klik else a]["label"]}
                 for a, tipe, b in edges if klik in (a, b)]))


def peta_skema():
    ui.pertanyaan("Label node dan relasi apa saja yang ada di graf, dan bagaimana hubungannya?",
                  "Introspeksi skema Neo4j",
                  "- Garis putus-putus = hierarki label (mis. `:Deal` adalah bagian dari `:Lead`).\n"
                  "- Klik sebuah label untuk melihat jumlah node, atribut, dan relasinya.")
    with ui.aman():
        pola = baca(q.POLA)
        label = baca(q.JUMLAH_LABEL)
        prop = baca(q.PROPERTI)
        prop_rel = baca(q.PROPERTI_RELASI)
    semua_label = {x for labels in label.label for x in labels}
    ui.kpi_row([("Label node", len(semua_label)), ("Jenis relasi", pola.tipe.nunique()),
                ("Jenis atribut", len(set(prop.properti) | set(prop_rel.properti))),
                ("Node", angka(label.jumlah.sum())), ("Relasi", angka(pola.jumlah.sum()))])

    # Hierarki: label anak -> label induk.
    anak = {}
    for labels in label.label:
        if len(labels) > 1:
            induk = next(x for x in labels if x in INDUK)
            anak.update({x: induk for x in labels if x != induk})
    agregat = (pola.assign(a=pola.asal.map(nama_jenis), b=pola.tujuan.map(nama_jenis))
               .groupby(["a", "tipe", "b"]).jumlah.sum().reset_index())
    nama = sorted(set(agregat.a) | set(agregat.b) | set(anak) | set(anak.values()))
    baru = [x for x in nama if x not in POSISI]  # label tambahan ditaruh berderet di bawah
    posisi = POSISI | {x: (-500 + 130 * i, 400) for i, x in enumerate(baru)}
    nodes = [{"id": x, "color": WARNA_JENIS.get(x, ui.WARNA[9]), "size": 22, "font": {"size": 19},
              "x": posisi[x][0], "y": posisi[x][1]} for x in nama]
    edges = [{"source": r.a, "target": r.b, "label": r.tipe, "title": f"{angka(r.jumlah)} relasi",
              "font": {"size": 12}} for r in agregat.itertuples()]
    edges += [{"source": a, "target": b, "dashes": True, "title": f"{a} adalah bagian dari {b}"}
              for a, b in anak.items()]
    klik = ui.draw_graph(nodes, edges, tinggi=700, fisika=False)

    pilih = klik if klik in nama else "Deal"

    def termasuk(labels):
        return pilih in labels or nama_jenis(labels) == pilih

    milik = label[label.label.map(termasuk)]
    atribut = sorted({p for labels, p in zip(prop.label, prop.properti) if termasuk(labels)})
    keluar = pola[pola.asal.map(termasuk)]
    masuk = pola[pola.tujuan.map(termasuk)]
    with st.container(border=True):
        st.markdown(f"#### Inspektor node: {pilih}")
        st.markdown("**Label hierarki:** " + ", ".join(f"`{hierarki(x)}`" for x in milik.label)
                    + f"  ·  **Jumlah node:** {angka(milik.jumlah.sum())}")
        st.markdown("**Atribut:** " + (", ".join(f"`{x}`" for x in atribut) or "-"))
        kiri, kanan = st.columns(2)
        for kolom, judul, df, ujung, nama_kolom in ((kiri, "Relasi keluar", keluar, "tujuan", "ke"),
                                                    (kanan, "Relasi masuk", masuk, "asal", "dari")):
            with kolom:
                st.markdown(f"**{judul}**")
                if df.empty:
                    st.caption("Tidak ada.")
                else:
                    ui.tabel(df.assign(**{nama_kolom: df[ujung].map(nama_jenis)})
                             .groupby(["tipe", nama_kolom]).jumlah.sum().reset_index()
                             .rename(columns={"tipe": "relasi"}))
    ui.show_cypher(q.POLA, q.JUMLAH_LABEL, q.PROPERTI, q.PROPERTI_RELASI,
                   file="queries/explorer.py")


def jelajah():
    ui.pertanyaan("Bagaimana sebuah lead terhubung sampai ke penjualan?",
                  "Traversal Cypher per bagian alur")
    bagian = st.radio("Bagian alur", [*q.ALUR, "Ujung ke ujung"], horizontal=True)
    jumlah = st.sidebar.slider("Jumlah contoh deal", 1, 6, 1 if bagian == "Ujung ke ujung" else 3)
    nama = list(q.ALUR) if bagian == "Ujung ke ujung" else [bagian]
    with ui.aman():
        deal = baca(q.CONTOH_DEAL, {"jumlah": jumlah}).mql_id.tolist()
        df = pd.concat([baca(q.ALUR[x], {"deal": deal}) for x in nama], ignore_index=True)
    gambar(df)
    ui.show_cypher(q.CONTOH_DEAL, *[q.ALUR[x] for x in nama],
                   params={"jumlah": jumlah, "deal": deal}, file="queries/explorer.py")


def bebas():
    ui.pertanyaan("Bagaimana bentuk data untuk satu jenis relasi tertentu?",
                  "Traversal Cypher dengan LIMIT")
    with ui.aman():
        tipe = baca(q.TIPE_RELASI).relationshipType.tolist()
        label = baca(q.LABEL).label.tolist()
    awal = tipe.index("COLLABORATED_WITH") if "COLLABORATED_WITH" in tipe else 0
    params = {"tipe": st.sidebar.selectbox("Tipe relasi", tipe, index=awal),
              "label": st.sidebar.selectbox("Label node", [""] + label,
                                            format_func=lambda x: x or "(semua)"),
              "batas": st.sidebar.slider("Jumlah relasi (LIMIT)", 5, 150, 40, 5)}
    with ui.aman():
        df = baca(q.SUBGRAF, params)
    if df.empty:
        st.warning("Tidak ada relasi untuk kombinasi itu.")
        return
    gambar(df)
    ui.show_cypher(q.SUBGRAF, params=params, file="queries/explorer.py")


{PETA: peta_skema, ALUR: jelajah, BEBAS: bebas}[tampilan]()
