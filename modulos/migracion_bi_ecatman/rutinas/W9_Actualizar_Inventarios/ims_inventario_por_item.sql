/*
  IMS - inventario consolidado por artículo, sin club/shipnode.
  Ejecutar manualmente y exportar el resultado a CSV UTF-8.

  ON_HAND_QTY = STOCK - RESERVE por shipnode.
  La consulta interna conserva la lógica de la consulta operativa original;
  la consulta externa consolida por ITEM_ID.
*/
WITH inventario_por_shipnode AS (
    SELECT
        yi.item_id,
        yi.status AS status,
        NVL(yis.quantity, 0) AS stock,
        NVL(SUM(yid.quantity), 0) AS reserve,
        NVL(yis.quantity, 0) - NVL(SUM(yid.quantity), 0) AS on_hand_qty,
        yii.product_class,
        yi.uom,
        yis.shipnode_key
    FROM IMS.YFS_INVENTORY_SUPPLY yis,
         IMS.YFS_INVENTORY_DEMAND yid,
         IMS.YFS_INVENTORY_ITEM yii,
         IMS.YFS_ITEM yi
    WHERE yis.inventory_item_key(+) = yii.inventory_item_key
      AND yii.item_id(+) = yi.item_id
      AND yi.uom = 'EACH'
      AND yii.product_class = 'Good'
      AND yis.inventory_item_key = yid.inventory_item_key(+)
      AND yis.shipnode_key = yid.shipnode_key(+)
    GROUP BY
        yi.item_id,
        yis.inventory_item_key,
        yis.quantity,
        yi.status,
        yii.product_class,
        yi.uom,
        yis.shipnode_key
)
SELECT
    item_id,
    MAX(status) AS status,
    SUM(stock) AS stock,
    SUM(reserve) AS reserve,
    SUM(on_hand_qty) AS on_hand_qty,
    MAX(product_class) AS product_class,
    MAX(uom) AS uom,
    COUNT(DISTINCT shipnode_key) AS shipnode_count
FROM inventario_por_shipnode
GROUP BY item_id
ORDER BY item_id;
