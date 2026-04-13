import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import os
import re

# =====================================
# 1. CẤU HÌNH GIAO DIỆN
# =====================================
st.set_page_config(page_title="Stock Multi-Data Fix", layout="wide")
st.title("📈 Stock Price Dashboard (NLG, NVL, VHM, VN30)")

# =====================================
# 2. HÀM LÀM SẠCH SỐ (Dùng chung)
# =====================================
def clean_numeric(val):
    if pd.isna(val) or val == "": return np.nan
    # Xóa ngoặc kép, dấu phẩy hàng nghìn
    s = str(val).replace('"', '').replace(',', '').strip()
    # Xử lý dạng "12.3(0.5%)" trong các file NVL/VHM/VN30
    if '(' in s:
        s = s.split('(')[0].strip()
    try:
        return float(s)
    except:
        return np.nan

@st.cache_data
def load_and_fix_data(file_path):
    filename = os.path.basename(file_path)
    try:
        # TỰ ĐỘNG NHẬN DIỆN DẤU PHÂN CÁCH (DELIMITER)
        # Thử đọc thử 1 dòng để kiểm tra dấu phân cách
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            first_line = f.readline()
            separator = ';' if ';' in first_line else ','
        
        # Đọc file với separator tương ứng
        df = pd.read_csv(file_path, encoding="utf-8-sig", sep=separator)
        
        # A. Nhận diện và đồng bộ cột NGÀY
        date_col = None
        for col in df.columns:
            clean_name = col.replace('"', '').strip().lower()
            if any(k in clean_name for k in ["ngày", "ngay", "date"]):
                # Chuyển đổi ngày tháng (dayfirst=True cho định dạng VN)
                df[col] = pd.to_datetime(df[col].astype(str).str.replace('"', ''), dayfirst=True, errors='coerce')
                df = df.rename(columns={col: "Date"})
                date_col = "Date"
                break
        
        if date_col:
            # B. Làm sạch toàn bộ các cột còn lại sang dạng số
            for col in df.columns:
                if col != "Date":
                    df[col] = df[col].apply(clean_numeric)
            
            # C. Sắp xếp thời gian (Quá khứ -> Hiện tại)
            df = df.dropna(subset=["Date"]).sort_values("Date")
            return df
        return None
    except Exception as e:
        st.error(f"Lỗi đọc file {filename}: {e}")
        return None

# =====================================
# 3. QUÉT THƯ MỤC VÀ HIỂN THỊ
# =====================================
# Lấy tất cả file .csv trong thư mục
files = [f for f in os.listdir('.') if f.lower().endswith('.csv')]

if not files:
    st.error("❌ Không tìm thấy file CSV nào. Hãy đảm bảo 4 file nằm cùng thư mục code.")
    st.stop()

# Hiển thị menu chọn file ở Sidebar
st.sidebar.header("📂 Chọn mã chứng khoán")
selected_file = st.sidebar.selectbox("Danh sách file phát hiện được:", files)

# Xử lý dữ liệu cho file được chọn
df = load_and_fix_data(selected_file)

if df is not None:
    # Tìm các cột có dữ liệu số để vẽ biểu đồ
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    if num_cols:
        st.success(f"✅ Đã tải và xử lý xong: {selected_file}")
        
        # Gợi ý cột giá mặc định
        priority = ["Lần cuối", "GiaDongCua", "GiaDieuChinh"]
        default_idx = 0
        for p in priority:
            if p in num_cols:
                default_idx = num_cols.index(p)
                break
        
        # Vẽ biểu đồ Plotly
        st.subheader(f"📊 Biểu đồ lịch sử: {selected_file}")
        target = st.selectbox("Chọn chỉ số hiển thị:", num_cols, index=default_idx)
        
        fig = px.line(df, x="Date", y=target, template="plotly_white", markers=True)
        fig.update_layout(hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)
        
        # Xem bảng dữ liệu đã xử lý sạch
        with st.expander("🔍 Chi tiết bảng dữ liệu"):
            st.dataframe(df)
    else:
        st.warning("⚠️ File này đã đọc được nhưng không tìm thấy dữ liệu số để vẽ.")
else:
    st.error("❌ Không thể nhận diện cấu trúc tệp (Thiếu cột Ngày tháng).")