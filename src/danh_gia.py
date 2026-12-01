"""Bước 5: đánh giá ba mô hình trên tập kiểm tra và vẽ hình kết quả.

Chạy (từ thư mục gốc của dự án):  python src/danh_gia.py

Đọc  data/processed/test.csv, models/
Ghi  reports/bang/kiem_tra.csv            chỉ số của từng mô hình
     reports/bang/sai_so_theo_nhom.csv    sai số của XGBoost theo loại nhà, mức giá, khu vực, nguồn
     reports/bang/anh_huong.csv           mức độ ảnh hưởng của từng thuộc tính
     reports/bang/khoang_gia.csv          độ phủ của khoảng giá tham khảo
     reports/bang/du_doan_kiem_tra.csv    giá rao và giá ước lượng của từng tin
     reports/figures/*.png
"""
import json

import joblib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

import cau_hinh
import chi_so
import dac_trung
import huan_luyen
import ve

SO_LAN_XAO = 10   # số lần xáo trộn mỗi thuộc tính khi đo mức độ ảnh hưởng
MOC_GIA = [0, 3, 5, 10, 20, 50, 100]
NOI_THANH_CU = ["Ba Đình", "Hoàn Kiếm", "Đống Đa", "Hai Bà Trưng"]
QUAN_KHAC = ["Tây Hồ", "Cầu Giấy", "Thanh Xuân", "Hoàng Mai", "Long Biên", "Nam Từ Liêm",
             "Bắc Từ Liêm", "Hà Đông"]
TEN_NGUON = {"nhatot": "Nhà Tốt", "mogi": "Mogi", "alonhadat": "Alonhadat"}


def tai_mo_hinh():
    thong_tin = json.loads(cau_hinh.FILE_THAM_SO.read_text(encoding="utf-8"))
    xgb = XGBRegressor()
    xgb.load_model(cau_hinh.FILE_XGB)
    return xgb, thong_tin


def du_doan_xgb(xgb, bang):
    return np.exp(xgb.predict(dac_trung.ma_hoa(bang)))


def so_sanh_mo_hinh(test, xgb, trung_vi):
    """Chỉ số của bốn mô hình trên tập kiểm tra."""
    gia = test[dac_trung.MUC_TIEU]
    tuyen_tinh = joblib.load(cau_hinh.MODELS / "hoi_quy_tuyen_tinh.joblib")
    cay = joblib.load(cau_hinh.MODELS / "cay_quyet_dinh.joblib")
    mac_dinh = joblib.load(cau_hinh.MODELS / "xgboost_mac_dinh.joblib")
    du_doan = {
        "Hồi quy tuyến tính": np.exp(tuyen_tinh.predict(huan_luyen.ma_tran_tuyen_tinh(test, trung_vi))),
        "Cây quyết định": np.exp(cay.predict(huan_luyen.ma_tran_dien_day(test, trung_vi))),
        "XGBoost mặc định": np.exp(mac_dinh.predict(dac_trung.ma_hoa(test))),
        "XGBoost tinh chỉnh": du_doan_xgb(xgb, test),
    }
    return pd.DataFrame({ten: chi_so.tinh(gia, p) for ten, p in du_doan.items()}).T, du_doan


def sai_so_theo_nhom(test, du_doan):
    """Sai số của XGBoost khi chia tập kiểm tra theo bốn cách."""
    bang = test.assign(du_doan=du_doan)
    khu_vuc = np.select([bang["quan_huyen"].isin(NOI_THANH_CU), bang["quan_huyen"].isin(QUAN_KHAC)],
                        ["Bốn quận nội thành cũ", "Tám quận còn lại"], "Huyện, thị xã")
    muc_gia = pd.cut(bang[dac_trung.MUC_TIEU], MOC_GIA,
                     labels=[f"{a}–{b} tỷ" for a, b in zip(MOC_GIA, MOC_GIA[1:])])
    cach_chia = {"Loại nhà": bang["loai_nha"], "Mức giá": muc_gia, "Khu vực": khu_vuc,
                 "Nguồn": bang["nguon"].map(TEN_NGUON)}
    dong = []
    for ten_cach, nhan in cach_chia.items():
        cac_nhom = []
        for nhom, phan in bang.groupby(nhan, observed=True):
            cs = chi_so.tinh(phan[dac_trung.MUC_TIEU], phan["du_doan"])
            del cs["R2"]   # trong một nhóm hẹp, R² không còn ý nghĩa so sánh
            cac_nhom.append({"cach_chia": ten_cach, "nhom": nhom, "so_tin": len(phan),
                             "gia_trung_vi": phan[dac_trung.MUC_TIEU].median(), **cs})
        if ten_cach != "Mức giá":   # mức giá giữ thứ tự từ thấp đến cao
            cac_nhom.sort(key=lambda d: -d["so_tin"])
        dong += cac_nhom
    return pd.DataFrame(dong)


