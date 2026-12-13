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
class ThongKeLamSach:
    """Bon bo dem khuyet tat da xu ly, cong don qua cac buoc.
    Tham so:
        **dem: gia tri ban dau cho tung khoa trong KHOA, mac dinh 0.
    """
    KHOA = ("gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa")
    def __init__(self, **dem: int) -> None:
        self._dem = {k: int(dem.get(k, 0)) for k in self.KHOA}
    def __add__(self, khac: "ThongKeLamSach") -> "ThongKeLamSach":
        return ThongKeLamSach(**{k: self._dem[k] + khac._dem[k] for k in self.KHOA})
    def __getitem__(self, khoa: str) -> int:
        return self._dem[khoa]
    def thanh_dict(self) -> dict[str, int]:
        """Tra dung 4 khoa, gia tri kieu int cua Python (json.dump duoc).
        Tra ve:
            Tu dien bon khoa.
        """
        return dict(self._dem)
    @classmethod
    def tu_hai_bang(cls, truoc: pd.DataFrame, sau: pd.DataFrame) -> "ThongKeLamSach":
        """Dem so o hoac so dong da xu ly cho tung loai khuyet tat.
<<<<<<< HEAD
        Tham so:
            truoc: bang truoc lam sach.
            sau: bang sau lam sach.
        Tra ve:
            ThongKeLamSach cua phep lam sach bien truoc thanh sau.
        Ngoai le:
            BangRongError: khi lam sach lai truoc khong ra dung so dong cua sau.
        """
        # TODO (TV2): tu quyet quy tac dem - xem cuoi muc 10
        raise NotImplementedError
