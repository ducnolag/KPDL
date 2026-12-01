"""Xuất data/raw/listings.csv sang data/exports/listings.xlsx để xem bằng Excel.

Chạy (từ thư mục gốc của dự án):  python src/xuat_excel.py

File CSV vẫn là dữ liệu gốc. File Excel chỉ là bản để xem, được tạo lại từ đầu mỗi lần
chạy; sửa trong Excel sẽ không quay ngược về CSV.
"""
import csv
import sys
from datetime import date

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import cau_hinh

CSV_PATH = cau_hinh.CSV_THO
XLSX_PATH = cau_hinh.XLSX_THO

COT_SO_NGUYEN = {"so_tang", "tang_so", "so_phong_ngu", "so_wc", "gia_vnd"}
COT_SO_THUC = {
    "do_rong_duong_m", "dien_tich_dat_m2", "dien_tich_su_dung_m2",
    "mat_tien_m", "chieu_dai_m", "vi_do", "kinh_do",
}
COT_NGAY = {"ngay_dang", "ngay_thu_thap"}

DINH_DANG_SO = {
    "gia_vnd": "#,##0",
    "vi_do": "0.000000",
    "kinh_do": "0.000000",
    "ngay_dang": "yyyy-mm-dd",
    "ngay_thu_thap": "yyyy-mm-dd",
}

DO_RONG_COT = {
    "nguon": 11, "ma_tin": 12, "url": 16, "ngay_dang": 12, "ngay_thu_thap": 13,
    "tieu_de": 50, "mo_ta": 60, "loai_nha": 11, "loai_nha_goc": 22, "vi_tri": 13,
    "quan_huyen": 15, "phuong_xa": 18, "phuong_xa_moi": 18, "duong_pho": 22,
    "huong_nha": 11, "phap_ly": 17, "noi_that": 10, "ten_du_an": 26,
    "gia_goc": 16, "gia_vnd": 18, "nguoi_dang": 11, "vi_do": 11, "kinh_do": 11,
}
DO_RONG_MAC_DINH = 12


def chuyen_gia_tri(cot, van_ban):
    """Đổi chuỗi trong CSV sang kiểu Excel hiểu được; ô trống trả về None."""
    van_ban = van_ban.strip()
    if not van_ban:
        return None
    try:
        if cot in COT_SO_NGUYEN:
            return int(float(van_ban))
        if cot in COT_SO_THUC:
            return float(van_ban)
        if cot in COT_NGAY:
            return date.fromisoformat(van_ban)
    except ValueError:
        pass  # giá trị lạ thì giữ nguyên dạng chữ để còn nhìn thấy
    return ILLEGAL_CHARACTERS_RE.sub("", van_ban)


def main():
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        doc = csv.DictReader(f)
        cac_cot = doc.fieldnames
        cac_dong = list(doc)

    wb = Workbook()
    ws = wb.active
    ws.title = "Dữ liệu"

    font_tieu_de = Font(bold=True, color="FFFFFF")
    nen_tieu_de = PatternFill("solid", fgColor="305496")
    font_lien_ket = Font(color="0563C1", underline="single")

    ws.append(cac_cot)
    for o in ws[1]:
        o.font = font_tieu_de
        o.fill = nen_tieu_de
        o.alignment = Alignment(horizontal="center", vertical="center")

    for so_dong, dong in enumerate(cac_dong, start=2):
        for so_cot, cot in enumerate(cac_cot, start=1):
            gia_tri = chuyen_gia_tri(cot, dong.get(cot) or "")
            if gia_tri is None:
                continue
            o = ws.cell(row=so_dong, column=so_cot, value=gia_tri)
            if isinstance(gia_tri, str):
                # Tiêu đề bắt đầu bằng "=" sẽ bị Excel coi là công thức nếu không ép kiểu chữ.
                o.data_type = "s"
            if cot in DINH_DANG_SO:
                o.number_format = DINH_DANG_SO[cot]
            if cot == "url":
                o.hyperlink = gia_tri
                o.font = font_lien_ket

    for so_cot, cot in enumerate(cac_cot, start=1):
        ws.column_dimensions[get_column_letter(so_cot)].width = DO_RONG_COT.get(cot, DO_RONG_MAC_DINH)

    ws.freeze_panes = "C2"  # giữ dòng tiêu đề và hai cột nguon, ma_tin khi cuộn
    ws.auto_filter.ref = ws.dimensions

    XLSX_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        wb.save(XLSX_PATH)
    except PermissionError:
        sys.exit(f"Không ghi được {XLSX_PATH}. Hãy đóng file này trong Excel rồi chạy lại.")
    print(f"Đã xuất {len(cac_dong)} dòng, {len(cac_cot)} cột ra {XLSX_PATH}")


if __name__ == "__main__":
    main()
