import numpy as np
import pandas as pd
import pytest

from bien_dong_nganh import tong_hop, tra_loi_cau_hoi, ve_bieu_do
from bien_dong_nganh.cau_hinh import CauHinh
from bien_dong_nganh.lop_co_so import (BangRongError, CauHinhError, ChiBao, CotToanNaError,
                                       ThieuCotError)
from bien_dong_nganh.phan_tich import (BienDongTruot, LoiSuatNgay, PhanTichDoNhay,
                                       PhanTichNganh, Rsi)


def test_tong_hop_theo_nganh(bang_sach):
    bang = tong_hop(bang_sach, ["nganh"])
    so_ngay = bang_sach["ngay"].nunique()
    assert len(bang) == 2
    assert {"trung_vi", "do_lech_chuan", "so_phien"} <= set(bang.columns)
    assert (bang["so_phien"] == 5 * (so_ngay - 1)).all()  # phien dau moi ma khong co loi suat


def test_tong_hop_theo_giai_doan_va_nganh(bang_sach):
    bang = tong_hop(bang_sach, ["giai_doan", "nganh"])
    assert len(bang) == 4 * 2  # 4 giai doan x 2 nganh
    soc = bang[bang["giai_doan"] == "soc_thue_doi_ung"]
    assert (soc["so_phien"] == 5 * 5).all()  # 3-9/4/2025: 5 ngay lam viec (gia)


def test_tong_hop_cot_khong_ton_tai(bang_sach):
    with pytest.raises(ThieuCotError):
        tong_hop(bang_sach, ["khong_co"])


def test_tong_hop_danh_sach_cot_rong(bang_sach):
    with pytest.raises(ThieuCotError, match="rong"):
        tong_hop(bang_sach, [])


def test_tong_hop_bang_rong(bang_sach):
    with pytest.raises(BangRongError):
        tong_hop(bang_sach.iloc[0:0], ["nganh"])


def test_tong_hop_cot_gia_toan_thieu(bang_sach):
    with pytest.raises(CotToanNaError, match="dong_dc"):
        tong_hop(bang_sach.assign(dong_dc=np.nan), ["nganh"])


def test_tra_loi_cau_hoi_du_khoa(bang_sach):
    kq = tra_loi_cau_hoi(bang_sach)
    assert len(kq) == 3 * 5 + 2 + 2  # 3 giai doan do bien dong + soc + RSI
    for gd in ("hau_khung_hoang_trai_phieu", "cho_nang_hang", "sau_xac_nhan_nang_hang"):
        assert kq[f"{gd}_nganh_bien_dong_cao_nhat"] == "Nang luong"
        assert kq[f"{gd}_ty_so_cao_tren_thap"] >= 1
    assert kq["soc_thue_nganh_giam_sau_nhat"] == "Nang luong"
    assert kq["nang_hang_nganh_qua_mua_nhieu_nhat"] == "Tai chinh"


def test_tra_loi_cau_hoi_mot_nganh(bang_sach):
    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(bang_sach[bang_sach["nganh"] == "Tai chinh"])


def test_tra_loi_cau_hoi_bo_ma_it_phien(bang_sach):
    # Ma moi niem yet (50 phien, dao dong cuc manh) duoi so_phien_toi_thieu: khong doi ket qua
    ngay = bang_sach["ngay"].drop_duplicates().iloc[-50:]
    gia = 20 * np.cumprod(1 + np.random.default_rng(1).normal(0, 0.2, 50))
    moi = pd.DataFrame({"ma_ck": "N99", "ngay": ngay.to_numpy(), "dong_dc": gia,
                        "khoi_luong": 100000.0, "nganh": "Nang luong"})
    assert tra_loi_cau_hoi(pd.concat([bang_sach, moi])) == tra_loi_cau_hoi(bang_sach)


def test_tra_loi_cau_hoi_bo_ma_kem_thanh_khoan(bang_sach):
    # Ma du phien nhung khoi luong 0 o mot nua so phien, dao dong cuc manh: khong doi ket qua
    ngay = bang_sach["ngay"].drop_duplicates().to_numpy()
    gia = 20 * np.cumprod(1 + np.random.default_rng(2).normal(0, 0.2, len(ngay)))
    moi = pd.DataFrame({"ma_ck": "N98", "ngay": ngay, "dong_dc": gia,
                        "khoi_luong": np.where(np.arange(len(ngay)) % 2 == 0, 0.0, 1000.0),
                        "nganh": "Tai chinh"})
    assert "N98" not in PhanTichNganh.mac_dinh(pd.concat([bang_sach, moi])).ma_thanh_khoan()
    assert tra_loi_cau_hoi(pd.concat([bang_sach, moi])) == tra_loi_cau_hoi(bang_sach)


