# AI-Powered Financial Tracking Dashboard (AI Financial Advisor)

Dokumentasi ini disusun sebagai *blueprint* dan spesifikasi teknis *end-to-end* untuk sistem pengelolaan keuangan cerdas berbasis AI Agent. Proyek dirancang untuk memenuhi standar industri *AI Engineering Enterprise* dengan mengintegrasikan ekosistem *Full-Stack Development* modern, *Large Language Models* (LLM), dan arsitektur backend terpisah (*decoupled architecture*).

---

# 1. Tujuan Proyek (Project Objectives)

## 1.1 Solusi Otomasi Finansial
Mengatasi kelemahan pencatatan keuangan manual dengan memanfaatkan *Natural Language Processing* (NLP), sehingga pengguna dapat mencatat transaksi keuangan menggunakan bahasa natural melalui percakapan.

## 1.2 AI Agentic Execution
Mengembangkan AI Agent yang mampu melakukan tindakan (*action-oriented execution*) secara otomatis, seperti:

- Validasi data transaksi
- Perhitungan *running balance*
- Operasi CRUD (*Create, Read, Update, Delete*)
- Analisis kondisi keuangan pengguna
- Pemberian peringatan pengeluaran (*budget alert*)

## 1.3 Arsitektur Enterprise
Menerapkan arsitektur *multi-tier* yang memisahkan:

- Frontend Layer
- Backend API Layer
- AI Middleware Layer
- Database Layer

Arsitektur dirancang agar:

- Aman (*secure*)
- Mudah dikembangkan (*scalable*)
- Mudah dipelihara (*maintainable*)
- Siap produksi (*production-ready*)

## 1.4 Akurasi dan Kontrol Ketat
Mengurangi risiko halusinasi model AI dengan pendekatan:

- Parameter `temperature = 0.0`
- Validasi logika bisnis di backend
- Validasi skema data
- Eksekusi transaksi melalui sistem tool calling terkontrol

---

# 2. Business Workflow

Sistem bekerja menggunakan pola *Reasoning and Acting (ReAct)*, di mana AI melakukan analisis terlebih dahulu sebelum mengeksekusi aksi.

## 2.1 Workflow Diagram

```mermaid
graph TD
    A[Pengguna menginput teks natural finansial] --> B[Frontend Next.js mengirim request JSON ke FastAPI]
    B --> C[FastAPI meneruskan request ke Gemini 2.5 Flash]
    C --> D{AI melakukan reasoning terhadap intent pengguna}

    D -- Mengatur Gaji --> E[Tool: set_gaji_bulanan]
    D -- Mencatat Transaksi --> F[Tool: catat_transaksi]
    D -- Memeriksa Saldo --> G[Tool: cek_status_keuangan]

    E --> H[Backend menjalankan query SQL]
    F --> H
    G --> H

    H --> I{Validasi bisnis}

    I -- Pengeluaran > Gaji --> J[Generate Budget Alert]
    I -- Normal --> K[Generate Success Response]

    J --> L[AI menyusun narasi response]
    K --> L

    L --> M[Frontend memperbarui UI secara real-time]
```

---

# 3. System Architecture

Aplikasi menggunakan pendekatan *Decoupled Architecture* yang memisahkan antara UI, AI middleware, dan database engine.

## 3.1 Architecture Diagram

```mermaid
graph LR

    subgraph Frontend_Layer [Frontend Layer]
        NextJS[Next.js 14+]
        React[React]
        TQ[TanStack Query]
        TW[Tailwind CSS]
    end

    subgraph Backend_Layer [Backend API Layer]
        FastAPI[FastAPI]
        Uvicorn[Uvicorn]
    end

    subgraph AI_Layer [AI Middleware Layer]
        GeminiSDK[Google GenAI SDK]
        Gemini[(Gemini 2.5 Flash)]
    end

    subgraph Database_Layer [Database Layer]
        MySQL[(MySQL InnoDB)]
    end

    NextJS --> FastAPI
    FastAPI --> GeminiSDK
    GeminiSDK --> Gemini

    FastAPI --> MySQL
    MySQL --> FastAPI

    FastAPI --> NextJS
```

---

# 4. Database Design

Desain database menggunakan pendekatan relasional untuk menjaga konsistensi data dan mendukung pelacakan histori transaksi.

## 4.1 Entity Relationship Diagram (ERD)

