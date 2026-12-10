-- Personal Finance Management System (3NF Normalized MySQL 8.0 Schema)
-- Currency: INR (₹) | Academic Reference Schema

CREATE DATABASE IF NOT EXISTS pfms_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE pfms_db;

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    monthly_income DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    category_id INT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    type ENUM('Essential', 'Discretionary') NOT NULL,
    default_budget_limit DECIMAL(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    txn_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category_id INT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    txn_type ENUM('Income', 'Expense') NOT NULL,
    description VARCHAR(255) NOT NULL,
    txn_date DATE NOT NULL,
    is_anomaly BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT fk_txn_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_txn_category FOREIGN KEY (category_id) REFERENCES categories(category_id),
    INDEX idx_txn_user_date (user_id, txn_date),
    INDEX idx_txn_user_category (user_id, category_id)
);

CREATE TABLE IF NOT EXISTS goals (
    goal_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(100) NOT NULL,
    target_amount DECIMAL(12, 2) NOT NULL,
    current_saved DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    deadline DATE NOT NULL,
    expected_return_rate DECIMAL(5, 2) NOT NULL DEFAULT 8.00,
    CONSTRAINT fk_goal_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS monthly_budgets (
    budget_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category_id INT NOT NULL,
    month_year VARCHAR(7) NOT NULL,
    limit_amount DECIMAL(10, 2) NOT NULL,
    CONSTRAINT fk_budget_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_budget_category FOREIGN KEY (category_id) REFERENCES categories(category_id),
    UNIQUE KEY uq_user_cat_month (user_id, category_id, month_year)
);
