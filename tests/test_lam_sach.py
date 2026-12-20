from pathlib import Path

import pandas as pd
import pytest

from bien_dong_nganh import lam_sach, nap_du_lieu, thong_ke_lam_sach
from bien_dong_nganh.lop_co_so import (BangRongError, CotToanNaError, DanhMucLaError,
                                       DonViGiaError, ThieuCotError)

MAU = Path(__file__).parent / "du_lieu_mau"


@pytest.fixture
def bang_ghep() -> pd.DataFrame:
    return nap_du_lieu(MAU)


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


def test_lam_sach_thieu_cot_bat_buoc(bang_ghep):
    with pytest.raises(ThieuCotError, match="tep_nguon"):
        lam_sach(bang_ghep.drop(columns="tep_nguon"))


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


def test_lam_sach_chi_so_trung(bang_ghep):
    # Noi tung nguon quen ignore_index: chi so lap lai. Bo dong theo nhan khong duoc keo theo
    # dong khac cung nhan.
    tung_nguon = [bang_ghep[bang_ghep["nguon"] == nguon].reset_index(drop=True)
                  for nguon in bang_ghep["nguon"].unique()]
    noi = pd.concat(tung_nguon)
    toan_0 = bang_ghep.set_axis([0] * len(bang_ghep), axis=0)
    mong_doi = lam_sach(bang_ghep)
    for bang in (noi, toan_0):
        assert len(bang) == 47 and bang.index.has_duplicates
        pd.testing.assert_frame_equal(lam_sach(bang), mong_doi)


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


def test_chi_tiet_cong_lai_bang_bon_bo_dem(bang_ghep):
    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.lam_sach import BoLamSach
    bo = BoLamSach(CauHinh.mac_dinh())
    sach = bo.chay(bang_ghep)
    tong: dict[str, int] = {}
    for khoa, so in bo.chi_tiet.items():
        nhom = khoa.split("/")[0]
        tong[nhom] = tong.get(nhom, 0) + so
    # moi loai con thuoc dung mot bo dem; "bo_dong" la dong bi loai ngoai bon bo dem
    for khoa, so in bo.thong_ke.thanh_dict().items():
        assert tong.get(khoa, 0) == so
    # so dong bi loai dem du: truoc - sau = trung + bo_dong + thieu gia/ngay
    bi_loai = (bo.thong_ke["ban_ghi_trung"] + tong.get("bo_dong", 0)
               + bo.chi_tiet.get("gia_tri_thieu/thieu_gia_hoac_ngay", 0))
    assert len(bang_ghep) - len(sach) == bi_loai


def test_lam_sach_bo_phien_nguon_phu_khoi_luong_rong(bang_ghep):
    # AAA 23/10 chi co o VNDirect; khoi luong rong thi khong biet co giao dich khong: bo,
    # khong lap, va dem rieng voi dong khoi luong 0 (NaN > 0 la False, phai viet tuong minh)
    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.lam_sach import BoLamSach
    bang = bang_ghep.copy()
    dong = ((bang["ma_ck"] == "AAA") & (bang["nguon"] == "vndirect")
            & (bang["ngay"] == "2026-10-23"))
    bang.loc[dong, "khoi_luong"] = pd.NA
    bo = BoLamSach(CauHinh.mac_dinh())
    sach = bo.chay(bang)
    assert not ((sach["ma_ck"] == "AAA") & (sach["ngay"] == "2026-10-23")).any()
    assert len(sach) == 25
    assert bo.chi_tiet["bo_dong/khoi_luong_rong"] == 1
    assert "bo_dong/khong_khop_lenh" not in bo.chi_tiet


def test_lam_sach_giu_dong_nguon_chinh_khoi_luong_rong(bang_ghep):
    # BBB 27/10 CafeF co <Volume> = "abc" -> NaN: dong nguon chinh van giu, gia van dung
    sach = lam_sach(bang_ghep)
    bbb = sach[(sach["ma_ck"] == "BBB") & (sach["ngay"] == "2026-10-27")]
    assert len(bbb) == 1
    assert bbb["khoi_luong"].isna().all()
    assert bbb["dong_dc"].tolist() == [53.0]


def test_buoc_nhay_chi_gan_co_khong_sua_gia(bang_ghep):
    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.lam_sach import BoLamSach
    cfg = CauHinh.mac_dinh()
    bang = bang_ghep.copy()
    # BBB 21/10 (CafeF): 50 -> 55 = +10% so voi 19/10, noi qua phien mat 20/10;
    # 21/10 -> 22/10: 55 -> 51,5 = -6,4%, duoi nguong
    dong = (bang["ma_ck"] == "BBB") & (bang["nguon"] == "cafef") & (bang["ngay"] == "20261021")
    assert dong.sum() == 1
    bang.loc[dong, "dong_dc"] = "55"
    bo = BoLamSach(cfg)
    sach = bo.chay(bang)
    nhay = bo.buoc_nhay
    assert nhay[["ma_ck", "ngay", "ngay_truoc"]].astype(str).values.tolist() == [
        ["BBB", "2026-10-21", "2026-10-19"]]
    assert nhay["loi_suat"].iloc[0] == pytest.approx(0.10)
    assert nhay["so_phien_cach"].iloc[0] == 2
    assert (nhay["loi_suat"].abs() > cfg["kiem_tra"]["nguong_nhay_gia"]).all()
    # chi gan co: gia trong bang sach giu nguyen, so dong khong doi
    gia = sach.loc[(sach["ma_ck"] == "BBB") & (sach["ngay"] == "2026-10-21"), "dong_dc"]
    assert gia.tolist() == [55.0]
    assert len(sach) == 26
    # thuoc tinh tra ban sao
    nhay["loi_suat"] = 0.0
    assert bo.buoc_nhay["loi_suat"].iloc[0] == pytest.approx(0.10)


def test_buoc_nhay_bang_mau_rong(bang_ghep):
    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.lam_sach import COT_BUOC_NHAY, BoLamSach
    bo = BoLamSach(CauHinh.mac_dinh())
    bo.chay(bang_ghep)
    assert bo.buoc_nhay.empty
    assert list(bo.buoc_nhay.columns) == COT_BUOC_NHAY


def test_lam_sach_dung_cau_hinh_truyen_vao(bang_ghep, tmp_path, monkeypatch):
    # Truyen cau hinh tuong minh: khong duoc doc tep mac dinh o bat ky dau
    import yaml

    from bien_dong_nganh.cau_hinh import CauHinh
    from bien_dong_nganh.lam_sach import BoLamSach, ThongKeLamSach
    du_lieu = yaml.safe_load((CauHinh.GOC_KHO / "cau_hinh.yaml").read_text(encoding="utf-8"))
    du_lieu["nhan_chua_phan_loai"] = "Nhan thu"
    tep = tmp_path / "khac.yaml"
    tep.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8")
    cfg = CauHinh.tu_tep(tep)

    def cam_goi():
        raise AssertionError("khong duoc goi CauHinh.mac_dinh() khi da truyen cau hinh")
    monkeypatch.setattr(CauHinh, "mac_dinh", cam_goi)
    sach = BoLamSach(cfg).chay(bang_ghep)
    assert set(sach.loc[sach["ma_ck"] == "CCC", "nganh"]) == {"Nhan thu"}
    assert ThongKeLamSach.tu_hai_bang(bang_ghep, sach, cfg)["gia_tri_thieu"] == 13