def test_giam_khi_soc_khop_tinh_tay(bang_sach):
    # Nang luong giam 3%/phien x 5 phien: 0,97^5 - 1 = -14,13%
    pt = PhanTichNganh.mac_dinh(bang_sach)
    soc = pt.giam_khi_soc()
    assert soc.index[0] == "Nang luong"
    assert soc.iloc[0] == pytest.approx((0.97 ** 5 - 1) * 100)
    # H3: ty le theo thang gop lai (moi ma du moi phien) phai bang ty le ca giai doan
    gd = "sau_xac_nhan_nang_hang"
    so_phien = bang_sach[bang_sach["ngay"] >= "2026-04-08"].groupby(
        bang_sach["ngay"].dt.to_period("M"))["ngay"].nunique()
    gop = pt.ty_le_qua_mua_theo_thang(gd).mul(so_phien, axis=0).sum() / so_phien.sum()
    assert gop.to_dict() == pytest.approx(pt.ty_le_qua_mua(gd).to_dict())
    assert pt.ty_le_qua_mua_chung(gd) == pytest.approx(gop.mean())  # hai nganh cung 5 ma


def test_rsi_khop_so_tinh_tay():
    # Chuoi mau kinh dien cua StockCharts; tinh tay bang vong lap theo dinh nghia Wilder
    gia = pd.Series([44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08,
                     45.89, 46.03, 45.61, 46.28, 46.28, 46.00, 46.03, 46.41, 46.22, 45.64])
    d = np.diff(gia.to_numpy())
    tang, giam = np.clip(d, 0, None), np.clip(-d, 0, None)
    tb_tang, tb_giam = tang[:14].mean(), giam[:14].mean()
    tay = [100 - 100 / (1 + tb_tang / tb_giam)]
    for i in range(14, len(d)):
        tb_tang = (tb_tang * 13 + tang[i]) / 14
        tb_giam = (tb_giam * 13 + giam[i]) / 14
        tay.append(100 - 100 / (1 + tb_tang / tb_giam))
    rsi = Rsi(14).tinh(gia)
    assert rsi.iloc[:14].isna().all()
    np.testing.assert_allclose(rsi.iloc[14:].to_numpy(), tay, atol=1e-4)


def test_bien_dong_truot_khop_tinh_tay():
    gia = pd.Series([10.0, 11.0, 12.1, 12.1, 11.0])
    loi_suat = np.diff(gia) / gia.to_numpy()[:-1]  # 10%; 10%; 0%; -9,09%
    bd = BienDongTruot(cua_so=3, so_phien_nam=250).tinh(gia)
    assert bd.iloc[:3].isna().all()  # chua du 3 loi suat
    tay = [np.std(loi_suat[i:i + 3], ddof=1) * np.sqrt(250) * 100 for i in (0, 1)]
    assert bd.iloc[3:].tolist() == pytest.approx(tay)


def test_loi_suat_qua_phien_mat_khop_tinh_tay():
    # Lich 5 phien; ma A mat phien 3 nen loi suat 4 noi phien 2 voi phien 4 (2 ngay)
    lich = pd.DatetimeIndex(pd.bdate_range("2025-01-06", periods=5))
    ngay = pd.Series(lich[[0, 1, 3, 4, 0, 1, 2, 3, 4]])
    ma = pd.Series(["A"] * 4 + ["B"] * 5)
    gia = pd.Series([10.0, 11.0, 12.1, 12.1, 5.0, 5.5, 5.5, 4.4, 4.4])
    loi_suat = gia.groupby(ma).transform(LoiSuatNgay().tinh)
    cach = LoiSuatNgay.so_phien_cach(ngay, ma, lich)
    assert cach.tolist()[:4] == pytest.approx([np.nan, 1, 2, 1], nan_ok=True)
    kq = LoiSuatNgay.bo_qua_phien_mat(loi_suat, ngay, ma, lich)
    # A: NaN; 10%; NaN (12,1/11 - 1 = 10% qua 2 ngay, bi bo); 0%.  B du phien: giu nguyen
    assert kq.tolist() == pytest.approx([np.nan, 0.1, np.nan, 0.0,
                                         np.nan, 0.1, 0.0, -0.2, 0.0], nan_ok=True)


