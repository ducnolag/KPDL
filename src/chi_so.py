"""Các chỉ số đánh giá mô hình hồi quy (mục 1.6 của báo cáo)."""
import numpy as np


def tinh(thuc_te, du_doan):
    """Trả về MAE, RMSE (tỷ đồng), MAPE (%), R² và sai số phần trăm trung vị (%).

    Cả hai đầu vào đều là giá tính bằng tỷ đồng, không phải logarit của giá.
    """
    thuc_te, du_doan = np.asarray(thuc_te, float), np.asarray(du_doan, float)
    lech = du_doan - thuc_te
    ty_le = np.abs(lech) / thuc_te
    return {
        "MAE": np.abs(lech).mean(),
        "RMSE": np.sqrt((lech ** 2).mean()),
        "MAPE": ty_le.mean() * 100,
        "R2": 1 - (lech ** 2).sum() / ((thuc_te - thuc_te.mean()) ** 2).sum(),
        "sai_so_trung_vi": np.median(ty_le) * 100,
    }
