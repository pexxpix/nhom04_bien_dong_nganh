"""Khao sat khuyet tat tren du lieu tho (TV2, tuan 11), truoc khi viet lam_sach.py.

Chay tu goc kho:
    python khao_sat_cafef.py --khong-tai

Doc (khong sua) ba nguon trong data/raw/:
    - cafef/dieu_chinh/*.zip   tep Upto 3 san (bat buoc)
    - doanh_nghiep/nganh_*.json bo dem API HOSE (tuy chon)
    - vndirect/*_trang*.json   bo dem API VNDirect (tuy chon)

Ghi ra ket_qua/khao_sat/:
    - bang_dem_khuyet_tat.csv  moi dong mot kiem tra: loai_khuyet_tat, pham_vi, kiem_tra,
                               so_o (so o/dong bi anh huong), so_loai (so truong hop co y
                               nghia: so ma, so nhan, so phien), vi_du
    - chi_tiet.json            so lieu dai (phien mat theo ma, nhan nganh, ...)

Script doc lap voi goi bien_dong_nganh (khong can cau_hinh.yaml): tham so nam o dau tep,
phai khop voi cau_hinh.yaml khi tep do xong.
"""

import argparse
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent
THU_MUC_CAFEF = GOC / "data/raw/cafef/dieu_chinh"
THU_MUC_HOSE = GOC / "data/raw/doanh_nghiep"
THU_MUC_VND = GOC / "data/raw/vndirect"
THU_MUC_RA = GOC / "ket_qua/khao_sat"

# Khop cau_hinh.yaml (doanpython.md muc 11)
TU_NGAY, DEN_NGAY = "20230101", "20261031"
SAN = "HSX"
MAU_MA = r"[A-Z0-9]{3}"
DOI_TEN_CAFEF = {"<Ticker>": "ma_ck", "<DTYYYYMMDD>": "ngay", "<Open>": "mo",
                 "<High>": "cao", "<Low>": "thap", "<Close>": "dong_dc",
                 "<Volume>": "khoi_luong"}
COT_SO = ["mo", "cao", "thap", "dong_dc", "khoi_luong"]
DUNG_SAI_LECH_GIA = 0.01
NGUONG_NHAY_GIA = 0.15
MAU_TEN_TEP = re.compile(r"CafeF\.([A-Za-z]+)\.Upto(\d{2})\.(\d{2})\.(\d{4})\.csv$")


def vi_du(x, n: int = 10) -> str:
    """Rut gon vi du cho mot o CSV."""
    if isinstance(x, (pd.Series, pd.Index)):
        x = x.tolist()
    if isinstance(x, dict):
        x = dict(list(x.items())[:n])
    elif isinstance(x, (list, tuple, set)):
        x = list(x)[:n]
    return str(x)[:300]


class BangDem:
    """Gom cac dong ket qua khao sat."""

    def __init__(self) -> None:
        self.dong: list[dict] = []

    def them(self, loai: str, pham_vi: str, kiem_tra: str, so_o: int,
             so_loai: int | None = None, vd: object = None) -> None:
        self.dong.append({"loai_khuyet_tat": loai, "pham_vi": pham_vi,
                          "kiem_tra": kiem_tra, "so_o": int(so_o),
                          "so_loai": "" if so_loai is None else int(so_loai),
                          "vi_du": "" if vd is None else vi_du(vd)})
        print(f"  {loai:24} {kiem_tra[:60]:60} {so_o}")


