# -*- coding: utf-8 -*-
"""
Công cụ thu thập tin rao bán nhà ở Hà Nội (nhà riêng, biệt thự, liền kề, chung cư).

Nguồn:
  - nhatot    : Nhà Tốt (dữ liệu JSON có cấu trúc, có tọa độ, nội thất, số WC)
  - mogi      : mogi.vn (HTML; có pháp lý, kích thước lô đất, tọa độ)
  - alonhadat : alonhadat.com.vn (HTML; có độ rộng đường trước nhà, nhưng trang này
                bật xác minh robot sau khoảng 35 trang nên mỗi lần chỉ lấy được ít)

Cách dùng (chạy từ thư mục gốc của dự án):
  python src/thu_thap.py nhatot                 # cào toàn bộ tin bán nhà + chung cư Hà Nội
  python src/thu_thap.py mogi --pages 25        # mỗi loại nhà lấy 25 trang danh sách (15 tin/trang)
  python src/thu_thap.py alonhadat --pages 2    # mỗi (loại nhà, quận) lấy 2 trang đầu
  python src/thu_thap.py chitiet --max 30       # bổ sung pháp lý, mô tả đầy đủ cho tin alonhadat
  python src/thu_thap.py thongke                # thống kê file dữ liệu

Chỉ chạy MỘT lệnh tại một thời điểm, vì các lệnh cùng ghi vào một file dữ liệu.
Khi trang nguồn từ chối (403/429/trang xác minh), công cụ tự dừng và giữ phần đã cào;
nó không tìm cách vượt qua lớp chặn.

Mỗi lần chạy sẽ GHI THÊM dòng mới vào data/raw/listings.csv (một dòng = một tin tại một
ngày thu thập), không ghi đè. Chạy lại trong cùng ngày thì các tin đã có sẽ được bỏ qua,
nên nếu bị ngắt giữa chừng chỉ cần chạy lại lệnh cũ.

Chỉ dùng thư viện chuẩn của Python, không cần cài thêm gì.
"""
import argparse
import csv
import gzip
import html
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import cau_hinh

CSV_PATH = str(cau_hinh.CSV_THO)
DETAIL_CACHE_PATH = str(cau_hinh.CACHE_ALONHADAT)

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
VN_TZ = timezone(timedelta(hours=7))

# Thứ tự cột của file dữ liệu. Ý nghĩa và quy tắc điền: xem docs/quy_uoc_du_lieu.md
COLUMNS = [
    "nguon", "ma_tin", "url", "ngay_dang", "ngay_thu_thap",
    "tieu_de", "mo_ta",
    "loai_nha", "loai_nha_goc", "vi_tri", "do_rong_duong_m",
    "quan_huyen", "phuong_xa", "phuong_xa_moi", "duong_pho",
    "dien_tich_dat_m2", "dien_tich_su_dung_m2", "mat_tien_m", "chieu_dai_m",
    "so_tang", "tang_so", "so_phong_ngu", "so_wc",
    "huong_nha", "phap_ly", "noi_that", "ten_du_an",
    "gia_goc", "gia_vnd", "nguoi_dang",
    "vi_do", "kinh_do",
]

NGUONG_NGO_O_TO_M = 3.0  # ngõ rộng từ 3 m trở lên được coi là "ngõ ô tô"


class BiChan(Exception):
    """Trang nguồn từ chối phục vụ (403/429 hoặc trả về trang xác minh)."""


# --------------------------------------------------------------------------- #
# Tiện ích chung
# --------------------------------------------------------------------------- #

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def fetch(url, delay=(1.0, 2.0), retries=3):
    """Tải một URL, có nghỉ giữa các lần gọi. Trả về chuỗi văn bản.

    - Lỗi mạng / lỗi 5xx: thử lại vài lần, mỗi lần chờ lâu hơn.
    - 403 / 429: coi như bị chặn, dừng hẳn (không cố vượt qua).
    """
    last_err = None
    for attempt in range(1, retries + 1):
        time.sleep(random.uniform(*delay))
        req = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9",
            "Accept-Encoding": "gzip",
        })
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                raise BiChan(f"HTTP {e.code} tại {url}")
            if e.code == 404:
                return ""
            last_err = e
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            last_err = e
        log(f"  lỗi tải ({last_err}), thử lại lần {attempt}/{retries}...")
        time.sleep(5 * attempt)
    raise RuntimeError(f"Không tải được {url}: {last_err}")


def to_float(text):
    """'3,5m' -> 3.5 ; '73' -> 73.0 ; không đọc được -> None."""
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return float(text)
    m = re.search(r"\d+(?:[.,]\d+)?", str(text))
    if not m:
        return None
    return float(m.group(0).replace(",", "."))


def fmt_num(x, ndigits=2):
    """Số -> chuỗi gọn ('3.5', '40'); None hoặc <= 0 -> ''."""
    if x is None or x == "":
        return ""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return ""
    if x <= 0:
        return ""
    x = round(x, ndigits)
    return str(int(x)) if x == int(x) else str(x)


def fmt_int(x):
    if x is None or x == "":
        return ""
    try:
        x = int(float(x))
    except (TypeError, ValueError):
        return ""
    return str(x) if x > 0 else ""


