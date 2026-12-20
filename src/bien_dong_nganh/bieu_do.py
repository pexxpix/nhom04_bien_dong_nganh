"""Ve bon bieu do tra loi cau hoi va mot bieu do ty le khuyet tat du lieu."""

import math
import textwrap
from abc import ABC, abstractmethod
from pathlib import Path

import matplotlib as mpl
import pandas as pd
from matplotlib import dates as mdates, font_manager
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, ThieuCotError
from .phan_tich import PhanTichNganh

# Bang mau Okabe-Ito, than thien voi nguoi mu mau, cho bien dinh danh (H0).
BANG_MAU = ("#0072B2", "#E69F00", "#009E73", "#CC79A7")
MAU_XAM = "#8A94A3"  # nhom nen, khong phai doi tuong chinh
MAU_NOI_BAT = "#F2A900"  # H3: nganh dung dau khi nganh do khong co mau rieng trong cau hinh
MAU_DUONG_NEN = "#C3C9D2"  # duong ngu canh o H1
MAU_LUOI = "#ECEEF1"
THANG_DO = LinearSegmentedColormap.from_list("giam", ["#F6C4BE", "#B3261E"])  # H2
MAU_CHU = "#212121"
MAU_CHU_PHU = "#4A4A4A"
CO_CHU = 14
CO_TIEU_DE = 18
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
    return f"{x:.{so_le}f}".replace(".", ",").replace("-", "−")


def _khoang_ngay(tu: pd.Timestamp, den: pd.Timestamp) -> str:
    """Khoang ngay gon: "03–09/04/2025" khi cung thang, nguoc lai ghi du hai ngay."""
    if (tu.year, tu.month) == (den.year, den.month):
        return f"{tu:%d}–{den:%d/%m/%Y}"
    return f"{tu:%d/%m/%Y}–{den:%d/%m/%Y}"


def _thuong_dau(chu: str) -> str:
    """Viet thuong chu dau de dat nhan giua cau; giu nguyen tu viet tat (vd "FTSE")."""
    return chu if chu[:2].isupper() else chu[:1].lower() + chu[1:]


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


class BoVe(ABC):
    """Phan chung cua moi bo ve: kieu chu, nhan co dau lay tu cau hinh va cach luu PNG.

    Tham so:
        thu_muc_ra: thu muc luu PNG, tao neu chua co.
        cau_hinh: cung cap bieu_do (dpi, mau_nganh, ten_tep), nhan_hien_thi va phan_tich.
    """

    def __init__(self, thu_muc_ra: str | Path, cau_hinh: CauHinh) -> None:
        self._thu_muc = Path(thu_muc_ra)
        self._dpi = cau_hinh["bieu_do"]["dpi"]
        self._mau_nganh = cau_hinh["bieu_do"]["mau_nganh"]
        self._ten_tep = cau_hinh["bieu_do"]["ten_tep"]  # khoa h0..h4 -> ten tep PNG
        self._nhan_hien_thi = cau_hinh["nhan_hien_thi"]
        self._cfg_pt = cau_hinh["phan_tich"]
        # ten giai doan -> (tu ngay, den ngay), de ghi khoang ngay tren hinh
        self._khoang_gd = {ten: (pd.Timestamp(tu), pd.Timestamp(den))
                           for ten, tu, den in self._cfg_pt["giai_doan"]}

    @abstractmethod
    def ve_tat_ca(self) -> list[Path]:
        """Ve moi hinh cua bo ve.

        Tra ve:
            Danh sach duong dan PNG vua luu.
        """

    def _luu(self, fig: Figure, ten_tep: str) -> Path:
        self._thu_muc.mkdir(parents=True, exist_ok=True)
        duong_dan = self._thu_muc / ten_tep
        fig.savefig(duong_dan, dpi=self._dpi)  # khong cat le: giu dung kich thuoc khung
        return duong_dan

    def _nhan(self, ten_giai_doan: str) -> str:
        """Ten giai doan trong cau hinh -> nhan co dau tren hinh."""
        nhan = self._nhan_hien_thi["giai_doan"]
        return nhan.get(ten_giai_doan, ten_giai_doan.replace("_", " "))

    def _nganh(self, nganh: str) -> str:
        """Ten nganh khong dau -> nhan co dau tren hinh (dang cau, lay nguyen tu cau hinh)."""
        return self._nhan_hien_thi["nganh"].get(nganh, nganh)

    def _ten_ngan(self, nganh: str) -> str:
        """Ten nganh rut gon cho o nho o H3."""
        return self._nhan_hien_thi["nganh_viet_tat"].get(nganh, self._nganh(nganh))