def doc_cafef() -> tuple[pd.DataFrame, dict[str, set[str]], str]:
    """Doc tep san SAN day du (chuoi) va tap ma cua cac san khac.

    Tra ve:
        (bang tho san SAN da doi ten cot, {san: tap ma}, ten zip)
    """
    cac_zip = sorted(THU_MUC_CAFEF.glob("*.zip"))
    if not cac_zip:
        sys.exit(f"Loi: khong co tep zip nao trong {THU_MUC_CAFEF.as_posix()}")
    if len(cac_zip) > 1:
        print(f"Canh bao: {len(cac_zip)} tep zip, chi khao sat {cac_zip[-1].name}")
    tep = cac_zip[-1]
    bang, ma_theo_san = None, {}
    with zipfile.ZipFile(tep) as z:
        for ten in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            m = MAU_TEN_TEP.search(ten.split("/")[-1])
            if not m:
                print(f"Canh bao: ten CSV khong dung mau, bo qua: {ten}")
                continue
            san = m.group(1)
            noi_dung = io.BytesIO(z.read(ten))
            if san == SAN:
                bang = pd.read_csv(noi_dung, dtype=str, encoding="utf-8-sig",
                                   keep_default_na=False)
                bang.columns = [c.strip() for c in bang.columns]
                thieu = [c for c in DOI_TEN_CAFEF if c not in bang.columns]
                if thieu:
                    sys.exit(f"Loi: {ten} thieu cot {thieu}")
                bang = bang.rename(columns=DOI_TEN_CAFEF)[list(DOI_TEN_CAFEF.values())]
                bang["tep_nguon"] = f"{tep.name}/{ten}"
            else:  # san khac: chi can tap ma, de tim ma chuyen san
                ma = pd.read_csv(noi_dung, dtype=str, encoding="utf-8-sig",
                                 usecols=lambda c: c.strip() == "<Ticker>").iloc[:, 0]
                ma_theo_san[san] = set(ma.dropna().str.strip().str.upper())
    if bang is None:
        sys.exit(f"Loi: {tep.name} khong co CSV cua san {SAN}")
    return bang, ma_theo_san, tep.name


def doc_hose() -> pd.DataFrame | None:
    """Bang doanh nghiep tu bo dem HOSE; None neu chua co bo dem."""
    cac_tep = sorted(THU_MUC_HOSE.glob("nganh_*.json"))
    if not cac_tep:
        return None
    cac_bang = []
    for tep in cac_tep:
        noi_dung = json.loads(tep.read_text(encoding="utf-8"))
        b = pd.DataFrame(noi_dung["list"], columns=["code", "name", "outStanding"])
        b["nganh"] = noi_dung["nganh"]
        cac_bang.append(b)
    return pd.concat(cac_bang, ignore_index=True).rename(
        columns={"code": "ma_ck", "outStanding": "kl_luu_hanh"})


def doc_vndirect() -> pd.DataFrame | None:
    """Gia VNDirect tu bo dem; None neu chua co bo dem."""
    cac_tep = sorted(THU_MUC_VND.glob("*_trang*.json"))
    dong = []
    for tep in cac_tep:
        dong += json.loads(tep.read_text(encoding="utf-8"))["phan_hoi"]["data"]
    if not dong:
        return None
    return pd.DataFrame(dong)


def khao_sat_toan_tep(bang: pd.DataFrame, dem: BangDem) -> pd.DataFrame:
    """Kiem tren ca tep san SAN, roi tra phan trong pham vi (ma dung mau, trong ky)."""
    pv = f"toan tep {SAN}"
    goc = bang["ma_ck"]
    ma = goc.str.strip().str.upper()
    rong = ma == ""
    dem.them("gia_tri_thieu", pv, "ma_ck rong", rong.sum(), 1)
    so = ma.str.fullmatch(r"\d+")
    dem.them("kieu_sai", pv, "ma_ck chi gom chu so (vd '0')", so.sum(),
             ma[so].nunique(), sorted(ma[so].unique()))
    sai_mau = ~rong & ~so & ~ma.str.fullmatch(MAU_MA)
    dem.them("thong_tin", pv, f"ma khong khop mau {MAU_MA} (CCQ, ETF, chung quyen): bi loai",
             sai_mau.sum(), ma[sai_mau].nunique(), sorted(ma[sai_mau].unique()))
    lech = (goc != ma) & ~rong
    dem.them("danh_muc_chua_chuan_hoa", pv, "ma_ck co khoang trang thua / chu thuong",
             lech.sum(), goc[lech].nunique(), sorted(goc[lech].unique()))

    ngay = bang["ngay"].str.strip()
    dung_dang = ngay.str.fullmatch(r"\d{8}")
    trong_ky = ~dung_dang | ngay.between(TU_NGAY, DEN_NGAY)  # ngay hong van giu de dem
    pham_vi = bang[ma.str.fullmatch(MAU_MA) & trong_ky].copy()
    pham_vi["ma_ck"] = pham_vi["ma_ck"].str.strip().str.upper()
    return pham_vi


