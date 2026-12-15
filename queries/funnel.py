"""Funnel Marketing (Nathanael).

Query bisnis di file ini disalin persis dari laporan (laporan/main.tex).
"""

# Pertanyaan 1: kebocoran kombinasi channel dan landing page.
KEBOCORAN = r"""
MATCH (l:MQL)-[:CAME_FROM]->(c:Channel),
      (l)-[:LANDED_ON]->(lp:LandingPage)
WITH c.name AS channel,
     lp.landing_page_id AS landing_page,
     count(l) AS total_mql,
     count(CASE WHEN l:Deal THEN 1 END) AS total_deal,
     avg(CASE
           WHEN l:Deal AND l.closing_days >= 0
           THEN l.closing_days
         END) AS raw_avg_days
WHERE total_mql >= 50
WITH channel,
     landing_page,
     total_mql,
     total_deal,
     round(toFloat(total_deal) / total_mql * 100, 2) AS conversion_rate_pct,
     round(coalesce(raw_avg_days, 0), 1) AS avg_days_to_close
RETURN channel,
       landing_page,
       total_mql,
       total_deal,
       conversion_rate_pct,
       avg_days_to_close,
       CASE
         WHEN conversion_rate_pct < 7.0 AND avg_days_to_close > 45
           THEN 'Kritis: Redesign LP & Evaluasi Iklan'
         WHEN conversion_rate_pct < 7.0
           THEN 'Bocor: Audit Desain & Copywriting LP'
         WHEN avg_days_to_close > 45
           THEN 'Lambat: Evaluasi Kesesuaian Target Lead'
         ELSE 'Sehat / Pertahankan'
       END AS rekomendasi_kebijakan
ORDER BY conversion_rate_pct ASC, avg_days_to_close DESC
LIMIT 15;
"""

# Pertanyaan 2: prioritas anggaran channel.
PRIORITAS = r"""
MATCH (l:MQL)
OPTIONAL MATCH (l)-[:CAME_FROM]->(c:Channel)
WITH coalesce(c.name, 'unknown') AS channel,
     count(l) AS total_mql,
     count(CASE WHEN l:Deal THEN 1 END) AS total_deal,
     avg(CASE
           WHEN l:Deal AND l.closing_days >= 0
           THEN l.closing_days
         END) AS raw_avg_days,
     percentileDisc(
       CASE
         WHEN l:Deal AND l.closing_days >= 0
         THEN l.closing_days
       END, 0.5
     ) AS median_days_to_close
WITH channel,
     total_mql,
     total_deal,
     round(toFloat(total_deal) / total_mql * 100, 2) AS conversion_rate_pct,
     round(coalesce(raw_avg_days, 0), 1) AS avg_days_to_close,
     coalesce(median_days_to_close, 0) AS median_days_to_close
RETURN channel,
       total_mql,
       total_deal,
       conversion_rate_pct,
       avg_days_to_close,
       median_days_to_close,
       CASE
         WHEN avg_days_to_close > 0
           THEN round((conversion_rate_pct / avg_days_to_close) * 10, 2)
         ELSE 0
       END AS skor_efisiensi,
       CASE
         WHEN channel = 'unknown'
           THEN 'Blindspot: Wajib Perbaiki Tracking UTM'
         WHEN conversion_rate_pct >= 11.0 AND avg_days_to_close <= 50
           THEN 'Prioritas Utama: Tingkatkan Anggaran'
         WHEN conversion_rate_pct >= 8.0
           THEN 'Pertahankan & Optimalkan'
         ELSE 'Evaluasi / Kurangi Anggaran'
       END AS kebijakan_anggaran
ORDER BY skor_efisiensi DESC, conversion_rate_pct DESC;
"""

# ---------- Audit landing page dan jejak lead ----------

# Landing page: channel utamanya, jumlah MQL, deal, konversi, dan rata-rata hari closing.
# $urut = 'laku' (konversi tertinggi) atau 'sepi' (konversi terendah).
AUDIT_LP = """
MATCH (ch:Channel)<-[:CAME_FROM]-(l:Lead)-[:LANDED_ON]->(lp:LandingPage)
WHERE $awal <= l.first_contact_date <= $akhir AND (size($channel) = 0 OR ch.name IN $channel)
WITH lp, ch.name AS channel, collect(l) AS leads
ORDER BY size(leads) DESC
WITH lp, collect(channel)[0] AS channel_utama, collect(leads) AS kelompok
UNWIND kelompok AS isi
UNWIND isi AS l
WITH lp, channel_utama, count(l) AS mql,
     sum(CASE WHEN l:Deal THEN 1 ELSE 0 END) AS deal,
     avg(CASE WHEN l.closing_days >= 0 THEN l.closing_days END) AS hari
WHERE mql >= $min_lead
RETURN lp.landing_page_id AS landing_page, channel_utama, mql, deal,
       round(100.0 * deal / mql, 2) AS konversi_persen, round(hari, 1) AS avg_closing
ORDER BY CASE WHEN $urut = 'laku' THEN konversi_persen ELSE -konversi_persen END DESC, mql DESC
LIMIT 10
"""

# 10 bidang usaha (segmen) dengan closed deal terbanyak.
TOP_SEGMEN = """
MATCH (ch:Channel)<-[:CAME_FROM]-(d:Deal)-[:IN_SEGMENT]->(s:BusinessSegment)
WHERE $awal <= d.first_contact_date <= $akhir AND (size($channel) = 0 OR ch.name IN $channel)
  AND s.name <> 'unknown'
RETURN s.name AS segmen, count(d) AS deal
ORDER BY deal DESC
LIMIT 10
"""

# Sampel jejak ujung ke ujung: MQL -> deal -> seller -> penjualan (diurutkan GMV).
JEJAK = """
MATCH (ch:Channel)<-[:CAME_FROM]-(d:Deal)-[:LANDED_ON]->(lp:LandingPage),
      (sdr:SDR)<-[:QUALIFIED_BY]-(d)-[:CLOSED_BY]->(sr:SR),
      (d)-[:IN_SEGMENT]->(seg:BusinessSegment), (d)-[:BECAME]->(s:Seller)
WHERE $awal <= d.first_contact_date <= $akhir AND (size($channel) = 0 OR ch.name IN $channel)
OPTIONAL MATCH (s)<-[:FULFILLED_BY]-(o:Order {status: 'delivered'})-[c:CONTAINS]->()
  WHERE c.seller_id = s.seller_id
WITH d, ch, lp, sdr, sr, seg, count(DISTINCT o) AS order_delivered, sum(c.price) AS gmv
ORDER BY gmv DESC
LIMIT $batas
RETURN left(d.mql_id, 8) AS mql_id, ch.name AS origin, lp.landing_page_id AS landing_page,
       left(sdr.sdr_id, 8) + ' → ' + left(sr.sr_id, 8) AS sales, seg.name AS segmen,
       COLLECT { MATCH (d)-[:HAS_PROFILE]->(p) RETURN p.name } AS profil,
       CASE WHEN d.closing_days >= 0 THEN d.closing_days END AS hari, order_delivered, round(gmv, 2) AS gmv
"""
