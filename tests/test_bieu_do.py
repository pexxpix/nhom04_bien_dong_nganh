import pandas as pd
import pytest
from matplotlib.text import Text

from bien_dong_nganh import ve_bieu_do
from bien_dong_nganh.bieu_do import MAU_XAM, BoVe, VeBieuDo, VeKhuyetTat, _gian_nhan
from bien_dong_nganh.cau_hinh import CauHinh
from bien_dong_nganh.lop_co_so import BangRongError, ThieuCotError
from bien_dong_nganh.phan_tich import LoiSuatNgay, PhanTichNganh


@pytest.fixture
def bat_hinh(monkeypatch) -> dict:
    """Giu doi tuong Figure theo ten tep thay vi ghi PNG, de doc chu tren hinh (ca H0)."""
    cac_hinh = {}
    monkeypatch.setattr(BoVe, "_luu", lambda self, fig, ten: cac_hinh.setdefault(ten, fig))
    return cac_hinh


def chu_tren_hinh(fig) -> str:
    """Moi chu tren hinh (tieu de, nhan truc, chu giai, ghi chu), noi bang dau cach."""
    cac_chu = [chu.get_text() for chu in fig.findobj(lambda o: hasattr(o, "get_text"))]
    return " ".join(" ".join(cac_chu).split())


def o_hien(fig) -> list:
    """Cac o (Axes) dang hien tren hinh."""
    return [ax for ax in fig.axes if ax.get_visible()]


def test_ve_bieu_do_tao_tep_png(bang_sach, tmp_path):
    cac_tep = ve_bieu_do(bang_sach, tmp_path)
    assert len(cac_tep) == 4
    assert all(p.suffix == ".png" and p.exists() for p in cac_tep)


def test_ve_bieu_do_ten_tep_theo_cau_hinh(bang_sach, tmp_path, du_lieu_cau_hinh, dung_cau_hinh):
    du_lieu_cau_hinh["bieu_do"]["ten_tep"]["h2"] = "giam_khi_soc.png"
    dung_cau_hinh(du_lieu_cau_hinh)
    cac_tep = ve_bieu_do(bang_sach, tmp_path)
    assert "giam_khi_soc.png" in [p.name for p in cac_tep]
    assert not (tmp_path / "h2_giam_khi_soc_thue.png").exists()


def test_ve_bieu_do_bang_rong(bang_sach, tmp_path):
    with pytest.raises(BangRongError):
        ve_bieu_do(bang_sach.iloc[0:0], tmp_path)


def test_ve_bieu_do_thieu_cot(bang_sach, tmp_path):
    with pytest.raises(ThieuCotError, match="dong_dc"):
        ve_bieu_do(bang_sach.drop(columns="dong_dc"), tmp_path)


def test_ve_bieu_do_khong_du_ma(bang_sach, tmp_path):
    # moi nganh con 1 ma, duoi so_ma_toi_thieu: bao loi cua nhom, khong de IndexError lot ra
    with pytest.raises(BangRongError, match="H1"):
        ve_bieu_do(bang_sach[bang_sach["ma_ck"].isin(["T00", "N05"])], tmp_path)


def test_ve_bieu_do_h2_theo_du_lieu_va_cau_hinh(bang_sach, tmp_path, bat_hinh, du_lieu_cau_hinh):
    # doi giai doan soc trong cau hinh: so, duong trung vi va ngay tren hinh phai doi theo
    giai_doan = du_lieu_cau_hinh["phan_tich"]["giai_doan"]
    giai_doan[1][1:], giai_doan[2][1] = ["2025-04-03", "2025-05-08"], "2025-05-09"
    cfg = CauHinh(du_lieu_cau_hinh)
    pt = PhanTichNganh(bang_sach, [LoiSuatNgay()], cfg)
    VeBieuDo(pt, tmp_path, cfg).ve_giam_khi_soc()
    ax, soc = bat_hinh["h2_giam_khi_soc_thue.png"].axes[0], pt.giam_khi_soc()
    vach, cham = ax.collections
    assert list(cham.get_offsets()[:, 0]) == pytest.approx(list(soc))
    assert [doan[1][0] for doan in vach.get_segments()] == pytest.approx(list(soc))
    assert ax.lines[0].get_xdata()[0] == pytest.approx(soc.median())
    assert any("trung vị 2 ngành" in chu.get_text() for chu in ax.texts)
    assert [chu.xy[0] for chu in ax.texts if chu.get_text() == "0%"] == [0]
    assert "03/04/2025–08/05/2025" in ax.get_xlabel()
    h2 = bat_hinh["h2_giam_khi_soc_thue.png"]
    assert h2.get_suptitle() == "Lợi suất tích lũy 03/04/2025-08/05/2025"


