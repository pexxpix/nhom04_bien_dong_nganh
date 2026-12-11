"""Ve bon bieu do tra loi cau hoi."""

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from .cau_hinh import CauHinh
from .phan_tich import PhanTichNganh

class VeBieuDo:
    """Ve bon bieu do tra loi cau hoi va luu PNG.
    
    Tham so:
        phan_tich: doi tuong PhanTichNganh da tinh chi bao.
        thu_muc_ra: thu muc luu PNG, tao neu chua co
        dpi: do phan giai, tu 150 tro len.
        giai_doan_rsi: giai doan dung cho hinh H3.
        nhan_hien_thi: muc nhan_hien_thi cua cau hinh ({"nganh":{...}, "giai doan": {...}}).
    """
    
    def __init__(self, phan_tich: PhanTichNganh, thu_muc_ra: Path, dpi: int,
                 giai_doan_rsi: str, nhan_hien_thi: dict | None = None) -> None:
        self._pt = phan_tich
        self._thu_muc = Path(thu_muc_ra)
        self._dpi = dpi
        self._giai_doan_rsi = giai_doan_rsi
        nhan = nhan_hien_thi or {}
        self._nhan_nganh = nhan.get("nganh", {})
        self._nhan_gd = nhan.get("giai_doan", {})
        
    def _luu(self, fig: Figure, ten_tep: str) -> Path:
        self._thu_muc.mkdir(parents = True, exist_ok = True)
        duong_dan = self._thu_muc / ten_tep
        fig.savefig(duong_dan, dpi = self._dpi, bbox_inches = "tight")
        return duong_dan
    
    def _nhan(self, ten_giai_doan: str) -> str:
        """Ten giai doan trong cau hinh -> nhan co dau tren hinh."""
        return self._nhan_gd.get(ten_giai_doan, ten_giai_doan.replace("_", " "))
    
    def _nganh(self, cac_nganh) -> list[str]:
        """Ten nganh khong dau -> nhan co dau tren hinh."""
        return [self._nhan_nganh.get(n, n) for n in cac_nganh]
    
    def ve_bien_dong_theo_giai_doan(self) -> Path:
        """H1 (ve 1): cot ngang nhom, moi nganh mot nhom, moi giai doan mot mau.
        
        Tra ve:
            Duong dan tep PNG.
        """
        bang = self._pt.bien_dong_theo_giai_doan()
        giai_doan_dau = bang.columns[0]
        thu_tu_nganh = bang[giai_doan_dau].sort_values().index #nganh, tang dan
        bang = bang.loc[thu_tu_nganh]
        so_gd = bang.shape[1]
        cao = 0.8 / so_gd
        fig = Figure(figsize = (8.5, 0.6*len(bang) + 1.8))
        ax = fig.subplots()
        for i, gd in enumerate(bang.columns):
            vi_tri = np.arange(len(bang)) + (i - (so_gd - 1) / 2)*cao
            ax.barh(vi_tri, bang[gd].to_numpy(), height = cao, color = f"C{i}",
                    label = self._nhan(gd))
        ax.set_yticks(np.arange(len(bang)), self._nganh(bang.index))
        ax.set_xlim(left = 0)
        ax.set_xlabel("Do bien dong loi suat ngay, trung vi cac ma trong ngay (%/nam)")
        ax.set_title("H1. Do bien dong theo nganh trong tung giai doan.")
        ax.legend(title = "Giai doan", loc = "upper center", bbox_to_anchor = (0.5, -0.1), ncol = so_gd)
        return self._luu(fig, "h1_bien_dong_theo_giai_doan.png")
    
    def ve_giam_khi_soc(self) -> Path:
        """H2 (ve 2): loi suat tich luy cua tung nganh qua giai doan soc thue.
        
        Tra ve:
            Duong dan tep PNG.
        """
        soc = self._pt.giam_khi_soc().iloc[::-1] #giam sau nhat o tren
        fig = Figure(figsize = (8, 0.45*len(soc) + 1.6))
        ax = fig.subplots()
        ax.barh(self._nganh(soc.index), soc.to_numpy(), color = "C3", label = "Trung vi cac ma trong nganh")
        ax.axvline(0, color = "black", linewidth = 0.8)
        ax.set_xlabel("Loi suat tich luy qua cac phien 3-9/4/2025 (%)")
        ax.set_title("H2. Muc giam theo nganh khi My cong bo thue doi ung")
        ax.legend(loc = "lower left")
        return self._luu(fig, "h2_giam_khi_soc_thue.png")
    
    def ve_ty_le_qua_mua(self) -> Path:
        """H3 (ve 3): ty le phien RSI vuot qua nguong theo nganh, sau khi nang hang duoc xac nhan.
        
        Tra ve:
            Duong dan theo tep PNG.
        """
        ty_le = self._pt.ty_le_qua_mua(self._giai_doan_rsi).iloc[::-1]
        fig = Figure(figsize = (8, 0.45*len(ty_le) + 1.6))
        ax = fig.subplots()
        ax.barh(self._nganh(ty_le.index), ty_le.to_numpy(), color = "C0", label = "Ty le phien RSI(14) vuot nguong")
        ax.set_xlim(left = 0)
        ax.set_xlabel("Ty le phien (%)")
        ax.set_title("H3. Ty le phien qua mau theo nganh sau khi FTSE xac nhan nang hang")
        ax.legend(loc = "lower right")
        return self._luu(fig, "h3_qua_mua_sau_nang_hang.png")
    
    def ve_bien_dong_truot(self, moc_su_kien: list[list[str]]) -> Path:
        """H4: bien dong truot cua nganh cao nhat va thap nhat ca ky, kem cac moc su kien.
        
        Tham so:
            moc_su_kien: danh sach [ngay "YYYY-MM-DD", mo ta], ve thanh duong doc.
        
        Tra ve:
            Duong dan tep PNG.
        """
        xep_hang = self._pt.bien_dong_theo_nganh()
        hai_nganh = [xep_hang.index[0], xep_hang.index[-1]]
        truot = self._pt.bien_dong_truot(hai_nganh)
        fig = Figure(figsize = (9, 4.8))
        ax = fig.subplots()
        for nganh in hai_nganh:
            ax.plot(truot.index, truot[nganh], label = self._nganh([nganh])[0])
        kieu_net = ["--", ":", "-."]
        for i, moc in enumerate(moc_su_kien):
            ngay, mo_ta = moc
            ax.axvline(pd.Timestamp(ngay), color = "grey", linestyle = kieu_net[i % 3],
                       linewidth = 1, label = f"{ngay}: {mo_ta}")
        ax.set_ylim(bottom = 0)
        ax.set_xlabel("Ngay")
        ax.set_ylabel("Do bien dong truot 60 phien (%/nam)")
        ax.set_title("H4. Bien dong truot va cac moc su kien")
        ax.legend(fontsize = 8, loc = "upper center", bbox_to_anchor = (0.5, -0.14), ncol = 2)
        return self._luu(fig, "h4_bien_dong_truot_su_kien.png")
        
    def ve_tat_ca(self, moc_su_kien: list[list[str]]) -> list[Path]:
        """Ve ca bon hinh.
        Tham so:
            moc_su_kien: muc phan_tich.moc_su_kien cua cau hinh.
        Tra ve:
            Danh sach duong dan theo thu tu H1..H4.
        """
        return [self.ve_bien_dong_theo_giai_doan(), self.ve_giam_khi_soc(),
                self.ve_ty_le_qua_mua(), self.ve_bien_dong_truot(moc_su_kien)]



def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do tra loi cau hoi
    
    Tham so:
        df: bang du lieu da lam sach
        thu_muc_ra: thu muc luu PNG; chi ghi vao day.
        
    Tra ve:
        Danh sach duong dan cac tep PNG vua luu.
    """
    cfg = CauHinh.mac_dinh()
    pt = cfg["phan_tich"]
    return VeBieuDo(PhanTichNganh.mac_dinh(df), Path(thu_muc_ra), cfg["bieu_do"]["dpi"], 
                    pt["giai_doan_rsi"], cfg["nhan_hien_thi"]).ve_tat_ca(pt["moc_su_kien"])
        
    
    