def muc_do_anh_huong(test, xgb):
    """Đo ảnh hưởng của từng thuộc tính theo hai cách.

    gain: phần đóng góp vào tổng Gain của mọi lần tách trong mô hình (công thức 1.9).
    xao_tron: xáo trộn giá trị của thuộc tính trên tập kiểm tra rồi xem MAPE tăng bao nhiêu
    điểm phần trăm. Thuộc tính càng quan trọng thì xáo trộn nó sai số càng tăng.
    """
    gain_cot = xgb.get_booster().get_score(importance_type="total_gain")
    gia = test[dac_trung.MUC_TIEU]
    mape_goc = chi_so.tinh(gia, du_doan_xgb(xgb, test))["MAPE"]
    rng = np.random.default_rng(cau_hinh.HAT_GIONG)
    dong = []
    for nhom in dac_trung.NHOM_DUOC_CHON:
        cac_cot = dac_trung.UNG_VIEN[nhom]
        gain = sum(v for cot, v in gain_cot.items() if dac_trung.nhom_cua_cot(cot) in cac_cot)
        tang = []
        for _ in range(SO_LAN_XAO):
            xao = test.copy()
            xao[cac_cot] = xao[cac_cot].values[rng.permutation(len(xao))]
            tang.append(chi_so.tinh(gia, du_doan_xgb(xgb, xao))["MAPE"] - mape_goc)
        dong.append({"nhom": nhom, "ten": dac_trung.TEN_HIEN_THI[nhom], "gain": gain,
                     "mape_tang": np.mean(tang)})
    bang = pd.DataFrame(dong)
    bang["gain"] = bang["gain"] / bang["gain"].sum() * 100
    return bang.sort_values("mape_tang", ascending=False)


def do_phu_khoang_gia(test, du_doan, khoang_gia):
    """Tỷ lệ tin trong tập kiểm tra có giá rao nằm trong khoảng giá tham khảo."""
    la_chung_cu = test["loai_nha"].eq("chung cư")
    gia = test[dac_trung.MUC_TIEU]
    dong = []
    for ten, loc in (("chung cư", la_chung_cu), ("nhà đất", ~la_chung_cu)):
        duoi, tren = khoang_gia[ten]
        trong = gia[loc].between(du_doan[loc] * duoi, du_doan[loc] * tren)
        dong.append({"nhom": ten, "he_so_duoi": duoi, "he_so_tren": tren, "so_tin": int(loc.sum()),
                     "do_phu": trong.mean() * 100})
    return pd.DataFrame(dong)


# ------------------------------------------------------------------------------ hình

def ve_thuc_te_du_doan(test, du_doan):
    la_chung_cu = test["loai_nha"].eq("chung cư")
    gia = test[dac_trung.MUC_TIEU]
    fig, ax = ve.hinh(4.3)
    for ten, loc, mau in (("Nhà đất", ~la_chung_cu, ve.XANH), ("Chung cư", la_chung_cu, ve.CAM)):
        ax.scatter(gia[loc], du_doan[loc], s=10, color=mau, alpha=0.5, linewidths=0, label=ten)
    ax.plot([0.5, 110], [0.5, 110], color=ve.MUC_PHU, linewidth=1, label="Giá ước lượng = giá rao")
    ax.set_xscale("log"), ax.set_yscale("log")
    moc = [1, 2, 5, 10, 20, 50, 100]
    ax.set_xticks(moc, [str(m) for m in moc]), ax.set_yticks(moc, [str(m) for m in moc])
    ax.minorticks_off()
    ax.set_xlim(0.5, 110), ax.set_ylim(0.5, 110)
    ax.set_aspect("equal")
    ax.set_xlabel("Giá rao (tỷ đồng, thang logarit)")
    ax.set_ylabel("Giá ước lượng (tỷ đồng, thang logarit)")
    ax.legend(loc="lower right", markerscale=2)
    ve.luu(fig, "thuc_te_va_du_doan.png")


