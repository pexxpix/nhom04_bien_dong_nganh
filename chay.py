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
    
def buoc_phan_tich(cfg) -> None:
    """Ghi hai bang tong hop (theo nganh; theo giai doan va nganh) ra CSV."""
    from bien_dong_nganh import tong_hop
    dd = cfg["duong_dan"]
    thu_muc = Path(dd["bang"])
    thu_muc.mkdir(parents = True, exists_ok = True)
    sach = pd.read_parquet(dd["bang_sach"])
    nhan = cfg["nhan_hien_thi"]
    tong_hop(sach, ["nganh"]).replace({"nganh": nhan["nganh"]}).to_csv(
        thu_muc / cfg["ten_tep"]["bang_tong_hop"], index = False, encoding = "utf-8-sig")
    tong_hop(sach, ["giai_doan", "nganh"]).replace(nhan).to_csv(
        thu_muc / cfg["ten_tep"]["bang_theo_giai_doan"], index = False, encoding = "utf-8-sig")

def buoc_bieu_do(cfg) -> None:
    """Ve bon hinh vao ket_qua/hinh."""
    from bien_dong_nganh import ve_bieu_do
    dd = cfg["duong_dan"]
    cac_hinh = ve_bieu_do(pd.read_parquet(dd["bang_sach"], dd["hinh"]))
    logger.info("da ve %d hinh", len(cac_hinh))
    
def ghi_tom_tat(cfg, bat_dau: float) -> None:
    """Ghi ket_qua/tom_tat.json theo khuon muc 5.4"""
    from bien_dong_nganh import thong_ke_lam_sach, tra_loi_cau_hoi
    dd = cfg["duong_dan"]
    bang_ghep = pd.read_parquet(dd["bang_ghep"])
    bang_sach = pd.read_parquet(dd["bang_sach"])
    tom_tat = {
        "nhom": cfg["nhom"], "thanh_vien": cfg["thanh_vien"], "cau_hoi": cfg["cau_hoi"],
        "nguon_du_lieu": cfg["nguon_du_lieu"],
        "so_dong_tho": len(bang_ghep), "so_dong_sach": len(bang_sach),
        "thong_ke_lam_sach": thong_ke_lam_sach(bang_ghep, bang_sach),
        "ket_qua": tra_loi_cau_hoi(bang_sach),
        "hinh": sorted(p.as_posix() for p in Path(dd["hinh"]).glob("*.png")),
        "bang": sorted(p.as_posix() for p in Path(dd["bang"]).glob("*.csv")),
        "seed": cfg["seed"], "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(time.perf_counter() - bat_dau, 1),
    }
    Path(dd["tom_tat"]).write_text(json.dumps(tom_tat, ensure_ascii=False, indent = 2), encoding="utf-8")
    logger.info("ghi %s; tong thoi gian %.1f giay", dd["tom_tat"], tom_tat["thoi_gian_chay_giay"])
    
BUOC = {"nap": buoc_nap, "lam-sach": buoc_lam_sach,
        "phan_tich": buoc_phan_tich, "bieu-do": buoc_bieu_do}

def main() -> int:
    """"Doc tham so, chay giai doan, tra ma thoat."""
    parser = argparse.ArgumentParser(description="Bien dong co phieu theo nganh")
    parser.add_argument("--giai-doan", choices = GIAI_DOAN, required = True)
    parser.add_argument("--cau-hinh", default = "cau_hinh.yaml")
    args = parser.parse_args()
    tep_cau_hinh = Path(args.cau_hinh).resolve()
    goc = Path(__file__).resolve().parent
    os.chdir(goc)
    sys.path.insert(0, str(goc/"src"))
    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.lop_co_so import LoiDuLieu
    bat_dau = time.perf_counter()
    try:
        CauHinh.dat_mac_dinh(tep_cau_hinh)
        cfg = CauHinh.mac_dinh()
        cai_dat_nhat_ky(Path(cfg["duong_dan"]["nhat_ky"]))
        if args.giai_doan == "tat_ca":
            cac_buoc = list(BUOC)
        else:
            cac_buoc = [args.giai_doan]
        for ten in cac_buoc:
            logger.info("bat dau %s", ten)
            BUOC[ten](cfg)
            print(f"[xong] {ten}")
        if args.giai_doan == "tat-ca":
            ghi_tom_tat(cfg, bat_dau)
    except LoiDuLieu as loi:
        logger.error("%s", loi)
        print(f"Loi: {loi}", file = sys.stderr)
        return 1
    except Exception as loi:
        logger.exception("loi ngoai du kien")
        print(f"Loi ngoai du kien: {type(loi).__name__}: {loi}. Xem ket_qua/nhat_ky.log", 
              file = sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())