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
