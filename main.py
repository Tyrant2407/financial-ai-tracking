import os
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google import genai
from google.genai import types
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

# 1. Inisialisasi Environment & Framework
load_dotenv()
print("URL Database saya:", os.getenv("DATABASE_URL"))

app = FastAPI(title="AI Financial Backend API")

gemini_key = os.getenv("GEMINI_API_KEY")
client = None
if gemini_key:
    try:
        client = genai.Client(api_key=gemini_key)
    except Exception as e:
        print(f"Warning: Gemini Client gagal diinisialisasi dengan key: {e}")
else:
    try:
        client = genai.Client()
    except Exception as e:
        print(f"Warning: Gemini Client gagal diinisialisasi: {e}")

# konfigurasi CORS:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Di environment produksi, ganti dengan domain Next.js Anda
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Fungsi Koneksi Database MySQL
def get_db_connection():
    try:
        # Gunakan connection string tunggal
        conn = psycopg2.connect(os.getenv("DATABASE_URL"))
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        raise HTTPException(status_code=500, detail="Database connection error")

# ==========================================
# 3. KUMPULAN ALAT AI (AI AGENT TOOLS)
# ==========================================

def set_gaji_bulanan(user_id: int, nominal: int) -> str:
    """Mengatur gaji atau pemasukan bulanan utama pengguna dan menambahkannya ke total tabungan."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Update gaji bulanan dan tambahkan nominal tersebut ke tabungan kas saat ini
        cursor.execute(
            "UPDATE users SET gaji_bulanan = %s, total_tabungan = total_tabungan + %s WHERE id = %s",
            (nominal, nominal, user_id)
        )
        conn.commit()
        return f"Berhasil! Gaji bulanan diatur menjadi Rp{nominal} dan telah ditambahkan ke tabungan."
    except Exception as e:
        conn.rollback()
        return f"Gagal mengatur gaji: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def catat_transaksi(user_id: int, tipe: str, kategori: str, nominal: int) -> str:
    """Mencatat transaksi baru dan menghitung sisa tabungan."""
    conn = get_db_connection()
    # PENTING: Gunakan RealDictCursor sebagai pengganti dictionary=True
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # A. Cek data user
        cursor.execute("SELECT gaji_bulanan, total_tabungan FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return "Pengguna tidak ditemukan."

        gaji_bulanan = user['gaji_bulanan']
        
        # B. Hitung perubahan tabungan
        if tipe == "pengeluaran":
            query_update = "UPDATE users SET total_tabungan = total_tabungan - %s WHERE id = %s"
        else:
            query_update = "UPDATE users SET total_tabungan = total_tabungan + %s WHERE id = %s"
        
        # C. Insert riwayat transaksi & Update saldo
        cursor.execute(
            "INSERT INTO transactions (user_id, tipe, kategori, nominal) VALUES (%s, %s, %s, %s)",
            (user_id, tipe, kategori, nominal)
        )
        cursor.execute(query_update, (nominal, user_id))
        
        # D. Logika Overspending (Hanya untuk pengeluaran)
        pesan_tambahan = ""
        if tipe == "pengeluaran":
            cursor.execute(
                "SELECT SUM(nominal) as total_keluar FROM transactions WHERE user_id = %s AND tipe = 'pengeluaran'", 
                (user_id,)
            )
            hasil_pengeluaran = cursor.fetchone()
            total_keluar = hasil_pengeluaran['total_keluar'] or 0
            
            if gaji_bulanan > 0 and total_keluar > gaji_bulanan:
                pesan_tambahan = f" ⚠️ PERINGATAN: Total pengeluaran Anda (Rp{total_keluar}) telah melebihi batas gaji bulanan (Rp{gaji_bulanan})!"

        conn.commit()
        return f"Sukses mencatat {tipe} sebesar Rp{nominal} untuk {kategori}.{pesan_tambahan}"
        
    except Exception as e:
        conn.rollback()
        return f"Gagal mencatat transaksi: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def cek_status_keuangan(user_id: int) -> str:
    """Mengecek sisa uang/tabungan saat ini dan batas gaji bulanan pengguna."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("SELECT gaji_bulanan, total_tabungan FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        if user:
            return f"Saldo tabungan saat ini: Rp{user['total_tabungan']}. Gaji bulanan terdaftar: Rp{user['gaji_bulanan']}."
        return "Pengguna tidak ditemukan."
    finally:
        cursor.close()
        conn.close()

