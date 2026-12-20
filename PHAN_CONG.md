# Phân công nhóm 04

| MSSV | Họ tên | Mô-đun và lớp phụ trách | Mục báo cáo | Trang slide | Số commit |
|---|---|---|---|---|---|
| 24110053 | Trần Phúc Tài (TV1) | Nạp dữ liệu, bộ đệm API. `nap.py`: `NguonGiaCafef`, `NguonGiaVndirect`, `NguonDoanhNghiepHose`, `BoNapDuLieu`, hàm `nap_du_lieu`; `lop_co_so.py`: `NguonDuLieu`, `LoiDuLieu` và 8 lớp con; `tests/test_nap.py`; `notebooks/1.0-khao-sat-ban-dau.ipynb` phần 1 | §2 Dữ liệu, §8 Phân công | 1–3 (bìa, câu hỏi, dữ liệu) | 22 |
| 24110028 | Lê Thành Khánh (TV2) | Làm sạch, khảo sát, dữ liệu mẫu. `lam_sach.py`: `BoLamSach`, `ThongKeLamSach`, hàm `lam_sach`, `thong_ke_lam_sach`; `tests/test_lam_sach.py`, `tests/du_lieu_mau/`; `notebooks/1.0-khao-sat-ban-dau.ipynb` phần 2 | §3 Khuyết tật và cách xử lý, §6 Kiểm chứng | 4–5 (khuyết tật, quyết định làm sạch) | 13 |
| 24110185 | Dương Đăng Khoa (TV3) | Cấu hình, phân tích, độ nhạy. `cau_hinh.py`: `CauHinh`; `cau_hinh.yaml`; `lop_co_so.py`: `ChiBao`; `phan_tich.py`: `LoiSuatNgay`, `Rsi`, `BienDongTruot`, `PhanTichNganh`, `PhanTichDoNhay`, hàm `tong_hop`, `tra_loi_cau_hoi`; `tests/test_phan_tich.py`, `tests/conftest.py`; `notebooks/1.0-khao-sat-ban-dau.ipynb` phần 3 | §1 Câu hỏi, bối cảnh và giai đoạn, §5 Kết quả | 8–11 (ba vế kết quả, trả lời câu hỏi) | 19 |
| 24110158 | Lê Hoài Hậu (TV4) | Biểu đồ, chạy, đóng gói. `bieu_do.py`: `BoVe`, `VeBieuDo`, `VeKhuyetTat`, hàm `ve_bieu_do`; `chay.py`, `__init__.py`, `pytest.ini`; `tests/test_bieu_do.py`, `tests/test_chay.py`; `tai_lieu/` | §4 Thiết kế lớp, §7 Giới hạn | 6, 7, 12 (sơ đồ lớp, kế thừa, giới hạn) | 13 |

Số commit đếm trên nhánh `main` bằng `git shortlog -sn --no-merges` (không kể commit gộp); số của TV4 cộng hai tên Git.