def ve_anh_huong(anh_huong):
    bang = anh_huong.sort_values("mape_tang")
    fig, ax = ve.hinh(4.6)
    ax.barh(bang["ten"], bang["mape_tang"], color=ve.XANH, height=0.68)
    for y, v in enumerate(bang["mape_tang"]):
        ax.text(max(v, 0) + bang["mape_tang"].max() * 0.012, y, ve.so_viet(v, 1), va="center",
                fontsize=9, color=ve.MUC_CHINH)
    ax.set_xlabel("MAPE tăng thêm khi xáo trộn thuộc tính (điểm phần trăm)")
    ax.set_xlim(0, bang["mape_tang"].max() * 1.1)
    ax.grid(axis="y", visible=False)
    ve.luu(fig, "muc_do_anh_huong.png")


def ve_ty_so(test, du_doan, khoang_gia):
    la_chung_cu = test["loai_nha"].eq("chung cư")
    ty_so = test[dac_trung.MUC_TIEU] / du_doan
    fig, cac_o = ve.hinh(2.9, 2, sharey=False)
    for ax, ten, khoa, loc, mau in ((cac_o[0], "Nhà đất", "nhà đất", ~la_chung_cu, ve.XANH),
                                    (cac_o[1], "Chung cư", "chung cư", la_chung_cu, ve.CAM)):
        ax.hist(ty_so[loc].clip(upper=2.5), bins=np.arange(0.2, 2.55, 0.1), color=mau,
                edgecolor="white", linewidth=0.5)
        for he_so in khoang_gia[khoa]:
            ax.axvline(he_so, color=ve.MUC_CHINH, linewidth=1, linestyle="--")
            ax.text(he_so, ax.get_ylim()[1] * 1.02, ve.so_viet(he_so, 2), ha="center", fontsize=9,
                    color=ve.MUC_CHINH)
        ax.set_title(ten, color=ve.MUC_CHINH, pad=16)
        ax.set_xlabel("Giá rao / giá ước lượng")
        ax.grid(axis="x", visible=False)
    cac_o[0].set_ylabel("Số tin rao")
    ve.luu(fig, "ty_so_gia_rao_uoc_luong.png")


def main():
    test = pd.read_csv(cau_hinh.CSV_TEST, dtype={"ma_tin": str})
    xgb, thong_tin = tai_mo_hinh()
    trung_vi = pd.Series(thong_tin["trung_vi"])

    bang, du_doan = so_sanh_mo_hinh(test, xgb, trung_vi)
    p_xgb = du_doan["XGBoost tinh chỉnh"]
    theo_nhom = sai_so_theo_nhom(test, p_xgb)
    anh_huong = muc_do_anh_huong(test, xgb)
    do_phu = do_phu_khoang_gia(test, p_xgb, thong_tin["khoang_gia"])

    cau_hinh.BANG.mkdir(parents=True, exist_ok=True)
    kw = dict(encoding="utf-8-sig")
    bang.round(3).to_csv(cau_hinh.BANG / "kiem_tra.csv", index_label="mo_hinh", **kw)
    theo_nhom.round(2).to_csv(cau_hinh.BANG / "sai_so_theo_nhom.csv", index=False, **kw)
    anh_huong.round(2).to_csv(cau_hinh.BANG / "anh_huong.csv", index=False, **kw)
    do_phu.round(3).to_csv(cau_hinh.BANG / "khoang_gia.csv", index=False, **kw)
    test[["nguon", "ma_tin", "loai_nha", "quan_huyen", "dien_tich_m2", dac_trung.MUC_TIEU]].assign(
        du_doan=p_xgb.round(3)).to_csv(cau_hinh.BANG / "du_doan_kiem_tra.csv", index=False, **kw)

    ve_thuc_te_du_doan(test, p_xgb)
    ve_anh_huong(anh_huong)
    ve_ty_so(test, p_xgb, thong_tin["khoang_gia"])

    for ten, b in (("Chỉ số trên tập kiểm tra", bang.round(3)), ("Sai số theo nhóm", theo_nhom.round(2)),
                   ("Mức độ ảnh hưởng", anh_huong.round(2)), ("Khoảng giá", do_phu.round(3))):
        print(f"\n{ten}\n{b.to_string()}")


if __name__ == "__main__":
    main()
