"""Doc va kiem tra cau_hinh.yaml."""

import copy
from datetime import date
from pathlib import Path

import yaml

from .lop_co_so import CauHinhError


class CauHinh:
    """Cau hinh cua chuong trinh, doc tu tep YAML, da kiem khoa bat buoc va kieu cua nguong.

    Tham so:
        du_lieu: tu dien doc tu YAML.

    Ngoai le:
        CauHinhError: khi thieu khoa, nguong khong phai so, hoac giai doan khai sai.
    """

    KHOA_BAT_BUOC = (
        "nhom",
        "thanh_vien",
        "cau_hoi",
        "seed",
        "duong_dan",
        "thu_muc_con",
        "pham_vi",
        "nguon_gia",
        "api",
        "api_hose",
        "nguon_du_lieu",
        "cot_bat_buoc",
        "cot_khong_duoc_rong",
        "chuan_hoa_danh_muc",
        "nhan_chua_phan_loai",
        "kiem_tra",
        "phan_tich",
        "do_nhay",
        "bieu_do",
        "nhan_hien_thi",
        "ten_tep",
    )
    # Cac khoa con phai la so: sai kieu thi bao ngay ten khoa, khong doi pandas bao TypeError
    KHOA_SO = {
        "api": ("thoi_gian_cho_toi_da_giay",),
        "api_hose": ("kich_thuoc_trang_nganh",),
        "kiem_tra": ("dung_sai_lech_gia", "nguong_nhay_gia", "dung_sai_cao_thap"),
        "phan_tich": (
            "so_phien_nam",
            "chu_ky_rsi",
            "nguong_rsi",
            "so_ma_toi_thieu",
            "so_phien_toi_thieu",
            "cua_so_truot",
            "ty_le_phien_co_giao_dich_toi_thieu",
        ),
        "bieu_do": ("dpi",),
    }
    # Goc kho = hai cap tren thu muc goi (src/bien_dong_nganh/ -> goc): khong phu thuoc
    # thu muc dang dung khi goi ham.
    GOC_KHO = Path(__file__).resolve().parents[2]
    _tep_mac_dinh = GOC_KHO / "cau_hinh.yaml"

    def __init__(self, du_lieu: dict) -> None:
        thieu = [k for k in self.KHOA_BAT_BUOC if k not in du_lieu]
        if thieu:
            raise CauHinhError(f"cau hinh thieu khoa {thieu}")
        self._du_lieu = du_lieu
        self._kiem_kieu_so()
        self._kiem_giai_doan()

    def _kiem_kieu_so(self) -> None:
        for muc, cac_khoa in self.KHOA_SO.items():
            for khoa in cac_khoa:
                gia_tri = (self._du_lieu[muc] or {}).get(khoa)
                # bool la lop con cua int: "nguong_rsi: yes" cung phai bi tu choi
                if isinstance(gia_tri, bool) or not isinstance(gia_tri, (int, float)):
                    raise CauHinhError(f"cau hinh {muc}.{khoa} phai la so, dang la {gia_tri!r}")

    def _kiem_giai_doan(self) -> None:
        phan_tich = self._du_lieu["phan_tich"]
        cac_ten = set()
        for giai_doan in phan_tich.get("giai_doan") or []:
            try:
                ten, tu, den = giai_doan
                dung_thu_tu = date.fromisoformat(str(tu)) <= date.fromisoformat(str(den))
            except ValueError as loi:
                raise CauHinhError(f"cau hinh phan_tich.giai_doan: {giai_doan!r} khong dung "
                                   "dang [ten, tu ngay, den ngay YYYY-MM-DD]") from loi
            if not dung_thu_tu:
                raise CauHinhError(f"cau hinh phan_tich.giai_doan: '{ten}' co tu ngay sau den ngay")
            cac_ten.add(ten)
        for khoa in ("giai_doan_soc", "giai_doan_rsi"):
            if phan_tich.get(khoa) not in cac_ten:
                raise CauHinhError(f"cau hinh phan_tich.{khoa}: '{phan_tich.get(khoa)}' khong co "
                                   "trong phan_tich.giai_doan")

    def voi_phan_tich(self, thay_doi: dict) -> "CauHinh":
        """Ban sao sau cau hinh voi vai khoa cua muc phan_tich bi thay; ban goc khong doi.

        Sao chep sau (deepcopy): ca dict/list long ben trong (giai_doan, kiem_tra, bieu_do)
        la ban rieng, sua tai cho tren ban sao khong lam doi ban goc.

        Tham so:
            thay_doi: khoa con cua phan_tich -> gia tri moi, vd {"nguong_rsi": 80}.

        Tra ve:
            CauHinh moi, da kiem tra lai.

        Ngoai le:
            CauHinhError: khi co khoa la hoac gia tri sai kieu.
        """
        goc = self._du_lieu["phan_tich"]
        la = [k for k in thay_doi if k not in goc]
        if la:
            raise CauHinhError(f"cau hinh phan_tich khong co khoa {la}")
        du_lieu = copy.deepcopy(self._du_lieu)
        du_lieu["phan_tich"].update(copy.deepcopy(thay_doi))
        return CauHinh(du_lieu)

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
            raise CauHinhError(
                f"{duong_dan.as_posix()}: sai cu phap YAML: {loi}"
            ) from loi
        if not isinstance(du_lieu, dict):
            raise CauHinhError(f"{duong_dan.as_posix()}: khong phai mot tu dien")
        return cls(du_lieu)

    @classmethod
    def mac_dinh(cls) -> "CauHinh":
        """Cau hinh doc tu tep mac dinh, chi dung khi nguoi goi khong truyen cau hinh.

        Cac lop deu nhan cau hinh qua tham so; chay.py doc cau hinh mot lan roi truyen
        tuong minh. Ham nay chi con la gia tri mac dinh cho cac ham cong khai theo dac ta
        (nap_du_lieu, lam_sach, tong_hop, ...) khi goi khong co tham so cau_hinh.

        Tra ve:
            CauHinh doc tu tep mac dinh.

        Ngoai le:
            CauHinhError: nhu tu_tep.
        """
        return cls.tu_tep(cls._tep_mac_dinh)

    def __getitem__(self, khoa: str) -> object:
        """Gia tri cua mot khoa cap ngoai cung, vd cfg["phan_tich"]; moi lop doc cau hinh qua day.

        Tham so:
            khoa: ten khoa trong cau_hinh.yaml.

        Tra ve:
            Gia tri cua khoa (tu dien, danh sach, chuoi hoac so).

        Ngoai le:
            CauHinhError: khi khong co khoa, thay cho KeyError de chay.py bao loi kem ten khoa.
        """
        try:
            return self._du_lieu[khoa]
        except KeyError as loi:
            raise CauHinhError(f"cau hinh khong co khoa '{khoa}'") from loi