def test_phan_tich_bo_loi_suat_qua_phien_mat(bang_sach):
    # Bo 3 phien cua T00 (giu dong ma khac): lich van du nho cac ma con lai
    mat = bang_sach["ngay"].isin(pd.to_datetime(["2023-03-01", "2024-05-02", "2024-05-03"]))
    bang = bang_sach[~((bang_sach["ma_ck"] == "T00") & mat)]
    pt = PhanTichNganh.mac_dinh(bang)
    t00 = pt._bang[pt._bang["ma_ck"] == "T00"].set_index("ngay")
    assert np.isnan(t00.loc["2023-03-02", "loi_suat"])  # noi 28/2 voi 2/3
    assert np.isnan(t00.loc["2024-05-06", "loi_suat"])  # noi 1/5 voi 6/5
    assert t00["loi_suat"].isna().sum() == 3  # phien dau + 2 khoang trong
    gia = t00["dong_dc"]
    assert t00.loc["2024-05-07", "loi_suat"] == pytest.approx(
        gia["2024-05-07"] / gia["2024-05-06"] - 1)
    # RSI va bien dong truot van tinh tren chuoi gia: khong co NaN moi giua chuoi
    assert t00["rsi_14"].iloc[14:].notna().all()
    assert t00["bien_dong_60"].iloc[60:].notna().all()
    # Tat khoa: lai cach tinh cu
    cfg = CauHinh.mac_dinh().voi_phan_tich({"bo_loi_suat_qua_phien_mat": False})
    cu = PhanTichNganh.tu_cau_hinh(bang, cfg)._bang
    cu = cu[cu["ma_ck"] == "T00"].set_index("ngay")
    assert cu.loc["2023-03-02", "loi_suat"] == pytest.approx(
        gia["2023-03-02"] / gia["2023-02-28"] - 1)
    assert cu["loi_suat"].isna().sum() == 1


def test_bo_dem_goi_lai_cung_gia_tri_va_khong_bi_sua(bang_sach):
    pt = PhanTichNganh.mac_dinh(bang_sach)
    gd = "cho_nang_hang"
    ma, theo_ma = pt.ma_thanh_khoan(gd), pt.bien_dong_theo_ma(gd)
    soc, xep_hang, kq = pt.giam_khi_soc_hai_cach(), pt.bang_xep_hang(), pt.tra_loi()
    assert isinstance(ma, frozenset)
    # Sua ket qua tra ve: lan goi sau khong doi
    theo_ma["bien_dong_pct_nam"] = 0.0
    theo_ma.loc[theo_ma.index[:3], "nganh"] = "khac"
    soc["trung_vi_pct"] = 0.0
    xep_hang.loc[:, "so_ma"] = -1
    ty_le, theo_nganh = pt.ty_le_qua_mua(gd), pt.bien_dong_theo_nganh(gd)
    ty_le.iloc[:] = 0.0
    theo_nganh.iloc[:] = 0.0
    assert pt.ma_thanh_khoan(gd) == ma
    pd.testing.assert_frame_equal(pt.bien_dong_theo_ma(gd),
                                  PhanTichNganh.mac_dinh(bang_sach).bien_dong_theo_ma(gd))
    assert (pt.giam_khi_soc_hai_cach()["trung_vi_pct"] != 0).all()
    assert (pt.bang_xep_hang()["so_ma"] == 5).all()
    assert pt.tra_loi() == kq
    assert (pt.ty_le_qua_mua(gd) > 0).all() and (pt.bien_dong_theo_nganh(gd) > 0).all()
    # Bo dem thuc su dung lai: cung khoa, cung doi tuong
    assert pt._loc_xep_hang(gd) is pt._loc_xep_hang(gd)


def test_voi_cau_hinh_giong_dung_lai_tu_dau(bang_sach, du_lieu_cau_hinh):
    # Moi phuong an do nhay cua kho + doi giai doan: dung lai chi bao cho ket qua nhu dung moi
    cfg = CauHinh(du_lieu_cau_hinh)
    goc = PhanTichNganh.tu_cau_hinh(bang_sach, cfg)
    cac_phuong_an = [*cfg["do_nhay"].values(),
                     {"ma_loai_tru": ["N05", "T01"], "so_ma_toi_thieu": 4},
                     {"cua_so_truot": 20, "so_phien_nam": 252},
                     {"bo_loi_suat_qua_phien_mat": False}]
    for thay_doi in cac_phuong_an:
        cfg_moi = cfg.voi_phan_tich(thay_doi)
        moi = goc.voi_cau_hinh(cfg_moi)
        tu_dau = PhanTichNganh.tu_cau_hinh(bang_sach, cfg_moi)
        assert moi.tra_loi() == tu_dau.tra_loi(), thay_doi
        # moi._bang co them cot chi bao cu (vd rsi_14 canh rsi_21): so tren cot cua tu_dau
        pd.testing.assert_frame_equal(moi._bang[tu_dau._bang.columns], tu_dau._bang)
    # ban goc khong bi doi
    assert goc.tra_loi() == PhanTichNganh.tu_cau_hinh(bang_sach, cfg).tra_loi()


