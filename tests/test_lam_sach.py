import sys
from pathlib import Path

import pandas as pd
import pytest

GOC = Path(__file__).resolve().parents[1]
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))
from src.bien_dong_nganh.lam_sach import lam_sach, thong_ke_lam_sach
from src.bien_dong_nganh.nap import nap_du_lieu
from src.bien_dong_nganh.lop_co_so import (BangRongError, CotToanNaError, DanhMucLaError,
                                       DonViGiaError)



@pytest.fixture
def bang_ghep() -> pd.DataFrame:
    return nap_du_lieu(GOC / "tests" / "du_lieu_mau")


def test_lam_sach_bang_mau(bang_ghep):
    sach = lam_sach(bang_ghep)
    assert len(sach) == 26
    assert not sach.duplicated(["ma_ck", "ngay"]).any()
    assert pd.api.types.is_datetime64_any_dtype(sach["ngay"])
    assert set(sach["san"]) == {"HOSE"}
    # BBB 28/10 co o ca hai nguon, gia lech 2%: giu ban CafeF (nguon chinh)
    bbb = sach[(sach["ma_ck"] == "BBB") & (sach["ngay"] == "2026-10-28")]
    assert bbb["nguon"].tolist() == ["cafef"]


def test_lam_sach_lap_phien_tu_nguon_phu(bang_ghep):
    sach = lam_sach(bang_ghep)
    lap = sach[sach["lap_tu_nguon_phu"]]
    # AAA 23/10 (CafeF mat phien) va AAA 30/10 (ngay CafeF hong) lay tu VNDirect
    assert lap[["ma_ck", "ngay"]].astype(str).values.tolist() == [
        ["AAA", "2026-10-23"], ["AAA", "2026-10-30"]]
    # BBB 20/10: phien trung lien truoc (19/10) lech 10% -> tu choi, khong lap
    assert not ((sach["ma_ck"] == "BBB") & (sach["ngay"] == "2026-10-20")).any()


def test_lam_sach_bang_rong(bang_ghep):
    with pytest.raises(BangRongError):
        lam_sach(bang_ghep.iloc[0:0])


def test_lam_sach_cot_toan_gia_tri_thieu(bang_ghep):
    bang = bang_ghep.copy()
    bang["dong_dc"] = None
    with pytest.raises(CotToanNaError):
        lam_sach(bang)


def test_lam_sach_don_vi_lech_bao_loi(bang_ghep):
    bang = bang_ghep.copy()
    vnd = bang["nguon"] == "vndirect"
    for cot in ["mo", "cao", "thap", "dong_dc"]:  # gia ve dong thay vi nghin dong
        bang.loc[vnd, cot] = (pd.to_numeric(bang.loc[vnd, cot]) * 1000).astype(str)
    with pytest.raises(DonViGiaError, match="he_so_don_vi"):
        lam_sach(bang)


def test_lam_sach_khong_sua_df_dau_vao(bang_ghep):
    ban_sao = bang_ghep.copy()
    lan_1, lan_2 = lam_sach(bang_ghep), lam_sach(bang_ghep)
    pd.testing.assert_frame_equal(bang_ghep, ban_sao)
    pd.testing.assert_frame_equal(lan_1, lan_2)


def test_thong_ke_lam_sach_khop_so_tinh_tay(bang_ghep):
    # So tinh tay tu tests/du_lieu_mau/README.md, theo quy tac dem da chon (muc 10)
    mong_doi = {"gia_tri_thieu": 13, "ban_ghi_trung": 16, "kieu_sai": 68,
                "danh_muc_chuan_hoa": 65}
    assert thong_ke_lam_sach(bang_ghep, lam_sach(bang_ghep)) == mong_doi


def test_thong_ke_lam_sach_bang_da_sach(bang_ghep):
    sach = lam_sach(bang_ghep)
    assert set(thong_ke_lam_sach(sach, lam_sach(sach)).values()) == {0}


def test_lam_sach_khong_lap_phien_khoi_luong_0(bang_ghep):
    # AAA 23/10 chi co o VNDirect; neu khoi luong 0 (ma tam ngung) thi khong phai phien
    # giao dich that: bo, khong lap
    bang = bang_ghep.copy()
    dong = ((bang["ma_ck"] == "AAA") & (bang["nguon"] == "vndirect")
            & (bang["ngay"] == "2026-10-23"))
    bang.loc[dong, "khoi_luong"] = "0"
    sach = lam_sach(bang)
    assert not ((sach["ma_ck"] == "AAA") & (sach["ngay"] == "2026-10-23")).any()
    assert len(sach) == 25


def test_lam_sach_nhan_nganh_la_bao_loi(bang_ghep):
    bang = bang_ghep.copy()
    bang.loc[bang.index[0], "nganh"] = "Nganh khong ton tai"
    with pytest.raises(DanhMucLaError, match="Nganh khong ton tai"):
        lam_sach(bang)
