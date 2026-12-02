# Bien dong co phieu theo nganh

## Cau hoi phan tich
<TV3 điền: nguyên văn câu hỏi ở mục 2 của tài liệu>

## Nguon du lieu

| # | Nguồn | Lấy từ | Định dạng, nơi lưu | Ngày lấy | Quy mô | Giấy phép |
|---|---|---|---|---|---|---|
| 1 | Giá giao dịch theo ngày | REST API VNDirect `https://api-finfo.vndirect.com.vn/v4/stock_prices`, phân trang 200 dòng/trang | JSON, mỗi trang một tệp trong `data/raw/gia/` | <ngày tải> | <số tệp> tệp, <số dòng> dòng (HPG: 952 phiên, 5 trang) | <theo trả lời của giảng viên> |
| 2 | Thông tin doanh nghiệp (ngành, sàn) | <TV2 điền đường dẫn> | CSV, `data/raw/doanh_nghiep/` | <ngày> | <số dòng> | <giấy phép> |
| — | Danh sách 100 mã (rổ VN100 kỳ tháng 7/2026) | 'https://www.hsx.vn/vi/du-lieu-giao-dich/thong-ke/du-lieu-cuoi-ngay' | Bảng gốc `data/external/vn100_hose_2026-11-10.txt` | 10/11/2026 | 100 mã | Thông tin công bố công khai |

**Truy vấn API:** `q=code:<MA>~date:gte:2023-01-01~date:lte:2026-10-30`, `sort=date`, `size=200`, `page=1, 2, ...`. Đọc đến khi gặp trang có ít hơn 200 dòng; `totalPages` chỉ có ở trang 1. Gọi với User-Agent `MTH10605-nhom04 (do an hoc tap)`, nghỉ 1 giây giữa hai lần gọi.

**Bộ đệm:** lần chạy đầu, giai đoạn `nap` tải các trang còn thiếu vào `data/raw/gia/` và chỉ tạo tệp mới, không ghi đè. Các lần sau đọc hoàn toàn từ bộ đệm, không cần mạng.

**Danh sách 100 mã:** `data/external/danh_sach_100_ma.csv` được sinh từ bảng gốc bằng ô cuối của `notebooks/1.0-khao-sat-ban-dau.ipynb`. Không sửa tay tệp này.

**Lấy dữ liệu thô:** dữ liệu không có trên GitHub (`data/` nằm trong `.gitignore`). Giải nén thư mục `data/` trong tệp nộp bài vào thư mục gốc của kho.

## Cach chay

```bash
# 1. Tạo môi trường ảo Python tại thư mục gốc của kho
python -m venv .venv

# 2. Kích hoạt môi trường ảo
# Trên Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Trên Linux / macOS:
source .venv/bin/activate

# 3. Cài đặt thư viện đúng phiên bản đã ghim
pip install -r requirements.txt

# 4. Chạy bộ kiểm thử tự động
pytest -q

# 5. Chạy quy trình phân tích (từng giai đoạn hoặc toàn bộ)
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
python chay.py --giai-doan tat-ca
```

Có thể chỉ định tệp cấu hình riêng khi chạy kiểm tra độ nhạy bằng `--cau-hinh <duong_dan_yaml>`. Nhật ký thực thi được ghi tại `ket_qua/nhat_ky.log`.

## Cau truc thu muc