class VeBieuDo(BoVe):
    """Ve bon bieu do H1-H4 tra loi cau hoi.

    Tham so:
        phan_tich: doi tuong PhanTichNganh da tinh chi bao.
        thu_muc_ra: thu muc luu PNG, tao neu chua co.
        cau_hinh: nguong, giai doan, moc su kien, nhan va mau; phai la cau hinh cua phan_tich.
    """

    def __init__(self, phan_tich: PhanTichNganh, thu_muc_ra: str | Path,
                 cau_hinh: CauHinh) -> None:
        super().__init__(thu_muc_ra, cau_hinh)
        self._pt = phan_tich

    def _so_ma(self, giai_doan: str | None) -> pd.Series:
        """So ma duoc xep hang cua moi nganh trong giai doan (None: ca ky)."""
        return self._pt.bien_dong_theo_ma(giai_doan).groupby("nganh")["ma_ck"].nunique()

    @staticmethod
    def _kem_n(nhan: str, nganh: str, so_ma: pd.Series) -> str:
        """Them "(n = so ma)" sau nhan nganh; khong biet so ma thi giu nguyen nhan."""
        return f"{nhan} (n = {so_ma[nganh]})" if nganh in so_ma.index else nhan

    @mpl.rc_context(KIEU_HINH)
    def ve_bien_dong_theo_giai_doan(self) -> Path:
        """H1 (ve 1): slopegraph, moi nganh mot duong qua cac giai doan theo thu tu thoi gian.

        Nganh khong du ma o mot giai doan bat ky thi khong ve, ten ghi o chu thich duoi hinh.
        Duoi ten moi giai doan ghi khoang thang lay tu cau hinh; canh ten nganh ghi so ma.

        Tra ve:
            Duong dan tep PNG.

        Ngoai le:
            BangRongError: khi khong nganh nao du ma o moi giai doan.
        """
        bang = self._pt.bien_dong_theo_giai_doan()
        khong_ve = [self._nganh(n) for n in bang.index[bang.isna().any(axis=1)]]
        bang = bang.dropna()
        if bang.empty:
            raise BangRongError("bieu do H1: khong nganh nao du ma o moi giai doan")
        cac_gd = list(bang.columns)
        # so ma moi nganh o tung giai doan; nhan ghi "n = it nhat–nhieu nhat"
        so_ma = pd.DataFrame({gd: self._so_ma(gd) for gd in cac_gd}).reindex(bang.index)
        bang.columns = range(bang.shape[1])
        cot_cuoi = bang.columns[-1]
        fig = Figure(figsize=KICH_THUOC, layout="constrained")
        ax = fig.subplots()
        for nganh, dong in bang.iterrows():
            noi_bat = nganh in self._mau_nganh
            ax.plot(dong.index, dong, color=self._mau_nganh.get(nganh, MAU_DUONG_NEN), marker="o",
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
            it, nhieu = int(so_ma.loc[nganh].min()), int(so_ma.loc[nganh].max())
            n = f"{it}" if it == nhieu else f"{it}–{nhieu}"
            ax.plot([cot_cuoi + 0.04, cot_cuoi + 0.12], [y, y_nhan], color=MAU_XAM, linewidth=0.8)
            ten = ax.text(cot_cuoi + 0.14, y_nhan, f"{self._nganh(nganh)} {_so(y, 1)}",
                          va="center", color=MAU_CHU if nganh in self._mau_nganh else MAU_CHU_PHU,
                          fontweight="bold" if nganh in self._mau_nganh else "normal")
            # so ma ghi ngay sau ten, chu nho hon
            ax.annotate(f"n = {n}", (1, 0.5), xycoords=ten, xytext=(6, 0),
                        textcoords="offset points", va="center", fontsize=11, color=MAU_CHU_PHU)
        ax.set_xlim(-0.35, cot_cuoi + 1.6)  # chua cho ten nganh va so ma ben phai
        nhan_x = []
        for gd in cac_gd:
            tu, den = self._khoang_gd[gd]
            nhan_x.append(f"{textwrap.fill(self._nhan(gd), 16)}\n({tu:%m/%Y}–{den:%m/%Y})")
        ax.set_xticks(bang.columns, nhan_x)
        ax.yaxis.set_major_locator(MaxNLocator(6))
        ax.grid(axis="y", color=MAU_LUOI)
        ax.set_axisbelow(True)
        ax.set_ylabel("Độ biến động (%/năm)")
        ax.spines["left"].set_color(MAU_XAM)
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="x", length=0)
        fig.suptitle("Độ biến động lợi suất ngày (%/năm)", fontsize=20, fontweight="bold")
        chu_thich = ["n = số mã đủ điều kiện trong mỗi giai đoạn."]
        if ax.get_ylim()[0] > 0:
            chu_thich.append("Trục tung không bắt đầu từ 0.")
        if khong_ve:
            chu_thich.append(f"Không vẽ {', '.join(khong_ve)}: dưới "
                             f"{self._cfg_pt['so_ma_toi_thieu']} mã đủ thanh khoản "
                             "ở một giai đoạn.")
        fig.supxlabel(textwrap.fill(" ".join(chu_thich), 105), fontsize=12, color=MAU_CHU_PHU)
        return self._luu(fig, self._ten_tep["h1"])

    def _so_ma_soc(self) -> pd.Series:
        """So ma moi nganh trong giai doan soc; rong khi bang khong co cot kl_luu_hanh."""
        try:
            return self._pt.giam_khi_soc_hai_cach()["so_ma"]
        except ThieuCotError:
            return pd.Series(dtype="int64")

    @mpl.rc_context(KIEU_HINH)
    def ve_giam_khi_soc(self) -> Path:
        """H2 (ve 2): bieu do cham va vach, loi suat tich luy tung nganh qua giai doan soc.

        Vach noi tu 0 toi cham, cham dat tai gia tri. Nganh giam sau nhat
        o tren cung, mau cang dam giam cang sau. Duong dut la trung vi cua cac nganh trong hinh.
        Tieu de ghi khung ngay soc; ghi chu duoi hinh giai thich n.

        Tra ve:
            Duong dan tep PNG.
        """
        soc = self._pt.giam_khi_soc()
        tu, den = self._pt.khoang_soc
        fig = Figure(figsize=KICH_THUOC, layout="constrained")
        fig.get_layout_engine().set(w_pad=0.15, h_pad=0.15)  # inch, chu khong sat mep
        ax = fig.subplots()
        if len(soc):  # du lieu khong phu giai doan soc thi de khung trong
            do_dam = Normalize(-soc.max(), -soc.min())
            mau, y = THANG_DO(do_dam(-soc.to_numpy())), range(len(soc))
            ax.hlines(y, 0, soc, colors=mau, linewidth=3.2, zorder=2)
            # vien trang tach cham khoi vach va khoi duong trung vi
            ax.scatter(soc, y, s=290, color=mau, edgecolors="white", linewidths=2.5, zorder=4)
            for i, v in enumerate(soc):
                # so nam phia ngoai cham; nen trang de duong trung vi khong cat ngang chu
                ax.annotate(f"{_so(v, 1)}%", (v, i), xytext=(-16 if v <= 0 else 16, 0),
                            textcoords="offset points", ha="right" if v <= 0 else "left",
                            va="center", color=MAU_CHU_PHU, zorder=5,
                            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
            so_ma = self._so_ma_soc()
            ax.set_yticks(y, [self._kem_n(self._nganh(n), n, so_ma) for n in soc.index])
            trung_vi = soc.median()
            ax.axvline(trung_vi, color=MAU_XAM, linestyle="--", linewidth=1.5, zorder=3)
            ax.annotate(f"trung vị {len(soc)} ngành {_so(trung_vi, 1)}%", (trung_vi, 1),
                        xycoords=("data", "axes fraction"), xytext=(0, 4),
                        textcoords="offset points", ha="center", color=MAU_XAM)
            ax.set_xlim(1.15 * min(soc.min(), 0), 1.15 * max(soc.max(), 0))  # chua cho so
        ax.axvline(0, color=MAU_CHU, linewidth=1.8, zorder=3, clip_on=False)
        ax.annotate("0%", (0, 1), xycoords=("data", "axes fraction"), xytext=(0, 4),
                    textcoords="offset points", ha="center", color=MAU_CHU)
        ax.invert_yaxis()
        ax.yaxis.tick_right()  # ten nganh o phia so 0
        ax.set_xticks([])  # so da ghi canh cham
        ax.spines[["left", "bottom"]].set_visible(False)
        ax.tick_params(length=0, pad=12)
        khoang = _khoang_ngay(tu, den)
        ax.set_xlabel(f"Phiên {khoang}; n = số mã đủ thanh khoản trong ngành", labelpad=8)
        fig.suptitle(f"Lợi suất tích lũy {khoang.replace('–', '-')}", fontsize=CO_TIEU_DE,
                     fontweight="bold")
        return self._luu(fig, self._ten_tep["h2"])

    @mpl.rc_context(KIEU_HINH)
    def ve_ty_le_qua_mua(self) -> Path:
        """H3 (ve 3): ty le phien RSI vuot nguong theo thang, moi nganh mot o, chung thang do y.

        So o goc phai moi o la ty le ca giai doan; o xep giam dan theo so nay, nganh dung dau
        duoc to mau (mau cua nganh o cac hinh khac neu co), cac nganh khac to xam.
        Duong cham la ty le chung cua moi ma trong hinh.

        Tra ve:
            Duong dan tep PNG.

        Ngoai le:
            BangRongError: khi khong nganh nao du ma trong giai doan RSI.
        """
        giai_doan = self._cfg_pt["giai_doan_rsi"]
        ty_le = self._pt.ty_le_qua_mua(giai_doan)
        if ty_le.empty:
            raise BangRongError(f"bieu do H3: khong nganh nao du ma o giai doan {giai_doan}")
        theo_thang = self._pt.ty_le_qua_mua_theo_thang(giai_doan)
        muc_chung = self._pt.ty_le_qua_mua_chung(giai_doan)
        so_ma = self._so_ma(giai_doan)
        x = range(len(theo_thang))
        # ghi nam duoi moc dau va moi khi sang nam moi: "T4\n2026", "T5", ...
        nhan_x = [f"T{t.month}\n{t.year}" if i == 0 or t.month == 1 else f"T{t.month}"
                  for i, t in enumerate(theo_thang.index)]
        so_hang = math.ceil(len(ty_le) / 3)
        fig = Figure(figsize=KICH_THUOC)
        cac_truc = fig.subplots(so_hang, 3, sharex=True, sharey=True, squeeze=False).flat
        fig.subplots_adjust(left=0.1, right=0.99, top=0.86, bottom=0.17, wspace=0.16, hspace=0.36)
        ten_gd = _thuong_dau(self._nhan(giai_doan))
        fig.text(0.5, 0.955, f"Tỷ lệ phiên quá mua theo ngành, {ten_gd}",
                 ha="center", va="center", fontsize=20, fontweight="bold")
        for nganh, ax in zip(ty_le.index, cac_truc):  # ty_le truoc: zip khong nuot mat o thua
            noi_bat = nganh == ty_le.index[0]  # nganh tra loi ve 3; cac nganh khac la ngu canh
            mau = self._mau_nganh.get(nganh, MAU_NOI_BAT) if noi_bat else MAU_XAM
            y = theo_thang[nganh]
            ax.fill_between(x, y, color=mau, alpha=0.35 if noi_bat else 0.16, linewidth=0)
            ax.plot(x, y, color=mau, linewidth=4 if noi_bat else 2.4)
            ax.axhline(muc_chung, color=MAU_CHU_PHU, linestyle=":", linewidth=1.4)
            dam = "bold" if noi_bat else "normal"
            ax.set_title(self._ten_ngan(nganh), loc="left", fontsize=CO_CHU - 2, fontweight=dam)
            ax.set_title(f"{_so(ty_le[nganh], 2)}%", loc="right", fontsize=CO_CHU - 2,
                         fontweight=dam)
            if nganh in so_ma.index:  # o goc trai tren, duoi tieu de o
                ax.text(0.02, 0.97, f"n = {so_ma[nganh]}", transform=ax.transAxes, va="top",
                        fontsize=11, color=MAU_CHU_PHU)
            ax.set_xticks(x, nhan_x)
            ax.yaxis.set_major_locator(MaxNLocator(5, integer=True))
            ax.grid(axis="y", color=MAU_LUOI)
            ax.set_axisbelow(True)
            ax.spines[["left", "bottom"]].set_color(MAU_XAM)
            ax.tick_params(length=0, labelsize=11, labelleft=True)  # so truc y o moi o
        for ax in cac_truc:  # o thua o hang cuoi
            ax.set_visible(False)
        fig.text(0.022, 0.5, f"Tỷ lệ phiên RSI({self._cfg_pt['chu_ky_rsi']}) > "
                 f"{self._cfg_pt['nguong_rsi']} trong tháng (%)", rotation=90,
                 ha="center", va="center", color=MAU_CHU_PHU)
        duong_cham = Line2D([], [], color=MAU_CHU_PHU, linestyle=":", linewidth=1.8)
        fig.legend([duong_cham], [f"mức chung {_so(muc_chung, 2)}% (mọi mã trong hình)"],
                   loc="lower center", bbox_to_anchor=(0.5, 0.045), fontsize=12)
        tu, den = self._khoang_gd[giai_doan]
        fig.text(0.5, 0.025, f"Số ở góc phải mỗi ô = tỷ lệ gộp cả giai đoạn "
                 f"{_khoang_ngay(tu, den)}; n = số mã.", ha="center", va="center",
                 fontsize=12, color=MAU_CHU_PHU)
        return self._luu(fig, self._ten_tep["h3"])

    @mpl.rc_context(KIEU_HINH)
    def ve_bien_dong_truot(self) -> Path:
        """H4: bien dong truot cua nganh cao nhat va thap nhat ca ky.

        Tieu de so hai duong tren moi phien chung. Cac moc su kien trong cau hinh (ngay, mo ta)
        ve thanh duong doc, nhan ghi ngay canh duong. Mui ten chi ngay cac phien soc ra khoi
        cua so truot: duong roi o do la do cach tinh, khong phai thi truong vua on dinh.

        Tra ve:
            Duong dan tep PNG.

        Ngoai le:
            BangRongError: khi co it hon 2 nganh du ma trong ca ky.
        """
        xep_hang = self._pt.bien_dong_theo_nganh()
        if len(xep_hang) < 2:
            raise BangRongError("bieu do H4: can it nhat 2 nganh du ma trong ca ky")
        cao, thap = xep_hang.index[0], xep_hang.index[-1]
        truot = self._pt.bien_dong_truot([cao, thap])
        so_ma = self._so_ma(None)
        cua_so = self._cfg_pt["cua_so_truot"]
        fig = Figure(figsize=KICH_THUOC, layout="constrained")
        ax = fig.subplots()
        for j, nganh in enumerate((cao, thap)):
            ax.plot(truot.index, truot[nganh], color=self._mau_nganh.get(nganh, BANG_MAU[2 * j]),
                    linewidth=2, label=self._kem_n(self._nganh(nganh), nganh, so_ma))
        dinh = truot.max().max()
        if pd.notna(dinh):  # khoang trong phia tren cho chu giai va nhan moc su kien
            ax.set_ylim(bottom=0, top=1.32 * dinh)
        else:
            ax.set_ylim(bottom=0)
        ax.set_xlim(truot.index.min(), truot.index.max())
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
        self._ghi_moc_su_kien(ax)
        self._ghi_chu_cua_so(ax, truot[cao], cua_so)
        ax.set_ylabel(f"Độ biến động trượt {cua_so} phiên (%/năm)")
        ax.legend(loc="upper left", ncol=2, fontsize=12)
        hai_duong = truot[[cao, thap]].dropna()
        if len(hai_duong):
            hon = float((hai_duong[cao] > hai_duong[thap]).mean())
            tieu_de = (f"{self._nganh(cao)} luôn biến động mạnh hơn {self._nganh(thap)}"
                       if hon == 1 else f"{self._nganh(cao)} biến động mạnh hơn "
                       f"{self._nganh(thap)} ở {_so(100 * hon, 0)}% số phiên")
        else:
            tieu_de = "Độ biến động trượt của ngành cao nhất và thấp nhất cả kỳ"
        fig.suptitle(tieu_de, fontsize=CO_TIEU_DE, fontweight="bold")
        ax.set_title(f"Mỗi điểm: độ lệch chuẩn lợi suất {cua_so} phiên gần nhất, năm hoá, "
                     "trung vị các mã trong ngành", fontsize=12, color=MAU_CHU_PHU)
        return self._luu(fig, self._ten_tep["h4"])

    def _ghi_moc_su_kien(self, ax) -> None:
        """Duong doc cho moi moc su kien, nhan ghi ngang canh duong o khoang trong phia tren.

        Nhan xen ke hai tang de khong chong nhau; moc o phan ba ben phai ghi nhan ben trai duong.
        """
        x_trai, x_phai = ax.get_xlim()
        for i, (ngay, mo_ta) in enumerate(self._cfg_pt["moc_su_kien"]):
            ngay = pd.Timestamp(ngay)
            ax.axvline(ngay, color=MAU_CHU, linestyle="--", alpha=0.5, linewidth=1)
            ben_trai = mdates.date2num(ngay) > x_trai + 0.65 * (x_phai - x_trai)
            ax.annotate(f"{ngay:%d/%m/%Y}\n{mo_ta}", (ngay, 0.985 - 0.1 * (i % 2)),
                        xycoords=("data", "axes fraction"), xytext=(-5 if ben_trai else 5, 0),
                        textcoords="offset points", ha="right" if ben_trai else "left",
                        va="top", fontsize=10.5, color=MAU_CHU_PHU, zorder=5,
                        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})

    def _ghi_chu_cua_so(self, ax, duong: pd.Series, cua_so: int) -> None:
        """Chu thich ngay cac phien soc ra khoi cua so truot, neu nam trong du lieu."""
        tu, den = self._pt.khoang_soc
        ngay = duong.dropna().index
        dau, cuoi = ngay.searchsorted(tu), ngay.searchsorted(den, side="right") - 1
        if dau > cuoi or cuoi + cua_so >= len(ngay):  # khong co phien soc hoac chua ra khoi
            return
        ra_dau, ra_cuoi = ngay[dau + cua_so], ngay[cuoi + cua_so]
        ax.axvspan(ra_dau, ra_cuoi, color=MAU_XAM, alpha=0.25, linewidth=0)
        # chu o khoang trong phia duoi, ben trai vung toi; mui ten chi cho duong roi
        ax.annotate(f"{_khoang_ngay(ra_dau, ra_cuoi)}: các phiên sốc {_khoang_ngay(tu, den)}\n"
                    f"lần lượt ra khỏi cửa sổ {cua_so} phiên. Đường rơi\n"
                    "do cách tính, không phải thị trường vừa ổn định.",
                    (ra_cuoi, duong[ra_cuoi]), xytext=(ra_dau - pd.Timedelta(days=12), 0.025),
                    textcoords=("data", "axes fraction"), fontsize=11, color=MAU_CHU,
                    ha="right", va="bottom",
                    bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 2},
                    arrowprops={"arrowstyle": "->", "color": MAU_CHU_PHU, "linewidth": 1,
                                "relpos": (1, 1)})

    def ve_tat_ca(self) -> list[Path]:
        """Ve ca bon hinh.

        Tra ve:
            Danh sach duong dan theo thu tu H1..H4.

        Ngoai le:
            BangRongError: khi khong du nganh de ve mot hinh.
        """
        return [self.ve_bien_dong_theo_giai_doan(), self.ve_giam_khi_soc(),
                self.ve_ty_le_qua_mua(), self.ve_bien_dong_truot()]