def clean_text(s):
    """Bỏ thẻ HTML, giải mã ký tự, gom khoảng trắng thừa (giữ xuống dòng)."""
    if not s:
        return ""
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\r\f\v\xa0]+", " ", s)
    s = re.sub(r" ?\n ?", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


_TIEN_TO = {
    "quan": ("Quận ", "Huyện ", "Thị xã ", "Thị Xã "),
    "phuong": ("Phường ", "Xã ", "Thị trấn ", "Thị Trấn "),
    "duong": ("Đường ", "Phố "),
}


# Tên phố mà chữ "Phố" là một phần của tên riêng -> không được cắt.
_PHO_LA_TEN_RIENG = {"huế", "trạm", "vọng", "viên", "nhổn"}


def bo_tien_to(name, kind):
    """'Quận Cầu Giấy' -> 'Cầu Giấy'; 'ĐƯỜNG AN THỌ' -> 'An Thọ'.

    Chỉ bỏ MỘT tiền tố ở đầu, không phân biệt hoa thường. Tên viết toàn chữ hoa
    hoặc toàn chữ thường được đưa về dạng viết hoa chữ cái đầu mỗi từ.
    """
    name = re.sub(r"\s+", " ", (name or "")).strip()
    if name.isupper() or name.islower():
        name = name.title()
    for p in _TIEN_TO[kind]:
        if name.lower().startswith(p.lower()) and len(name) > len(p):
            con_lai = name[len(p):].strip()
            if p == "Phố " and con_lai.lower() in _PHO_LA_TEN_RIENG:
                return "Phố " + con_lai
            return con_lai
    return name


def xac_dinh_vi_tri(loai_nha, la_mat_pho, do_rong_duong, co_o_to, la_ngo):
    """Quy tắc thống nhất cho cột vi_tri (chỉ áp dụng cho nhà riêng)."""
    if loai_nha == "chung cư":
        return ""
    if la_mat_pho:
        return "mặt phố"
    if loai_nha != "nhà riêng":
        return ""  # biệt thự, liền kề: đường nội khu, không xếp vào ngõ
    if do_rong_duong:
        return "ngõ ô tô" if do_rong_duong >= NGUONG_NGO_O_TO_M else "ngõ nhỏ"
    if co_o_to:
        return "ngõ ô tô"
    if la_ngo:
        return "ngõ chưa rõ"
    return ""


def co_shophouse(text):
    return bool(re.search(r"shop\s*-?\s*house", text or "", re.I))


# --------------------------------------------------------------------------- #
# Đọc / ghi file dữ liệu
# --------------------------------------------------------------------------- #

def doc_csv():
    if not os.path.exists(CSV_PATH):
        return []
    with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def ghi_csv(rows):
    """Ghi lại toàn bộ file (ghi ra file tạm rồi mới thay thế để không hỏng dữ liệu)."""
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    tmp = CSV_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLUMNS})
    os.replace(tmp, CSV_PATH)


class BoGhi:
    """Ghi thêm dòng vào listings.csv, bỏ qua tin đã thu thập trong cùng ngày."""

    def __init__(self):
        os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
        self.da_co = {(r["nguon"], r["ma_tin"], r["ngay_thu_thap"]) for r in doc_csv()}
        moi = not os.path.exists(CSV_PATH)
        self.f = open(CSV_PATH, "a", encoding="utf-8-sig" if moi else "utf-8", newline="")
        self.w = csv.DictWriter(self.f, fieldnames=COLUMNS, extrasaction="ignore")
        if moi:
            self.w.writeheader()
        self.so_moi = 0

    def them(self, row):
        key = (row["nguon"], row["ma_tin"], row["ngay_thu_thap"])
        if key in self.da_co:
            return False
        self.da_co.add(key)
        self.w.writerow({c: row.get(c, "") for c in COLUMNS})
        self.so_moi += 1
        if self.so_moi % 20 == 0:
            self.f.flush()  # ghi xuống đĩa thường xuyên để không mất dữ liệu nếu bị ngắt
        return True

    def dong(self):
        self.f.flush()
        self.f.close()


# --------------------------------------------------------------------------- #
# Nguồn 1: Nhà Tốt
# --------------------------------------------------------------------------- #

NHATOT_API = "https://gateway.chotot.com/v1/public/ad-listing"
NHATOT_VUNG_HA_NOI = 12000
NHATOT_DANH_MUC = {1020: "nhà", 1010: "chung cư"}

# Các bảng mã dưới đây đã được đối chiếu với nhãn do chính trang trả về.
NT_LOAI_NHA = {1: "Nhà mặt phố, mặt tiền", 2: "Nhà biệt thự",
               3: "Nhà ngõ, hẻm", 4: "Nhà phố liền kề"}
NT_HUONG = {1: "Đông", 2: "Tây", 3: "Nam", 4: "Bắc",
            5: "Đông Bắc", 6: "Đông Nam", 7: "Tây Bắc", 8: "Tây Nam"}
NT_PHAP_LY = {1: "có sổ", 6: "có sổ", 2: "đang chờ sổ", 5: "hợp đồng mua bán"}
NT_NOI_THAT = {1: "cao cấp", 2: "đầy đủ", 3: "cơ bản", 4: "không"}
NT_DAC_DIEM_HEM_XE_HOI = 2


def nhatot_url(list_id):
    """Đường dẫn rút gọn theo mã tin; trang tự chuyển hướng về địa chỉ đầy đủ của tin
    (vd. https://www.nhatot.com/mua-ban-nha-dat-quan-ha-dong-ha-noi/<mã tin>.htm)."""
    return f"https://www.chotot.com/{list_id}.htm"


def _nt_nhan(ad, key):
    """Lấy nhãn chữ của một thuộc tính (vd. loại chung cư) từ feature_params."""
    for nhom in (ad.get("feature_params") or {}).values():
        for it in (nhom or {}).get("items") or []:
            if it.get("id") == key:
                return it.get("value") or ""
    return ""


