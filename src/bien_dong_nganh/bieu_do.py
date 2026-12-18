"""Ve bon bieu do tra loi cau hoi va mot bieu do ty le khuyet tat du lieu."""

import math
import textwrap
from pathlib import Path

import matplotlib as mpl
import pandas as pd
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import MaxNLocator, MultipleLocator

from .cau_hinh import CauHinh
from .phan_tich import PhanTichNganh

# Bang mau Okabe-Ito, than thien voi nguoi mu mau, cho bien dinh danh (H0).
BANG_MAU = ("#0072B2", "#E69F00", "#009E73", "#CC79A7")
MAU_XAM = "#8A94A3"  # nhom nen, khong phai doi tuong chinh
# Mau di theo nganh, giong nhau o moi hinh; nganh khong co ten o day to mau ngu canh.
MAU_NGANH = {"Nang luong": "#F2A900", "Bat dong san": "#0D5BDC", "Tien ich": "#5B8DEF"}
MAU_DUONG_NEN = "#C3C9D2"  # duong ngu canh o H1
MAU_LUOI = "#ECEEF1"
THANG_DO = LinearSegmentedColormap.from_list("giam", ["#F6C4BE", "#B3261E"])  # H2
MAU_CHU = "#212121"
MAU_CHU_PHU = "#4A4A4A"
CO_CHU = 14
KICH_THUOC = (10, 6.8)  # inch; dung ty le khung 1000 x 680 tren slide

# Phong dau tien co tren may; DejaVu Sans di kem matplotlib va du dau tieng Viet.
PHONG_CHU = next(f for f in ("Be Vietnam Pro", "Segoe UI", "DejaVu Sans")
                 if f in font_manager.get_font_names())
KIEU_HINH = {"font.family": PHONG_CHU, "font.size": CO_CHU, "text.color": MAU_CHU,
             "axes.labelcolor": MAU_CHU_PHU, "xtick.color": MAU_CHU, "ytick.color": MAU_CHU,
             "axes.spines.top": False, "axes.spines.right": False,
             "legend.frameon": False}


def _so(x: float, so_le: int) -> str:
    """So kieu Viet Nam: dau phay thap phan, dau tru dai."""
    return f"{x:.{so_le}f}".replace(".", ",").replace("-", "\u2212")


def _gian_nhan(y: list[float], khoang: float) -> list[float]:
    """Doi vi tri nhan (y tang dan) it nhat co the de hai nhan ke nhau cach >= khoang."""
    khoi: list[list[float]] = []  # [tong, so phan tu]; khoi dinh nhau thi gop, lay trung binh
    for i, v in enumerate(y):
        khoi.append([v - i * khoang, 1])
        while len(khoi) > 1 and khoi[-2][0] / khoi[-2][1] > khoi[-1][0] / khoi[-1][1]:
            tong, so = khoi.pop()
            khoi[-1][0] += tong
            khoi[-1][1] += so
    nen = [tong / so for tong, so in khoi for _ in range(so)]
    return [v + i * khoang for i, v in enumerate(nen)]


def _chia_o(dien_tich: list[float], x: float, y: float, w: float,
            h: float) -> list[tuple[float, float, float, float]]:
    """Chia khung thanh cac o (x, y, w, h) gan vuong nhat (squarified treemap).

    dien_tich giam dan, deu duong, tong bang w * h.
    """
    if not dien_tich:
        return []
    ngan = min(w, h)

    def do_det(k: int) -> float:  # ty le canh xau nhat khi k o dau chung mot dai
        tong = sum(dien_tich[:k])
        return max(max(ngan**2 * a / tong**2, tong**2 / (ngan**2 * a)) for a in dien_tich[:k])

    k = 1
    while k < len(dien_tich) and do_det(k + 1) <= do_det(k):
        k += 1
    day = sum(dien_tich[:k]) / ngan
    cac_o, lech = [], 0.0
    for a in dien_tich[:k]:
        dai = a / day
        cac_o.append((x, y + lech, day, dai) if w >= h else (x + lech, y, dai, day))
        lech += dai
    con_lai = (x + day, y, w - day, h) if w >= h else (x, y + day, w, h - day)
    return cac_o + _chia_o(dien_tich[k:], *con_lai)


