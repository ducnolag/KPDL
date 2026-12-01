# Quy ước dữ liệu – tin rao bán nhà ở Hà Nội

File dữ liệu: `data/raw/listings.csv` (UTF-8, mở được bằng Excel và pandas).
Mỗi dòng là **một tin rao tại một ngày thu thập**. Cùng một tin được cào ở nhiều ngày
sẽ có nhiều dòng, phân biệt bằng `ngay_thu_thap`; khóa của một dòng là
(`nguon`, `ma_tin`, `ngay_thu_thap`).

## Ba nguyên tắc chung

1. **Không có thông tin thì để trống.** Không đoán, không điền "không" hay số 0.
2. **Cột phân loại chỉ nhận các giá trị trong danh sách bên dưới**, viết thường, có dấu.
   Giá trị của trang nguồn không khớp danh sách thì ghi `khác`.
3. **Cột số chỉ chứa số**, không kèm đơn vị, dấu thập phân là dấu chấm (`3.5`).

## Danh sách cột

### Định danh và thời gian

| Cột | Kiểu | Quy tắc |
|---|---|---|
| `nguon` | phân loại | `nhatot` / `mogi` / `alonhadat` |
| `ma_tin` | văn bản | Mã tin trên trang nguồn; không đổi giữa các lần cào |
| `url` | văn bản | Đường dẫn tới tin |
| `ngay_dang` | ngày | YYYY-MM-DD, ngày tin được đăng |
| `ngay_thu_thap` | ngày | YYYY-MM-DD, ngày chạy công cụ |
| `tieu_de` | văn bản | Nguyên văn |
| `mo_ta` | văn bản | Nguyên văn. Tin alonhadat chưa chạy lệnh `chitiet` chỉ có phần tóm tắt |

### Loại nhà và vị trí

| Cột | Kiểu | Quy tắc |
|---|---|---|
| `loai_nha` | phân loại | `nhà riêng` / `biệt thự` / `liền kề` / `shophouse` / `chung cư` / `khác` |
| `loai_nha_goc` | văn bản | Nhãn loại nhà nguyên văn của trang nguồn, để đối chiếu |
| `vi_tri` | phân loại | `mặt phố` / `ngõ ô tô` / `ngõ nhỏ` / `ngõ chưa rõ`; để trống với chung cư |
| `do_rong_duong_m` | số (m) | Độ rộng đường hoặc ngõ trước nhà. Chỉ alonhadat có |
| `quan_huyen` | văn bản | Tên quận/huyện **cũ** (trước 1/7/2025), bỏ chữ "Quận", "Huyện", "Thị xã" |
| `phuong_xa` | văn bản | Tên phường/xã **cũ**, bỏ chữ "Phường", "Xã", "Thị trấn" |
| `phuong_xa_moi` | văn bản | Tên phường/xã **mới** sau sáp nhập 2025. Mogi không có |
| `duong_pho` | văn bản | Tên đường, bỏ chữ "Đường", "Phố" ở đầu (trừ tên riêng như "Phố Huế") |
| `vi_do`, `kinh_do` | số | Tọa độ. Nhà Tốt và mogi có |

Cách xác định `loai_nha`:

- `nhà riêng`: nhà ở riêng lẻ, gồm cả nhà mặt phố và nhà trong ngõ. "Nhà mặt phố" và
  "nhà mặt đường" là một, và được thể hiện ở cột `vi_tri`, không phải ở `loai_nha`.
- `biệt thự`, `liền kề`: theo nhãn của trang nguồn. Mogi và alonhadat gộp hai loại này
  vào một chuyên mục nên phải tách theo chữ trong tiêu đề và mô tả ("biệt thự", "BT",
  "liền kề", "LK"); tin không ghi rõ hoặc nhắc cả hai thì là `khác`.
- `shophouse`: tin nhà có chữ "shophouse" trong tiêu đề.
- `chung cư`: mọi loại căn hộ (thương mại, tập thể, mini, nhà ở xã hội); loại cụ thể
  nằm ở `loai_nha_goc`.

Cách xác định `vi_tri` (chỉ áp dụng cho nhà riêng, trừ giá trị `mặt phố`):

