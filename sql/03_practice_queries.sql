-- Exploratory queries: filtering, joins and aggregations.

SELECT order_status, COUNT(*) AS n_orders
FROM orders
GROUP BY order_status
ORDER BY n_orders DESC;

--  order_status | n_orders 
-- --------------+----------
--  delivered    |    96478
--  shipped      |     1107
--  canceled     |      625
--  unavailable  |      609
--  invoiced     |      314
--  processing   |      301
--  created      |        5
--  approved     |        2
-- (8 rows)


SELECT c.customer_state,
       COUNT(*) AS n_orders,
       ROUND(AVG((o.order_delivered_customer_date > o.order_estimated_delivery_date)::int), 4) AS late_rate
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
HAVING COUNT(*) >= 100
ORDER BY late_rate DESC;

--  customer_state | n_orders | late_rate 
-- ----------------+----------+-----------
--  AL             |      397 |    0.2393
--  MA             |      717 |    0.1967
--  PI             |      476 |    0.1597
--  CE             |     1279 |    0.1532
--  SE             |      335 |    0.1522
--  BA             |     3256 |    0.1404
--  RJ             |    12350 |    0.1347
--  TO             |      274 |    0.1277
--  PA             |      946 |    0.1237
--  ES             |     1995 |    0.1223
--  MS             |      701 |    0.1155
--  PB             |      517 |    0.1103
--  RN             |      474 |    0.1076
--  RN             |      474 |    0.1076
--  SC             |     3546 |    0.0976
--  GO             |     1957 |    0.0818
--  RS             |     5344 |    0.0715
--  DF             |     2080 |    0.0707
--  MT             |      886 |    0.0677
--  SP             |    40494 |    0.0589
--  MG             |    11354 |    0.0561
--  AM             |      145 |    0.0414
--  AM             |      145 |    0.0414
--  RO             |      243 |    0.0288
-- (24 rows)


SELECT date_trunc('month', order_purchase_timestamp)::date AS purchase_month,
       COUNT(*) AS n_orders
FROM orders
GROUP BY 1
ORDER BY 1;

--  purchase_month | n_orders 
-- ----------------+----------
--  2016-09-01     |        4
--  2016-10-01     |      324
--  2016-12-01     |        1
--  2017-01-01     |      800
--  2017-02-01     |     1780
--  2017-03-01     |     2682
--  2017-04-01     |     2404
--  2017-05-01     |     3700
--  2017-06-01     |     3245
--  2017-07-01     |     4026
--  2017-08-01     |     4331
--  2017-09-01     |     4285
--  2017-10-01     |     4631
--  2017-11-01     |     7544
--  2017-12-01     |     5673
--  2018-01-01     |     7269
--  2018-02-01     |     6728
--  2018-03-01     |     7211
--  2018-04-01     |     6939
--  2018-05-01     |     6873
--  2018-06-01     |     6167
--  2018-07-01     |     6292
--  2018-08-01     |     6512
--  2018-09-01     |       16
--  2018-10-01     |        4
-- (25 rows)


SELECT COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
       ROUND(AVG(oi.freight_value), 2) AS avg_freight,
       COUNT(*) AS n_items
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN product_category_translation t ON t.product_category_name = p.product_category_name
GROUP BY 1
ORDER BY avg_freight DESC;