=======

        Tham so:
            truoc: bang truoc lam sach.
            sau: bang sau lam sach.

        Tra ve:
            ThongKeLamSach cua phep lam sach bien truoc thanh sau.

        Ngoai le:
            BangRongError: khi lam sach lai truoc khong ra dung so dong cua sau.
        """
        bo = BoLamSach(CauHinh.mac_dinh())
        lam_lai = bo.chay(truoc)  # chay tren bang THO de dem; bo.chay khong sua truoc
        if len(lam_lai) != len(sau):
            raise BangRongError(
                f"thong ke lam sach: lam sach lai truoc ra {len(lam_lai)} dong, "
                f"khac {len(sau)} dong cua sau")
        return bo.thong_ke




>>>>>>> 2d19c6dd3d0a40be815a8fd34e0f84d6f66eb516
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
    @property
    def thong_ke(self) -> ThongKeLamSach:
        """Thong ke cua lan chay gan nhat."""
        return self._thong_ke
<<<<<<< HEAD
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
        for buoc in (self._doi_kieu, self._chuan_hoa_danh_muc, self._bo_trung,
                     self._xu_ly_thieu):
            so_vao = len(bang)
            bang, dem = buoc(bang)
            self._thong_ke = self._thong_ke + dem
            logger.info("%s: vao %d, ra %d, %s", buoc.__name__, so_vao, len(bang),
                        dem.thanh_dict())
        self._ghi_kiem_tra_hop_le(bang)
        return bang.sort_values(["ma_ck", "ngay"]).reset_index(drop=True)
=======
>>>>>>> 2d19c6dd3d0a40be815a8fd34e0f84d6f66eb516
    def _doi_kieu(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, ThongKeLamSach]:
        chi_tiet: dict[str, int] = {}                     # so o kieu sai theo cot, de ghi log
        bang_tho = not pd.api.types.is_numeric_dtype(bang["dong_dc"])
        for cot in COT_SO:
            goc = bang[cot]
            if pd.api.types.is_numeric_dtype(goc):        # bang da sach dua vao lai
                continue
            so = pd.to_numeric(goc, errors="coerce").astype("float64")
            chi_tiet[cot] = int((goc.notna() & so.isna()).sum())   # co gia tri, khong phai so
            # sua duoc: "393,742,730" -> 393742730; con lai ("abc") thanh NaN
            sua = pd.to_numeric(goc.astype("string").str.replace(",", "", regex=False),
                                errors="coerce").astype("float64")
            bang[cot] = so.fillna(sua)
        if bang_tho:                                       # chi doi don vi mot lan
            for nguon, nhom in bang.groupby("nguon").groups.items():
                he_so = self._muc_nguon(nguon)["he_so_don_vi"]
                if he_so != 1:
                    bang.loc[nhom, COT_GIA_TIEN] = bang.loc[nhom, COT_GIA_TIEN] * he_so
        if not pd.api.types.is_datetime64_any_dtype(bang["ngay"]):
            chuoi = bang["ngay"].astype("string").str.strip()
            # Ngay khong o dang ISO YYYY-MM-DD la kieu sai: so nguyen 20261030 cua CafeF,
            # hoac o hong nhu "30/10/2026". Moi nguon doc theo dinh dang rieng.
            dung_iso = chuoi.str.fullmatch(MAU_NGAY_ISO).fillna(False).astype(bool)
            chi_tiet["ngay"] = int((chuoi.notna() & ~dung_iso).sum())
            ngay = pd.Series(pd.NaT, index=bang.index, dtype="datetime64[ns]")
            for nguon, nhom in bang.groupby("nguon").groups.items():
                ngay.loc[nhom] = pd.to_datetime(chuoi.loc[nhom],
                                                format=self._muc_nguon(nguon)["dinh_dang_ngay"],
                                                errors="coerce")
            bang["ngay"] = ngay
        for cot in self._cfg["cot_khong_duoc_rong"]:
            if bang[cot].isna().all():
                raise CotToanNaError(f"lam sach: cot '{cot}' toan gia tri thieu")
        self._kiem_bien_do(bang)
        logger.info("kieu sai theo cot: %s", {k: v for k, v in chi_tiet.items() if v})
        return bang, ThongKeLamSach(kieu_sai=sum(chi_tiet.values()))
    def _muc_nguon(self, nguon: str) -> dict:
        muc = self._cfg["nguon_gia"].get(nguon)
        if not isinstance(muc, dict):
            raise CauHinhError(f"cau hinh nguon_gia khong co muc cho nguon '{nguon}'")
        return muc
    def _chuan_hoa_danh_muc(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, ThongKeLamSach]:
        so_doi = 0
        nhan_da_doi: dict[str, list[str]] = {}            # nhan goc da doi, de ghi log
        for cot, anh_xa in self._cfg["chuan_hoa_danh_muc"].items():
            if cot not in bang.columns or not anh_xa:
                continue
            goc = bang[cot].astype("string").str.strip()
            # gia tri da chuan (hoac nhan "chua phan loai") giu nguyen: chay lai van ra cung ket qua
            da_chuan = goc.isin(set(anh_xa.values()) | {self._cfg["nhan_chua_phan_loai"]})
            moi = goc.map(anh_xa).where(~da_chuan, goc)
            la = goc[goc.notna() & moi.isna()].unique()
            if len(la):
                raise DanhMucLaError(f"lam sach: cot '{cot}' co gia tri chua anh xa {list(la)}")
            doi = (goc != moi).fillna(False).astype(bool)
            so_doi += int(doi.sum())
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
        trai = ung_vien.rename_axis("_chi_so").reset_index().sort_values("ngay")
        gan_nhat = pd.merge_asof(trai, cap[["ma_ck", "ngay", "ty_so"]], on="ngay",
                                 by="ma_ck", direction="backward")
        khop = (gan_nhat["ty_so"] - 1).abs() <= self._kt["dung_sai_lech_gia"]
        return pd.Series(khop.to_numpy(), index=gan_nhat["_chi_so"].to_numpy())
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
        # Cung (ma_ck, ngay): uu tien dong co gia, roi nguon dung truoc trong uu_tien,
        # roi lan tai moi nhat. Dong ngay rong (NaT) khong coi la trung: buoc sau xu ly.
        bang = bang.assign(_thieu=bang["dong_dc"].isna(),
                           _hang=bang["nguon"].map({t: i for i, t in enumerate(uu_tien)}))
        bang = bang.sort_values(["ma_ck", "ngay", "_thieu", "_hang", "ngay_tai"],
                                ascending=[True, True, True, True, False], kind="stable")
        trung = bang.duplicated(["ma_ck", "ngay"], keep="first") & bang["ngay"].notna()
        bang = bang.loc[~trung].drop(columns=["_thieu", "_hang"])
        # Dong nguon phu con lai = phien nguon chinh khong co: lap neu cung co so dieu chinh
        ung_vien = ((bang["nguon"] != chinh) & bang["ngay"].notna()
                    & ~bang["lap_tu_nguon_phu"].astype(bool))
        nhan = self._chap_nhan_lap(bang.loc[ung_vien, ["ma_ck", "ngay"]], cap)
        bang.loc[nhan.index[nhan.to_numpy()], "lap_tu_nguon_phu"] = True
        tu_choi = nhan.index[~nhan.to_numpy()]
        logger.info("lap phien tu nguon phu: nhan %d, tu choi %d (lech co so dieu chinh) %s",
                    int(nhan.sum()), len(tu_choi),
                    bang.loc[tu_choi, "ma_ck"].value_counts().head(10).to_dict())
        bang = bang.drop(index=tu_choi)
        return bang, ThongKeLamSach(ban_ghi_trung=int(trung.sum()),
                                    gia_tri_thieu=int(nhan.sum()))
    def _xu_ly_thieu(self, bang: pd.DataFrame) -> tuple[pd.DataFrame, ThongKeLamSach]:
        thieu_gia = bang["dong_dc"].isna() | bang["ngay"].isna()
        bang = bang.loc[~thieu_gia].copy()
        thieu_nganh = bang["nganh"].isna()
        bang["nganh"] = bang["nganh"].fillna(self._cfg["nhan_chua_phan_loai"])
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
        ky_vong = (np.searchsorted(lich, khung["max"].to_numpy(), side="right")
                   - np.searchsorted(lich, khung["min"].to_numpy(), side="left"))
        mat = pd.Series(ky_vong - khung["count"].to_numpy(), index=khung.index)
        return mat[mat > 0].sort_values(ascending=False)
    def _kiem_bien_do(self, bang: pd.DataFrame) -> None:
        # Chi nguon co gia chua dieu chinh va gia tran/san (VNDirect) moi kiem duoc
        co = bang[["dong", "gia_tran", "gia_san"]].notna().all(axis=1)
        vuot = co & ((bang["dong"] > bang["gia_tran"]) | (bang["dong"] < bang["gia_san"]))
        logger.info("bien do (chi danh dau): kiem %d dong, %d dong ngoai [san, tran] %s",
                    int(co.sum()), int(vuot.sum()),
                    bang.loc[vuot, "ma_ck"].value_counts().head(10).to_dict())
    def _ghi_kiem_tra_hop_le(self, bang: pd.DataFrame) -> None:
        cao_duoi_thap = int((bang["cao"] < bang["thap"]).sum())
        lech_khung = int(((bang["cao"] < bang[["mo", "dong_dc"]].max(axis=1)) |
                          (bang["thap"] > bang[["mo", "dong_dc"]].min(axis=1))).sum())
        gia_khong_duong = int((bang[["mo", "cao", "thap", "dong_dc"]] <= 0).any(axis=1).sum())
        theo_ngay = bang.sort_values(["ma_ck", "ngay"])
        thay_doi = theo_ngay.groupby("ma_ck")["dong_dc"].pct_change(fill_method=None)
        nhay = theo_ngay.loc[thay_doi.abs() > self._kt["nguong_nhay_gia"], ["ma_ck", "ngay"]]
        mat = self.phien_mat_theo_ma(bang)
        logger.info("hop le (chi danh dau): cao<thap=%d, cao/thap lech mo-dong=%d, gia<=0=%d, "
                    "nhay gia > %.0f%%=%d %s", cao_duoi_thap, lech_khung, gia_khong_duong,
                    self._kt["nguong_nhay_gia"] * 100, len(nhay),
                    nhay.assign(ngay=nhay["ngay"].dt.strftime("%Y-%m-%d")).values.tolist()[:10])
        logger.info("phien mat con lai (khong lap duoc, giu nguyen): %d phien o %d ma %s",
                    int(mat.sum()), len(mat), mat.head(10).to_dict())
<<<<<<< HEAD
def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang da ghep.
    Tham so:
        df: bang do nap_du_lieu tra ve; khong bi sua.
    Tra ve:
        Bang moi da sach.
    Ngoai le:
        BangRongError, ThieuCotError, CotToanNaError, DanhMucLaError, DonViGiaError.
    """
    return BoLamSach(CauHinh.mac_dinh()).chay(df)
def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem khuyet tat da xu ly giua bang truoc va sau lam sach.
    Tham so:
        truoc: bang truoc lam sach.
        sau: bang sau lam sach.
    Tra ve:
        Tu dien dung 4 khoa gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa.
    """
    return ThongKeLamSach.tu_hai_bang(truoc, sau).thanh_dict()
=======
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
        for buoc in (self._doi_kieu, self._chuan_hoa_danh_muc, self._bo_trung,
                     self._xu_ly_thieu):
            so_vao = len(bang)
            bang, dem = buoc(bang)
            self._thong_ke = self._thong_ke + dem
            logger.info("%s: vao %d, ra %d, %s", buoc.__name__, so_vao, len(bang),
                        dem.thanh_dict())
        self._ghi_kiem_tra_hop_le(bang)
        return bang.sort_values(["ma_ck", "ngay"]).reset_index(drop=True)
>>>>>>> 2d19c6dd3d0a40be815a8fd34e0f84d6f66eb516
