"""Doc ba nguon du lieu tho (gia CafeF, gia VNDirect, doanh nghiep HOSE) va ghep theo ma_ck."""

import io
import json
import logging
import re
import time
import zipfile
from collections.abc import Iterator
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
        api: muc `api` cua cau_hinh.yaml (user_agent, thoi_gian_cho_toi_da_giay, so_lan_thu,
            cho_truoc_khi_thu_lai_giay).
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
                timeout=api["thoi_gian_cho_toi_da_giay"],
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
    def cac_tep_csv(thu_muc: Path) -> Iterator[tuple[str, bytes]]:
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
            BangRongError: khi thu muc khong ton tai hoac khong tim thay ma nao.
        """
        if not Path(thu_muc).is_dir():
            raise BangRongError(f"khong tim thay thu muc {Path(thu_muc).as_posix()}")
        # dao anh xa: ten chuan -> ten cot goc, vd "ma_ck" -> "<Ticker>"
        goc = {}
        for ten_goc, ten_chuan in doi_ten.items():
            goc[ten_chuan] = ten_goc
        cot_ma, cot_ngay = goc["ma_ck"], goc["ngay"]

        def la_cot_can_doc(ten_cot: str) -> bool:
            return ten_cot.strip() in (cot_ma, cot_ngay)

        cac_ma: set[str] = set()
        for ten, noi_dung in cls.cac_tep_csv(thu_muc):
            san_cua_tep = cls.thong_tin_tu_ten(ten)[0]
            if san_cua_tep != san:
                continue
            # chi doc 2 cot can dung: nhanh va nhe RAM
            bang = pd.read_csv(io.BytesIO(noi_dung), dtype=str, encoding="utf-8-sig",
                               usecols=la_cot_can_doc)
            bang.columns = [c.strip() for c in bang.columns]
            kiem_tra_cot(bang, [cot_ma, cot_ngay], ten)
            ma = bang[cot_ma].str.strip().str.upper()
            dung_mau = ma.str.fullmatch(mau_ma, na=False)
            # chuoi "YYYYMMDD" cung do dai nen so sanh chuoi dung bang so sanh ngay
            trong_ky = bang[cot_ngay].between(tu_ngay, den_ngay)
            ma_hop_le = ma[dung_mau & trong_ky]
            cac_ma = cac_ma | set(ma_hop_le)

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
        trong_khoang = ngay.between(self._tu, self._den)
        # ngay sai dang: van giu; ngay dung dang: phai nam trong ky
        trong_ky = (~dung_dang) | trong_khoang
        dung_ma = ma.isin(self._danh_sach)
        giu = dung_ma & trong_ky
        logger.info(
            "%s: %d dong, giu %d (bo %d dong ngoai danh sach/ngoai ky)",
            ten,
            len(bang),
            int(giu.sum()),
            int((~giu).sum()),
        )
        bang = bang.loc[giu].copy()
        bang["san"] = self.thong_tin_tu_ten(ten)[0]
        bang["tep_nguon"] = ten
        bang["nguon"] = "cafef"
        return bang.reindex(columns=COT_GIA)  # them dong, gia_tran, gia_san rong

    def doc(self) -> pd.DataFrame:
        """Doc moi tep CSV (ke ca trong ZIP), giu ma trong pham vi va phien trong ky.

        Tra ve:
            Bang cot COT_GIA dang chuoi; dong, gia_tran, gia_san de trong vi CafeF khong co.

        Ngoai le:
            BangRongError: khi thu muc khong co tep CSV/ZIP nao.
            ThieuCotError: khi mot tep thieu cot khai trong doi_ten.
        """
        cac_bang = [self._doc_mot_tep(ten, nd) for ten, nd in self.cac_tep_csv(self._duong_dan)]
        if not cac_bang:
            raise BangRongError(
                f"{self._duong_dan.as_posix()}: khong co tep CSV/ZIP nao"
            )
        bang = pd.concat(cac_bang, ignore_index=True)
        logger.info("%r: %d tep, %d dong", self, len(cac_bang), len(bang))
        # moi nguon gia tra cung kieu "string" de noi doc khong phai doan kieu cot rong
        return self._kiem_cot(bang)[COT_GIA].astype("string")


class NguonGiaVndirect(NguonDuLieu):
    """Gia ngay cua VNDirect qua REST API phan trang: tai tung ma vao bo dem, doc thanh bang.

    Tham so:
        thu_muc: thu muc bo dem, vi du data/raw/vndirect.
        danh_sach_ma: cac ma can lay.
        tu_ngay, den_ngay: chuoi "YYYYMMDD".
        doi_ten: anh xa ten truong API -> ten cot chuan (muc nguon_gia.vndirect.doi_ten).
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
        self._danh_sach = sorted(set(danh_sach_ma))
        self._tu, self._den = self.sang_iso(tu_ngay), self.sang_iso(den_ngay)
        self._doi_ten = dict(doi_ten)

    @staticmethod
    def sang_iso(ngay: str) -> str:
        """Doi "20230101" thanh "2023-01-01" (dang ngay API VNDirect nhan va tra ve).

        Tham so:
            ngay: chuoi YYYYMMDD.

        Tra ve:
            Chuoi YYYY-MM-DD.
        """
        return f"{ngay[:4]}-{ngay[4:6]}-{ngay[6:8]}"

    def cap_nhat_bo_dem(self, cau_hinh: CauHinh) -> int:
        """Tai cac trang chua co trong bo dem, moi ma mot loat trang.

        Tham so:
            cau_hinh: dung muc nguon_gia.vndirect (url, kich_thuoc_trang) va muc api.

        Tra ve:
            So tep moi tai; 0 nghia la khong goi mang.

        Ngoai le:
            TaiDuLieuError: khi API bao loi hoac mat mang.
        """
        vnd, api = cau_hinh["nguon_gia"]["vndirect"], cau_hinh["api"]
        self._duong_dan.mkdir(parents=True, exist_ok=True)
        so_moi = 0
        for ma in self._danh_sach:
            trang = 1
            while True:
                tep = self._duong_dan / f"{ma}_trang{trang:03d}.json"
                if tep.exists():
                    noi_dung = json.loads(tep.read_text(encoding="utf-8"))
                else:
                    tho = tai_json(
                        vnd["url"],
                        {
                            "q": f"code:{ma}~date:gte:{self._tu}~date:lte:{self._den}",
                            "sort": "date",
                            "size": vnd["kich_thuoc_trang"],
                            "page": trang,
                        },
                        api,
                        f"VNDirect {ma} trang {trang}",
                    )
                    # giu nguyen phan hoi (khong co du lieu ca nhan)
                    noi_dung = {"phan_hoi": tho}
                    ghi_json_moi(tep, noi_dung)
                    so_moi += 1
                    time.sleep(api["nghi_giua_lan_goi_giay"])
                if trang >= noi_dung["phan_hoi"].get("totalPages", 1):
                    break
                trang += 1
        return so_moi

    def doc(self) -> pd.DataFrame:
        """Doc cac trang JSON trong bo dem, giu ma trong pham vi va phien trong ky.

        Tra ve:
            Bang cot COT_GIA dang chuoi, cung luoc do voi NguonGiaCafef.

        Ngoai le:
            BangRongError: khi khong co tep trang nao hoac moi trang deu rong.
            ThieuCotError: khi mot trang thieu truong khai trong doi_ten.
        """
        cac_tep = sorted(self._duong_dan.glob("*_trang*.json"))
        if not cac_tep:
            raise BangRongError(
                f"{self._duong_dan.as_posix()}: khong co tep *_trang*.json nao"
            )
        cac_bang = []
        for tep in cac_tep:
            noi_dung = json.loads(tep.read_text(encoding="utf-8"))
            dong = noi_dung["phan_hoi"]["data"]
            if not dong:  # ma khong co phien nao trong ky
                continue
            bang = pd.DataFrame(dong)
            kiem_tra_cot(bang, list(self._doi_ten), tep.as_posix())
            bang = bang.rename(columns=self._doi_ten)
            bang["tep_nguon"] = tep.name
            bang["nguon"] = "vndirect"
            cac_bang.append(bang.reindex(columns=COT_GIA))
        if not cac_bang:
            raise BangRongError(f"{self._duong_dan.as_posix()}: moi trang deu rong")
        # Nap khong doi kieu: dua ve chuoi nhu tep CafeF, de lam sach xu ly chung mot cach
        bang = pd.concat(cac_bang, ignore_index=True).astype("string")
        ma = bang["ma_ck"].str.strip().str.upper()
        ngay_iso = bang["ngay"].str[:10]  # "2026-10-30T00:00:00" -> "2026-10-30"
        trong_ky = ngay_iso.between(self._tu, self._den)
        giu = ma.isin(self._danh_sach) & trong_ky
        logger.info(
            "%r: %d tep, %d dong, giu %d",
            self,
            len(cac_tep),
            len(bang),
            int(giu.sum()),
        )
        return self._kiem_cot(bang.loc[giu].reset_index(drop=True))[COT_GIA]


