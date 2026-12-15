"""Performa Seller (Rennard).

Query bisnis di file ini disalin persis dari laporan (laporan/main.tex).
"""

SELLER_BERMASALAH = r"""
MATCH (s:Seller)-[:SELLS]->(:Product)<-[c:CONTAINS]-(o:Order {status: 'delivered'})-[:HAS_REVIEW]->(r:Review)
WHERE c.seller_id = s.seller_id
WITH s.seller_id AS seller_id,
     count(DISTINCT o) AS total_order,
     sum(c.price) AS total_gmv,
     sum(c.freight_value) AS total_ongkir,
     avg(r.score) AS avg_review
WHERE total_order >= 5 AND avg_review <= 3.0 AND total_gmv > 0
RETURN seller_id,
       total_order,
       round(total_gmv, 2) AS total_gmv,
       round(total_ongkir / total_gmv * 100, 1) AS rasio_ongkir_persen,
       round(avg_review, 2) AS avg_review
ORDER BY total_gmv DESC
LIMIT 15;
"""

SEGMEN = r"""
MATCH (d:Deal)-[:IN_SEGMENT]->(seg:BusinessSegment)
MATCH (d)-[cb:CLOSED_BY]->(:SR)
MATCH (d)-[:BECAME]->(s:Seller)
OPTIONAL MATCH (s)-[:SELLS]->(:Product)<-[c:CONTAINS]-(o:Order {status: 'delivered'})-[:HAS_REVIEW]->(r:Review)
WHERE c.seller_id = s.seller_id
WITH seg.name AS segmen,
     d.lead_type AS lead_type,
     s,
     cb.closing_days AS closing_days,
     sum(coalesce(c.price, 0.0)) AS seller_gmv,
     avg(r.score) AS seller_review,
     count(o) > 0 AS is_aktif
WITH segmen,
     lead_type,
     count(s) AS total_closing,
     sum(CASE WHEN is_aktif THEN 1 ELSE 0 END) AS seller_aktif,
     round(avg(CASE WHEN is_aktif THEN 1.0 ELSE 0.0 END) * 100, 1) AS persen_aktif,
     round(avg(closing_days), 1) AS avg_hari_closing,
     round(sum(seller_gmv), 2) AS total_gmv,
     round(coalesce(avg(seller_review), 0.0), 2) AS avg_review
WHERE total_closing >= 5
RETURN segmen,
       lead_type,
       total_closing,
       seller_aktif,
       persen_aktif,
       avg_hari_closing,
       total_gmv,
       avg_review
ORDER BY persen_aktif DESC, total_gmv DESC;
"""
