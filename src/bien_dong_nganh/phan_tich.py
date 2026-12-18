"""Chi bao theo tung ma va tong hop theo nganh."""

import copy
import logging
from collections.abc import Callable
from typing import TypeVar

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, ChiBao, CotToanNaError, ThieuCotError, kiem_tra_cot

logger = logging.getLogger(__name__)

T = TypeVar("T")


class LoiSuatNgay(ChiBao):
    """Loi suat so voi lan co gia truoc cua cung ma.

    tinh() chi thay chuoi gia, khong thay ngay: ma mat phien thi loi suat noi qua khoang
    trong la loi suat nhieu ngay. PhanTichNganh dung bo_qua_phien_mat() dat NaN cho cac
    loi suat do (khoa phan_tich.bo_loi_suat_qua_phien_mat) truoc khi tinh do lech chuan.
    """

    @property
    def ten_cot(self) -> str:
        """Ten cot ket qua: loi_suat."""
        return "loi_suat"

    def tinh(self, gia: pd.Series) -> pd.Series:
        """Tinh loi suat ngay.

        Tham so:
            gia: gia dong cua dieu chinh cua mot ma, theo thu tu thoi gian.

        Tra ve:
            gia / gia phien truoc - 1; phien dau la NaN.
        """
        return gia / gia.shift(1) - 1

    @staticmethod
    def so_phien_cach(ngay: pd.Series, ma: pd.Series,
                      lich_phien: pd.DatetimeIndex) -> pd.Series:
        """So phien cua lich tu lan co gia truoc cua cung ma den dong nay.

        Tham so:
            ngay: ngay cua tung dong, da sap theo (ma, ngay).
            ma: ma cua tung dong, cung chi so voi ngay.
            lich_phien: lich phien giao dich tang dan, phai chua moi ngay trong `ngay`.

        Tra ve:
            1 la hai phien lien ke; k > 1 la mat k - 1 phien o giua; dong dau moi ma la NaN.
        """
        vi_tri = pd.Series(lich_phien.searchsorted(ngay.to_numpy()), index=ngay.index)
        return vi_tri.groupby(ma).diff()

    @classmethod
    def bo_qua_phien_mat(cls, loi_suat: pd.Series, ngay: pd.Series, ma: pd.Series,
                         lich_phien: pd.DatetimeIndex) -> pd.Series:
        """Dat NaN cho loi suat noi hai lan co gia cach nhau hon mot phien cua lich.

        Tham so:
            loi_suat: loi suat tu tinh(), cung chi so voi ngay va ma.
            ngay, ma, lich_phien: nhu so_phien_cach.

        Tra ve:
            Chuoi loi suat moi; loi suat qua khoang trong la NaN, con lai giu nguyen.
        """
        return loi_suat.mask(cls.so_phien_cach(ngay, ma, lich_phien) > 1)


class Rsi(ChiBao):
    """RSI theo trung binh truot Wilder (alpha = 1 / chu_ky).

    Tinh tren chuoi gia lien tiep cua ma: buoc gia qua phien mat van tinh la mot buoc
    (khong bi bo nhu loi suat dung cho do lech chuan).

    Tham so:
        chu_ky: so phien, thuong la 14.
    """

    def __init__(self, chu_ky: int) -> None:
        self._chu_ky = chu_ky

    @property
    def ten_cot(self) -> str:
        """Ten cot ket qua, vd rsi_14."""
        return f"rsi_{self._chu_ky}"

    def _wilder(self, x: pd.Series) -> pd.Series:
        """Trung binh Wilder: gia tri dau = trung binh cong n phien dau, sau do
        moi phien giu (n-1)/n gia tri cu va cong 1/n gia tri moi."""
        n = self._chu_ky
        hat_giong = x.copy()
        hat_giong.iloc[:n + 1] = np.nan
        if len(x) > n:
            hat_giong.iloc[n] = x.iloc[1:n + 1].mean()  # x.iloc[0] la NaN (diff)
        return hat_giong.ewm(alpha=1 / n, adjust=False).mean()

    def tinh(self, gia: pd.Series) -> pd.Series:
        """Tinh RSI.

        Tham so:
            gia: gia dong cua dieu chinh cua mot ma, theo thu tu thoi gian.

        Tra ve:
            RSI tu 0 den 100; chu_ky phien dau la NaN.
        """
        delta = gia.diff()
        tb_tang = self._wilder(delta.clip(lower=0))
        tb_giam = self._wilder(-delta.clip(upper=0))
        return 100 - 100 / (1 + tb_tang / tb_giam)


