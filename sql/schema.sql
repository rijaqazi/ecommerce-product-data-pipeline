CREATE TABLE IF NOT EXISTS products (
 product_id TEXT PRIMARY KEY NOT NULL,
 product_name TEXT NOT NULL,
 category TEXT NOT NULL,
 price REAL NOT NULL CHECK(price >= 0),
 currency TEXT NOT NULL CHECK(currency='GBP'),
 availability TEXT NOT NULL CHECK(availability IN ('In Stock','Out of Stock')),
 stock_quantity INTEGER NOT NULL CHECK(stock_quantity>=0),
 rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
 product_url TEXT UNIQUE NOT NULL,
 image_url TEXT,
 extracted_at TEXT NOT NULL,
 CHECK((availability='In Stock')=(stock_quantity>0))
);
CREATE INDEX IF NOT EXISTS by_category ON products(category);
CREATE INDEX IF NOT EXISTS by_price ON products(price);
CREATE INDEX IF NOT EXISTS by_rating ON products(rating);
