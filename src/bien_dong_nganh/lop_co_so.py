
"""Lop truu tuong va lop ngoai le dung chung cho ca goi."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

if TYPE_CHECKING:  
    from .cau_hinh import CauHinh


class LoiDuLieu(Exception):
    """Lop goc cua moi loi do chuong trinh chu dong phat ra."""


class ThieuCotError(LoiDuLieu):
    """Bang thieu mot cot bat buoc."""


class BangRongError(LoiDuLieu):
    """Bang hoac thu muc nguon khong co du lieu."""


class CotToanNaError(LoiDuLieu):
    """Mot cot bat buoc chi chua gia tri thieu."""


class KhoaTrungError(LoiDuLieu):
    """Khoa ghep ben phai khong duy nhat."""


class DanhMucLaError(LoiDuLieu):
    """Gia tri danh muc khong co trong bang anh xa."""


class DonViGiaError(LoiDuLieu):
    """Gia cua hai nguon lech nhau ca bac don vi (nghin dong so voi dong)."""


class CauHinhError(LoiDuLieu):
    """cau_hinh.yaml thieu khoa hoac sai kieu."""


class TaiDuLieuError(LoiDuLieu):
    """Goi API that bai."""


def kiem_tra_cot(df: pd.DataFrame, cot_bat_buoc: list[str], noi: str) -> None:
    """Kiem tra df co du cot.

    Tham so:
        df: bang can kiem.
        cot_bat_buoc: ten cac cot phai co.
        noi: ten tep hoac buoc, dua vao thong bao loi.

    Ngoai le:
        ThieuCotError: khi thieu it nhat mot cot.
    """
    thieu = [c for c in cot_bat_buoc if c not in df.columns]
    if thieu:
        raise ThieuCotError(f"{noi}: thieu cot {thieu}")


class NguonDuLieu(ABC):
    """Mot nguon du lieu tho, doc thanh bang co du cac cot da khai.

    Tham so:
        duong_dan: tep hoac thu muc chua du lieu tho.
        cot_bat_buoc: cac cot bang doc ra phai co.
    """

    def __init__(self, duong_dan: Path, cot_bat_buoc: list[str]) -> None:
        self._duong_dan = Path(duong_dan)
        self._cot_bat_buoc = list(cot_bat_buoc)

    @property
    def ten(self) -> str:
        """Ten lop cua nguon, dung trong nhat ky."""
        return type(self).__name__

    def __repr__(self) -> str:
        return f"{self.ten}(duong_dan='{self._duong_dan.as_posix()}')"

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc du lieu tho thanh bang voi ten cot chuan.

        Tra ve:
            Bang moi co du cac cot bat buoc, chua doi kieu.

        Ngoai le:
            ThieuCotError: khi bang thieu cot bat buoc.
            BangRongError: khi khong co tep nguon nao.
        """

    def cap_nhat_bo_dem(self, cau_hinh: "CauHinh") -> int:
        """Tai phan du lieu con thieu vao bo dem trong data/raw/.

        Mac dinh khong lam gi: nguon tai tay (CafeF) khong co gi de tai.
        Nguon API cai de.

        Tham so:
            cau_hinh: cau hinh chuong trinh.

        Tra ve:
            So tep moi tai; 0 nghia la khong goi mang.
        """
        return 0

    def _kiem_cot(self, df: pd.DataFrame) -> pd.DataFrame:
        kiem_tra_cot(df, self._cot_bat_buoc, self._duong_dan.as_posix())
        return df


class ChiBao(ABC):
    """Mot chi bao ky thuat tinh tren chuoi gia cua mot ma.

    Lop con chi viet `_tinh`; goi chi bao qua `tinh` de luon duoc kiem do dai.
    """

    @property
    def ten(self) -> str:
        """Ten cot ket qua, mac dinh la ten lop viet thuong."""
        return type(self).__name__.lower()

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"

    def tinh(self, gia: pd.Series) -> pd.Series:
        """Tinh chi bao cho chuoi gia mot ma, da sap theo ngay.

        Tham so:
            gia: gia dong cua dieu chinh cua mot ma.

        Tra ve:
            Chuoi cung do dai va cung chi muc voi `gia`, dat ten `self.ten`.

        Ngoai le:
            ValueError: khi lop con tra chuoi khac do dai hoac khac chi muc.
        """
        ket_qua = self._tinh(gia)
        if not ket_qua.index.equals(gia.index):
            raise ValueError(f"{self.ten}: chuoi ket qua khac chi muc chuoi gia")
        return ket_qua.rename(self.ten)

    @abstractmethod
    def _tinh(self, gia: pd.Series) -> pd.Series:
        """Cong thuc rieng cua chi bao; phien dau chua du du lieu tra NaN."""
