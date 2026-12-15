# Ứng dụng XGBoost ước lượng giá rao nhà ở Hà Nội

Bài tập cuối kỳ môn Khai phá dữ liệu. Dữ liệu gồm 5.006 tin rao bán nhà ở Hà Nội tự thu thập ngày 15/11/2026 từ Nhà Tốt, Mogi và Alonhadat; mô hình chính là **XGBoost**, có đối sánh với **LightGBM** trên cùng dữ liệu.

## Cấu trúc thư mục

```text
├── data/
│   ├── raw/                   Dữ liệu gốc thu thập về (không chỉnh sửa)
│   │   ├── listings.csv         5.006 tin, 32 cột
│   │   ├── listings.xlsx        Bản Excel mở xem nhanh
│   │   └── cache/               Trang chi tiết Mogi đã đọc (công cụ thu thập dùng lại)
│   └── processed/             Do notebook sinh ra (không đưa lên git)
│       ├── tin_sach.csv         4.182 tin sau làm sạch
│       ├── train.csv            3.345 tin huấn luyện (80%)
│       ├── test.csv             837 tin kiểm tra (20%)
│       └── thuoc_tinh.json      Bộ thuộc tính được chọn và cách mã hóa
├── models/
│   └── mo_hinh_gia_nha.joblib XGBoost đã tinh chỉnh (kèm LightGBM để đối chiếu) + mọi thứ cần để dự đoán
├── notebooks/
│   ├── 1_thu_thap_du_lieu.ipynb             Công cụ thu thập, cấu hình ở ô đầu
│   ├── 2_lam_sach_du_lieu.ipynb             Mô tả, kiểm tra và làm sạch dữ liệu
│   ├── 3_dac_trung_va_chon_thuoc_tinh.ipynb Tạo đặc trưng, phân tích, chọn thuộc tính, mã hóa
│   └── 4_mo_hinh_va_danh_gia.ipynb          Huấn luyện, cải thiện, đánh giá, lưu mô hình
└── docs/
    ├── yeu_cau_de_bai.md      Thang điểm môn học
    ├── Baocao/                Outline và bản thảo báo cáo
    └── tham_khao/             Báo cáo mẫu tham khảo
```

## Bốn notebook

Mỗi notebook làm một việc và ứng với một phần của Chương 3 trong báo cáo. Notebook sau đọc tệp do notebook trước ghi ra, nên phải chạy theo thứ tự 1 → 2 → 3 → 4.

| Notebook | Mục báo cáo | Đọc vào | Ghi ra | Thời gian chạy |
|---|---|---|---|---|
| `1_thu_thap_du_lieu.ipynb` | 3.1.1, 3.1.2 | các trang nguồn | `data/raw/listings.csv` | vài giây nếu không thu thập |
| `2_lam_sach_du_lieu.ipynb` | 3.1.3, 3.2.1, 3.2.2 | `listings.csv` | `tin_sach.csv` | khoảng 10 giây |
| `3_dac_trung_va_chon_thuoc_tinh.ipynb` | 3.2.3 – 3.2.6 | `tin_sach.csv` | `train.csv`, `test.csv`, `thuoc_tinh.json` | 2 – 7 phút |
| `4_mo_hinh_va_danh_gia.ipynb` | 3.3 – 3.7 | ba tệp trên | `models/mo_hinh_gia_nha.joblib` | 6 – 15 phút |

**Việc làm sạch nằm trọn trong `2_lam_sach_du_lieu.ipynb`.** Notebook này ghi nhật ký từng bước lọc (5.006 → 4.182 tin) và in ra các tin bị loại để kiểm tra bằng mắt.

## Thu thập dữ liệu

Ô *Cấu hình* ở đầu `1_thu_thap_du_lieu.ipynb` quyết định nguồn nào được chạy (`NGUON_CHAY`), giới hạn số trang, số dòng (`THAM_SO`) và thời gian nghỉ giữa hai lần gọi (`NGHI`). Mặc định `NGUON_CHAY` để trống: *Run All* chỉ tự kiểm tra và in thống kê tệp `data/raw/listings.csv`, không gọi ra mạng.

Công cụ chạy chậm, ghi thêm chứ không ghi đè, và dừng khi trang nguồn từ chối.

## Cách chạy lại

```bash
pip install -r requirements.txt
```

Mở lần lượt các notebook 2, 3, 4 bằng kernel `.venv` và chọn *Run All*. Kết quả cố định theo `HAT_GIONG = 42`.
