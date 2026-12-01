"""Bước 2: làm sạch dữ liệu thô.

Chạy (từ thư mục gốc của dự án):  python src/lam_sach.py

Đọc  data/raw/listings.csv
Ghi  data/interim/tin_sach.csv      các tin còn lại sau làm sạch
     reports/bang/lam_sach.csv      số tin bị loại ở từng bước
     reports/bang/sua_gia_tri.csv   số ô bị xóa vì giá trị vô lý

Có hai loại xử lý. Tin nằm ngoài phạm vi đề tài hoặc sai ở giá, diện tích thì loại cả
dòng. Tin chỉ sai ở một thuộc tính phụ (mặt tiền, số phòng, tọa độ) thì xóa riêng ô đó
và giữ dòng lại, vì XGBoost nhận được ô trống.
"""
import numpy as np
import pandas as pd

import cau_hinh

# Ngưỡng dùng khi làm sạch. Cách chọn từng ngưỡng: xem mục 3.1 của báo cáo.
DIEN_TICH_MIN, DIEN_TICH_MAX = 10, 1000          # m²
DON_GIA_MIN, DON_GIA_MAX = 10, 1500              # triệu đồng/m²
GIA_MAX = 100e9                                  # đồng; trên mức này là tòa nhà kinh doanh
LECH_KHU_VUC = 4                                 # đơn giá lệch quá 4 lần trung vị cùng quận, cùng loại
NHOM_TOI_THIEU = 10                              # quận có ít tin hơn thì so với trung vị toàn thành phố
VI_DO = (20.5, 21.45)                            # khung tọa độ bao quanh Hà Nội
KINH_DO = (105.25, 106.1)

# (cột, giá trị nhỏ nhất, giá trị lớn nhất) chấp nhận được; ngoài khoảng thì xóa ô
KHOANG_HOP_LE = [
    ("mat_tien_m", 1.5, 30),
    ("chieu_dai_m", 2, 100),
    ("so_tang", 1, 12),
    ("so_phong_ngu", 1, 30),
    ("so_wc", 1, 30),
]

# Căn hộ đăng nhầm ở mục nhà đất, nhận ra qua tiêu đề. Loại trừ các tiêu đề nhắc tới
# chung cư như một mốc vị trí ("gần chung cư...") hoặc bán cả tòa căn hộ cho thuê.
MAU_CAN_HO = r"căn hộ|chung cư|tập thể"
MAU_KHONG_PHAI_CAN_HO = r"tòa|toà|ccmn|mini|dịch vụ|dòng tiền|cạnh|gần|sát|đối diện|view"

KHOA_TRUNG = ["loai_nha", "quan_huyen", "phuong_xa", "duong_pho", "dien_tich_m2", "gia_vnd"]


def them_dien_tich(df):
    """Gộp hai cột diện tích thành một cột dùng chung cho mọi loại nhà.

    Chung cư lấy diện tích căn hộ (cột sử dụng). Nhà đất lấy diện tích đất; tin nào
    chỉ ghi diện tích sử dụng thì tạm lấy số đó.
    """
    la_chung_cu = df["loai_nha"].eq("chung cư")
    df["dien_tich_m2"] = np.where(
        la_chung_cu,
        df["dien_tich_su_dung_m2"].fillna(df["dien_tich_dat_m2"]),
        df["dien_tich_dat_m2"].fillna(df["dien_tich_su_dung_m2"]),
    )
    df["don_gia_tr_m2"] = df["gia_vnd"] / df["dien_tich_m2"] / 1e6
    return df


def bo_tin_trung(df):
    """Một căn nhà được đăng nhiều lần: giữ tin có nhiều ô được điền nhất."""
    so_o_co = df.notna().sum(axis=1)
    thu_tu = so_o_co.sort_values(ascending=False, kind="stable").index
    giu = df.loc[thu_tu].drop_duplicates(KHOA_TRUNG, keep="first").index
    return df.loc[df.index.isin(giu)]


def sai_chuyen_muc(df):
    """Căn hộ bị đăng ở mục nhà đất."""
    tieu_de = df["tieu_de"].fillna("").str.lower()
    return (df["loai_nha"].ne("chung cư") & tieu_de.str.contains(MAU_CAN_HO)
            & ~tieu_de.str.contains(MAU_KHONG_PHAI_CAN_HO))


