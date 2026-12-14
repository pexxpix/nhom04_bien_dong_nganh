#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Dec 15 01:55:41 2026

@author: alee
"""

import argparse
import json
import logging
import os
import platform
import sys
import time
from pathlib import Path

import pandas as pd

GIAI_DOAN = ["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"]
logger = logging.getLogger("chay")

def cai_dat_nhat_ky(tep: Path) -> None:
    """
    Ghi log vao tep, xoa log cu cua lan chay truoc.
    
    Tham so:
        tep: duong dan tep nhat ky.
    """
    tep.parent.mkdir(parents = True, exist_ok = True)
    logging.basicConfig(filename = tep, filemode = "w", encoding = "utf-8", level = logging.INFO,
                        format = "%(asctime)s %(levelname)s %(name)s: %(message)s")
    
def ghi_parquet(bang: pd.DataFrame, tep: Path) -> None:
    """
    Ghi bang trung gian, tao thu muc neu chua co.
    
    Tham so:
        bang: bang can ghi.
        tep: duong dan tep parquet
    """
    tep.parent.mkdir(parents = True, exist_ok = True)
    bang.to_parquet(tep, index = False)
    logger.info("ghi: %s: %d dong", tep.as_posix(), len(bang))
    
def buoc_nap(cfg) -> None:
    """Bo sung bo dem API neu thieu trang, roi nap va ghep cac nguon."""
    from bien_dong_nganh import nap_du_lieu
    from bien_dong_nganh import BoNapDuLieu
    dd = cfg["duong_dan"]
    #Bo dem da du thi khong goi mang: chay offline duoc. Gia CafeF tai tay: tra 0.
    so_moi = BoNapDuLieu.tu_thu_muc(Path(dd["du_lieu"]), cfg).cap_nhat_bo_dem(cfg)
    logger.info("bo dem: so tep moi tai %s", so_moi)
    #Bang tho con lan lan kieu (so lan "abc"), Parquet khong luu duoc -> luu moi cot dang chuoi
    ghi_parquet(nap_du_lieu(dd["du_lieu"]).astype("string"), Path(dd["bang_ghep"]))
    
def buoc_lam_sach(cfg) -> None:
    """Lam sach bang ghep, ghi bang sach"""
    from bien_dong_nganh import lam_sach
    dd = cfg["duong_dan"]
    ghi_parquet(lam_sach(pd.read_parquet(dd["bang_ghep"])), Path(dd["bang_sach"]))
    
    