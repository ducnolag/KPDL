"""Khảo sát dữ liệu: mô tả dữ liệu thô và xét quan hệ giữa từng thuộc tính với giá.

Chạy (từ thư mục gốc của dự án):
    python src/khao_sat.py            # tất cả
    python src/khao_sat.py nhanh      # bỏ phần thử bỏ từng nhóm thuộc tính (chạy lâu nhất)

Đọc  data/raw/listings.csv, data/interim/tin_sach.csv, data/processed/train.csv
Ghi  reports/bang/*.csv, reports/figures/*.png

Mọi phép khảo sát có dùng tới giá chỉ chạy trên tập huấn luyện. Tập kiểm tra không
được đụng tới cho đến bước đánh giá.
"""
import sys

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.model_selection import KFold
from xgboost import XGBRegressor

import cau_hinh
import dac_trung
import ve

TEN_NGUON = {"nhatot": "Nhà Tốt", "mogi": "Mogi", "alonhadat": "Alonhadat"}
THU_TU_NGUON = ["nhatot", "mogi", "alonhadat"]

# Tham số cố định cho các phép thử chọn thuộc tính (chưa tinh chỉnh)
THAM_SO_THU = dict(n_estimators=500, learning_rate=0.05, max_depth=6, subsample=0.8,
                   colsample_bytree=0.8, random_state=cau_hinh.HAT_GIONG, n_jobs=4)
SO_LAN_LAP = 3   # lặp kiểm định chéo với ba cách chia khác nhau rồi lấy trung bình


def ghi(bang, ten, **kw):
    cau_hinh.BANG.mkdir(parents=True, exist_ok=True)
    bang.to_csv(cau_hinh.BANG / ten, encoding="utf-8-sig", **kw)
    print("Đã ghi", ten)


# ======================================================================= dữ liệu thô

def mo_ta_du_lieu_tho(tho):
    # Số tin theo nguồn và loại nhà
    ghi(pd.crosstab(tho["loai_nha"], tho["nguon"], margins=True, margins_name="Tổng")
        [THU_TU_NGUON + ["Tổng"]], "tho_nguon_loai_nha.csv")

    # Tỷ lệ ô có giá trị của từng cột, theo nguồn
    co = tho.notna()
    ty_le = co.groupby(tho["nguon"]).mean().T[THU_TU_NGUON]
    ty_le["chung"] = co.mean()
    ghi((ty_le * 100).round(1), "tho_ty_le_co_gia_tri.csv")

    # Thống kê các cột số: nhìn giá trị nhỏ nhất, lớn nhất để thấy lỗi nhập
    cot_so = ["gia_vnd", "dien_tich_dat_m2", "dien_tich_su_dung_m2", "mat_tien_m", "chieu_dai_m",
              "so_tang", "so_phong_ngu", "so_wc"]
    ghi(tho[cot_so].describe(percentiles=[0.5]).T[["count", "min", "50%", "max"]], "tho_thong_ke_so.csv")

    # Hình: số tin theo quận, huyện
    dem = tho["quan_huyen"].value_counts()
    lon, nho = dem[dem >= 100], dem[dem < 100]
    dem_ve = pd.concat([lon, pd.Series({f"{len(nho)} quận, huyện còn lại": nho.sum()})])[::-1]
    fig, ax = ve.hinh(4.2)
    ax.barh(dem_ve.index, dem_ve.values, color=ve.XANH, height=0.68)
    for y, v in enumerate(dem_ve.values):
        ax.text(v + 6, y, str(v), va="center", fontsize=10, color=ve.MUC_CHINH)
    ax.set_xlabel("Số tin rao")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, dem_ve.max() * 1.08)
    ve.luu(fig, "so_tin_theo_quan.png")

    # Hình: phân bố giá rao trong dữ liệu thô, thang logarit
    gia_ty = tho["gia_vnd"].dropna() / 1e9
    fig, ax = ve.hinh(3.0)
    ax.hist(np.log10(gia_ty), bins=70, color=ve.XANH, edgecolor="white", linewidth=0.4)
    moc = [0.001, 0.01, 0.1, 1, 10, 100, 1000]
    ax.set_xticks(np.log10(moc), ["1 triệu", "10 triệu", "100 triệu", "1 tỷ", "10 tỷ", "100 tỷ", "1.000 tỷ"])
    ax.set_xlabel("Giá rao (thang logarit)")
    ax.set_ylabel("Số tin rao")
    ax.grid(axis="x", visible=False)
    ve.luu(fig, "phan_bo_gia_tho.png")


