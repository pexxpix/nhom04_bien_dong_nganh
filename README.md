# Biến động cổ phiếu theo ngành

Đồ án cuối kỳ MTH10605 (Python for Data Science), nhóm 04. Chương trình Python tổ chức bằng lớp: đọc giá cổ phiếu HOSE từ hai nhà cung cấp, ghép thông tin ngành, làm sạch, rồi trả lời ngành nào biến động mạnh nhất trong từng giai đoạn của thị trường.

- Kho mã: https://github.com/pexxpix/nhom04_bien_dong_nganh
- Thành viên (khớp `cau_hinh.yaml` và `PHAN_CONG.md`):
  - TV1 Trần Phúc Tài, MSSV 24110053: nạp dữ liệu
  - TV2 Lê Thành Khánh, MSSV 24110028: làm sạch
  - TV3 Dương Đăng Khoa, MSSV 24110185: cấu hình và phân tích
  - TV4 Lê Hoài Hậu, MSSV 24110158: biểu đồ, `chay.py`, đóng gói
- Một lệnh chạy toàn bộ: `python chay.py --giai-doan tat-ca`

## Cau hoi phan tich

### Bối cảnh

Từ 01/2023 đến 10/2026 thị trường chứng khoán Việt Nam đi qua ba mốc lớn, và dữ liệu của nhóm phủ trọn cả ba:

1. 2023: phục hồi sau khủng hoảng trái phiếu doanh nghiệp và bất động sản.
2. 3/4/2025: Mỹ công bố thuế đối ứng, VN-Index mất 87,99 điểm (−6,68%), mức giảm lớn nhất tính theo số điểm cho tới lúc đó.
3. 8/4/2026: FTSE Russell xác nhận lộ trình nâng hạng Việt Nam, hiệu lực từ 21/9/2026.

### Câu hỏi

Nguyên văn khoá `cau_hoi` trong `cau_hinh.yaml` và `ket_qua/tom_tat.json`:

> Từ 01/2023 đến 10/2026, thị trường chứng khoán Việt Nam đi qua giai đoạn phục hồi sau khủng hoảng trái phiếu doanh nghiệp - bất động sản, cú sốc thuế đối ứng của Mỹ (4/2025) và việc FTSE Russell xác nhận nâng hạng (4/2026). Xét các cổ phiếu niêm yết trên HOSE đủ thanh khoản: (1) trong từng giai đoạn, ngành nào có độ biến động lợi suất ngày cao nhất và cao gấp bao nhiêu lần ngành thấp nhất; (2) ngành nào giảm sâu nhất trong các phiên sốc thuế từ 3/4 đến 9/4/2025; (3) sau khi nâng hạng được xác nhận, ngành nào có tỷ lệ phiên RSI(14) > 70 cao nhất?

### Giai đoạn và định nghĩa

| Giai đoạn (tên trong cấu hình) | Từ | Đến | Số phiên | Dùng cho |
|---|---|---|---|---|
| hau_khung_hoang_trai_phieu | 01/01/2023 | 02/04/2025 | 559 | vế (1) |
| soc_thue_doi_ung | 03/04/2025 | 09/04/2025 | 4 | vế (2) |
| cho_nang_hang | 10/04/2025 | 07/04/2026 | 247 | vế (1) |
| sau_xac_nhan_nang_hang | 08/04/2026 | 31/10/2026 | 142 | vế (1), (3) |

- Lợi suất ngày = giá đóng cửa điều chỉnh / giá phiên liền trước − 1, tính riêng từng mã.
- Độ biến động của mã = độ lệch chuẩn lợi suất ngày × √250 × 100 (%/năm); độ biến động của ngành = trung vị các mã đủ thanh khoản trong ngành.
- Mã đủ thanh khoản trong một giai đoạn: có khớp lệnh (khối lượng > 0) ở ít nhất 90% số phiên của giai đoạn, và có ít nhất 100 lợi suất. Ngành phải có ít nhất 5 mã như vậy mới được xếp hạng.
- Mức giảm khi sốc = lợi suất tích luỹ qua giai đoạn sốc (giá phiên cuối giai đoạn / giá phiên cuối trước giai đoạn − 1), trung vị theo ngành.
- Tỷ lệ phiên quá mua = số phiên RSI(14) > 70 / số phiên có RSI, trong giai đoạn sau xác nhận nâng hạng. RSI theo trung bình Wilder (1978).
- Giới hạn: đây là thống kê mô tả, chỉ nói "trùng thời điểm", không khẳng định nhân quả, không dự báo.

## Nguon du lieu

Dự án dùng ba nguồn. Hai nguồn giá (CafeF, VNDirect) được nối dọc thành một bảng giá; nguồn doanh nghiệp (HOSE) được ghép vào bảng giá theo `ma_ck` để lấy ngành. Dữ liệu thô nằm trong `data/raw/` (khoảng 230 MB); chương trình không bao giờ sửa hay ghi đè tệp có sẵn trong thư mục này (bộ đệm API mở tệp bằng chế độ `"x"`, chỉ tạo tệp mới).

### Tổng quan ba nguồn

