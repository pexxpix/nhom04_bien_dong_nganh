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

