"""Query Ringkasan Eksekutif (beranda).

Filter: $awal, $akhir (tanggal kontak pertama) dan $channel (daftar; kosong = semua).
"""

# Rentang tanggal kontak pertama yang tersedia.
RENTANG_TANGGAL = """
MATCH (l:Lead)
RETURN toString(min(l.first_contact_date)) AS awal, toString(max(l.first_contact_date)) AS akhir
"""

# Pilihan untuk filter channel global.
DAFTAR_CHANNEL = """
MATCH (c:Channel)
RETURN c.name AS nama ORDER BY nama
"""

# Lead, deal, segmen aktif, waktu closing, dan seller funnel yang sudah punya order.
KPI_FUNNEL = """
MATCH (l:Lead)
WHERE $awal <= l.first_contact_date <= $akhir
  AND (size($channel) = 0 OR EXISTS { (l)-[:CAME_FROM]->(c:Channel) WHERE c.name IN $channel })
OPTIONAL MATCH (l)-[:BECAME]->(s:Seller)
OPTIONAL MATCH (l)-[:IN_SEGMENT]->(seg:BusinessSegment) WHERE seg.name <> 'unknown'
WITH l, s, seg, s IS NOT NULL AND EXISTS { (:Order)-[:FULFILLED_BY]->(s) } AS aktif
RETURN count(l) AS total_lead,
       count(s) AS total_deal,
       count(DISTINCT seg) AS segmen_aktif,
       percentileCont(CASE WHEN l.closing_days >= 0 THEN l.closing_days END, 0.5) AS median_closing,
       avg(CASE WHEN l.closing_days >= 0 THEN l.closing_days END) AS rata_closing,
       max(l.closing_days) AS maks_closing,
       sum(CASE WHEN aktif THEN 1 ELSE 0 END) AS seller_aktif
"""

# GMV = total harga item pada order delivered: seluruh marketplace vs seller dari funnel.
KPI_GMV = """
MATCH (o:Order {status: 'delivered'})-[c:CONTAINS]->(:Product)
MATCH (s:Seller {seller_id: c.seller_id})
OPTIONAL MATCH (d:Deal)-[:BECAME]->(s)
WITH c, d IS NOT NULL AND $awal <= d.first_contact_date <= $akhir
     AND (size($channel) = 0 OR EXISTS { (d)-[:CAME_FROM]->(ch:Channel) WHERE ch.name IN $channel })
     AS dariFunnel
RETURN sum(c.price) AS gmv_total,
       sum(CASE WHEN dariFunnel THEN c.price ELSE 0 END) AS gmv_funnel
"""

# Jumlah MQL dan closed deal per bulan kontak pertama.
TREN_BULANAN = """
MATCH (l:Lead)
WHERE $awal <= l.first_contact_date <= $akhir
  AND (size($channel) = 0 OR EXISTS { (l)-[:CAME_FROM]->(c:Channel) WHERE c.name IN $channel })
RETURN toString(date.truncate('month', l.first_contact_date)) AS bulan,
       count(l) AS lead,
       sum(CASE WHEN l:Deal THEN 1 ELSE 0 END) AS deal
ORDER BY bulan
"""

# Konversi per channel.
PER_CHANNEL = """
MATCH (l:Lead)-[:CAME_FROM]->(c:Channel)
WHERE $awal <= l.first_contact_date <= $akhir AND (size($channel) = 0 OR c.name IN $channel)
WITH c.name AS channel, count(l) AS lead, sum(CASE WHEN l:Deal THEN 1 ELSE 0 END) AS deal
RETURN channel, lead, deal, round(100.0 * deal / lead, 2) AS konversi_persen
ORDER BY lead DESC
"""

# Waktu closing per profil perilaku (hanya deal dengan satu profil).
PROFIL_CLOSING = """
MATCH (d:Deal)-[:HAS_PROFILE]->(p:BehaviourProfile)
WHERE $awal <= d.first_contact_date <= $akhir AND p.name <> 'unknown' AND NOT p.name CONTAINS ','
  AND COUNT { (d)-[:HAS_PROFILE]->() } = 1
  AND (size($channel) = 0 OR EXISTS { (d)-[:CAME_FROM]->(c:Channel) WHERE c.name IN $channel })
RETURN p.name AS profil, count(d) AS deal, avg(CASE WHEN d.closing_days >= 0 THEN d.closing_days END) AS hari
ORDER BY hari
"""