```text
nhom04_bien_dong_nganh/
├── chay.py                        # Điểm vào CLI điều phối 4 giai đoạn (argparse, logging)
├── cau_hinh.yaml                  # Tham số cấu hình đường dẫn, giai đoạn, ngưỡng lọc
├── pytest.ini                     # Cấu hình đường dẫn kiểm thử cho pytest
├── requirements.txt               # Danh sách thư viện Python ghim phiên bản
├── PHAN_CONG.md                   # Bảng phân công và theo dõi đóng góp thành viên
├── README.md                      # Tài liệu hướng dẫn và tổng hợp dự án
├── data/                          # Dữ liệu (nằm trong .gitignore, giải nén từ tệp nộp)
│   ├── raw/                       # Dữ liệu gốc và bộ đệm (CafeF, VNDirect, HOSE)
│   ├── interim/                   # Bảng ghép trung gian (bang_ghep.parquet)
│   └── processed/                 # Bảng sạch phục vụ phân tích
├── ket_qua/                       # Đầu ra (nhat_ky.log, tom_tat.json, biểu đồ H1–H4)
├── notebooks/
│   └── 1.0-khao-sat-ban-dau.ipynb # Notebook khảo sát dữ liệu và API ban đầu
├── src/
│   └── bien_dong_nganh/
│       ├── __init__.py
│       ├── lop_co_so.py           # Lớp trừu tượng NguonDuLieu và các ngoại lệ
│       ├── cau_hinh.py            # Lớp đọc và kiểm tra cấu hình CauHinh
│       ├── nap.py                 # Các lớp nạp CafeF, VNDirect, HOSE và BoNapDuLieu
│       ├── lam_sach.py            # Chuẩn hóa kiểu, khử trùng, lấp phiên, ThongKeLamSach
│       ├── phan_tich.py           # ChiBao, LoiSuatNgay, Rsi, PhanTichNganh
│       └── bieu_do.py             # Lớp VeBieuDo xuất các biểu đồ H1–H4
└── tests/                         # Bộ 28 kiểm thử tự động (pytest)
    ├── test_nap.py
    ├── test_lam_sach.py
    ├── test_phan_tich.py
    ├── test_bieu_do.py
    └── test_chay.py
```

## Danh sach lop

| Lớp | Tệp | Trách nhiệm |
|---|---|---|
| `NguonDuLieu` | `src/bien_dong_nganh/lop_co_so.py` | Lớp cơ sở trừu tượng định nghĩa giao diện nạp/kiểm bộ đệm cho mọi nguồn dữ liệu (kèm các ngoại lệ nghiệp vụ) |
| `CauHinh` | `src/bien_dong_nganh/cau_hinh.py` | Đọc, kiểm tra tính hợp lệ và cung cấp tham số từ `cau_hinh.yaml` |
| `NguonGiaCafef` | `src/bien_dong_nganh/nap.py` | Đọc dữ liệu giá lịch sử sàn HSX từ tệp nén CSV CafeF |
| `NguonGiaVndirect` | `src/bien_dong_nganh/nap.py` | Tải bộ đệm JSON phân trang và đọc dữ liệu giá đối chiếu từ REST API VNDirect |
| `NguonDoanhNghiepHose` | `src/bien_dong_nganh/nap.py` | Đọc danh mục mã niêm yết và phân ngành trên sàn HSX từ bộ đệm HOSE |
| `BoNapDuLieu` | `src/bien_dong_nganh/nap.py` | Điều phối nạp các nguồn dữ liệu và ghép thành bảng tạm `bang_ghep.parquet` |
| `ThongKeLamSach` | `src/bien_dong_nganh/lam_sach.py` | Ghi nhận số liệu thống kê khuyết tật, khử trùng lặp và lấp phiên thiếu |
| `ChiBao` | `src/bien_dong_nganh/phan_tich.py` | Lớp cơ sở trừu tượng cho các chỉ báo tài chính tính trên chuỗi giá |
| `LoiSuatNgay` | `src/bien_dong_nganh/phan_tich.py` | Tính lợi suất giao dịch theo ngày của từng mã cổ phiếu |
| `Rsi` | `src/bien_dong_nganh/phan_tich.py` | Tính chỉ số sức mạnh tương đối (RSI) phục vụ xác định phiên quá mua |
| `PhanTichNganh` | `src/bien_dong_nganh/phan_tich.py` | Lọc thanh khoản, tổng hợp biến động theo ngành/giai đoạn và kết xuất đáp án |
| `VeBieuDo` | `src/bien_dong_nganh/bieu_do.py` | Trực quan hóa kết quả phân tích thành bộ 4 biểu đồ H1–H4 |

## Quyet dinh lam sach du lieu
<TV2 điền: bảng 3 cột Khuyết tật | Cách xử lý | Lý do>

## Ket qua chinh
<TV3 điền: các con số chép từ ket_qua/tom_tat.json>

## Moi truong
- Python: <gõ `python --version` để xem>
- Hệ điều hành đã chạy thử: Windows 11 <sửa nếu khác>
- Thư viện: ghim phiên bản trong `requirements.txt`