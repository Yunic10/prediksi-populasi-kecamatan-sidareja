import streamlit as st
import yaml
import bcrypt
import json
import os
import time
from yaml.loader import SafeLoader
from dotenv import load_dotenv
from supabase import create_client, Client
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime

# Load environment variables
load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# --- Authentication Functions ---
def get_session_duration():
    """Durasi session login dalam jam (default: 24 jam)"""
    return 24

@st.cache_data
def load_config():
    """Load konfigurasi dari file YAML dengan caching"""
    with open('config.yaml') as file:
        config = yaml.load(file, Loader=SafeLoader)
    return config

def verify_password(plain_password, hashed_password):
    """Fungsi untuk memverifikasi password"""
    if hashed_password is None:
        return False
    return check_password_hash(hashed_password, plain_password)

@st.cache_data
def get_session_file():
    """Dapatkan path file session"""
    return "session_data.json"

def save_session_data(username, name, role):
    """Simpan data session ke file"""
    session_file = get_session_file()
    session_data = {
        "username": username,
        "name": name,
        "role": role,
        "login_time": time.time(),
        "expiry_time": time.time() + (get_session_duration() * 3600)
    }
    try:
        with open(session_file, 'w') as f:
            json.dump(session_data, f)
        return True
    except Exception as e:
        st.error(f"Gagal menyimpan session: {e}")
        return False

def load_session_data():
    """Load data session dari file"""
    session_file = get_session_file()
    try:
        if os.path.exists(session_file):
            with open(session_file, 'r') as f:
                session_data = json.load(f)
            
            # Cek apakah session masih valid
            if time.time() < session_data.get("expiry_time", 0):
                return session_data
            else:
                # Session expired, hapus file
                os.remove(session_file)
        return None
    except Exception as e:
        st.error(f"Gagal load session: {e}")
        return None

def clear_session_data():
    """Hapus data session"""
    session_file = get_session_file()
    try:
        if os.path.exists(session_file):
            os.remove(session_file)
        return True
    except Exception as e:
        st.error(f"Gagal hapus session: {e}")
        return False

def init_session_state():
    """Inisialisasi session state untuk autentikasi"""
    if "authentication_status" not in st.session_state:
        # Cek apakah ada session yang tersimpan
        session_data = load_session_data()
        if session_data:
            st.session_state["authentication_status"] = True
            st.session_state["username"] = session_data.get("username")
            st.session_state["name"] = session_data.get("name")
            st.session_state["role"] = session_data.get("role")
        else:
            st.session_state["authentication_status"] = False
            st.session_state["username"] = None
            st.session_state["name"] = None
            st.session_state["role"] = None

def save_login_state(username, name, role):
    """Menyimpan status login ke session state"""
    save_session_data(username, name, role)
    
    # Set session state Streamlit
    st.session_state['authentication_status'] = True
    st.session_state['username'] = username
    st.session_state['name'] = name
    st.session_state['role'] = role

def clear_login_state():
    """Hapus status login dari session state dan file"""
    st.session_state["authentication_status"] = False
    st.session_state["username"] = None
    st.session_state["name"] = None
    st.session_state["role"] = None
    # Hapus file session
    clear_session_data()

def logout():
    """Fungsi logout"""
    clear_login_state()
    st.rerun()

def is_authenticated():
    """Cek apakah user sudah login"""
    init_session_state()
    return st.session_state.get("authentication_status", False)

def get_current_user():
    """Mendapatkan informasi user yang sedang login"""
    init_session_state()
    return (
        st.session_state.get("name", None),
        st.session_state.get("username", None),
        st.session_state.get("role", None)
    )