def ambil_riwayat_transaksi(user_id: int) -> str:
    """Mengambil histori/riwayat transaksi keuangan terbaru milik pengguna."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute(
            "SELECT id, tipe, kategori, nominal, tanggal FROM transactions WHERE user_id = %s ORDER BY tanggal DESC LIMIT 10",
            (user_id,)
        )
        rows = cursor.fetchall()
        if not rows:
            return "Belum ada riwayat transaksi."
        
        result = "Berikut adalah 10 transaksi terakhir Anda:\n"
        for r in rows:
            result += f"- ID: {r['id']} | {r['tanggal'].strftime('%Y-%m-%d %H:%M')} | {r['tipe'].capitalize()} | {r['kategori']} | Rp{r['nominal']}\n"
        return result
    except Exception as e:
        return f"Gagal mengambil riwayat transaksi: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def hapus_transaksi(user_id: int, transaction_id: int) -> str:
    """Menghapus transaksi tertentu berdasarkan ID transaksi, dan menyesuaikan saldo tabungan."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Cari dulu transaksinya untuk verifikasi kepemilikan dan tipe/nominal
        cursor.execute(
            "SELECT tipe, nominal FROM transactions WHERE id = %s AND user_id = %s",
            (transaction_id, user_id)
        )
        transaction = cursor.fetchone()
        if not transaction:
            return f"Transaksi dengan ID {transaction_id} tidak ditemukan atau bukan milik Anda."
        
        tipe = transaction['tipe']
        nominal = transaction['nominal']
        
        # Hitung pengembalian saldo
        if tipe == "pengeluaran":
            query_update = "UPDATE users SET total_tabungan = total_tabungan + %s WHERE id = %s"
        else:
            query_update = "UPDATE users SET total_tabungan = total_tabungan - %s WHERE id = %s"
            
        cursor.execute(query_update, (nominal, user_id))
        cursor.execute("DELETE FROM transactions WHERE id = %s", (transaction_id,))
        conn.commit()
        return f"Berhasil menghapus transaksi ID {transaction_id} ({tipe} {nominal}). Saldo telah disesuaikan."
    except Exception as e:
        conn.rollback()
        return f"Gagal menghapus transaksi: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def get_analisis_tren(user_id: int) -> str:
    """Mengambil seluruh riwayat transaksi pengguna dan menghitung statistik lengkap:
    total pengeluaran per kategori, tren bulanan, dan perbandingan bulan ini vs bulan lalu.
    Gunakan fungsi ini saat pengguna meminta analisis tren, grafik, atau laporan keuangan.
    """
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute(
            """SELECT tipe, kategori, nominal,
                      TO_CHAR(tanggal, 'YYYY-MM') as bulan
               FROM transactions
               WHERE user_id = %s
               ORDER BY tanggal ASC""",
            (user_id,)
        )
        rows = cursor.fetchall()
        if not rows:
            return "Belum ada data transaksi untuk dianalisis."

        from collections import defaultdict
        from datetime import datetime

        # Pengeluaran per kategori (semua waktu)
        kategori_total: dict = defaultdict(int)
        # Pengeluaran per bulan
        bulan_total: dict = defaultdict(lambda: {"pemasukan": 0, "pengeluaran": 0})

        for r in rows:
            bulan = r['bulan']
            tipe  = r['tipe']
            nom   = int(r['nominal'])
            kat   = r['kategori'].capitalize()
            bulan_total[bulan][tipe] += nom
            if tipe == 'pengeluaran':
                kategori_total[kat] += nom

        # Urutkan bulan
        bulan_sorted = sorted(bulan_total.keys())
        bulan_ini    = bulan_sorted[-1] if bulan_sorted else None
        bulan_lalu   = bulan_sorted[-2] if len(bulan_sorted) >= 2 else None

        # Persentase perubahan pengeluaran bulan ini vs bulan lalu
        keluar_ini  = bulan_total[bulan_ini]['pengeluaran']  if bulan_ini  else 0
        keluar_lalu = bulan_total[bulan_lalu]['pengeluaran'] if bulan_lalu else 0
        if keluar_lalu > 0:
            delta_pct = round((keluar_ini - keluar_lalu) / keluar_lalu * 100, 1)
            delta_str = f"+{delta_pct}%" if delta_pct > 0 else f"{delta_pct}%"
        else:
            delta_str = "Data bulan lalu tidak tersedia"

        # Susun laporan teks untuk AI
        laporan  = f"=== LAPORAN STATISTIK KEUANGAN (User ID: {user_id}) ===\n\n"
        laporan += "📊 PENGELUARAN PER KATEGORI (Semua Waktu):\n"
        for kat, total in sorted(kategori_total.items(), key=lambda x: -x[1]):
            laporan += f"  - {kat}: Rp{total:,}\n"

        laporan += "\n📅 TREN BULANAN:\n"
        for b in bulan_sorted:
            d = bulan_total[b]
            laporan += f"  [{b}] Pemasukan: Rp{d['pemasukan']:,} | Pengeluaran: Rp{d['pengeluaran']:,}\n"

        laporan += f"\n📈 PERUBAHAN PENGELUARAN ({bulan_lalu or 'N/A'} → {bulan_ini or 'N/A'}): {delta_str}\n"
        laporan += f"  Pengeluaran bulan ini : Rp{keluar_ini:,}\n"
        laporan += f"  Pengeluaran bulan lalu: Rp{keluar_lalu:,}\n"

        if kategori_total:
            top_kat = max(kategori_total, key=lambda k: kategori_total[k])
            laporan += f"\n🔴 Kategori pengeluaran tertinggi: {top_kat} (Rp{kategori_total[top_kat]:,})\n"

        return laporan
    except Exception as e:
        return f"Gagal menganalisis tren: {str(e)}"
    finally:
        cursor.close()
        conn.close()

