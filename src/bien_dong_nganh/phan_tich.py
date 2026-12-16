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


