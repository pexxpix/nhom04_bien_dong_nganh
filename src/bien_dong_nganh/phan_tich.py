"""Chi bao theo tung ma va tong hop theo nganh."""

import logging

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, ChiBao, kiem_tra_cot

logger = logging.getLogger(__name__)

class LoiSuatNgay(ChiBao):
    """Loi suat so voi phien truoc."""

    @property
    def ten_cot(self) -> str:
        return "loi_suat"

    def tinh(self, gia: pd.Series) -> pd.Series:
        return gia / gia.shift(1) - 1


class Rsi(ChiBao):
    """RSI theo trung binh truot Wilder (alpha = 1 / chu_ky).

    Tham so:
        chu_ky: so phien, thuong la 14.
    """

    def __init__(self, chu_ky: int) -> None:
        self._chu_ky = chu_ky

    @property
    def ten_cot(self) -> str:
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
        delta = gia.diff()
        tb_tang = self._wilder(delta.clip(lower=0))
        tb_giam = self._wilder(-delta.clip(upper=0))
        return 100 - 100 / (1 + tb_tang / tb_giam)


class DuongTrungBinh(ChiBao):
    """Duong trung binh dong cua n phien gan nhat (SMA); n-1 phien dau la NaN.

    Lop con thu ba cua ChiBao: them chi bao moi chi can viet lop nay, PhanTichNganh
    khong phai sua (xem test_them_chi_bao_khong_sua_phan_tich).

    Tham so:
        chu_ky: so phien, vd 20.
    """

    def __init__(self, chu_ky: int) -> None:
        self._chu_ky = chu_ky

    @property
    def ten_cot(self) -> str:
        return f"sma_{self._chu_ky}"

    def tinh(self, gia: pd.Series) -> pd.Series:
        return gia.rolling(self._chu_ky).mean()