def login_form():
    """Fungsi login form yang diintegrasikan dengan auth system"""
    st.header("Login ke Akun Anda")
    with st.container():
        col1, col2 = st.columns([1, 2])
        with col1:
            with st.form("login_form"):
                
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submit_button = st.form_submit_button("Login")
                
                if submit_button:
                    # Cek ke database Supabase
                    try:
                        response = supabase.table("users").select(
                            "id_admin, nama, username, password, role, is_confirmed"
                        ).eq("username", username).execute()
                        
                        if response.data and len(response.data) > 0:
                            user_data = response.data[0]
                            role = user_data.get("role", "admin")
                            is_confirmed = user_data.get("is_confirmed", None)
                            
                            # Superadmin boleh login meskipun is_confirmed False/null
                            if role != "superadmin" and not is_confirmed:
                                st.error("Akun Anda belum dikonfirmasi oleh superadmin.")
                                return
                            
                            if verify_password(password, user_data['password']):
                                # Pastikan 'nama' dan 'role' ada sebelum disimpan
                                nama = user_data.get('nama', 'User Tanpa Nama')
                                role = user_data.get('role', 'admin')
                                save_login_state(username, nama, role)
                                now = datetime.utcnow().isoformat()
                                
                                # Update last login
                                supabase.table("users").update({"last_login": now}).eq(
                                    "id_admin", user_data["id_admin"]).execute()
                                
                                st.success(f'Selamat datang *{nama}*')
                                st.rerun()
                            else:
                                st.error('Password salah')
                        else:
                            st.error('Username tidak ditemukan')
                    except Exception as e:
                        st.error(f"Gagal login: {str(e)}")

def register():
    st.header("Register Akun Baru")
    
    # Gunakan container untuk membungkus semua elemen UI
    with st.container():
        col1, col2 = st.columns([1, 2])
        with col1:
            with st.form("register_form", clear_on_submit=True):
                nama = st.text_input("Nama Lengkap", max_chars=24)
                username = st.text_input("Username", max_chars=24)
                password = st.text_input("Password", type="password")
                password2 = st.text_input("Konfirmasi Password", type="password")
                submit = st.form_submit_button("Daftar")
                
                if submit:
                    if len(username) > 24 or len(nama) > 24:
                        st.error("Maksimal 24 karakter untuk username dan nama")
                        return
                        
                    if not all([nama, username, password, password2]):
                        st.error("Semua field wajib diisi!")
                    elif password != password2:
                        st.error("Password tidak sama!")
                    else:
                        try:
                            # Cek keberadaan username
                            response = supabase.table("users").select("id_admin").eq("username", username).execute()
                            if response.data:
                                st.error("Username sudah digunakan")
                            else:
                                hashed = generate_password_hash(password)
                                # Insert data dengan panjang sesuai
                                supabase.table("users").insert({
                                    "nama": nama[:24],
                                    "username": username[:24],
                                    "password": hashed,
                                    "role": "admin",
                                    "is_confirmed": False
                                }).execute()
                                st.success("Registrasi berhasil! Tunggu konfirmasi admin.")
                                st.info("Kembali ke halaman login setelah akun dikonfirmasi.")
                        except Exception as e:
                            st.error(f"Gagal registrasi: {str(e)}")

# --- Main App ---
def app():
    st.header("Admin Portal")
    init_session_state()

    if is_authenticated():
        name, username, role = get_current_user()
        st.success(f"Selamat datang, {name}!")
        st.info(f"Username: {username} | Role: {role}")
        
        # Tampilkan menu khusus untuk super admin
        if role == "superadmin":
            st.subheader("Super Admin Menu")
            st.write("Fitur khusus untuk super admin:")
            st.write("- Kelola semua akun admin")
            st.write("- Konfirmasi pendaftaran admin baru")
            st.write("- Akses laporan sistem")
        
        # Tampilkan menu umum untuk semua admin
        st.subheader("Dashboard Admin")
        st.write("Fitur umum untuk semua admin:")
        st.write("- Kelola konten")
        st.write("- Pantau statistik")
        st.write("- Atur pengaturan dasar")
        
        if st.button("Logout"):
            logout()
    else:
        login_tab, register_tab = st.tabs(["Login", "Register"])

        with login_tab:
            login_form()

        with register_tab:
            register()

if __name__ == "__main__":
    app()