def test_ham_cong_khai_theo_cau_hinh_mac_dinh(bang_sach, du_lieu_cau_hinh, dung_cau_hinh):
    goc = tra_loi_cau_hoi(bang_sach)
    du_lieu_cau_hinh["phan_tich"]["nguong_rsi"] = 95
    dung_cau_hinh(du_lieu_cau_hinh)
    kq = tra_loi_cau_hoi(bang_sach)
    assert kq["nang_hang_ty_le_phien_qua_mua_phan_tram"] < goc[
        "nang_hang_ty_le_phien_qua_mua_phan_tram"]
    du_lieu_cau_hinh["phan_tich"]["giai_doan"].append(["them", "2026-10-01", "2026-10-30"])
    dung_cau_hinh(du_lieu_cau_hinh)
    bang = tong_hop(bang_sach, ["giai_doan"])
    assert "them" in set(bang["giai_doan"])


def test_them_chi_bao_khong_sua_phan_tich(bang_sach):
    # Them mot lop con moi cua ChiBao: PhanTichNganh dung duoc ngay, khong sua dong nao
    class DuongTrungBinh(ChiBao):
        ten_cot = "sma_20"

        def tinh(self, gia: pd.Series) -> pd.Series:
            return gia.rolling(20).mean()

    pt = PhanTichNganh(bang_sach, [LoiSuatNgay(), DuongTrungBinh()], CauHinh.mac_dinh())
    trung_binh = pt._bang.loc[pt._bang["ma_ck"] == "T00", ["sma_20", "dong_dc"]]
    assert trung_binh["sma_20"].iloc[:19].isna().all()
    assert trung_binh["sma_20"].iloc[19] == pytest.approx(trung_binh["dong_dc"].iloc[:20].mean())


def test_giam_khi_soc_hai_cach_khop_tinh_tay(bang_sach):
    # N09 co 100 lan so co phieu cua cac ma khac va chi giam 1%/phien
    bang = bang_sach.copy()
    bang["kl_luu_hanh"] = np.where(bang["ma_ck"] == "N09", 1e8, 1e6)
    soc = bang["ngay"].between("2025-04-03", "2025-04-09") & (bang["ma_ck"] == "N09")
    truoc = bang[(bang["ngay"] == "2025-04-02")].set_index("ma_ck")["dong_dc"]
    bang.loc[soc, "dong_dc"] = truoc["N09"] * 0.99 ** np.arange(1, 6)
    kq = PhanTichNganh.mac_dinh(bang).giam_khi_soc_hai_cach().loc["Nang luong"]
    von = truoc[truoc.index.str.startswith("N")] * np.array([1e6] * 4 + [1e8])
    giam = np.array([0.97 ** 5 - 1] * 4 + [0.99 ** 5 - 1]) * 100
    assert kq["so_ma"] == 5 and kq["ma_lon_nhat"] == "N09"
    assert kq["trung_vi_pct"] == pytest.approx(giam[0])
    assert kq["theo_von_hoa_pct"] == pytest.approx((von * giam).sum() / von.sum())
    assert kq["ty_trong_ma_lon_nhat_pct"] == pytest.approx(von["N09"] / von.sum() * 100)
    assert kq["tich_luy_ma_lon_nhat_pct"] == pytest.approx(giam[-1])


def test_bang_xep_hang_khop_tra_loi(bang_sach):
    pt = PhanTichNganh.mac_dinh(bang_sach)
    bang, kq = pt.bang_xep_hang(), pt.tra_loi()
    assert len(bang) == 4 * 2  # 3 giai doan va ca ky, moi noi 2 nganh
    assert (bang["so_ma"] == 5).all()
    dau = bang[bang["giai_doan"] == "cho_nang_hang"].iloc[0]
    assert dau["nganh"] == kq["cho_nang_hang_nganh_bien_dong_cao_nhat"]
    assert round(dau["bien_dong_pct_nam"], 2) == kq[
        "cho_nang_hang_bien_dong_cao_nhat_phan_tram_nam"]


