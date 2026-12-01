# Ước lượng giá rao nhà ở Hà Nội bằng XGBoost

Bài tập cuối kỳ môn Khai phá dữ liệu. Dữ liệu là tin rao bán nhà ở Hà Nội do nhóm tự
thu thập từ Nhà Tốt, Mogi và Alonhadat; mô hình chính là XGBoost, so sánh với hồi quy
tuyến tính và cây quyết định.

## Cấu trúc thư mục

```
├── data/
│   ├── raw/                 Dữ liệu cào về. Không sửa tay, chỉ src/thu_thap.py ghi vào
│   │   ├── listings.csv         5.006 tin, 32 cột (thu thập ngày 15/11/2026)
│   │   └── cache/               Trang chi tiết đã tải, để lần cào sau không tải lại
│   ├── interim/             Dữ liệu sau làm sạch (tin_sach.csv)
│   ├── processed/           Bảng thuộc tính, đã chia train.csv / test.csv
│   └── exports/             Bản Excel để xem, tạo lại được từ raw
├── src/                     Mã nguồn, mỗi bước một file
│   ├── cau_hinh.py              Đường dẫn dùng chung
│   ├── thu_thap.py              Bước 1: thu thập tin rao
│   ├── lam_sach.py              Bước 2: làm sạch
│   ├── dac_trung.py             Bước 3: tạo thuộc tính, chọn thuộc tính, chia tập
│   ├── khao_sat.py              Khảo sát dữ liệu, thử bỏ từng thuộc tính
│   ├── huan_luyen.py            Bước 4: huấn luyện và tinh chỉnh ba mô hình
│   ├── danh_gia.py              Bước 5: đánh giá trên tập kiểm tra, vẽ hình
│   ├── uoc_luong.py             Ước lượng giá cho một căn nhà
│   ├── chi_so.py, ve.py         Hàm tính chỉ số đánh giá; kiểu vẽ dùng chung
│   └── xuat_excel.py            Xuất listings.csv sang Excel
├── notebooks/               Khám phá dữ liệu, thử nghiệm
├── models/                  Mô hình đã huấn luyện
├── reports/
│   ├── bang/                    Bảng số liệu (CSV) do code sinh ra
│   └── figures/                 Hình do code sinh ra
└── docs/
    ├── yeu_cau_de_bai.md        Thang điểm của môn học
    ├── quy_uoc_du_lieu.md       Ý nghĩa và quy tắc điền của từng cột
    ├── bao_cao/                 Báo cáo
    └── tham_khao/               Hai báo cáo mẫu
```

## Các bước xử lý

Dữ liệu đi một chiều `raw → interim → processed → models → reports`. Bước sau chỉ đọc
kết quả của bước trước, không ghi ngược lại, nên chạy lại bước nào cũng không làm hỏng
các bước đứng trước nó.

| Bước | Việc | Mã nguồn | Đọc | Ghi |
|---|---|---|---|---|
| 1 | Thu thập tin rao | `src/thu_thap.py` | ba trang nguồn | `data/raw/` |
| 2 | Làm sạch: bỏ tin ngoài phạm vi, tin sai giá, tin trùng | `src/lam_sach.py` | `data/raw/` | `data/interim/` |
| 3 | Tạo thuộc tính, chọn thuộc tính, chia tập | `src/dac_trung.py` | `data/interim/` | `data/processed/` |
| 4 | Huấn luyện và tinh chỉnh | `src/huan_luyen.py` | `data/processed/` | `models/` |
| 5 | Đánh giá, vẽ hình | `src/danh_gia.py` | `data/processed/`, `models/` | `reports/` |

`src/khao_sat.py` không nằm trên đường đi của dữ liệu: nó chỉ đọc kết quả của bước 1–3 để
sinh bảng và hình mô tả dữ liệu, và thử bỏ từng thuộc tính để chọn bộ thuộc tính ở bước 3.

## Cài đặt và chạy

Mã nguồn đã chạy trên Python 3.14. Chạy mọi lệnh từ thư mục gốc của dự án.

```
pip install -r requirements.txt

python src/thu_thap.py thongke          # thống kê dữ liệu đang có
python src/thu_thap.py nhatot           # cào thêm (xem đầu file để biết các lệnh khác)
python src/xuat_excel.py                # xuất bản Excel để xem

python src/lam_sach.py                  # bước 2
python src/dac_trung.py                 # bước 3
python src/khao_sat.py                  # bảng, hình khảo sát (khoảng 6 phút)
python src/huan_luyen.py                # bước 4 (khoảng 3 phút)
python src/danh_gia.py                  # bước 5

python src/uoc_luong.py loai_nha="nhà riêng" quan_huyen="Đống Đa" dien_tich_m2=40 so_tang=5
```

Bước 1 chỉ dùng thư viện chuẩn của Python. `openpyxl` cần cho `xuat_excel.py`; các gói
còn lại trong `requirements.txt` dùng từ bước 2 trở đi.

## Lưu ý về dữ liệu

- Giá là giá rao bán, không phải giá giao dịch.
- Mỗi lần chạy `thu_thap.py` ghi thêm dòng mới theo ngày thu thập, không ghi đè.
- Công cụ cào chậm và tự dừng khi trang nguồn từ chối; không tìm cách vượt chặn.
- Chi tiết từng cột và khác biệt giữa ba nguồn: `docs/quy_uoc_du_lieu.md`.