def test_ve_bieu_do_h3_h4_theo_cau_hinh(bang_sach, tmp_path, bat_hinh, du_lieu_cau_hinh,
                                        dung_cau_hinh):
    # doi chu ky RSI, nguong, cua so va giai doan: khong hinh nao con chu cu
    du_lieu_cau_hinh["phan_tich"].update(chu_ky_rsi=21, nguong_rsi=60, cua_so_truot=20,
                                         giai_doan_rsi="cho_nang_hang")
    cfg = dung_cau_hinh(du_lieu_cau_hinh)
    ve_bieu_do(bang_sach, tmp_path)
    h3, h4 = bat_hinh["h3_qua_mua_sau_nang_hang.png"], bat_hinh["h4_bien_dong_truot_su_kien.png"]
    muc_chung = PhanTichNganh.tu_cau_hinh(bang_sach, cfg).ty_le_qua_mua_chung("cho_nang_hang")
    assert "RSI(21) > 60" in chu_tren_hinh(h3)
    assert "chờ nâng hạng" in chu_tren_hinh(h3)
    assert "10/04/2025–07/04/2026" in chu_tren_hinh(h3)  # ngay cua giai doan RSI moi
    assert f"mức chung {muc_chung:.2f}%".replace(".", ",") in chu_tren_hinh(h3)
    assert "trượt 20 phiên" in chu_tren_hinh(h4)
    assert "cửa sổ 20 phiên" in chu_tren_hinh(h4)
    for cu in ("RSI(14)", "> 70", "60 phiên", "sau xác nhận nâng hạng"):
        assert cu not in chu_tren_hinh(h3) + chu_tren_hinh(h4)


def test_lop_ve_nhan_cau_hinh_truyen_vao(bang_sach, tmp_path, bat_hinh, du_lieu_cau_hinh):
    # cau hinh truyen thang vao lop ve thang cau hinh mac dinh, khong can doi tep
    du_lieu_cau_hinh["phan_tich"]["cua_so_truot"] = 20
    cfg = CauHinh(du_lieu_cau_hinh)
    VeBieuDo(PhanTichNganh.tu_cau_hinh(bang_sach, cfg), tmp_path, cfg).ve_tat_ca()
    assert "trượt 20 phiên" in chu_tren_hinh(bat_hinh["h4_bien_dong_truot_su_kien.png"])


def test_ve_bieu_do_h3_to_noi_nganh_dung_dau(bang_sach, tmp_path, bat_hinh):
    # du lieu gia: Tai chinh dung dau ve 3, nen o dam phai la Tai chinh, khong phai Nang luong
    ve_bieu_do(bang_sach, tmp_path)
    h3 = bat_hinh["h3_qua_mua_sau_nang_hang.png"]
    tieu_de = [ax.get_title(loc="left") for ax in o_hien(h3)]
    dam = [t.get_text() for t in h3.findobj(Text)
           if t.get_text() in tieu_de and t.get_fontweight() == "bold"]
    assert tieu_de == ["Tài chính", "Năng lượng"] and dam == ["Tài chính"]
    # chi o dung dau co mau, o con lai to xam
    assert [ax.lines[0].get_color() for ax in o_hien(h3)][1] == MAU_XAM
    assert o_hien(h3)[0].lines[0].get_color() != MAU_XAM
    assert "T4\n2026" in [nhan.get_text() for nhan in o_hien(h3)[0].get_xticklabels()]
    assert "08/04/2026–31/10/2026" in chu_tren_hinh(h3)


