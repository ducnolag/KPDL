"""Kiểu vẽ dùng chung cho mọi hình trong báo cáo."""
import matplotlib

matplotlib.use("Agg")   # vẽ ra file, không mở cửa sổ
import matplotlib.pyplot as plt

import cau_hinh

# Màu cố định theo đối tượng: cùng một đối tượng thì hình nào cũng một màu.
XANH, CAM, LUC = "#257de0", "#f47230", "#00b894"
MUC_CHINH, MUC_PHU = "#191919", "#666666"
LUOI, TRUC = "#e7e7e7", "#c2c2c2"

RONG = 6.3   # inch, bằng bề rộng phần chữ của trang A4 (16 cm)

plt.rcParams.update({
    "font.family": "Times New Roman",
    "font.size": 11,
    "axes.titlesize": 11,
    "axes.labelsize": 11,
    "axes.labelcolor": MUC_PHU,
    "axes.edgecolor": TRUC,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": LUOI,
    "grid.linewidth": 0.6,
    "xtick.color": MUC_PHU,
    "ytick.color": MUC_PHU,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.frameon": False,
    "legend.fontsize": 10,
    "figure.dpi": 100,
    "savefig.dpi": 220,
    "savefig.bbox": "tight",
})


def hinh(cao, so_o=1, **kw):
    """Tạo hình rộng bằng trang giấy, cao `cao` inch, gồm `so_o` ô đặt cạnh nhau."""
    return plt.subplots(1, so_o, figsize=(RONG, cao), **kw)


def luu(fig, ten):
    cau_hinh.FIGURES.mkdir(parents=True, exist_ok=True)
    duong_dan = cau_hinh.FIGURES / ten
    fig.savefig(duong_dan)
    plt.close(fig)
    print("Đã vẽ", duong_dan.name)


def so_viet(x, so_le=1):
    """Số viết kiểu Việt Nam: dấu phẩy thập phân, dấu chấm ngăn hàng nghìn."""
    return f"{x:,.{so_le}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