```mermaid
erDiagram

    USERS {
        INT id PK
        VARCHAR nama
        INT gaji_bulanan
        INT total_tabungan
        TIMESTAMP created_at
    }

    TRANSACTIONS {
        INT id PK
        INT user_id FK
        ENUM tipe
        VARCHAR kategori
        INT nominal
        TIMESTAMP tanggal
    }

    USERS ||--o{ TRANSACTIONS : memiliki
```

---

# 5. Database Schema

## 5.1 Users Table

```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    gaji_bulanan INT DEFAULT 0,
    total_tabungan INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
```

## 5.2 Transactions Table

```sql
CREATE TABLE transactions (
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
```

---

# 6. Teknologi yang Digunakan

| Layer | Teknologi |
|---|---|
| Frontend | Next.js 14 + React |
| Styling | Tailwind CSS |
| State Management | TanStack Query |
| Backend API | FastAPI |
| ASGI Server | Uvicorn |
| AI SDK | Google GenAI SDK |
| LLM Model | Gemini 2.5 Flash |
| Database | MySQL InnoDB |
| ORM / Query Layer | SQLAlchemy / Raw SQL |
| Containerization | Docker |
| Reverse Proxy | Nginx |
| Authentication | JWT Authentication |

---

# 7. AI Agent Design

## 7.1 AI Agent Responsibilities

AI Agent bertugas untuk:

- Memahami intent pengguna
- Mengekstraksi data transaksi
- Melakukan validasi format
- Memanggil backend tools
- Menyusun response natural language
- Memberikan insight finansial sederhana

## 7.2 Tool Calling System

Contoh tools yang tersedia:

| Tool | Fungsi |
|---|---|
| `set_gaji_bulanan()` | Mengatur gaji bulanan pengguna |
| `catat_transaksi()` | Menambahkan transaksi |
| `cek_status_keuangan()` | Mengecek kondisi keuangan |
| `ambil_riwayat_transaksi()` | Mengambil histori transaksi |
| `hapus_transaksi()` | Menghapus transaksi tertentu |

---

# 8. API Contract

## 8.1 Endpoint Chat AI

### Request

```http
POST /api/chat
Content-Type: application/json
```

### Request Body

```json
{
  "user_id": 1,
  "message": "Saya membeli kopi 25000 hari ini"
}
```

### Response

```json
{
  "success": true,
  "response": "Pengeluaran sebesar Rp25.000 untuk kategori kopi berhasil dicatat.",
  "data": {
    "saldo_tersisa": 475000
  }
}
```

---

# 9. Frontend Features

## 9.1 Dashboard Features

- Ringkasan saldo
- Statistik pemasukan dan pengeluaran
- Grafik finansial
- Riwayat transaksi
- AI Chat Assistant
- Budget warning system

## 9.2 UI Principles

Frontend dirancang dengan prinsip:

- Responsive Design
- Real-Time Interaction
- Minimalist Dashboard
- Mobile Friendly
- Accessible UI

---

# 10. Security Considerations

## 10.1 Backend Security

- JWT Authentication
- Input Validation
- SQL Injection Prevention
- Rate Limiting
- Secure Environment Variables

## 10.2 AI Safety

- Temperature `0.0`
- Tool whitelist validation
- Structured response schema
- Backend-side transaction validation

---

# 11. Deployment Architecture

## 11.1 Production Stack

```text
Client Browser
      ↓
Nginx Reverse Proxy
      ↓
Next.js Frontend
      ↓
FastAPI Backend
      ↓
Gemini AI SDK
      ↓
MySQL Database
```

## 11.2 Deployment Tools

- Docker
- Docker Compose
- Nginx
- PM2 (optional)
- GitHub Actions CI/CD

---

# 12. Future Improvements

## 12.1 Planned Features

- OCR Struk Belanja
- Voice Financial Assistant
- AI Financial Recommendation
- Multi-user Workspace
- Export PDF & Excel
- Predictive Spending Analysis

## 12.2 Advanced AI Features

- RAG (Retrieval-Augmented Generation)
- Memory-based AI Context
- Personalized Financial Insights
- Autonomous Financial Planning

---

# 13. Kesimpulan

AI-Powered Financial Tracking Dashboard merupakan implementasi modern dari sistem pengelolaan finansial berbasis AI Agent yang menggabungkan:

- Full-stack architecture
- Natural language interaction
- AI tool calling
- Relational database system
- Real-time dashboard
- Enterprise backend engineering

Sistem ini dirancang tidak hanya sebagai aplikasi pencatatan keuangan, tetapi juga sebagai demonstrasi implementasi AI Engineering modern yang siap dikembangkan ke skala produksi industri.