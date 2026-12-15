"""Fase 0: cek koneksi, versi Neo4j/GDS, dan schema database (read-only).

Jalankan dari folder proyek:  python scripts/check_db.py
"""
import os
import sys

from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, Neo4jError, ServiceUnavailable

# Schema lengkap setelah import_data.py + build_derived.py.
LABEL_HARAPAN = {
    "Lead", "MQL", "Deal", "Channel", "Paid", "Organic", "LandingPage",
    "SalesRep", "SDR", "SR", "Seller", "Order", "Product", "Category",
    "Customer", "Payment", "Review", "Location", "City", "State",
    "BusinessSegment", "BehaviourProfile", "BusinessType", "LeadType",
}
RELASI_HARAPAN = {
    "CAME_FROM", "LANDED_ON", "QUALIFIED_BY", "CLOSED_BY", "BECAME", "IN_SEGMENT",
    "HAS_PROFILE", "HAS_TYPE", "HAS_LEAD_TYPE", "SELLS", "PLACED", "CONTAINS",
    "FULFILLED_BY", "SHIPPED_TO", "PAID_WITH", "HAS_REVIEW", "IN_CATEGORY",
    "LOCATED_IN", "IN_STATE", "COLLABORATED_WITH",
}
# Jumlah node dari dataset Olist. Lead = semua MQL; label :MQL hanya yang belum jadi deal.
JUMLAH_HARAPAN = {"Lead": 8000, "Deal": 842, "SDR": 32, "SR": 22, "LandingPage": 495,
                  "Order": 99441, "Product": 32951, "Customer": 96096}


def judul(teks):
    print(f"\n=== {teks} ===")


def main():
    load_dotenv()
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    auth = (os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", ""))

    with GraphDatabase.driver(uri, auth=auth) as driver:
        def q(cypher):
            return [r.data() for r in driver.execute_query(cypher, routing_="r").records]

        driver.verify_connectivity()

        judul("Versi")
        for r in q("CALL dbms.components() YIELD name, versions, edition "
                   "RETURN name, versions[0] AS versi, edition"):
            print(f"{r['name']} {r['versi']} ({r['edition']})")
        try:
            print("GDS", q("RETURN gds.version() AS v")[0]["v"])
        except Neo4jError as e:
            print("GDS TIDAK TERPASANG:", e.message)

        judul("Jumlah node per kombinasi label")
        for r in q("MATCH (n) RETURN labels(n) AS label, count(*) AS n ORDER BY n DESC"):
            print(f"{':'.join(r['label']) or '(tanpa label)':30} {r['n']:>8}")

        judul("Pola relasi: (asal)-[TIPE]->(tujuan)")
        for r in q("MATCH (a)-[r]->(b) RETURN labels(a) AS a, type(r) AS t, "
                   "labels(b) AS b, count(*) AS n ORDER BY t, n DESC"):
            print(f"({':'.join(r['a'])})-[:{r['t']}]->({':'.join(r['b'])})  {r['n']}")

        judul("Properti node")
        for r in q("CALL db.schema.nodeTypeProperties() "
                   "YIELD nodeLabels, propertyName, propertyTypes "
                   "RETURN nodeLabels, propertyName, propertyTypes ORDER BY nodeLabels, propertyName"):
            print(f"{':'.join(r['nodeLabels']):20} {r['propertyName']}  {r['propertyTypes']}")

        judul("Properti relasi")
        for r in q("CALL db.schema.relTypeProperties() "
                   "YIELD relType, propertyName, propertyTypes "
                   "RETURN relType, propertyName, propertyTypes ORDER BY relType"):
            print(r["relType"], r["propertyName"], r["propertyTypes"])

        labels = [r["label"] for r in q("CALL db.labels() YIELD label RETURN label")]
        rels = [r["relationshipType"] for r in
                q("CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType")]

        judul("Sampel satu node per label")
        for label in sorted(labels):
            aman = label.replace("`", "``")  # nama label berasal dari database
            sampel = q(f"MATCH (n:`{aman}`) RETURN properties(n) AS p LIMIT 1")
            print(f"{label}: {sampel[0]['p'] if sampel else '-'}")

        judul("db.schema.visualization()")
        vis = driver.execute_query("CALL db.schema.visualization()", routing_="r").records[0]
        for rel in vis["relationships"]:
            print(f"({rel.start_node['name']})-[:{rel.type}]->({rel.end_node['name']})")

        judul("Kesimpulan")
        kurang_label = sorted(LABEL_HARAPAN - set(labels))
        kurang_relasi = sorted(RELASI_HARAPAN - set(rels))
        print("Label yang belum ada :", kurang_label or "-")
        print("Relasi yang belum ada:", kurang_relasi or "-")
        beda = 0
        for label, harapan in JUMLAH_HARAPAN.items():
            nyata = 0
            if label in labels:
                nyata = q(f"MATCH (n:{label}) RETURN count(n) AS n")[0]["n"]
            beda += nyata != harapan
            print(f"{label:12} di DB {nyata:>6} | seharusnya {harapan:>6}  "
                  f"{'OK' if nyata == harapan else 'BEDA'}")
        print("\nDATABASE LENGKAP" if not (kurang_label or kurang_relasi or beda) else
              "\nDATABASE BELUM LENGKAP: jalankan import_data.py lalu build_derived.py")


if __name__ == "__main__":
    try:
        main()
    except ServiceUnavailable:
        sys.exit("Neo4j tidak bisa dihubungi. Sudah di-Start? Cek NEO4J_URI di .env.")
    except AuthError:
        sys.exit("Login ditolak. Cek NEO4J_USER dan NEO4J_PASSWORD di .env.")