class BienDongTruot(ChiBao):
    """Do bien dong nam hoa (%/nam) cua loi suat ngay trong cua so n phien gan nhat.

    Dung loi suat tinh thang tu chuoi gia, KHONG bo loi suat qua phien mat: mot NaN trong
    cua so lam mat ca cua so (n phien). Chi dung cho hinh H4; xep hang nganh dung
    PhanTichNganh.bien_dong_theo_ma, co bo loi suat qua phien mat.

    Tham so:
        cua_so: so loi suat trong cua so, vd 60.
        so_phien_nam: so phien mot nam, dung de nam hoa.
    """

    def __init__(self, cua_so: int, so_phien_nam: int) -> None:
        self._cua_so = cua_so
        self._he_so = np.sqrt(so_phien_nam) * 100

    @property
    def ten_cot(self) -> str:
        """Ten cot ket qua, vd bien_dong_60."""
        return f"bien_dong_{self._cua_so}"

    def tinh(self, gia: pd.Series) -> pd.Series:
        """Tinh do lech chuan truot cua loi suat ngay, da nam hoa.

        Tham so:
            gia: gia dong cua dieu chinh cua mot ma, theo thu tu thoi gian.

        Tra ve:
            Do bien dong truot, don vi %/nam; cua_so phien dau la NaN.
        """
        return LoiSuatNgay().tinh(gia).rolling(self._cua_so).std() * self._he_so


def _dau_hieu(cb: ChiBao) -> tuple:
    """Loai va tham so cua mot chi bao: hai chi bao cung dau hieu cho cung mot cot."""
    return type(cb).__name__, tuple(sorted(vars(cb).items()))