def nhatot_to_row(ad, danh_muc, hom_nay):
    tieu_de = (ad.get("subject") or "").strip()
    la_chung_cu = danh_muc == 1010
    ht = ad.get("house_type")

    if la_chung_cu:
        loai_nha = "chung cư"
        loai_goc = _nt_nhan(ad, "apartment_type") or "Căn hộ/Chung cư"
    else:
        loai_goc = NT_LOAI_NHA.get(ht, "")
        loai_nha = {1: "nhà riêng", 3: "nhà riêng", 2: "biệt thự", 4: "liền kề"}.get(ht, "khác")
        if co_shophouse(tieu_de):
            loai_nha = "shophouse"

    dac_diem = ad.get("pty_characteristics") or []
    vi_tri = xac_dinh_vi_tri(
        loai_nha,
        la_mat_pho=(ht == 1 or ad.get("is_main_street") is True),
        do_rong_duong=None,  # Nhà Tốt không có trường độ rộng đường
        co_o_to=NT_DAC_DIEM_HEM_XE_HOI in dac_diem,
        la_ngo=(ht == 3),
    )

    ms = ad.get("orig_list_time") or ad.get("list_time")
    ngay_dang = datetime.fromtimestamp(ms / 1000, VN_TZ).strftime("%Y-%m-%d") if ms else ""

    pl = ad.get("property_legal_document")
    phap_ly = "" if pl is None else NT_PHAP_LY.get(pl, "khác")

    gia = ad.get("price")
    return {
        "nguon": "nhatot",
        "ma_tin": str(ad.get("list_id")),
        "url": nhatot_url(ad.get("list_id")),
        "ngay_dang": ngay_dang,
        "ngay_thu_thap": hom_nay,
        "tieu_de": tieu_de,
        "mo_ta": clean_text(ad.get("body") or ""),
        "loai_nha": loai_nha,
        "loai_nha_goc": loai_goc,
        "vi_tri": vi_tri,
        "do_rong_duong_m": "",
        "quan_huyen": bo_tien_to(ad.get("area_name"), "quan"),
        "phuong_xa": bo_tien_to(ad.get("ward_name"), "phuong"),
        "phuong_xa_moi": bo_tien_to(ad.get("ward_name_v3"), "phuong"),
        "duong_pho": bo_tien_to(ad.get("street_name"), "duong"),
        # Với nhà: "size" là diện tích đất, "living_size" là diện tích sử dụng.
        # Với chung cư: "size" là diện tích căn hộ (diện tích sử dụng).
        "dien_tich_dat_m2": "" if la_chung_cu else fmt_num(ad.get("size")),
        "dien_tich_su_dung_m2": fmt_num(ad.get("size") if la_chung_cu else ad.get("living_size")),
        "mat_tien_m": "" if la_chung_cu else fmt_num(ad.get("width")),
        "chieu_dai_m": "" if la_chung_cu else fmt_num(ad.get("length")),
        "so_tang": "" if la_chung_cu else fmt_int(ad.get("floors")),
        "tang_so": fmt_int(ad.get("floornumber")) if la_chung_cu else "",
        "so_phong_ngu": fmt_int(ad.get("rooms")),
        "so_wc": fmt_int(ad.get("toilets")),
        "huong_nha": NT_HUONG.get(ad.get("direction"), ""),
        "phap_ly": phap_ly,
        "noi_that": NT_NOI_THAT.get(ad.get("furnishing_sell"), ""),
        "ten_du_an": (ad.get("pty_project_name") or "").strip(),
        "gia_goc": (ad.get("price_string") or "").strip(),
        "gia_vnd": fmt_int(gia),
        "nguoi_dang": "môi giới" if ad.get("company_ad") else "chính chủ",
        "vi_do": fmt_num(ad.get("latitude"), 6),
        "kinh_do": fmt_num(ad.get("longitude"), 6),
    }


def crawl_nhatot(args):
    hom_nay = date.today().isoformat()
    bo_ghi = BoGhi()
    try:
        for cg, ten in NHATOT_DANH_MUC.items():
            if args.loai and ten not in args.loai:
                continue
            offset, tong, da_thay = 0, None, 0
            while True:
                if args.max and bo_ghi.so_moi >= args.max:
                    break
                url = (f"{NHATOT_API}?cg={cg}&region_v2={NHATOT_VUNG_HA_NOI}"
                       f"&st=s,k&limit=50&o={offset}")
                d = json.loads(fetch(url, delay=(1.0, 1.8)) or "{}")
                ads = d.get("ads") or []
                if tong is None:
                    tong = d.get("total")
                    log(f"Nhà Tốt - {ten}: trang báo có {tong} tin")
                if not ads:
                    break
                for ad in ads:
                    if ad.get("type") != "s":  # chỉ lấy tin BÁN
                        continue
                    da_thay += 1
                    bo_ghi.them(nhatot_to_row(ad, cg, hom_nay))
                offset += len(ads)
                if offset % 500 == 0:
                    log(f"  {ten}: đã duyệt {offset}/{tong}, thêm mới {bo_ghi.so_moi} dòng")
            log(f"Nhà Tốt - {ten}: duyệt {da_thay} tin")
    except BiChan as e:
        log(f"DỪNG: Nhà Tốt từ chối truy cập ({e}). Hãy chờ vài giờ rồi chạy lại lệnh này.")
    finally:
        bo_ghi.dong()
    log(f"Xong. Thêm {bo_ghi.so_moi} dòng mới vào {CSV_PATH}")


# --------------------------------------------------------------------------- #
# Nguồn 2: alonhadat.com.vn
# --------------------------------------------------------------------------- #

ALO = "https://alonhadat.com.vn"

# slug trên URL -> (loai_nha mặc định, nhãn gốc của trang)
ALO_LOAI = {
    "nha-mat-tien": ("nhà riêng", "Nhà mặt tiền"),
    "nha-trong-hem": ("nhà riêng", "Nhà trong hẻm"),
    "biet-thu-nha-lien-ke": (None, "Biệt thự, nhà liền kề"),
    "can-ho-chung-cu": ("chung cư", "Căn hộ chung cư"),
}

ALO_QUAN = {
    407: "quan-ba-dinh", 704: "quan-bac-tu-liem", 408: "quan-cau-giay",
    409: "quan-dong-da", 410: "quan-ha-dong", 411: "quan-hai-ba-trung",
    412: "hoan-kiem", 413: "quan-hoang-mai", 414: "quan-long-bien",
    434: "quan-nam-tu-liem", 415: "quan-tay-ho", 416: "quan-thanh-xuan",
    417: "thi-xa-son-tay", 418: "huyen-ba-vi", 419: "huyen-chuong-my",
    420: "huyen-dan-phuong", 421: "huyen-dong-anh", 422: "huyen-gia-lam",
    423: "huyen-hoai-duc", 424: "huyen-me-linh", 425: "huyen-my-duc",
    426: "huyen-phu-xuyen", 427: "huyen-phuc-tho", 428: "huyen-quoc-oai",
    429: "huyen-soc-son", 430: "huyen-thach-that", 431: "huyen-thanh-oai",
    432: "huyen-thanh-tri", 433: "huyen-thuong-tin", 435: "huyen-ung-hoa",
}