class NguonDoanhNghiepHose(NguonDuLieu):
    """Danh sach niem yet cua HOSE theo nhom nganh: tai trang con thieu, doc thanh mot bang.

    Tham so:
        thu_muc: thu muc bo dem, vi du data/raw/doanh_nghiep.
    """

    def __init__(self, thu_muc: Path) -> None:
        super().__init__(thu_muc, COT_DOANH_NGHIEP)

    def cap_nhat_bo_dem(self, cau_hinh: CauHinh) -> int:
        """Tai danh sach nganh va cac trang ma cua tung nganh chua co trong bo dem.

        Tham so:
            cau_hinh: dung muc api_hose (url_goc, kich_thuoc_trang, kich_thuoc_trang_nganh)
                va muc api.

        Tra ve:
            So tep moi tai.

        Ngoai le:
            TaiDuLieuError: khi API bao loi hoac mat mang.
        """
        hose, api = cau_hinh["api_hose"], cau_hinh["api"]
        self._duong_dan.mkdir(parents=True, exist_ok=True)
        so_moi = 0
        tep_nganh = self._duong_dan / "nhom_nganh.json"
        if not tep_nganh.exists():
            ghi_json_moi(
                tep_nganh,
                tai_json(
                    f"{hose['url_goc']}/sectors",
                    {"pageIndex": 1, "pageSize": hose["kich_thuoc_trang_nganh"]},
                    api,
                    "HOSE nhom nganh",
                ),
            )
            so_moi += 1
        cac_nganh = json.loads(tep_nganh.read_text(encoding="utf-8"))["data"]["list"]
        for nganh in cac_nganh:  # API khong tra nganh trong ban ghi ma,
            trang = 1  # nen phai lap theo tung sectorId
            while True:
                tep = self._duong_dan / f"nganh_{nganh['id']}_trang{trang:03d}.json"
                if tep.exists():
                    noi_dung = json.loads(tep.read_text(encoding="utf-8"))
                else:
                    tho = tai_json(
                        f"{hose['url_goc']}/securities/stock",
                        {
                            "pageIndex": trang,
                            "pageSize": hose["kich_thuoc_trang"],
                            "alphabet": "",
                            "sectorId": nganh["id"],
                        },
                        api,
                        f"HOSE nganh {nganh['id']} trang {trang}",
                    )
                    # chi giu truong can dung: ban ghi goc co ten nguoi va so dien thoai
                    cac_ban_ghi = []
                    for ban_ghi_goc in tho["data"]["list"]:
                        ban_ghi = {}
                        for k in TRUONG_HOSE_GIU:  # chi giu code, name, outStanding
                            ban_ghi[k] = ban_ghi_goc.get(k)
                        cac_ban_ghi.append(ban_ghi)
                    noi_dung = {
                        "nganh": nganh["name"],
                        "paging": tho["data"]["paging"],
                        "list": cac_ban_ghi,
                    }
                    ghi_json_moi(tep, noi_dung)
                    so_moi += 1
                    time.sleep(api["nghi_giua_lan_goi_giay"])
                if trang >= noi_dung["paging"]["totalPages"]:
                    break
                trang += 1
        return so_moi

    def doc(self) -> pd.DataFrame:
        """Doc cac trang JSON trong bo dem, moi tep mot nganh.

        Tra ve:
            Bang cot COT_DOANH_NGHIEP, moi dong mot ma.

        Ngoai le:
            BangRongError: khi khong co tep nganh nao.
            ThieuCotError: khi bang doc ra thieu cot bat buoc.
        """
        cac_tep = sorted(self._duong_dan.glob("nganh_*.json"))
        if not cac_tep:
            raise BangRongError(
                f"{self._duong_dan.as_posix()}: khong co tep nganh_*.json nao"
            )
        cac_bang = []
        for tep in cac_tep:
            noi_dung = json.loads(tep.read_text(encoding="utf-8"))
            bang = pd.DataFrame(noi_dung["list"], columns=TRUONG_HOSE_GIU)
            bang["nganh"] = noi_dung["nganh"]
            cac_bang.append(bang.rename(columns=DOI_TEN_DOANH_NGHIEP))
        bang = pd.concat(cac_bang, ignore_index=True)
        logger.info("%r: %d tep, %d dong", self, len(cac_tep), len(bang))
        return self._kiem_cot(bang)[COT_DOANH_NGHIEP]


