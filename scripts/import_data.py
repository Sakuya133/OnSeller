"""Muat CSV Olist (folder data/) ke Neo4j mengikuti schema kelompok.

Aman dijalankan ulang (semua pakai MERGE).  Jalankan:  python scripts/import_data.py
"""
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable

ROOT = Path(__file__).resolve().parent.parent
BATCH = 5000
BERKAS = [
    "olist_marketing_qualified_leads_dataset", "olist_closed_deals_dataset",
    "olist_sellers_dataset", "olist_products_dataset", "product_category_name_translation",
    "olist_orders_dataset", "olist_customers_dataset", "olist_order_items_dataset",
    "olist_order_payments_dataset", "olist_order_reviews_dataset",
]

# Pengelompokan origin menjadi channel berbayar / organik (keputusan kelompok, boleh diubah).
PAID = {"paid_search", "display", "other_publicities"}
ORGANIC = {"organic_search", "social", "email", "referral", "direct_traffic"}


def baca(nama):
    """Baca CSV sebagai teks; sel kosong menjadi None."""
    df = pd.read_csv(ROOT / "data" / f"{nama}.csv", dtype=str)
    return df.astype(object).where(df.notna(), None)


def muat(driver, judul, df, cypher):
    """Kirim baris per batch ke query UNWIND."""
    rows = df.to_dict("records")
    for i in range(0, len(rows), BATCH):
        driver.execute_query("UNWIND $rows AS r " + cypher, rows=rows[i:i + BATCH])
    print(f"{judul:25} {len(rows):>7} baris")