# ============================================================== trích từ tiêu đề, mô tả

def kiem_tra_trich_van_ban(sach):
    """So số tầng, mặt tiền trích từ văn bản với giá trị trang nguồn cung cấp."""
    nha = sach[sach["loai_nha"].ne("chung cư")]
    van_ban = (nha["tieu_de"].fillna("") + " . " + nha["mo_ta"].fillna("")).str.lower()
    dong = []
    for cot, ham, sai_so in (("so_tang", dac_trung.so_tang_trong_van_ban, 0),
                             ("mat_tien_m", dac_trung.mat_tien_trong_van_ban, 0.5)):
        trich = van_ban.map(ham)
        ca_hai = nha[cot].notna() & trich.notna()
        khop = (nha.loc[ca_hai, cot] - trich[ca_hai]).abs() <= sai_so
        dong.append({"cot": cot, "so_tin_doi_chieu": int(ca_hai.sum()),
                     "ty_le_khop": round(khop.mean() * 100, 1),
                     "so_o_trong": int(nha[cot].isna().sum()),
                     "so_o_dien_duoc": int((nha[cot].isna() & trich.notna()).sum())})
    ghi(pd.DataFrame(dong), "trich_van_ban.csv", index=False)

    sau = dac_trung.bo_sung_tu_van_ban(nha.copy())
    theo_nguon = pd.DataFrame({
        "so_tang_truoc": nha["so_tang"].notna().groupby(nha["nguon"]).mean(),
        "so_tang_sau": sau["so_tang"].notna().groupby(sau["nguon"]).mean(),
        "mat_tien_truoc": nha["mat_tien_m"].notna().groupby(nha["nguon"]).mean(),
        "mat_tien_sau": sau["mat_tien_m"].notna().groupby(sau["nguon"]).mean(),
    }).loc[THU_TU_NGUON]
    ghi((theo_nguon * 100).round(1), "trich_van_ban_theo_nguon.csv")


# ============================================================ quan hệ thuộc tính – giá

