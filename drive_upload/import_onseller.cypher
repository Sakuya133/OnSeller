MATCH (n)
CALL (n) {
  DETACH DELETE n
} IN TRANSACTIONS OF 10000 ROWS;

CREATE CONSTRAINT IF NOT EXISTS FOR (l:Lead) REQUIRE l.mql_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (ch:Channel) REQUIRE ch.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (lp:LandingPage) REQUIRE lp.landing_page_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (sdr:SDR) REQUIRE sdr.sdr_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (sr:SR) REQUIRE sr.sr_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (seg:BusinessSegment) REQUIRE seg.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (bp:BehaviourProfile) REQUIRE bp.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (bt:BusinessType) REQUIRE bt.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (s:Seller) REQUIRE s.seller_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (p:Product) REQUIRE p.product_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (o:Order) REQUIRE o.order_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (c:Customer) REQUIRE c.customer_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (st:State) REQUIRE st.code IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (pm:PaymentMethod) REQUIRE pm.type IS UNIQUE;
CREATE INDEX IF NOT EXISTS FOR (r:Review) ON (r.review_id);
CREATE INDEX IF NOT EXISTS FOR (p:Product) ON (p.category);

LOAD CSV WITH HEADERS FROM 'file:///olist_marketing_qualified_leads_dataset.csv' AS row
WITH row
WHERE row.mql_id IS NOT NULL AND trim(row.mql_id) <> ''
CALL (row) {
  MERGE (l:Lead {mql_id: row.mql_id})
  SET l:MQL,
      l.first_contact_date = date(substring(row.first_contact_date, 0, 10))
  MERGE (ch:Channel {name: CASE WHEN row.origin IS NOT NULL AND trim(row.origin) <> '' THEN row.origin ELSE 'unknown' END})
  FOREACH (_ IN CASE WHEN ch.name IN ['paid_search', 'social', 'display'] THEN [1] ELSE [] END | SET ch:Paid)
  FOREACH (_ IN CASE WHEN ch.name IN ['organic_search', 'direct_traffic', 'referral'] THEN [1] ELSE [] END | SET ch:Organic)
  MERGE (l)-[:CAME_FROM]->(ch)
  FOREACH (_ IN CASE WHEN row.landing_page_id IS NOT NULL AND trim(row.landing_page_id) <> '' THEN [1] ELSE [] END |
    MERGE (lp:LandingPage {landing_page_id: row.landing_page_id})
    MERGE (l)-[:LANDED_ON]->(lp)
  )
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///olist_closed_deals_dataset.csv' AS row
WITH row
WHERE row.mql_id IS NOT NULL AND row.seller_id IS NOT NULL
CALL (row) {
  MATCH (l:Lead {mql_id: row.mql_id})
  WITH l, row, date(substring(row.won_date, 0, 10)) AS wonDate
  SET l:Deal,
      l.won_date = wonDate,
      l.closing_days = duration.inDays(l.first_contact_date, wonDate).days,
      l.lead_type = CASE WHEN row.lead_type IS NOT NULL AND trim(row.lead_type) <> '' THEN row.lead_type ELSE 'unknown' END,
      l.declared_monthly_revenue = CASE WHEN row.declared_monthly_revenue IS NOT NULL AND trim(row.declared_monthly_revenue) <> '' THEN toFloat(row.declared_monthly_revenue) ELSE 0.0 END
  MERGE (s:Seller {seller_id: row.seller_id})
  MERGE (l)-[:BECAME]->(s)
  FOREACH (_ IN CASE WHEN row.sdr_id IS NOT NULL AND trim(row.sdr_id) <> '' THEN [1] ELSE [] END |
    MERGE (sdr:SDR {sdr_id: row.sdr_id})
    SET sdr:SalesRep
    MERGE (l)-[:QUALIFIED_BY]->(sdr)
  )
  FOREACH (_ IN CASE WHEN row.sr_id IS NOT NULL AND trim(row.sr_id) <> '' THEN [1] ELSE [] END |
    MERGE (sr:SR {sr_id: row.sr_id})
    SET sr:SalesRep
    MERGE (l)-[:CLOSED_BY {won_date: wonDate, closing_days: l.closing_days}]->(sr)
  )
  FOREACH (_ IN CASE WHEN row.business_segment IS NOT NULL AND trim(row.business_segment) <> '' THEN [1] ELSE [] END |
    MERGE (seg:BusinessSegment {name: row.business_segment})
    MERGE (l)-[:IN_SEGMENT]->(seg)
  )
  FOREACH (_ IN CASE WHEN row.lead_behaviour_profile IS NOT NULL AND trim(row.lead_behaviour_profile) <> '' THEN [1] ELSE [] END |
    MERGE (bp:BehaviourProfile {name: row.lead_behaviour_profile})
    MERGE (l)-[:HAS_PROFILE]->(bp)
  )
  FOREACH (_ IN CASE WHEN row.business_type IS NOT NULL AND trim(row.business_type) <> '' THEN [1] ELSE [] END |
    MERGE (bt:BusinessType {name: row.business_type})
    MERGE (l)-[:HAS_TYPE]->(bt)
  )
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///olist_sellers_dataset.csv' AS row
WITH row
WHERE row.seller_id IS NOT NULL AND trim(row.seller_id) <> ''
CALL (row) {
  MERGE (s:Seller {seller_id: row.seller_id})
  FOREACH (_ IN CASE WHEN row.seller_state IS NOT NULL AND trim(row.seller_state) <> '' THEN [1] ELSE [] END |
    MERGE (st:State {code: row.seller_state})
    MERGE (s)-[:LOCATED_IN]->(st)
  )
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///olist_products_dataset.csv' AS row
WITH row
WHERE row.product_id IS NOT NULL AND trim(row.product_id) <> ''
CALL (row) {
  MERGE (p:Product {product_id: row.product_id})
  SET p.category = CASE WHEN row.product_category_name IS NOT NULL AND trim(row.product_category_name) <> '' THEN row.product_category_name ELSE 'uncategorized' END,
      p.weight_g = CASE WHEN row.product_weight_g IS NOT NULL AND trim(row.product_weight_g) <> '' THEN toInteger(toFloat(row.product_weight_g)) ELSE 0 END
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///product_category_name_translation.csv' AS row
WITH row
WHERE row.product_category_name IS NOT NULL AND row.product_category_name_english IS NOT NULL
MATCH (p:Product {category: row.product_category_name})
SET p.category = row.product_category_name_english;

LOAD CSV WITH HEADERS FROM 'file:///olist_customers_dataset.csv' AS row
WITH row
WHERE row.customer_id IS NOT NULL AND trim(row.customer_id) <> ''
CALL (row) {
  MERGE (c:Customer {customer_id: row.customer_id})
  SET c.customer_unique_id = row.customer_unique_id
  FOREACH (_ IN CASE WHEN row.customer_state IS NOT NULL AND trim(row.customer_state) <> '' THEN [1] ELSE [] END |
    MERGE (st:State {code: row.customer_state})
    MERGE (c)-[:LOCATED_IN]->(st)
  )
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///olist_orders_dataset.csv' AS row
WITH row
WHERE row.order_id IS NOT NULL AND row.customer_id IS NOT NULL
CALL (row) {
  MATCH (c:Customer {customer_id: row.customer_id})
  MERGE (o:Order {order_id: row.order_id})
  SET o.status = row.order_status,
      o.purchase_date = date(substring(row.order_purchase_timestamp, 0, 10))
  MERGE (c)-[:PLACED]->(o)
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///olist_order_items_dataset.csv' AS row
WITH row
WHERE row.order_id IS NOT NULL AND row.product_id IS NOT NULL AND row.seller_id IS NOT NULL
CALL (row) {
  MATCH (o:Order {order_id: row.order_id})
  MATCH (p:Product {product_id: row.product_id})
  MATCH (s:Seller {seller_id: row.seller_id})
  MERGE (s)-[:SELLS]->(p)
  CREATE (o)-[:CONTAINS {
    order_item_id: toInteger(row.order_item_id),
    price: toFloat(row.price),
    freight_value: toFloat(row.freight_value),
    seller_id: row.seller_id
  }]->(p)
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///olist_order_payments_dataset.csv' AS row
WITH row
WHERE row.order_id IS NOT NULL AND row.payment_type IS NOT NULL
CALL (row) {
  MATCH (o:Order {order_id: row.order_id})
  MERGE (pm:PaymentMethod {type: row.payment_type})
  CREATE (o)-[:PAID_WITH {
    payment_value: toFloat(row.payment_value),
    payment_installments: toInteger(row.payment_installments),
    payment_sequential: toInteger(row.payment_sequential)
  }]->(pm)
} IN TRANSACTIONS OF 2000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///olist_order_reviews_dataset.csv' AS row
WITH row
WHERE row.order_id IS NOT NULL AND row.review_id IS NOT NULL AND row.review_score IS NOT NULL
CALL (row) {
  MATCH (o:Order {order_id: row.order_id})
  MERGE (r:Review {review_id: row.review_id})
  SET r.score = toInteger(row.review_score)
  MERGE (o)-[:HAS_REVIEW]->(r)
} IN TRANSACTIONS OF 2000 ROWS;

MATCH (sdr:SDR)<-[:QUALIFIED_BY]-(d:Deal)-[:CLOSED_BY]->(sr:SR)
WITH sdr, sr, count(d) AS jumlahDeal
MERGE (sdr)-[k:COLLABORATED_WITH]->(sr)
SET k.deals = jumlahDeal;
