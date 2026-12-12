"""Doc va kiem tra cau_hinh.yaml."""
from pathlib import Path

import yaml

from .lop_co_so import CauHinhError


class CauHinh:
    """Cau hinh cua chuong trinh, doc tu tep YAML va da kiem tra khoa bat buoc.

    Tham so:
        du_lieu: tu dien doc tu YAML.
    """

    KHOA_BAT_BUOC = ("nhom", "thanh_vien", "cau_hoi", "seed", "duong_dan", "thu_muc_con",
                     "pham_vi", "nguon_gia", "api", "api_hose", "nguon_du_lieu", "cot_bat_buoc",
                     "cot_khong_duoc_rong", "chuan_hoa_danh_muc", "nhan_chua_phan_loai",
                     "kiem_tra", "phan_tich", "bieu_do", "ten_tep")
    # Goc kho = hai cap tren thu muc goi (src/bien_dong_nganh/ -> goc): khong phu thuoc
    # thu muc dang dung khi goi ham.
    GOC_KHO = Path(__file__).resolve().parents[2]
    _tep_mac_dinh = GOC_KHO / "cau_hinh.yaml"

    def __init__(self, du_lieu: dict) -> None:
        thieu = [k for k in self.KHOA_BAT_BUOC if k not in du_lieu]
        if thieu:
            raise CauHinhError(f"cau hinh thieu khoa {thieu}")
        self._du_lieu = du_lieu

    @classmethod
    def tu_tep(cls, duong_dan: str | Path) -> "CauHinh":
        """Doc mot tep YAML.

        Tham so:
            duong_dan: duong dan tep YAML.
        Tra ve:
            Doi tuong CauHinh da kiem du khoa.
        Ngoai le:
            CauHinhError: khi tep khong ton tai, sai cu phap hoac thieu khoa.
        """
        duong_dan = Path(duong_dan)
        if not duong_dan.exists():
            raise CauHinhError(f"khong tim thay {duong_dan.as_posix()}")
        try:
            du_lieu = yaml.safe_load(duong_dan.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise CauHinhError(f"{duong_dan.as_posix()}: sai cu phap YAML: {loi}") from loi
        if not isinstance(du_lieu, dict):
            raise CauHinhError(f"{duong_dan.as_posix()}: khong phai mot tu dien")
        return cls(du_lieu)

    @classmethod
    def dat_mac_dinh(cls, duong_dan: str | Path) -> None:
        """Doi tep ma mac_dinh() doc; chay.py goi khi co --cau-hinh.

        Tham so:
            duong_dan: duong dan tep YAML moi.
        """
        cls._tep_mac_dinh = Path(duong_dan).resolve()

    @classmethod
    def mac_dinh(cls) -> "CauHinh":
        """Cau hinh dung boi sau ham cong khai (chu ky cua chung khong co cho truyen).

        Tra ve:
            CauHinh doc tu tep mac dinh.
        Ngoai le:
            CauHinhError: nhu tu_tep.
        """
        return cls.tu_tep(cls._tep_mac_dinh)

    def __getitem__(self, khoa: str) -> object:
        try:
            return self._du_lieu[khoa]
        except KeyError as loi:
            raise CauHinhError(f"cau hinh khong co khoa '{khoa}'") from loi