| Nguồn | Cách lấy | Tệp trong `data/raw/` | Kích thước | SHA-256 | Ngày tải |
|---|---|---|---|---|---|
| CafeF, giá đã điều chỉnh, 3 sàn | Tải tay một tệp zip tại https://cafef.vn/du-lieu/du-lieu-download.chn | `cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip` | 48.867.038 byte | `6912108047DD9C31EEC8DD6525AD367F4624F9C7DBCD6A627580F2EBC2A0038C` | 26/11/2026 |
| VNDirect, giá (nguồn giá thứ hai) | REST API `https://api-finfo.vndirect.com.vn/v4/stock_prices`, phân trang | `vndirect/<MA>_trang<NNN>.json` (434 tệp, mỗi mã một tệp) | 180.795.916 byte | tổng bộ đệm: `6D2475A2F23E7C11F890360EA99B0484C5B4527FF57C3EEA2A8A131E6BF9BC18` | 07/12/2026 |
| HOSE: mã, tên, số cổ phiếu lưu hành, ngành | REST API `https://api.hsx.vn/l/api/v1/1/sectors` và `/securities/stock` theo từng `sectorId` | `doanh_nghiep/nhom_nganh.json`, `doanh_nghiep/nganh_<id>_trang<NNN>.json` (17 tệp) | 47.708 byte | tổng bộ đệm: `6F3DD1AFA47C4108ECB3341D04AA484EBBD76424F8B0E2CBE767F07F781AE107` | 27/11/2026 |

Số dòng sau bước nạp (`data/interim/bang_ghep.parquet`): 757.789 dòng, 16 cột; trong đó CafeF 359.340 dòng (HSX 347.545 và 11.795 dòng của mã HSX đã chuyển sang UPCoM), VNDirect 398.449 dòng. Bảng doanh nghiệp HOSE có 407 mã có ngành, 11 ngành; 28 mã của bảng giá không có trong danh sách HOSE hiện tại (đã huỷ niêm yết hoặc chuyển sàn), được gán "Chua phan loai".

Bộ đệm HOSE chỉ giữ ba trường `code`, `name`, `outStanding`; bản ghi gốc có tên người và số điện thoại nên bị bỏ ngay khi tải.

### Tập mã trong phạm vi

Tập mã sinh từ tệp CafeF sàn HSX: mọi mã đúng 3 ký tự chữ hoặc số có ít nhất một phiên trong kỳ 01/01/2023 đến 31/10/2026. Kết quả: 434 mã. Mẫu 3 ký tự loại chứng chỉ quỹ, ETF, chứng quyền, mã `0` và mã rỗng: 2268 mã.

### Vì sao có hai nguồn giá

Khảo sát tệp CafeF Upto 26/11/2026 (`notebooks/1.0-khao-sat-ban-dau.ipynb`, phần 2, số liệu nằm trong đầu ra của notebook) thấy hai vấn đề mà một nguồn CafeF không tự kiểm được:

- Giá chưa được điều chỉnh: 20 phiên CafeF nhảy quá 15% mà VNDirect không nhảy; ở 17/20 phiên, giá CafeF trùng giá đóng chưa điều chỉnh của VNDirect. 9 phiên nằm ở chỗ nối lịch sử UPCoM với HOSE (CafeF giữ lịch sử UPCoM ở giá chưa điều chỉnh): GEE 43,0 ngày 18/07/2024 rồi 15,86 ngày 15/08/2024 (−63,1% giả; VNDirect `adClose` 18,43 → 16,28 → 15,86), BSR 21,9 → 12,89 (−41,1%; VNDirect 13,41 → 13,23 → 12,89). 11 phiên trong cùng một sàn, ví dụ SIP 13/06/2023: CafeF 104,0 kẹp giữa 32,5 và 31,0, VNDirect 31,30, tức quên điều chỉnh đúng một phiên.
- Phiên bị mất: 460 phiên ở 368 mã VNDirect có khớp lệnh trên HOSE nhưng CafeF không có; 03/02/2025 CafeF thiếu nguyên phiên (358 mã), 14/08/2025 thiếu 67 mã.

VNDirect là nguồn thứ hai để đối chiếu từng phiên trùng (359.340 cặp, 29.862 cặp lệch giá > 1%) và để lấp phiên CafeF thiếu khi hai nguồn cùng cơ sở điều chỉnh. Nhóm không gộp hai lần tải CafeF khác ngày, vì giá điều chỉnh của hai lần tải có cơ sở khác nhau sau mỗi sự kiện quyền.

### Giấy phép và cách dùng

CafeF cho tải miễn phí, không công bố giấy phép dữ liệu và ghi số liệu "có giá trị tham khảo"; VNDirect và HOSE là API công khai, không có điều khoản sử dụng riêng. Nhóm chỉ dùng cho học tập, ghi nguồn đầy đủ, không phân phối lại ngoài bài nộp. `data/raw/` và `data/external/` nằm sẵn trong kho GitHub; `data/interim/` và `data/processed/` không có trong kho vì `chay.py` sinh lại được. `data/raw/CACH_LAY_DU_LIEU.md` ghi cách lấy, kích thước và SHA-256 của từng tệp.

### Kiểm dữ liệu giống nhau trên mọi máy

