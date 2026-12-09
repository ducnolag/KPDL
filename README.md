# Ước lượng giá rao nhà ở Hà Nội bằng XGBoost

Bài tập cuối kỳ môn Khai phá dữ liệu. Dữ liệu gồm 5.006 tin rao bán nhà ở Hà Nội tự thu thập ngày 15/11/2026 từ Nhà Tốt, Mogi và Alonhadat; tập trung xây dựng và đối sánh hai thuật toán tăng cường gradient là **XGBoost** và **LightGBM**.

## Cấu trúc thư mục

```text
├── data/
│   ├── raw/                   Dữ liệu gốc thu thập về (không chỉnh sửa)
│   │   ├── listings.csv         5.006 tin, 32 cột
│   │   ├── listings.xlsx        Bản Excel mở xem nhanh
│   │   └── cache/               Trang chi tiết Mogi đã tải
│   └── processed/             Dữ liệu sau làm sạch & chia tập (do Notebook 02–03 sinh ra)
│       ├── tin_sach.csv         4.271 tin sạch + thuộc tính ứng viên
│       ├── train.csv            3.416 tin huấn luyện (80%)
│       └── test.csv             855 tin kiểm tra (20%)
├── notebooks/                 Toàn bộ mã nguồn thực nghiệm (chạy lần lượt 01 → 04)
│   ├── 01_mo_ta_va_kiem_tra_du_lieu.ipynb         Chương 3 (3.2 & 3.3)
│   ├── 02_lam_sach_va_tao_thuoc_tinh.ipynb        Chương 4 (4.1 & 4.2)
│   ├── 03_khao_sat_va_chon_loc_thuoc_tinh.ipynb   Chương 4 (4.3, 4.4 & 4.5)
│   └── 04_mo_hinh_va_danh_gia.ipynb               Chương 5 & 6
├── src/                       Công cụ thu thập dữ liệu gốc (lưu làm bằng chứng)
│   ├── thu_thap.py
│   └── cau_hinh.py
└── docs/
    ├── yeu_cau_de_bai.md      Thang điểm môn học
    ├── Baocao/                Bản thảo báo cáo & outline
    └── tham_khao/             Báo cáo mẫu tham khảo
```

## Cách chạy lại

```bash
pip install -r requirements.txt
python src/thu_thap.py thongke   # kiểm tra nhanh thống kê dữ liệu gốc
```

Sau đó mở và chạy lần lượt 4 notebook trong thư mục `notebooks/` từ `01` đến `04` bằng kernel `.venv`. Toàn bộ bảng thống kê và biểu đồ đều hiển thị trực tiếp trong từng notebook.
