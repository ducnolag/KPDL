"""Bước 3: tạo thuộc tính, chọn thuộc tính và chia tập huấn luyện / kiểm tra.

Chạy (từ thư mục gốc của dự án):  python src/dac_trung.py

Đọc  data/interim/tin_sach.csv
Ghi  data/processed/train.csv, data/processed/test.csv

Các hàm tao_thuoc_tinh() và ma_hoa() còn được huan_luyen.py, danh_gia.py và
uoc_luong.py gọi lại, để dữ liệu lúc huấn luyện và lúc ước lượng đi qua cùng một cách
biến đổi.
"""
import re

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

import cau_hinh

HO_GUOM = (21.0288, 105.8525)   # mốc trung tâm thành phố để tính khoảng cách
TY_LE_KIEM_TRA = 0.2

# Giá trị hợp lệ của từng thuộc tính phân loại (theo docs/quy_uoc_du_lieu.md).
# Cố định danh sách để tập huấn luyện, tập kiểm tra và một căn nhà mới luôn ra cùng số cột.
GIA_TRI = {
    "loai_nha": ["nhà riêng", "chung cư", "biệt thự", "liền kề", "shophouse"],
    "vi_tri": ["mặt phố", "ngõ ô tô", "ngõ nhỏ", "ngõ chưa rõ"],
    "quan_huyen": [
        "Ba Đình", "Hoàn Kiếm", "Tây Hồ", "Long Biên", "Cầu Giấy", "Đống Đa", "Hai Bà Trưng",
        "Hoàng Mai", "Thanh Xuân", "Nam Từ Liêm", "Bắc Từ Liêm", "Hà Đông", "Sơn Tây",
        "Ba Vì", "Chương Mỹ", "Đan Phượng", "Đông Anh", "Gia Lâm", "Hoài Đức", "Mê Linh",
        "Mỹ Đức", "Phú Xuyên", "Phúc Thọ", "Quốc Oai", "Sóc Sơn", "Thạch Thất", "Thanh Oai",
        "Thanh Trì", "Thường Tín", "Ứng Hòa",
    ],
    "phap_ly": ["có sổ", "đang chờ sổ", "hợp đồng mua bán", "khác"],
    "noi_that": ["không", "cơ bản", "đầy đủ", "cao cấp"],
    "huong_nha": ["Đông", "Tây", "Nam", "Bắc", "Đông Bắc", "Đông Nam", "Tây Bắc", "Tây Nam"],
}

# Thuộc tính ứng viên, chia theo nhóm ý nghĩa. khao_sat.py thử bỏ từng nhóm để đo đóng góp.
UNG_VIEN = {
    "loai_nha": ["loai_nha"],
    "vi_tri": ["vi_tri"],
    "quan_huyen": ["quan_huyen"],
    "toa_do": ["vi_do", "kinh_do", "kc_trung_tam_km"],
    "dien_tich": ["dien_tich_m2"],
    "dien_tich_su_dung": ["dien_tich_su_dung_m2"],
    "mat_tien": ["mat_tien_m"],
    "chieu_dai": ["chieu_dai_m"],
    "so_tang": ["so_tang"],
    "so_phong_ngu": ["so_phong_ngu"],
    "so_wc": ["so_wc"],
    "phap_ly": ["phap_ly"],
    "noi_that": ["noi_that"],
    "huong_nha": ["huong_nha"],
    "mat_pho_td": ["mat_pho_td"],
    "ngo_td": ["ngo_td"],
    "co_thang_may": ["co_thang_may"],
    "o_to": ["o_to"],
    "kinh_doanh": ["kinh_doanh"],
    "lo_goc": ["lo_goc"],
    "loai_can_ho": ["chung_cu_mini", "tap_the"],
}
TU_KHOA_NHA_DAT = ["mat_pho_td", "ngo_td", "co_thang_may", "o_to", "kinh_doanh", "lo_goc"]

# Thuộc tính được chọn sau khảo sát (mục 3.3 của báo cáo). Bốn nhóm bị loại là chieu_dai,
# huong_nha, ngo_td và o_to: không thấy quan hệ với đơn giá và bỏ đi thì sai số không tăng.
NHOM_DUOC_CHON = [
    "loai_nha", "vi_tri", "quan_huyen", "toa_do", "dien_tich", "dien_tich_su_dung",
    "mat_tien", "so_tang", "so_phong_ngu", "so_wc", "phap_ly", "noi_that",
    "mat_pho_td", "co_thang_may", "kinh_doanh", "lo_goc", "loai_can_ho",
]
THUOC_TINH = [cot for nhom in NHOM_DUOC_CHON for cot in UNG_VIEN[nhom]]

# Thuộc tính số còn ô trống sau bước tạo thuộc tính
COT_CO_THE_TRONG = ["dien_tich_su_dung_m2", "mat_tien_m", "chieu_dai_m", "so_tang",
                    "so_phong_ngu", "so_wc"]