class PhanTichNganh:
    """Them chi bao theo tung ma, gan giai doan, roi tong hop theo nganh.

    Loi suat dung cho do lech chuan va thong ke (cot loi_suat) bo cac loi suat noi qua
    phien mat khi phan_tich.bo_loi_suat_qua_phien_mat (mac dinh True); lich phien la tap
    ngay co giao dich cua ca bang df. RSI va bien dong truot van tinh tren chuoi gia.

    Bo dem: ket qua trung gian (ma du thanh khoan, bang loc, bien dong theo ma, ...) duoc
    nho trong self._bo_dem theo (ten phep tinh, giai doan), vi bang_xep_hang, tra_loi va
    cac hinh goi lai cung phep tinh. _bang khong doi sau khi dung doi tuong nen khong can
    xoa bo dem; doi cau hinh thi goi voi_cau_hinh() de co doi tuong moi voi bo dem moi.
    Ham cong khai tra ban sao (.copy() hoac frozenset): nguoi goi sua ket qua khong lam
    hong bo dem.

    Tham so:
        df: bang da lam sach.
        chi_bao: cac chi bao can tinh, phai co LoiSuatNgay.
        cau_hinh: cung cap giai doan, nguong RSI, nguong thanh khoan, so phien mot nam,
            so ma va so phien toi thieu.

    Ngoai le:
        BangRongError: khi df rong.
        ThieuCotError: khi df thieu cot can cho phan tich.
        CotToanNaError: khi cot gia dong cua toan gia tri thieu.
    """

    def __init__(self, df: pd.DataFrame, chi_bao: list[ChiBao], cau_hinh: CauHinh) -> None:
        if df.empty:
            raise BangRongError("phan tich: bang rong")
        kiem_tra_cot(df, ["ma_ck", "ngay", "dong_dc", "khoi_luong", "nganh"], "phan tich")
        if df["dong_dc"].isna().all():
            raise CotToanNaError("phan tich: cot 'dong_dc' toan gia tri thieu")
        # Tinh chi bao cho MOI ma (ke ca ma loai tru): chi bao tinh rieng tung ma nen loai
        # tru sau cung cho ket qua nhu loai tru truoc, va voi_cau_hinh doi duoc ma_loai_tru.
        bang = df.sort_values(["ma_ck", "ngay"]).copy()
        for cb in chi_bao:
            bang[cb.ten_cot] = bang.groupby("ma_ck")["dong_dc"].transform(cb.tinh)
        self._chi_bao_da_tinh = {cb.ten_cot: _dau_hieu(cb) for cb in chi_bao}
        lich_phien = pd.DatetimeIndex(np.sort(bang["ngay"].unique()))
        qua_phien_mat = LoiSuatNgay.so_phien_cach(bang["ngay"], bang["ma_ck"], lich_phien) > 1
        self._dat_bang(bang, qua_phien_mat, cau_hinh)

    def _dat_bang(self, day_du: pd.DataFrame, qua_phien_mat: pd.Series,
                  cau_hinh: CauHinh) -> None:
        """Gan cau hinh, xoa bo dem va dung _bang tu bang chi bao day du.

        Tham so:
            day_du: moi ma, da sap theo (ma, ngay), da co cot chi bao; khong sua tai cho.
            qua_phien_mat: True o dong co loi suat noi qua phien mat, cung chi so day_du.
            cau_hinh: cau hinh ap dung.
        """
        self._cfg = cau_hinh
        self._pt = cau_hinh["phan_tich"]
        self._day_du = day_du
        self._qua_phien_mat = qua_phien_mat
        self._bo_dem: dict[tuple, object] = {}
        loai_tru = set(self._pt["ma_loai_tru"])
        bang = day_du[~day_du["ma_ck"].isin(loai_tru)].copy()
        if self._pt.get("bo_loi_suat_qua_phien_mat", True) and "loi_suat" in bang:
            bo = qua_phien_mat.reindex(bang.index) & bang["loi_suat"].notna()
            bang["loi_suat"] = bang["loi_suat"].mask(bo)
            logger.info("phan tich: bo %d loi suat noi qua phien mat (%d ma)", int(bo.sum()),
                        bang.loc[bo, "ma_ck"].nunique())
        bang["giai_doan"] = self._gan_giai_doan(bang["ngay"])
        self._bang = bang
        logger.info("phan tich: loai tru %s; so dong theo giai doan %s", sorted(loai_tru),
                    self._bang["giai_doan"].value_counts(dropna=False).to_dict())

    @staticmethod
    def _chi_bao_chuan(cau_hinh: CauHinh) -> list[ChiBao]:
        """Ba chi bao chuan (loi suat, RSI, bien dong truot) theo cau hinh."""
        pt = cau_hinh["phan_tich"]
        return [LoiSuatNgay(), Rsi(pt["chu_ky_rsi"]),
                BienDongTruot(pt["cua_so_truot"], pt["so_phien_nam"])]

    @classmethod
    def mac_dinh(cls, df: pd.DataFrame) -> "PhanTichNganh":
        """Tao voi cau hinh mac dinh.

        Tham so:
            df: bang da lam sach.

        Tra ve:
            PhanTichNganh da tinh ba chi bao chuan.
        """
        return cls.tu_cau_hinh(df, CauHinh.mac_dinh())

    @classmethod
    def tu_cau_hinh(cls, df: pd.DataFrame, cau_hinh: CauHinh) -> "PhanTichNganh":
        """Tao voi ba chi bao chuan, chu ky va cua so lay tu cau hinh.

        Tham so:
            df: bang da lam sach.
            cau_hinh: cau hinh chuong trinh.

        Tra ve:
            PhanTichNganh da tinh loi suat, RSI va bien dong truot.
        """
        return cls(df, cls._chi_bao_chuan(cau_hinh), cau_hinh)

    def voi_cau_hinh(self, cau_hinh: CauHinh) -> "PhanTichNganh":
        """Doi tuong moi cho mot cau hinh khac, dung lai cac cot chi bao da tinh.

        Chi tinh them chi bao chuan nao chua co hoac doi tham so (vd rsi_21 khi doi
        chu_ky_rsi). Doi ma_loai_tru, giai doan, nguong, so ma, so phien hay
        bo_loi_suat_qua_phien_mat chi loc lai bang. Ket qua giong het
        PhanTichNganh.tu_cau_hinh(df, cau_hinh).

        Tham so:
            cau_hinh: cau hinh moi, thuong tu CauHinh.voi_phan_tich.

        Tra ve:
            PhanTichNganh moi, bo dem rieng; doi tuong hien tai khong doi.
        """
        day_du, da_tinh = self._day_du, dict(self._chi_bao_da_tinh)
        cot_moi = {}
        for cb in self._chi_bao_chuan(cau_hinh):
            if da_tinh.get(cb.ten_cot) != _dau_hieu(cb):
                cot_moi[cb.ten_cot] = day_du.groupby("ma_ck")["dong_dc"].transform(cb.tinh)
                da_tinh[cb.ten_cot] = _dau_hieu(cb)
        if cot_moi:
            day_du = day_du.assign(**cot_moi)  # bang moi, ban cu van dung chung khong doi
        moi = copy.copy(self)  # ban sao nong; _dat_bang gan lai moi thuoc tinh con lai
        moi._chi_bao_da_tinh = da_tinh
        moi._dat_bang(day_du, self._qua_phien_mat, cau_hinh)
        return moi

    def _nho(self, khoa: tuple, tinh: Callable[[], T]) -> T:
        """Ket qua da nho theo khoa; chua co thi tinh roi nho. Ket qua dung chung, khong sua."""
        if khoa not in self._bo_dem:
            self._bo_dem[khoa] = tinh()
        return self._bo_dem[khoa]  # type: ignore[return-value]

    @property
    def giai_doan_do_bien_dong(self) -> list[str]:
        """Ten cac giai doan du dai de tinh do lech chuan (moi giai doan tru giai doan soc)."""
        ket_qua = []
        for ten, _tu, _den in self._pt["giai_doan"]:  # moi giai doan la [ten, tu, den]
            if ten != self._pt["giai_doan_soc"]:
                ket_qua.append(ten)
        return ket_qua

    @property
    def khoang_soc(self) -> tuple[pd.Timestamp, pd.Timestamp]:
        """Ngay dau va ngay cuoi cua giai doan soc, lay tu cau hinh."""
        ten = self._pt["giai_doan_soc"]
        _, tu, den = next(g for g in self._pt["giai_doan"] if g[0] == ten)
        return pd.Timestamp(tu), pd.Timestamp(den)

    def _gan_giai_doan(self, ngay: pd.Series) -> pd.Series:
        nhan = pd.Series(pd.NA, index=ngay.index, dtype="string")
        for ten, tu, den in self._pt["giai_doan"]:
            nhan[ngay.between(pd.Timestamp(tu), pd.Timestamp(den))] = ten
        return nhan

    def _trong_giai_doan(self, giai_doan: str | None) -> pd.DataFrame:
        """Dong cua giai doan (None: ca ky). Bang dung chung voi bo dem: khong sua tai cho."""
        if giai_doan is None:
            return self._bang
        return self._nho(("trong_giai_doan", giai_doan),
                         lambda: self._bang[self._bang["giai_doan"] == giai_doan])

    def ma_thanh_khoan(self, giai_doan: str | None = None) -> frozenset[str]:
        """Ma co khoi luong khop lenh > 0 o du ty le phien cua giai doan.

        Phien mat (ma khong co dong) va phien khoi luong 0 deu tinh la khong giao dich.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Tap ma du thanh khoan (frozenset: khong sua duoc, an toan khi nho).
        """
        return self._nho(("ma_thanh_khoan", giai_doan),
                         lambda: self._tinh_ma_thanh_khoan(giai_doan))

    def _tinh_ma_thanh_khoan(self, giai_doan: str | None) -> frozenset[str]:
        con = self._trong_giai_doan(giai_doan)
        so_phien = con["ngay"].nunique()  # lich phien chung cua giai doan
        co_khop_lenh = con[con["khoi_luong"] > 0]
        co_gd = co_khop_lenh.groupby("ma_ck")["ngay"].nunique()  # so phien co GD moi ma
        nguong = self._pt["ty_le_phien_co_giao_dich_toi_thieu"] * so_phien
        du = co_gd[co_gd >= nguong].index
        logger.info("giai doan %s: %d/%d ma du thanh khoan", giai_doan, len(du),
                    con["ma_ck"].nunique())
        return frozenset(du)

    def _loc_xep_hang(self, giai_doan: str | None) -> pd.DataFrame:
        """Dong cua giai doan (None: ca ky) thuoc ma du thanh khoan va du so phien trong
        giai doan do, nganh da phan loai va du so ma. Dung chung voi bo dem: khong sua."""
        return self._nho(("loc_xep_hang", giai_doan),
                         lambda: self._tinh_loc_xep_hang(giai_doan))

    def _tinh_loc_xep_hang(self, giai_doan: str | None) -> pd.DataFrame:
        con = self._trong_giai_doan(giai_doan)
        con = con[con["ma_ck"].isin(self.ma_thanh_khoan(giai_doan))]
        so_phien = con.groupby("ma_ck")["loi_suat"].count()
        ma_du = so_phien[so_phien >= self._pt["so_phien_toi_thieu"]].index
        con = con[con["ma_ck"].isin(ma_du) & (con["nganh"] != self._cfg["nhan_chua_phan_loai"])]
        so_ma = con.groupby("nganh")["ma_ck"].nunique()
        return con[con["nganh"].isin(so_ma[so_ma >= self._pt["so_ma_toi_thieu"]].index)]

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Thong ke mo ta loi suat ngay theo cac cot nhom, tren toan bang da lam sach.

        Loi suat noi qua phien mat da bo (neu bat bo_loi_suat_qua_phien_mat).

        Tham so:
            theo: danh sach ten cot dung de nhom; co the dung cot giai_doan.

        Tra ve:
            Moi dong mot nhom: so_phien, trung_binh, trung_vi, do_lech_chuan, phan vi 25/75.

        Ngoai le:
            ThieuCotError: khi `theo` rong hoac co cot khong nam trong bang.
        """
        if not theo:
            raise ThieuCotError("tong hop: danh sach cot nhom rong, can it nhat mot cot")
        kiem_tra_cot(self._bang, theo, "tong hop")

        def phan_vi_25(s: pd.Series) -> float:
            return s.quantile(0.25)

        def phan_vi_75(s: pd.Series) -> float:
            return s.quantile(0.75)

        nhom = self._bang.groupby(theo)["loi_suat"]
        # agg co ten: ten doi so -> ten cot ket qua
        bang = nhom.agg(so_phien="count", trung_binh="mean", trung_vi="median",
                        do_lech_chuan="std", phan_vi_25=phan_vi_25, phan_vi_75=phan_vi_75)
        return bang.reset_index()

    def _bien_dong_theo_ma(self, giai_doan: str | None) -> pd.DataFrame:
        """Nhu bien_dong_theo_ma nhung tra bang trong bo dem: khong sua tai cho."""
        def tinh() -> pd.DataFrame:
            he_so = np.sqrt(self._pt["so_phien_nam"]) * 100
            bang = self._loc_xep_hang(giai_doan)
            do_lech = bang.groupby(["nganh", "ma_ck"])["loi_suat"].std()  # chi so 2 cap
            nam_hoa = (do_lech * he_so).rename("bien_dong_pct_nam")
            return nam_hoa.reset_index()  # chi so 2 cap -> 2 cot nganh, ma_ck
        return self._nho(("bien_dong_theo_ma", giai_doan), tinh)

    def bien_dong_theo_ma(self, giai_doan: str | None = None) -> pd.DataFrame:
        """Do bien dong nam hoa (%) cua tung ma duoc xep hang, kem nganh.

        Do lech chuan cua loi suat ngay (da bo loi suat noi qua phien mat neu bat
        bo_loi_suat_qua_phien_mat) nhan can so_phien_nam.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Bang moi (ban sao) cot nganh, ma_ck, bien_dong_pct_nam.
        """
        return self._bien_dong_theo_ma(giai_doan).copy()

    def bien_dong_theo_nganh(self, giai_doan: str | None = None) -> pd.Series:
        """Trung vi do bien dong cac ma trong nganh, giam dan.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Chuoi theo nganh, don vi %/nam.
        """
        theo_ma = self._bien_dong_theo_ma(giai_doan)
        return (theo_ma.groupby("nganh")["bien_dong_pct_nam"].median()
                .sort_values(ascending=False))

    def bien_dong_theo_giai_doan(self) -> pd.DataFrame:
        """Bang cheo: moi dong mot nganh, moi cot mot giai doan do bien dong (%/nam).

        Tra ve:
            Bang; o trong la nganh khong du ma trong giai doan do.
        """
        cot = {gd: self.bien_dong_theo_nganh(gd) for gd in self.giai_doan_do_bien_dong}
        return pd.DataFrame(cot)

    def giam_khi_soc(self) -> pd.Series:
        """Loi suat tich luy (%) qua giai doan soc, trung vi cac ma trong nganh, tang dan.

        Moi ma du thanh khoan trong giai doan soc: gia dong cua phien cuoi giai doan /
        gia dong cua phien cuoi truoc giai doan - 1.

        Tra ve:
            Chuoi theo nganh; nganh giam sau nhat dung dau.
        """
        return self._soc_theo_ma().groupby("nganh")["tich_luy"].median().sort_values()

    def giam_khi_soc_hai_cach(self) -> pd.DataFrame:
        """So hai cach gop muc giam khi soc: trung vi cac ma va trung binh theo von hoa.

        Von hoa = gia dong cua phien cuoi truoc soc x so co phieu luu hanh. Nguon chi co so
        co phieu HIEN TAI, nen trong so la uoc tinh, chi dung de kiem ket luan ve 2.

        Tra ve:
            Bang chi so nganh: so_ma, trung_vi_pct, theo_von_hoa_pct, ma_lon_nhat,
            ty_trong_ma_lon_nhat_pct, tich_luy_ma_lon_nhat_pct; xep theo trung vi.

        Ngoai le:
            ThieuCotError: khi bang khong co cot kl_luu_hanh.
        """
        kiem_tra_cot(self._bang, ["kl_luu_hanh"], "giam khi soc theo von hoa")
        theo_ma = self._soc_theo_ma()
        co_phieu = self._bang.groupby("ma_ck")["kl_luu_hanh"].last()
        # assign tra bang moi: khong sua bang trong bo dem
        theo_ma = theo_ma.assign(von_hoa=theo_ma["gia_truoc"] * co_phieu.reindex(theo_ma.index))
        cac_dong = {}
        for nganh, nhom in theo_ma.groupby("nganh"):
            ty_trong = nhom["von_hoa"] / nhom["von_hoa"].sum()
            lon_nhat = ty_trong.idxmax()
            cac_dong[nganh] = {"so_ma": len(nhom),
                               "trung_vi_pct": nhom["tich_luy"].median(),
                               "theo_von_hoa_pct": (ty_trong * nhom["tich_luy"]).sum(),
                               "ma_lon_nhat": lon_nhat,
                               "ty_trong_ma_lon_nhat_pct": ty_trong[lon_nhat] * 100,
                               "tich_luy_ma_lon_nhat_pct": nhom.loc[lon_nhat, "tich_luy"]}
        bang = pd.DataFrame.from_dict(cac_dong, orient="index").rename_axis("nganh")
        return bang.sort_values("trung_vi_pct")

    def _soc_theo_ma(self) -> pd.DataFrame:
        """Moi ma du thanh khoan cua nganh du ma: gia_truoc, tich_luy (%) va nganh.
        Bang dung chung voi bo dem: khong sua tai cho."""
        return self._nho(("soc_theo_ma",), self._tinh_soc_theo_ma)

    def _tinh_soc_theo_ma(self) -> pd.DataFrame:
        tu, den = self.khoang_soc
        du_thanh_khoan = self.ma_thanh_khoan(self._pt["giai_doan_soc"])
        b = self._bang[(self._bang["nganh"] != self._cfg["nhan_chua_phan_loai"])
                       & self._bang["ma_ck"].isin(du_thanh_khoan)]
        truoc = b[b["ngay"] < tu].groupby("ma_ck")["dong_dc"].last()
        cuoi = b[b["ngay"] <= den].groupby("ma_ck")["dong_dc"].last()
        nganh = b.groupby("ma_ck")["nganh"].first()
        theo_ma = pd.DataFrame({"gia_truoc": truoc, "tich_luy": (cuoi / truoc - 1) * 100,
                                "nganh": nganh}).dropna()
        so_ma = theo_ma.groupby("nganh").size()
        nganh_du_ma = so_ma[so_ma >= self._pt["so_ma_toi_thieu"]].index
        return theo_ma[theo_ma["nganh"].isin(nganh_du_ma)].copy()

    def bang_xep_hang(self) -> pd.DataFrame:
        """Bang day du cua ve 1 va ve 3: moi dong mot nganh trong mot giai doan.

        Tra ve:
            Cot giai_doan (them "ca_ky" cho toan bo du lieu), nganh, so_ma,
            bien_dong_pct_nam, ty_le_qua_mua_pct; trong giai doan xep giam theo bien dong.
        """
        cac_bang = []
        for giai_doan in [*self.giai_doan_do_bien_dong, None]:
            so_ma = self._bien_dong_theo_ma(giai_doan).groupby("nganh").size()
            bang = pd.DataFrame({"so_ma": so_ma,
                                 "bien_dong_pct_nam": self.bien_dong_theo_nganh(giai_doan),
                                 "ty_le_qua_mua_pct": self.ty_le_qua_mua(giai_doan)})
            bang = bang.rename_axis("nganh").sort_values("bien_dong_pct_nam", ascending=False)
            cac_bang.append(bang.reset_index().assign(giai_doan=giai_doan or "ca_ky"))
        cot = ["giai_doan", "nganh", "so_ma", "bien_dong_pct_nam", "ty_le_qua_mua_pct"]
        return pd.concat(cac_bang, ignore_index=True)[cot]

    def _phien_qua_mua(self, giai_doan: str | None) -> pd.DataFrame:
        """Cac phien co RSI cua ma duoc xep hang, them cot qua_mua (True: RSI vuot nguong).
        Bang dung chung voi bo dem: khong sua tai cho."""
        def tinh() -> pd.DataFrame:
            cot = f"rsi_{self._pt['chu_ky_rsi']}"
            bang = self._loc_xep_hang(giai_doan).dropna(subset=[cot])
            return bang.assign(qua_mua=bang[cot] > self._pt["nguong_rsi"])
        return self._nho(("phien_qua_mua", giai_doan), tinh)

    def ty_le_qua_mua(self, giai_doan: str | None = None) -> pd.Series:
        """Phan tram phien co RSI vuot nguong, theo nganh, giam dan.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Chuoi theo nganh, don vi %.
        """
        bang = self._phien_qua_mua(giai_doan)
        ty_le = bang.groupby("nganh")["qua_mua"].mean() * 100  # mean cua True/False = ty le
        return ty_le.sort_values(ascending=False)

    def ty_le_qua_mua_theo_thang(self, giai_doan: str | None = None) -> pd.DataFrame:
        """Nhu ty_le_qua_mua nhung tach theo thang.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Bang chi so thang (Period), moi cot mot nganh, don vi %.
        """
        bang = self._phien_qua_mua(giai_doan)
        thang = bang["ngay"].dt.to_period("M").rename("thang")
        return bang.groupby([thang, "nganh"])["qua_mua"].mean().unstack() * 100

    def ty_le_qua_mua_chung(self, giai_doan: str | None = None) -> float:
        """Phan tram phien co RSI vuot nguong, gop moi ma cua cac nganh duoc xep hang.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Ty le, don vi %.
        """
        return float(self._phien_qua_mua(giai_doan)["qua_mua"].mean() * 100)

    def bien_dong_truot(self, cac_nganh: list[str]) -> pd.DataFrame:
        """Do bien dong truot (%/nam) theo ngay, moi cot mot nganh (trung vi cac ma).

        Cot bien dong truot tinh tren chuoi gia (xem BienDongTruot), khong bo loi suat qua
        phien mat.

        Tham so:
            cac_nganh: cac nganh can ve.

        Tra ve:
            Bang chi so ngay, moi cot mot nganh.
        """
        con = self._loc_xep_hang(None)
        con = con[con["nganh"].isin(cac_nganh)]
        # dong = ngay, cot = nganh, o = trung vi bien dong truot cac ma cua nganh trong ngay do
        return con.pivot_table(index="ngay", columns="nganh",
                               values=f"bien_dong_{self._pt['cua_so_truot']}", aggfunc="median")

    def tra_loi(self) -> dict[str, object]:
        """Cac con so tra loi ba ve cua cau hoi, dung lam khoa ket_qua trong tom_tat.json.

        Tra ve:
            Tu dien: 5 khoa cho moi giai doan do bien dong (ve 1), 2 khoa cho giai doan soc
            (ve 2), 2 khoa cho giai doan RSI (ve 3). Giai doan khong du 2 nganh thi bo qua.

        Ngoai le:
            BangRongError: khi khong giai doan nao du 2 nganh de so sanh.
        """
        kq: dict[str, object] = {}
        for gd in self.giai_doan_do_bien_dong:
            bd = self.bien_dong_theo_nganh(gd)
            if len(bd) < 2:
                logger.warning("giai doan %s: chi %d nganh du ma, bo qua", gd, len(bd))
                continue
            kq.update({f"{gd}_nganh_bien_dong_cao_nhat": str(bd.index[0]),
                       f"{gd}_bien_dong_cao_nhat_phan_tram_nam": round(float(bd.iloc[0]), 2),
                       f"{gd}_nganh_bien_dong_thap_nhat": str(bd.index[-1]),
                       f"{gd}_bien_dong_thap_nhat_phan_tram_nam": round(float(bd.iloc[-1]), 2),
                       f"{gd}_ty_so_cao_tren_thap": round(float(bd.iloc[0] / bd.iloc[-1]), 2)})
        if not kq:
            raise BangRongError("phan tich: khong giai doan nao du 2 nganh de so sanh")
        soc = self.giam_khi_soc()
        if len(soc):
            kq["soc_thue_nganh_giam_sau_nhat"] = str(soc.index[0])
            kq["soc_thue_muc_giam_tich_luy_phan_tram"] = round(float(soc.iloc[0]), 2)
        rsi = self.ty_le_qua_mua(self._pt["giai_doan_rsi"])
        if len(rsi):
            kq["nang_hang_nganh_qua_mua_nhieu_nhat"] = str(rsi.index[0])
            kq["nang_hang_ty_le_phien_qua_mua_phan_tram"] = round(float(rsi.iloc[0]), 2)
        return kq


class PhanTichDoNhay:
    """Tra loi lai cau hoi khi doi tung tham so, de biet ket luan co phu thuoc tham so khong.

    Chi bao chi tinh mot lan cho phuong an goc; moi phuong an khac dung lai qua
    PhanTichNganh.voi_cau_hinh (chi tinh them cot RSI khi doi chu_ky_rsi).

    Tham so:
        df: bang da lam sach.
        cau_hinh: muc do_nhay cho ten phuong an -> cac khoa phan_tich can doi.
        phan_tich: doi tuong da dung tu df (vd trong buoc_phan_tich) de dung lai chi bao;
            None thi tu dung tu df va cau_hinh.
    """

    def __init__(self, df: pd.DataFrame, cau_hinh: CauHinh,
                 phan_tich: PhanTichNganh | None = None) -> None:
        self._df = df
        self._cfg = cau_hinh
        self._phan_tich = phan_tich

    def chay(self) -> pd.DataFrame:
        """Chay moi phuong an, phuong an dau la cau hinh goc.

        Tra ve:
            Bang moi dong mot phuong an, cot la cac khoa cua PhanTichNganh.tra_loi().

        Ngoai le:
            CauHinhError: khi mot phuong an doi khoa khong co trong phan_tich.
        """
        nen = self._phan_tich
        if nen is None:
            nen = PhanTichNganh.tu_cau_hinh(self._df, self._cfg)
        cac_dong = {}
        for ten, thay_doi in {"goc": {}, **self._cfg["do_nhay"]}.items():
            logger.info("do nhay: phuong an %s, doi %s", ten, thay_doi)
            cau_hinh = self._cfg.voi_phan_tich(thay_doi)
            # Noi tiep tu phuong an truoc: cot chi bao da tinh them (vd rsi_21) duoc dung lai
            nen = nen.voi_cau_hinh(cau_hinh)
            cac_dong[ten] = nen.tra_loi()
        return pd.DataFrame.from_dict(cac_dong, orient="index").rename_axis("phuong_an")


def tong_hop(df: pd.DataFrame, theo: list[str],
             cau_hinh: CauHinh | None = None) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.
        cau_hinh: cau hinh dang chay; None thi doc CauHinh.mac_dinh().

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        BangRongError: khi df rong.
        ThieuCotError: khi `theo` rong hoac co ten cot khong nam trong df.
    """
    cfg = cau_hinh if cau_hinh is not None else CauHinh.mac_dinh()
    return PhanTichNganh.tu_cau_hinh(df, cfg).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame, cau_hinh: CauHinh | None = None) -> dict[str, object]:
    """Tra loi ba ve cua cau hoi phan tich.

    Tham so:
        df: bang du lieu da lam sach.
        cau_hinh: cau hinh dang chay; None thi doc CauHinh.mac_dinh().

    Tra ve:
        Tu dien cac con so tra loi, dung lam khoa ket_qua cua tom_tat.json.

    Ngoai le:
        BangRongError: khi df rong hoac khong giai doan nao du 2 nganh de so sanh.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanNaError: khi cot gia dong cua toan gia tri thieu.
    """
    cfg = cau_hinh if cau_hinh is not None else CauHinh.mac_dinh()
    return PhanTichNganh.tu_cau_hinh(df, cfg).tra_loi()
