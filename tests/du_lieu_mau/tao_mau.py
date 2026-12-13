"""Sinh bo du lieu mau cho kiem thu (chay tu goc kho): python tests/du_lieu_mau/tao_mau.py

Ba ma AAA, BBB, CCC; 10 phien 19/10 - 30/10/2026; ba nguon (CafeF zip, bo dem VNDirect,
bo dem HOSE) dung dinh dang that, co cai san loi cho buoc lam sach dem.
Moi loi cai vao duoc liet ke trong tests/du_lieu_mau/README.md. Chay lai se ghi de tep mau.
"""
import json
import zipfile
from pathlib import Path

import pandas as pd
import yaml

MAU = Path(__file__).resolve().parent
PHIEN = pd.bdate_range("2026-10-19", periods=10)  # 19/10 .. 30/10/2026
GIA_GOC = {"AAA": (20.0, 0.1), "BBB": (50.0, 0.5), "CCC": (10.0, 0.05)}


def gia_dong(ma: str, i: int) -> float:
    """Gia dong cua da dieu chinh (nghin dong) cua ma o phien thu i."""
    goc, buoc = GIA_GOC[ma]
    return round(goc + buoc * i, 2)


def tao_cafef() -> None:
    """Tep Upto: HSX (3 ma x 10 phien, co loi) va HNX (1 ma ngoai danh sach), trong mot zip."""
    dong = []
    for i in reversed(range(10)):  # CafeF sap ngay giam dan
        ngay = PHIEN[i]
        for ma in ("AAA", "BBB", "CCC"):
            if (ma, ngay.day) in {("AAA", 23), ("BBB", 20)}:
                continue  # phien CafeF bi mat
            c = gia_dong(ma, i)
            d = {"<Ticker>": ma, "<DTYYYYMMDD>": ngay.strftime("%Y%m%d"),
                 "<Open>": f"{c - 0.1:.2f}", "<High>": f"{c + 0.2:.2f}",
                 "<Low>": f"{c - 0.2:.2f}", "<Close>": f"{c:.2f}", "<Volume>": "100000"}
            if ma == "AAA" and ngay.day == 30:
                d["<DTYYYYMMDD>"] = "30/10/2026"  # ngay sai dinh dang
            if ma == "BBB" and ngay.day in (28, 29):
                d["<Open>"] = "abc"
            if ma == "BBB" and ngay.day == 27:
                d["<Volume>"] = "abc"
            if ma == "CCC" and ngay.day in (22, 26, 29):
                d["<Close>"] = ""  # gia dong rong
            dong.append(d)
    rac = {"<Open>": "1", "<High>": "1", "<Low>": "1", "<Close>": "1", "<Volume>": "1"}
    dong += [{"<Ticker>": "0", "<DTYYYYMMDD>": "20261030", **rac},
             {"<Ticker>": "", "<DTYYYYMMDD>": "20261030", **rac},
             {"<Ticker>": "AAA", "<DTYYYYMMDD>": "20221230", **rac}]  # ngoai ky
    hsx = pd.DataFrame(dong).to_csv(index=False)
    hnx = pd.DataFrame([{"<Ticker>": "XYZ", "<DTYYYYMMDD>": "20261030", **rac}]).to_csv(index=False)
    thu_muc = MAU / "raw/cafef/dieu_chinh"
    thu_muc.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(thu_muc / "CafeF.SolieuGD.Upto26112026.zip", "w",
                         zipfile.ZIP_DEFLATED) as z:
        z.writestr("CafeF.HSX.Upto26.11.2026.csv", hsx)
        z.writestr("CafeF.HNX.Upto26.11.2026.csv", hnx)