class VeKhuyetTat(BoVe):
    """Ve H0: ty le dong mang tung loai khuyet tat tren tong so dong truoc lam sach.

    Loai co ten trong nhan_hien_thi.khuyet_tat.lap_lai (loi lap tren moi dong cua mot ma
    hoac mot nguon) ve o rieng, thang rieng, de loi tung phien nho van nhin thay.

    Tham so:
        chi_tiet: BoLamSach.chi_tiet, khoa "nhom/loai" -> so dong.
        so_dong_truoc: so dong bang ghep (mau so cua moi ty le).
        so_dong_sau: so dong bang sach, ghi duoi hinh.
        thu_muc_ra: thu muc luu PNG, tao neu chua co.
        cau_hinh: cung cap nhan, thu tu nhom khuyet tat va danh sach loai lap lai.

    Ngoai le:
        BangRongError: khi so_dong_truoc <= 0 hoac chi_tiet rong.
    """

    def __init__(self, chi_tiet: dict[str, int], so_dong_truoc: int, so_dong_sau: int,
                 thu_muc_ra: str | Path, cau_hinh: CauHinh) -> None:
        if so_dong_truoc <= 0 or not chi_tiet:
            raise BangRongError("bieu do khuyet tat: khong co so lieu")
        super().__init__(thu_muc_ra, cau_hinh)
        self._nhan_kt = self._nhan_hien_thi["khuyet_tat"]
        self._truoc, self._sau = so_dong_truoc, so_dong_sau
        # thu tu nhom theo cau hinh, trong nhom xep giam dan
        self._thu_tu = list(self._nhan_kt["nhom"])
        self._cac_dong = sorted(chi_tiet.items(),
                                key=lambda kv: (self._thu_tu.index(self._nhom(kv[0])), -kv[1]))

    @staticmethod
    def _nhom(khoa: str) -> str:
        return khoa.split("/")[0]

    @staticmethod
    def _so_nguyen(n: int) -> str:
        return f"{n:,}".replace(",", ".")  # 757789 -> "757.789"

    def _chia_o(self) -> list[tuple[str, list[tuple[str, int]]]]:
        """Tach cac dong thanh o "lap_lai" va o "tung_phien"; o rong bi bo."""
        lap_lai = set(self._nhan_kt.get("lap_lai") or [])
        cac_o = [("lap_lai", [kv for kv in self._cac_dong if kv[0] in lap_lai]),
                 ("tung_phien", [kv for kv in self._cac_dong if kv[0] not in lap_lai])]
        return [(ten, dong) for ten, dong in cac_o if dong]

    @mpl.rc_context(KIEU_HINH)
    def ve_ty_le_khuyet_tat(self) -> Path:
        """H0: thanh ngang, moi loai khuyet tat mot thanh, so ghi o dau thanh thay cho truc x.

        Hai o chong len nhau, moi o mot thang: loi lap theo ma/nguon va loi rieng tung phien.

        Tra ve:
            Duong dan tep PNG.
        """
        cac_o = self._chia_o()
        tieu_de_o = self._nhan_kt.get("o") or {}
        # bon loai khuyet tat lay Okabe-Ito, nhom dong bi loai la nen nen to xam
        mau_nhom = dict(zip(self._thu_tu, (*BANG_MAU, MAU_XAM)))
        fig = Figure(figsize=KICH_THUOC, layout="constrained")
        cac_truc = fig.subplots(len(cac_o), 1, squeeze=False,
                                height_ratios=[len(dong) + 0.8 for _, dong in cac_o])[:, 0]
        for ax, (ten, dong) in zip(cac_truc, cac_o):
            ty_le = [100 * so / self._truoc for _, so in dong]
            thanh = ax.barh([textwrap.fill(self._nhan_kt["loai"].get(k, k), 34) for k, _ in dong],
                            ty_le, height=0.72, color=[mau_nhom[self._nhom(k)] for k, _ in dong])
            ax.bar_label(thanh, labels=[f"{self._so_nguyen(so)} ({_so(tl, 2)}%)"
                                        for (_, so), tl in zip(dong, ty_le)],
                         padding=6, fontsize=12)
            ax.invert_yaxis()  # dong dau tien nam tren cung
            ax.set_xlim(0, 1.45 * max(ty_le))  # chua cho nhan so ben phai thanh dai nhat
            ax.set_xticks([])
            ax.spines["bottom"].set_visible(False)
            ax.spines["left"].set_color(MAU_XAM)
            ax.tick_params(axis="y", length=0, labelsize=12)
            if len(cac_o) > 1:
                ax.set_title(tieu_de_o.get(ten, ten), loc="left", fontsize=CO_CHU,
                             fontweight="bold", color=MAU_CHU_PHU)
        co_mat = {self._nhom(k) for k, _ in self._cac_dong}
        # goc duoi phai cua o tren: thanh cuoi o tren ngan nen goc nay trong
        cac_truc[0].legend(handles=[Patch(color=mau_nhom[n], label=self._nhan_kt["nhom"][n])
                                    for n in self._thu_tu if n in co_mat],
                           loc="lower right", fontsize=12)
        fig.supxlabel(f"Số dòng và tỷ lệ trên {self._so_nguyen(self._truoc)} dòng trước làm sạch, "
                      f"mỗi ô một thang (còn {self._so_nguyen(self._sau)} dòng sau làm sạch)",
                      fontsize=12, color=MAU_CHU_PHU)
        return self._luu(fig, self._ten_tep["h0"])

    def ve_tat_ca(self) -> list[Path]:
        """Ve H0.

        Tra ve:
            Danh sach mot duong dan PNG.
        """
        return [self.ve_ty_le_khuyet_tat()]


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path,
               cau_hinh: CauHinh | None = None) -> list[Path]:
    """Ve cac bieu do tra loi cau hoi.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc luu PNG; chi ghi vao day.
        cau_hinh: cau hinh dang chay; None thi dung CauHinh.mac_dinh().

    Tra ve:
        Danh sach duong dan cac tep PNG vua luu.

    Ngoai le:
        BangRongError: khi df rong hoac khong du nganh de ve mot hinh.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanNaError: khi cot gia dong cua toan gia tri thieu.
    """
    cfg = cau_hinh if cau_hinh is not None else CauHinh.mac_dinh()
    return VeBieuDo(PhanTichNganh.tu_cau_hinh(df, cfg), thu_muc_ra, cfg).ve_tat_ca()