def test_ve_bieu_do_h1_ghi_chu_truc_va_nganh_bo(bang_sach, tmp_path, bat_hinh):
    # them nganh Y te 5 ma chi co tu giai doan 3: thieu ma o hai giai doan dau, phai ghi ro
    y_te = bang_sach[(bang_sach["nganh"] == "Tai chinh") & (bang_sach["ngay"] >= "2026-04-08")]
    y_te = y_te.assign(ma_ck="Y" + y_te["ma_ck"].str[1:], nganh="Y te")
    ve_bieu_do(pd.concat([bang_sach, y_te], ignore_index=True), tmp_path)
    h1 = bat_hinh["h1_bien_dong_theo_giai_doan.png"]
    assert h1.axes[0].get_ylim()[0] > 0
    assert "Trục tung không bắt đầu từ 0." in chu_tren_hinh(h1)
    assert "Không vẽ Y tế: dưới 5 mã" in chu_tren_hinh(h1)
    nhan_x = [nhan.get_text() for nhan in h1.axes[0].get_xticklabels()]
    assert nhan_x[0].endswith("(01/2023–04/2025)") and nhan_x[-1].endswith("(04/2026–10/2026)")
    assert "n = 5" in chu_tren_hinh(h1)


def test_ve_bieu_do_tieu_de_ket_luan(bang_sach, tmp_path, bat_hinh):
    # du lieu gia: Nang luong dao dong gap 3 Tai chinh va giam 3%/phien khi soc
    ve_bieu_do(bang_sach, tmp_path)
    h2, h4 = bat_hinh["h2_giam_khi_soc_thue.png"], bat_hinh["h4_bien_dong_truot_su_kien.png"]
    assert h2.get_suptitle() == "Lợi suất tích lũy 03-09/04/2025"
    assert h2.axes[0].get_xlabel().startswith("Phiên 03–09/04/2025; n = ")
    assert h4.get_suptitle() == "Năng lượng luôn biến động mạnh hơn Tài chính"


def test_ve_bieu_do_h4_nhan_truc_tiep_va_cua_so(bang_sach, tmp_path, bat_hinh):
    ve_bieu_do(bang_sach, tmp_path)
    ax = bat_hinh["h4_bien_dong_truot_su_kien.png"].axes[0]
    # chu giai chi con hai nganh; moc su kien ghi ngay canh duong doc, dang dd/mm/yyyy
    chu_giai = [t.get_text() for t in ax.get_legend().get_texts()]
    assert chu_giai == ["Năng lượng (n = 5)", "Tài chính (n = 5)"]
    chu = [t.get_text() for t in ax.texts]
    assert sum(t.startswith(("03/04/2025\n", "08/04/2026\n", "21/09/2026\n")) for t in chu) == 3
    # phien 03/04/2025 ra khoi cua so 60 phien ngay 26/06/2025 (lich ngay lam viec cua du lieu)
    [ghi_chu] = [t for t in chu if "ra khỏi cửa sổ 60 phiên" in t]
    assert ghi_chu.startswith("26/06/2025–02/07/2025: các phiên sốc 03–09/04/2025")


def test_ve_bieu_do_nhan_dang_cau_va_so_ma(bang_sach, tmp_path, bat_hinh):
    ve_bieu_do(bang_sach, tmp_path)
    h2 = bat_hinh["h2_giam_khi_soc_thue.png"]
    nhan_y = [nhan.get_text() for nhan in h2.axes[0].get_yticklabels()]
    assert nhan_y == ["Năng lượng (n = 5)", "Tài chính (n = 5)"]
    assert "n = 5" in chu_tren_hinh(bat_hinh["h3_qua_mua_sau_nang_hang.png"])
    for fig in bat_hinh.values():
        assert "TD" not in chu_tren_hinh(fig).split()


