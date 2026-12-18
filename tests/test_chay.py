import subprocess
import sys
from pathlib import Path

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
    assert "Traceback" not in kq.stderr and "khong_co.yaml" in kq.stderr