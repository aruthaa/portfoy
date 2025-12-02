import streamlit as st
import pandas as pd
import numpy as np
import datetime

# --- YAPILANDIRMA ---
st.set_page_config(page_title="Portföy Yönetim Paneli", layout="wide", page_icon="📈")

# Para birimi formatlayıcı
def fmt_money(val):
    return f"₺{val:,.2f}"

# --- STATE YÖNETİMİ (React useState Karşılığı) ---
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = pd.DataFrame([
        {'Symbol': 'THYAO', 'Lot': 100, 'Cost': 250.0, 'Price': 290.0, 'Sector': 'Ulaştırma', 'Category': 'Liderler', 'Cyclicality': 5},
        {'Symbol': 'EREGL', 'Lot': 500, 'Cost': 40.0, 'Price': 48.0, 'Sector': 'Sanayi', 'Category': 'Dengeli Büyüme', 'Cyclicality': 4},
        {'Symbol': 'BIMAS', 'Lot': 50, 'Cost': 350.0, 'Price': 400.0, 'Sector': 'Perakende', 'Category': 'Defansif', 'Cyclicality': 1},
    ])

if 'projection_params' not in st.session_state:
    st.session_state.projection_params = {
        'yearly_addition': 60000.0,
        'growth_rate': 0.25,
        'dividend_yield': 0.05
    }

if 'target_allocation' not in st.session_state:
    st.session_state.target_allocation = pd.DataFrame([
        {'Category': 'Defansif', 'Target (%)': 40},
        {'Category': 'Dengeli Büyüme', 'Target (%)': 30},
        {'Category': 'Agresif', 'Target (%)': 20},
        {'Category': 'Liderler', 'Target (%)': 10},
    ])

if 'cash_assets' not in st.session_state:
    st.session_state.cash_assets = pd.DataFrame([
        {'Name': 'TL Nakit', 'Target (%)': 10, 'Amount': 50000.0, 'Purpose': 'Fırsat Alımı'},
        {'Name': 'Altın/Döviz', 'Target (%)': 10, 'Amount': 75000.0, 'Purpose': 'Hedge'},
    ])

if 'dividends' not in st.session_state:
    st.session_state.dividends = pd.DataFrame([
        {'Symbol': 'EREGL', 'Lot': 500, 'Amount': 2500.0, 'Date': datetime.date(2024, 3, 15), 'Note': 'Lot eklendi'}
    ])

if 'yearly_log' not in st.session_state:
    st.session_state.yearly_log = pd.DataFrame([
        {'Year': 2023, 'Value': 500000.0, 'Additional': 100000.0, 'Consistency': 'Yüksek'},
        {'Year': 2024, 'Value': 850000.0, 'Additional': 120000.0, 'Consistency': 'Orta'}
    ])

# --- SAYFA BAŞLIĞI ---
st.title("📈 Portföy Yönetim Paneli")
st.markdown("---")

# --- SEKMELER (TABS) ---
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Portföy Özeti", "10 Yıllık Projeksiyon", "Hedef Dağılım", "Nakit & Alım", "Temettü", "Yıllık Karne"
])

