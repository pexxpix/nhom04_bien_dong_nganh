# BẢN ĐĂNG KÝ ĐỀ TÀI ĐỒ ÁN MÔN HỌC MTH10605

- **Tên đề tài:** Phân tích biến động cổ phiếu theo ngành trên sàn HSX giai đoạn 2023–2026
- **Nhóm thực hiện:** Nhóm 04 | **Ngày nộp đăng ký:** 02/12/2026
- **Kho mã nguồn (GitHub):** `https://github.com/pexxpix/nhom04_bien_dong_nganh`

## 1. Thành viên và phân công chính

| Thành viên | Họ và tên – MSSV | Vai trò & mô-đun phụ trách | Kiểm thử |
|---|---|---|---|
| **TV1** | `[TV1 điền họ tên – MSSV]` | Nạp dữ liệu & bộ đệm (`lop_co_so.py`, `nap.py`: CafeF, VNDirect, HOSE) | `test_nap.py` (7) |
| **TV2** | `[TV2 điền họ tên – MSSV]` | Khảo sát khuyết tật, dữ liệu mẫu & làm sạch (`lam_sach.py`, `tao_mau.py`) | `test_lam_sach.py` (8) |
| **TV3** | `[TV3 điền họ tên – MSSV]` | Cấu hình & phân tích chỉ báo ngành (`cau_hinh.py`, `phan_tich.py`) | `test_phan_tich.py` (9) |
| **TV4** | Lê Hoài Hậu – `[Điền MSSV]` | Điều phối CLI, biểu đồ H1–H4 & bàn giao (`chay.py`, `bieu_do.py`) | `test_bieu_do.py` (2), `test_chay.py` (2) |

## 2. Câu hỏi phân tích và phạm vi nghiên cứu

- **Phạm vi:** Toàn bộ cổ phiếu niêm yết trên sàn **HSX (HOSE)** từ `01/01/2023` đến `30/10/2026`; áp dụng ngưỡng lọc thanh khoản tối thiểu **90%** số phiên có giao dịch trong từng giai đoạn phân tích.
- **Câu hỏi trọng tâm (3 vế trong bối cảnh 3 mốc sự kiện & 4 giai đoạn thị trường):**
  `[TV3 điền nguyên văn câu hỏi chốt ở Mục 2 tài liệu đồ án: (1) So sánh mức độ biến động lợi suất ngày giữa 11 ngành qua 4 giai đoạn; (2) Ngành nào sụt giảm mạnh nhất trong giai đoạn sốc (4 phiên); (3) Tỷ lệ phiên quá mua (RSI) và xu hướng biến động trượt quanh 3 mốc sự kiện diễn biến ra sao?]`

## 3. Khảo sát 5 điều kiện đề tài và ước lượng dữ liệu ban đầu

> **Ghi chú minh bạch số liệu (02/12/2026):** Các con số dưới đây là **số liệu khảo sát ban đầu**. Toàn bộ các chỉ tiêu ở cột *"Số chạy lại / Thực tế"* hiện ghi nhận là **ước lượng từ khảo sát cũ**; TV1 và TV2 sẽ thay bằng số thực tế trích xuất từ `ket_qua/nhat_ky.log` sau lần chạy đầu trên bộ dữ liệu đầy đủ (hạn 09/12/2026).

| # | Điều kiện đề tài | Kết quả khảo sát ban đầu (02/12/2026) | Số chạy lại / Thực tế *(Ước lượng khảo sát)* |
|---|---|---|---|
| **1** | **Quy mô & độ phủ thời gian** | Toàn sàn HSX kỳ `01/01/2023–30/10/2026` (~952 phiên/mã). Bộ đệm HOSE khảo sát có **407 mã / 11 ngành**; mã mẫu HPG có **952 phiên** (5 trang JSON). | Tổng dòng bảng ghép: **ước lượng** `[TV1 điền số dòng khảo sát CafeF + VNDirect; SHA-256 zip CafeF: <...>]` *(sẽ cập nhật từ `nhat_ky.log`)*. |
| **2** | **Đa nguồn & ghép bảng** | Kết hợp **3 nguồn** khác cơ chế/định dạng: (1) CSV lịch sử giá **CafeF** (`CafeF.HSX.Upto...csv`); (2) REST API **VNDirect** (`v4/stock_prices`, JSON 200 dòng/trang); (3) Danh mục phân ngành **HOSE** (407 mã). | Hệ số quy đổi đơn vị giá `he_so_don_vi`: `[TV1 chốt: vd 1000]` | Mã không khớp sàn/ngành: **ước lượng** `[TV1/TV2 điền số mã rời sàn hoặc lệch danh mục]`. |
| **3** | **Khuyết tật dữ liệu thực tế** | Khảo sát phát hiện 5 nhóm lỗi thật: lệch đơn vị giá (`DonViGiaError`), sai kiểu ngày/số, mã rời sàn/lệch tên ngành, trùng cặp `(mã, ngày)` lệch giá giữa 2 nguồn, và thiếu phiên giao dịch. | Cặp trùng lệch giá: **ước lượng** `[TV2 điền]` \| Phiên lấp từ VNDirect: **ước lượng** `[TV2 điền]` \| Phiên mất còn lại: **ước lượng** `[TV2 điền]`. |
| **4** | **Chiều sâu phân tích & OOP** | Kiến trúc OOP gồm 12 lớp (`NguonDuLieu`, `BoNapDuLieu`, `CauHinh`, `ThongKeLamSach`, `ChiBao` → `LoiSuatNgay`/`Rsi`, `PhanTichNganh`, `VeBieuDo`); kiểm định độ nhạy 3 kịch bản cấu hình; xuất 4 biểu đồ H1–H4. | Số mã đủ thanh khoản (≥ 90% phiên): **ước lượng** `[TV2/TV3 điền ước lượng khảo sát]` mã trên 11 ngành *(kiểm tra riêng giai đoạn sốc 4 phiên)*. |
| **5** | **Tái lập & kiểm thử tự động** | Khung kho Git, `.venv`, `requirements.txt`, `pytest.ini` và CLI `python chay.py --giai-doan tat-ca` đã chạy được; thiết kế chạy ngoại tuyến 100% từ bộ đệm `data/raw/` sau lần tải đầu. | Bộ kiểm thử mục tiêu: **28/28 unit test** (`pytest -q`), đối chiếu bất biến SHA-256 `data/raw/` và đồng bộ kết quả qua `ket_qua/tom_tat.json`. |

## 4. Lộ trình mốc kiểm soát chính

- **02/12/2026 (Tuần 11):** Hoàn tất khung kho, `.venv`, `chay.py` (`argparse`, `logging`), chốt `he_so_don_vi`, nộp bản đăng ký.
- **07/12/2026 (Tuần 12):** Đủ bộ đệm `data/raw/` (CafeF + VNDirect + HOSE), hoàn thành `chay.py --giai-doan nap` sinh `bang_ghep.parquet`.
- **11/12/2026 (Tuần 13):** Nối đủ 4 giai đoạn (`nap`, `lam-sach`, `phan-tich`, `bieu-do`), vượt qua **28/28 test**, đóng băng mã nguồn.
- **15–16/12/2026 (Tuần 14–15):** Chạy phân tích độ nhạy, hoàn thiện báo cáo PDF, slide thuyết trình, đóng gói nộp bài và vấn đáp.
