import pytest
import requests

import bien_dong_nganh.cau_hinh as cau_hinh

cau_hinh.CauHinh = type("CauHinh", (), {})  # tam: cau_hinh.py cua TV3 chua day

from bien_dong_nganh import nap as mo_dun_nap  # noqa: E402
from bien_dong_nganh.lop_co_so import TaiDuLieuError  # noqa: E402
from bien_dong_nganh.nap import tai_json  # noqa: E402


class PhanHoiGia:
    def __init__(self, ma: int, noi_dung: dict | None = None) -> None:
        self.status_code, self.ok, self._noi_dung = ma, ma < 400, noi_dung

    def json(self) -> dict:
        return self._noi_dung


API = {
    "user_agent": "test",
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


def test_tai_json_loi_403_khong_thu_lai(monkeypatch):
    so_lan = []
    monkeypatch.setattr(
        requests, "get", lambda *a, **k: so_lan.append(1) or PhanHoiGia(403)
    )
    with pytest.raises(TaiDuLieuError, match="403"):
        tai_json("http://x", {}, API, "thu")
    assert len(so_lan) == 1