```powershell
# Tệp CafeF
certutil -hashfile data\raw\cafef\dieu_chinh\CafeF.SolieuGD.Upto26112026.zip SHA256
# SHA-256 tổng của một bộ đệm (chạy lại với doanh_nghiep thay cho vndirect)
$ds = Get-ChildItem data\raw\vndirect -File | Sort-Object Name | ForEach-Object { "$($_.Name) $((Get-FileHash $_.FullName -Algorithm SHA256).Hash)`n" }
Get-FileHash -Algorithm SHA256 -InputStream ([IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes(-join $ds)))
```

Linux/macOS:

```bash
sha256sum data/raw/cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip
(cd data/raw/vndirect && for f in $(LC_ALL=C ls); do printf '%s %s\n' "$f" "$(sha256sum "$f" | cut -c1-64 | tr a-f A-F)"; done) | sha256sum
```

Ba mã in ra phải trùng bảng "Tổng quan ba nguồn" (không phân biệt hoa thường; SHA-256 tổng của một bộ đệm là SHA-256 của danh sách "tên tệp + SHA-256 tệp" xếp theo tên). Đã chạy lại sau `python chay.py --giai-doan tat-ca`: `data/raw/` không đổi một byte.

## Cach chay

Máy chưa từng có kho cũng chỉ cần chép lần lượt các lệnh dưới đây. Kho để private, nên `git clone` cần tài khoản GitHub đã được mời vào kho.

### 1. Chuẩn bị môi trường

```powershell
git clone https://github.com/pexxpix/nhom04_bien_dong_nganh.git
cd nhom04_bien_dong_nganh
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

(Linux/macOS: `source .venv/bin/activate`.)

### 2. Dữ liệu thô

`data/raw/` và `data/external/` nằm sẵn trong kho (giảng viên cho đưa lên GitHub ngày 18/12/2026), nên `git clone` ở trên là đã đủ dữ liệu, không cần mạng. `data/interim/` và `data/processed/` trong kho chỉ có `.gitkeep`; chạy `chay.py` thì tệp trong hai thư mục này được sinh lại. `.gitattributes` đánh dấu `data/raw/` và `data/external/` là `-text` để Git không đổi ký tự xuống dòng khi checkout trên Windows, nhờ vậy SHA-256 không đổi.

| Phần | Nằm ở | Nguồn |
|---|---|---|
| Giá CafeF (tải tay) | `data/raw/cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip` | Tải tay ngày 26/11/2026 tại https://cafef.vn/du-lieu/du-lieu-download.chn, mục "Upto 3 sàn, đã điều chỉnh". Giữ nguyên tên tệp, không giải nén, không mở bằng Excel rồi lưu lại. CafeF chỉ để bản mới nhất, nên tải hôm khác sẽ ra tệp khác và số liệu khác. |
| Giá VNDirect (bộ đệm JSON, 434 tệp) | `data/raw/vndirect/` | Bộ đệm API. Nếu thiếu tệp, `python chay.py --giai-doan nap` tự tải mã còn thiếu (cần mạng, ít nhất 7 phút cho đủ 434 mã); khi đó số liệu có thể lệch vì giá điều chỉnh đã đổi. |
| Danh sách HOSE theo ngành (bộ đệm JSON, 17 tệp) | `data/raw/doanh_nghiep/` | Như trên. |

Nếu lấy kho từ tệp nén của bài nộp thay vì `git clone`, dữ liệu cũng đã nằm đúng chỗ.

Kiểm SHA-256 theo mục "Kiểm dữ liệu giống nhau trên mọi máy" ở trên; nguồn, kích thước và mã băm từng phần ghi trong `data/raw/CACH_LAY_DU_LIEU.md`.

### 3. Chạy

```powershell
pytest -q
python chay.py --giai-doan tat-ca
```

Chạy từng bước: `python chay.py --giai-doan {nap,lam-sach,phan-tich,bieu-do}`. Đổi tệp cấu hình: `--cau-hinh <tep.yaml>`.

- Mỗi bước in một dòng `[xong] <ten>`, chi tiết ghi ở `ket_qua/nhat_ky.log`.
- Thoát mã 0 khi thành công; thoát mã 1 và in tên tệp hoặc cột gây lỗi khi có lỗi (không in truy vết); sai tên giai đoạn thì thoát mã 2.
- Không cần mạng khi bộ đệm API đã đủ (log ghi `so tep moi tai` bằng 0 cho cả ba nguồn). Thời gian chạy trên máy nhóm: khoảng 30 giây (xem mục Moi truong).
- Chạy riêng một bước khi bước trước chưa chạy thì chương trình báo tệp còn thiếu và bước cần chạy trước, ví dụ `khong tim thay data/processed/bang_sach.parquet: chay --giai-doan lam-sach truoc`.
- Đầu ra: `data/interim/bang_ghep.parquet`, `data/processed/bang_sach.parquet` (kèm `thong_ke_lam_sach.json`: bộ đếm của lần làm sạch cuối, xem được mà không phải chạy lại), `ket_qua/bang/*.csv`, `ket_qua/hinh/*.png`, `ket_qua/tom_tat.json`, `ket_qua/nhat_ky.log`.
- `notebooks/1.0-khao-sat-ban-dau.ipynb` gồm ba phần, mở bằng VS Code với kernel `.venv` (`requirements.txt` đã có `ipykernel`; muốn mở trên trình duyệt thì cài thêm `jupyterlab`) từ gốc kho hoặc từ `notebooks/` (đường dẫn tính theo gốc kho):
  - Phần 1, thử nguồn dữ liệu (TV1): đọc thử tệp CafeF trong zip, đối chiếu tập mã với bộ đệm HOSE, gọi thử API VNDirect (hai ô này cần mạng).
  - Phần 2, khảo sát khuyết tật dữ liệu thô CafeF (TV2): không gọi mạng, không ghi tệp; bảng đếm khuyết tật và bảng phiên nghi vấn hiện ngay trong notebook.
  - Phần 3, phân tích độ nhạy (TV3, chạy sau `tat-ca`): chỉ đọc lại `ket_qua/bang/b5_do_nhay.csv`; phần tính nằm ở bước `phan-tich`.

