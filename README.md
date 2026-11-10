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
<TV4 điền: từ tạo .venv đến python chay.py --giai-doan tat-ca>

## Cau truc thu muc
<TV4 điền>

## Danh sach lop
<TV4 điền: bảng 3 cột Lớp | Tệp | Trách nhiệm>

## Quyet dinh lam sach du lieu
<TV2 điền: bảng 3 cột Khuyết tật | Cách xử lý | Lý do>

## Ket qua chinh
<TV3 điền: các con số chép từ ket_qua/tom_tat.json>

## Moi truong
- Python: <gõ `python --version` để xem>
- Hệ điều hành đã chạy thử: Windows 11 <sửa nếu khác>
- Thư viện: ghim phiên bản trong `requirements.txt`