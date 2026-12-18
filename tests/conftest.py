import copy

import numpy as np
import pandas as pd
import pytest
import yaml

from bien_dong_nganh.cau_hinh import CauHinh


@pytest.fixture
def bang_sach() -> pd.DataFrame:
    """10 ma, 2 nganh x 5 ma, moi phien tu 01/2023 den 10/2026, deu du thanh khoan.

    'Nang luong' dao dong manh gap 3 lan va giam 3%/phien trong cac ngay lam viec 3-9/4/2025;
    'Tai chinh' tang 1%/phien sau 08/4/2026 nen RSI hay vuot 70.
    """
    rng = np.random.default_rng(0)
    ngay = pd.bdate_range("2023-01-02", "2026-10-30")
    soc = (ngay >= "2025-04-03") & (ngay <= "2025-04-09")
    sau_nang_hang = ngay >= "2026-04-08"
    cac_bang = []
    for i in range(10):
        nganh, sd = ("Tai chinh", 0.01) if i < 5 else ("Nang luong", 0.03)
        ls = rng.normal(0, sd, len(ngay))
        if nganh == "Nang luong":
            ls[soc] = -0.03
        else:
            ls[sau_nang_hang] += 0.01
        cac_bang.append(pd.DataFrame({"ma_ck": f"{nganh[0]}{i:02d}", "ngay": ngay,
                                      "dong_dc": 20 * np.cumprod(1 + ls),
                                      "khoi_luong": 100000.0, "nganh": nganh,
                                      "kl_luu_hanh": 1e6 * (i + 1)}))
    return pd.concat(cac_bang, ignore_index=True)


@pytest.fixture
def du_lieu_cau_hinh() -> dict:
    """Noi dung cau_hinh.yaml cua kho, moi test mot ban rieng de sua thoai mai."""
    chu = (CauHinh.GOC_KHO / "cau_hinh.yaml").read_text(encoding="utf-8")
    return copy.deepcopy(yaml.safe_load(chu))


@pytest.fixture
def dung_cau_hinh(tmp_path, monkeypatch):
    """Ham ghi mot cau hinh ra tep tam va cho sau ham cong khai dung tep do trong test."""
    def dat(du_lieu: dict) -> CauHinh:
        tep = tmp_path / "cau_hinh_thu.yaml"
        tep.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8")
        monkeypatch.setattr(CauHinh, "_tep_mac_dinh", tep)
        return CauHinh.mac_dinh()
    return dat