ALO_HUONG_HOP_LE = set(NT_HUONG.values())


def alo_url_trang(loai_slug, quan_id, trang):
    goc = f"{ALO}/nha-dat/can-ban/{loai_slug}/ha-noi/{quan_id}/{ALO_QUAN[quan_id]}"
    return f"{goc}.html" if trang == 1 else f"{goc}/trang--{trang}.html"


def _tim(pattern, text, group=1, flags=re.S):
    m = re.search(pattern, text, flags)
    return m.group(group) if m else None


def alo_phan_loai_bt_lk(text):
    """Chuyên mục 'Biệt thự, nhà liền kề' gộp 2 loại -> tách theo chữ trong tin."""
    text = text or ""
    t = text.lower()
    if co_shophouse(t):
        return "shophouse"
    # "BT", "LK" viết hoa đứng riêng là cách viết tắt quen thuộc trong tin rao
    bt = bool(re.search(r"biệt thự|biet thu", t) or re.search(r"(?<![A-Za-zÀ-ỹ])BT(?![A-Za-zÀ-ỹ])", text))
    lk = bool(re.search(r"liền kề|lien ke", t) or re.search(r"(?<![A-Za-zÀ-ỹ])LK(?![A-Za-zÀ-ỹ])", text))
    if bt and not lk:
        return "biệt thự"
    if lk and not bt:
        return "liền kề"
    return "khác"  # tin không nói rõ (hoặc nhắc cả hai) -> không đoán


def alo_phap_ly(text):
    t = (text or "").strip().lower()
    if not t or t.startswith("-") or t.startswith("_"):
        return ""
    if "sổ hồng" in t or "sổ đỏ" in t:
        return "có sổ"
    return "khác"


def alo_parse_danh_sach(page_html, loai_slug, hom_nay):
    """Đọc một trang danh sách -> (các dòng dữ liệu, tổng số trang)."""
    tong_trang = _tim(r"trong tổng số ([\d.]+) trang", page_html)
    tong_trang = int(tong_trang.replace(".", "")) if tong_trang else 1
    loai_mac_dinh, loai_goc = ALO_LOAI[loai_slug]
    rows = []
    for art in re.findall(r"<article class='property-item'.*?</article>", page_html, re.S):
        href = _tim(r"href='(/[^']+?-(\d+)\.html)'", art)
        ma_tin = _tim(r"href='/[^']+?-(\d+)\.html'", art)
        if not href or not ma_tin:
            continue
        tieu_de = clean_text(_tim(r"<h3[^>]*>(.*?)</h3>", art) or "")
        tom_tat = _tim(r"<p class='brief'[^>]*>(.*?)</p>", art) or ""
        tom_tat = clean_text(re.sub(r"<span class='view-detail'>.*?</span>", "", tom_tat, flags=re.S))

        gia_vnd = _tim(r"itemprop='price' content='(\d+)'", art)
        gia_goc = clean_text(_tim(r"itemprop='price'[^>]*>(.*?)</span>", art) or "")
        if not gia_goc:
            gia_goc = clean_text(_tim(r"<span class='price'[^>]*>(.*?)</span>", art) or "")
            gia_goc = re.sub(r"^Giá:\s*", "", gia_goc)

        dien_tich = to_float(_tim(r"itemprop='floorSize'.*?itemprop='value'>([^<]+)<", art))
        do_rong_duong = to_float(_tim(r"<span class='street-width'>([^<]+)<", art))
        so_tang = to_float(_tim(r"<span class='floors'>([^<]+)<", art))
        so_pn = to_float(_tim(r"itemprop='numberOfBedrooms'.*?itemprop='value'>([^<]+)<", art))
        kt = _tim(r"<span class='size'>KT:\s*<span>([^<]+)<", art) or ""
        m = re.match(r"\s*(\d+(?:[.,]\d+)?)\s*[xX×]\s*(\d+(?:[.,]\d+)?)", kt)
        ngang, dai = (to_float(m.group(1)), to_float(m.group(2))) if m else (None, None)
        huong = clean_text(_tim(r"<span class='direction'>Hướng:\s*<span>([^<]+)<", art) or "")

        duong_moi = clean_text(_tim(r"itemprop='streetAddress'>([^<]*)<", art) or "")
        phuong_moi = clean_text(_tim(r"itemprop='addressLocality'>([^<]*)<", art) or "")
        dia_chi_cu = clean_text(_tim(r"<p class='old-address'>\s*<span>([^<]*)</span>", art) or "")
        phan = [p.strip() for p in dia_chi_cu.split(",") if p.strip()]
        quan = phuong = duong = ""
        if len(phan) >= 3 and "Hà Nội" in phan[-1]:
            quan, phuong = phan[-2], phan[-3]
            duong = phan[-4] if len(phan) >= 4 else ""
        duong = duong or duong_moi

        la_chung_cu = loai_slug == "can-ho-chung-cu"
        loai_nha = loai_mac_dinh or alo_phan_loai_bt_lk(tieu_de + " " + tom_tat)
        if loai_nha == "nhà riêng" and co_shophouse(tieu_de):
            loai_nha = "shophouse"

        rows.append({
            "nguon": "alonhadat",
            "ma_tin": ma_tin,
            "url": ALO + href,
            "ngay_dang": _tim(r"<time[^>]*datetime='(\d{4}-\d{2}-\d{2})'", art) or "",
            "ngay_thu_thap": hom_nay,
            "tieu_de": tieu_de,
            "mo_ta": tom_tat,  # bản rút gọn; lệnh `chitiet` sẽ thay bằng mô tả đầy đủ
            "loai_nha": loai_nha,
            "loai_nha_goc": loai_goc,
            "vi_tri": xac_dinh_vi_tri(loai_nha, loai_slug == "nha-mat-tien",
                                      do_rong_duong, False, loai_slug == "nha-trong-hem"),
            "do_rong_duong_m": "" if la_chung_cu else fmt_num(do_rong_duong),
            "quan_huyen": bo_tien_to(quan, "quan"),
            "phuong_xa": bo_tien_to(phuong, "phuong"),
            "phuong_xa_moi": bo_tien_to(phuong_moi, "phuong"),
            "duong_pho": bo_tien_to(duong, "duong"),
            "dien_tich_dat_m2": "" if la_chung_cu else fmt_num(dien_tich),
            "dien_tich_su_dung_m2": fmt_num(dien_tich) if la_chung_cu else "",
            "mat_tien_m": "" if la_chung_cu else fmt_num(ngang),
            "chieu_dai_m": "" if la_chung_cu else fmt_num(dai),
            "so_tang": "" if la_chung_cu else fmt_int(so_tang),
            "tang_so": "",
            "so_phong_ngu": fmt_int(so_pn),
            "so_wc": "",
            "huong_nha": huong if huong in ALO_HUONG_HOP_LE else "",
            "phap_ly": "",
            "noi_that": "",
            "ten_du_an": "",
            "gia_goc": gia_goc,
            "gia_vnd": fmt_int(gia_vnd),
            "nguoi_dang": "",
            "vi_do": "",
            "kinh_do": "",
        })
    return rows, tong_trang


