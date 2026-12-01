# -*- coding: utf-8 -*-
"""Đường dẫn dùng chung của dự án.

Mọi script trong src/ và mọi notebook lấy đường dẫn từ file này, không tự ghép chuỗi,
để khi đổi chỗ thư mục chỉ phải sửa một nơi.

Trong notebook:
    import sys; sys.path.append("../src")
    import cau_hinh
    df = pd.read_csv(cau_hinh.CSV_THO)
"""
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]

# Dữ liệu, theo thứ tự các bước xử lý
DATA = GOC / "data"
RAW = DATA / "raw"              # bước 1: dữ liệu cào về. Chỉ thu_thap.py được ghi vào đây
CACHE = RAW / "cache"           # trang chi tiết đã tải, để lần cào sau không phải tải lại
INTERIM = DATA / "interim"      # bước 2: dữ liệu sau làm sạch
PROCESSED = DATA / "processed"  # bước 3: bảng thuộc tính đã chọn, tập huấn luyện / kiểm tra
EXPORTS = DATA / "exports"      # bản xuất để xem bằng Excel, tạo lại được bất cứ lúc nào

CSV_THO = RAW / "listings.csv"
CACHE_MOGI = CACHE / "mogi_chitiet.json"
CACHE_ALONHADAT = CACHE / "alonhadat_chitiet.json"
XLSX_THO = EXPORTS / "listings.xlsx"
CSV_SACH = INTERIM / "tin_sach.csv"      # kết quả của lam_sach.py
CSV_TRAIN = PROCESSED / "train.csv"      # kết quả của dac_trung.py
CSV_TEST = PROCESSED / "test.csv"

# Kết quả
MODELS = GOC / "models"                  # bước 4: mô hình đã huấn luyện
FILE_XGB = MODELS / "xgboost.json"
FILE_THAM_SO = MODELS / "tham_so.json"   # bộ tham số chọn được và thông tin đi kèm mô hình
REPORTS = GOC / "reports"
BANG = REPORTS / "bang"                  # bảng số liệu (CSV) đưa vào báo cáo
FIGURES = REPORTS / "figures"            # hình đưa vào báo cáo

HAT_GIONG = 42                           # dùng chung để mọi lần chạy cho cùng kết quả
