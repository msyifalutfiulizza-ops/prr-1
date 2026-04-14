import streamlit as st
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import os
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine

load_dotenv()
st.set_page_config(page_title="AI SQL Assistant & Dashboard", layout="wide", page_icon="📊")

st.markdown("""
    <style>
    .stApp { background-color: #f8f9fa; }
    .stChatMessage { border-radius: 15px; margin-bottom: 10px; border: 1px solid #e0e0e0; }
    section[data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid #ddd; }
    .main-title { color: #1E3A8A; font-weight: bold; }
    </style>
    """, unsafe_allow_html=True)

with st.sidebar:
    st.title("⚙️ Pengaturan")
    st.info("Sistem Manajemen Universitas & AI Assistant Llama-3.3.")
    
    default_api = os.getenv("GROQ_API_KEY", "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")
    user_api_key = st.text_input("Groq API Key", type="password", value=default_api)
    
    st.divider()
    st.markdown("### 🔌 Database Status")
    
    try:
        engine = create_engine("mysql+pymysql://root:@localhost/mahasiswa_lks")
        db = SQLDatabase(engine)
        
        db.run("SELECT 1")
        st.success("✅ Database Terhubung")
    except Exception as e:
        st.error(f"❌ Koneksi Gagal: {e}")
        db = None
        engine = None

st.markdown("<h1 class='main-title'>🤖 AI Database Assistant & Analytics</h1>", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["💬 AI Chatbot", "📊 Dashboard Statistik", "📂 Data Explorer"])

with tab1:
    st.markdown("### Hubungkan database Anda dan ajukan pertanyaan.")
    
    with st.expander("💡 Contoh Pertanyaan"):
        st.write("- Siapa saja dosen yang berusia di atas 50 tahun?")
        st.write("- Berapa jumlah dosen berdasarkan jenjang pendidikan terakhir?")
        st.write("- Tampilkan dosen tetap yang bergabung di tahun 2026.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_input = st.chat_input("Tanyakan sesuatu tentang data dosen...")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            if not user_api_key:
                st.error("Masukkan Groq API Key di sidebar.")
            elif db is None:
                st.error("Database tidak terhubung.")
            else:
                try:
                    with st.spinner("🔍 Menganalisis database..."):
                        llm = ChatGroq(
                            groq_api_key=user_api_key,
                            model="llama-3.3-70b-versatile",
                            temperature=0
                        )

                        agent_executor = create_sql_agent(
                            llm=llm,
                            db=db,
                            agent_type="zero-shot-react-description",
                            verbose=True,
                            handle_parsing_errors=True
                        )

                        full_prompt = (
                            f"Anda adalah asisten database Universitas. Jawablah pertanyaan "
                            f"menggunakan bahasa Indonesia yang ramah: {user_input}"
                        )
                        
                        response = agent_executor.invoke({"input": full_prompt})
                        answer = response["output"]

                        st.success(answer)
                        st.session_state.messages.append({"role": "assistant", "content": answer})
                except Exception as e:
                    st.error(f"❌ Kesalahan: {e}")

with tab2:
    st.subheader("📊 Analisis Visual Data Dosen")
    if engine:
        try:
            df = pd.read_sql("SELECT * FROM dosen", engine)
            
            # Row 1: Key Metrics
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Dosen", len(df))
            m2.metric("Rata-rata Usia", f"{round(df['usia'].mean(), 1)} Thn")
            m3.metric("Dosen Tetap", len(df[df['status_kepegawaian'] == 'Tetap']))
            m4.metric("Pendidikan S3", len(df[df['pendidikan_terakhir'] == 'S3']))

            st.divider()

            # Row 2: Charts
            c1, c2 = st.columns(2)
            
            with c1:
                st.markdown("**Distribusi Status Kepegawaian**")
                fig_bar = px.bar(df['status_kepegawaian'].value_counts().reset_index(), 
                                 x='status_kepegawaian', y='count', color='status_kepegawaian',
                                 template="plotly_white")
                st.plotly_chart(fig_bar, use_container_width=True)

            with c2:
                st.markdown("**Proporsi Pendidikan Terakhir**")
                fig_pie = px.pie(df, names='pendidikan_terakhir', hole=0.4, 
                                 color_discrete_sequence=px.colors.qualitative.Pastel)
                st.plotly_chart(fig_pie, use_container_width=True)
            
            # Row 3: Age Distribution
            st.markdown("**Distribusi Usia Dosen**")
            fig_hist = px.histogram(df, x="usia", nbins=10, color_discrete_sequence=['#1E3A8A'])
            st.plotly_chart(fig_hist, use_container_width=True)

        except Exception as e:
            st.warning("Data belum tersedia atau tabel kosong.")

with tab3:
    st.subheader("📂 Eksplorasi Data Tabel")
    if engine:
        try:
            df_full = pd.read_sql("SELECT * FROM dosen", engine)
            
            # Filter Sederhana
            search = st.text_input("Cari Nama Lengkap Dosen...")
            if search:
                df_full = df_full[df_full['nama_lengkap'].str.contains(search, case=False)]
            
            st.dataframe(df_full, use_container_width=True, hide_index=True)
            
            # Download Button
            csv = df_full.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Ekspor ke CSV", data=csv, file_name="daftar_dosen.csv", mime="text/csv")
            
        except Exception as e:
            st.error("Tabel 'dosen' tidak ditemukan. Pastikan SQL Anda sudah dieksekusi.")

st.divider()
st.caption("Admin Dashboard & AI Engine v1.0 | Powered by Groq Llama-3.3")