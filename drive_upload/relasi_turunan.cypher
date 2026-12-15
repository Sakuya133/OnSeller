// Jalankan setelah import_onseller.cypher. Butuh plugin Graph Data Science.

// FULFILLED_BY: seller per order, membawa ringkasan harga & ongkir
MATCH (o:Order)-[c:CONTAINS]->(:Product)
WITH o, c.seller_id AS sid, count(c) AS items,
     sum(c.price) AS harga, sum(c.freight_value) AS ongkir
MATCH (s:Seller {seller_id: sid})
MERGE (o)-[f:FULFILLED_BY]->(s)
SET f.items = items, f.price = harga, f.freight_value = ongkir;

// COLLABORATED_WITH: kolaborasi SDR-SR beserta statistik closing
MATCH (sdr:SDR)<-[:QUALIFIED_BY]-(d:Deal)-[cb:CLOSED_BY]->(sr:SR)
WITH sdr, sr, count(d) AS jumlah,
     avg(CASE WHEN cb.closing_days >= 0 THEN cb.closing_days END) AS rata,
     percentileCont(CASE WHEN cb.closing_days >= 0 THEN cb.closing_days END, 0.5) AS median,
     sum(d.declared_monthly_revenue) AS revenue
MERGE (sdr)-[k:COLLABORATED_WITH]->(sr)
SET k.deals = jumlah, k.avg_closing_days = rata,
    k.median_closing_days = median, k.declared_revenue = revenue;

// Setup GDS Q2: degree, betweenness, Louvain
CALL gds.graph.drop('salesNet', false);
CALL gds.graph.project('salesNet', 'SalesRep',
  {COLLABORATED_WITH: {orientation: 'UNDIRECTED', properties: 'deals'}});
CALL gds.degree.write('salesNet',
  {relationshipWeightProperty: 'deals', writeProperty: 'weighted_degree'});
CALL gds.betweenness.write('salesNet', {writeProperty: 'betweenness'});
CALL gds.louvain.write('salesNet',
  {relationshipWeightProperty: 'deals', writeProperty: 'community'});
