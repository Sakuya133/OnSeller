"""Buat relasi turunan COLLABORATED_WITH (SDR -> SR). Idempoten.

Jalankan:  python scripts/build_derived.py
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

# Satu relasi per pasangan SDR-SR, properti deals = jumlah deal yang dikerjakan bersama.
COLLABORATED_WITH = """
MATCH (sdr:SDR)<-[:QUALIFIED_BY]-(d:Deal)-[:CLOSED_BY]->(sr:SR)
WITH sdr, sr, count(d) AS jumlahDeal
MERGE (sdr)-[k:COLLABORATED_WITH]->(sr)
SET k.deals = jumlahDeal
"""

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
with GraphDatabase.driver(os.getenv("NEO4J_URI"),
                          auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))) as driver:
    driver.execute_query(COLLABORATED_WITH)
    r = driver.execute_query(
        "MATCH ()-[k:COLLABORATED_WITH]->() RETURN count(k) AS pasangan, sum(k.deals) AS deals"
    ).records[0]
    print(f"COLLABORATED_WITH: {r['pasangan']} pasangan, total {r['deals']} deal")
