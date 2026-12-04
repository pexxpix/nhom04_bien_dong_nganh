"""Doc ba nguon du lieu tho (gia CafeF, gia VNDirect, doanh nghiep HOSE) va ghep theo ma_ck."""

import datetime as dt
import io
import json
import logging
import re
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

from .cau_hinh import CauHinh
from .lop_co_so import (
    BangRongError,
    KhoaTrungError,
    NguonDuLieu,
    TaiDuLieuError,
    kiem_tra_cot,
)

logger = logging.getLogger(__name__)

# Luoc do chung cua moi nguon gia sau khi doi ten. Cot nguon nao khong co thi de trong (NA):
# CafeF khong co gia chua dieu chinh, gia tran, gia san.
COT_GIA = [
    "ma_ck",
    "ngay",
    "san",
    "mo",
    "cao",
    "thap",
    "dong_dc",
    "khoi_luong",
    "dong",
    "gia_tran",
    "gia_san",
    "nguon",
    "ngay_tai",
    "tep_nguon",
]
TRUONG_HOSE_GIU = ["code", "name", "outStanding"]  # bo ten nguoi, so dien thoai, dia chi
DOI_TEN_DOANH_NGHIEP = {
    "code": "ma_ck",
    "name": "ten_cty",
    "outStanding": "kl_luu_hanh",
}
COT_DOANH_NGHIEP = ["ma_ck", "ten_cty", "nganh", "kl_luu_hanh"]
MAU_TEN_TEP = re.compile(r"CafeF\.([A-Za-z]+)\.Upto(\d{2})\.(\d{2})\.(\d{4})\.csv$")


def tai_json(url: str, tham_so: dict, api: dict, noi: str) -> dict:
    """Goi mot API JSON, thu lai khi loi tam thoi, bao loi ro rang neu that bai.

    Tham so:
        url: dia chi API.
        tham_so: tham so truy van.
        api: muc `api` cua cau_hinh.yaml (user_agent, so_lan_thu, thoi gian cho).
        noi: mo ta lan goi, dua vao thong bao loi (vd "VNDirect ACB trang 2").

    Tra ve:
        Noi dung JSON, chac chan co khoa "data".

    Ngoai le:
        TaiDuLieuError: khi HTTP 4xx (tru 429), JSON hong, hoac het so lan thu.
    """
    so_lan = api["so_lan_thu"]
    loi_cuoi: object = None
    for lan in range(1, so_lan + 1):
        try:
            r = requests.get(
                url,
                params=tham_so,
                timeout=30,
                headers={"User-Agent": api["user_agent"]},
            )
        except (requests.Timeout, requests.ConnectionError) as loi:
            loi_cuoi = loi  # loi tam thoi: thu lai
        else:
            if r.status_code == 429 or r.status_code >= 500:
                loi_cuoi = f"HTTP {r.status_code}"  # loi tam thoi: thu lai
            elif not r.ok:  # 403, 404...: thu lai vo ich
                raise TaiDuLieuError(f"{noi}: HTTP {r.status_code}")
            else:
                try:
                    noi_dung = r.json()
                except ValueError as loi:
                    raise TaiDuLieuError(f"{noi}: phan hoi khong phai JSON") from loi
                if "data" not in noi_dung:  # khong de cau bao loi lot vao bo dem
                    raise TaiDuLieuError(
                        f"{noi}: API tra loi la {str(noi_dung)[:200]}"
                    )
                return noi_dung

        logger.warning("%s: lan %d/%d loi tam thoi (%s)", noi, lan, so_lan, loi_cuoi)
        if lan < so_lan:
            time.sleep(api["cho_truoc_khi_thu_lai_giay"] * lan)

    raise TaiDuLieuError(f"{noi}: that bai sau {so_lan} lan: {loi_cuoi}")


def ghi_json_moi(tep: Path, noi_dung: dict) -> None:
    """Ghi bo dem; che do "x" bao loi neu tep da co, nen khong bao gio ghi de.

    Tham so:
        tep: duong dan tep moi.
        noi_dung: du lieu JSON can ghi.
    """
    with open(tep, "x", encoding="utf-8") as f:
        json.dump(noi_dung, f, ensure_ascii=False)