def alo_parse_chi_tiet(page_html):
    """Đọc trang chi tiết -> dict các trường bổ sung, hoặc None nếu không phải trang tin."""
    if "class='moreinfor1'" not in page_html:
        return None
    bang = _tim(r"<section class='moreinfor1'>(.*?)</section>", page_html) or ""
    o = re.findall(r"<td[^>]*>(.*?)</td>", bang, re.S)
    tt = {}
    for i in range(0, len(o) - 1, 2):
        nhan = clean_text(o[i])
        gia_tri = "có" if "check.gif" in o[i + 1] else clean_text(o[i + 1])
        tt[nhan] = "" if gia_tri.startswith("-") or gia_tri.startswith("_") else gia_tri
    mo_ta = clean_text(_tim(r"<section class='detail text-content'>.*?<p[^>]*>(.*?)</p>", page_html) or "")
    return {
        "mo_ta": mo_ta,
        "phap_ly": alo_phap_ly(tt.get("Pháp lý", "")),
        "nguoi_dang": "chính chủ" if tt.get("Chính chủ") == "có" else "",
        "mat_tien_m": fmt_num(to_float(tt.get("Chiều ngang"))),
        "chieu_dai_m": fmt_num(to_float(tt.get("Chiều dài"))),
        "do_rong_duong_m": fmt_num(to_float(tt.get("Đường trước nhà"))),
        "so_tang": fmt_int(to_float(tt.get("Số lầu"))),
        "so_phong_ngu": fmt_int(to_float(tt.get("Số phòng ngủ"))),
        "huong_nha": tt.get("Hướng", "") if tt.get("Hướng", "") in ALO_HUONG_HOP_LE else "",
        "da_lay": date.today().isoformat(),
    }


