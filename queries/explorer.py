"""Query Graph Explorer & Skema (read-only)."""

# ---------- Peta skema ----------

# Semua pola (label asal)-[TIPE]->(label tujuan) beserta jumlahnya.
POLA = """
MATCH (a)-[r]->(b)
RETURN labels(a) AS asal, type(r) AS tipe, labels(b) AS tujuan, count(*) AS jumlah
"""

# Jumlah node per kombinasi label.
JUMLAH_LABEL = """
MATCH (n)
RETURN labels(n) AS label, count(*) AS jumlah
"""

# Atribut yang dimiliki node, per kombinasi label.
PROPERTI = """
CALL db.schema.nodeTypeProperties() YIELD nodeLabels, propertyName
WHERE propertyName IS NOT NULL
RETURN nodeLabels AS label, propertyName AS properti
"""

# Atribut yang dimiliki relasi.
PROPERTI_RELASI = """
CALL db.schema.relTypeProperties() YIELD relType, propertyName
WHERE propertyName IS NOT NULL
RETURN relType AS relasi, propertyName AS properti
"""

# ---------- Jelajah per alur ----------

# Contoh deal yang sellernya sudah berjualan, supaya jejaknya utuh sampai order.
CONTOH_DEAL = """
MATCH (d:Deal)-[:BECAME]->(s:Seller)
WITH d, COUNT { (:Order)-[:FULFILLED_BY]->(s) } AS pesanan
WHERE pesanan > 0
RETURN d.mql_id AS mql_id
ORDER BY pesanan DESC, mql_id
LIMIT $jumlah
"""

ALUR = {
    # Dari mana lead datang dan jadi seller apa.
    "Marketing funnel": """
MATCH (a:Deal)-[r:CAME_FROM|LANDED_ON|BECAME]->(b)
WHERE a.mql_id IN $deal
RETURN elementId(a) AS a_id, labels(a) AS a_label, properties(a) AS a_prop, type(r) AS tipe,
       elementId(b) AS b_id, labels(b) AS b_label, properties(b) AS b_prop
""",
    # Siapa yang menangani dan bagaimana karakter lead-nya.
    "Tim sales": """
MATCH (a:Deal)-[r:QUALIFIED_BY|CLOSED_BY|IN_SEGMENT|HAS_PROFILE|HAS_TYPE|HAS_LEAD_TYPE]->(b)
WHERE a.mql_id IN $deal
RETURN elementId(a) AS a_id, labels(a) AS a_label, properties(a) AS a_prop, type(r) AS tipe,
       elementId(b) AS b_id, labels(b) AS b_label, properties(b) AS b_prop
""",
    # Tiga order terbaru tiap seller beserta produk, pembeli, pembayaran, dan review.
    "Penjualan": """
MATCH (d:Deal)-[:BECAME]->(s:Seller)
WHERE d.mql_id IN $deal
CALL (s) {
  MATCH (o:Order {status: 'delivered'})-[:FULFILLED_BY]->(s)
  RETURN o ORDER BY o.purchase_date DESC LIMIT 3
}
MATCH (o)-[r:FULFILLED_BY|CONTAINS|PLACED|PAID_WITH|HAS_REVIEW]-()
WITH startNode(r) AS a, r, endNode(r) AS b
RETURN elementId(a) AS a_id, labels(a) AS a_label, properties(a) AS a_prop, type(r) AS tipe,
       elementId(b) AS b_id, labels(b) AS b_label, properties(b) AS b_prop
""",
}

# ---------- Relasi bebas ----------

# Daftar tipe relasi dan label untuk dropdown.
TIPE_RELASI = "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType ORDER BY relationshipType"
LABEL = "CALL db.labels() YIELD label RETURN label ORDER BY label"

# Subgraf kecil; tipe relasi dan label dikirim sebagai parameter.
SUBGRAF = """
MATCH (a)-[r]->(b)
WHERE type(r) = $tipe AND ($label = '' OR $label IN labels(a) OR $label IN labels(b))
RETURN elementId(a) AS a_id, labels(a) AS a_label, properties(a) AS a_prop, type(r) AS tipe,
       elementId(b) AS b_id, labels(b) AS b_label, properties(b) AS b_prop
LIMIT $batas
"""