# Daftarkan tools ke array
kumpulan_tools = [set_gaji_bulanan, catat_transaksi, cek_status_keuangan, ambil_riwayat_transaksi, hapus_transaksi, get_analisis_tren]


# ==========================================
# 4. REST API ENDPOINTS (JALUR KOMUNIKASI FRONTEND)
# ==========================================

# Skema data yang diterima dari Frontend Next.js
class ChatRequest(BaseModel):
    user_id: int
    pesan: str

@app.post("/api/chat")
async def chat_dengan_agen(request: ChatRequest):
    if not client:
        raise HTTPException(
            status_code=500,
            detail="Gemini AI Client tidak aktif karena GEMINI_API_KEY belum dikonfigurasi di file .env backend."
        )
    try:
        # =============================================
        # A. MUAT MEMORI PERCAKAPAN DARI DATABASE
        # =============================================
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute(
            """SELECT role, message FROM chat_history
               WHERE user_id = %s
               ORDER BY created_at DESC
               LIMIT 10""",
            (request.user_id,)
        )
        # Hasil query DESC, balik urutannya agar kronologis (lama → baru)
        riwayat_rows = list(reversed(cursor.fetchall()))

        # Susun konteks percakapan masa lalu menjadi teks naratif
        konteks_memori = ""
        if riwayat_rows:
            konteks_memori = "\n[RIWAYAT PERCAKAPAN TERAKHIR]\n"
            for row in riwayat_rows:
                label = "Pengguna" if row['role'] == 'user' else "AI"
                konteks_memori += f"{label}: {row['message']}\n"
            konteks_memori += "[AKHIR RIWAYAT]\n\n"

        # =============================================
        # B. KIRIM KE GEMINI DENGAN KONTEKS MEMORI
        # =============================================
        agent_config = types.GenerateContentConfig(
            tools=kumpulan_tools,
            temperature=0.0
        )

        chat = client.chats.create(model='gemini-2.5-flash', config=agent_config)

        prompt_sistem = (
            f"[SISTEM] Anda adalah asisten keuangan AI. "
            f"Anda sedang melayani pengguna dengan ID: {request.user_id}. "
            f"Jangan pernah menanyakan ID kepada pengguna. Langsung gunakan ID ini saat memanggil fungsi.\n"
            f"{konteks_memori}"
            f"[PESAN PENGGUNA SAAT INI] {request.pesan}"
        )

        response = chat.send_message(prompt_sistem)
        ai_response_text = response.text.strip()

        # =============================================
        # C. SIMPAN PESAN BARU KE DATABASE
        # =============================================
        cursor.execute(
            "INSERT INTO chat_history (user_id, role, message) VALUES (%s, 'user', %s)",
            (request.user_id, request.pesan)
        )
        cursor.execute(
            "INSERT INTO chat_history (user_id, role, message) VALUES (%s, 'ai', %s)",
            (request.user_id, ai_response_text)
        )
        conn.commit()
        cursor.close()
        conn.close()

        return {
            "status": "success",
            "ai_response": ai_response_text
        }

    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg or "quota" in error_msg.lower():
            raise HTTPException(
                status_code=429,
                detail="Mohon maaf, kuota penggunaan AI saat ini sedang penuh atau telah mencapai batas. Silakan coba kembali beberapa saat lagi."
            )
        elif "API_KEY" in error_msg:
            raise HTTPException(
                status_code=500,
                detail="Konfigurasi sistem AI bermasalah (Kunci API tidak valid). Silakan hubungi administrator."
            )
        else:
            print(f"Internal Chat Error: {error_msg}")
            raise HTTPException(
                status_code=500,
                detail="Sistem AI kami sedang mengalami gangguan internal. Mohon coba beberapa saat lagi."
            )