def doc_cache_chi_tiet(path=DETAIL_CACHE_PATH):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def ghi_cache_chi_tiet(cache, path=DETAIL_CACHE_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    os.replace(tmp, path)


def ap_chi_tiet(row, ct):
    """Gộp thông tin trang chi tiết vào một dòng (chỉ điền ô đang trống, trừ mô tả)."""
    if not ct:
        return row
    if ct.get("mo_ta"):
        row["mo_ta"] = ct["mo_ta"]
    la_chung_cu = row.get("loai_nha") == "chung cư"
    cot = ["phap_ly", "nguoi_dang", "so_phong_ngu", "huong_nha"]
    if not la_chung_cu:
        cot += ["mat_tien_m", "chieu_dai_m", "do_rong_duong_m", "so_tang"]
    for c in cot:
        if not row.get(c) and ct.get(c):
            row[c] = ct[c]
    # có thêm độ rộng đường thì xác định lại vị trí cho thống nhất
    if row.get("loai_nha") == "nhà riêng" and row.get("vi_tri") in ("", "ngõ chưa rõ"):
        row["vi_tri"] = xac_dinh_vi_tri(
            "nhà riêng", False, to_float(row.get("do_rong_duong_m")), False,
            row.get("loai_nha_goc") == "Nhà trong hẻm")
    return row


def crawl_alonhadat(args):
    hom_nay = date.today().isoformat()
    cache = doc_cache_chi_tiet()
    bo_ghi = BoGhi()
    loai_list = [s for s in ALO_LOAI if not args.loai or s in args.loai]
    tong_trang = {}   # (loai, quan) -> tổng số trang của tổ hợp đó
    hong_lien_tiep = 0
    try:
        # Duyệt xoay vòng: trang 1 của mọi (loại, quận), rồi trang 2... để dữ liệu
        # trải đều theo khu vực ngay cả khi dừng giữa chừng.
        for trang in range(1, args.pages + 1):
            for loai_slug in loai_list:
                for quan_id in ALO_QUAN:
                    if args.max and bo_ghi.so_moi >= args.max:
                        raise StopIteration
                    if trang > tong_trang.get((loai_slug, quan_id), 1):
                        continue
                    page = fetch(alo_url_trang(loai_slug, quan_id, trang), delay=(8.0, 12.0))
                    rows, n_trang = alo_parse_danh_sach(page, loai_slug, hom_nay)
                    # Trang danh sách hợp lệ luôn có ô chọn loại BĐS của form tìm kiếm.
                    if not rows and "slPropertyType" not in page:
                        hong_lien_tiep += 1
                        if hong_lien_tiep >= 3:
                            raise BiChan("trang trả về nội dung lạ 3 lần liên tiếp "
                                         "(có thể là trang xác minh)")
                        continue
                    hong_lien_tiep = 0
                    tong_trang[(loai_slug, quan_id)] = n_trang
                    them = sum(bo_ghi.them(ap_chi_tiet(r, cache.get(r["ma_tin"]))) for r in rows)
                    log(f"alonhadat {loai_slug:22} {ALO_QUAN[quan_id]:18} trang {trang}/{n_trang}: "
                        f"{len(rows)} tin, thêm {them} (tổng mới {bo_ghi.so_moi})")
    except StopIteration:
        log(f"Đã đạt giới hạn --max {args.max}.")
    except BiChan as e:
        log(f"DỪNG: alonhadat từ chối truy cập ({e}). Dữ liệu đã cào vẫn được lưu. "
            f"Hãy chờ vài giờ rồi chạy lại lệnh này.")
    finally:
        bo_ghi.dong()
    log(f"Xong. Thêm {bo_ghi.so_moi} dòng mới vào {CSV_PATH}")


def crawl_chitiet(args):
    """Tải trang chi tiết cho các tin alonhadat chưa có (pháp lý, mô tả đầy đủ...)."""
    rows = doc_csv()
    cache = doc_cache_chi_tiet()
    can_lay, da_xet = [], set()
    for r in rows:
        if r["nguon"] == "alonhadat" and r["ma_tin"] not in cache and r["ma_tin"] not in da_xet:
            da_xet.add(r["ma_tin"])
            can_lay.append((r["ma_tin"], r["url"]))
    if args.max:
        can_lay = can_lay[:args.max]
    log(f"Cần lấy chi tiết cho {len(can_lay)} tin (ước tính {len(can_lay) * 10 / 60:.0f} phút).")
    da_lay = hong_lien_tiep = 0
    try:
        for ma_tin, url in can_lay:
            page = fetch(url, delay=(8.0, 12.0))
            ct = alo_parse_chi_tiet(page) if page else {"khong_con": True}
            if ct is None:
                hong_lien_tiep += 1
                if hong_lien_tiep >= 3:
                    raise BiChan("3 trang chi tiết liên tiếp không đúng định dạng "
                                 "(có thể là trang xác minh)")
                continue
            hong_lien_tiep = 0
            cache[ma_tin] = ct
            da_lay += 1
            if da_lay % 25 == 0:
                ghi_cache_chi_tiet(cache)
                log(f"  đã lấy {da_lay}/{len(can_lay)}")
    except BiChan as e:
        log(f"DỪNG: alonhadat từ chối truy cập ({e}). Phần đã lấy vẫn được lưu. "
            f"Hãy chờ vài giờ rồi chạy lại lệnh này.")
    except KeyboardInterrupt:
        log("Đã dừng theo yêu cầu, đang lưu phần đã lấy...")
    finally:
        ghi_cache_chi_tiet(cache)
        rows = [ap_chi_tiet(r, cache.get(r["ma_tin"])) if r["nguon"] == "alonhadat" else r
                for r in rows]
        ghi_csv(rows)
    log(f"Xong. Lấy thêm chi tiết {da_lay} tin; đã cập nhật {CSV_PATH}")


# --------------------------------------------------------------------------- #
# Nguồn 3: mogi.vn
# --------------------------------------------------------------------------- #

MOGI = "https://mogi.vn"
MOGI_CACHE_PATH = str(cau_hinh.CACHE_MOGI)

# slug chuyên mục -> (loai_nha mặc định, nhãn gốc của trang)
MOGI_LOAI = {
    "mua-nha-mat-tien-pho": ("nhà riêng", "Nhà mặt tiền phố"),
    "mua-nha-hem-ngo": ("nhà riêng", "Nhà hẻm ngõ"),
    "mua-nha-biet-thu-lien-ke": (None, "Nhà biệt thự, liền kề"),
    "mua-can-ho-chung-cu": ("chung cư", "Căn hộ chung cư"),
}


def doc_gia(text):
    """'18 tỷ 800 triệu' -> 18800000000 ; 'Thỏa thuận' -> None."""
    t = (text or "").lower().replace(",", ".")
    tong, co = 0.0, False
    for pat, he_so in ((r"([\d.]+)\s*tỷ", 1e9), (r"([\d.]+)\s*triệu", 1e6), (r"([\d.]+)\s*nghìn", 1e3)):
        m = re.search(pat, t)
        if m:
            try:
                tong += float(m.group(1)) * he_so
                co = True
            except ValueError:
                pass
    return int(round(tong)) if co and tong > 0 else None


def chuan_phap_ly(text):
    """Đưa nhãn pháp lý của trang nguồn về danh sách giá trị chung."""
    t = (text or "").strip().lower()
    if not t or t in ("n/a", "na", "không xác định") or t.startswith(("-", "_")):
        return ""
    if "chờ" in t:
        return "đang chờ sổ"
    if "sổ hồng" in t or "sổ đỏ" in t:
        return "có sổ"
    if "hợp đồng" in t:
        return "hợp đồng mua bán"
    return "khác"


def mogi_parse_danh_sach(page_html):
    """Trang danh sách -> [(ma_tin, url, tieu_de, gia_goc)]."""
    out = []
    for khoi in page_html.split('<div class="prop-info"')[1:]:
        m = re.search(r'<a class="link-overlay" href="(https://mogi\.vn/[^"]+-id(\d+))"', khoi)
        if not m:
            continue
        tieu_de = clean_text(_tim(r'<h2 class="prop-title">(.*?)</h2>', khoi) or "")
        gia_goc = clean_text(_tim(r'<div class="price">(.*?)</div>', khoi) or "")
        out.append((m.group(2), m.group(1), tieu_de, gia_goc))
    return out


def mogi_parse_chi_tiet(page_html):
    """Trang chi tiết -> dict các trường cố định của tin, hoặc None nếu không đúng định dạng."""
    if 'class="info-attrs' not in page_html:
        return None
    tt = {}
    for nhan, gia_tri in re.findall(
            r'<div class="info-attr clearfix">\s*<span>(.*?)</span>\s*<span>(.*?)</span>',
            page_html, re.S):
        tt[clean_text(nhan)] = clean_text(gia_tri)

    dia_chi = clean_text(_tim(r'<div class="address">(.*?)</div>', page_html) or "")
    phan = [p.strip() for p in dia_chi.split(",") if p.strip()]
    quan = phuong = duong = ""
    if len(phan) >= 2 and "Hà Nội" in phan[-1]:
        quan = phan[-2]
        phuong = phan[-3] if len(phan) >= 3 else ""
        duong = phan[-4] if len(phan) >= 4 else ""

    def dien_tich(nhan):
        # "56 m2 (4,1x13,6)" -> (56.0, 4.1, 13.6)
        s = tt.get(nhan, "")
        dt = to_float(s)
        m = re.search(r"\(\s*(\d+(?:[.,]\d+)?)\s*[xX×]\s*(\d+(?:[.,]\d+)?)\s*\)", s)
        return (dt, to_float(m.group(1)), to_float(m.group(2))) if m else (dt, None, None)

    dt_dat, ngang, dai = dien_tich("Diện tích đất")
    dt_sd, ngang2, dai2 = dien_tich("Diện tích sử dụng")
    ngay = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", tt.get("Ngày đăng", ""))
    toa_do = re.search(r"[?&]q=(-?\d+\.\d+),(-?\d+\.\d+)", page_html)
    return {
        "ngay_dang": f"{ngay.group(3)}-{int(ngay.group(2)):02d}-{int(ngay.group(1)):02d}" if ngay else "",
        "mo_ta": clean_text(_tim(r'<div class="info-content-body">(.*?)</div>', page_html) or ""),
        "quan_huyen": bo_tien_to(quan, "quan"),
        "phuong_xa": bo_tien_to(phuong, "phuong"),
        "duong_pho": bo_tien_to(duong, "duong"),
        "dt_dat": fmt_num(dt_dat),
        "dt_su_dung": fmt_num(dt_sd),
        "mat_tien_m": fmt_num(ngang or ngang2),
        "chieu_dai_m": fmt_num(dai or dai2),
        "so_phong_ngu": fmt_int(to_float(tt.get("Phòng ngủ"))),
        "so_wc": fmt_int(to_float(tt.get("Nhà tắm"))),
        "phap_ly": chuan_phap_ly(tt.get("Pháp lý", "")),
        "vi_do": fmt_num(toa_do.group(1), 6) if toa_do else "",
        "kinh_do": fmt_num(toa_do.group(2), 6) if toa_do else "",
    }


def mogi_to_row(ma_tin, url, tieu_de, gia_goc, ct, loai_slug, hom_nay):
    loai_mac_dinh, loai_goc = MOGI_LOAI[loai_slug]
    loai_nha = loai_mac_dinh or alo_phan_loai_bt_lk(tieu_de + " " + ct.get("mo_ta", ""))
    if loai_nha == "nhà riêng" and co_shophouse(tieu_de):
        loai_nha = "shophouse"
    la_chung_cu = loai_nha == "chung cư"
    dt_dat, dt_sd = ct.get("dt_dat", ""), ct.get("dt_su_dung", "")
    if la_chung_cu:  # căn hộ chỉ có diện tích sử dụng
        dt_dat, dt_sd = "", dt_sd or dt_dat
    return {
        "nguon": "mogi",
        "ma_tin": ma_tin,
        "url": url,
        "ngay_dang": ct.get("ngay_dang", ""),
        "ngay_thu_thap": hom_nay,
        "tieu_de": tieu_de,
        "mo_ta": ct.get("mo_ta", ""),
        "loai_nha": loai_nha,
        "loai_nha_goc": loai_goc,
        "vi_tri": xac_dinh_vi_tri(loai_nha, loai_slug == "mua-nha-mat-tien-pho",
                                  None, False, loai_slug == "mua-nha-hem-ngo"),
        "do_rong_duong_m": "",
        "quan_huyen": ct.get("quan_huyen", ""),
        "phuong_xa": ct.get("phuong_xa", ""),
        "phuong_xa_moi": "",
        "duong_pho": ct.get("duong_pho", ""),
        "dien_tich_dat_m2": dt_dat,
        "dien_tich_su_dung_m2": dt_sd,
        "mat_tien_m": "" if la_chung_cu else ct.get("mat_tien_m", ""),
        "chieu_dai_m": "" if la_chung_cu else ct.get("chieu_dai_m", ""),
        "so_tang": "",
        "tang_so": "",
        "so_phong_ngu": ct.get("so_phong_ngu", ""),
        "so_wc": ct.get("so_wc", ""),
        "huong_nha": "",
        "phap_ly": ct.get("phap_ly", ""),
        "noi_that": "",
        "ten_du_an": "",
        "gia_goc": gia_goc,
        "gia_vnd": fmt_int(doc_gia(gia_goc)),
        "nguoi_dang": "",
        "vi_do": ct.get("vi_do", ""),
        "kinh_do": ct.get("kinh_do", ""),
    }


def crawl_mogi(args):
    """Duyệt trang danh sách theo loại nhà; mỗi tin mới thì tải thêm trang chi tiết.

    Thông tin cố định của tin (địa chỉ, diện tích, pháp lý...) được lưu đệm, nên các
    lần cào sau chỉ cần trang danh sách để lấy giá hiện tại của những tin đã biết.
    """
    hom_nay = date.today().isoformat()
    cache = doc_cache_chi_tiet(MOGI_CACHE_PATH)
    bo_ghi = BoGhi()
    loai_list = [s for s in MOGI_LOAI if not args.loai or s in args.loai]
    het_trang, hong_lien_tiep, moi_lay = set(), 0, 0
    try:
        for trang in range(1, args.pages + 1):
            for loai_slug in loai_list:
                if loai_slug in het_trang:
                    continue
                url = f"{MOGI}/ha-noi/{loai_slug}" + (f"?cp={trang}" if trang > 1 else "")
                page = fetch(url, delay=(3.0, 5.0))
                tin = mogi_parse_danh_sach(page)
                if not tin:
                    if "prop-" not in page and "property-" not in page:
                        hong_lien_tiep += 1
                        if hong_lien_tiep >= 3:
                            raise BiChan("trang danh sách trả về nội dung lạ 3 lần liên tiếp")
                    het_trang.add(loai_slug)
                    continue
                them = 0
                for ma_tin, turl, tieu_de, gia_goc in tin:
                    if args.max and bo_ghi.so_moi >= args.max:
                        raise StopIteration
                    if ("mogi", ma_tin, hom_nay) in bo_ghi.da_co:
                        continue
                    if ma_tin not in cache:
                        ct = mogi_parse_chi_tiet(fetch(turl, delay=(3.0, 5.0)))
                        if ct is None:
                            hong_lien_tiep += 1
                            if hong_lien_tiep >= 3:
                                raise BiChan("3 trang chi tiết liên tiếp không đúng định dạng "
                                             "(có thể là trang xác minh)")
                            continue
                        hong_lien_tiep = 0
                        cache[ma_tin] = ct
                        moi_lay += 1
                        if moi_lay % 20 == 0:
                            ghi_cache_chi_tiet(cache, MOGI_CACHE_PATH)
                    them += bo_ghi.them(mogi_to_row(ma_tin, turl, tieu_de, gia_goc,
                                                    cache[ma_tin], loai_slug, hom_nay))
                log(f"mogi {loai_slug:26} trang {trang}: {len(tin)} tin, thêm {them} "
                    f"(tổng mới {bo_ghi.so_moi})")
    except StopIteration:
        log(f"Đã đạt giới hạn --max {args.max}.")
    except BiChan as e:
        log(f"DỪNG: mogi từ chối truy cập ({e}). Dữ liệu đã cào vẫn được lưu. "
            f"Hãy chờ vài giờ rồi chạy lại lệnh này.")
    except KeyboardInterrupt:
        log("Đã dừng theo yêu cầu, đang lưu phần đã lấy...")
    finally:
        ghi_cache_chi_tiet(cache, MOGI_CACHE_PATH)
        bo_ghi.dong()
    log(f"Xong. Thêm {bo_ghi.so_moi} dòng mới vào {CSV_PATH}")


# --------------------------------------------------------------------------- #
# Thống kê
# --------------------------------------------------------------------------- #

def thong_ke(_args=None):
    rows = doc_csv()
    if not rows:
        print("Chưa có dữ liệu.")
        return
    n = len(rows)
    tin = {(r["nguon"], r["ma_tin"]) for r in rows}
    print(f"Tổng số dòng: {n} | số tin khác nhau: {len(tin)} | "
          f"số ngày thu thập: {len({r['ngay_thu_thap'] for r in rows})}")
    for cot in ("nguon", "loai_nha", "vi_tri", "phap_ly", "noi_that"):
        dem = Counter(r[cot] or "(trống)" for r in rows)
        print(f"\n{cot}: " + ", ".join(f"{k}={v}" for k, v in dem.most_common()))
    dem = Counter(r["quan_huyen"] or "(trống)" for r in rows)
    print(f"\nquan_huyen ({len(dem)} giá trị): " + ", ".join(f"{k}={v}" for k, v in dem.most_common()))
    print("\nTỷ lệ ô có dữ liệu theo cột:")
    for c in COLUMNS:
        co = sum(1 for r in rows if r.get(c))
        print(f"  {c:22} {100 * co / n:5.1f}%")


# --------------------------------------------------------------------------- #

def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    p = argparse.ArgumentParser(description="Thu thập tin rao bán nhà ở Hà Nội.")
    sub = p.add_subparsers(dest="lenh", required=True)

    a = sub.add_parser("nhatot", help="cào Nhà Tốt (nhà + chung cư)")
    a.add_argument("--loai", nargs="*", choices=list(NHATOT_DANH_MUC.values()),
                   help="chỉ cào các loại này (mặc định: tất cả)")
    a.add_argument("--max", type=int, default=0, help="dừng sau khi thêm N dòng mới")
    a.set_defaults(func=crawl_nhatot)

    a = sub.add_parser("alonhadat", help="cào trang danh sách alonhadat theo loại nhà và quận")
    a.add_argument("--pages", type=int, default=2,
                   help="số trang (20 tin/trang) cho mỗi tổ hợp loại nhà - quận (mặc định 2)")
    a.add_argument("--loai", nargs="*", choices=list(ALO_LOAI), help="chỉ cào các loại này")
    a.add_argument("--max", type=int, default=0, help="dừng sau khi thêm N dòng mới")
    a.set_defaults(func=crawl_alonhadat)

    a = sub.add_parser("mogi", help="cào mogi.vn (trang danh sách + trang chi tiết từng tin)")
    a.add_argument("--pages", type=int, default=25,
                   help="số trang danh sách (15 tin/trang) cho mỗi loại nhà (mặc định 25)")
    a.add_argument("--loai", nargs="*", choices=list(MOGI_LOAI), help="chỉ cào các loại này")
    a.add_argument("--max", type=int, default=0, help="dừng sau khi thêm N dòng mới")
    a.set_defaults(func=crawl_mogi)

    a = sub.add_parser("chitiet", help="bổ sung pháp lý, mô tả đầy đủ cho tin alonhadat")
    a.add_argument("--max", type=int, default=0, help="chỉ lấy tối đa N tin trong lần chạy này")
    a.set_defaults(func=crawl_chitiet)

    a = sub.add_parser("thongke", help="thống kê dữ liệu đã thu thập")
    a.set_defaults(func=thong_ke)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