def khao_sat_pham_vi(b: pd.DataFrame, ma_theo_san: dict[str, set[str]], dem: BangDem,
                     ket: dict) -> pd.DataFrame:
    """Kiem tren cac dong trong pham vi; tra bang da doi kieu de kiem tiep."""
    pv = f"{b['ma_ck'].nunique()} ma {SAN} {TU_NGAY[:4]}-{DEN_NGAY[:4]}"
    ket.update(so_dong_pham_vi=len(b), so_ma_pham_vi=int(b["ma_ck"].nunique()))

    # Kieu sai
    ngay_chuoi = b["ngay"].str.strip()
    dem.them("kieu_sai", pv, "ngay la so nguyen YYYYMMDD, khong phai kieu ngay (1 dang)",
             ngay_chuoi.str.fullmatch(r"\d{8}").sum(), 1, ngay_chuoi.iloc[:1])
    ngay = pd.to_datetime(ngay_chuoi, format="%Y%m%d", errors="coerce")
    hong = ngay.isna() & (ngay_chuoi != "")
    dem.them("kieu_sai", pv, "ngay khong doc duoc voi %Y%m%d", hong.sum(),
             ngay_chuoi[hong].nunique(), b.loc[hong, ["ma_ck", "ngay"]].values.tolist())
    so = {}
    for cot in COT_SO:
        chuoi = b[cot].str.strip()
        so[cot] = pd.to_numeric(chuoi, errors="coerce")
        sai = so[cot].isna() & (chuoi != "")
        dem.them("kieu_sai", pv, f"{cot} khong doi duoc sang so", sai.sum(),
                 b.loc[sai, "ma_ck"].nunique(), chuoi[sai].unique())

    # Gia tri thieu (o rong)
    for cot in ["ngay", *COT_SO]:
        rong = b[cot].str.strip() == ""
        dem.them("gia_tri_thieu", pv, f"{cot} rong", rong.sum(),
                 b.loc[rong, "ma_ck"].nunique(), b.loc[rong, ["ma_ck", "ngay"]].values.tolist())

    # Danh muc: nhan san lay tu ten tep (HSX) khac nhan VNDirect/HOSE (HOSE)
    dem.them("danh_muc_chua_chuan_hoa", pv,
             f"nhan san tu ten tep CafeF la '{SAN}', VNDirect/HOSE ghi 'HOSE'", len(b), 1)
    chuyen_san = {s: sorted(set(b["ma_ck"]) & ma) for s, ma in ma_theo_san.items()}
    so_ma = len(set().union(*chuyen_san.values())) if chuyen_san else 0
    dem.them("thong_tin", pv, "ma HSX cung co lich su o san khac (chuyen san)", so_ma, so_ma,
             {s: m[:10] for s, m in chuyen_san.items() if m})

    # Bang da doi kieu
    sach = pd.DataFrame({"ma_ck": b["ma_ck"], "ngay": ngay, **so}).dropna(subset=["ngay"])

    # Trung trong chinh tep CafeF
    trung = sach.duplicated(["ma_ck", "ngay"], keep="first")
    dem.them("ban_ghi_trung", pv, "(ma_ck, ngay) trung trong tep CafeF - ban thua",
             trung.sum(), sach.loc[trung, "ma_ck"].nunique(),
             sach.loc[trung, "ma_ck"].unique())
    sach = sach.loc[~trung].sort_values(["ma_ck", "ngay"]).reset_index(drop=True)

    # Phien mat: so voi lich phien chung, trong khoang [phien dau, phien cuoi] cua tung ma
    lich = np.sort(sach["ngay"].unique())
    khung = sach.groupby("ma_ck")["ngay"].agg(["min", "max", "count"])
    ky_vong = (np.searchsorted(lich, khung["max"].to_numpy(), side="right")
               - np.searchsorted(lich, khung["min"].to_numpy(), side="left"))
    mat = pd.Series(ky_vong - khung["count"].to_numpy(), index=khung.index)
    mat = mat[mat > 0].sort_values(ascending=False)
    dem.them("gia_tri_thieu", pv, "phien bi mat (giua phien dau va cuoi cua ma)",
             mat.sum(), len(mat), mat.to_dict())
    ket["phien_mat_moi_ma"] = {k: int(v) for k, v in mat.items()}
    ket["so_phien_moi_ma"] = {k: int(v) for k, v in khung["count"].sort_values().items()}
    ket["so_phien_lich_chung"] = len(lich)

    # Kiem tra hop le (chi danh dau)
    dem.them("hop_le", pv, "cao < thap", (sach["cao"] < sach["thap"]).sum())
    khung_gia = ((sach["cao"] < sach[["mo", "dong_dc"]].max(axis=1))
                 | (sach["thap"] > sach[["mo", "dong_dc"]].min(axis=1)))
    dem.them("hop_le", pv, "cao < max(mo, dong) hoac thap > min(mo, dong)",
             khung_gia.sum(), sach.loc[khung_gia, "ma_ck"].nunique())
    dem.them("hop_le", pv, "gia <= 0",
             (sach[["mo", "cao", "thap", "dong_dc"]] <= 0).any(axis=1).sum())
    kl0 = sach["khoi_luong"] == 0
    dem.them("hop_le", pv, "khoi_luong = 0", kl0.sum(), sach.loc[kl0, "ma_ck"].nunique())
    ls = sach.groupby("ma_ck")["dong_dc"].pct_change(fill_method=None)
    nhay = sach.loc[ls.abs() > NGUONG_NHAY_GIA, ["ma_ck", "ngay"]].assign(ls=ls.round(3))
    dem.them("hop_le", pv, f"|loi suat ngay| > {NGUONG_NHAY_GIA:.0%} tren gia da dieu chinh",
             len(nhay), nhay["ma_ck"].nunique(),
             nhay.assign(ngay=nhay["ngay"].dt.strftime("%Y-%m-%d")).values.tolist())

    acb = sach[sach["ma_ck"] == "ACB"].tail(1)
    if len(acb):
        dem.them("thong_tin", pv, "don vi gia CafeF (dong_dc ACB phien cuoi)", 0, None,
                 [[acb["ngay"].iloc[0].strftime("%Y-%m-%d"), acb["dong_dc"].iloc[0]]])
    return sach