# Tên dùng trong bảng và hình của báo cáo
TEN_HIEN_THI = {
    "loai_nha": "Loại nhà", "vi_tri": "Vị trí (nhãn của trang nguồn)", "quan_huyen": "Quận, huyện",
    "toa_do": "Tọa độ và khoảng cách tới trung tâm", "dien_tich": "Diện tích",
    "dien_tich_su_dung": "Diện tích sử dụng", "mat_tien": "Mặt tiền", "chieu_dai": "Chiều dài",
    "so_tang": "Số tầng", "so_phong_ngu": "Số phòng ngủ", "so_wc": "Số phòng vệ sinh",
    "phap_ly": "Pháp lý", "noi_that": "Nội thất", "huong_nha": "Hướng nhà",
    "mat_pho_td": "Từ khóa “mặt phố” trong tiêu đề", "ngo_td": "Từ khóa “ngõ” trong tiêu đề",
    "co_thang_may": "Từ khóa “thang máy”", "o_to": "Từ khóa “ô tô”",
    "kinh_doanh": "Từ khóa “kinh doanh”", "lo_goc": "Từ khóa “lô góc”",
    "loai_can_ho": "Loại căn hộ (mini, tập thể)",
}

MUC_TIEU = "gia_ty"
COT_KEM_THEO = ["nguon", "ma_tin"]   # không đưa vào mô hình, chỉ để tra lại tin gốc

# ----------------------------------------------------------------- trích từ tiêu đề, mô tả

MAU_SO_TANG = re.compile(r"(\d{1,2})\s*(?:tầng|tang|t\b)(?!\s*hầm)")
MAU_MAT_TIEN = re.compile(
    r"(?:mặt tiền|mt)\s*(?:rộng|:|=|~|khoảng|hơn|gần)?\s*(\d{1,2}(?:[.,]\d{1,2})?)\s*m(?!2|²|\d)")
TU_KHOA_TIEU_DE = {          # chỉ tìm trong tiêu đề, vì mô tả hay nhắc "gần mặt phố", "ra ngõ"
    "mat_pho_td": r"mặt phố|mặt đường|mp",
    "ngo_td": r"ngõ|ngách|hẻm",
}
TU_KHOA = {                  # tìm trong cả tiêu đề và mô tả
    "co_thang_may": r"thang máy",
    "o_to": r"ô tô|ôtô|oto|xe hơi|gara",
    "kinh_doanh": r"kinh doanh",
    "lo_goc": r"lô góc|(?:2|hai|3|ba) mặt (?:thoáng|tiền|ngõ|phố|đường)",
}


def so_tang_trong_van_ban(van_ban):
    """Số tầng đầu tiên được nhắc tới, ví dụ '5 tầng', '3 T'. Không thấy thì trả về NaN."""
    for so in MAU_SO_TANG.findall(van_ban):
        if 1 <= int(so) <= 12:
            return float(so)
    return np.nan


def mat_tien_trong_van_ban(van_ban):
    """Chiều rộng mặt tiền, ví dụ 'MT 4m', 'mặt tiền 5,2m'."""
    khop = MAU_MAT_TIEN.search(van_ban)
    if not khop:
        return np.nan
    gia_tri = float(khop.group(1).replace(",", "."))
    return gia_tri if 1.5 <= gia_tri <= 30 else np.nan


def bo_sung_tu_van_ban(df):
    """Điền số tầng, mặt tiền còn trống và tạo các thuộc tính từ khóa từ tiêu đề, mô tả."""
    tieu_de = df["tieu_de"].fillna("").str.lower()
    van_ban = tieu_de + " . " + df["mo_ta"].fillna("").str.lower()
    la_nha_dat = df["loai_nha"].ne("chung cư")   # hai thuộc tính này không áp dụng cho chung cư

    thieu = la_nha_dat & df["so_tang"].isna()
    df.loc[thieu, "so_tang"] = van_ban[thieu].map(so_tang_trong_van_ban)
    thieu = la_nha_dat & df["mat_tien_m"].isna()
    df.loc[thieu, "mat_tien_m"] = van_ban[thieu].map(mat_tien_trong_van_ban)

    for cot, mau in TU_KHOA_TIEU_DE.items():
        df[cot] = tieu_de.str.contains(mau, regex=True).astype(int)
    for cot, mau in TU_KHOA.items():
        df[cot] = van_ban.str.contains(mau, regex=True).astype(int)

    # Loại căn hộ: trang nguồn có nhãn riêng cho chung cư mini và tập thể (cột loai_nha_goc),
    # tin nào không có nhãn thì tìm trong tiêu đề, mô tả.
    nhan_goc = df["loai_nha_goc"].fillna("").str.lower()
    df["chung_cu_mini"] = (~la_nha_dat & (nhan_goc.str.contains("mini")
                           | van_ban.str.contains(r"ccmn|chung cư mini|cc mini"))).astype(int)
    df["tap_the"] = (~la_nha_dat & (nhan_goc.str.contains("tập thể")
                     | van_ban.str.contains("tập thể"))).astype(int)
    return df


# ----------------------------------------------------------------------------- vị trí