class NguonGiaCafef(NguonDuLieu):
    """Gia da dieu chinh cua CafeF: doc moi tep CSV (ke ca CSV trong ZIP) thanh mot bang.

    Tham so:
        thu_muc: thu muc chua tep tai tay tu CafeF, vi du data/raw/cafef/dieu_chinh.
        danh_sach_ma: chi giu cac ma nay (lay tu ma_co_phieu_tren_san; tep 3 san ~3,4 trieu dong).
        tu_ngay, den_ngay: chuoi "YYYYMMDD", chi giu phien trong khoang nay.
        doi_ten: anh xa ten cot goc -> ten cot chuan (muc nguon_gia.cafef.doi_ten).
    """

    def __init__(
        self,
        thu_muc: Path,
        danh_sach_ma: list[str],
        tu_ngay: str,
        den_ngay: str,
        doi_ten: dict[str, str],
    ) -> None:
        super().__init__(thu_muc, COT_GIA)
        self._danh_sach = set(danh_sach_ma)
        self._tu, self._den = tu_ngay, den_ngay
        self._doi_ten = dict(doi_ten)

    @property
    def so_tep_nguon(self) -> int:
        """So tep CSV doc duoc (CSV le va CSV nam trong ZIP)."""
        return sum(1 for _ in self._cac_tep())

    @staticmethod
    def thong_tin_tu_ten(ten: str) -> tuple[str, str]:
        """Lay san va ngay du lieu tu ten tep CafeF.

        Tham so:
            ten: ten tep, vd "CafeF.HSX.Upto26.11.2026.csv" hoac "x.zip/CafeF.HSX...csv".

        Tra ve:
            (san, ngay ISO), vd ("HSX", "2026-11-26"); ten la thi ("", "") kem canh bao.
        """
        m = MAU_TEN_TEP.search(ten.split("/")[-1])
        if not m:
            logger.warning("ten tep CafeF khong dung mau: %s", ten)
            return "", ""
        san, ngay, thang, nam = m.groups()
        return san, f"{nam}-{thang}-{ngay}"

    @staticmethod
    def cac_tep_csv(thu_muc: Path):
        """Sinh (ten, noi_dung_bytes) cho moi CSV trong thu muc (ke ca CSV trong ZIP).

        Tham so:
            thu_muc: thu muc chua tep CafeF.

        Tra ve:
            Bo sinh cac cap (ten tep, bytes), theo thu tu ten.
        """
        for tep in sorted(Path(thu_muc).rglob("*")):
            if tep.suffix.lower() == ".csv":
                yield tep.name, tep.read_bytes()
            elif tep.suffix.lower() == ".zip":
                with zipfile.ZipFile(tep) as z:
                    for ten in sorted(z.namelist()):
                        if ten.lower().endswith(".csv"):
                            yield f"{tep.name}/{ten}", z.read(ten)

    def _cac_tep(self):
        return self.cac_tep_csv(self._duong_dan)

    @classmethod
    def ma_co_phieu_tren_san(
        cls,
        thu_muc: Path,
        san: str,
        mau_ma: str,
        tu_ngay: str,
        den_ngay: str,
        doi_ten: dict[str, str],
    ) -> list[str]:
        """Tap ma phan tich: moi ma dung mau co it nhat mot phien trong ky o tep cua san `san`.

        Tham so:
            thu_muc: thu muc chua tep CafeF.
            san: nhan san trong ten tep, vd "HSX".
            mau_ma: bieu thuc chinh quy cho ma co phieu, vd "[A-Z0-9]{3}".
            tu_ngay, den_ngay: chuoi "YYYYMMDD".
            doi_ten: anh xa ten cot goc -> ten cot chuan; can hai cot ma_ck va ngay.

        Tra ve:
            Danh sach ma da sap xep.

        Ngoai le:
            BangRongError: khi khong tim thay ma nao.
        """
        goc = {chuan: ten for ten, chuan in doi_ten.items()}
        cac_ma: set[str] = set()
        for ten, noi_dung in cls.cac_tep_csv(thu_muc):
            if cls.thong_tin_tu_ten(ten)[0] != san:
                continue
            bang = pd.read_csv(
                io.BytesIO(noi_dung),
                dtype=str,
                encoding="utf-8-sig",
                usecols=lambda c: c.strip() in (goc["ma_ck"], goc["ngay"]),
            )
            bang.columns = [c.strip() for c in bang.columns]
            kiem_tra_cot(bang, [goc["ma_ck"], goc["ngay"]], ten)
            ma = bang[goc["ma_ck"]].str.strip().str.upper()
            trong_ky = bang[goc["ngay"]].between(tu_ngay, den_ngay)
            giu = ma.str.fullmatch(mau_ma, na=False) & trong_ky
            cac_ma |= set(ma[giu])

        if not cac_ma:
            raise BangRongError(
                f"{Path(thu_muc).as_posix()}: khong co ma co phieu nao "
                f"cua san {san}"
            )
        logger.info(
            "pham vi: %d ma co phieu san %s co giao dich trong ky",
            len(cac_ma),
            san,
        )
        return sorted(cac_ma)

    def _doc_mot_tep(self, ten: str, noi_dung: bytes) -> pd.DataFrame:
        # dtype=str: giu nguyen "0", "abc", "30/10/2026" de buoc lam sach con dem duoc
        bang = pd.read_csv(io.BytesIO(noi_dung), dtype=str, encoding="utf-8-sig")
        bang.columns = [c.strip() for c in bang.columns]
        kiem_tra_cot(bang, list(self._doi_ten), ten)  # bao loi theo ten cot goc
        bang = bang.rename(columns=self._doi_ten)
        ma = bang["ma_ck"].str.strip().str.upper()
        ngay = bang["ngay"].str.strip()
        # Ngay sai dinh dang (khong du 8 chu so) van giu lai de buoc lam sach dem kieu_sai
        dung_dang = ngay.str.fullmatch(r"\d{8}", na=False)
        trong_ky = ~dung_dang | ngay.between(self._tu, self._den)
        giu = ma.isin(self._danh_sach) & trong_ky
        logger.info(
            "%s: %d dong, giu %d (bo %d dong ngoai danh sach/ngoai ky)",
            ten,
            len(bang),
            int(giu.sum()),
            int((~giu).sum()),
        )
        bang = bang.loc[giu].copy()
        bang["san"], bang["ngay_tai"] = self.thong_tin_tu_ten(ten)
        bang["tep_nguon"] = ten
        bang["nguon"] = "cafef"
        return bang.reindex(columns=COT_GIA)  # them dong, gia_tran, gia_san rong

    def doc(self) -> pd.DataFrame:
        cac_bang = [self._doc_mot_tep(ten, nd) for ten, nd in self._cac_tep()]
        if not cac_bang:
            raise BangRongError(
                f"{self._duong_dan.as_posix()}: khong co tep CSV/ZIP nao"
            )
        bang = pd.concat(cac_bang, ignore_index=True)
        logger.info("%r: %d tep, %d dong", self, len(cac_bang), len(bang))
        # moi nguon gia tra cung kieu "string" de noi doc khong phai doan kieu cot rong
        return self._kiem_cot(bang)[COT_GIA].astype("string")