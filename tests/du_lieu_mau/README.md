# Dữ liệu mẫu cho kiểm thử

Sinh bằng `python tests/du_lieu_mau/tao_mau.py` (chạy từ gốc kho). Tổng khoảng 30 KB, dùng đúng định dạng thật của ba nguồn, để `pytest` chạy không cần mạng và không cần `data/`.

- Ba mã AAA, BBB, CCC; 10 phiên từ 19/10 đến 30/10/2026.
- `raw/cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip`: tệp HSX (28 dòng trong phạm vi và 3 dòng rác) và tệp HNX (1 dòng mã XYZ, không thuộc sàn HSX).
- `raw/vndirect/`: AAA đủ 10 phiên, chia 2 trang; BBB 9 phiên, 1 trang; không có CCC.
- `raw/doanh_nghiep/`: một ngành `Financials` gồm AAA, BBB; cố ý thiếu CCC.

## Lỗi cài sẵn

| # | Nguồn | Lỗi | Bước bắt lỗi |
|---|---|---|---|
| 1 | CafeF | Mất phiên AAA 23/10 và BBB 20/10 | bỏ trùng và lấp phiên |
| 2 | CafeF | Ngày AAA 30/10 ghi `30/10/2026` (sai dạng) | đổi kiểu |
| 3 | CafeF | `<Open>` = `abc` ở BBB 28/10 và 29/10 | đổi kiểu |
| 4 | CafeF | `<Volume>` = `abc` ở BBB 27/10 | đổi kiểu |
| 5 | CafeF | `<Close>` rỗng ở CCC 22/10, 26/10, 29/10 | xử lý thiếu |
| 6 | CafeF | Mã `0`, mã rỗng, AAA ngày 30/12/2022 (ngoài kỳ) | nạp (lọc) |
| 7 | CafeF | Ngày dạng số `YYYYMMDD`, sàn ghi `HSX` | đổi kiểu, chuẩn hoá danh mục |
| 8 | VNDirect | Giá tính bằng đồng, khác CafeF (nghìn đồng) | đổi kiểu (`he_so_don_vi`) |
| 9 | VNDirect | BBB 28/10 lệch CafeF 2% | bỏ trùng (giữ CafeF, ghi log) |
| 10 | VNDirect | BBB 19/10 lệch CafeF 10% (khác cơ sở điều chỉnh) | lấp phiên: từ chối lấp BBB 20/10 |
| 11 | VNDirect | BBB 29/10 giá đóng cửa vượt giá trần | chỉ đánh dấu trong log |
| 12 | HOSE | `outStanding` có dấu phẩy (`21,380,521`); ngành tiếng Anh; thiếu CCC | đổi kiểu, chuẩn hoá danh mục, xử lý thiếu |

## Số đếm tính tay

Bảng ghép có 47 dòng (CafeF 28, VNDirect 19); bảng sạch có 26 dòng. Quy tắc đếm: kiểu sai và danh mục đếm theo ô; trùng và thiếu đếm theo dòng.

| Khoá | Số | Cách tính |
|---|---|---|
| `kieu_sai` | 68 | ngày không ISO 28 (mọi dòng CafeF) + `mo` 2 + `khoi_luong` 1 + `kl_luu_hanh` có dấu phẩy 37 (mọi dòng của AAA, BBB: 18 CafeF + 19 VNDirect) |
| `danh_muc_chuan_hoa` | 65 | sàn `HSX` 28 + ngành `Financials` 37 |
| `ban_ghi_trung` | 16 | 16 cặp (`ma_ck`, `ngay`) có ở cả hai nguồn: AAA 8, BBB 8 |
| `gia_tri_thieu` | 13 | lấp 2 phiên AAA (23/10, 30/10) + bỏ 4 dòng thiếu giá hoặc ngày (CCC 3, AAA 30/10 bản CafeF) + 7 dòng CCC thiếu ngành |

Kiểm bằng `tests/test_lam_sach.py::test_thong_ke_lam_sach_khop_so_tinh_tay`. Chạy lại `tao_mau.py` sẽ ghi đè tệp mẫu; sau đó kiểm `git status` không thấy tệp mẫu đổi.
