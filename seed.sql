SET NAMES utf8mb4;
SET @now = NOW();
SET @root = (SELECT id FROM PFXeasystore_categories WHERE alias='root' LIMIT 1);

INSERT INTO PFXeasystore_categories (title, alias, description, parent_id, lft, rgt, level, path, published, access, ordering, language, created, modified) VALUES
('Apparel','apparel','<p>Clothing for every day.</p>',@root,1,2,1,'apparel',1,1,1,'*',@now,@now),
('Accessories','accessories','<p>Bags, watches and more.</p>',@root,3,4,1,'accessories',1,1,2,'*',@now,@now),
('Home & Living','home-living','<p>Make your space yours.</p>',@root,5,6,1,'home-living',1,1,3,'*',@now,@now),
('Electronics','electronics','<p>Gadgets and gear.</p>',@root,7,8,1,'electronics',1,1,4,'*',@now,@now);
UPDATE PFXeasystore_categories SET rgt=9 WHERE id=@root;

INSERT INTO PFXeasystore_brands (title, alias, published, access, ordering, created, language) VALUES
('Northwind','northwind',1,1,1,@now,'*'),('Acme Co','acme-co',1,1,2,@now,'*'),('Lumen','lumen',1,1,3,@now,'*');

INSERT INTO PFXeasystore_tags (title, alias, published, access, ordering, created, language) VALUES
('New','new',1,1,1,@now,'*'),('Best Seller','best-seller',1,1,2,@now,'*'),('Eco','eco',1,1,3,@now,'*');

INSERT INTO PFXeasystore_products
(title, alias, description, catid, brand_id, weight, unit, regular_price, has_sale, is_taxable, featured, is_tracking_inventory, inventory_status, quantity, sku, discount_type, discount_value, published, access, ordering, language, created, modified) VALUES
('Classic Cotton T-Shirt','classic-cotton-t-shirt','<p>Soft 100% cotton tee with a relaxed fit.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='apparel'),(SELECT id FROM PFXeasystore_brands WHERE alias='northwind'),'0.25','kg',24.00,0,1,1,1,1,120,'TS-001','percent',NULL,1,1,1,'*',@now,@now),
('Slim Fit Denim Jeans','slim-fit-denim-jeans','<p>Stretch denim, mid-rise, slim leg.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='apparel'),(SELECT id FROM PFXeasystore_brands WHERE alias='northwind'),'0.7','kg',69.00,1,1,0,1,1,60,'JN-002','percent',15,1,1,2,'*',@now,@now),
('Hooded Fleece Sweatshirt','hooded-fleece-sweatshirt','<p>Warm brushed-fleece hoodie.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='apparel'),(SELECT id FROM PFXeasystore_brands WHERE alias='acme-co'),'0.6','kg',54.50,0,1,1,1,1,80,'HD-003','percent',NULL,1,1,3,'*',@now,@now),
('Leather Crossbody Bag','leather-crossbody-bag','<p>Full-grain leather with adjustable strap.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='accessories'),(SELECT id FROM PFXeasystore_brands WHERE alias='acme-co'),'0.5','kg',129.00,1,1,1,1,1,25,'BG-004','percent',20,1,1,4,'*',@now,@now),
('Minimalist Wrist Watch','minimalist-wrist-watch','<p>Stainless steel case, sapphire glass.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='accessories'),(SELECT id FROM PFXeasystore_brands WHERE alias='lumen'),'0.1','kg',189.00,0,1,0,1,1,40,'WT-005','percent',NULL,1,1,5,'*',@now,@now),
('Polarized Sunglasses','polarized-sunglasses','<p>UV400 polarized lenses.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='accessories'),(SELECT id FROM PFXeasystore_brands WHERE alias='lumen'),'0.05','kg',45.00,0,1,0,1,1,90,'SG-006','percent',NULL,1,1,6,'*',@now,@now),
('Ceramic Coffee Mug Set','ceramic-coffee-mug-set','<p>Set of 4 handmade ceramic mugs.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='home-living'),(SELECT id FROM PFXeasystore_brands WHERE alias='northwind'),'1.2','kg',38.00,0,1,1,1,1,70,'MG-007','percent',NULL,1,1,7,'*',@now,@now),
('Soy Wax Scented Candle','soy-wax-scented-candle','<p>Hand-poured, 40-hour burn time.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='home-living'),(SELECT id FROM PFXeasystore_brands WHERE alias='acme-co'),'0.4','kg',19.00,1,1,0,1,1,150,'CD-008','percent',10,1,1,8,'*',@now,@now),
('Linen Throw Blanket','linen-throw-blanket','<p>Breathable stonewashed linen.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='home-living'),(SELECT id FROM PFXeasystore_brands WHERE alias='northwind'),'0.9','kg',79.00,0,1,0,1,1,35,'BL-009','percent',NULL,1,1,9,'*',@now,@now),
('Wireless Earbuds','wireless-earbuds','<p>Bluetooth 5.3, 30h battery with case.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='electronics'),(SELECT id FROM PFXeasystore_brands WHERE alias='lumen'),'0.06','kg',99.00,1,1,1,1,1,200,'EB-010','percent',25,1,1,10,'*',@now,@now),
('Portable Power Bank 20000mAh','portable-power-bank-20000mah','<p>Fast charging, dual USB-C.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='electronics'),(SELECT id FROM PFXeasystore_brands WHERE alias='acme-co'),'0.45','kg',49.00,0,1,0,1,1,110,'PB-011','percent',NULL,1,1,11,'*',@now,@now),
('Mechanical Keyboard','mechanical-keyboard','<p>Hot-swappable switches, RGB backlight.</p>',(SELECT id FROM PFXeasystore_categories WHERE alias='electronics'),(SELECT id FROM PFXeasystore_brands WHERE alias='lumen'),'0.9','kg',119.00,0,1,0,1,1,0,'KB-012','percent',NULL,1,1,12,'*',@now,@now);

INSERT INTO PFXeasystore_product_tag_map (product_id, tag_id)
SELECT p.id, t.id FROM PFXeasystore_products p JOIN PFXeasystore_tags t
 ON (t.alias='new' AND p.sku IN ('HD-003','EB-010','KB-012'))
 OR (t.alias='best-seller' AND p.sku IN ('TS-001','BG-004','MG-007'))
 OR (t.alias='eco' AND p.sku IN ('CD-008','BL-009','TS-001'));
