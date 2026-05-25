-- AI Financial Tracking Database Initialization Script

CREATE DATABASE IF NOT EXISTS ai_finance_db;
USE ai_finance_db;

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    gaji_bulanan INT DEFAULT 0,
    total_tabungan INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Transactions Table
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    tipe ENUM('pemasukan', 'pengeluaran') NOT NULL,
    kategori VARCHAR(50) NOT NULL,
    nominal INT NOT NULL,
    tanggal TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Chat History Table (Conversation Memory)
CREATE TABLE IF NOT EXISTS chat_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    role ENUM('user', 'ai') NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    INDEX idx_user_recent (user_id, created_at DESC)
) ENGINE=InnoDB;

-- Seeding data user awal jika kosong
INSERT INTO users (id, nama, gaji_bulanan, total_tabungan)
SELECT 1, 'Rizky', 5000000, -1000000
FROM dual
WHERE NOT EXISTS (SELECT 1 FROM users WHERE id = 1);