def khao_sat_quan_he(train):
    train = train.copy()
    train["don_gia"] = train["gia_ty"] * 1000 / train["dien_tich_m2"]   # triệu đồng/m²
    la_chung_cu = train["loai_nha"].eq("chung cư")

    cac_phan = (("nha_dat", train[~la_chung_cu]), ("chung_cu", train[la_chung_cu]))

    # Thuộc tính số: hệ số tương quan hạng Spearman với giá và với đơn giá
    cot_so = ["dien_tich_m2", "dien_tich_su_dung_m2", "mat_tien_m", "chieu_dai_m", "so_tang",
              "so_phong_ngu", "so_wc", "kc_trung_tam_km"]
    dong = []
    for cot in cot_so:
        for ten, phan in cac_phan:
            co = phan[[cot, "gia_ty", "don_gia"]].dropna()
            if len(co) < 30:
                continue
            dong.append({"thuoc_tinh": cot, "nhom": ten,
                         "ty_le_co_gia_tri": round(phan[cot].notna().mean() * 100, 1),
                         "spearman_gia": round(stats.spearmanr(co[cot], co["gia_ty"])[0], 2),
                         "spearman_don_gia": round(stats.spearmanr(co[cot], co["don_gia"])[0], 2)})
    ghi(pd.DataFrame(dong), "tuong_quan_so.csv", index=False)

    # Thuộc tính phân loại: đơn giá trung vị của từng giá trị và kiểm định Kruskal–Wallis.
    # Xét riêng nhà đất và chung cư vì hai nhóm có mặt bằng đơn giá khác hẳn nhau.
    chi_tiet, tom_tat = [], []
    for cot in ("loai_nha", "vi_tri", "quan_huyen", "phap_ly", "noi_that", "huong_nha"):
        for ten, phan in cac_phan:
            nhom = phan.groupby(cot)["don_gia"]
            bang = nhom.agg(so_tin="size", don_gia_trung_vi="median").query("so_tin >= 10")
            if len(bang) < 2:
                continue
            for gia_tri, r in bang.iterrows():
                chi_tiet.append({"thuoc_tinh": cot, "nhom": ten, "gia_tri": gia_tri, "so_tin": int(r["so_tin"]),
                                 "don_gia_trung_vi": round(r["don_gia_trung_vi"], 1)})
            h, p = stats.kruskal(*[g.values for _, g in nhom if len(g) >= 10])
            tom_tat.append({"thuoc_tinh": cot, "nhom": ten,
                            "ty_le_co_gia_tri": round(phan[cot].notna().mean() * 100, 1),
                            "so_gia_tri": len(bang), "thap_nhat": round(bang["don_gia_trung_vi"].min(), 1),
                            "cao_nhat": round(bang["don_gia_trung_vi"].max(), 1), "kruskal_H": round(h, 1), "p": p})
    ghi(pd.DataFrame(chi_tiet), "don_gia_theo_gia_tri.csv", index=False)
    ghi(pd.DataFrame(tom_tat), "kiem_dinh_phan_loai.csv", index=False)

    # Thuộc tính từ khóa: đơn giá trung vị khi có và khi không có từ khóa (kiểm định Mann–Whitney)
    dong = []
    for cot in dac_trung.TU_KHOA_NHA_DAT + dac_trung.UNG_VIEN["loai_can_ho"]:
        phan = train[la_chung_cu] if cot in dac_trung.UNG_VIEN["loai_can_ho"] else train[~la_chung_cu]
        co, khong = phan.loc[phan[cot].eq(1), "don_gia"], phan.loc[phan[cot].eq(0), "don_gia"]
        dong.append({"thuoc_tinh": cot, "so_tin_co": len(co), "don_gia_co": round(co.median(), 1),
                     "don_gia_khong": round(khong.median(), 1),
                     "p": stats.mannwhitneyu(co, khong).pvalue})
    ghi(pd.DataFrame(dong), "tu_khoa.csv", index=False)

    ve_gia_dien_tich(train, la_chung_cu)
    ve_don_gia_theo_quan(train, la_chung_cu)


def ve_gia_dien_tich(train, la_chung_cu):
    fig, cac_o = ve.hinh(3.1, 2, sharey=True)
    for ax, ten, phan, mau in ((cac_o[0], "Nhà đất", train[~la_chung_cu], ve.XANH),
                               (cac_o[1], "Chung cư", train[la_chung_cu], ve.CAM)):
        ax.scatter(phan["dien_tich_m2"], phan["gia_ty"], s=7, color=mau, alpha=0.35, linewidths=0)
        ax.set_xscale("log"), ax.set_yscale("log")
        ax.set_xticks([20, 50, 100, 200, 500], ["20", "50", "100", "200", "500"])
        ax.set_yticks([1, 3, 10, 30, 100], ["1", "3", "10", "30", "100"])
        ax.minorticks_off()
        rho = stats.spearmanr(phan["dien_tich_m2"], phan["gia_ty"])[0]
        ax.set_title(f"{ten} (hệ số Spearman {ve.so_viet(rho, 2)})", color=ve.MUC_CHINH)
        ax.set_xlabel("Diện tích (m², thang logarit)")
    cac_o[0].set_ylabel("Giá rao (tỷ đồng, thang logarit)")
    fig.subplots_adjust(wspace=0.08)
    ve.luu(fig, "gia_theo_dien_tich.png")


