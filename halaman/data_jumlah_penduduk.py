import streamlit as st
import pandas as pd
from supabase import create_client, Client
from model import fetch_data
import os
from dotenv import load_dotenv

load_dotenv()

# Koneksi ke Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv('SUPABASE_KEY')  # Menggunakan environment variable untuk keamanan
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Fungsi untuk mengecek apakah tahun sudah ada di tabel penduduk_tahunan
def check_year_exists(id_tahun):
    response = supabase.table("penduduk_tahunan").select("id_tahun").eq("id_tahun", id_tahun).execute()
    return len(response.data) > 0

# Fungsi untuk menambahkan tahun jika belum ada di tabel tahun
def add_year_if_not_exists(id_tahun):
    response = supabase.table("tahun").select("id_tahun").eq("id_tahun", id_tahun).execute()
    if len(response.data) == 0:  # Jika tahun belum ada, tambahkan
        supabase.table("tahun").insert({"id_tahun": id_tahun, "tahun": id_tahun}).execute()

# Fungsi untuk menambahkan data penduduk
def add_population_data(id_tahun, jumlah_penduduk, laki_laki, perempuan):
    try:
        response = supabase.table("penduduk_tahunan").insert({
            "id_tahun": int(id_tahun),  # Konversi ke integer
            "jumlah_penduduk": int(jumlah_penduduk),  # Konversi ke integer
            "laki_laki": int(laki_laki),  # Konversi ke integer
            "perempuan": int(perempuan)  # Konversi ke integer
        }).execute()
        
        # Cek apakah data berhasil ditambahkan
        if response.data:  # Jika ada data yang dikembalikan, berarti sukses
            return True, "Data berhasil ditambahkan!"
        else:
            return False, "Gagal menambahkan data: Tidak ada data yang dikembalikan."
    except Exception as e:
        return False, f"Gagal menambahkan data: {str(e)}"

# Fungsi untuk mengambil data penduduk
def get_population_data():
    penduduk_tahunan = fetch_data(
        table_name="penduduk_tahunan",
        feature_columns=["id_tahun"],
        target_columns=["jumlah_penduduk", "laki_laki", "perempuan"]
    )
    df = pd.DataFrame(penduduk_tahunan)
    df = df.reset_index(drop=True)
    # Mengganti NaN dan inf dengan nilai default
    df = df.replace([float("inf"), float("-inf")], 0).fillna(0)
    return df

# Fungsi untuk menghapus data
def delete_population_data(id_tahun):
    try:
        # Konversi id_tahun ke integer
        id_tahun = int(id_tahun)
        supabase.table("penduduk_tahunan").delete().eq("id_tahun", id_tahun).execute()
        st.success(f"Data untuk tahun {id_tahun} berhasil dihapus!")
    except Exception as e:
        st.error(f"Gagal menghapus data: {str(e)}")

# Fungsi untuk memperbarui data
def update_population_data(id_tahun, jumlah_penduduk, laki_laki, perempuan):
    try:
        supabase.table("penduduk_tahunan").update({
            "jumlah_penduduk": int(jumlah_penduduk),  # Konversi ke integer
            "laki_laki": int(laki_laki),  # Konversi ke integer
            "perempuan": int(perempuan)  # Konversi ke integer
        }).eq("id_tahun", int(id_tahun)).execute()  # Konversi ke integer
        st.success(f"Data untuk tahun {id_tahun} berhasil diperbarui!")
    except Exception as e:
        st.error(f"Gagal memperbarui data: {str(e)}")