class PhanTichNganh:
    """Them chi bao theo tung ma, gan giai doan, roi tong hop theo nganh.

    Tham so:
        df: bang da lam sach.
        chi_bao: cac chi bao can tinh, phai co LoiSuatNgay.
        cau_hinh: cung cap giai doan, nguong RSI, nguong thanh khoan, so phien mot nam,
            so ma va so phien toi thieu.
    """

    def __init__(self, df: pd.DataFrame, chi_bao: list[ChiBao], cau_hinh: CauHinh) -> None:
        if df.empty:
            raise BangRongError("phan tich: bang rong")
        kiem_tra_cot(df, ["ma_ck", "ngay", "dong_dc", "khoi_luong", "nganh"], "phan tich")
        self._cfg = cau_hinh
        self._pt = cau_hinh["phan_tich"]
        loai_tru = set(self._pt["ma_loai_tru"])
        self._bang = df[~df["ma_ck"].isin(loai_tru)].sort_values(["ma_ck", "ngay"]).copy()
        for cb in chi_bao:
            self._bang[cb.ten_cot] = self._bang.groupby("ma_ck")["dong_dc"].transform(cb.tinh)
        self._bang["giai_doan"] = self._gan_giai_doan(self._bang["ngay"])
        logger.info("phan tich: loai tru %s; so dong theo giai doan %s", sorted(loai_tru),
                    self._bang["giai_doan"].value_counts(dropna=False).to_dict())


    @classmethod
    def mac_dinh(cls, df: pd.DataFrame) -> "PhanTichNganh":
        """Tao voi hai chi bao chuan va cau hinh mac dinh.

        Tham so:
            df: bang da lam sach.

        Tra ve:
            PhanTichNganh da tinh loi suat va RSI.
        """
        cfg = CauHinh.mac_dinh()
        return cls(df, [LoiSuatNgay(), Rsi(cfg["phan_tich"]["chu_ky_rsi"])], cfg)

    @property
    def giai_doan_do_bien_dong(self) -> list[str]:
        """Ten cac giai doan du dai de tinh do lech chuan (moi giai doan tru giai doan soc)."""
        ket_qua = []
        for ten, _tu, _den in self._pt["giai_doan"]:  # moi giai doan la [ten, tu, den]
            if ten != self._pt["giai_doan_soc"]:
                ket_qua.append(ten)
        return ket_qua


    def _gan_giai_doan(self, ngay: pd.Series) -> pd.Series:
        nhan = pd.Series(pd.NA, index=ngay.index, dtype="string")
        for ten, tu, den in self._pt["giai_doan"]:
            nhan[ngay.between(pd.Timestamp(tu), pd.Timestamp(den))] = ten
        return nhan

    def _trong_giai_doan(self, giai_doan: str | None) -> pd.DataFrame:
        if giai_doan is None:
            return self._bang
        return self._bang[self._bang["giai_doan"] == giai_doan]


    def ma_thanh_khoan(self, giai_doan: str | None = None) -> set[str]:
        """Ma co khoi luong khop lenh > 0 o du ty le phien cua giai doan.

        Phien mat (ma khong co dong) va phien khoi luong 0 deu tinh la khong giao dich.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Tap ma du thanh khoan.
        """
        con = self._trong_giai_doan(giai_doan)
        so_phien = con["ngay"].nunique()  # lich phien chung cua giai doan
        co_khop_lenh = con[con["khoi_luong"] > 0]
        co_gd = co_khop_lenh.groupby("ma_ck")["ngay"].nunique()  # so phien co GD moi ma
        nguong = self._pt["ty_le_phien_co_giao_dich_toi_thieu"] * so_phien
        du = co_gd[co_gd >= nguong].index
        logger.info("giai doan %s: %d/%d ma du thanh khoan", giai_doan, len(du),
                    con["ma_ck"].nunique())
        return set(du)

    def _loc_xep_hang(self, giai_doan: str | None) -> pd.DataFrame:
        """Dong cua giai doan (None: ca ky) thuoc ma du thanh khoan va du so phien trong
        giai doan do, nganh da phan loai va du so ma."""
        con = self._trong_giai_doan(giai_doan)
        con = con[con["ma_ck"].isin(self.ma_thanh_khoan(giai_doan))]
        so_phien = con.groupby("ma_ck")["loi_suat"].count()
        ma_du = so_phien[so_phien >= self._pt["so_phien_toi_thieu"]].index
        con = con[con["ma_ck"].isin(ma_du) & (con["nganh"] != self._cfg["nhan_chua_phan_loai"])]
        so_ma = con.groupby("nganh")["ma_ck"].nunique()
        return con[con["nganh"].isin(so_ma[so_ma >= self._pt["so_ma_toi_thieu"]].index)]

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Thong ke mo ta loi suat ngay theo cac cot nhom, tren toan bang da lam sach.

        Tham so:
            theo: danh sach ten cot dung de nhom; co the dung cot giai_doan.

        Tra ve:
            Moi dong mot nhom: so_phien, trung_binh, trung_vi, do_lech_chuan, phan vi 25/75.

        Ngoai le:
            ThieuCotError: khi mot cot trong `theo` khong co trong bang.
        """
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


    def bien_dong_theo_ma(self, giai_doan: str | None = None) -> pd.DataFrame:
        """Do bien dong nam hoa (%) cua tung ma duoc xep hang, kem nganh.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Bang cot nganh, ma_ck, bien_dong_pct_nam.
        """
        he_so = np.sqrt(self._pt["so_phien_nam"]) * 100
        bang = self._loc_xep_hang(giai_doan)
        do_lech = bang.groupby(["nganh", "ma_ck"])["loi_suat"].std()  # Series, chi so 2 cap
        nam_hoa = (do_lech * he_so).rename("bien_dong_pct_nam")
        return nam_hoa.reset_index()  # chi so 2 cap -> 2 cot nganh, ma_ck

    def bien_dong_theo_nganh(self, giai_doan: str | None = None) -> pd.Series:
        """Trung vi do bien dong cac ma trong nganh, giam dan.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Chuoi theo nganh, don vi %/nam.
        """
        theo_ma = self.bien_dong_theo_ma(giai_doan)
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
        ten = self._pt["giai_doan_soc"]
        _, tu, den = next(g for g in self._pt["giai_doan"] if g[0] == ten)
        b = self._bang[(self._bang["nganh"] != self._cfg["nhan_chua_phan_loai"])
                       & self._bang["ma_ck"].isin(self.ma_thanh_khoan(ten))]
        truoc = b[b["ngay"] < pd.Timestamp(tu)].groupby("ma_ck")["dong_dc"].last()
        cuoi = b[b["ngay"] <= pd.Timestamp(den)].groupby("ma_ck")["dong_dc"].last()
        nganh = b.groupby("ma_ck")["nganh"].first()
        theo_ma = pd.DataFrame({"tich_luy": (cuoi / truoc - 1) * 100,
                                "nganh": nganh}).dropna()
        so_ma = theo_ma.groupby("nganh").size()
        nganh_du_ma = so_ma[so_ma >= self._pt["so_ma_toi_thieu"]].index
        theo_ma = theo_ma[theo_ma["nganh"].isin(nganh_du_ma)]
        return theo_ma.groupby("nganh")["tich_luy"].median().sort_values()

    def ty_le_qua_mua(self, giai_doan: str | None = None) -> pd.Series:
        """Phan tram phien co RSI vuot nguong, theo nganh, giam dan.

        Tham so:
            giai_doan: ten giai doan trong cau hinh; None la ca ky.

        Tra ve:
            Chuoi theo nganh, don vi %.
        """
        cot = f"rsi_{self._pt['chu_ky_rsi']}"
        bang = self._loc_xep_hang(giai_doan).dropna(subset=[cot])
        qua_mua = bang[cot] > self._pt["nguong_rsi"]  # True/False tung phien
        ty_le = qua_mua.groupby(bang["nganh"]).mean() * 100  # mean cua True/False = ty le
        return ty_le.sort_values(ascending=False)

    def bien_dong_truot(self, cac_nganh: list[str]) -> pd.DataFrame:
        """Do bien dong truot (%/nam) theo ngay, moi cot mot nganh (trung vi cac ma).

        Tham so:
            cac_nganh: cac nganh can ve.

        Tra ve:
            Bang chi so ngay, moi cot mot nganh.
        """
        he_so = np.sqrt(self._pt["so_phien_nam"]) * 100
        cua_so = self._pt["cua_so_truot"]
        con = self._loc_xep_hang(None)
        con = con[con["nganh"].isin(cac_nganh)].copy()

        def do_lech_truot(loi_suat_mot_ma: pd.Series) -> pd.Series:
            return loi_suat_mot_ma.rolling(cua_so).std() * he_so

        con["bd_truot"] = con.groupby("ma_ck")["loi_suat"].transform(do_lech_truot)
        # dong = ngay, cot = nganh, o = trung vi bd_truot cac ma cua nganh trong ngay do
        return con.pivot_table(index="ngay", columns="nganh", values="bd_truot",
                               aggfunc="median")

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


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
    """
    return PhanTichNganh.mac_dinh(df).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi ba ve cua cau hoi phan tich.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien cac con so tra loi, dung lam khoa ket_qua cua tom_tat.json.

    Ngoai le:
        BangRongError: khi khong giai doan nao du 2 nganh de so sanh.
    """
    return PhanTichNganh.mac_dinh(df).tra_loi()
