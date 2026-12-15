"""Customer & Produk (Willy).

Query bisnis di file ini disalin persis dari laporan (laporan/main.tex).
"""

CROSS_STATE = r"""
MATCH (cust:Customer)-[:LOCATED_IN]->(cs:State),
      (cust)-[:PLACED]->(o:Order {status: 'delivered'})-[c:CONTAINS]->(p:Product)<-[:SELLS]-(s:Seller)-[:LOCATED_IN]->(ss:State),
      (o)-[:HAS_REVIEW]->(r:Review)
WHERE c.seller_id = s.seller_id AND p.category <> 'uncategorized'
WITH cs.code AS wilayah_customer,
     p.category AS kategori,
     count(DISTINCT o) AS total_order,
     count(c) AS total_item,
     sum(CASE WHEN ss.code <> cs.code THEN 1 ELSE 0 END) AS item_cross_state,
     sum(c.price) AS total_gmv,
     sum(c.freight_value) AS total_ongkir,
     avg(CASE WHEN ss.code <> cs.code THEN r.score END) AS avg_review_cross_state,
     avg(CASE WHEN ss.code = cs.code THEN r.score END) AS avg_review_lokal
WHERE total_order >= 30 AND total_gmv > 0
WITH wilayah_customer,
     kategori,
     total_order,
     round(toFloat(item_cross_state) / total_item * 100, 1) AS persen_cross_state,
     round(toFloat(total_ongkir) / total_gmv * 100, 1) AS rasio_ongkir_persen,
     round(avg_review_cross_state, 2) AS avg_review_cross_state,
     round(avg_review_lokal, 2) AS avg_review_lokal
WHERE persen_cross_state >= 70.0 AND rasio_ongkir_persen >= 20.0
RETURN wilayah_customer,
       kategori,
       total_order,
       persen_cross_state,
       rasio_ongkir_persen,
       avg_review_cross_state,
       avg_review_lokal
ORDER BY avg_review_cross_state ASC, total_order DESC
LIMIT 15;
"""

PEMBAYARAN = r"""
MATCH (cust:Customer)-[:LOCATED_IN]->(cs:State),
      (cust)-[:PLACED]->(o:Order)
CALL (o) {
  MATCH (o)-[all_p:PAID_WITH]->()
  RETURN count(all_p) AS jumlah_relasi_bayar,
         sum(all_p.payment_value) AS total_nilai_order
}
CALL (o) {
  MATCH (o)-[:CONTAINS]->(p:Product)
  WHERE p.category <> 'uncategorized'
  RETURN collect(DISTINCT p.category) AS daftar_kategori
}
CALL (o) {
  MATCH (o)-[pay:PAID_WITH]->(pm:PaymentMethod)
  RETURN pm.type AS metode_bayar,
         max(pay.payment_installments) AS max_cicilan_order
}
UNWIND daftar_kategori AS kategori
WITH cs.code AS wilayah_customer,
     kategori,
     metode_bayar,
     count(o) AS total_order,
     avg(total_nilai_order) AS avg_order_value,
     avg(max_cicilan_order) AS avg_tenor_cicilan,
     avg(CASE WHEN jumlah_relasi_bayar > 1 THEN 1.0 ELSE 0.0 END) * 100 AS persen_multi_payment,
     avg(CASE WHEN o.status IN ['canceled', 'unavailable'] THEN 1.0 ELSE 0.0 END) * 100 AS persen_batal
WHERE total_order >= 30
WITH collect({
  wilayah_customer: wilayah_customer,
  kategori: kategori,
  metode_bayar: metode_bayar,
  total_order: total_order,
  avg_order_value: round(avg_order_value, 2),
  avg_tenor_cicilan: round(avg_tenor_cicilan, 1),
  persen_multi_payment: round(persen_multi_payment, 1),
  persen_batal: round(persen_batal, 1)
}) AS rows
CALL (rows) {
  UNWIND rows AS r
  WITH r ORDER BY r.avg_order_value DESC LIMIT 10
  RETURN collect({fokus: 'Top AOV & Cicilan', d: r}) AS top_aov
}
CALL (rows) {
  UNWIND rows AS r
  WITH r WHERE r.persen_batal > 0
  ORDER BY r.persen_batal DESC, r.total_order DESC LIMIT 10
  RETURN collect({fokus: 'Top Risiko Batal', d: r}) AS top_batal
}
UNWIND (top_aov + top_batal) AS item
RETURN item.fokus AS fokus_temuan,
       item.d.wilayah_customer AS wilayah_customer,
       item.d.kategori AS kategori,
       item.d.metode_bayar AS metode_bayar,
       item.d.total_order AS total_order,
       item.d.avg_order_value AS avg_order_value,
       item.d.avg_tenor_cicilan AS avg_tenor_cicilan,
       item.d.persen_multi_payment AS persen_multi_payment,
       item.d.persen_batal AS persen_batal;
"""