def ve_don_gia_theo_quan(train, la_chung_cu):
    nha = train[train["loai_nha"].eq("nhà riêng")].groupby("quan_huyen")["don_gia"].agg(["median", "size"])
    cc = train[la_chung_cu].groupby("quan_huyen")["don_gia"].agg(["median", "size"])
    quan = nha[nha["size"] >= 30].sort_values("median").index
    fig, cac_o = ve.hinh(4.4, 2, sharey=True)
    for ax, ten, bang, mau in ((cac_o[0], "Nhà riêng", nha, ve.XANH), (cac_o[1], "Chung cư", cc, ve.CAM)):
        gia_tri = bang["median"].where(bang["size"] >= 10).reindex(quan)
        ax.barh(quan, gia_tri, color=mau, height=0.68)
        for y, v in enumerate(gia_tri):
            if pd.notna(v):
                ax.text(v + gia_tri.max() * 0.02, y, f"{v:.0f}", va="center", fontsize=9, color=ve.MUC_CHINH)
        ax.set_title(ten, color=ve.MUC_CHINH)
        ax.set_xlabel("Đơn giá trung vị (triệu đồng/m²)")
        ax.set_xlim(0, gia_tri.max() * 1.15)
        ax.grid(axis="y", visible=False)
    fig.subplots_adjust(wspace=0.06)
    ve.luu(fig, "don_gia_theo_quan.png")


# ========================================================== thử bỏ từng nhóm thuộc tính

def sai_so_kiem_dinh_cheo(train, cac_cot, cot_them=None):
    """MAE (tỷ đồng), MAPE (%) và sai số phần trăm trung vị, 5 phần x 3 lần lặp."""
    X = dac_trung.ma_hoa(train, cac_cot)
    if cot_them is not None:
        X = pd.concat([X, cot_them], axis=1)
    y, gia = np.log(train["gia_ty"]).values, train["gia_ty"].values
    ket_qua = []
    for lan_lap in range(SO_LAN_LAP):
        du_doan = np.empty(len(X))
        chia = KFold(n_splits=5, shuffle=True, random_state=cau_hinh.HAT_GIONG + lan_lap)
        for hoc, thu in chia.split(X):
            mo_hinh = XGBRegressor(**THAM_SO_THU).fit(X.iloc[hoc], y[hoc])
            du_doan[thu] = np.exp(mo_hinh.predict(X.iloc[thu]))
        lech = np.abs(du_doan - gia)
        ket_qua.append((lech.mean(), (lech / gia).mean() * 100, np.median(lech / gia) * 100))
    return np.mean(ket_qua, axis=0)


def thu_bo_tung_nhom(train):
    """Bỏ lần lượt từng nhóm thuộc tính ứng viên rồi đo lại sai số kiểm định chéo."""
    tat_ca = [cot for nhom in dac_trung.UNG_VIEN.values() for cot in nhom]
    dong = [("Dùng tất cả thuộc tính ứng viên", *sai_so_kiem_dinh_cheo(train, tat_ca))]
    for nhom, cac_cot in dac_trung.UNG_VIEN.items():
        con_lai = [cot for cot in tat_ca if cot not in cac_cot]
        dong.append((f"Bỏ {nhom}", *sai_so_kiem_dinh_cheo(train, con_lai)))
        print(dong[-1])
    dong.append(("Dùng các thuộc tính được chọn", *sai_so_kiem_dinh_cheo(train, dac_trung.THUOC_TINH)))
    nguon = pd.get_dummies(train["nguon"], prefix="nguon").astype(int)
    dong.append(("Các thuộc tính được chọn, thêm nguồn tin",
                 *sai_so_kiem_dinh_cheo(train, dac_trung.THUOC_TINH, nguon)))
    bang = pd.DataFrame(dong, columns=["phuong_an", "mae_ty", "mape", "sai_so_trung_vi"]).round(2)
    ghi(bang, "bo_tung_nhom.csv", index=False)
    print(bang.to_string(index=False))


def main():
    tho = pd.read_csv(cau_hinh.CSV_THO, dtype={"ma_tin": str})
    sach = pd.read_csv(cau_hinh.CSV_SACH, dtype={"ma_tin": str})
    train = pd.read_csv(cau_hinh.CSV_TRAIN, dtype={"ma_tin": str})

    mo_ta_du_lieu_tho(tho)
    kiem_tra_trich_van_ban(sach)
    khao_sat_quan_he(train)
    if "nhanh" not in sys.argv[1:]:
        thu_bo_tung_nhom(train)


if __name__ == "__main__":
    main()