## Cau truc thu muc

```
nhom04_bien_dong_nganh/
|-- README.md  PHAN_CONG.md  requirements.txt  cau_hinh.yaml  chay.py  pytest.ini
|-- .gitignore  .gitattributes
|-- data/
|   |-- raw/                       thô, chỉ đọc (có trên GitHub)
|   |   |-- CACH_LAY_DU_LIEU.md
|   |   |-- cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip   (tải tay)
|   |   |-- vndirect/<MA>_trang<NNN>.json                       (bộ đệm API, 434 tệp)
|   |   `-- doanh_nghiep/nhom_nganh.json, nganh_<id>_trang<NNN>.json   (bộ đệm API, 17 tệp)
|   |-- external/.gitkeep          (không dùng; .gitkeep giữ thư mục trên GitHub)
|   |-- interim/bang_ghep.parquet   (sinh từ mã, bước nap; không lên GitHub)
|   `-- processed/bang_sach.parquet (sinh từ mã, bước lam-sach; không lên GitHub)
|-- src/bien_dong_nganh/
|   |-- __init__.py  cau_hinh.py  lop_co_so.py  nap.py  lam_sach.py  phan_tich.py  bieu_do.py
|-- tests/
|   |-- du_lieu_mau/   README.md  tao_mau.py  raw/cafef/  raw/vndirect/  raw/doanh_nghiep/
|   |-- conftest.py  test_nap.py  test_lam_sach.py  test_phan_tich.py  test_bieu_do.py  test_chay.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb   phần 1 thử nguồn, phần 2 khảo sát CafeF, phần 3 đọc độ nhạy
|-- ket_qua/                       (không lên GitHub)
|   |-- hinh/       h0_ty_le_khuyet_tat.png ... h4_bien_dong_truot_su_kien.png   (5 hình)
|   |-- bang/       b1_tong_hop_theo_nganh.csv  b2_tong_hop_theo_giai_doan_nganh.csv
|   |               b3_xep_hang_nganh.csv  b4_giam_khi_soc_hai_cach.csv  b5_do_nhay.csv
|   |               b6_buoc_nhay_gia.csv   (6 bảng)
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    `-- BAO_CAO.pdf  SLIDE.pdf  tu_dien_du_lieu.md
```

Tệp ngoài cây bắt buộc và lý do:

- `pytest.ini`: để pytest tìm thấy gói trong `src/` mà không cần cài gói.
- `tests/conftest.py`: dữ liệu giả 10 mã và cấu hình tạm dùng chung cho test phân tích và biểu đồ.
- `tests/test_chay.py`: kiểm mã thoát của `chay.py`.

## Danh sach lop

| Lớp | Tệp | Trách nhiệm |
|---|---|---|
| `NguonDuLieu` (trừu tượng) | `lop_co_so.py` | Quy định mọi nguồn đọc dữ liệu thô thành bảng đủ cột đã khai, và cách bổ sung bộ đệm. |
| `NguonGiaCafef` | `nap.py` | Đọc mọi CSV (kể cả trong zip) tải tay từ CafeF, sinh tập mã HSX, giữ mã trong kỳ. |
| `NguonGiaVndirect` | `nap.py` | Tải giá từng mã qua API VNDirect vào bộ đệm theo trang, đọc thành bảng cùng lược đồ CafeF. |
| `NguonDoanhNghiepHose` | `nap.py` | Tải danh sách niêm yết HOSE theo nhóm ngành vào bộ đệm, đọc thành một bảng. |
| `BoNapDuLieu` | `nap.py` | Nối các nguồn giá, ghép bảng doanh nghiệp theo `ma_ck`, ghi lại mã không khớp. |
| `LoiDuLieu` và 8 lớp con: `ThieuCotError`, `BangRongError`, `CotToanNaError`, `KhoaTrungError`, `DanhMucLaError`, `DonViGiaError`, `CauHinhError`, `TaiDuLieuError` | `lop_co_so.py` | Ngoại lệ riêng của chương trình; `chay.py` bắt ở một chỗ. |
| `ThongKeLamSach` | `lam_sach.py` | Giữ bốn bộ đếm khuyết tật, cộng dồn qua các bước (`__add__`, `__getitem__`). |
| `BoLamSach` | `lam_sach.py` | Chạy bốn bước làm sạch đúng thứ tự trên một bản sao của bảng. |
| `CauHinh` | `cau_hinh.py` | Đọc `cau_hinh.yaml`, báo `CauHinhError` kèm tên khoá nếu thiếu khoá, ngưỡng không phải số hoặc ngày sai. |
| `ChiBao` (trừu tượng) | `lop_co_so.py` | Quy định mọi chỉ báo nhận chuỗi giá một mã, trả chuỗi cùng độ dài. |
| `LoiSuatNgay`, `Rsi`, `BienDongTruot` | `phan_tich.py` | Ba chỉ báo: lợi suất so phiên trước, RSI theo trung bình Wilder, độ biến động trượt n phiên. |
| `PhanTichNganh` | `phan_tich.py` | Thêm chỉ báo theo mã, gắn giai đoạn, tổng hợp theo ngành và giai đoạn. |
| `PhanTichDoNhay` | `phan_tich.py` | Trả lời lại câu hỏi với từng phương án khai ở mục `do_nhay` của cấu hình. |
| `BoVe` (trừu tượng) | `bieu_do.py` | Giữ phần chung của khâu vẽ: kiểu chữ, nhãn có dấu, cách lưu PNG. |
| `VeBieuDo` | `bieu_do.py` | Vẽ bốn hình H1–H4 từ kết quả của `PhanTichNganh`. |
| `VeKhuyetTat` | `bieu_do.py` | Vẽ hình H0 (tỷ lệ khuyết tật) từ bộ đếm của `BoLamSach`. |

Sáu hàm công khai (`__init__.py`): `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`, `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`. `nap_du_lieu` nhận thư mục `data/` hoặc `data/raw/`; các thư mục con của từng nguồn lấy từ mục `thu_muc_con` của `cau_hinh.yaml`.

Thiết kế: `BoNapDuLieu` chứa các `NguonDuLieu` và `PhanTichNganh` chứa các `ChiBao` (lớp trừu tượng), nên thêm nguồn hoặc chỉ báo chỉ cần viết thêm một lớp con. Test `test_them_chi_bao_khong_sua_phan_tich` tạo một chỉ báo mới ngay trong test và chạy được mà không sửa `PhanTichNganh`.

## Quyet dinh lam sach du lieu

| Khuyết tật | Cách xử lý | Lý do chọn và hệ quả của cách khác |
|---|---|---|
| Kiểu sai: ngày hai dạng (`20261030` và `2026-10-30`), số có dấu phẩy | Đọc ngày theo định dạng riêng từng nguồn, `errors="coerce"`; bỏ dấu phẩy trước khi đổi số | Mỗi nguồn có một định dạng cố định, khai trong cấu hình. Cách khác: đọc chung một định dạng thì nửa cột thành `NaT`, 359.340 dòng CafeF bị bỏ nhầm; `to_numeric(errors="coerce")` thẳng thì 721.781 ô `kl_luu_hanh` hợp lệ thành `NaN` |
| Danh mục chưa chuẩn: nhãn sàn `HSX`/`HOSE`, nhãn ngành tiếng Anh | Ánh xạ trong `cau_hinh.yaml`; giá trị lạ thì báo `DanhMucLaError` | Một bảng ánh xạ, sửa không đụng mã. Cách khác: không chuẩn hoá thì `groupby("san")` tách một sàn thành hai; bỏ qua nhãn lạ thì một ngành mới bị mất im lặng |
| Bản ghi trùng giữa hai nguồn | Giữ dòng có giá, rồi nguồn đứng trước trong `uu_tien`; ghi log số cặp lệch > 1% | CafeF là nguồn chính (lịch sử dài trong một tệp). Cách khác: giữ cả hai thì một phiên đếm hai lần và sinh lợi suất 0% giả; giữ VNDirect thì trộn hai cơ sở điều chỉnh |
| Phiên CafeF thiếu | Lấp từ VNDirect nếu phiên đó có khớp lệnh và phiên trùng gần nhất trước đó hai nguồn lệch ≤ 1%; không thì bỏ, ghi log | Cùng cơ sở thì giá nối liền mạch. Cách khác: `ffill` tạo lợi suất 0% không có thật; lấp không kiểm thì sinh lợi suất giả ở chỗ nối (cỡ 2,3% ở FPT); nội suy thì bịa giá |
| Dòng VNDirect khối lượng 0 ở phiên CafeF không có | Bỏ, không lấp; ghi số dòng vào log | Đó là giá tham chiếu ngày mã tạm ngưng, không phải phiên giao dịch. Cách khác: giữ 32.017 dòng thì thêm phiên lợi suất 0%, độ biến động mã kém thanh khoản thấp giả tạo |
| Dòng VNDirect khối lượng rỗng ở phiên CafeF không có | Bỏ, không lấp; đếm riêng (`bo_dong/khoi_luong_rong`), không gộp với khối lượng 0 | Không biết phiên đó có khớp lệnh hay không, nên không dùng để lấp phiên thiếu. Mã kiểm `isna()` tường minh vì mọi phép so với `NaN` đều `False`. Dữ liệu thật hiện không có dòng nào như vậy (0 dòng) |
| Thiếu `dong_dc` hoặc ngày hỏng | Ưu tiên dòng có giá của nguồn kia khi bỏ trùng; còn thiếu thì bỏ dòng | Không có giá thì không có lợi suất. Cách khác: điền giá hôm trước tạo lợi suất 0% giả; điền trung bình tạo bước nhảy giả |
| Thiếu `nganh` (mã không khớp HOSE) | Gán "Chua phan loai", loại khỏi xếp hạng, liệt kê mã trong log | Giữ được giá, đếm được số mã bị ảnh hưởng (28 mã, 13.506 dòng, tên ghi trong log). Cách khác: `inner join` thì 28 mã biến mất không ai biết; đoán ngành theo tên công ty thì đưa phân loại chưa kiểm chứng vào kết quả |
| Đơn vị giá khác giữa hai nguồn | Nhân `he_so_don_vi`; trung vị tỷ số ngoài [0,5; 2] thì dừng với `DonViGiaError` | Lỗi đơn vị làm hỏng mọi phép so, nên dừng thay vì đoán. Cách khác: không kiểm thì mọi cặp trùng lệch nghìn lần |
| Thiếu `khoi_luong` ở dòng CafeF (nguồn chính) | Giữ dòng, để `NaN` | Khối lượng chỉ dùng để lọc thanh khoản; phiên đó không tính là có giao dịch. Cách khác: bỏ dòng làm mất giá hợp lệ; `fillna(0)` thì lẫn với phiên tạm ngưng. Dòng VNDirect khối lượng rỗng dùng để lấp phiên thì bỏ (dòng trên) |
| Mã `0`, mã rỗng trong CafeF | Loại ở bước nạp (không khớp mẫu mã), ghi số dòng vào log | Không phải mã cổ phiếu. Cách khác: lọt vào bảng thì thành "mã" không có ngành |
| Phiên mất còn lại sau khi lấp | Không thêm dòng; ghi log. Lợi suất nối qua phiên mất (12.099 lợi suất, 3,4%) bị đặt `NaN` khi tính độ biến động (`phan_tich.bo_loi_suat_qua_phien_mat`) | Không bịa phiên. Lợi suất qua k phiên là lợi suất nhiều ngày; đưa vào độ lệch chuẩn như lợi suất một ngày rồi nhân √250 sẽ thổi phồng biến động mã ít thanh khoản. Tắt khoá thì ra lại số cũ (Tiện ích sau nâng hạng 17,71 thay 17,94). Cách khác: chia cho √k; `ffill` tạo lợi suất 0% giả. RSI và biến động trượt (H4) vẫn tính trên chuỗi giá |
| Bước nhảy giá: \|lợi suất `dong_dc`\| > 7,5% (`kiem_tra.nguong_nhay_gia`) | Chỉ gắn cờ, không sửa giá; danh sách đầy đủ (mã, ngày, phiên trước, lợi suất, số phiên cách) ở `BoLamSach.buoc_nhay` để soát tay | Ngưỡng = biên độ HOSE ±7% cộng 0,5% dung sai làm tròn giá điều chỉnh, nên mọi phiên vượt biên độ đều lọt vào danh sách: ngày giao dịch không hưởng quyền, phiên sau tạm ngừng, hoặc lỗi giá. Cách khác: ngưỡng 15% cũ lỏng gấp đôi biên độ, bỏ sót 832 trong 954 bước nhảy; tự sửa giá thì phải đoán nguyên nhân từng ca |
| Giá cao thấp hơn mở/đóng, hoặc giá thấp cao hơn mở/đóng | Chỉ gắn cờ trong log, không sửa | Phân tích chỉ dùng `dong_dc`, nên không ảnh hưởng kết quả. Cách khác: kẹp cao/thấp theo mở/đóng là sửa giá nguồn mà không có căn cứ |

Thiếu xử lý theo từng cột, không dùng một lệnh `dropna()` chung: `dong`, `gia_tran`, `gia_san` trống ở mọi dòng CafeF vì nguồn không có, `dropna()` sẽ xoá gần hết bảng (xem mục 3.4 báo cáo).

Các bước chạy theo thứ tự: đổi kiểu, chuẩn hoá danh mục, bỏ trùng và lấp phiên, cuối cùng là xử lý thiếu. Nếu bỏ trùng trước khi đổi kiểu thì hai dạng ngày không được nhận là cùng một ngày.

`data/interim/bang_ghep.parquet` được lưu sau `.astype("string")`, tức mọi cột ở dạng chuỗi thô như khi nạp. Nhóm cố ý để vậy: bước làm sạch đọc lại tệp này rồi tự đổi kiểu, nên đếm được số ô kiểu sai (`kieu_sai`) và chạy lại được từ bước làm sạch mà không cần nạp lại. Nếu lưu sẵn kiểu số thì các ô như `21,380,521` hay `abc` đã thành `NaN` từ trước và không còn đếm được.

### Số liệu đã xử lý

| Khoá trong `tom_tat.json` | Số ô/dòng đã xử lý | Số loại |
|---|---|---|
| `kieu_sai` | 1.081.121 ô | 2 loại: ngày không ở dạng ISO (359.340 ô, số nguyên `YYYYMMDD` của CafeF), số có dấu phẩy (721.781 ô ở cột `kl_luu_hanh`) |
| `danh_muc_chuan_hoa` | 1.069.326 ô | 12 nhãn: 1 nhãn sàn (`HSX` → `HOSE`), 11 nhãn ngành tiếng Anh → tiếng Việt |
| `ban_ghi_trung` | 359.340 dòng | 1 loại: cùng (`ma_ck`, `ngay`) ở cả CafeF và VNDirect; 29.862 cặp lệch giá > 1% (nhiều nhất SJS, FPT 951 cặp) |
| `gia_tri_thieu` | 14.362 | 2 loại: 856 phiên CafeF thiếu lấp từ VNDirect; 13.506 dòng thiếu ngành (28 mã) gán "Chua phan loai" |

Hình `ket_qua/hinh/h0_ty_le_khuyet_tat.png` vẽ từng loại khuyết tật con theo tỷ lệ trên 757.789 dòng trước làm sạch (lấy từ `BoLamSach.chi_tiet`). Số dòng bị loại cộng lại đúng chênh lệch: 359.340 trùng + 32.017 không khớp lệnh + 6.236 lệch cơ sở = 397.593 = 757.789 − 360.196.

Ngoài bốn bộ đếm: bỏ 6.236 dòng VNDirect lệch cơ sở điều chỉnh và 32.017 dòng VNDirect không khớp lệnh (khối lượng 0; không có dòng nào khối lượng rỗng); còn 27.330 phiên mất ở 206 mã (giữ nguyên, ghi log).

Hai loại khuyết tật sau chỉ được gắn cờ, không sửa và không bỏ dòng.

Bước nhảy giá trên 7,5% có 954 lần ở 55 mã (ngưỡng cũ 15% chỉ bắt được 122 lần). 589 lần nằm giữa hai phiên liền kề, 365 lần nối qua phiên mất. Bước nhảy tập trung ở mã ít thanh khoản: mười mã nhiều nhất (SII 108, HOT 84, HU3 75, VVS 74, LEC 61, MCG 61, QBS 50, APC 49, SCD 49, POM 48) chiếm 659 lần. Kiểm tay mã ADP: giá đóng cửa chưa điều chỉnh của VNDirect cũng nhảy đúng như vậy (13,7 → 16,0 nghìn đồng ngày 11/01/2023, khớp 200 cổ phiếu), nên bước nhảy có sẵn trong dữ liệu nguồn, không do bước ghép hay điều chỉnh giá sinh ra. Danh sách đầy đủ ở `BoLamSach.buoc_nhay`.

Giá cao/thấp lệch khỏi giá mở/đóng ở 46.245 dòng (358 mã), toàn bộ là dòng CafeF. Nhóm đã kiểm nguyên nhân: CafeF điều chỉnh cột đóng cửa và cột cao/thấp không hoàn toàn giống nhau, lệch ở chữ số thập phân thứ tư. Ở 46.185 dòng trong số này, giá đóng cửa bằng giá cao nhất trong bản VNDirect cùng phiên, còn ở CafeF thì `dong_dc` nhỉnh hơn `cao` vài phần chục nghìn (ví dụ AAA 03/01/2023: cao 6,5787, đóng 6,5791). Độ lệch trung vị 0,008%, chỉ 84 dòng lệch quá 0,5%; cùng các phiên này, bản VNDirect chỉ có 5 dòng lệch. Không ảnh hưởng kết quả vì phân tích chỉ dùng `dong_dc`.

## Ket qua chinh

Lần chạy cuối: 19/12/2026, `so_dong_tho` = 757.789, `so_dong_sach` = 360.196 (434 mã, 952 phiên từ 03/01/2023 đến 30/10/2026). Số dưới đây chép từ `ket_qua/tom_tat.json` và `ket_qua/bang/`; riêng các số khi loại từng mã (ASP, PVP, DHM, CMG, DGW, ELC) là tính thêm trên bảng sạch.

### Vế (1): độ biến động theo ngành, từng giai đoạn

| Giai đoạn | Ngành cao nhất (%/năm) | Ngành thấp nhất (%/năm) | Cao gấp (lần) |
|---|---|---|---|
| hau_khung_hoang_trai_phieu | Bất động sản 35,87 | Tiện ích 23,53 | 1,52 |
| cho_nang_hang | Bất động sản 39,54 | Tiện ích 23,31 | 1,70 |
| sau_xac_nhan_nang_hang | Năng lượng 39,57 | Tiện ích 17,94 | 2,21 |

Thứ hạng không giữ nguyên: Bất động sản dẫn đầu hai giai đoạn đầu rồi tụt xuống thứ hai (30,00) sau khi nâng hạng được xác nhận, nhường chỗ cho Năng lượng; Tiện ích thấp nhất cả ba giai đoạn, nên khoảng cách cao/thấp nới rộng từ 1,52 lên 2,21 lần.

### Vế (2): mức giảm khi sốc thuế 3–9/4/2025

Ngành giảm sâu nhất: Công nghệ thông tin (lợi suất tích luỹ −24,07%, trung vị 5 mã), sát sau là Bất động sản −23,40% và Năng lượng −22,36%; Tiện ích giảm ít nhất (−8,89%).

### Vế (3): quá mua sau khi nâng hạng được xác nhận

Ngành có tỷ lệ phiên RSI(14) > 70 cao nhất: Năng lượng (7,33% số phiên), đứng sau là Nguyên vật liệu (3,72%). Khoảng cách này phần lớn do mã ASP, chiếm 54 trong 104 phiên quá mua của ngành. Loại ASP (khoá `phan_tich.ma_loai_tru`) thì Năng lượng còn 3,92%, vẫn đứng đầu nhưng sát Nguyên vật liệu; loại thêm PVP thì còn 2,47% và Nguyên vật liệu lên đầu.

### Hình và bảng

- `ket_qua/hinh/h0_ty_le_khuyet_tat.png` (khuyết tật dữ liệu), `h1_bien_dong_theo_giai_doan.png`, `h2_giam_khi_soc_thue.png`, `h3_qua_mua_sau_nang_hang.png`, `h4_bien_dong_truot_su_kien.png`
- `ket_qua/bang/b1_tong_hop_theo_nganh.csv`, `b2_tong_hop_theo_giai_doan_nganh.csv`
- `ket_qua/bang/b3_xep_hang_nganh.csv` (xếp hạng mọi ngành), `b4_giam_khi_soc_hai_cach.csv` (vế 2 theo trung vị và theo vốn hoá), `b5_do_nhay.csv` (độ nhạy)
- `ket_qua/bang/b6_buoc_nhay_gia.csv`: mọi bước nhảy giá vượt `kiem_tra.nguong_nhay_gia` (biên độ HOSE 7% + 0,5% dung sai), chỉ gắn cờ, để soát tay: mã, ngày, phiên trước, lợi suất, số phiên cách nhau, nguồn

### Giới hạn

Thống kê mô tả, không nhân quả. Giai đoạn sốc chỉ 4 phiên; giai đoạn sau nâng hạng 142 phiên. Số mã đủ thanh khoản mỗi ngành dao động từ 5 (Công nghệ thông tin) đến 85 (Công nghiệp); Công nghệ thông tin không đủ 5 mã trong giai đoạn sau nâng hạng, Dịch vụ truyền thông (3 mã) không đủ ở giai đoạn nào, nên không được xếp hạng ở những chỗ đó. Ngành lấy theo phân loại HOSE hiện tại, không có lịch sử đổi ngành. Có sai lệch sống sót: ngành lấy từ danh sách niêm yết HOSE hiện tại, nên 28 mã đã huỷ niêm yết hoặc chuyển sàn trong 2023–2026 không có ngành, bị gán "Chua phan loai" và không vào xếp hạng ngành; mã huỷ niêm yết mà tệp CafeF Upto không còn giữ (nếu có) thì không có trong bảng. Mã rời sàn thường là mã yếu, nên độ biến động và mức giảm khi sốc của ngành có thể bị ước lượng thấp.

Vế (2) phụ thuộc vào cách tính: theo trung vị thì Công nghệ thông tin giảm sâu nhất (−24,07%, 5 mã), theo vốn hoá thì ngành này chỉ giảm 14,77% vì FPT chiếm 90,2% vốn hoá và giảm 13,69%; khi đó Năng lượng giảm sâu nhất (−23,91%). Trung vị của 5 mã cũng dễ đổi theo từng mã: bỏ CMG, DGW hoặc ELC rồi tính trên bốn mã còn lại thì Công nghệ thông tin giảm khoảng 22%, và Bất động sản (−23,40%) thành ngành giảm sâu nhất. Vốn hoá dùng số cổ phiếu ngày 27/11/2026, không phải của tháng 4/2025, nên chỉ để đối chiếu.

Độ nhạy (`ket_qua/bang/b5_do_nhay.csv`, năm phương án ở mục `do_nhay` của `cau_hinh.yaml`): ngành đứng đầu và đứng cuối ở vế (1), (2) không đổi ở mọi phương án. Ở vế (3), nâng ngưỡng RSI lên 80 (1,41%) hoặc đổi chu kỳ sang 21 (5,01%) thì Năng lượng vẫn đứng đầu; đổi cả hai cùng lúc thì Nguyên vật liệu (0,43%) vượt Năng lượng (0,28%). Lần đổi chỗ này do giá lỗi của mã DHM: CafeF ghi 2,40 ngày 27/05/2026 rồi 6,45 ngày 28/05/2026 (+169%), còn VNDirect ghi 6,45 ở cả hai phiên. DHM chiếm 21 trong 26 phiên quá mua của Nguyên vật liệu ở phương án này; loại DHM thì ngành còn 0,08% và Năng lượng vẫn đứng đầu. Ngưỡng thanh khoản 80% làm tỷ số cao/thấp sau nâng hạng giảm từ 2,21 xuống 2,08.

## Moi truong

| Mục | Giá trị |
|---|---|
| Python | 3.12.10 |
| Hệ điều hành đã chạy thử | Windows 11 Home 64-bit |
| Dựng lại từ `requirements.txt` (thư mục chép mới, `.venv` mới, chặn mạng khi chạy) | 19/12/2026, trên cùng máy: mọi test qua, `tat-ca` thoát mã 0, bảng và hình trùng từng byte với `ket_qua/` của nhóm |
| Thư viện | `requirements.txt` là kết quả `pip freeze` trong `.venv` sạch, ghim đủ 47 gói gồm cả phụ thuộc gián tiếp (pillow, contourpy, fonttools, urllib3, certifi, python-dateutil...). Tám thư viện trực tiếp: pandas 3.1.1, numpy 2.5.4, pyarrow 26.0.1, PyYAML 6.0.4, requests 2.34.2, matplotlib 3.11.2, pytest 9.2.0; ipykernel 7.4.0 chỉ để chạy notebook, không được import trong `src/` hay `chay.py` |
| Kiểm thử | `pytest -q`: 84 test qua (kể cả một test chạy đủ bốn bước và ghi `tom_tat.json` trên dữ liệu mẫu), dưới một phút, không cần mạng, không cần `data/` |
| Thời gian `--giai-doan tat-ca` | Khoảng 30 giây khi máy rảnh; đo ngày 18/12/2026 lúc máy đang chạy nhiều chương trình khác thì dưới 2 phút (giới hạn của đề là 5 phút). Số giây của lần chạy cuối ghi ở khoá `thoi_gian_chay_giay` trong `tom_tat.json` |
| Mạng | Không cần khi bộ đệm API và tệp CafeF đã có trong `data/raw/` |
