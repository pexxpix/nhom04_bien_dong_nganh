from bien_dong_nganh import ve_bieu_do

def test_ve_bieu_do_tao_tep_png(bang_sach, tmp_path):
    cac_tep = ve_bieu_do(bang_sach, tmp_path)
    assert len(cac_tep) == 4
    assert all(p.suffix == ".png" and p.exists() for p in cac_tep)
    
def test_ve_bieu_do_thu_muc_chua_ton_tai(bang_sach, tmp_path):
    thu_muc = tmp_path / "a" / "b"
    ve_bieu_do(bang_sach, thu_muc)
    assert thu_muc.is_dir()