# Fungsi utama aplikasi
def app():
    st.header("Data Jumlah Penduduk di Kecamatan Sidareja")

    # Inisialisasi session state untuk form reset
    if 'form_key' not in st.session_state:
        st.session_state.form_key = 0

    # Ambil data penduduk
    df = get_population_data()
    
    # Cari tahun minimum yang ada di data
    min_year = df['id_tahun'].min() if not df.empty else 2024
    max_year = 3000
    cardcolumn1, cardcolumn2 = st.columns([1,0.55])
    with cardcolumn1:
        with st.expander("Rincian Data", expanded=True):
            # Tampilkan tabel dengan tombol hapus per baris
            col1, col2, col3, col4, col5= st.columns([0.8, 1, 1.1, 1, 1])
            with col1:
                st.write("Tahun")
            with col2:
                st.write("Laki-Laki")
            with col3:
                st.write("Perempuan")
            with col4:
                st.write("Total")
            with col5:
                st.write("Hapus") 

            # Dialog untuk konfirmasi update
            @st.dialog("Konfirmasi Perubahan")
            def confirm_update(id_tahun, laki_laki, perempuan):
                total = laki_laki + perempuan
                st.write(f"Apakah Anda yakin ingin memperbarui data untuk tahun {id_tahun}?")
                if st.button("Ya, Perbarui"):
                    update_population_data(id_tahun, total, laki_laki, perempuan)
                    st.rerun()

            # Dialog untuk konfirmasi hapus
            @st.dialog("Konfirmasi Penghapusan")
            def confirm_delete(id_tahun):
                st.write(f"Apakah Anda yakin ingin menghapus data untuk tahun {id_tahun}?")
                if st.button("Ya, Hapus"):
                    delete_population_data(id_tahun)
                    st.rerun()

            # Dialog untuk konfirmasi tambah
            @st.dialog("Konfirmasi Penambahan")
            def confirm_tambah(tahun_baru, laki_laki, perempuan):
                total = laki_laki + perempuan
                st.write(f"Apakah Anda yakin ingin menambahkan data untuk tahun {tahun_baru}?")
                if st.button("Ya, Tambah"):
                    success, message = add_population_data(tahun_baru, total, laki_laki, perempuan)
                    if success:
                        st.success(message)
                        # Reset form setelah berhasil menambah data
                        st.session_state.form_key += 1
                    else:
                        st.error(message)
                    st.rerun()

            # Tampilkan data dalam tabel
            for index, row in df.iterrows():
                with col1:
                    tahun = st.number_input("", value=int(row["id_tahun"]), key=f"tahun{index}", label_visibility='collapsed', step=1, format="%d")
                with col2:
                    laki_laki = st.number_input("", value=int(row["laki_laki"]), key=f"laki_{index}", label_visibility='collapsed', step=1, format="%d")
                with col3:
                    perempuan = st.number_input("", value=int(row["perempuan"]), key=f"perempuan_{index}", label_visibility='collapsed', step=1, format="%d")
                with col4:
                    # Hitung total otomatis dan tampilkan
                    total_otomatis = laki_laki + perempuan
                    total_display = st.number_input("", value=total_otomatis, key=f"total_{index}", label_visibility='collapsed', step=1, format="%d", disabled=True)
                with col5:
                    if st.button("Hapus", key=f"hapus_{index}"):
                        confirm_delete(int(row["id_tahun"]))  # Konversi ke integer

                # Jika ada perubahan data, tampilkan dialog konfirmasi update
                if (laki_laki != row["laki_laki"] or perempuan != row["perempuan"]):
                    confirm_update(row["id_tahun"], laki_laki, perempuan)

    # Form untuk menambahkan data baru
    st.subheader("Tambah Data Baru")

    # Gunakan kolom untuk layout form
    col1, col2 = st.columns([1, 2.5])
    with col1:
        # Buat form di dalam kolom
        with st.form(f"add_form_{st.session_state.form_key}"):
            # Gunakan kolom untuk input field
            input_col1, input_col2 = st.columns([1, 1])
            
            with input_col1:
                tahun_baru = st.number_input(
                    "Tahun", 
                    min_value=min_year,  # Gunakan nilai minimum dari data yang ada
                    max_value=max_year, 
                    step=1, 
                    format="%d", 
                    key=f"tahun_input_{st.session_state.form_key}"
                )
            
            with input_col2:
                st.write("") 
            
            # Input untuk jumlah penduduk
            laki_col, perem_col = st.columns(2)
            with laki_col:
                laki_laki = st.number_input(
                    "Laki-laki", 
                    min_value=0, 
                    step=1, 
                    key=f"laki_input_{st.session_state.form_key}"
                )
            
            with perem_col:
                perempuan = st.number_input(
                    "Perempuan", 
                    min_value=0, 
                    step=1, 
                    key=f"perempuan_input_{st.session_state.form_key}"
                )
            
            # Hitung total otomatis
            jumlah_penduduk = laki_laki + perempuan
            st.write(f"**Total Jumlah Penduduk:** {jumlah_penduduk}")
            
            # Tombol submit
            submit_button = st.form_submit_button("Tambah Data")
            
            # Logika setelah submit
            if submit_button:
                if jumlah_penduduk == 0:
                    st.error("Jumlah penduduk tidak boleh nol!")
                elif check_year_exists(tahun_baru):
                    st.error(f"Data penduduk untuk tahun {tahun_baru} sudah ada!")
                else:
                    add_year_if_not_exists(tahun_baru)
                    confirm_tambah(tahun_baru, laki_laki, perempuan)