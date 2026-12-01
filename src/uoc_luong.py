"""Ước lượng giá rao cho một căn nhà từ các đặc điểm của nó.

Chạy (từ thư mục gốc của dự án), mỗi đặc điểm viết dạng tên=giá trị:

    python src/uoc_luong.py loai_nha="nhà riêng" quan_huyen="Đống Đa" dien_tich_m2=40 \
        so_tang=5 mat_tien_m=4 so_phong_ngu=4 phap_ly="có sổ" vi_tri="ngõ chưa rõ"

Bắt buộc có loai_nha, quan_huyen và dien_tich_m2. Đặc điểm nào không biết thì bỏ qua,
mô hình coi đó là ô trống. Tên và giá trị hợp lệ: xem docs/quy_uoc_du_lieu.md và
danh sách GIA_TRI trong dac_trung.py. Các thuộc tính từ khóa (mat_pho_td, co_thang_may,
kinh_doanh, lo_goc, chung_cu_mini, tap_the) nhận 1 hoặc 0, mặc định là 0.
"""
import json
import sys

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

import cau_hinh
import dac_trung

BAT_BUOC = ["loai_nha", "quan_huyen", "dien_tich_m2"]
COT_TU_KHOA = ["mat_pho_td", "co_thang_may", "kinh_doanh", "lo_goc", "chung_cu_mini", "tap_the"]


def uoc_luong(can_nha):
    """Trả về (giá ước lượng, cận dưới, cận trên) của khoảng giá tham khảo, tính bằng tỷ đồng."""
    thieu = [cot for cot in BAT_BUOC if cot not in can_nha]
    if thieu:
        raise ValueError(f"Thiếu đặc điểm bắt buộc: {', '.join(thieu)}")
    la = [cot for cot in can_nha if cot not in dac_trung.THUOC_TINH]
    if la:
        raise ValueError(f"Đặc điểm không có trong mô hình: {', '.join(la)}")
    for cot, hop_le in dac_trung.GIA_TRI.items():
        if cot in can_nha and can_nha[cot] not in hop_le:
            raise ValueError(f"{cot} phải là một trong: {', '.join(hop_le)}")

    thong_tin = json.loads(cau_hinh.FILE_THAM_SO.read_text(encoding="utf-8"))
    dong = {cot: np.nan for cot in dac_trung.THUOC_TINH}
    dong.update({cot: 0 for cot in COT_TU_KHOA})
    dong.update(can_nha)
    if pd.isna(dong["vi_do"]) or pd.isna(dong["kinh_do"]):   # không biết tọa độ: lấy của quận
        toa_do = thong_tin["toa_do_quan"].get(dong["quan_huyen"], {})
        dong["vi_do"], dong["kinh_do"] = toa_do.get("vi_do", np.nan), toa_do.get("kinh_do", np.nan)
    dong["kc_trung_tam_km"] = dac_trung.khoang_cach_km(dong["vi_do"], dong["kinh_do"])

    mo_hinh = XGBRegressor()
    mo_hinh.load_model(cau_hinh.FILE_XGB)
    gia = float(np.exp(mo_hinh.predict(dac_trung.ma_hoa(pd.DataFrame([dong])))[0]))
    nhom = "chung cư" if dong["loai_nha"] == "chung cư" else "nhà đất"
    he_so_duoi, he_so_tren = thong_tin["khoang_gia"][nhom]
    return gia, gia * he_so_duoi, gia * he_so_tren


def doc_tham_so(cac_tham_so):
    can_nha = {}
    for tham_so in cac_tham_so:
        ten, _, gia_tri = tham_so.partition("=")
        can_nha[ten] = gia_tri if ten in dac_trung.GIA_TRI else float(gia_tri)
    return can_nha


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    try:
        gia, duoi, tren = uoc_luong(doc_tham_so(sys.argv[1:]))
    except ValueError as loi:
        sys.exit(str(loi))
    print(f"Giá rao ước lượng: {gia:.2f} tỷ đồng")
    print(f"Khoảng giá tham khảo: {duoi:.2f} – {tren:.2f} tỷ đồng")


if __name__ == "__main__":
    main()