# ==============================
# TAB 1: PORTFÖY ÖZETİ
# ==============================
with tab1:
    st.subheader("Canlı Portföy Takibi")
    
    # 1. Veri Düzenleme (Editable DataFrame)
    edited_portfolio = st.data_editor(
        st.session_state.portfolio,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Price": st.column_config.NumberColumn(format="₺%.2f"),
            "Cost": st.column_config.NumberColumn(format="₺%.2f"),
            "Cyclicality": st.column_config.NumberColumn(help="1-5 Arası Döngüsellik Puanı", min_value=1, max_value=5),
            "Category": st.column_config.SelectboxColumn(options=['Defansif', 'Dengeli Büyüme', 'Agresif', 'Liderler'])
        }
    )
    
    # State güncelleme
    st.session_state.portfolio = edited_portfolio

    # 2. Hesaplamalar
    if not edited_portfolio.empty:
        df = edited_portfolio.copy()
        df['Current Value'] = df['Lot'] * df['Price']
        df['Profit'] = df['Current Value'] - (df['Lot'] * df['Cost'])
        
        total_value = df['Current Value'].sum()
        
        # Ağırlık ve Risk Hesabı
        df['Weight (%)'] = (df['Current Value'] / total_value * 100).fillna(0)
        # Risk Formülü: Döngüsellik*15*0.6 + Ağırlık*100*0.4 (React koddaki mantık, Ağırlık formülde 0-1 arası ise *100 ile, yüzde ise direkt)
        # React kodunda: weight (0-1) * 100 kullanılmış.
        df['Risk Score'] = (df['Cyclicality'] * 15 * 0.6) + (df['Weight (%)'] * 0.4)
        
        avg_risk = df['Risk Score'].mean() if len(df) > 0 else 0

        # 3. Özet Kartlar (Metrics)
        col1, col2, col3 = st.columns(3)
        col1.metric("Toplam Portföy Değeri", fmt_money(total_value))
        col2.metric("Ortalama Risk Puanı", f"{avg_risk:.2f}", delta="-İyi" if avg_risk < 50 else "+Yüksek", delta_color="inverse")
        col3.metric("Toplam Kar/Zarar", fmt_money(df['Profit'].sum()), delta=fmt_money(df['Profit'].sum()))

        # 4. Detay Tablo (Hesaplanmış)
        st.caption("Hesaplanmış Veriler")
        st.dataframe(
            df[['Symbol', 'Current Value', 'Profit', 'Weight (%)', 'Risk Score']].style.format({
                'Current Value': '₺{:,.2f}',
                'Profit': '₺{:,.2f}',
                'Weight (%)': '%{:.2f}',
                'Risk Score': '{:.2f}'
            }),
            use_container_width=True
        )
    else:
        total_value = 0
        st.warning("Lütfen portföye hisse ekleyin.")

# ==============================
# TAB 2: PROJEKSİYON
# ==============================
with tab2:
    st.subheader("Gelecek Projeksiyonu")
    
    c1, c2, c3 = st.columns(3)
    p_growth = c1.number_input("Yıllık Tahmini Büyüme (%)", value=st.session_state.projection_params['growth_rate']*100, step=1.0) / 100
    p_yield = c2.number_input("Yıllık Temettü Verimi (%)", value=st.session_state.projection_params['dividend_yield']*100, step=0.5) / 100
    p_add = c3.number_input("Yıllık Ekleme (TL)", value=st.session_state.projection_params['yearly_addition'], step=1000.0)
    
    # Hesaplama Döngüsü
    proj_data = []
    curr_val = total_value
    accumulated_div = 0
    current_year = datetime.datetime.now().year
    
    for i in range(1, 11):
        start_val = curr_val
        end_val = (start_val * (1 + p_growth)) + p_add
        yearly_div = end_val * p_yield
        accumulated_div += yearly_div
        
        proj_data.append({
            'Yıl': current_year + i,
            'Başlangıç': start_val,
            'Ekleme': p_add,
            'Yıl Sonu': end_val,
            'Yıllık Temettü': yearly_div,
            'Kümülatif Temettü': accumulated_div
        })
        curr_val = end_val
    
    df_proj = pd.DataFrame(proj_data)
    
    # Grafik
    st.line_chart(df_proj.set_index('Yıl')[['Yıl Sonu', 'Kümülatif Temettü']])
    
    # Tablo
    st.dataframe(df_proj.style.format({
        'Başlangıç': '₺{:,.0f}',
        'Ekleme': '₺{:,.0f}',
        'Yıl Sonu': '₺{:,.0f}',
        'Yıllık Temettü': '₺{:,.0f}',
        'Kümülatif Temettü': '₺{:,.0f}'
    }), use_container_width=True)

# ==============================
# TAB 3: HEDEF DAĞILIM
# ==============================
with tab3:
    st.subheader("Kategori Bazlı Dağılım Analizi")
    
    # Hedefleri Düzenleme
    st.caption("Hedef Yüzdeleri Aşağıdan Düzenleyebilirsiniz")
    target_df = st.data_editor(st.session_state.target_allocation, num_rows="dynamic", use_container_width=True)
    st.session_state.target_allocation = target_df
    
    if not edited_portfolio.empty:
        # Mevcut Durum Hesaplama
        # Önce portföyü hesapla (yukarıdaki df'i tekrar kullanabiliriz ama garanti olsun diye tekrar hesaplayalım)
        current_p = edited_portfolio.copy()
        current_p['Val'] = current_p['Lot'] * current_p['Price']
        
        grouped = current_p.groupby('Category')['Val'].sum().reset_index()
        grouped['Current Weight (%)'] = (grouped['Val'] / total_value * 100)
        
        # Merge (Birleştirme)
        merged = pd.merge(target_df, grouped, on='Category', how='left').fillna(0)
        merged['Diff (%)'] = merged['Target (%)'] - merged['Current Weight (%)']
        
        # Durum Sütunu
        def get_status(diff):
            if abs(diff) < 2: return "✅ Dengeli"
            if diff > 0: return "🔵 Alım Yap"
            return "🔴 Azalt"
            
        merged['Durum'] = merged['Diff (%)'].apply(get_status)
        
        st.dataframe(merged.style.format({
            'Current Weight (%)': '{:.1f}%',
            'Diff (%)': '{:.1f}%',
            'Val': '₺{:,.0f}'
        }), use_container_width=True)
    else:
        st.info("Dağılım görmek için Portföy sekmesinden hisse ekleyin.")

