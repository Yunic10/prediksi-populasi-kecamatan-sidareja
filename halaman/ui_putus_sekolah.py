import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from model import fetch_data, train_svm_model, predict_population


def app():
    st.title("Analisis & Prediksi Anak Putus Sekolah")
    st.markdown("---")
    
    # ======= DATA PREPARATION ======= 
    df = fetch_data(
        table_name="putus_sekolah",
        feature_columns=["id_tahun"],
        target_columns=["jumlah_putus_sekolah"]
    ).sort_values("id_tahun")
    
    # Hitung perubahan
    df["% Perubahan"] = df["jumlah_putus_sekolah"].pct_change() * 100
    df["Perubahan Absolut"] = df["jumlah_putus_sekolah"].diff()
    
    # ======= PREDIKSI MASA DEPAN =======
    st.header("Prediksi 3 Tahun ke Depan")
    
    # Train model
    model, mae, mape, r2 = train_svm_model(
        table_name="putus_sekolah",
        feature_columns=["id_tahun"],
        target_column="jumlah_putus_sekolah"
    )
    
    # ======= PREDICTION LOGIC =======
    last_year = df['id_tahun'].max()
    next_years = np.array([last_year + 1, last_year + 2, last_year + 3]).reshape(-1, 1)

    # Mendapatkan prediksi untuk 3 tahun
    predictions = model.predict(next_years)

    # Menghitung perubahan persentase
    last_value = df[df['id_tahun'] == last_year].iloc[0]['jumlah_putus_sekolah']
    changes = (predictions - last_value) / last_value * 100
    abs_changes = predictions - last_value

    # ======= PREDICTION DISPLAY =======
    cols = st.columns(3)
    with cols[0]:
        st.metric(
            f"Prediksi {last_year+1}", 
            f"{predictions[0]:,.0f}",
            delta=f"{abs_changes[0]:+,.0f} siswa ({changes[0]:+.1f}%)"
        )
    
    with cols[1]:
        st.metric(
            f"Prediksi {last_year+2}", 
            f"{predictions[1]:,.0f}",
            delta=f"{abs_changes[1]:+,.0f} siswa ({changes[1]:+.1f}%)"
        )
    
    with cols[2]:
        st.metric(
            f"Prediksi {last_year+3}", 
            f"{predictions[2]:,.0f}",
            delta=f"{abs_changes[2]:+,.0f} siswa ({changes[2]:+.1f}%)"
        )
    # ======= ANALISIS TREND HISTORIS =======
    st.header("Analisis Tren Historis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Hitung statistik penting
        max_year = df.loc[df['jumlah_putus_sekolah'].idxmax(), 'id_tahun']
        min_year = df.loc[df['jumlah_putus_sekolah'].idxmin(), 'id_tahun']
        avg_dropout = df['jumlah_putus_sekolah'].mean()
        last_value = df.iloc[-1]['jumlah_putus_sekolah']
        
        st.metric("Tahun Tertinggi", max_year, f"{df['jumlah_putus_sekolah'].max():,.0f} siswa")
        st.metric("Tahun Terendah", min_year, f"{df['jumlah_putus_sekolah'].min():,.0f} siswa")
    
    with col2:
        st.metric("Rata-rata Historis", f"{avg_dropout:,.0f} siswa")
        trend = "Penurunan" if last_value < avg_dropout else "Peningkatan"
        st.metric("Tren Terakhir", trend, delta=f"{df.iloc[-1]['Perubahan Absolut']:+,.0f} siswa")
    
    # ======= VISUALISASI TREND =======
    fig_trend = go.Figure()
    
    # Garis trend utama
    fig_trend.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['jumlah_putus_sekolah'],
        mode='lines+markers',
        name='Jumlah Putus Sekolah',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=8)
    ))
    
    # Garis rata-rata
    fig_trend.add_trace(go.Scatter(
        x=[df['id_tahun'].min(), df['id_tahun'].max()],
        y=[avg_dropout, avg_dropout],
        mode='lines',
        name='Rata-rata Historis',
        line=dict(color='#3498db', width=2, dash='dash')
        ))
    
    # Anotasi tahun tertinggi
    fig_trend.add_annotation(
        x=max_year,
        y=df['jumlah_putus_sekolah'].max(),
        text=f"Puncak: {df['jumlah_putus_sekolah'].max():,.0f}",
        showarrow=True,
        arrowhead=1,
        ax=0,
        ay=-40
    )
    
    fig_trend.update_layout(
        title='Tren Anak Putus Sekolah',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Anak Putus Sekolah',
        hovermode='x unified'
    )
    
    st.plotly_chart(fig_trend, use_container_width=True)
    
    # ======= ANALISIS PERUBAHAN =======
    st.subheader("Analisis Perubahan Tahunan")
    
    # Hitung perubahan kumulatif
    df['Perubahan Kumulatif (%)'] = (df['jumlah_putus_sekolah'] / df['jumlah_putus_sekolah'].iloc[0] - 1) * 100
    
    fig_change = go.Figure()
    
    fig_change.add_trace(go.Bar(
        x=df['id_tahun'],
        y=df['Perubahan Absolut'],
        name='Perubahan Absolut',
        marker_color=np.where(df['Perubahan Absolut'] > 0, '#e74c3c', '#2ecc71'),
        text=df['Perubahan Absolut'].apply(lambda x: f"{x:+,.0f}")
    ))
    
    fig_change.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['Perubahan Kumulatif (%)'],
        name='Perubahan Kumulatif (%)',
        yaxis='y2',
        line=dict(color='#3498db', width=3)
    ))
    
    fig_change.update_layout(
        title='Perubahan Jumlah Anak Putus Sekolah',
        xaxis_title='Tahun',
        yaxis_title='Perubahan Absolut',
        yaxis2=dict(
            title='Perubahan Kumulatif (%)',
            overlaying='y',
            side='right'
        ),
        hovermode='x unified'
    )
    
    st.plotly_chart(fig_change, use_container_width=True)
    
    # Interpretasi perubahan
    last_change = df.iloc[-1]['Perubahan Absolut']
    last_change_pct = df.iloc[-1]['% Perubahan']
    
    if last_change < 0:
        st.success(f"✅ **Tahun Terakhir ({df['id_tahun'].iloc[-1]})**: Penurunan sebesar {abs(last_change):,.0f} siswa ({last_change_pct:+.1f}%)")
    else:
        st.error(f"⚠️ **Tahun Terakhir ({df['id_tahun'].iloc[-1]})**: Peningkatan sebesar {last_change:,.0f} siswa ({last_change_pct:+.1f}%)")
    
    # ======= VISUALIZATION PREDIKSI =======
    st.subheader("Proyeksi Masa Depan")
    
    # Siapkan data untuk visualisasi
    viz_df = df.tail(5).copy()
    viz_df['Type'] = 'Historical'
    
    # Tambahkan data prediksi
    pred_df = pd.DataFrame({
        'id_tahun': next_years.flatten(),
        'jumlah_putus_sekolah': predictions,
        'Type': ['Predicted'] * 3
    })
    combined_df = pd.concat([viz_df, pred_df])
    
    # Buat visualisasi line chart
    fig = px.line(
        combined_df,
        x="id_tahun",
        y="jumlah_putus_sekolah",
        color="Type",
        markers=True,
        title=f"Proyeksi Anak Putus Sekolah ({last_year-4}-{next_years[-1][0]})",
        labels={"id_tahun": "Tahun", "jumlah_putus_sekolah": "Jumlah"},
        color_discrete_map={
            "Historical": "#3498db",
            "Predicted": "#e74c3c"
        }
    )
    
    # Tambahkan anotasi untuk prediksi
    for i, year in enumerate(next_years.flatten()):
        fig.add_annotation(
            x=year,
            y=predictions[i],
            text=f"{predictions[i]:,.0f}",
            showarrow=True,
            arrowhead=1,
            ax=0,
            ay=-40,
            font=dict(color='#e74c3c')
        )
    
    fig.update_layout(
        legend_title="Kategori",
        xaxis_title="Tahun",
        yaxis_title="Jumlah Anak Putus Sekolah",
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # # ======= ANALISIS DAMPAK =======
    # st.header("Analisis Dampak dan Implikasi")
    
    # # Hitung rata-rata prediksi
    # avg_prediction = predictions.mean()
    # pred_change = (avg_prediction - last_value) / last_value * 100
    
    # # Buat rekomendasi berdasarkan tren
    # if pred_change > 5:
    #     recommendation = """
    #     **⚠️ Peringatan: Diprediksi terjadi peningkatan signifikan**
    #     - Perlu intervensi segera dari pemerintah
    #     - Tingkatkan program pencegahan putus sekolah
    #     - Perluas akses bantuan pendidikan
    #     """
    #     icon = "⚠️"
    #     color = "#e74c3c"
    # elif pred_change < -5:
    #     recommendation = """
    #     **✅ Tren Positif: Diprediksi terjadi penurunan signifikan**
    #     - Pertahankan kebijakan yang sudah berjalan
    #     - Evaluasi program yang paling efektif
    #     - Tingkatkan pendampingan di daerah rawan
    #     """
    #     icon = "✅"
    #     color = "#2ecc71"
    # else:
    #     recommendation = """
    #     **↔️ Tren Stabil: Perubahan dalam kisaran normal**
    #     - Monitor daerah dengan angka tinggi
    #     - Tingkatkan kualitas pendidikan
    #     - Perluas program pendidikan inklusif
    #     """
    #     icon = "↔️"
    #     color = "#f39c12"
    
    # st.markdown(f"""
    # <div style="background-color:{color}20; padding:15px; border-radius:10px; border-left:4px solid {color};">
    #     <h4>{icon} Rekomendasi Kebijakan Berdasarkan Prediksi</h4>
    #     {recommendation}
    # </div>
    # """, unsafe_allow_html=True)
  
    # ======= MODEL PERFORMANCE =======
    st.header("Evaluasi Model Prediksi")
    
    # Tampilkan metrik dalam bentuk kartu
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("MAPE (Mean Absolute Percentage Error)", f"{mape:.1f}%")
    
    with col2:
        st.metric("R² (Koefisien Determinasi)", f"{r2:.3f}")
    
    # Interpretasi metrik
    st.markdown("""
    **Interpretasi Kinerja Model:**
    - **MAPE < 5%**: Akurasi sangat tinggi
    - **MAPE 5-10%**: Akurasi baik
    - **MAPE 10-20%**: Akurasi wajar
    - **MAPE > 20%**: Akurasi rendah
    
    - **R² > 0.8**: Model sangat baik menjelaskan variasi data
    - **R² 0.5-0.8**: Model cukup baik
    - **R² < 0.5**: Model kurang menjelaskan variasi data
    """)
    
    # Visualisasi akurasi model
    # Prediksi untuk tahun-tahun historis
    historical_years = np.array(df['id_tahun']).reshape(-1, 1)
    historical_preds = model.predict(historical_years)
    
    fig_accuracy = go.Figure()
    
    fig_accuracy.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['jumlah_putus_sekolah'],
        mode='lines+markers',
        name='Data Aktual',
        line=dict(color='#3498db', width=3)))
    
    fig_accuracy.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=historical_preds,
        mode='lines+markers',
        name='Prediksi Model',
        line=dict(color='#e74c3c', width=2, dash='dash')
        ))
    
    fig_accuracy.update_layout(
        title='Akurasi Model pada Data Historis',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Anak Putus Sekolah',
        hovermode='x unified',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    st.plotly_chart(fig_accuracy, use_container_width=True)

    st.markdown("---")
    st.caption("© 2025 - Yudith Nico Priambodo")