--                    category                    | avg_freight | n_items 
-- -----------------------------------------------+-------------+---------
--  computers                                     |       48.45 |     203
--  home_appliances_2                             |       44.54 |     238
--  furniture_mattress_and_upholstery             |       42.91 |      38
--  kitchen_dining_laundry_garden_furniture       |       42.70 |     281
--  furniture_bedroom                             |       42.50 |     109
--  office_furniture                              |       40.55 |    1691
--  small_appliances_home_oven_and_coffee         |       36.16 |      76
--  furniture_living_room                         |       35.72 |     503
--  signaling_and_security                        |       32.70 |     199
--  industry_commerce_and_business                |       29.42 |     268
--  luggage_accessories                           |       27.88 |    1092
--  agro_industry_and_commerce                    |       27.56 |     212
--  musical_instruments                           |       27.41 |     680
--  construction_tools_lights                     |       24.95 |     304
--  la_cuisine                                    |       23.83 |      14
--  small_appliances                              |       23.59 |     679
--  home_construction                             |       22.90 |     604
--  garden_tools                                  |       22.77 |    4347
--  air_conditioning                              |       22.72 |     297
--  costruction_tools_garden                      |       22.32 |     238
--  baby                                          |       22.30 |    3065
--  construction_tools_construction               |       22.23 |     929
--  cool_stuff                                    |       22.14 |    3796
--  auto                                          |       21.88 |    4235
--  christmas_supplies                            |       21.11 |     153
--  housewares                                    |       20.99 |    6964
--  furniture_decor                               |       20.73 |    8334
--  portateis_cozinha_e_preparadores_de_alimentos |       20.65 |      15
--  security_and_services                         |       20.61 |       2
--  pet_shop                                      |       20.32 |    1947
--  construction_tools_safety                     |       20.20 |     194
--  dvds_blu_ray                                  |       20.14 |      64
--  costruction_tools_tools                       |       19.71 |     103
--  home_confort                                  |       19.59 |     434
--  sports_leisure                                |       19.51 |    8641
--  art                                           |       19.35 |     209
--  fashion_sport                                 |       19.27 |      30
--  party_supplies                                |       19.26 |      43
--  home_appliances                               |       19.22 |     771
--  health_beauty                                 |       18.88 |    9670
--  computers_accessories                         |       18.82 |    7827
--  toys                                          |       18.81 |    4117
--  fashion_shoes                                 |       18.77 |     262
--  stationery                                    |       18.59 |    2517
--  bed_bath_table                                |       18.42 |   11115
--  music                                         |       18.17 |      38
--  unknown                                       |       17.57 |    1603
--  fixed_telephony                               |       17.57 |     264
--  market_place                                  |       17.54 |     311
--  cine_photo                                    |       17.45 |      72
--  consoles_games                                |       17.44 |    1137
--  electronics                                   |       16.83 |    2767
--  watches_gifts                                 |       16.78 |    5991
--  books_general_interest                        |       16.63 |     553
--  fashion_male_clothing                         |       16.31 |     132
--  food_drink                                    |       16.22 |     278
--  cds_dvds_musicals                             |       16.07 |      14
--  books_technical                               |       16.04 |     267
--  perfumery                                     |       15.86 |    3419
--  audio                                         |       15.69 |     364
--  telephony                                     |       15.67 |    4545
--  fashion_bags_accessories                      |       15.48 |    2031
--  arts_and_craftmanship                         |       15.42 |      24
--  drinks                                        |       15.15 |     379
--  pc_gamer                                      |       14.84 |       9
--  flowers                                       |       14.81 |      33
--  tablets_printing_image                        |       14.77 |      83
--  diapers_and_hygiene                           |       14.71 |      39
--  fashion_underwear_beach                       |       14.63 |     131
--  food                                          |       14.26 |     510
--  home_comfort_2                                |       13.68 |      30
--  fashio_female_clothing                        |       12.95 |      48
--  books_imported                                |       12.83 |      60
--  fashion_childrens_clothes                     |       11.94 |       8
-- (74 rows)


SELECT order_id, COUNT(DISTINCT seller_id) AS n_sellers
FROM order_items
GROUP BY order_id
HAVING COUNT(DISTINCT seller_id) > 1
ORDER BY n_sellers DESC, order_id;

--              order_id             | n_sellers 
-- ----------------------------------+-----------
--  1c11d0f4353b31ac3417fbfa5f0f2a8a |         5
--  cf5c8d9f52807cb2d2f0a0ff54c478da |         5
--  1d23106803c48c391366ff224513fb7f |         4
--  8c2b13adf3f377c8f2b06b04321b0925 |         4
--  91be51c856a90d7efe86cf9d082d6ae3 |         4
--  06d5cbe68295558fd6c48998db3ea397 |         3
--  0758015124a0c9af755d31a7bf0efedc |         3
--  0a77b770428bccbea7f9dbf8aec5d6ae |         3
--  0c82a229fc22597c2361656cba8d3230 |         3
--  14f0429b74bbb862693e5a88af6f6f6a |         3
--  179e23361d372901e40a92f8c29bd61d |         3
--  180956bcbdf2ff42e547ec8dec11ed1f |         3
--  1fcbc88015c88c1a14d4b8ec35ea8ed7 |         3
--  24c6142a989e2c7774a57791c8cd449d |         3
--                ---                |        ---