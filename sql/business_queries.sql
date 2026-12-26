SELECT category, count(*) AS products FROM products GROUP BY category ORDER BY products DESC;
SELECT category, round(avg(price),2) AS mean_gbp FROM products GROUP BY category ORDER BY mean_gbp DESC;
SELECT product_name,price FROM products ORDER BY price DESC LIMIT 10;
SELECT product_name,rating FROM products WHERE rating=(SELECT max(rating) FROM products);
SELECT product_name,stock_quantity FROM products WHERE stock_quantity<=3 ORDER BY stock_quantity;
SELECT rating,count(*) AS products FROM products GROUP BY rating ORDER BY rating;
-- Adjust the inclusive GBP limits as needed
SELECT product_name,price FROM products WHERE price BETWEEN 15 AND 25 ORDER BY price;
