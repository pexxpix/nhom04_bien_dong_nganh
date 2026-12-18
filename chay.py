"""Diem vao duy nhat: python chay.py --giai-doan {nap,lam-sach,phan-tich,bieu-do,tat-ca}."""

import argparse
import json
import logging
import os
import platform
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

if TYPE_CHECKING:
    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.phan_tich import PhanTichNganh

GIAI_DOAN = ["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"]
logger = logging.getLogger("chay")


def cai_dat_nhat_ky(tep: Path) -> None:
    """Ghi log vao tep, xoa log cu cua lan chay truoc.

    Tham so:
        tep: duong dan tep nhat ky.
    """
    tep.parent.mkdir(parents=True, exist_ok=True)
    # force=True: thay NullHandler gan o dau main() bang handler ghi tep
    logging.basicConfig(filename=tep, filemode="w", encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s", force=True)


def doc_parquet(tep: Path, buoc_tao: str) -> pd.DataFrame:
    """Doc bang trung gian do mot buoc truoc ghi ra; chua co thi bao can chay buoc nao.

    Tham so:
        tep: duong dan tep parquet.
        buoc_tao: ten giai doan sinh ra tep, dua vao thong bao loi (vd "lam-sach").

    Tra ve:
        Bang doc tu tep.

    Ngoai le:
        BangRongError: khi tep chua ton tai.
    """
    from bien_dong_nganh.lop_co_so import BangRongError
    if not tep.exists():
        raise BangRongError(f"khong tim thay {tep.as_posix()}: chay --giai-doan {buoc_tao} "
                            "truoc (hoac --giai-doan tat-ca)")
    return pd.read_parquet(tep)


def ghi_parquet(bang: pd.DataFrame, tep: Path) -> None:
    """Ghi bang trung gian, tao thu muc neu chua co.

    Tham so:
        bang: bang can ghi.
        tep: duong dan tep parquet.
    """
    tep.parent.mkdir(parents=True, exist_ok=True)
    bang.to_parquet(tep, index=False)
    logger.info("ghi %s: %d dong", tep.as_posix(), len(bang))


def ghi_csv(bang: pd.DataFrame, tep: Path, nhan: dict) -> None:
    """Ghi bang ket qua, doi nhan noi bo (nganh, giai_doan) thanh ten co dau.

    Tham so:
        bang: bang can ghi; bang trong bo nho giu khoa khong dau.
        tep: duong dan tep CSV.
        nhan: muc nhan_hien_thi cua cau hinh.
    """
    tep.parent.mkdir(parents=True, exist_ok=True)
    doi = {cot: nhan[cot] for cot in ("nganh", "giai_doan") if cot in bang.columns}
    # utf-8-sig: Excel tren Windows doc dung dau tieng Viet
    bang.replace(doi).to_csv(tep, index=False, encoding="utf-8-sig")
    logger.info("ghi %s: %d dong", tep.as_posix(), len(bang))


def buoc_nap(cfg: "CauHinh", trang_thai: dict) -> None:
    """Bo sung bo dem API neu thieu trang, roi nap va ghep cac nguon.

    Dung mot bo nap duy nhat cho ca hai viec: pham vi ma va zip CafeF chi doc mot lan.

    Tham so:
        cfg: cau hinh chuong trinh.
        trang_thai: ket qua dung chung giua cac buoc trong mot lan chay (khong dung o day).
    """
    from bien_dong_nganh.nap import BoNapDuLieu
    dd = cfg["duong_dan"]
    bo_nap = BoNapDuLieu.tu_thu_muc(Path(dd["du_lieu"]), cfg)
    # Bo dem da du thi khong goi mang: chay offline duoc. Gia CafeF tai tay: tra 0.
    logger.info("bo dem: so tep moi tai %s", bo_nap.cap_nhat_bo_dem(cfg))
    # Bang tho con lan kieu (so lan "abc"): luu moi cot dang chuoi de giu nguyen gia tri tho,
    # buoc lam sach doc lai va tu ep kieu, nho vay dem duoc so o bi ep kieu.
    ghi_parquet(bo_nap.ghep().astype("string"), Path(dd["bang_ghep"]))


def buoc_lam_sach(cfg: "CauHinh", trang_thai: dict) -> None:
    """Lam sach bang ghep, ghi bang sach, danh sach buoc nhay gia va hinh H0.

    Thong ke lam sach duoc giu lai trong trang_thai (va ghi ra JSON canh bang sach), de
    tom_tat.json khong phai lam sach lai lan nua chi de dem.

    Tham so:
        cfg: cau hinh chuong trinh.
        trang_thai: ket qua dung chung giua cac buoc trong mot lan chay.
    """
    from bien_dong_nganh.bieu_do import VeKhuyetTat
    from bien_dong_nganh.lam_sach import BoLamSach
    dd = cfg["duong_dan"]
    ghep = doc_parquet(Path(dd["bang_ghep"]), "nap")
    bo = BoLamSach(cfg)  # dung lop thay lam_sach(): can bo dem chi tiet cho H0
    sach = bo.chay(ghep)
    ghi_parquet(sach, Path(dd["bang_sach"]))
    logger.info("khuyet tat theo loai (so dong / %d dong truoc lam sach): %s", len(ghep),
                bo.chi_tiet)
    thong_ke = {"so_dong_tho": len(ghep), "so_dong_sach": len(sach),
                "thong_ke_lam_sach": bo.thong_ke.thanh_dict(), "chi_tiet": bo.chi_tiet}
    tep_thong_ke = Path(dd["bang_sach"]).with_name("thong_ke_lam_sach.json")
    tep_thong_ke.write_text(json.dumps(thong_ke, ensure_ascii=False, indent=2), encoding="utf-8")
    trang_thai["thong_ke"] = thong_ke
    ghi_csv(bo.buoc_nhay, Path(dd["bang"]) / cfg["ten_tep"]["bang_buoc_nhay"],
            cfg["nhan_hien_thi"])
    VeKhuyetTat(bo.chi_tiet, len(ghep), len(sach), dd["hinh"], cfg).ve_tat_ca()


def _phan_tich(cfg: "CauHinh", trang_thai: dict) -> "PhanTichNganh":
    """Doi tuong PhanTichNganh dung chung cho cac buoc sau lam sach; chi dung mot lan.

    Tham so:
        cfg: cau hinh chuong trinh.
        trang_thai: ket qua dung chung; doi tuong duoc luu o khoa "phan_tich".

    Tra ve:
        PhanTichNganh tren bang sach (cung bo dem ket qua theo giai doan).
    """
    from bien_dong_nganh.phan_tich import PhanTichNganh
    if "phan_tich" not in trang_thai:
        trang_thai["bang_sach"] = doc_parquet(Path(cfg["duong_dan"]["bang_sach"]), "lam-sach")
        trang_thai["phan_tich"] = PhanTichNganh.tu_cau_hinh(trang_thai["bang_sach"], cfg)
    return trang_thai["phan_tich"]


def buoc_phan_tich(cfg: "CauHinh", trang_thai: dict) -> None:
    """Ghi nam bang CSV: hai bang tong hop, xep hang nganh, giam khi soc, do nhay.

    Tham so:
        cfg: cau hinh chuong trinh.
        trang_thai: ket qua dung chung giua cac buoc trong mot lan chay.
    """
    from bien_dong_nganh.phan_tich import PhanTichDoNhay
    phan_tich = _phan_tich(cfg, trang_thai)
    cac_bang = {
        "bang_tong_hop": phan_tich.tong_hop(["nganh"]),
        "bang_theo_giai_doan": phan_tich.tong_hop(["giai_doan", "nganh"]),
        "bang_xep_hang": phan_tich.bang_xep_hang(),
        "bang_giam_khi_soc": phan_tich.giam_khi_soc_hai_cach().reset_index(),
        "bang_do_nhay": PhanTichDoNhay(trang_thai["bang_sach"], cfg,
                                       phan_tich=phan_tich).chay().reset_index(),
    }
    for khoa, bang in cac_bang.items():
        ghi_csv(bang, Path(cfg["duong_dan"]["bang"]) / cfg["ten_tep"][khoa], cfg["nhan_hien_thi"])


def buoc_bieu_do(cfg: "CauHinh", trang_thai: dict) -> None:
    """Ve bon hinh H1-H4 vao ket_qua/hinh (H0 ve o buoc lam-sach).

    Tham so:
        cfg: cau hinh chuong trinh.
        trang_thai: ket qua dung chung giua cac buoc trong mot lan chay.
    """
    from bien_dong_nganh.bieu_do import VeBieuDo
    cac_hinh = VeBieuDo(_phan_tich(cfg, trang_thai), cfg["duong_dan"]["hinh"], cfg).ve_tat_ca()
    logger.info("da ve %d hinh", len(cac_hinh))


def ghi_tom_tat(cfg: "CauHinh", trang_thai: dict, bat_dau: float) -> None:
    """Ghi ket_qua/tom_tat.json theo khuon muc 5.4.

    Dung lai thong ke lam sach va doi tuong phan tich cua cac buoc truoc, khong tinh lai.

    Tham so:
        cfg: cau hinh chuong trinh.
        trang_thai: ket qua cua cac buoc lam-sach va phan-tich trong lan chay nay.
        bat_dau: moc time.perf_counter() luc bat dau chay.
    """
    dd = cfg["duong_dan"]
    thong_ke = trang_thai["thong_ke"]
    tom_tat = {
        "nhom": cfg["nhom"], "thanh_vien": cfg["thanh_vien"], "cau_hoi": cfg["cau_hoi"],
        "nguon_du_lieu": cfg["nguon_du_lieu"],
        "so_dong_tho": thong_ke["so_dong_tho"], "so_dong_sach": thong_ke["so_dong_sach"],
        "thong_ke_lam_sach": thong_ke["thong_ke_lam_sach"],
        "ket_qua": _phan_tich(cfg, trang_thai).tra_loi(),
        "hinh": sorted(p.as_posix() for p in Path(dd["hinh"]).glob("*.png")),
        "bang": sorted(p.as_posix() for p in Path(dd["bang"]).glob("*.csv")),
        "seed": cfg["seed"], "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(time.perf_counter() - bat_dau, 1),
    }
    Path(dd["tom_tat"]).write_text(json.dumps(tom_tat, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    logger.info("ghi %s; tong thoi gian %.1f giay", dd["tom_tat"], tom_tat["thoi_gian_chay_giay"])


BUOC = {"nap": buoc_nap, "lam-sach": buoc_lam_sach,
        "phan-tich": buoc_phan_tich, "bieu-do": buoc_bieu_do}


def main() -> int:
    """Doc tham so, chay giai doan.

    Tra ve:
        Ma thoat: 0 khi thanh cong, 1 khi co loi.
    """
    parser = argparse.ArgumentParser(description="Bien dong co phieu theo nganh")
    parser.add_argument("--giai-doan", choices=GIAI_DOAN, required=True)  # sai -> thoat ma 2
    parser.add_argument("--cau-hinh", default="cau_hinh.yaml")
    args = parser.parse_args()
    tep_cau_hinh = Path(args.cau_hinh).resolve()  # tinh truoc khi doi thu muc
    goc = Path(__file__).resolve().parent
    os.chdir(goc)  # moi duong dan trong cau hinh tinh tu goc
    sys.path.insert(0, str(goc / "src"))
    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.lop_co_so import LoiDuLieu
    # Truoc khi co tep nhat ky (cau hinh sai), logger.error khong duoc in ra man hinh lan
    # nua qua handler du phong cua logging: thong bao loi chi in mot lan, bang print ben duoi.
    logging.getLogger().addHandler(logging.NullHandler())
    bat_dau = time.perf_counter()
    nhat_ky = "nhat ky"  # doi thanh duong dan tep khi da doc duoc cau hinh
    try:
        # Doc mot lan, truyen tuong minh cho moi buoc: khong dung CauHinh.mac_dinh()
        cfg = CauHinh.tu_tep(tep_cau_hinh)
        nhat_ky = cfg["duong_dan"]["nhat_ky"]
        cai_dat_nhat_ky(Path(nhat_ky))
        if args.giai_doan == "tat-ca":
            cac_buoc = list(BUOC)  # bon khoa cua BUOC, dung thu tu khai bao
        else:
            cac_buoc = [args.giai_doan]
        trang_thai: dict = {}  # ket qua dung chung giua cac buoc, de khong tinh lai
        for ten in cac_buoc:
            logger.info("bat dau %s", ten)
            BUOC[ten](cfg, trang_thai)
            print(f"[xong] {ten}")
        if args.giai_doan == "tat-ca":
            ghi_tom_tat(cfg, trang_thai, bat_dau)
    except LoiDuLieu as loi:
        logger.error("%s", loi)
        print(f"Loi: {loi}", file=sys.stderr)
        return 1
    except Exception as loi:  # loi ngoai du kien: truy vet chi ghi vao nhat ky
        logger.exception("loi ngoai du kien")
        print(f"Loi ngoai du kien: {type(loi).__name__}: {loi}. Xem {nhat_ky}",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