def test_nhan_hien_thi_viet_hoa_dang_cau():
    # tieng Viet chi viet hoa chu dau: "Bất động sản", khong "Bất Động Sản"
    nhan = CauHinh.mac_dinh()["nhan_hien_thi"]
    for muc in ("nganh", "giai_doan"):
        for chu in nhan[muc].values():
            assert not any(tu[0].isupper() for tu in chu.split()[1:]), chu


def test_ve_khuyet_tat(tmp_path):
    cfg = CauHinh.mac_dinh()
    chi_tiet = {"kieu_sai/ngay": 30, "ban_ghi_trung/hai_nguon": 50, "bo_dong/khong_khop_lenh": 5}
    [tep] = VeKhuyetTat(chi_tiet, 100, 45, tmp_path / "hinh", cfg).ve_tat_ca()
    assert tep.name == "h0_ty_le_khuyet_tat.png" and tep.exists()
    with pytest.raises(BangRongError):
        VeKhuyetTat({}, 100, 45, tmp_path, cfg)


def test_ve_khuyet_tat_tach_hai_o(tmp_path, bat_hinh):
    # loi lap theo ma/nguon o o rieng, de loi tung phien nho van co thang rieng
    cfg = CauHinh.mac_dinh()
    chi_tiet = {"kieu_sai/ngay": 900, "ban_ghi_trung/hai_nguon": 500,
                "bo_dong/khong_khop_lenh": 42, "gia_tri_thieu/lap_tu_nguon_phu": 1}
    VeKhuyetTat(chi_tiet, 1000, 450, tmp_path, cfg).ve_tat_ca()
    fig = bat_hinh["h0_ty_le_khuyet_tat.png"]
    tren, duoi = o_hien(fig)
    assert [len(tren.patches), len(duoi.patches)] == [2, 2]
    o = cfg["nhan_hien_thi"]["khuyet_tat"]["o"]
    assert [tren.get_title(loc="left"), duoi.get_title(loc="left")] == [o["lap_lai"],
                                                                       o["tung_phien"]]
    assert duoi.get_xlim()[1] < 10  # thang cua o duoi theo loi lon nhat cua o do (4,2%)
    assert fig.get_suptitle() == ""  # H0 khong co tieu de chung
    assert "≈ 0" not in chu_tren_hinh(fig)


def test_ve_khuyet_tat_mot_o_khi_khong_khai_bao(tmp_path, bat_hinh, du_lieu_cau_hinh):
    del du_lieu_cau_hinh["nhan_hien_thi"]["khuyet_tat"]["lap_lai"]
    VeKhuyetTat({"kieu_sai/ngay": 30, "bo_dong/khong_khop_lenh": 5}, 100, 45, tmp_path,
                CauHinh(du_lieu_cau_hinh)).ve_tat_ca()
    fig = bat_hinh["h0_ty_le_khuyet_tat.png"]
    assert len(o_hien(fig)) == 1


def test_ve_bieu_do_thu_muc_chua_ton_tai(bang_sach, tmp_path):
    thu_muc = tmp_path / "a" / "b"
    ve_bieu_do(bang_sach, thu_muc)
    assert thu_muc.is_dir()


def test_ve_bieu_do_dung_kich_thuoc_khung(bang_sach, tmp_path):
    from matplotlib.image import imread
    for tep in ve_bieu_do(bang_sach, tmp_path):
        assert imread(tep).shape[:2] == (1360, 2000), tep.name


def test_gian_nhan_khong_de_len_nhau():
    assert _gian_nhan([1.0, 5.0], 1) == [1.0, 5.0]  # da du xa thi giu nguyen
    moi = _gian_nhan([10.0, 10.1, 10.2, 20.0], 1)
    assert moi == pytest.approx([9.1, 10.1, 11.1, 20.0])