# ==============================
# TAB 4: NAKİT & ALIM PLANI
# ==============================
with tab4:
    col_assets, col_calc = st.columns([1, 1])
    
    with col_assets:
        st.subheader("🛡️ Nakit Varlıkları")
        edited_cash = st.data_editor(st.session_state.cash_assets, num_rows="dynamic", use_container_width=True)
        st.session_state.cash_assets = edited_cash
        
        total_cash = edited_cash['Amount'].sum()
        st.metric("Toplam Nakit", fmt_money(total_cash))
        
    with col_calc:
        st.subheader("⚡ Düşüşlerde Alım Planlayıcı")
        st.markdown("Strateji: Düşüş yüzdesinin 2 katı oranında nakit kullan.")
        
        b_budget = st.number_input("Kullanılacak Bütçe (TL)", value=10000.0)
        b_price = st.number_input("Hisse Güncel Fiyatı", value=100.0)
        
        plan_data = []
        for drop in [5, 10, 15, 20]:
            use_ratio = drop * 2
            cash_to_use = b_budget * (use_ratio / 100)
            target_price = b_price * (1 - (drop / 100))
            lots = cash_to_use / target_price if target_price > 0 else 0
            
            plan_data.append({
                'Düşüş': f"%{drop}",
                'Kullanılacak Nakit': cash_to_use,
                'Hedef Fiyat': target_price,
                'Alınacak Lot': int(lots)
            })
            
        st.table(pd.DataFrame(plan_data).style.format({
            'Kullanılacak Nakit': '₺{:,.2f}',
            'Hedef Fiyat': '₺{:,.2f}'
        }))

# ==============================
# TAB 5: TEMETTÜ
# ==============================
with tab5:
    st.subheader("💰 Temettü Kayıtları")
    edited_divs = st.data_editor(
        st.session_state.dividends,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Date": st.column_config.DateColumn("Tarih"),
            "Amount": st.column_config.NumberColumn("Tutar (TL)", format="₺%.2f")
        }
    )
    st.session_state.dividends = edited_divs
    
    total_div = edited_divs['Amount'].sum()
    st.success(f"Toplam Tahsil Edilen Temettü: {fmt_money(total_div)}")

# ==============================
# TAB 6: YILLIK KARNE
# ==============================
with tab6:
    st.subheader("📅 Yıllık Performans Karnesi")
    
    edited_log = st.data_editor(
        st.session_state.yearly_log, 
        num_rows="dynamic", 
        use_container_width=True,
        column_config={
             "Year": st.column_config.NumberColumn("Yıl", format="%d"),
             "Value": st.column_config.NumberColumn("Portföy Değeri", format="₺%.0f")
        }
    )
    st.session_state.yearly_log = edited_log
    
    # Hesaplama (Yıllık Değişim)
    if not edited_log.empty:
        df_log = edited_log.sort_values('Year').reset_index(drop=True)
        df_log['Önceki Yıl'] = df_log['Value'].shift(1)
        df_log['Değişim (TL)'] = df_log['Value'] - df_log['Önceki Yıl']
        df_log['Getiri (%)'] = ((df_log['Değişim (TL)'] / df_log['Önceki Yıl']) * 100).fillna(0)
        
        st.dataframe(df_log[['Year', 'Value', 'Değişim (TL)', 'Getiri (%)', 'Consistency']].style.format({
            'Value': '₺{:,.0f}',
            'Değişim (TL)': '₺{:,.0f}',
            'Getiri (%)': '%{:.2f}'
        }), use_container_width=True)

# Footer
st.markdown("---")
st.caption("Bu uygulama Python ve Streamlit kullanılarak hazırlanmıştır.")