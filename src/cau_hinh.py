# -*- coding: utf-8 -*-
"""Đường dẫn dùng chung cho công cụ thu thập dữ liệu (src/thu_thap.py)."""
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]

DATA = GOC / "data"
RAW = DATA / "raw"
CACHE = RAW / "cache"
PROCESSED = DATA / "processed"

CSV_THO = RAW / "listings.csv"
XLSX_THO = RAW / "listings.xlsx"
CACHE_MOGI = CACHE / "mogi_chitiet.json"
CACHE_ALONHADAT = CACHE / "alonhadat_chitiet.json"

CSV_SACH = PROCESSED / "tin_sach.csv"
CSV_TRAIN = PROCESSED / "train.csv"
CSV_TEST = PROCESSED / "test.csv"

HAT_GIONG = 42