def _thanh_ngang(ax, nhan: list[str], gia_tri, mau, chu: list[str],
                 co_chu: int = CO_CHU) -> None:
    """Thanh ngang, so ghi o dau thanh thay cho truc x."""
    thanh = ax.barh(nhan, gia_tri, color=mau, height=0.72)
    ax.bar_label(thanh, labels=chu, padding=6, fontsize=co_chu)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_color(MAU_XAM)
    ax.tick_params(axis="y", length=0, labelsize=co_chu)


class VeBieuDo:
    """Ve bon bieu do tra loi cau hoi va luu PNG.

    Tham so:
        phan_tich: doi tuong PhanTichNganh da tinh chi bao.
        thu_muc_ra: thu muc luu PNG, tao neu chua co.
        dpi: do phan giai, tu 150 tro len; 200 cho anh 2000 x 1360 px.
        giai_doan_rsi: giai doan dung cho hinh H3.
        nhan_hien_thi: muc nhan_hien_thi cua cau hinh ({"nganh": {...}, "giai_doan": {...}}).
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
        self._thu_muc.mkdir(parents=True, exist_ok=True)
        duong_dan = self._thu_muc / ten_tep
        fig.savefig(duong_dan, dpi=self._dpi)  # khong cat le: giu dung kich thuoc khung
        return duong_dan

    def _nhan(self, ten_giai_doan: str) -> str:
        """Ten giai doan trong cau hinh -> nhan co dau tren hinh."""
        return self._nhan_gd.get(ten_giai_doan, ten_giai_doan.replace("_", " "))

    def _nganh(self, cac_nganh) -> list[str]:
        """Ten nganh khong dau -> nhan co dau tren hinh."""
        return [self._nhan_nganh.get(n, n) for n in cac_nganh]

    def _ten_ngan(self, nganh: str) -> str:
        """Ten nganh rut gon cho o nho o H2, H3."""
        if nganh == "Cong nghe thong tin":
            return "CNTT"
        return self._nganh([nganh])[0].capitalize().replace("Tiêu dùng", "TD")

    @mpl.rc_context(KIEU_HINH)
    def ve_bien_dong_theo_giai_doan(self) -> Path:
        """H1 (ve 1): slopegraph, moi nganh mot duong qua cac giai doan theo thu tu thoi gian.

        Nganh khong du ma o mot giai doan bat ky thi khong ve (vd Cong nghe thong tin).

        Tra ve:
            Duong dan tep PNG.
        """
        bang = self._pt.bien_dong_theo_giai_doan().dropna()
        bang.columns = range(bang.shape[1])
        cot_cuoi = bang.columns[-1]
        fig = Figure(figsize=KICH_THUOC, layout="constrained")
        ax = fig.subplots()
        for nganh, dong in bang.iterrows():
            noi_bat = nganh in MAU_NGANH
            ax.plot(dong.index, dong, color=MAU_NGANH.get(nganh, MAU_DUONG_NEN), marker="o",
                    linewidth=3.5 if noi_bat else 2, markersize=9 if noi_bat else 6,
                    zorder=3 if noi_bat else 2)
            if noi_bat:
                for x, y in dong.iloc[:-1].items():
                    # cot dau: so ben trai diem; cot giua: tren diem, rieng so thap nhat o duoi
                    lech = (-12, -5) if x == 0 else (4, -24 if y == bang[x].min() else 10)
                    ax.annotate(_so(y, 1), (x, y), xytext=lech, textcoords="offset points",
                                ha="right", fontweight="bold", zorder=4)
        # ten nganh ghi ngay cuoi duong, gian ra cho khoi de len nhau
        cuoi = bang[cot_cuoi].sort_values()
        khoang = 0.048 * (bang.max().max() - bang.min().min())
        for (nganh, y), y_nhan in zip(cuoi.items(), _gian_nhan(list(cuoi), khoang)):
            ax.plot([cot_cuoi + 0.04, cot_cuoi + 0.12], [y, y_nhan], color=MAU_XAM, linewidth=0.8)
            ax.text(cot_cuoi + 0.14, y_nhan, f"{self._nganh([nganh])[0]} {_so(y, 1)}",
                    va="center", color=MAU_CHU if nganh in MAU_NGANH else MAU_CHU_PHU,
                    fontweight="bold" if nganh in MAU_NGANH else "normal")
        ax.set_xlim(-0.35, cot_cuoi + 1.25)  # chua cho ten nganh ben phai
        ax.set_xticks(bang.columns, [textwrap.fill(self._nhan(gd), 16)
                                     for gd in self._pt.giai_doan_do_bien_dong])
        ax.yaxis.set_major_locator(MultipleLocator(5))
        ax.grid(axis="y", color=MAU_LUOI)
        ax.set_axisbelow(True)
        ax.set_ylabel("Độ biến động (%/năm)")
        ax.spines["left"].set_color(MAU_XAM)
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="x", length=0)
        fig.suptitle("Độ biến động lợi suất ngày (%/năm)", fontsize=20, fontweight="bold")
        return self._luu(fig, "h1_bien_dong_theo_giai_doan.png")

    @mpl.rc_context(KIEU_HINH)
    def ve_giam_khi_soc(self) -> Path:
        """H2 (ve 2): treemap loi suat tich luy cua tung nganh qua giai doan soc thue.

        Dien tich o = von hoa uoc tinh cua nganh truoc cu soc; mau cang dam giam cang sau.

        Tra ve:
            Duong dan tep PNG.
        """
        soc = self._pt.giam_khi_soc()
        von = self._pt.von_hoa_truoc_soc().reindex(soc.index).dropna().sort_values(ascending=False)
        rong, cao = 1000, 625  # cung ty le voi khung ve ben duoi
        do_dam = Normalize((-soc).min(), (-soc).max())
        fig = Figure(figsize=KICH_THUOC)
        ax = fig.add_axes((0.01, 0.01, 0.98, 0.9))
        fig.text(0.5, 0.955, "Mức giảm của các ngành trong cú sốc thuế 03–09/04/2025",
                 ha="center", va="center", fontsize=20, fontweight="bold")
        ax.set(xlim=(0, rong), ylim=(cao, 0))
        ax.axis("off")
        cac_o = _chia_o(list(von / von.sum() * rong * cao), 0, 0, rong, cao)
        for nganh, (x, y, w, h) in zip(von.index, cac_o):
            dam = do_dam(-soc[nganh])
            ax.add_patch(Rectangle((x + 2.5, y + 2.5), w - 5, h - 5, color=THANG_DO(dam),
                                   linewidth=0))
            ten, thap = self._ten_ngan(nganh), h < 55  # o thap: ten va so chung mot dong
            if not thap:
                ten = textwrap.fill(ten, max(4, int(w / 14)), break_long_words=False)
            ax.text(x + w / 2, y + h / 2, f"{ten}{' ' if thap else chr(10)}{_so(soc[nganh], 1)}%",
                    ha="center", va="center", fontweight="bold",
                    fontsize=16 if w > 100 and not thap else 12,
                    color="white" if dam > 0.35 else MAU_CHU)  # nen nhat thi chu toi
        return self._luu(fig, "h2_giam_khi_soc_thue.png")

    @mpl.rc_context(KIEU_HINH)
    def ve_ty_le_qua_mua(self) -> Path:
        """H3 (ve 3): ty le phien RSI vuot nguong theo thang, moi nganh mot o, chung thang do y.

        So canh ten nganh la ty le ca giai doan; o xep giam dan theo so nay. Duong cham la
        ty le chung cua moi ma trong hinh.

        Tra ve:
            Duong dan tep PNG.
        """
        ty_le = self._pt.ty_le_qua_mua(self._giai_doan_rsi)
        theo_thang = self._pt.ty_le_qua_mua_theo_thang(self._giai_doan_rsi)
        muc_chung = self._pt.ty_le_qua_mua_chung(self._giai_doan_rsi)
        x = range(len(theo_thang))
        so_hang = max(1, math.ceil(len(ty_le) / 3))
        fig = Figure(figsize=KICH_THUOC)
        cac_truc = fig.subplots(so_hang, 3, sharex=True, sharey=True, squeeze=False).flat
        fig.subplots_adjust(left=0.1, right=0.99, top=0.86, bottom=0.06, wspace=0.16, hspace=0.36)
        fig.text(0.5, 0.955, "Tỷ lệ phiên quá mua theo ngành sau xác nhận nâng hạng",
                 ha="center", va="center", fontsize=20, fontweight="bold")
        for nganh, ax in zip(ty_le.index, cac_truc):  # ty_le truoc: zip khong nuot mat o thua
            noi_bat = nganh == "Nang luong"  # cac nganh khac la ngu canh
            mau = MAU_NGANH["Nang luong" if noi_bat else "Bat dong san"]
            y = theo_thang[nganh]
            ax.fill_between(x, y, color=mau, alpha=0.35 if noi_bat else 0.16, linewidth=0)
            ax.plot(x, y, color=mau, linewidth=4 if noi_bat else 2.4)
            ax.axhline(muc_chung, color=MAU_XAM, linestyle=":", linewidth=1.4)
            ax.set_title(f"{self._ten_ngan(nganh)}  {_so(ty_le[nganh], 2)}%", loc="left",
                         fontsize=CO_CHU, fontweight="bold" if noi_bat else "normal")
            ax.set_xticks(x, [f"T{thang.month}" for thang in theo_thang.index])
            ax.yaxis.set_major_locator(MaxNLocator(5, integer=True))
            ax.grid(axis="y", color=MAU_LUOI)
            ax.set_axisbelow(True)
            ax.spines[["left", "bottom"]].set_color(MAU_XAM)
            ax.tick_params(length=0, labelsize=11, labelleft=True)  # so truc y o moi o
        for ax in cac_truc:  # o thua o hang cuoi
            ax.set_visible(False)
        fig.text(0.022, 0.46, "Tỷ lệ phiên RSI(14) > 70 trong tháng (%)", rotation=90,
                 ha="center", va="center", color=MAU_CHU_PHU)
        return self._luu(fig, "h3_qua_mua_sau_nang_hang.png")

    @mpl.rc_context(KIEU_HINH)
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
        fig = Figure(figsize=KICH_THUOC, layout="constrained")
        ax = fig.subplots()
        for j, nganh in enumerate(hai_nganh):
            ax.plot(truot.index, truot[nganh], color=MAU_NGANH.get(nganh, BANG_MAU[j]), linewidth=2,
                    label=self._nganh([nganh])[0])
        kieu_net = ["--", ":", "-."]  # moc thu 4 quay lai "--"
        for i, moc in enumerate(moc_su_kien):
            ngay, mo_ta = moc
            ax.axvline(pd.Timestamp(ngay), color=MAU_CHU, linestyle=kieu_net[i % 3], alpha=0.6,
                       linewidth=1, label=f"{ngay}: {mo_ta}")
        ax.set_ylim(bottom=0)
        ax.set_ylabel("Độ biến động trượt 60 phiên (%/năm)")
        fig.legend(loc="outside lower center", ncol=2)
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
    """Ve cac bieu do tra loi cau hoi.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc luu PNG; chi ghi vao day.

    Tra ve:
        Danh sach duong dan cac tep PNG vua luu.
    """
    cfg = CauHinh.mac_dinh()
    pt = cfg["phan_tich"]
    return VeBieuDo(PhanTichNganh.mac_dinh(df), Path(thu_muc_ra), cfg["bieu_do"]["dpi"],
                    pt["giai_doan_rsi"], cfg["nhan_hien_thi"]).ve_tat_ca(pt["moc_su_kien"])


@mpl.rc_context(KIEU_HINH)
def ve_ty_le_khuyet_tat(chi_tiet: dict[str, int], so_dong_truoc: int, so_dong_sau: int,
                        thu_muc_ra: str | Path) -> Path:
    """H0: ty le dong mang tung loai khuyet tat tren tong so dong truoc lam sach.

    Tham so:
        chi_tiet: BoLamSach.chi_tiet, khoa "nhom/loai" -> so dong.
        so_dong_truoc: so dong bang ghep (mau so cua moi ty le).
        so_dong_sau: so dong bang sach, ghi duoi hinh.
        thu_muc_ra: thu muc luu PNG.

    Tra ve:
        Duong dan tep PNG.

    Ngoai le:
        BangRongError: khi so_dong_truoc <= 0 hoac chi_tiet rong.
    """
    from .lop_co_so import BangRongError

    def so_vn(n: int) -> str:  # 757789 -> "757.789"
        return f"{n:,}".replace(",", ".")

    if so_dong_truoc <= 0 or not chi_tiet:
        raise BangRongError("bieu do khuyet tat: khong co so lieu")
    cfg = CauHinh.mac_dinh()
    nhan = cfg["nhan_hien_thi"]["khuyet_tat"]
    thu_tu_nhom = list(nhan["nhom"])  # mau va thu tu chu giai theo cau hinh
    cac_dong = sorted(chi_tiet.items(), key=lambda kv: (thu_tu_nhom.index(kv[0].split("/")[0]),
                                                        -kv[1]))
    cac_dong = cac_dong[::-1]  # barh ve tu duoi len: dong dau tien nam tren cung
    ty_le = [100 * so / so_dong_truoc for _, so in cac_dong]
    # bon loai khuyet tat lay Okabe-Ito, nhom dong bi loai la nen nen to xam
    mau_nhom = dict(zip(thu_tu_nhom, (*BANG_MAU, MAU_XAM)))
    mau = [mau_nhom[k.split("/")[0]] for k, _ in cac_dong]
    fig = Figure(figsize=KICH_THUOC, layout="constrained")
    ax = fig.subplots()
    chu = [f"{so_vn(so)} ({_so(tl, 2)}%{', ≈ 0' if tl < 0.5 else ''})"
           for (_, so), tl in zip(cac_dong, ty_le)]
    _thanh_ngang(ax, [textwrap.fill(nhan["loai"].get(k, k), 26) for k, _ in cac_dong], ty_le,
                 mau, chu)
    co_mat = {k.split("/")[0] for k, _ in cac_dong}
    chu_giai = [Patch(color=mau_nhom[n], label=nhan["nhom"][n])  # moi nhom mot mau
                for n in thu_tu_nhom if n in co_mat]
    ax.set_xlim(0, 140)  # chua cho nhan so ben phai cot dai nhat
    ax.legend(handles=chu_giai, loc="lower right")
    fig.supxlabel(f"Số dòng và tỷ lệ trên {so_vn(so_dong_truoc)} dòng trước làm sạch "
                  f"(còn {so_vn(so_dong_sau)} dòng sau làm sạch)", fontsize=CO_CHU,
                  color=MAU_CHU_PHU)
    thu_muc = Path(thu_muc_ra)
    thu_muc.mkdir(parents=True, exist_ok=True)
    duong_dan = thu_muc / "h0_ty_le_khuyet_tat.png"
    fig.savefig(duong_dan, dpi=cfg["bieu_do"]["dpi"])
    return duong_dan