def khao_sat_hose(hose: pd.DataFrame, pham_vi: set[str], dem: BangDem, ket: dict) -> None:
    """Kiem bang doanh nghiep HOSE va phep ghep voi tap ma pham vi."""
    pv = "HOSE"
    phay = hose["kl_luu_hanh"].astype(str).str.contains(",", regex=False)
    dem.them("kieu_sai", pv, "kl_luu_hanh la chuoi co dau phay hang nghin", phay.sum(), 1,
             hose.loc[phay, "kl_luu_hanh"].iloc[:1])
    trung = hose["ma_ck"].duplicated()
    dem.them("ban_ghi_trung", pv, "ma_ck trung (mot ma o nhieu nganh)", trung.sum(),
             hose.loc[trung, "ma_ck"].nunique(), hose.loc[trung, "ma_ck"].unique())
    nhan = hose["nganh"].value_counts()
    dem.them("danh_muc_chua_chuan_hoa", pv, "nhan nganh tieng Anh (GICS) can anh xa",
             len(hose), len(nhan), sorted(nhan.index))
    ket["nhan_nganh"] = {k: int(v) for k, v in nhan.items()}
    khong_nganh = sorted(pham_vi - set(hose["ma_ck"]))
    dem.them("gia_tri_thieu", "ghep", "ma CafeF HSX khong co nganh trong API HOSE "
             "(da huy niem yet hoac chua phan nganh)", len(khong_nganh), len(khong_nganh),
             khong_nganh)
    ket["ma_khong_co_nganh"] = khong_nganh


