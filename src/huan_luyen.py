"""Bước 4: huấn luyện hồi quy tuyến tính, cây quyết định và XGBoost; tinh chỉnh XGBoost.

Chạy (từ thư mục gốc của dự án):  python src/huan_luyen.py

Đọc  data/processed/train.csv
Ghi  models/hoi_quy_tuyen_tinh.joblib, models/cay_quyet_dinh.joblib, models/xgboost.json
     models/tham_so.json            tham số đã chọn và các giá trị cần khi ước lượng
     reports/bang/kiem_dinh_cheo.csv, reports/bang/tinh_chinh.csv

Cả ba mô hình học logarit tự nhiên của giá. Giá rao lệch phải mạnh (trung vị 9 tỷ, lớn
nhất 100 tỷ), lấy logarit thì một căn 50 tỷ không lấn át hàng chục căn 5 tỷ khi tính
hàm mất mát. Khi đánh giá, dự đoán được đổi ngược về tỷ đồng.

Tập kiểm tra không được dùng ở bước này. Mọi lựa chọn tham số dựa trên kiểm định chéo
5 phần của tập huấn luyện.
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, KFold, RandomizedSearchCV, cross_val_predict
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor

import cau_hinh
import chi_so
import dac_trung

HAT_GIONG = cau_hinh.HAT_GIONG
CHIA = KFold(n_splits=5, shuffle=True, random_state=HAT_GIONG)
COT_LAY_LOG = ["dien_tich_m2", "dien_tich_su_dung_m2", "mat_tien_m"]   # cho hồi quy tuyến tính

LUOI_CAY = {"max_depth": [4, 6, 8, 10, 12, 14], "min_samples_leaf": [1, 5, 10, 20]}

SO_BO_THAM_SO = 60
KHONG_GIAN_XGB = {
    "n_estimators": [200, 300, 400, 600, 800, 1000],
    "learning_rate": [0.02, 0.03, 0.05, 0.08, 0.1],
    "max_depth": [3, 4, 5, 6, 7, 8],
    "min_child_weight": [1, 2, 3, 5, 8],
    "subsample": [0.6, 0.7, 0.8, 0.9, 1.0],
    "colsample_bytree": [0.5, 0.6, 0.7, 0.8, 1.0],
    "reg_lambda": [0.5, 1, 2, 5, 10],
    "gamma": [0, 0.01, 0.05, 0.1],
}
MUC_PHU_KHOANG_GIA = 0.8   # khoảng giá tham khảo chứa 80% số tin


def ma_tran_dien_day(bang, trung_vi=None):
    """Ma trận cho hồi quy tuyến tính và cây quyết định: không còn ô trống."""
    return dac_trung.ma_hoa(bang, dien_o_trong=True, trung_vi=trung_vi)


def ma_tran_tuyen_tinh(bang, trung_vi=None):
    """Như trên, thêm bước lấy logarit các thuộc tính kích thước.

    Mô hình tuyến tính học ln(giá); quan hệ giữa ln(giá) và ln(diện tích) gần đường thẳng
    hơn nhiều so với quan hệ giữa ln(giá) và diện tích.
    """
    X = ma_tran_dien_day(bang, trung_vi)
    for cot in COT_LAY_LOG:
        X[cot] = np.log(X[cot])
    return X


def kiem_dinh_cheo(mo_hinh, X, y, gia):
    """Dự đoán chéo 5 phần rồi tính chỉ số trên đơn vị tỷ đồng."""
    du_doan = np.exp(cross_val_predict(mo_hinh, X, y, cv=CHIA))
    return chi_so.tinh(gia, du_doan), du_doan


def main():
    train = pd.read_csv(cau_hinh.CSV_TRAIN, dtype={"ma_tin": str})
    gia = train[dac_trung.MUC_TIEU].values
    y = np.log(gia)

    X_xgb = dac_trung.ma_hoa(train)                       # giữ nguyên ô trống
    trung_vi = X_xgb.median()                             # dùng lại khi đánh giá và ước lượng
    X_day = ma_tran_dien_day(train, trung_vi)
    X_tt = ma_tran_tuyen_tinh(train, trung_vi)
    ket_qua = {}

    # ----- 1. Hồi quy tuyến tính
    tuyen_tinh = LinearRegression()
    ket_qua["Hồi quy tuyến tính"], _ = kiem_dinh_cheo(tuyen_tinh, X_tt, y, gia)

    # ----- 2. Cây quyết định: chọn độ sâu và số mẫu tối thiểu ở lá
    tim_cay = GridSearchCV(DecisionTreeRegressor(random_state=HAT_GIONG), LUOI_CAY, cv=CHIA,
                           scoring="neg_root_mean_squared_error").fit(X_day, y)
    cay = tim_cay.best_estimator_
    ket_qua["Cây quyết định"], _ = kiem_dinh_cheo(cay, X_day, y, gia)
    print("Cây quyết định:", tim_cay.best_params_)

    # ----- 3. XGBoost với tham số mặc định của thư viện
    mac_dinh = XGBRegressor(random_state=HAT_GIONG, n_jobs=4)
    ket_qua["XGBoost mặc định"], _ = kiem_dinh_cheo(mac_dinh, X_xgb, y, gia)

    # ----- 4. XGBoost sau tinh chỉnh: thử ngẫu nhiên SO_BO_THAM_SO bộ tham số
    tim_xgb = RandomizedSearchCV(XGBRegressor(random_state=HAT_GIONG, n_jobs=4), KHONG_GIAN_XGB,
                                 n_iter=SO_BO_THAM_SO, cv=CHIA, random_state=HAT_GIONG,
                                 scoring="neg_root_mean_squared_error").fit(X_xgb, y)
    xgb = tim_xgb.best_estimator_
    ket_qua["XGBoost tinh chỉnh"], du_doan_cheo = kiem_dinh_cheo(xgb, X_xgb, y, gia)
    print("XGBoost:", tim_xgb.best_params_)

    # Khoảng giá tham khảo: phân vị của tỷ số giá rao / giá ước lượng trong dự đoán chéo
    ty_so = pd.Series(gia / du_doan_cheo)
    duoi, tren = (1 - MUC_PHU_KHOANG_GIA) / 2, (1 + MUC_PHU_KHOANG_GIA) / 2
    la_chung_cu = train["loai_nha"].eq("chung cư").values
    khoang_gia = {ten: [float(ty_so[loc].quantile(duoi)), float(ty_so[loc].quantile(tren))]
                  for ten, loc in (("chung cư", la_chung_cu), ("nhà đất", ~la_chung_cu))}

    # ----- Ghi kết quả
    for thu_muc in (cau_hinh.MODELS, cau_hinh.BANG):
        thu_muc.mkdir(parents=True, exist_ok=True)
    bang = pd.DataFrame(ket_qua).T.round(3)
    bang.to_csv(cau_hinh.BANG / "kiem_dinh_cheo.csv", encoding="utf-8-sig", index_label="mo_hinh")
    print(bang.to_string())

    cac_lan = pd.DataFrame(tim_xgb.cv_results_["params"])
    cac_lan["rmse_log"] = -tim_xgb.cv_results_["mean_test_score"]
    cac_lan = cac_lan.sort_values("rmse_log").reset_index(drop=True)
    cac_lan.round(4).to_csv(cau_hinh.BANG / "tinh_chinh.csv", encoding="utf-8-sig", index_label="hang")

    joblib.dump(tuyen_tinh.fit(X_tt, y), cau_hinh.MODELS / "hoi_quy_tuyen_tinh.joblib")
    joblib.dump(cay.fit(X_day, y), cau_hinh.MODELS / "cay_quyet_dinh.joblib")
    joblib.dump(mac_dinh.fit(X_xgb, y), cau_hinh.MODELS / "xgboost_mac_dinh.joblib")
    xgb.fit(X_xgb, y).save_model(cau_hinh.FILE_XGB)

    co_toa_do = train.dropna(subset=["vi_do", "kinh_do"])
    thong_tin = {
        "tham_so_xgboost": tim_xgb.best_params_,
        "tham_so_cay": tim_cay.best_params_,
        "trung_vi": trung_vi.to_dict(),
        "toa_do_quan": co_toa_do.groupby("quan_huyen")[["vi_do", "kinh_do"]].median().T.to_dict(),
        "khoang_gia": khoang_gia,
        "muc_phu_khoang_gia": MUC_PHU_KHOANG_GIA,
        "so_tin_huan_luyen": len(train),
    }
    cau_hinh.FILE_THAM_SO.write_text(json.dumps(thong_tin, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Khoảng giá (tỷ số giá rao / giá ước lượng):", khoang_gia)


if __name__ == "__main__":
    main()
