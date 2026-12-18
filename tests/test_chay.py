import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

import chay
from bien_dong_nganh import nap as mo_dun_nap
from bien_dong_nganh.cau_hinh import CauHinh

GOC = Path(__file__).resolve().parents[1]


def test_chay_giai_doan_sai_thoat_khac_0():
    kq = subprocess.run([sys.executable, str(GOC / "chay.py"), "--giai-doan", "sai"],
                        capture_output=True, text=True)
    assert kq.returncode != 0


def test_chay_cau_hinh_khong_ton_tai_thoat_1_khong_truy_vet(tmp_path):
    kq = subprocess.run([sys.executable, str(GOC / "chay.py"), "--giai-doan", "nap",
                         "--cau-hinh", str(tmp_path / "khong_co.yaml")],
                        capture_output=True, text=True)
    assert kq.returncode == 1
    assert "Traceback" not in kq.stderr
    assert kq.stderr.count("khong_co.yaml") == 1  # thong bao loi in dung mot lan


def test_chay_thieu_bang_sach_bao_buoc_can_chay(tmp_path, du_lieu_cau_hinh):
    # Chay rieng phan-tich khi chua co bang sach: bao ten tep va buoc can chay, khong truy vet
    du_lieu_cau_hinh["duong_dan"].update({
        "bang_sach": str(tmp_path / "processed/bang_sach.parquet"),
        "nhat_ky": str(tmp_path / "nhat_ky.log"),  # khong ghi de nhat ky cua kho
    })
    tep = tmp_path / "cau_hinh.yaml"
    tep.write_text(yaml.safe_dump(du_lieu_cau_hinh, allow_unicode=True), encoding="utf-8")
    kq = subprocess.run([sys.executable, str(GOC / "chay.py"), "--giai-doan", "phan-tich",
                         "--cau-hinh", str(tep)], capture_output=True, text=True)
    assert kq.returncode == 1
    assert "Traceback" not in kq.stderr
    assert "bang_sach.parquet" in kq.stderr and "lam-sach" in kq.stderr


def test_chay_dau_cuoi_du_hinh_bang_va_tom_tat(tmp_path, monkeypatch, du_lieu_cau_hinh,
                                              bang_sach):
    """Chay du bon buoc cua chay.py va ghi tom_tat.json, khong mang, moi tep ghi vao tmp_path.

    Nap va lam sach chay tren tests/du_lieu_mau (10 phien, khong du cho phan tich); truoc
    buoc phan tich, bang sach duoc thay bang bang tong hop 2023-2026 cua conftest.
    """
    du_lieu = du_lieu_cau_hinh
    du_lieu["duong_dan"] = {
        "du_lieu": str(GOC / "tests/du_lieu_mau"),
        "bang_ghep": str(tmp_path / "interim/bang_ghep.parquet"),
        "bang_sach": str(tmp_path / "processed/bang_sach.parquet"),
        "hinh": str(tmp_path / "ket_qua/hinh"), "bang": str(tmp_path / "ket_qua/bang"),
        "tom_tat": str(tmp_path / "ket_qua/tom_tat.json"),
        "nhat_ky": str(tmp_path / "ket_qua/nhat_ky.log"),
    }
    cfg = CauHinh(du_lieu)
    goi_mang = []

    def tai_gia(url, tham_so, api, mo_ta):  # VNDirect khong co CCC: tra trang rong
        goi_mang.append(mo_ta)
        return {"data": [], "totalPages": 1}

    monkeypatch.setattr(mo_dun_nap, "tai_json", tai_gia)
    monkeypatch.setattr(mo_dun_nap.time, "sleep", lambda giay: None)
    # bo dem VNDirect cua mau la tep that trong kho: lam viec tren ban sao
    shutil.copytree(GOC / "tests/du_lieu_mau", tmp_path / "mau")
    du_lieu["duong_dan"]["du_lieu"] = str(tmp_path / "mau")

    bat_dau = time.perf_counter()
    trang_thai: dict = {}
    chay.buoc_nap(cfg, trang_thai)
    chay.buoc_lam_sach(cfg, trang_thai)
    assert trang_thai["thong_ke"]["so_dong_sach"] == 26  # so tinh tay o du_lieu_mau/README
    bang_sach.to_parquet(du_lieu["duong_dan"]["bang_sach"], index=False)
    chay.buoc_phan_tich(cfg, trang_thai)
    chay.buoc_bieu_do(cfg, trang_thai)
    chay.ghi_tom_tat(cfg, trang_thai, bat_dau)

    hinh = sorted(p.name for p in (tmp_path / "ket_qua/hinh").glob("*.png"))
    assert len(hinh) == 5 and hinh[0].startswith("h0")
    so_bang = len(list((tmp_path / "ket_qua/bang").glob("*.csv")))
    assert so_bang == len(du_lieu["ten_tep"])
    tom_tat = json.loads((tmp_path / "ket_qua/tom_tat.json").read_text(encoding="utf-8"))
    assert tom_tat["so_dong_tho"] == 47 and tom_tat["so_dong_sach"] == 26
    assert set(tom_tat["thong_ke_lam_sach"]) == {"gia_tri_thieu", "ban_ghi_trung", "kieu_sai",
                                                 "danh_muc_chuan_hoa"}
    assert len(tom_tat["hinh"]) == 5
    assert goi_mang and all("CCC" in m for m in goi_mang)  # chi ma thieu bo dem