class BoNapDuLieu:
    """Noi doc cac nguon gia roi ghep them thong tin doanh nghiep theo ma_ck.

    Tham so:
        nguon_gia: cac nguon tra bang gia cung luoc do COT_GIA, moi dong mot ma x mot phien.
        nguon_dn: nguon tra bang doanh nghiep, moi dong mot ma.
    """

    def __init__(self, nguon_gia: list[NguonDuLieu], nguon_dn: NguonDuLieu) -> None:
        self._nguon_gia = list(nguon_gia)
        self._nguon_dn = nguon_dn
        self.ma_khong_khop: list[str] = []

    @classmethod
    def tu_thu_muc(cls, thu_muc: Path, cau_hinh: CauHinh) -> "BoNapDuLieu":
        """Tao bo nap tu thu muc du lieu; tap ma, duong dan con va tham so lay tu cau hinh.

        Tham so:
            thu_muc: thu muc du lieu (data/ hoac tests/du_lieu_mau/); truyen thu muc raw/ ben
                trong (data/raw/) cung duoc.
            cau_hinh: cung cap thu_muc_con va nguon_gia.

        Tra ve:
            BoNapDuLieu voi hai nguon gia (CafeF, VNDirect) va nguon doanh nghiep HOSE.

        Ngoai le:
            BangRongError: khi khong co thu muc CafeF, hoac thu muc do khong co ma co phieu
                nao cua san trong pham vi.
        """
        con, gia, pv = cau_hinh["thu_muc_con"], cau_hinh["nguon_gia"], cau_hinh["pham_vi"]
        thu_muc = cls._thu_muc_goc(Path(thu_muc), con["cafef"])
        tu_ngay, den_ngay = gia["tu_ngay"], gia["den_ngay"]
        danh_sach = NguonGiaCafef.ma_co_phieu_tren_san(
            thu_muc / con["cafef"], pv["san"], pv["mau_ma_co_phieu"],
            tu_ngay, den_ngay, gia["cafef"]["doi_ten"],
        )
        cafef = NguonGiaCafef(thu_muc / con["cafef"], danh_sach,
                              tu_ngay, den_ngay, gia["cafef"]["doi_ten"])
        vndirect = NguonGiaVndirect(thu_muc / con["vndirect"], danh_sach,
                                    tu_ngay, den_ngay, gia["vndirect"]["doi_ten"])
        hose = NguonDoanhNghiepHose(thu_muc / con["doanh_nghiep"])
        return cls([cafef, vndirect], hose)

    @staticmethod
    def _thu_muc_goc(thu_muc: Path, con_cafef: str) -> Path:
        """Thu muc ma cac duong dan trong thu_muc_con (vd raw/cafef/dieu_chinh) tinh tu do.

        Nguoi goi truyen data/raw/ thay cho data/ thi data/raw/raw/... khong ton tai, con
        thu muc cha thi co: dung thu muc cha. Hai truong hop deu khong co thi giu nguyen,
        de buoc sau bao loi kem duong dan.
        """
        if not (thu_muc / con_cafef).is_dir() and (thu_muc.parent / con_cafef).is_dir():
            logger.info("%s: khong co %s, dung thu muc cha %s", thu_muc.as_posix(), con_cafef,
                        thu_muc.parent.as_posix())
            return thu_muc.parent
        return thu_muc

    def cap_nhat_bo_dem(self, cau_hinh: CauHinh) -> dict[str, int]:
        """Bo sung bo dem cua moi nguon; nguon tai tay tra 0.

        Tham so:
            cau_hinh: cau hinh chuong trinh.

        Tra ve:
            So tep moi tai theo ten lop nguon.

        Ngoai le:
            TaiDuLieuError: khi mot API bao loi hoac mat mang.
        """
        ket_qua = {}
        tat_ca_nguon = self._nguon_gia + [self._nguon_dn]
        for nguon in tat_ca_nguon:
            ket_qua[nguon.ten] = nguon.cap_nhat_bo_dem(cau_hinh)  # da hinh: moi lop mot cach
        return ket_qua

    @staticmethod
    def _chuan_hoa_khoa(cot: pd.Series) -> pd.Series:
        return cot.astype("string").str.strip().str.upper()

    def ghep(self) -> pd.DataFrame:
        """Noi doc cac nguon gia, ghep them cot doanh nghiep, ghi lai ma khong khop.

        Tra ve:
            Bang gia (moi nguon gia giu nguyen dong) them cot ten_cty, nganh, kl_luu_hanh.

        Ngoai le:
            KhoaTrungError: khi bang doanh nghiep co ma_ck trung (sau khi chuan hoa khoa).
                Bang niem yet HOSE khong the co ma trung; trung la dau hieu API da doi,
                nen dung han thay vi tu chon mot dong.
        """
        gia = pd.concat([n.doc() for n in self._nguon_gia], ignore_index=True)
        dn = self._nguon_dn.doc()
        gia["ma_ck"] = self._chuan_hoa_khoa(gia["ma_ck"])
        dn["ma_ck"] = self._chuan_hoa_khoa(dn["ma_ck"])
        logger.info("noi doc gia: %s", gia["nguon"].value_counts().to_dict())
        trung = dn["ma_ck"].duplicated(keep=False)
        if trung.any():
            raise KhoaTrungError(
                f"bang doanh nghiep trung ma {sorted(dn.loc[trung, 'ma_ck'].unique())}"
            )
        # validate: chot lai dieu vua kiem, phong khi ai do bo doan kiem o tren
        bang = gia.merge(
            dn,
            on="ma_ck",
            how="left",
            suffixes=("", "_dn"),
            validate="many_to_one",
            indicator=True,
        )
        self.ma_khong_khop = sorted(
            bang.loc[bang["_merge"] == "left_only", "ma_ck"].unique()
        )
        logger.info(
            "ghep: trai=%d phai=%d ket_qua=%d; ma khong khop: %s",
            len(gia),
            len(dn),
            len(bang),
            self.ma_khong_khop,
        )
        return bang.drop(columns="_merge")


def nap_du_lieu(duong_dan: str | Path, cau_hinh: CauHinh | None = None) -> pd.DataFrame:
    """Doc va ghep cac nguon trong thu muc du lieu.

    Tham so:
        duong_dan: thu muc du lieu, vd data/ hoac data/raw/; cac thu muc con lay tu muc
            thu_muc_con cua cau hinh.
        cau_hinh: cau hinh dang chay; bo trong thi doc tep mac dinh (CauHinh.mac_dinh()).

    Tra ve:
        Bang gia hai nguon da ghep thong tin doanh nghiep, chua lam sach, chua bo trung.

    Ngoai le:
        BangRongError: khi khong co thu muc hoac tep nguon.
        ThieuCotError: khi mot nguon thieu cot bat buoc.
        KhoaTrungError: khi bang doanh nghiep trung ma.
    """
    if cau_hinh is None:
        cau_hinh = CauHinh.mac_dinh()
    return BoNapDuLieu.tu_thu_muc(Path(duong_dan), cau_hinh).ghep()
