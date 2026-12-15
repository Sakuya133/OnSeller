"""Jaringan Sales (Gusde): ketergantungan dan klaster SDR-SR.

Query bisnis di file ini disalin persis dari laporan (laporan/main.tex).
"""

# Proyeksi dan algoritma GDS (dijalankan berurutan).
SETUP = [
    r"""CALL gds.graph.drop('salesNet', false)
""",
    r"""CALL gds.graph.project('salesNet', 'SalesRep',
  {COLLABORATED_WITH: {orientation: 'UNDIRECTED', properties: 'deals'}})
""",
    r"""CALL gds.degree.write('salesNet',
  {relationshipWeightProperty: 'deals', writeProperty: 'weighted_degree'})
""",
    r"""CALL gds.betweenness.write('salesNet', {writeProperty: 'betweenness'})
""",
    r"""CALL gds.louvain.write('salesNet',
  {relationshipWeightProperty: 'deals', writeProperty: 'community'})
""",
]

RANKING = r"""
MATCH (x:SalesRep)
WITH max(x.betweenness) AS max_btw
MATCH ()-[k0:COLLABORATED_WITH]->()
WITH max_btw, sum(k0.deals) AS total_deal_tim
MATCH (n:SalesRep)-[k:COLLABORATED_WITH]-(:SalesRep)
WITH n, max_btw, total_deal_tim,
     count(k) AS jumlah_partner, sum(k.deals) AS deal_ditangani,
     avg(k.median_closing_days) AS median_closing,
     sum(k.declared_revenue) AS revenue
WITH *, 100.0 * deal_ditangani / total_deal_tim AS persen
RETURN CASE WHEN n:SDR THEN 'SDR' ELSE 'SR' END AS peran,
       left(coalesce(n.sdr_id, n.sr_id), 8) AS sales_id,
       n.community AS cluster, jumlah_partner, deal_ditangani,
       round(persen, 1) AS persen_ketergantungan,
       round(n.weighted_degree, 1) AS weighted_degree,
       round(n.betweenness, 1) AS betweenness,
       round(median_closing, 1) AS median_hari_closing,
       round(revenue, 0) AS declared_revenue,
       CASE
         WHEN persen >= 10 AND n.betweenness >= 0.5 * max_btw
           THEN 'Kritis: Tumpuan & Jembatan, Siapkan Backup'
         WHEN persen >= 10 THEN 'Tumpuan: Distribusikan Beban'
         WHEN n.betweenness >= 0.5 * max_btw THEN 'Jembatan Antar Cluster: Jaga Retensi'
         ELSE 'Aman'
       END AS rekomendasi_kebijakan
ORDER BY persen_ketergantungan DESC, betweenness DESC LIMIT 15;
"""

KLASTER = r"""
MATCH (n:SalesRep)
WITH n.community AS cluster,
     count(CASE WHEN n:SDR THEN 1 END) AS jumlah_sdr,
     count(CASE WHEN n:SR THEN 1 END) AS jumlah_sr
MATCH (sdr:SDR {community: cluster})-[k:COLLABORATED_WITH]->(sr:SR {community: cluster})
WITH cluster, jumlah_sdr, jumlah_sr,
     sum(k.deals) AS deal_internal, max(k.deals) AS deal_pasangan_terkuat,
     avg(k.median_closing_days) AS median_closing
RETURN cluster, jumlah_sdr, jumlah_sr, deal_internal, deal_pasangan_terkuat,
       round(median_closing, 1) AS median_hari_closing,
       round(100.0 * deal_pasangan_terkuat / deal_internal, 1) AS persen_dominasi_pasangan
ORDER BY deal_internal DESC;
"""

# Pasangan SDR-SR untuk graf visual (hasil Louvain sudah tersimpan di node).
GRAF = """
MATCH (sdr:SDR)-[k:COLLABORATED_WITH]->(sr:SR)
RETURN left(sdr.sdr_id, 8) AS sdr, left(sr.sr_id, 8) AS sr,
       sdr.community AS cluster_sdr, sr.community AS cluster_sr,
       sdr.betweenness AS btw_sdr, sr.betweenness AS btw_sr,
       k.deals AS deals, k.median_closing_days AS median_closing
ORDER BY deals DESC
"""

SUDAH_DIHITUNG = """
MATCH (n:SalesRep)
RETURN count(n) > 0 AND count(n) = count(n.community) AS siap
"""