def main():
    hilang = [f"{n}.csv" for n in BERKAS if not (ROOT / "data" / f"{n}.csv").exists()]
    if hilang:
        sys.exit("File CSV berikut belum ada di folder data/:\n  " + "\n  ".join(hilang))
    load_dotenv(ROOT / ".env")
    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        auth=(os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "")))
    driver.verify_connectivity()

    # Buang node contoh schema (ID palsu seperti MQL-001, S-001).
    driver.execute_query(
        "MATCH (n) WHERE n.mql_id IN ['MQL-001','MQL-002'] OR n.seller_id = 'S-001' "
        "OR n.product_id = 'P-001' OR n.order_id = 'O-001' OR n.review_id = 'R-001' "
        "DETACH DELETE n")

    for label, prop in [("Lead", "mql_id"), ("Seller", "seller_id"), ("Order", "order_id"),
                        ("Product", "product_id"), ("Customer", "customer_id"),
                        ("Review", "review_id"), ("LandingPage", "landing_page_id"),
                        ("Category", "name"), ("State", "name")]:
        driver.execute_query(f"CREATE CONSTRAINT {label.lower()}_{prop} IF NOT EXISTS "
                             f"FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE")
    for label, props in [("City", "n.name, n.state"), ("Payment", "n.order_id, n.seq"),
                         ("SalesRep", "n.sdr_id"), ("SalesRep", "n.sr_id")]:
        nama = f"{label}_{props}".replace("n.", "").replace(", ", "_").lower()
        driver.execute_query(f"CREATE INDEX {nama} IF NOT EXISTS FOR (n:{label}) ON ({props})")

    # ---------- Funnel marketing ----------
    mql = baca("olist_marketing_qualified_leads_dataset")
    deals = baca("olist_closed_deals_dataset")
    mql["origin"] = mql.origin.fillna("unknown")
    mql["lp"] = "LP-" + mql.landing_page_id.str[:6]
    mql["jenis"] = mql.origin.map(
        lambda o: "Paid" if o in PAID else "Organic" if o in ORGANIC else "")
    mql["is_deal"] = mql.mql_id.isin(set(deals.mql_id))

    muat(driver, "Lead", mql, """
        MERGE (l:Lead {mql_id: r.mql_id})
        SET l.first_contact_date = date(r.first_contact_date)
        FOREACH (_ IN CASE WHEN r.is_deal THEN [1] ELSE [] END | SET l:Deal)
        FOREACH (_ IN CASE WHEN r.is_deal THEN [] ELSE [1] END | SET l:MQL)
        MERGE (c:Channel {name: r.origin})
        FOREACH (_ IN CASE WHEN r.jenis = 'Paid' THEN [1] ELSE [] END | SET c:Paid)
        FOREACH (_ IN CASE WHEN r.jenis = 'Organic' THEN [1] ELSE [] END | SET c:Organic)
        MERGE (p:LandingPage {landing_page_id: r.lp})
        MERGE (l)-[:CAME_FROM]->(c)
        MERGE (l)-[:LANDED_ON]->(p)""")

    deals["sdr"] = "SDR-" + deals.sdr_id.str[:6]
    deals["sr"] = "SR-" + deals.sr_id.str[:6]
    deals["revenue"] = deals.declared_monthly_revenue.fillna("0").astype(float).astype(int)
    deals["lead_type"] = deals.lead_type.fillna("unknown")
    deals["segment"] = deals.business_segment.fillna("unknown")
    deals["tipe"] = deals.business_type.fillna("unknown")
    # Satu lead bisa punya lebih dari satu profil, misalnya "cat, wolf".
    deals["profiles"] = deals.lead_behaviour_profile.fillna("unknown").str.split(", ")

    muat(driver, "Deal", deals, """
        MATCH (d:Deal {mql_id: r.mql_id})
        SET d.won_date = date(left(r.won_date, 10)),
            d.lead_type = r.lead_type,
            d.declared_monthly_revenue = r.revenue
        // Menang sebelum kontak pertama itu mustahil: kosongkan supaya tidak ikut rata-rata.
        WITH d, r, duration.inDays(d.first_contact_date, d.won_date).days AS hari
        SET d.closing_days = CASE WHEN hari >= 0 THEN hari END
        MERGE (sdr:SalesRep:SDR {sdr_id: r.sdr})
        MERGE (sr:SalesRep:SR {sr_id: r.sr})
        MERGE (d)-[:QUALIFIED_BY]->(sdr)
        MERGE (d)-[c:CLOSED_BY]->(sr)
        SET c.won_date = d.won_date, c.closing_days = d.closing_days
        MERGE (seg:BusinessSegment {name: r.segment})
        MERGE (d)-[:IN_SEGMENT]->(seg)
        MERGE (bt:BusinessType {name: r.tipe})
        MERGE (d)-[:HAS_TYPE]->(bt)
        MERGE (lt:LeadType {name: r.lead_type})
        MERGE (d)-[:HAS_LEAD_TYPE]->(lt)
        FOREACH (nama IN r.profiles |
            MERGE (bp:BehaviourProfile {name: nama})
            MERGE (d)-[:HAS_PROFILE]->(bp))
        MERGE (s:Seller {seller_id: r.seller_id})
        MERGE (d)-[:BECAME]->(s)""")

    # ---------- E-commerce ----------
    muat(driver, "Seller", baca("olist_sellers_dataset"), """
        MERGE (s:Seller {seller_id: r.seller_id})
        MERGE (st:Location:State {name: r.seller_state})
        MERGE (c:Location:City {name: r.seller_city, state: r.seller_state})
        MERGE (c)-[:IN_STATE]->(st)
        MERGE (s)-[:LOCATED_IN]->(c)""")

    products = baca("olist_products_dataset")
    terjemahan = baca("product_category_name_translation")
    inggris = dict(zip(terjemahan.iloc[:, 0], terjemahan.iloc[:, 1]))
    products["category"] = products.product_category_name.map(
        lambda k: inggris.get(k, k) or "unknown")
    products["weight"] = products.product_weight_g.fillna("0").astype(float).astype(int)
    muat(driver, "Product", products[["product_id", "category", "weight"]], """
        MERGE (p:Product {product_id: r.product_id})
        SET p.category = r.category, p.weight_g = r.weight
        MERGE (k:Category {name: r.category})
        MERGE (p)-[:IN_CATEGORY]->(k)""")

    # customer_unique_id = orangnya; customer_id berbeda untuk tiap order.
    orders = baca("olist_orders_dataset").merge(baca("olist_customers_dataset"), on="customer_id")
    orders = orders.astype(object).where(orders.notna(), None)
    muat(driver, "Order + Customer", orders, """
        MERGE (o:Order {order_id: r.order_id})
        SET o.status = r.order_status,
            o.purchase_date = date(left(r.order_purchase_timestamp, 10)),
            o.delivered_carrier_date = date(left(r.order_delivered_carrier_date, 10)),
            o.delivered_customer_date = date(left(r.order_delivered_customer_date, 10)),
            o.estimated_delivery_date = date(left(r.order_estimated_delivery_date, 10))
        MERGE (cu:Customer {customer_id: r.customer_unique_id})
        MERGE (cu)-[:PLACED]->(o)
        MERGE (st:Location:State {name: r.customer_state})
        MERGE (c:Location:City {name: r.customer_city, state: r.customer_state})
        MERGE (c)-[:IN_STATE]->(st)
        MERGE (cu)-[:LOCATED_IN]->(c)
        // Satu customer bisa pindah kota, jadi alamat kirim dicatat per order.
        MERGE (o)-[:SHIPPED_TO]->(c)""")

    muat(driver, "Order item", baca("olist_order_items_dataset"), """
        MATCH (o:Order {order_id: r.order_id}), (p:Product {product_id: r.product_id}),
              (s:Seller {seller_id: r.seller_id})
        MERGE (o)-[c:CONTAINS {item_id: toInteger(r.order_item_id)}]->(p)
        SET c.price = toFloat(r.price), c.freight_value = toFloat(r.freight_value),
            c.seller_id = r.seller_id
        MERGE (o)-[f:FULFILLED_BY]->(s)
        SET f.shipping_limit_date = date(left(r.shipping_limit_date, 10))
        MERGE (s)-[:SELLS]->(p)""")

    muat(driver, "Payment", baca("olist_order_payments_dataset"), """
        MATCH (o:Order {order_id: r.order_id})
        MERGE (pay:Payment {order_id: r.order_id, seq: toInteger(r.payment_sequential)})
        SET pay.payment_type = r.payment_type,
            pay.installments = toInteger(r.payment_installments),
            pay.payment_value = toFloat(r.payment_value)
        MERGE (o)-[:PAID_WITH]->(pay)""")

    muat(driver, "Review", baca("olist_order_reviews_dataset")[["review_id", "order_id", "review_score"]], """
        MATCH (o:Order {order_id: r.order_id})
        MERGE (rv:Review {review_id: r.review_id})
        SET rv.score = toInteger(r.review_score)
        MERGE (o)-[:HAS_REVIEW]->(rv)""")

    driver.close()
    print("Selesai. Lanjutkan: python scripts/build_derived.py")


if __name__ == "__main__":
    try:
        main()
    except ServiceUnavailable:
        sys.exit("Neo4j tidak bisa dihubungi. Sudah di-Start? Cek NEO4J_URI di .env.")
    except AuthError:
        sys.exit("Login ditolak. Cek NEO4J_USER dan NEO4J_PASSWORD di .env.")
