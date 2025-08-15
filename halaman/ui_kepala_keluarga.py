import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from model import fetch_data, train_svm_model, predict_population

def style_negative_positive(val):
    if not isinstance(val, str) or len(val) == 0:
        return ''
    if (val.startswith('+') or val[0].isdigit()) and '%' in val:
        color = '#2ecc71'
    elif val.startswith('-') and '%' in val:
        color = '#e74c3c'
    else:
        return ''
    return f'color: {color}'

def app():
    st.title("Prediksi Jumlah Kepala Keluarga")
    st.markdown("---")
    
    # ======= DATA PREPARATION ======= 
    df = fetch_data(
        table_name="keluarga",
        feature_columns=["id_tahun"],
        target_columns=["pria", "wanita", "jumlah_kepala_keluarga"]
    ).sort_values("id_tahun")
    
    # Calculate jumlah_kepala_keluargas and changes
    df['jumlah_kepala_keluarga'] = df['pria'] + df['wanita']
    df["% Perubahan Pria"] = df["pria"].pct_change() * 100
    df["% Perubahan Wanita"] = df["wanita"].pct_change() * 100
    df["% Perubahan jumlah_kepala_keluarga"] = df["jumlah_kepala_keluarga"].pct_change() * 100
    
    # Calculate gender ratio and proportions
    df['Rasio Gender'] = (df['pria'] / df['wanita']) * 100
    df['% Pria'] = (df['pria'] / df['jumlah_kepala_keluarga']) * 100
    df['% Wanita'] = (df['wanita'] / df['jumlah_kepala_keluarga']) * 100
    
    # Calculate average household size (if we have population data)
    # This is an example - you would need to fetch actual population data
    # df['Rata-rata Anggota Keluarga'] = df['jumlah_penduduk'] / df['jumlah_kepala_keluarga']
    
    # Train model for each category
    models = {}
    metrics = {}
    for target in ['pria', 'wanita', 'jumlah_kepala_keluarga']:
        model, mae, mape, r2 = train_svm_model(
            table_name="keluarga",
            feature_columns=["id_tahun"],
            target_column=target
        )
        models[target] = model
        metrics[target] = {'MAPE': mape, 'R²': r2}

    # ======= PREDICTION LOGIC =======
    last_year = df['id_tahun'].max()
    next_years = np.array([last_year + 1, last_year + 2, last_year + 3]).reshape(-1, 1)  # 3 tahun prediksi

    # Mendapatkan prediksi untuk 3 tahun
    predictions = {
        'pria': models['pria'].predict(next_years),
        'wanita': models['wanita'].predict(next_years)
    }

    # Menghitung perubahan persentase
    last_values = df[df['id_tahun'] == last_year].iloc[0]
    changes = {
        'pria': (predictions['pria'] - last_values['pria']) / last_values['pria'] * 100,
        'wanita': (predictions['wanita'] - last_values['wanita']) / last_values['wanita'] * 100,
        'jumlah_kepala_keluarga': ((predictions['pria'] + predictions['wanita']) - last_values['jumlah_kepala_keluarga']) / last_values['jumlah_kepala_keluarga'] * 100
    }

    # ======= PREDICTION DISPLAY =======
    st.header("Prediksi 3 Tahun ke Depan")
    cols = st.columns(3)
    with cols[0]:
        st.metric(
            f"Prediksi Kepala Keluarga Pria {last_year+1}", 
            f"{predictions['pria'][0]:,.0f}",
            delta=f"{changes['pria'][0]:+.1f}%"
        )
        st.metric(
            f"Prediksi Kepala Keluarga Pria {last_year+2}", 
            f"{predictions['pria'][1]:,.0f}",
            delta=f"{changes['pria'][1]:+.1f}%"
        )
        st.metric(
            f"Prediksi Kepala Keluarga Pria {last_year+3}", 
            f"{predictions['pria'][2]:,.0f}",
            delta=f"{changes['pria'][2]:+.1f}%"
        )

    with cols[1]:
        st.metric(
            f"Prediksi Kepala Keluarga Wanita {last_year+1}",
            f"{predictions['wanita'][0]:,.0f}",
            delta=f"{changes['wanita'][0]:+.1f}%"
        )
        st.metric(
            f"Prediksi Kepala Keluarga Wanita {last_year+2}",
            f"{predictions['wanita'][1]:,.0f}",
            delta=f"{changes['wanita'][1]:+.1f}%"
        )
        st.metric(
            f"Prediksi Kepala Keluarga Wanita {last_year+3}",
            f"{predictions['wanita'][2]:,.0f}",
            delta=f"{changes['wanita'][2]:+.1f}%"
        )

    with cols[2]:
        st.metric(
            f"Total Kepala Keluarga {last_year+1}",
            f"{predictions['pria'][0] + predictions['wanita'][0]:,.0f}",
            delta=f"{changes['jumlah_kepala_keluarga'][0]:+.1f}%"
        )
        st.metric(
            f"Total Kepala Keluarga {last_year+2}",
            f"{predictions['pria'][1] + predictions['wanita'][1]:,.0f}",
            delta=f"{changes['jumlah_kepala_keluarga'][1]:+.1f}%"
        )
        st.metric(
            f"Total Kepala Keluarga {last_year+3}",
            f"{predictions['pria'][2] + predictions['wanita'][2]:,.0f}",
            delta=f"{changes['jumlah_kepala_keluarga'][2]:+.1f}%"
        )

    # ======= VISUALIZATION =======
    viz_df = df.tail(8).copy()
    viz_df['Type'] = 'Historical'

    # Membuat pred_df dengan panjang yang konsisten (3 tahun)
    pred_df = pd.DataFrame({
        'id_tahun': next_years.flatten(),
        'pria': predictions['pria'],
        'wanita': predictions['wanita'],
        'jumlah_kepala_keluarga': predictions['pria'] + predictions['wanita'],
        'Type': ['Predicted'] * 3
    })

    viz_df = pd.concat([viz_df, pred_df])

    # Visualisasi dengan Plotly
    fig_bar = go.Figure()

    # Data historis
    fig_bar.add_trace(go.Bar(
        x=viz_df[viz_df['Type']=='Historical']['id_tahun'],
        y=viz_df[viz_df['Type']=='Historical']['pria'],
        name='Kepala Keluarga Pria (Historical)',
        marker_color='#3498db'
    ))

    fig_bar.add_trace(go.Bar(
        x=viz_df[viz_df['Type']=='Historical']['id_tahun'],
        y=viz_df[viz_df['Type']=='Historical']['wanita'],
        name='Kepala Keluarga Wanita (Historical)',
        marker_color='#f39c12',
        base=viz_df[viz_df['Type']=='Historical']['pria']
    ))

    # Data prediksi
    fig_bar.add_trace(go.Bar(
        x=pred_df['id_tahun'],
        y=pred_df['pria'],
        name='Kepala Keluarga Pria (Predicted)',
        marker_color='#2980b9'
    ))

    fig_bar.add_trace(go.Bar(
        x=pred_df['id_tahun'],
        y=pred_df['wanita'],
        name='Kepala Keluarga Wanita (Predicted)',
        marker_color='#d35400',
        base=pred_df['pria']
    ))

    fig_bar.update_layout(
        barmode='stack',
        title='Komposisi Kepala Keluarga Berdasarkan Jenis Kelamin',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Kepala Keluarga'
    )

    st.plotly_chart(fig_bar, use_container_width=True)
    
    # ======= ANALISIS KEPALA KELUARGA =======
    st.header("Analisis Kepala Keluarga")
    
    # 1. Tren Pertumbuhan
    st.subheader("Tren Pertumbuhan Kepala Keluarga")
    
    # Filter data untuk menghilangkan tahun pertama (tidak ada perubahan)
    growth_df = df[df['id_tahun'] > df['id_tahun'].min()]
    
    fig_growth = px.line(
        growth_df,
        x='id_tahun',
        y=['% Perubahan Pria', '% Perubahan Wanita', '% Perubahan jumlah_kepala_keluarga'],
        labels={'value': 'Persentase Pertumbuhan (%)', 'id_tahun': 'Tahun', 'variable': 'Kategori'},
        title='Tren Pertumbuhan Kepala Keluarga per Tahun',
        markers=True
    )
    fig_growth.update_layout(
        yaxis_title="Pertumbuhan (%)",
        legend_title="Kategori",
        hovermode="x unified"
    )
    st.plotly_chart(fig_growth, use_container_width=True)
    
    # 3. Perbandingan Historis
    st.subheader("Perbandingan Historis")
    
    fig_comparison = go.Figure()
    
    # Line untuk pria
    fig_comparison.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['pria'],
        name='Kepala Keluarga Pria',
        line=dict(color='#3498db', width=3)
    ))
    
    # Line untuk wanita
    fig_comparison.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['wanita'],
        name='Kepala Keluarga Wanita',
        line=dict(color='#f39c12', width=3)
    ))
    
    # Line untuk total
    fig_comparison.add_trace(go.Scatter(
        x=df['id_tahun'],
        y=df['jumlah_kepala_keluarga'],
        name='Total Kepala Keluarga',
        line=dict(color='#2ecc71', width=4, dash='dash')
    ))
    
    fig_comparison.update_layout(
        title='Perkembangan Jumlah Kepala Keluarga',
        xaxis_title='Tahun',
        yaxis_title='Jumlah Kepala Keluarga',
        hovermode='x unified'
    )
    
    st.plotly_chart(fig_comparison, use_container_width=True)
    
    # 4. Proyeksi Pertumbuhan Berdasarkan Tren
    st.subheader("Proyeksi Pertumbuhan Berdasarkan Tren")
    
    # Hitung rata-rata pertumbuhan
    avg_growth_total = df['% Perubahan jumlah_kepala_keluarga'].mean()
    avg_growth_pria = df['% Perubahan Pria'].mean()
    avg_growth_wanita = df['% Perubahan Wanita'].mean()
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Rata-rata Pertumbuhan Total", f"{avg_growth_total:.2f}%")
    col2.metric("Rata-rata Pertumbuhan Pria", f"{avg_growth_pria:.2f}%")
    col3.metric("Rata-rata Pertumbuhan Wanita", f"{avg_growth_wanita:.2f}%")
    
    # ======= ANALISIS KEPALA KELUARGA =======
    st.header("Analisis Kepala Keluarga")

    # 1. Tren Rasio Gender (Pria:Wanita)
    st.subheader("Tren Rasio Gender Kepala Keluarga")

    # Hitung rasio pria:wanita
    df['Rasio Pria:Wanita'] = df.apply(lambda row: f"{row['pria']/row['wanita']:.1f}:1", axis=1)

    # Untuk prediksi
    pred_df['Rasio Pria:Wanita'] = pred_df.apply(lambda row: f"{row['pria']/row['wanita']:.1f}:1", axis=1)

    # Gabungkan data historical dan prediksi untuk visualisasi
    ratio_df = pd.concat([
        df[['id_tahun', 'Rasio Pria:Wanita']].tail(8),
        pred_df[['id_tahun', 'Rasio Pria:Wanita']]
    ])

    # Visualisasi tren rasio
    fig_ratio = px.line(
        ratio_df,
        x='id_tahun',
        y=[float(r.split(':')[0]) for r in ratio_df['Rasio Pria:Wanita']],
        labels={'y': 'Rasio Pria:Wanita', 'x': 'Tahun'},
        title='Tren Rasio Kepala Keluarga Pria vs Wanita',
        markers=True,
        text=ratio_df['Rasio Pria:Wanita']
    )

    fig_ratio.update_traces(
        textposition='top center',
        textfont=dict(color='#2c3e50', size=12),
        hovertemplate="<b>Tahun %{x}</b><br>Rasio: %{text}<extra></extra>"
    )

    fig_ratio.update_layout(
        yaxis_title="Rasio (Pria:Wanita)",
        hovermode="x unified",
        yaxis_tickformat=".1f"
    )

    st.plotly_chart(fig_ratio, use_container_width=True)

    # Informasi Rasio Saat Ini
    st.subheader("Analisis Rasio Saat Ini")
    current_year = df['id_tahun'].max()
    current_ratio = df[df['id_tahun'] == current_year]['Rasio Pria:Wanita'].values[0]
    ratio_value = float(current_ratio.split(':')[0])

    interpretation = ""
    if ratio_value > 1.5:
        interpretation = f"Rasio {current_ratio} menunjukkan dominasi signifikan kepala keluarga pria"
    elif ratio_value < 0.8:
        interpretation = f"Rasio {current_ratio} menunjukkan dominasi kepala keluarga wanita"
    else:
        interpretation = f"Rasio {current_ratio} menunjukkan keseimbangan gender yang baik"

    st.markdown(f"**Tahun {current_year}**: {interpretation}")
    
    
    st.markdown("---")
    st.caption("© 2025 - Yudith Nico Priambodo")