def tao_vndirect(he_so: float) -> None:
    """Bo dem VNDirect: AAA du 10 phien (2 trang), BBB thieu 21/10, khong co CCC.

    Moi tep la nguyen phan hoi cua API (khong boc them ngay tai).

    Tham so:
        he_so: nguon_gia.vndirect.he_so_don_vi; gia ghi ra = gia nghin dong / he_so.
    """
    thu_muc = MAU / "raw/vndirect"
    thu_muc.mkdir(parents=True, exist_ok=True)
    for tep in thu_muc.glob("*.json"):
        tep.unlink()
    for ma, kich_thuoc in (("AAA", 5), ("BBB", 10)):
        ban_ghi = []
        for i, ngay in enumerate(PHIEN):
            if ma == "BBB" and ngay.day == 21:
                continue
            c = gia_dong(ma, i)
            if ma == "BBB" and ngay.day == 28:
                c = round(c * 1.02, 4)  # trung khoa, lech gia 2%
            if ma == "BBB" and ngay.day == 19:
                c = round(c * 1.10, 4)  # lech co so dieu chinh 10%
            tran = c * (0.99 if (ma, ngay.day) == ("BBB", 29) else 1.05)  # 29/10 vuot tran
            v = {"code": ma, "date": ngay.strftime("%Y-%m-%d"), "time": "15:00:00",
                 "floor": "HOSE", "type": "STOCK", "basicPrice": c, "ceilingPrice": tran,
                 "floorPrice": c * 0.95, "open": c - 0.1, "high": c + 0.2, "low": c - 0.2,
                 "close": c, "average": c, "adOpen": c - 0.1, "adHigh": c + 0.2,
                 "adLow": c - 0.2, "adClose": c, "adAverage": c, "nmVolume": 100000.0,
                 "nmValue": c * 1e5, "ptVolume": 0.0, "ptValue": 0.0, "change": 0.0,
                 "adChange": 0.0, "pctChange": 0.0}
            for k in ("basicPrice", "ceilingPrice", "floorPrice", "open", "high", "low",
                      "close", "average", "adOpen", "adHigh", "adLow", "adClose", "adAverage"):
                v[k] = round(v[k] / he_so, 4)  # don vi cua API
            ban_ghi.append(v)
        so_trang = -(-len(ban_ghi) // kich_thuoc)  # chia lam tron len
        for t in range(so_trang):
            phan_hoi = {"data": ban_ghi[t * kich_thuoc:(t + 1) * kich_thuoc],
                        "currentPage": t + 1, "size": kich_thuoc,
                        "totalElements": len(ban_ghi), "totalPages": so_trang}
            (thu_muc / f"{ma}_trang{t + 1:03d}.json").write_text(
                json.dumps(phan_hoi), encoding="utf-8")


def tao_hose() -> None:
    """Bo dem HOSE: AAA, BBB nganh Financials; co y thieu CCC."""
    thu_muc = MAU / "raw/doanh_nghiep"
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "nhom_nganh.json").write_text(
        json.dumps({"data": {"list": [{"id": 138, "name": "Financials"}]}}), encoding="utf-8")
    (thu_muc / "nganh_138_trang001.json").write_text(json.dumps(
        {"nganh": "Financials", "paging": {"totalPages": 1},
         "list": [{"code": "AAA", "name": "Cong ty AAA", "outStanding": "21,380,521"},
                  {"code": "BBB", "name": "Cong ty BBB", "outStanding": "1,000,000"}]}),
        encoding="utf-8")


def doc_he_so_vndirect() -> float:
    """He so don vi VNDirect tu cau_hinh.yaml o goc kho; chua co tep thi dung 1."""
    tep = MAU.parents[1] / "cau_hinh/cau_hinh.yaml"
    if not tep.exists():
        # shortcut: cau_hinh.yaml (TV3) chua co thi gia mac dinh nghin dong; co roi thi chay lai
        print(f"canh bao: khong thay {tep.as_posix()}, dung he_so_don_vi = 1")
        return 1.0
    cfg = yaml.safe_load(tep.read_text(encoding="utf-8"))
    return float(cfg["nguon_gia"]["vndirect"]["he_so_don_vi"])


if __name__ == "__main__":
    tao_cafef()
    tao_vndirect(doc_he_so_vndirect())
    tao_hose()
    tong = sum(p.stat().st_size for p in MAU.rglob("*") if p.is_file())
    print(tao_cafef())
    print(f"da tao tep mau, tong {tong / 1024:.1f} KB")
