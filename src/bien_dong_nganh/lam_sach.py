"""Lam sach bang da ghep: doi kieu, chuan hoa danh muc, bo trung va lap phien, xu ly thieu."""

import logging

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (BangRongError, CauHinhError, CotToanNaError, DanhMucLaError,
                        DonViGiaError, kiem_tra_cot)

logger = logging.getLogger(__name__)

COT_SO = ["mo", "cao", "thap", "dong_dc", "khoi_luong", "kl_luu_hanh", "dong", "gia_tran",
          "gia_san"]
COT_GIA_TIEN = ["mo", "cao", "thap", "dong_dc", "dong", "gia_tran", "gia_san"]
MAU_NGAY_ISO = r"\d{4}-\d{2}-\d{2}"
COT_BUOC_NHAY = ["ma_ck", "ngay", "ngay_truoc", "dong_dc_truoc", "dong_dc", "loi_suat",
                 "so_phien_cach", "nguon", "lap_tu_nguon_phu"]


def _cau_hinh_hoac_mac_dinh(cau_hinh: CauHinh | None) -> CauHinh:
    """Cau hinh nguoi goi truyen vao; None thi doc tep mac dinh (cho chu ky theo dac ta).

    Day la cho duy nhat trong module goi CauHinh.mac_dinh(): moi lop deu nhan cau hinh qua
    tham so, de chay voi --cau-hinh khac thi thong ke tinh theo dung cau hinh dang chay.
    """
    return CauHinh.mac_dinh() if cau_hinh is None else cau_hinh


class ThongKeLamSach:
    """Bon bo dem khuyet tat da xu ly, cong don qua cac buoc.

    Tham so:
        **dem: gia tri ban dau cho tung khoa trong KHOA, mac dinh 0.
    """

    KHOA = ("gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa")

    def __init__(self, **dem: int) -> None:
        self._dem = {k: int(dem.get(k, 0)) for k in self.KHOA}

    def __add__(self, khac: "ThongKeLamSach") -> "ThongKeLamSach":
        """Cong hai bo dem theo tung khoa; BoLamSach.chay dung de cong don qua bon buoc.

        Tham so:
            khac: bo dem cua mot buoc lam sach.

        Tra ve:
            ThongKeLamSach moi; hai toan hang khong doi.
        """
        tong = {}
        for k in self.KHOA:
            tong[k] = self._dem[k] + khac._dem[k]
        return ThongKeLamSach(**tong)

    def __getitem__(self, khoa: str) -> int:
        """So dem cua mot loai khuyet tat, vd thong_ke["ban_ghi_trung"].

        Tham so:
            khoa: mot trong KHOA.

        Tra ve:
            So o hoac so dong da xu ly.
        """
        return self._dem[khoa]

    def thanh_dict(self) -> dict[str, int]:
        """Tra dung 4 khoa, gia tri kieu int cua Python (json.dump duoc).

        Tra ve:
            Tu dien bon khoa.
        """
        return dict(self._dem)

    @classmethod
    def tu_hai_bang(cls, truoc: pd.DataFrame, sau: pd.DataFrame,
                    cau_hinh: CauHinh | None = None) -> "ThongKeLamSach":
        """Dem so o hoac so dong da xu ly cho tung loai khuyet tat.

        Cach A (muc 10): lam sach lai `truoc` bang chinh BoLamSach de bo dem khop tuyet doi
        voi cach lam sach that, roi kiem so dong ra bang `sau`.

        Tham so:
            truoc: bang truoc lam sach.
            sau: bang sau lam sach.
            cau_hinh: cau hinh da dung de lam sach; None thi doc tep mac dinh.

        Tra ve:
            ThongKeLamSach cua phep lam sach bien truoc thanh sau.

        Ngoai le:
            BangRongError: khi lam sach lai truoc khong ra dung so dong cua sau.
        """
        bo = BoLamSach(_cau_hinh_hoac_mac_dinh(cau_hinh))
        lai = bo.chay(truoc)
        if len(lai) != len(sau):
            raise BangRongError(f"thong ke lam sach: lam sach lai ra {len(lai)} dong, "
                                f"bang sau co {len(sau)} dong")
        return bo.thong_ke


