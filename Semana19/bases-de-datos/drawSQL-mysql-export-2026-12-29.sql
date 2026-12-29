CREATE TABLE `buyers`(
    `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    `email` VARCHAR(255) NOT NULL
);
ALTER TABLE
    `buyers` ADD UNIQUE `buyers_email_unique`(`email`);
CREATE TABLE `products`(
    `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    `code` VARCHAR(50) NOT NULL,
    `name` VARCHAR(150) NOT NULL,
    `price` DECIMAL(10, 2) NOT NULL,
    `entry_date` DATE NOT NULL,
    `brand` VARCHAR(100) NOT NULL,
    `stock_available` INT UNSIGNED NOT NULL
);
ALTER TABLE
    `products` ADD UNIQUE `products_code_unique`(`code`);
CREATE TABLE `invoices`(
    `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    `invoice_number` VARCHAR(50) NOT NULL,
    `purchase_date` DATETIME NOT NULL,
    `buyer_id` INT NOT NULL,
    `total_amount` DECIMAL(12, 2) NOT NULL
);
ALTER TABLE
    `invoices` ADD UNIQUE `invoices_invoice_number_unique`(`invoice_number`);
CREATE TABLE `products_per_invoice`(
    `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    `invoice_id` INT NOT NULL,
    `product_id` INT NOT NULL,
    `quantity` INT UNSIGNED NOT NULL,
    `total_amount` DECIMAL(12, 2) NOT NULL
);
ALTER TABLE
    `products_per_invoice` ADD UNIQUE `products_per_invoice_invoice_id_product_id_unique`(`invoice_id`, `product_id`);
CREATE TABLE `shopping_carts`(
    `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    `buyer_id` INT NOT NULL
);
ALTER TABLE
    `shopping_carts` ADD UNIQUE `shopping_carts_buyer_id_unique`(`buyer_id`);
CREATE TABLE `products_per_cart`(
    `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    `cart_id` INT NOT NULL,
    `product_id` INT NOT NULL,
    `quantity` INT UNSIGNED NOT NULL DEFAULT 1
);
ALTER TABLE
    `products_per_cart` ADD UNIQUE `products_per_cart_cart_id_product_id_unique`(`cart_id`, `product_id`);
ALTER TABLE
    `invoices` ADD CONSTRAINT `invoices_buyer_id_foreign` FOREIGN KEY(`buyer_id`) REFERENCES `buyers`(`id`);
ALTER TABLE
    `products_per_cart` ADD CONSTRAINT `products_per_cart_cart_id_foreign` FOREIGN KEY(`cart_id`) REFERENCES `shopping_carts`(`id`);
ALTER TABLE
    `products_per_invoice` ADD CONSTRAINT `products_per_invoice_invoice_id_foreign` FOREIGN KEY(`invoice_id`) REFERENCES `invoices`(`id`);
ALTER TABLE
    `products_per_cart` ADD CONSTRAINT `products_per_cart_product_id_foreign` FOREIGN KEY(`product_id`) REFERENCES `products`(`id`);
ALTER TABLE
    `products_per_invoice` ADD CONSTRAINT `products_per_invoice_product_id_foreign` FOREIGN KEY(`product_id`) REFERENCES `products`(`id`);
ALTER TABLE
    `shopping_carts` ADD CONSTRAINT `shopping_carts_buyer_id_foreign` FOREIGN KEY(`buyer_id`) REFERENCES `buyers`(`id`);