def lech_khu_vuc(df):
    """Đơn giá lệch quá LECH_KHU_VUC lần so với trung vị của cùng loại nhà trong cùng quận."""
    nhom = df.groupby(["quan_huyen", "loai_nha"])["don_gia_tr_m2"]
    trung_vi = nhom.transform("median")
    toan_thanh_pho = df.groupby("loai_nha")["don_gia_tr_m2"].transform("median")
    trung_vi = trung_vi.where(nhom.transform("size") >= NHOM_TOI_THIEU, toan_thanh_pho)
    ty_le = df["don_gia_tr_m2"] / trung_vi
    return (ty_le > LECH_KHU_VUC) | (ty_le < 1 / LECH_KHU_VUC)


def loai_dong(df):
    """Loại lần lượt các tin không dùng được. Trả về bảng sạch và nhật ký số tin bị loại."""
    nhat_ky = [("Dữ liệu thô", 0, len(df))]

    def buoc(ten, giu):
        nonlocal df
        truoc = len(df)
        df = df[giu(df)] if callable(giu) else giu
        nhat_ky.append((ten, truoc - len(df), len(df)))

    buoc("Không có giá (tin ghi thỏa thuận)", lambda d: d["gia_vnd"].notna())
    buoc("Loại nhà không xác định được (khác)", lambda d: d["loai_nha"].ne("khác"))
    buoc("Không có diện tích", lambda d: d["dien_tich_m2"].notna())
    buoc(f"Diện tích ngoài khoảng {DIEN_TICH_MIN}–{DIEN_TICH_MAX} m²",
         lambda d: d["dien_tich_m2"].between(DIEN_TICH_MIN, DIEN_TICH_MAX))
    buoc(f"Đơn giá ngoài khoảng {DON_GIA_MIN}–{DON_GIA_MAX} triệu/m²",
         lambda d: d["don_gia_tr_m2"].between(DON_GIA_MIN, DON_GIA_MAX))
    buoc(f"Giá trên {GIA_MAX / 1e9:.0f} tỷ đồng", lambda d: d["gia_vnd"].le(GIA_MAX))
    buoc("Căn hộ đăng nhầm ở mục nhà đất", lambda d: ~sai_chuyen_muc(d))
    buoc(f"Đơn giá lệch quá {LECH_KHU_VUC} lần trung vị cùng quận, cùng loại nhà",
         lambda d: ~lech_khu_vuc(d))
    buoc("Tin đăng trùng", bo_tin_trung(df))

    nhat_ky = pd.DataFrame(nhat_ky, columns=["buoc", "so_tin_loai", "so_tin_con_lai"])
    return df, nhat_ky


def xoa_gia_tri_vo_ly(df):
    """Xóa các ô có giá trị không thể đúng, giữ nguyên dòng."""
    df = df.copy()
    da_xoa = []

    sai_toa_do = df["vi_do"].notna() & ~(df["vi_do"].between(*VI_DO) & df["kinh_do"].between(*KINH_DO))
    df.loc[sai_toa_do, ["vi_do", "kinh_do"]] = np.nan
    da_xoa.append(("vi_do, kinh_do", f"ngoài khung {VI_DO[0]}–{VI_DO[1]}; {KINH_DO[0]}–{KINH_DO[1]}",
                   int(sai_toa_do.sum())))

    for cot, nho_nhat, lon_nhat in KHOANG_HOP_LE:
        sai = df[cot].notna() & ~df[cot].between(nho_nhat, lon_nhat)
        df.loc[sai, cot] = np.nan
        da_xoa.append((cot, f"ngoài khoảng {nho_nhat}–{lon_nhat}", int(sai.sum())))

    return df, pd.DataFrame(da_xoa, columns=["cot", "dieu_kien", "so_o_xoa"])


def main():
    tho = pd.read_csv(cau_hinh.CSV_THO, dtype={"ma_tin": str})
    df, nhat_ky = loai_dong(them_dien_tich(tho))
    df, da_xoa = xoa_gia_tri_vo_ly(df)

    for thu_muc in (cau_hinh.INTERIM, cau_hinh.BANG):
        thu_muc.mkdir(parents=True, exist_ok=True)
    df.to_csv(cau_hinh.CSV_SACH, index=False, encoding="utf-8-sig")
    nhat_ky.to_csv(cau_hinh.BANG / "lam_sach.csv", index=False, encoding="utf-8-sig")
    da_xoa.to_csv(cau_hinh.BANG / "sua_gia_tri.csv", index=False, encoding="utf-8-sig")

    print(nhat_ky.to_string(index=False))
    print()
    print(da_xoa.to_string(index=False))
    print(f"\nĐã ghi {len(df)} tin ra {cau_hinh.CSV_SACH}")


if __name__ == "__main__":
    main()