def test_do_nhay_chi_doi_khoa_da_khai(bang_sach, du_lieu_cau_hinh):
    du_lieu_cau_hinh["do_nhay"] = {"rsi_95": {"nguong_rsi": 95}}
    cfg = CauHinh(du_lieu_cau_hinh)
    bang = PhanTichDoNhay(bang_sach, cfg).chay()
    assert bang.index.tolist() == ["goc", "rsi_95"]
    assert bang.loc["goc"].to_dict() == tra_loi_cau_hoi(bang_sach)
    cot_rsi = "nang_hang_ty_le_phien_qua_mua_phan_tram"
    assert bang.loc["rsi_95", cot_rsi] < bang.loc["goc", cot_rsi]
    ve_1 = [c for c in bang.columns if "bien_dong" in c]
    assert bang.loc["rsi_95", ve_1].equals(bang.loc["goc", ve_1])
    assert cfg["phan_tich"]["nguong_rsi"] == 70  # cau hinh goc khong bi sua


def test_sau_ham_cong_khai_voi_cau_hinh_khac(bang_sach, du_lieu_cau_hinh, dung_cau_hinh,
                                              tmp_path):
    # Moc thoi gian, ten giai doan, nguong va so ma toi thieu deu doi: ket qua theo cau hinh moi
    du_lieu_cau_hinh["phan_tich"].update(
        giai_doan=[["dau_ky", "2023-01-02", "2024-06-30"], ["cu_soc", "2025-04-03", "2025-04-04"],
                   ["cuoi_ky", "2025-07-01", "2026-06-30"]],
        giai_doan_soc="cu_soc", giai_doan_rsi="cuoi_ky", chu_ky_rsi=7, nguong_rsi=65,
        so_ma_toi_thieu=3, so_phien_toi_thieu=50, cua_so_truot=10,
        moc_su_kien=[["2025-04-03", "moc thu"]])
    dung_cau_hinh(du_lieu_cau_hinh)
    bang = bang_sach[~bang_sach["ma_ck"].isin(["T00", "T01", "N05", "N06"])]  # con 3 ma/nganh
    assert set(tong_hop(bang, ["giai_doan"])["giai_doan"]) == {"dau_ky", "cu_soc", "cuoi_ky"}
    kq = tra_loi_cau_hoi(bang)
    assert len(kq) == 2 * 5 + 2 + 2
    assert kq["dau_ky_nganh_bien_dong_cao_nhat"] == "Nang luong"
    # hai phien -3%: 0,97^2 - 1 = -5,91%
    assert kq["soc_thue_muc_giam_tich_luy_phan_tram"] == pytest.approx(-5.91)
    assert len(ve_bieu_do(bang, tmp_path / "hinh")) == 4


def test_cau_hinh_thieu_khoa_bao_loi(tmp_path):
    tep = tmp_path / "thieu.yaml"
    tep.write_text("pham_vi: {san: HSX}\n", encoding="utf-8")
    with pytest.raises(CauHinhError, match="thieu khoa"):
        CauHinh.tu_tep(tep)


@pytest.mark.parametrize(("muc", "khoa", "gia_tri"), [
    ("phan_tich", "nguong_rsi", "bay muoi"),
    ("phan_tich", "so_ma_toi_thieu", None),
    ("kiem_tra", "dung_sai_lech_gia", True),
    ("kiem_tra", "dung_sai_cao_thap", "0,5%"),
    ("api", "thoi_gian_cho_toi_da_giay", None),
    ("bieu_do", "dpi", "200"),
])
def test_cau_hinh_nguong_khong_phai_so(du_lieu_cau_hinh, muc, khoa, gia_tri):
    du_lieu_cau_hinh[muc][khoa] = gia_tri
    with pytest.raises(CauHinhError, match=f"{muc}.{khoa}"):
        CauHinh(du_lieu_cau_hinh)


def test_cau_hinh_giai_doan_sai(du_lieu_cau_hinh):
    goc = CauHinh(du_lieu_cau_hinh)
    with pytest.raises(CauHinhError, match="giai_doan_soc"):
        goc.voi_phan_tich({"giai_doan_soc": "khong_co"})
    with pytest.raises(CauHinhError, match="khong dung dang"):
        goc.voi_phan_tich({"giai_doan": [["a", "2025-13-01", "2025-12-31"]]})
    with pytest.raises(CauHinhError, match="khong co khoa"):
        goc.voi_phan_tich({"nguong_rsii": 80})