class BoLamSach:
    """Chay bon buoc lam sach theo dung thu tu tren mot ban sao cua bang.

    Tham so:
        cau_hinh: cung cap cot bat buoc, dinh dang ngay, he so don vi, uu tien nguon,
            anh xa danh muc, nhan thieu va cac nguong kiem tra.
    """

    def __init__(self, cau_hinh: CauHinh) -> None:
        self._cfg = cau_hinh
        self._kt = cau_hinh["kiem_tra"]
        self._thong_ke = ThongKeLamSach()
        self._chi_tiet: dict[str, int] = {}
        self._buoc_nhay = pd.DataFrame(columns=COT_BUOC_NHAY)

    @property
    def thong_ke(self) -> ThongKeLamSach:
        """Thong ke cua lan chay gan nhat."""
        return self._thong_ke

    @property
    def chi_tiet(self) -> dict[str, int]:
        """So dong theo tung loai khuyet tat con cua lan chay gan nhat, khoa "nhom/loai".

        Nhom la mot khoa cua ThongKeLamSach, hoac "bo_dong" cho dong bi loai ngoai bon bo dem.
        Moi loai con dem tren mot cot, nen so o = so dong mang khuyet tat do. Loai bang 0 bi bo.
        """
        return {k: v for k, v in self._chi_tiet.items() if v}

    @property
    def buoc_nhay(self) -> pd.DataFrame:
        """Moi buoc nhay gia cua lan chay gan nhat: |loi suat dong_dc| > kiem_tra.nguong_nhay_gia.

        Chi gan co de soat tay (ngay giao dich khong huong quyen, sau tam ngung, loi gia);
        gia trong bang sach khong bi sua. Ban sao, sua khong anh huong doi tuong.

        Cot: ma_ck, ngay, ngay_truoc (phien co gia lien truoc cua ma), dong_dc_truoc, dong_dc,
        loi_suat, so_phien_cach (so phien cua lich chung giua hai ngay; 1 = hai phien lien ke),
        nguon, lap_tu_nguon_phu. Sap theo ma_ck, ngay.
        """
        return self._buoc_nhay.copy()

    def chay(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach bang da ghep, khong sua df truyen vao.

        Tham so:
            df: bang do nap_du_lieu tra ve (hoac bang da sach, khi do ket qua khong doi).

        Tra ve:
            Bang moi da sach, sap theo ma_ck va ngay, them cot lap_tu_nguon_phu.

        Ngoai le:
            BangRongError: khi df rong.
            ThieuCotError: khi df thieu cot bat buoc.
            CotToanNaError: khi mot cot khong duoc rong lai toan gia tri thieu.
            DanhMucLaError: khi co gia tri danh muc chua co trong anh xa.
            DonViGiaError: khi gia hai nguon lech ca bac don vi.
        """
        if df.empty:
            raise BangRongError("lam sach: bang dau vao rong")
        kiem_tra_cot(df, self._cfg["cot_bat_buoc"]["bang_ghep"], "lam sach")
        bang = df.copy()
        self._thong_ke = ThongKeLamSach()
        self._chi_tiet = {}
        self._buoc_nhay = pd.DataFrame(columns=COT_BUOC_NHAY)
        for buoc in (self._doi_kieu, self._chuan_hoa_danh_muc, self._bo_trung,
                     self._xu_ly_thieu):
            so_vao = len(bang)
            bang, dem = buoc(bang)
            self._thong_ke = self._thong_ke + dem
            logger.info("%s: vao %d, ra %d, %s", buoc.__name__, so_vao, len(bang),
                        dem.thanh_dict())
        self._ghi_kiem_tra_hop_le(bang)
        return bang.sort_values(["ma_ck", "ngay"]).reset_index(drop=True)

    def _doi_kieu(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, ThongKeLamSach]:
        chi_tiet: dict[str, int] = {}  # so o kieu sai theo cot, de ghi log
        bang_tho = not pd.api.types.is_numeric_dtype(bang["dong_dc"])
        for cot in COT_SO:
            goc = bang[cot]
            if pd.api.types.is_numeric_dtype(goc):  # bang da sach dua vao lai
                continue
            so = pd.to_numeric(goc, errors="coerce").astype("float64")
            chi_tiet[cot] = int((goc.notna() & so.isna()).sum())  # co gia tri, khong phai so
            # sua duoc: "393,742,730" -> 393742730; con lai ("abc") thanh NaN
            sua = pd.to_numeric(goc.astype("string").str.replace(",", "", regex=False),
                                errors="coerce").astype("float64")
            bang[cot] = so.fillna(sua)
        if bang_tho:  # chi doi don vi mot lan
            # dict: ten nguon -> nhan (chi so) cac dong cua nguon do
            dong_theo_nguon = bang.groupby("nguon").groups
            for nguon, nhan_dong in dong_theo_nguon.items():
                he_so = self._muc_nguon(nguon)["he_so_don_vi"]
                if he_so != 1:
                    gia_cu = bang.loc[nhan_dong, COT_GIA_TIEN]
                    bang.loc[nhan_dong, COT_GIA_TIEN] = gia_cu * he_so
        if not pd.api.types.is_datetime64_any_dtype(bang["ngay"]):
            chuoi = bang["ngay"].astype("string").str.strip()
            # Ngay khong o dang ISO YYYY-MM-DD la kieu sai: so nguyen 20261030 cua CafeF,
            # hoac o hong nhu "30/10/2026". Moi nguon doc theo dinh dang rieng.
            dung_iso = chuoi.str.fullmatch(MAU_NGAY_ISO).fillna(False).astype(bool)
            chi_tiet["ngay"] = int((chuoi.notna() & ~dung_iso).sum())
            ngay = pd.Series(pd.NaT, index=bang.index, dtype="datetime64[ns]")
            dong_theo_nguon = bang.groupby("nguon").groups
            for nguon, nhan_dong in dong_theo_nguon.items():
                dinh_dang = self._muc_nguon(nguon)["dinh_dang_ngay"]  # vd "%Y%m%d"
                ngay.loc[nhan_dong] = pd.to_datetime(chuoi.loc[nhan_dong], format=dinh_dang,
                                                     errors="coerce")
            bang["ngay"] = ngay
        for cot in self._cfg["cot_khong_duoc_rong"]:
            if bang[cot].isna().all():
                raise CotToanNaError(f"lam sach: cot '{cot}' toan gia tri thieu")
        self._kiem_bien_do(bang)
        logger.info("kieu sai theo cot: %s", {k: v for k, v in chi_tiet.items() if v})
        for cot, so in chi_tiet.items():
            self._chi_tiet[f"kieu_sai/{cot}"] = so
        return bang, ThongKeLamSach(kieu_sai=sum(chi_tiet.values()))

    def _muc_nguon(self, nguon: str) -> dict:
        muc = self._cfg["nguon_gia"].get(nguon)
        if not isinstance(muc, dict):
            raise CauHinhError(f"cau hinh nguon_gia khong co muc cho nguon '{nguon}'")
        return muc

    def _chuan_hoa_danh_muc(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, ThongKeLamSach]:
        so_doi = 0
        nhan_da_doi: dict[str, list[str]] = {}  # nhan goc da doi, de ghi log
        for cot, anh_xa in self._cfg["chuan_hoa_danh_muc"].items():
            if cot not in bang.columns or not anh_xa:
                continue
            goc = bang[cot].astype("string").str.strip()
            # gia tri da chuan (hoac nhan "chua phan loai") giu nguyen: chay lai van ra cung ket qua
            nhan_chuan = set(anh_xa.values()) | {self._cfg["nhan_chua_phan_loai"]}
            da_chuan = goc.isin(nhan_chuan)
            tra_bang = goc.map(anh_xa)            # nhan khong co trong anh_xa -> NaN
            moi = tra_bang.where(~da_chuan, goc)  # cho da chuan: lay lai gia tri goc
            khong_doi_duoc = goc.notna() & moi.isna()
            la = goc[khong_doi_duoc].unique()
            if len(la):
                raise DanhMucLaError(f"lam sach: cot '{cot}' co gia tri chua anh xa {list(la)}")
            khac_nhau = goc != moi                # NA neu mot ben la NA
            doi = khac_nhau.fillna(False).astype(bool)
            so_doi += int(doi.sum())
            self._chi_tiet[f"danh_muc_chuan_hoa/{cot}"] = int(doi.sum())
            nhan_da_doi[cot] = sorted(goc[doi].unique())
            bang[cot] = moi
        logger.info("danh muc: nhan goc da doi %s", nhan_da_doi)
        return bang, ThongKeLamSach(danh_muc_chuan_hoa=so_doi)

    def _cap_trung(self, bang: pd.DataFrame, chinh: str) -> pd.DataFrame:
        """Cac (ma_ck, ngay) co o ca nguon chinh va nguon phu, kem ty so gia phu / chinh."""
        co = bang[bang["ngay"].notna() & bang["dong_dc"].notna()]
        c = co.loc[co["nguon"] == chinh, ["ma_ck", "ngay", "dong_dc"]]
        p = co.loc[co["nguon"] != chinh, ["ma_ck", "ngay", "dong_dc", "nguon"]]
        cap = c.merge(p, on=["ma_ck", "ngay"], suffixes=("_chinh", "_phu"))
        cap["ty_so"] = cap["dong_dc_phu"] / cap["dong_dc_chinh"]
        return cap.sort_values("ngay").reset_index(drop=True)

    def _kiem_don_vi(self, cap: pd.DataFrame) -> None:
        thap, cao = self._kt["khoang_ty_so_don_vi"]
        for nguon, nhom in cap.groupby("nguon"):
            trung_vi = float(nhom["ty_so"].median())
            if not thap <= trung_vi <= cao:
                raise DonViGiaError(
                    f"lam sach: gia nguon '{nguon}' gap {trung_vi:.4g} lan gia nguon chinh "
                    f"tren {len(nhom)} phien trung; sua nguon_gia.{nguon}.he_so_don_vi")

    def _chap_nhan_lap(self, ung_vien: pd.DataFrame, cap: pd.DataFrame) -> pd.Series:
        """Nhan dong nguon phu lap cho phien nguon chinh thieu, neu o phien trung gan nhat
        truoc do hai nguon khop gia (cung co so dieu chinh); khong co phien de so thi tu choi."""
        if ung_vien.empty:
            return pd.Series(dtype=bool)
        # 1. Chep chi so dong thanh cot "_chi_so", de sau khi ghep con biet dong nao
        trai = ung_vien.rename_axis("_chi_so").reset_index()
        # 2. merge_asof bat buoc hai bang da sap theo cot `on`
        trai = trai.sort_values("ngay")
        phai = cap[["ma_ck", "ngay", "ty_so"]]
        # 3. Moi dong trai lay ty_so cua phien trung GAN NHAT, KHONG SAU no, cung ma
        gan_nhat = pd.merge_asof(trai, phai, on="ngay", by="ma_ck", direction="backward")
        # 4. Khop neu lech <= dung sai; ty_so NaN (khong co phien de so) -> False
        do_lech = (gan_nhat["ty_so"] - 1).abs()
        khop = do_lech <= self._kt["dung_sai_lech_gia"]
        chi_so_goc = gan_nhat["_chi_so"].to_numpy()
        # .to_numpy(): bo chi so cu cua khop, tranh pandas can sai theo chi so
        return pd.Series(khop.to_numpy(), index=chi_so_goc)

    def _bo_trung(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, ThongKeLamSach]:
        uu_tien = self._cfg["nguon_gia"]["uu_tien"]
        chinh = uu_tien[0]
        if "lap_tu_nguon_phu" not in bang.columns:
            bang["lap_tu_nguon_phu"] = False
        cap = self._cap_trung(bang, chinh)
        self._kiem_don_vi(cap)
        lech = cap[(cap["ty_so"] - 1).abs() > self._kt["dung_sai_lech_gia"]]
        logger.info("trung giua nguon: %d cap, %d cap lech gia > %.0f%%, ma lech nhieu nhat %s",
                    len(cap), len(lech), self._kt["dung_sai_lech_gia"] * 100,
                    lech["ma_ck"].value_counts().head(10).to_dict())
        # Cung (ma_ck, ngay): uu tien dong co gia, roi nguon dung truoc trong uu_tien.
        # Dong ngay rong (NaT) khong coi la trung: buoc sau xu ly.
        thu_hang = {}  # vd {"cafef": 0, "vndirect": 1}: so nho = uu tien hon
        for i, ten_nguon in enumerate(uu_tien):
            thu_hang[ten_nguon] = i
        bang = bang.assign(_thieu=bang["dong_dc"].isna(),        # False (co gia) xep truoc
                           _hang=bang["nguon"].map(thu_hang))
        bang = bang.sort_values(["ma_ck", "ngay", "_thieu", "_hang"], kind="stable")
        lap_lai = bang.duplicated(["ma_ck", "ngay"], keep="first")  # dong dau moi cap: False
        trung = lap_lai & bang["ngay"].notna()
        bang = bang.loc[~trung].drop(columns=["_thieu", "_hang"])
        # Dong nguon phu con lai = phien nguon chinh khong co
        con_phu = ((bang["nguon"] != chinh) & bang["ngay"].notna()
                   & ~bang["lap_tu_nguon_phu"].astype(bool))
        # Phien khong khop lenh (khoi luong 0) khong phai phien giao dich that: VNDirect van
        # tra mot dong gia tham chieu cho ngay ma bi tam ngung. Bo, khong lap.
        # Khoi luong rong: khong biet co giao dich hay khong, nen cung khong dung de lap; dem
        # rieng. Viet tuong minh vi so sanh voi NaN luon False (NaN > 0, NaN <= 0 deu False).
        kl_rong = con_phu & bang["khoi_luong"].isna()
        kl_0 = con_phu & (bang["khoi_luong"] <= 0)
        khong_gd = kl_rong | kl_0
        ung_vien = con_phu & ~khong_gd
        nhan = self._chap_nhan_lap(bang.loc[ung_vien, ["ma_ck", "ngay"]], cap)
        bang.loc[nhan.index[nhan.to_numpy()], "lap_tu_nguon_phu"] = True
        tu_choi = nhan.index[~nhan.to_numpy()]
        logger.info("lap phien tu nguon phu: nhan %d, tu choi %d (lech co so dieu chinh) %s, "
                    "bo %d dong khong khop lenh (khoi luong 0), bo %d dong khoi luong rong",
                    int(nhan.sum()), len(tu_choi),
                    bang.loc[tu_choi, "ma_ck"].value_counts().head(10).to_dict(),
                    int(kl_0.sum()), int(kl_rong.sum()))
        bo_di = tu_choi.union(bang.index[khong_gd])
        self._chi_tiet.update({"ban_ghi_trung/hai_nguon": int(trung.sum()),
                               "gia_tri_thieu/lap_tu_nguon_phu": int(nhan.sum()),
                               "bo_dong/tu_choi_lap": len(tu_choi),
                               "bo_dong/khong_khop_lenh": int(kl_0.sum()),
                               "bo_dong/khoi_luong_rong": int(kl_rong.sum())})
        bang = bang.drop(index=bo_di)
        return bang, ThongKeLamSach(ban_ghi_trung=int(trung.sum()),
                                    gia_tri_thieu=int(nhan.sum()))

    def _xu_ly_thieu(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, ThongKeLamSach]:
        thieu_gia = bang["dong_dc"].isna() | bang["ngay"].isna()
        bang = bang.loc[~thieu_gia].copy()
        thieu_nganh = bang["nganh"].isna()
        bang["nganh"] = bang["nganh"].fillna(self._cfg["nhan_chua_phan_loai"])
        self._chi_tiet.update({"gia_tri_thieu/thieu_gia_hoac_ngay": int(thieu_gia.sum()),
                               "gia_tri_thieu/nganh": int(thieu_nganh.sum())})
        logger.info("xu ly thieu: bo %d dong thieu dong_dc/ngay; gan '%s' cho %d dong thieu nganh",
                    int(thieu_gia.sum()), self._cfg["nhan_chua_phan_loai"], int(thieu_nganh.sum()))
        return bang, ThongKeLamSach(gia_tri_thieu=int(thieu_gia.sum() + thieu_nganh.sum()))

    @staticmethod
    def phien_mat_theo_ma(bang: pd.DataFrame) -> pd.Series:
        """So phien moi ma thieu so voi lich phien chung, chi tinh trong khoang ma do co gia.

        Tham so:
            bang: bang co cot ma_ck, ngay (datetime), moi (ma_ck, ngay) mot dong.

        Tra ve:
            Chuoi theo ma_ck, chi giu ma co phien mat, giam dan.
        """
        lich = pd.DatetimeIndex(bang["ngay"].dropna().unique()).sort_values().to_numpy()
        khung = bang.groupby("ma_ck")["ngay"].agg(["min", "max", "count"])
        # searchsorted: vi tri chen x vao lich (da sap) ma van giu thu tu
        vi_tri_sau_cuoi = np.searchsorted(lich, khung["max"].to_numpy(), side="right")
        vi_tri_dau = np.searchsorted(lich, khung["min"].to_numpy(), side="left")
        ky_vong = vi_tri_sau_cuoi - vi_tri_dau  # so phien cua lich trong [min, max]
        mat = pd.Series(ky_vong - khung["count"].to_numpy(), index=khung.index)
        return mat[mat > 0].sort_values(ascending=False)

    def _kiem_bien_do(self, bang: pd.DataFrame) -> None:
        # Chi nguon co gia chua dieu chinh va gia tran/san (VNDirect) moi kiem duoc
        co = bang[["dong", "gia_tran", "gia_san"]].notna().all(axis=1)
        vuot = co & ((bang["dong"] > bang["gia_tran"]) | (bang["dong"] < bang["gia_san"]))
        logger.info("bien do (chi danh dau): kiem %d dong, %d dong ngoai [san, tran] %s",
                    int(co.sum()), int(vuot.sum()),
                    bang.loc[vuot, "ma_ck"].value_counts().head(10).to_dict())

    def _tim_buoc_nhay(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Cac phien co |loi suat dong_dc so phien co gia lien truoc| > nguong_nhay_gia."""
        theo_ngay = bang.sort_values(["ma_ck", "ngay"])
        nhom = theo_ngay.groupby("ma_ck")
        truoc = nhom["dong_dc"].shift()
        ngay_truoc = nhom["ngay"].shift()
        loi_suat = theo_ngay["dong_dc"] / truoc - 1
        nhay = loi_suat.abs() > self._kt["nguong_nhay_gia"]  # NaN (phien dau) -> False
        lich = pd.DatetimeIndex(bang["ngay"].unique()).sort_values().to_numpy()
        ra = theo_ngay.loc[nhay, ["ma_ck", "ngay", "dong_dc", "nguon", "lap_tu_nguon_phu"]]
        ra = ra.assign(ngay_truoc=ngay_truoc[nhay], dong_dc_truoc=truoc[nhay],
                       loi_suat=loi_suat[nhay])
        # so phien cua lich chung giua hai ngay: > 1 la loi suat noi qua phien mat
        ra["so_phien_cach"] = (np.searchsorted(lich, ra["ngay"].to_numpy())
                               - np.searchsorted(lich, ra["ngay_truoc"].to_numpy()))
        return ra[COT_BUOC_NHAY].reset_index(drop=True)

    def _ghi_kiem_tra_hop_le(self, bang: pd.DataFrame) -> None:
        cao_duoi_thap = int((bang["cao"] < bang["thap"]).sum())
        tren = bang[["mo", "dong_dc"]].max(axis=1)
        duoi = bang[["mo", "dong_dc"]].min(axis=1)
        lech = (bang["cao"] < tren) | (bang["thap"] > duoi)
        # lech lon: cao/thap lech mo/dong qua kiem_tra.dung_sai_cao_thap; con lai la sai so
        # lam tron gia dieu chinh
        dung_sai = self._kt["dung_sai_cao_thap"]
        lech_lon = (tren / bang["cao"] - 1 > dung_sai) | (1 - duoi / bang["thap"] > dung_sai)
        gia_khong_duong = int((bang[["mo", "cao", "thap", "dong_dc"]] <= 0).any(axis=1).sum())
        self._buoc_nhay = self._tim_buoc_nhay(bang)
        nhay = self._buoc_nhay
        lien_ke = int((nhay["so_phien_cach"] == 1).sum())
        mat = self.phien_mat_theo_ma(bang)
        logger.info("hop le (chi danh dau): cao<thap=%d, cao/thap lech mo-dong=%d (lech > %.1f%%: "
                    "%d), gia<=0=%d", cao_duoi_thap, int(lech.sum()), dung_sai * 100,
                    int((lech & lech_lon).sum()), gia_khong_duong)
        logger.info("nhay gia > %.1f%% (chi danh dau, danh sach o BoLamSach.buoc_nhay): %d lan "
                    "o %d ma; %d lan giua hai phien lien ke, %d lan noi qua phien mat; %s",
                    self._kt["nguong_nhay_gia"] * 100, len(nhay), nhay["ma_ck"].nunique(),
                    lien_ke, len(nhay) - lien_ke,
                    nhay.assign(ngay=nhay["ngay"].dt.strftime("%Y-%m-%d"))
                    [["ma_ck", "ngay"]].values.tolist()[:10])
        logger.info("phien mat con lai (khong lap duoc, giu nguyen): %d phien o %d ma %s",
                    int(mat.sum()), len(mat), mat.head(10).to_dict())


def lam_sach(df: pd.DataFrame, cau_hinh: CauHinh | None = None) -> pd.DataFrame:
    """Lam sach bang da ghep.

    Tham so:
        df: bang do nap_du_lieu tra ve; khong bi sua.
        cau_hinh: cau hinh dang chay; None thi doc tep mac dinh.

    Tra ve:
        Bang moi da sach.

    Ngoai le:
        BangRongError: khi df rong.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanNaError: khi mot cot khong duoc rong lai toan gia tri thieu.
        DanhMucLaError: khi co gia tri danh muc chua co trong anh xa.
        DonViGiaError: khi gia hai nguon lech ca bac don vi.
    """
    return BoLamSach(_cau_hinh_hoac_mac_dinh(cau_hinh)).chay(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame,
                      cau_hinh: CauHinh | None = None) -> dict[str, int]:
    """Dem khuyet tat da xu ly giua bang truoc va sau lam sach.

    Tham so:
        truoc: bang truoc lam sach.
        sau: bang sau lam sach.
        cau_hinh: cau hinh da dung de lam sach; None thi doc tep mac dinh.

    Tra ve:
        Tu dien dung 4 khoa gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa.

    Ngoai le:
        BangRongError: khi truoc rong, hoac sau khong phai ket qua lam sach cua truoc.
    """
    return ThongKeLamSach.tu_hai_bang(truoc, sau, cau_hinh).thanh_dict()