def dien_toa_do(df, toa_do_phuong=None):
    """Tin không có tọa độ nhận tọa độ trung vị của phường, không có thì của quận."""
    if toa_do_phuong is None:
        toa_do_phuong = bang_toa_do(df)
    theo_phuong, theo_quan = toa_do_phuong
    for cot in ("vi_do", "kinh_do"):
        khoa = list(zip(df["quan_huyen"], df["phuong_xa"]))
        df[cot] = df[cot].fillna(pd.Series([theo_phuong[cot].get(k, np.nan) for k in khoa], index=df.index))
        df[cot] = df[cot].fillna(df["quan_huyen"].map(theo_quan[cot]))
    return df


def bang_toa_do(df):
    """Tọa độ trung vị của từng phường và từng quận, tính từ các tin có tọa độ."""
    co = df.dropna(subset=["vi_do", "kinh_do"])
    theo_phuong = co.groupby(["quan_huyen", "phuong_xa"])[["vi_do", "kinh_do"]].median().to_dict()
    theo_quan = co.groupby("quan_huyen")[["vi_do", "kinh_do"]].median().to_dict()
    return theo_phuong, theo_quan


def khoang_cach_km(vi_do, kinh_do, moc=HO_GUOM):
    """Khoảng cách theo đường chim bay tới một mốc (công thức haversine)."""
    vi1, kinh1, vi2, kinh2 = map(np.radians, (vi_do, kinh_do, moc[0], moc[1]))
    a = np.sin((vi2 - vi1) / 2) ** 2 + np.cos(vi1) * np.cos(vi2) * np.sin((kinh2 - kinh1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


# ------------------------------------------------------------------- bảng thuộc tính

def tao_thuoc_tinh(df, toa_do_phuong=None):
    """Từ bảng tin đã làm sạch, tạo đủ các thuộc tính ứng viên (chưa mã hóa)."""
    df = df.copy()
    df = bo_sung_tu_van_ban(df)
    df = dien_toa_do(df, toa_do_phuong)
    df["kc_trung_tam_km"] = khoang_cach_km(df["vi_do"], df["kinh_do"])
    # Với chung cư, diện tích sử dụng chính là diện tích căn hộ nên không giữ hai lần.
    df.loc[df["loai_nha"].eq("chung cư"), "dien_tich_su_dung_m2"] = np.nan
    if "gia_vnd" in df:
        df[MUC_TIEU] = df["gia_vnd"] / 1e9
    return df


def ma_hoa(df, cac_cot=None, dien_o_trong=False, trung_vi=None):
    """Đổi bảng thuộc tính thành ma trận số cho mô hình.

    Thuộc tính phân loại được mã hóa one-hot; ô trống thì mọi cột của thuộc tính đó
    bằng 0. Thuộc tính số giữ nguyên, kể cả ô trống (XGBoost tự xử lý).

    dien_o_trong=True dùng cho hồi quy tuyến tính và cây quyết định, là hai mô hình
    không nhận ô trống: ô trống của thuộc tính số được điền bằng trung vị (lấy từ tập
    huấn luyện, truyền qua `trung_vi`) và thêm một cột `<tên>_trong` đánh dấu ô đã điền.
    """
    cac_cot = cac_cot or THUOC_TINH
    X = pd.DataFrame(index=df.index)
    for cot in cac_cot:
        if cot in GIA_TRI:
            for gia_tri in GIA_TRI[cot]:
                X[f"{cot}={gia_tri}"] = (df[cot] == gia_tri).astype(int)
        else:
            X[cot] = df[cot].astype(float)
            if dien_o_trong and cot in COT_CO_THE_TRONG:
                X[f"{cot}_trong"] = X[cot].isna().astype(int)
    if dien_o_trong:
        X = X.fillna(X.median() if trung_vi is None else trung_vi)
    return X


def nhom_cua_cot(ten_cot):
    """Tên thuộc tính gốc của một cột trong ma trận, ví dụ 'quan_huyen=Ba Đình' -> 'quan_huyen'."""
    return ten_cot.split("=")[0].removesuffix("_trong")


def main():
    sach = pd.read_csv(cau_hinh.CSV_SACH, dtype={"ma_tin": str})
    bang = tao_thuoc_tinh(sach)

    tat_ca = [cot for nhom in UNG_VIEN.values() for cot in nhom]
    bang = bang[COT_KEM_THEO + tat_ca + [MUC_TIEU]]
    train, test = train_test_split(bang, test_size=TY_LE_KIEM_TRA, stratify=bang["loai_nha"],
                                   random_state=cau_hinh.HAT_GIONG)

    cau_hinh.PROCESSED.mkdir(parents=True, exist_ok=True)
    train.to_csv(cau_hinh.CSV_TRAIN, index=False, encoding="utf-8-sig")
    test.to_csv(cau_hinh.CSV_TEST, index=False, encoding="utf-8-sig")
    print(f"Tập huấn luyện: {len(train)} tin, tập kiểm tra: {len(test)} tin")
    print(f"Thuộc tính ứng viên: {len(tat_ca)}, được chọn: {len(THUOC_TINH)}")


if __name__ == "__main__":
    main()
