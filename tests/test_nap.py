import json
import shutil
import zipfile
from pathlib import Path

import pandas as pd
import pytest
import requests
from bien_dong_nganh import nap_du_lieu
from bien_dong_nganh import nap as mo_dun_nap
from bien_dong_nganh.cau_hinh import CauHinh
from bien_dong_nganh.lop_co_so import (BangRongError, KhoaTrungError, TaiDuLieuError,
                                       ThieuCotError)
from bien_dong_nganh.nap import NguonGiaCafef, NguonGiaVndirect, tai_json

MAU = Path(__file__).parent / "du_lieu_mau"
ZIP = "raw/cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip"


def test_nap_du_lieu_doc_du_hai_nguon():
    bang = nap_du_lieu(MAU)
    # CafeF: 28 dong trong zip ("0", ma rong, phien 2022, ma HNX ngoai pham vi bi loc)
    # VNDirect: AAA 10 phien (2 trang) + BBB 9 phien
    assert len(bang) == 47
    assert bang["nguon"].value_counts().to_dict() == {"cafef": 28, "vndirect": 19}
    assert {"nganh", "ten_cty", "kl_luu_hanh", "dong", "gia_tran"} <= set(
        bang.columns
    )
    assert bang["tep_nguon"].str.contains(".zip/", regex=False).sum() == 28


def test_nap_du_lieu_thieu_cot_bat_buoc(tmp_path):
    ban_sao = tmp_path / "data"
    shutil.copytree(MAU, ban_sao)
    tep_zip = ban_sao / ZIP
    with zipfile.ZipFile(tep_zip) as z:
        noi_dung = {ten: z.read(ten).decode("utf-8") for ten in z.namelist()}
    with zipfile.ZipFile(tep_zip, "w") as z:
        # bo cot <Close> (cot thu 6) o moi dong
        for ten, chu in noi_dung.items():
            z.writestr(
                ten,
                "\n".join(
                    ",".join(d.split(",")[:5] + d.split(",")[6:])
                    for d in chu.splitlines()
                ),
            )
    with pytest.raises(ThieuCotError, match="<Close>"):
        nap_du_lieu(ban_sao)


def test_nap_du_lieu_ma_khong_khop_van_giu_dong():
    bang = nap_du_lieu(MAU)
    ccc = bang[bang["ma_ck"] == "CCC"]
    assert len(ccc) == 10
    assert ccc["nganh"].isna().all()


def test_nap_du_lieu_nhan_thu_muc_raw():
    # Truyen data/raw/ thay cho data/: ket qua nhu nhau
    pd.testing.assert_frame_equal(nap_du_lieu(MAU / "raw"), nap_du_lieu(MAU))


def test_nap_du_lieu_thu_muc_khong_ton_tai(tmp_path):
    with pytest.raises(BangRongError, match="khong tim thay thu muc .*raw/cafef/dieu_chinh"):
        nap_du_lieu(tmp_path / "khong_co")


def test_ma_co_phieu_tren_san_bo_ma_rac():
    # Tep HSX mau co ma "0", ma rong; ma XYZ chi o tep HNX: deu khong vao pham vi
    gia = CauHinh.mac_dinh()["nguon_gia"]
    ds = NguonGiaCafef.ma_co_phieu_tren_san(
        MAU / "raw/cafef/dieu_chinh",
        "HSX",
        "[A-Z0-9]{3}",
        gia["tu_ngay"],
        gia["den_ngay"],
        gia["cafef"]["doi_ten"],
    )
    assert ds == ["AAA", "BBB", "CCC"]


def test_nguon_gia_vndirect_doc_du_cac_trang():
    cfg = CauHinh.mac_dinh()["nguon_gia"]
    nguon = NguonGiaVndirect(
        MAU / "raw/vndirect",
        ["AAA"],
        cfg["tu_ngay"],
        cfg["den_ngay"],
        cfg["vndirect"]["doi_ten"],
    )
    bang = nguon.doc()
    assert len(bang) == 10
    assert bang["tep_nguon"].nunique() == 2  # AAA_trang001, AAA_trang002
    assert set(bang["san"]) == {"HOSE"}


class PhanHoiGia:
    def __init__(self, ma: int, noi_dung: dict | None = None) -> None:
        self.status_code, self.ok, self._noi_dung = ma, ma < 400, noi_dung

    def json(self) -> dict:
        return self._noi_dung


API = {
    "user_agent": "test",
    "thoi_gian_cho_toi_da_giay": 7,
    "so_lan_thu": 3,
    "cho_truoc_khi_thu_lai_giay": 0,
    "nghi_giua_lan_goi_giay": 0,
}


def test_tai_json_thu_lai_khi_loi_tam_thoi(monkeypatch):
    phan_hoi = [PhanHoiGia(503), PhanHoiGia(200, {"data": [1]})]
    monkeypatch.setattr(requests, "get", lambda *a, **k: phan_hoi.pop(0))
    monkeypatch.setattr(mo_dun_nap.time, "sleep", lambda s: None)
    assert tai_json("http://x", {}, API, "thu") == {"data": [1]}
    assert phan_hoi == []  # da goi dung hai lan


def test_tai_json_thoi_gian_cho_lay_tu_cau_hinh(monkeypatch):
    tham_so_goi = []
    monkeypatch.setattr(requests, "get", lambda *a, **k: tham_so_goi.append(k)
                        or PhanHoiGia(200, {"data": []}))
    tai_json("http://x", {}, API, "thu")
    assert tham_so_goi[0]["timeout"] == API["thoi_gian_cho_toi_da_giay"]


def test_tai_json_loi_403_khong_thu_lai(monkeypatch):
    so_lan = []
    monkeypatch.setattr(
        requests, "get", lambda *a, **k: so_lan.append(1) or PhanHoiGia(403)
    )
    with pytest.raises(TaiDuLieuError, match="403"):
        tai_json("http://x", {}, API, "thu")
    assert len(so_lan) == 1


def test_nap_du_lieu_ma_doanh_nghiep_trung_bao_loi(tmp_path):
    # " aaa" sau khi chuan hoa khoa trung voi "AAA": khong tu chon dong, phai dung han
    ban_sao = tmp_path / "data"
    shutil.copytree(MAU, ban_sao)
    tep = ban_sao / "raw/doanh_nghiep/nganh_138_trang001.json"
    noi_dung = json.loads(tep.read_text(encoding="utf-8"))
    noi_dung["list"].append({"code": " aaa", "name": "Cong ty AAA (ban sao)",
                             "outStanding": "1"})
    tep.write_text(json.dumps(noi_dung), encoding="utf-8")
    with pytest.raises(KhoaTrungError, match="AAA"):
        nap_du_lieu(ban_sao)