1. Trang nguồn xếp là nhà mặt phố/mặt tiền → `mặt phố`.
2. Nhà trong ngõ có `do_rong_duong_m` từ 3 m trở lên, hoặc trang nguồn đánh dấu
   "hẻm xe hơi" → `ngõ ô tô`.
3. Nhà trong ngõ có `do_rong_duong_m` dưới 3 m → `ngõ nhỏ`.
4. Nhà trong ngõ nhưng không có thông tin độ rộng → `ngõ chưa rõ`.
5. Biệt thự, liền kề không phải mặt phố → để trống (đường nội khu, không coi là ngõ).

### Kích thước và cấu trúc

| Cột | Kiểu | Quy tắc |
|---|---|---|
| `dien_tich_dat_m2` | số (m²) | Diện tích đất. Để trống với chung cư |
| `dien_tich_su_dung_m2` | số (m²) | Tổng diện tích sàn sử dụng; với chung cư là diện tích căn hộ |
| `mat_tien_m` | số (m) | Chiều rộng mặt tiền. Để trống với chung cư |
| `chieu_dai_m` | số (m) | Chiều sâu lô đất. Để trống với chung cư |
| `so_tang` | số nguyên | Tổng số tầng của căn nhà, theo trang nguồn. Để trống với chung cư. Mogi không có |
| `tang_so` | số nguyên | Căn hộ nằm ở tầng mấy. Chỉ dùng cho chung cư |
| `so_phong_ngu` | số nguyên | Trên Nhà Tốt, giá trị 11 nghĩa là "nhiều hơn 10" |
| `so_wc` | số nguyên | Nhà Tốt và mogi có |
| `huong_nha` | phân loại | `Đông` / `Tây` / `Nam` / `Bắc` / `Đông Bắc` / `Đông Nam` / `Tây Bắc` / `Tây Nam` |

### Pháp lý, nội thất, giá

| Cột | Kiểu | Quy tắc |
|---|---|---|
| `phap_ly` | phân loại | `có sổ` (sổ đỏ, sổ hồng) / `đang chờ sổ` / `hợp đồng mua bán` / `khác` |
| `noi_that` | phân loại | `không` (bàn giao thô) / `cơ bản` / `đầy đủ` / `cao cấp`. Chỉ Nhà Tốt có |
| `ten_du_an` | văn bản | Tên dự án, chủ yếu cho chung cư. Chỉ Nhà Tốt có |
| `gia_goc` | văn bản | Giá nguyên văn trên tin, ví dụ "5,2 tỷ" |
| `gia_vnd` | số nguyên | Giá quy ra đồng. Tin "thỏa thuận" thì để trống |
| `nguoi_dang` | phân loại | `môi giới` / `chính chủ` |

## Khác biệt giữa ba nguồn

| Thông tin | Nhà Tốt | mogi | alonhadat |
|---|---|---|---|
| Diện tích | Đất và sử dụng | Đất và sử dụng | Một con số, ghi vào diện tích đất (chung cư: sử dụng) |
| Mặt tiền, chiều dài | Có ở một phần tin | Có ở hầu hết tin | Có ở một phần tin |
| Số tầng, hướng nhà | Có | Không có | Có |
| Độ rộng đường trước nhà | Không có | Không có | Có |
| Tọa độ, số WC | Có | Có | Không có |
| Nội thất, tên dự án, tầng thứ mấy | Có | Không có | Không có |
| Pháp lý | Có | Có | Chỉ có sau khi chạy lệnh `chitiet` |
| Người đăng | Môi giới hoặc chính chủ | Không có | Chỉ biết khi tin tự đánh dấu "chính chủ" |
| Tên phường mới (sau 2025) | Có | Không có | Có |

## Lưu ý khi phân tích

- Giá là **giá rao bán**, không phải giá giao dịch thực.
- Một căn nhà có thể được nhiều môi giới đăng, hoặc đăng trên cả hai trang. Công cụ
  chỉ loại trùng theo mã tin trong cùng một nguồn; trùng chéo cần xử lý khi làm sạch.
- Hai trường đã cân nhắc nhưng không thu thập: **số nhà** (hiếm khi có, không giúp mô
  hình) và **năm xây/tuổi nhà** (không trang nào cung cấp dưới dạng trường riêng).
