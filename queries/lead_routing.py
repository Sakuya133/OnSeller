"""Lead Routing (Gusde): Node Similarity untuk lead baru.

Query bisnis di file ini disalin persis dari laporan (laporan/main.tex).
"""

# Langkah 1: lead sementara.
BUAT_TEMPLEAD = r"""
CREATE (t:TempLead {id: 'lead_baru'})
WITH t
OPTIONAL MATCH (seg:BusinessSegment {name: $segmen})
OPTIONAL MATCH (bp:BehaviourProfile {name: $profil})
OPTIONAL MATCH (bt:BusinessType {name: $tipe})
OPTIONAL MATCH (ch:Channel {name: $channel})
FOREACH (x IN CASE WHEN seg IS NULL THEN [] ELSE [seg] END | MERGE (t)-[:IN_SEGMENT]->(x))
FOREACH (x IN CASE WHEN bp IS NULL THEN [] ELSE [bp] END | MERGE (t)-[:HAS_PROFILE]->(x))
FOREACH (x IN CASE WHEN bt IS NULL THEN [] ELSE [bt] END | MERGE (t)-[:HAS_TYPE]->(x))
FOREACH (x IN CASE WHEN ch IS NULL THEN [] ELSE [ch] END | MERGE (t)-[:CAME_FROM]->(x));
"""

# Langkah 2: proyeksi graf.
PROYEKSI = [
    r"""CALL gds.graph.drop('leadSim', false)
""",
    r"""CALL gds.graph.project('leadSim',
  ['Deal', 'TempLead', 'BusinessSegment', 'BehaviourProfile', 'BusinessType', 'Channel'],
  ['IN_SEGMENT', 'HAS_PROFILE', 'HAS_TYPE', 'CAME_FROM'])
""",
]

# Langkah 3: kueri utama.
REKOMENDASI = r"""
CALL gds.nodeSimilarity.filtered.stream('leadSim', {
  sourceNodeFilter: 'TempLead', targetNodeFilter: 'Deal',
  topK: 30, similarityCutoff: 0.1
})
YIELD node2, similarity
WITH gds.util.asNode(node2) AS d, similarity
MATCH (sdr:SDR)<-[:QUALIFIED_BY]-(d)-[cb:CLOSED_BY]->(sr:SR)
MATCH (sdr)-[k:COLLABORATED_WITH]->(sr)
WITH sdr, sr, k,
     count(d) AS deal_mirip,
     sum(similarity) AS total_similarity,
     percentileCont(CASE WHEN cb.closing_days >= 0 THEN cb.closing_days END, 0.5) AS median_hari_mirip
WITH sdr, sr, k, deal_mirip, total_similarity, median_hari_mirip,
     coalesce(median_hari_mirip, k.median_closing_days, 30.0) AS hari_acuan
RETURN left(sdr.sdr_id, 8) AS sdr, left(sr.sr_id, 8) AS sr,
       deal_mirip, round(total_similarity, 3) AS total_similarity,
       median_hari_mirip, k.deals AS total_deal_pasangan,
       round(k.median_closing_days, 1) AS median_hari_pasangan,
       round(total_similarity * (1 + log(1 + k.deals)) / (1 + hari_acuan / 30.0), 3) AS skor_rekomendasi
ORDER BY skor_rekomendasi DESC LIMIT 5;
"""

# Langkah 4: pembersihan.
BERSIHKAN = [
    r"""CALL gds.graph.drop('leadSim', false)
""",
    r"""MATCH (t:TempLead) DETACH DELETE t
""",
]

# Pilihan form.
OPSI = """
RETURN COLLECT { MATCH (n:BusinessSegment) RETURN n.name ORDER BY n.name } AS segmen,
       COLLECT { MATCH (n:BehaviourProfile) RETURN n.name ORDER BY n.name } AS profil,
       COLLECT { MATCH (n:BusinessType) RETURN n.name ORDER BY n.name } AS tipe,
       COLLECT { MATCH (n:Channel) RETURN n.name ORDER BY n.name } AS channel
"""