def khao_sat_vndirect(vnd: pd.DataFrame, cafef: pd.DataFrame, dem: BangDem,
                      ket: dict) -> None:
    """Doi chieu bo dem VNDirect voi CafeF: don vi, trung, lech gia, phien lap duoc."""
    pv = "CafeF x VNDirect"
    v = pd.DataFrame({"ma_ck": vnd["code"].astype(str).str.strip().str.upper(),
                      "ngay": pd.to_datetime(vnd["date"], format="%Y-%m-%d",
                                             errors="coerce"),
                      "dong_dc_vnd": pd.to_numeric(vnd["adClose"], errors="coerce")})
    v = v[v["ngay"].between(pd.Timestamp(TU_NGAY), pd.Timestamp(DEN_NGAY))]
    dem.them("kieu_sai", "VNDirect", "ngay dang ISO YYYY-MM-DD, khac dang CafeF",
             len(v), 1, vnd["date"].iloc[:1])
    dem.them("danh_muc_chua_chuan_hoa", "VNDirect", "nhan san (truong floor)", len(v),
             vnd["floor"].nunique(), vnd["floor"].value_counts().to_dict())
    trung_vnd = v.duplicated(["ma_ck", "ngay"])
    dem.them("ban_ghi_trung", "VNDirect", "(ma_ck, ngay) trung trong VNDirect",
             trung_vnd.sum(), v.loc[trung_vnd, "ma_ck"].nunique())
    v = v[~trung_vnd]

    cap = cafef.merge(v, on=["ma_ck", "ngay"])
    cap["ty_so"] = cap["dong_dc_vnd"] / cap["dong_dc"]
    trung_vi = float(cap["ty_so"].median()) if len(cap) else float("nan")
    ket["ty_so_don_vi_vnd_tren_cafef"] = round(trung_vi, 4)
    dem.them("thong_tin", pv, "trung vi ty so gia VNDirect/CafeF (1 -> he_so_don_vi: 1; "
             "1000 -> 0.001)", 0, None, round(trung_vi, 4))
    dem.them("ban_ghi_trung", pv, "(ma_ck, ngay) co o ca hai nguon", len(cap),
             cap["ma_ck"].nunique())
    if 0.5 <= trung_vi <= 2:  # cung don vi moi so lech gia duoc
        lech = cap[(cap["ty_so"] - 1).abs() > DUNG_SAI_LECH_GIA]
        dem.them("ban_ghi_trung", pv, f"cap trung lech gia > {DUNG_SAI_LECH_GIA:.0%}",
                 len(lech), lech["ma_ck"].nunique(),
                 lech["ma_ck"].value_counts().head(10).to_dict())

    co_cafef = set(zip(cafef["ma_ck"], cafef["ngay"]))
    chi_vnd = v[[(m, n) not in co_cafef for m, n in zip(v["ma_ck"], v["ngay"])]]
    chi_vnd = chi_vnd[chi_vnd["ma_ck"].isin(set(cafef["ma_ck"]))]
    dem.them("gia_tri_thieu", pv, "phien CafeF khong co nhung VNDirect co (ung vien lap)",
             len(chi_vnd), chi_vnd["ma_ck"].nunique(),
             chi_vnd["ma_ck"].value_counts().head(10).to_dict())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    # shortcut: ban nay khong bao gio goi mang, chi doc bo dem; --khong-tai giu cho khop
    # lenh o doanpython.md muc 8.4. Muon tai bo dem thi chay giai doan nap cua chay.py.
    parser.add_argument("--khong-tai", action="store_true",
                        help="chi doc du lieu da co trong data/raw/ (mac dinh)")
    parser.parse_args()

    dem, ket = BangDem(), {}
    print("CafeF ...")
    tho, ma_theo_san, ten_zip = doc_cafef()
    ket["tep_cafef"] = ten_zip
    ket["so_dong_tep_hsx"] = len(tho)
    pham_vi = khao_sat_toan_tep(tho, dem)
    cafef = khao_sat_pham_vi(pham_vi, ma_theo_san, dem, ket)

    hose = doc_hose()
    print("HOSE ..." if hose is not None else "HOSE: chua co bo dem, bo qua")
    if hose is not None:
        khao_sat_hose(hose, set(cafef["ma_ck"]), dem, ket)

    vnd = doc_vndirect()
    print("VNDirect ..." if vnd is not None else "VNDirect: chua co bo dem, bo qua")
    if vnd is not None:
        khao_sat_vndirect(vnd, cafef, dem, ket)

    THU_MUC_RA.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(dem.dong).to_csv(THU_MUC_RA / "bang_dem_khuyet_tat.csv", index=False,
                                  encoding="utf-8-sig")  # utf-8-sig: Excel mo dung dau
    (THU_MUC_RA / "chi_tiet.json").write_text(
        json.dumps(ket, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Da ghi {(THU_MUC_RA / 'bang_dem_khuyet_tat.csv').relative_to(GOC).as_posix()} "
          f"({len(dem.dong)} kiem tra) va chi_tiet.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