@app.get("/api/users/{user_id}")
async def get_user(user_id: int):
    conn = get_db_connection()
    # PERUBAHAN: Gunakan RealDictCursor, bukan dictionary=True
    cursor = conn.cursor(cursor_factory=RealDictCursor) 
    try:
        cursor.execute("SELECT id, nama, gaji_bulanan, total_tabungan FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan")
            
        return dict(user)
    except Exception as e:
        print(f"Error di get_user: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.get("/api/transactions/{user_id}")
async def get_transactions(user_id: int):
    conn = get_db_connection()
    # PERUBAHAN: Gunakan RealDictCursor, bukan dictionary=True
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("SELECT * FROM transactions WHERE user_id = %s ORDER BY tanggal DESC", (user_id,))
        transactions = cursor.fetchall()
        
        # Konversi objek tanggal PostgreSQL menjadi string ISO agar bisa dibaca JSON/Next.js
        hasil = []
        for row in transactions:
            row_dict = dict(row)
            if 'tanggal' in row_dict and row_dict['tanggal']:
                row_dict['tanggal'] = row_dict['tanggal'].isoformat()
            hasil.append(row_dict)
            
        return hasil
    except Exception as e:
        print(f"Error di get_transactions: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()
        
@app.delete("/api/transactions/{user_id}/{transaction_id}")
async def delete_transaction(user_id: int, transaction_id: int):
    res = hapus_transaksi(user_id, transaction_id)
    if "Berhasil" in res:
        return {"status": "success", "message": res}
    else:
        raise HTTPException(status_code=400, detail=res)


# ==========================================
# 5. ENDPOINT: CONVERSATION MEMORY
# ==========================================

@app.get("/api/chat-history/{user_id}")
async def get_chat_history(user_id: int):
    """Mengambil riwayat percakapan terakhir dari database untuk ditampilkan di frontend."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute(
            """SELECT role, message, created_at FROM chat_history
               WHERE user_id = %s
               ORDER BY created_at ASC
               LIMIT 50""",
            (user_id,)
        )
        history = cursor.fetchall()
        return history
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.delete("/api/chat-history/{user_id}")
async def clear_chat_history(user_id: int):
    """Menghapus seluruh riwayat percakapan pengguna (reset memory)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM chat_history WHERE user_id = %s", (user_id,))
        conn.commit()
        return {"status": "success", "message": f"Riwayat percakapan user {user_id} berhasil dihapus."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ==========================================
# 6. ENDPOINT: ANALISIS TREN FINANSIAL (AI ANALYST)
# ==========================================

class AnalisisTrenRequest(BaseModel):
    user_id: int

@app.post("/api/analisis-tren")
async def analisis_tren(request: AnalisisTrenRequest):
    """Endpoint khusus untuk analisis tren finansial.
    Menggunakan AI dengan system prompt analis data keuangan yang menghasilkan:
    - Total pengeluaran per kategori
    - Persentase perubahan dari bulan lalu
    - Rekomendasi penghematan berdasarkan kategori tertinggi
    """
    if not client:
        raise HTTPException(status_code=500, detail="Gemini AI Client tidak aktif.")
    try:
        # Ambil data statistik dari database terlebih dahulu
        data_statistik = get_analisis_tren(request.user_id)

        # System prompt khusus: AI berperan sebagai analis data keuangan
        system_prompt = (
            "Anda adalah analis data keuangan senior yang ahli dalam memberikan wawasan bisnis."
            " Tugas Anda adalah menganalisis data keuangan pengguna dan memberikan laporan terstruktur."
            " JANGAN hanya memberikan narasi. Wajib berikan:\n"
            "1. Ringkasan statistik total pengeluaran per kategori (urutkan dari tertinggi).\n"
            "2. Analisis tren: apakah pengeluaran naik atau turun dari bulan lalu (sebutkan persentasenya).\n"
            "3. Minimal 2 rekomendasi penghematan spesifik berdasarkan kategori dengan pengeluaran tertinggi.\n"
            "4. Skor kesehatan keuangan (skala 1-10) beserta penjelasan singkat.\n"
            "Gunakan emoji yang relevan dan format yang mudah dibaca."
        )

        agent_config = types.GenerateContentConfig(
            tools=[get_analisis_tren],
            temperature=0.3,
            system_instruction=system_prompt
        )

        chat = client.chats.create(model='gemini-2.5-flash', config=agent_config)

        prompt_user = (
            f"[SISTEM] Analisis keuangan untuk pengguna ID: {request.user_id}. "
            f"Data statistik yang sudah dikumpulkan dari database:\n\n{data_statistik}\n\n"
            f"Berikan analisis tren lengkap berdasarkan data di atas."
        )

        response = chat.send_message(prompt_user)
        return {
            "status": "success",
            "analisis": response.text.strip(),
            "data_statistik": data_statistik
        }
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg or "quota" in error_msg.lower():
            raise HTTPException(
                status_code=429,
                detail="Mohon maaf, kuota penggunaan AI saat ini sedang penuh atau telah mencapai batas. Silakan coba kembali beberapa saat lagi."
            )
        elif "API_KEY" in error_msg:
            raise HTTPException(
                status_code=500,
                detail="Konfigurasi sistem AI bermasalah (Kunci API tidak valid). Silakan hubungi administrator."
            )
        else:
            print(f"Internal Analisis Error: {error_msg}")
            raise HTTPException(
                status_code=500,
                detail="Sistem AI kami sedang mengalami gangguan internal. Mohon coba beberapa saat lagi."
            )

# ==========================================
# 7. ENDPOINT: TRANSAKSI TERJADWAL & OTOMATISASI
# ==========================================

class ScheduledTransactionRequest(BaseModel):
    user_id: int
    kategori: str
    tipe: str
    nominal: int
    hari_eksekusi: int

@app.post("/api/scheduled")
async def create_scheduled_transaction(request: ScheduledTransactionRequest):
    """Menyimpan jadwal transaksi baru dari frontend."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute(
            """INSERT INTO scheduled_transactions (user_id, tipe, kategori, nominal, hari_eksekusi) 
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (request.user_id, request.tipe, request.kategori, request.nominal, request.hari_eksekusi)
        )
        new_id = cursor.fetchone()['id']
        conn.commit()
        return {"status": "success", "message": "Jadwal transaksi berhasil disimpan.", "id": new_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.get("/api/scheduled/{user_id}")
async def get_scheduled_transactions(user_id: int):
    """Mengambil semua jadwal transaksi rutin pengguna."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute(
            "SELECT id, tipe, kategori, nominal, hari_eksekusi FROM scheduled_transactions WHERE user_id = %s",
            (user_id,)
        )
        jadwal = cursor.fetchall()
        return jadwal
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

def check_and_execute_scheduled_tasks():
    """Fungsi latar belakang untuk memeriksa dan mengeksekusi transaksi terjadwal."""
    from datetime import datetime
    today = datetime.now()
    hari_ini = today.day
    bulan_ini = today.strftime("%Y-%m")
    
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Ambil semua transaksi jadwal yang jatuh tempo hari ini
        cursor.execute(
            "SELECT id, user_id, tipe, kategori, nominal FROM scheduled_transactions WHERE hari_eksekusi = %s",
            (hari_ini,)
        )
        jadwal_list = cursor.fetchall()
        
        for jadwal in jadwal_list:
            jadwal_id = jadwal['id']
            # Cek di scheduled_logs apakah sudah dieksekusi bulan ini
            cursor.execute(
                "SELECT status FROM scheduled_logs WHERE scheduled_id = %s AND bulan_periode = %s",
                (jadwal_id, bulan_ini)
            )
            log = cursor.fetchone()
            
            # Jika belum ada log sama sekali untuk bulan ini, atau statusnya 'pending'
            if not log or log['status'] == 'pending':
                try:
                    # 1. Insert transaksi ke tabel transactions utama
                    cursor.execute(
                        "INSERT INTO transactions (user_id, tipe, kategori, nominal) VALUES (%s, %s, %s, %s)",
                        (jadwal['user_id'], jadwal['tipe'], jadwal['kategori'], jadwal['nominal'])
                    )
                    
                    # 2. Update saldo users
                    if jadwal['tipe'] == "pengeluaran":
                        cursor.execute("UPDATE users SET total_tabungan = total_tabungan - %s WHERE id = %s", 
                                       (jadwal['nominal'], jadwal['user_id']))
                    else:
                        cursor.execute("UPDATE users SET total_tabungan = total_tabungan + %s WHERE id = %s", 
                                       (jadwal['nominal'], jadwal['user_id']))
                                       
                    # 3. Update atau Insert log menjadi 'paid'
                    if log:
                        cursor.execute(
                            "UPDATE scheduled_logs SET status = 'paid', tanggal_eksekusi = CURRENT_TIMESTAMP WHERE scheduled_id = %s AND bulan_periode = %s",
                            (jadwal_id, bulan_ini)
                        )
                    else:
                        cursor.execute(
                            "INSERT INTO scheduled_logs (scheduled_id, bulan_periode, status, tanggal_eksekusi) VALUES (%s, %s, 'paid', CURRENT_TIMESTAMP)",
                            (jadwal_id, bulan_ini)
                        )
                    
                    conn.commit()
                    print(f"Jadwal {jadwal_id} berhasil dieksekusi untuk bulan {bulan_ini}.")
                except Exception as inner_e:
                    conn.rollback()
                    print(f"Gagal mengeksekusi jadwal {jadwal_id}: {inner_e}")
                    
    except Exception as e:
        print(f"Error check_and_execute_scheduled_tasks: {e}")
    finally:
        cursor.close()
        conn.close()

@app.get("/api/cron/execute-scheduled")
async def trigger_scheduled_tasks():
    """Endpoint Cron Job untuk Vercel Serverless. Akan memanggil fungsi otomatisasi latar belakang."""
    check_and_execute_scheduled_tasks()
    return {"status": "success", "message": "Pengecekan transaksi terjadwal selesai dijalankan."}