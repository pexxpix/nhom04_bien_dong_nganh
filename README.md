# Bien dong co phieu theo nganh

Đồ án cuối kỳ MTH10605 (Python for Data Science), nhóm 04. Chương trình Python tổ chức bằng lớp: đọc giá cổ phiếu HOSE từ hai nhà cung cấp, ghép thông tin ngành, làm sạch, rồi trả lời ngành nào biến động mạnh nhất trong từng giai đoạn của thị trường.

- Kho mã: https://github.com/pexxpix/nhom04_bien_dong_nganh
- Thành viên: [ĐIỀN: họ tên + MSSV của 4 người, khớp `cau_hinh.yaml` và `PHAN_CONG.md`]
- Một lệnh chạy toàn bộ: `python chay.py --giai-doan tat-ca`

## Cau hoi phan tich

<!-- Gợi ý: TV3 giữ mục này. Câu hỏi phải GIỐNG TỪNG CHỮ với khoá cau_hoi trong cau_hinh.yaml và tom_tat.json.
Nguồn nội dung: mục 2 của doanpython.md. Chốt phạm vi mã (toàn HSX hay VN100) với cả nhóm trước khi chép. -->

### Bối cảnh

Từ 01/2023 đến 10/2026 thị trường chứng khoán Việt Nam đi qua ba mốc lớn, và dữ liệu của nhóm phủ trọn cả ba:

1. 2023: phục hồi sau khủng hoảng trái phiếu doanh nghiệp và bất động sản.
2. 3/4/2025: Mỹ công bố thuế đối ứng, VN-Index giảm mạnh nhất lịch sử trong một phiên.
3. 8/4/2026: FTSE Russell xác nhận lộ trình nâng hạng Việt Nam.

[ĐIỀN: nguồn báo cho từng mốc, chép từ phần Nguồn của doanpython.md]

### Câu hỏi

> [ĐIỀN: nguyên văn câu hỏi ba vế ở mục 2.2 của doanpython.md]

### Giai đoạn và định nghĩa

| Giai đoạn (tên trong cấu hình) | Từ | Đến | Dùng cho |
|---|---|---|---|
| hau_khung_hoang_trai_phieu | 01/01/2023 | 02/04/2025 | vế (1) |
| soc_thue_doi_ung | 03/04/2025 | 09/04/2025 | vế (2) |
| cho_nang_hang | 10/04/2025 | 07/04/2026 | vế (1) |
| sau_xac_nhan_nang_hang | 08/04/2026 | 31/10/2026 | vế (1), (3) |

- Lợi suất ngày = giá đóng cửa điều chỉnh / giá phiên liền trước − 1, tính riêng từng mã.
- Độ biến động của mã = độ lệch chuẩn lợi suất ngày × √250 × 100 (%/năm); độ biến động của ngành = trung vị các mã đủ thanh khoản trong ngành.
- Mức giảm khi sốc = lợi suất tích luỹ qua giai đoạn sốc, trung vị theo ngành.
- Tỷ lệ phiên quá mua = số phiên RSI(14) > 70 / số phiên có RSI, trong giai đoạn sau xác nhận nâng hạng.
- Giới hạn: đây là thống kê mô tả, chỉ nói "trùng thời điểm", không khẳng định nhân quả, không dự báo.

## Nguon du lieu

Dự án dùng ba nguồn. Hai nguồn giá (CafeF, VNDirect) được nối dọc thành một bảng giá; nguồn doanh nghiệp (HOSE) được ghép vào bảng giá theo `ma_ck` để lấy ngành. Dữ liệu thô nằm trong `data/raw/`; chương trình không bao giờ sửa hay ghi đè tệp có sẵn trong thư mục này.

### Tổng quan ba nguồn

| Nguồn | Cách lấy | Tệp trong `data/raw/` | Kích thước | SHA-256 | Ngày tải |
|---|---|---|---|---|---|
| CafeF, giá đã điều chỉnh, 3 sàn | Tải tay một tệp zip tại https://cafef.vn/du-lieu/du-lieu-download.chn | `cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip` | 48,867,038 bytes| 6912108047DD9C31EEC8DD6525AD367F4624F9C7DBCD6A627580F2EBC2A0038C | 26/11/2026 |
| VNDirect, giá (nguồn giá thứ hai) | REST API `https://api-finfo.vndirect.com.vn/v4/stock_prices`, phân trang | `vndirect/<MA>_trang<NNN>.json` ([ĐIỀN: số] tệp) | [ĐIỀN: MB] | SHA-256 tổng bộ đệm: [ĐIỀN] | [ĐIỀN] |
| HOSE, mã, tên, số cổ phiếu lưu hành, ngành | REST API `https://api.hsx.vn/l/api/v1/1/sectors` và `/securities/stock` theo từng `sectorId` | `doanh_nghiep/nhom_nganh.json`, `doanh_nghiep/nganh_<id>_trang<NNN>.json` | [ĐIỀN: KB] | gộp trong SHA-256 tổng bộ đệm | [ĐIỀN] |

Hai nguồn giá được nối dọc thành một bảng; bảng doanh nghiệp HOSE được ghép vào bảng giá theo ma_ck để lấy cột nganh.

### Tập mã trong phạm vi

Tập mã sinh từ tệp CafeF sàn HSX: mọi mã đúng 3 ký tự chữ hoặc số có ít nhất một phiên trong kỳ 01/01/2023 đến 31/10/2026. Kết quả: 434 mã. Mẫu 3 ký tự loại chứng chỉ quỹ, ETF, chứng quyền, mã `0` và mã rỗng: 2268 mã.

### Vì sao có hai nguồn giá

Ba vấn đề mà một nguồn CafeF không tự kiểm được:
- Nghi CafeF bỏ sót điều chỉnh sự kiện quyền: GEE 15/08/2024 −63,1% và BSR 20/01/2025−41,1%.
- Nghi điểm giá đột biến sai:SIP 13/06/2023 +219,9% rồi 14/06/2023 −70,2%.
- 110 phiên bị mất:SIP 36, GEE 34, VTP 11, BSR 10, VPL 2, TPB 1, VCB 1, VCG 1.Không biết là mã không giao dịch thật hay CafeF thiếu dòng.
### Giấy phép và cách dùng

CafeF cho tải miễn phí, không công bố giấy phép dữ liệu và ghi số liệu "có giá trị tham khảo"; VNDirect và HOSE là API công khai, không có điều khoản sử dụng riêng. Nhóm chỉ dùng cho học tập, ghi nguồn đầy đủ, không phân phối lại ngoài bài nộp. Dữ liệu thô không đẩy lên GitHub (`data/` nằm trong `.gitignore`); nhóm trao đổi qua [ĐIỀN: Drive hoặc nơi khác] kèm các mã SHA-256 ở trên.

### Kiểm dữ liệu giống nhau trên mọi máy

```powershell
Get-FileHash data\raw\cafef\dieu_chinh\CafeF.SolieuGD.Upto26112026.zip -Algorithm SHA256
python bam_bo_dem.py data/raw
```

Hai kết quả phải trùng bảng "Tổng quan ba nguồn". Đã xác nhận trùng: [ĐIỀN: tên, ngày].

## Moi truong

| Mục | Giá trị |
|---|---|
| Phiên bản Python | [ĐIỀN: kết quả `python --version`] |
| Hệ điều hành đã chạy thử | [ĐIỀN: ví dụ Windows 11] |
| Chạy thử trên máy sạch (không có sẵn môi trường) | [ĐIỀN: hệ điều hành, ngày, kết quả] |
| Thư viện | Ghim phiên bản trong `requirements.txt` (pandas, numpy, requests, pyyaml, pyarrow, matplotlib, pytest) |
| Thời gian `--giai-doan tat-ca` | [ĐIỀN: giây; đề yêu cầu dưới 5 phút] |
| Mạng | Không cần khi bộ đệm API và tệp CafeF đã đủ trong `data/raw/`; chỉ cần khi tải bộ đệm lần đầu |

Cài và chạy thử:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
python chay.py --giai-doan tat-ca
```

Điều kiện: đặt dữ liệu thô đúng chỗ như mục "Nguon du lieu". Hướng dẫn đầy đủ ở mục "Cach chay".

## Cach chay

<!-- Gợi ý: TV4 giữ mục này. Viết cho người chưa từng thấy kho: chép từng lệnh là chạy được. -->

### 1. Chuẩn bị môi trường

```powershell
git clone https://github.com/pexxpix/nhom04_bien_dong_nganh.git
cd nhom04_bien_dong_nganh
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

(Linux/macOS: `source .venv/bin/activate`.)

### 2. Đặt dữ liệu thô

Dữ liệu không nằm trên GitHub (`data/` bị `.gitignore`). Đặt đúng chỗ:

- `data/raw/cafef/dieu_chinh/CafeF.SolieuGD.Upto26112026.zip`
- `data/raw/vndirect/` (bộ đệm JSON)
- `data/raw/doanh_nghiep/` (bộ đệm JSON)

Nhận dữ liệu từ [ĐIỀN: nơi nhóm chia sẻ], rồi kiểm SHA-256 theo mục "Nguon du lieu".

### 3. Chạy

```powershell
pytest -q
python chay.py --giai-doan tat-ca
```

Chạy từng bước: `python chay.py --giai-doan {nap,lam-sach,phan-tich,bieu-do}`.

- Mỗi bước in một dòng `[xong] <ten>`, chi tiết ghi ở `ket_qua/nhat_ky.log`.
- Thoát mã 0 khi thành công; thoát mã 1 và in tên tệp hoặc cột gây lỗi khi có lỗi.
- Không cần mạng khi bộ đệm API đã đủ. Thời gian chạy trên máy nhóm: [ĐIỀN: giây] (đề yêu cầu dưới 5 phút).
- Đầu ra: `data/interim/bang_ghep.parquet`, `data/processed/bang_sach.parquet`, `ket_qua/bang/*.csv`, `ket_qua/hinh/*.png`, `ket_qua/tom_tat.json`, `ket_qua/nhat_ky.log`.

## Cau truc thu muc

<!-- Gợi ý: TV4. Cây phải đúng mục 4 của đề; chỉ được THÊM tệp, không đổi tên hay bỏ tệp bắt buộc. -->

```
nhom04_bien_dong_nganh/
|-- README.md  PHAN_CONG.md  requirements.txt  cau_hinh.yaml  chay.py  pytest.ini  .gitignore
|-- data/
|   |-- raw/        cafef/dieu_chinh/  vndirect/  doanh_nghiep/   (dữ liệu thô, không sửa)
|   |-- external/   (bảng tra cứu nếu có)
|   |-- interim/    bang_ghep.parquet    (sinh từ mã)
|   `-- processed/  bang_sach.parquet    (sinh từ mã)
|-- src/bien_dong_nganh/
|   |-- __init__.py  lop_co_so.py  nap.py  lam_sach.py  cau_hinh.py  phan_tich.py  bieu_do.py
|-- tests/
|   |-- du_lieu_mau/  conftest.py  test_nap.py  test_lam_sach.py  test_phan_tich.py  test_bieu_do.py  test_chay.py
|-- notebooks/1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/        hinh/  bang/  tom_tat.json  nhat_ky.log
`-- tai_lieu/       BAO_CAO.pdf  SLIDE.pdf  tu_dien_du_lieu.md
```

Tệp ngoài cây bắt buộc và lý do: `pytest.ini` (để pytest tìm thấy gói trong `src/`), `tests/conftest.py` (dữ liệu giả dùng chung cho test), `tests/test_chay.py` (kiểm mã thoát của `chay.py`). [ĐIỀN: thêm `bam_bo_dem.py`, `khao_sat_cafef.py` nếu có trong kho]

## Danh sach lop

<!-- Gợi ý: TV4. Bảng PHẢI khớp mã thật trong src/. Mỗi lần đổi tên lớp hoặc tệp thì sửa lại bảng này. -->

| Lớp | Tệp | Trách nhiệm |
|---|---|---|
| `NguonDuLieu` (trừu tượng) | `lop_co_so.py` | Quy định mọi nguồn đọc dữ liệu thô thành bảng đủ cột đã khai, và cách bổ sung bộ đệm. |
| `NguonGiaCafef` | `nap.py` | Đọc mọi CSV (kể cả trong zip) tải tay từ CafeF, sinh tập mã HSX, giữ mã trong kỳ. |
| `NguonGiaVndirect` | `nap.py` | Tải giá từng mã qua API VNDirect vào bộ đệm theo trang, đọc thành bảng cùng lược đồ CafeF. |
| `NguonDoanhNghiepHose` | `nap.py` | Tải danh sách niêm yết HOSE theo nhóm ngành vào bộ đệm, đọc thành một bảng. |
| `BoNapDuLieu` | `nap.py` | Nối các nguồn giá, ghép bảng doanh nghiệp theo `ma_ck`, ghi lại mã không khớp. |
| `LoiDuLieu` + 8 lớp con | `lop_co_so.py` | Ngoại lệ riêng của chương trình; `chay.py` bắt ở một chỗ. |
| `ThongKeLamSach` | `lam_sach.py` | Giữ bốn bộ đếm khuyết tật, cộng dồn qua các bước. |
| `BoLamSach` | `lam_sach.py` | Chạy bốn bước làm sạch đúng thứ tự trên một bản sao của bảng. |
| `CauHinh` | `cau_hinh.py` | Đọc `cau_hinh.yaml`, báo lỗi nếu thiếu khoá. |
| `ChiBao` (trừu tượng) | `lop_co_so.py` | Quy định mọi chỉ báo nhận chuỗi giá một mã, trả chuỗi cùng độ dài. |
| `LoiSuatNgay`, `Rsi` | `phan_tich.py` | Hai chỉ báo: lợi suất so phiên trước, RSI theo trung bình Wilder. |
| `PhanTichNganh` | `phan_tich.py` | Thêm chỉ báo theo mã, gắn giai đoạn, tổng hợp theo ngành và giai đoạn. |
| `VeBieuDo` | `bieu_do.py` | Vẽ bốn biểu đồ trả lời ba vế câu hỏi, lưu PNG. |

Sáu hàm công khai (`__init__.py`): `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`, `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`.

Thiết kế: `BoNapDuLieu` nhận `NguonDuLieu` và `PhanTichNganh` nhận `ChiBao` (lớp trừu tượng), nên thêm nguồn hoặc chỉ báo chỉ cần viết thêm một lớp con.

## Quyet dinh lam sach du lieu

<!-- Gợi ý: TV2. Đúng 3 cột. Mỗi dòng nêu hệ quả của cách làm khác (điều kiện của mức Tốt, tiêu chí 3).
Số ô/số loại tách ra bảng phụ bên dưới để bảng chính vẫn đúng 3 cột. Nội dung gốc: mục 4 của doanpython.md. -->

| Khuyết tật | Cách xử lý | Lý do |
|---|---|---|
| Kiểu sai: ngày hai dạng (`20261030` và `2026-10-30`), số có dấu phẩy | Đọc ngày theo định dạng riêng từng nguồn, `errors="coerce"`; bỏ dấu phẩy trước khi đổi số | Đọc chung một định dạng thì nửa cột thành `NaT` và bị bỏ nhầm |
| Danh mục chưa chuẩn: nhãn sàn `HSX`/`HOSE`, nhãn ngành tiếng Anh | Ánh xạ trong `cau_hinh.yaml`; giá trị lạ thì báo `DanhMucLaError` | Không chuẩn hoá thì `groupby("san")` tách một sàn thành hai; nhãn lạ bị bỏ im lặng |
| Bản ghi trùng giữa hai nguồn | Giữ dòng có giá, rồi nguồn đứng trước trong `uu_tien`, rồi lần tải mới nhất; ghi log số cặp lệch > 1% | Giữ cả hai thì một phiên đếm hai lần và sinh lợi suất 0% giả |
| Phiên CafeF thiếu | Lấp từ VNDirect nếu phiên trùng gần nhất hai nguồn lệch ≤ 1%; không thì từ chối, ghi log | `ffill` tạo lợi suất 0% không có thật; lấp không kiểm thì trộn hai cơ sở điều chỉnh |
| Thiếu `dong_dc` hoặc ngày hỏng | Ưu tiên dòng có giá của nguồn kia khi bỏ trùng; còn thiếu thì bỏ dòng | Điền giá hôm trước tạo lợi suất giả |
| Thiếu `nganh` (mã không khớp HOSE) | Gán "Chua phan loai", loại khỏi xếp hạng, liệt kê mã trong log | Bỏ im lặng thì không biết mất bao nhiêu mã |
| Đơn vị giá khác giữa hai nguồn | Nhân `he_so_don_vi`; trung vị tỷ số ngoài [0,5; 2] thì dừng với `DonViGiaError` | Không kiểm thì mọi cặp trùng lệch nghìn lần |
| Thiếu `khoi_luong` | Giữ dòng, để `NaN` | Câu hỏi không dùng khối lượng; bỏ dòng làm mất giá hợp lệ |
| Mã `0`, mã rỗng trong CafeF | Loại ở bước nạp (không khớp mẫu mã), ghi số dòng vào log | Lọt vào bảng thì thành "mã" không có ngành |
| Phiên mất còn lại sau khi lấp | Không thêm dòng; lợi suất tính so phiên có giá trước đó; ghi log | Thêm dòng `NaN` rồi bỏ thì mất luôn lợi suất phiên sau |

Thứ tự bước: đổi kiểu → chuẩn hoá danh mục → bỏ trùng và lấp phiên → xử lý thiếu. Bỏ trùng trước khi đổi kiểu thì hai dạng ngày không được nhận là cùng một ngày.

### Số liệu đã xử lý

| Khoá trong `tom_tat.json` | Số ô/dòng đã xử lý | Số loại |
|---|---|---|
| `kieu_sai` | [ĐIỀN] | [ĐIỀN: ví dụ 2 dạng ngày, 1 cột số có dấu phẩy] |
| `danh_muc_chuan_hoa` | [ĐIỀN] | [ĐIỀN: ví dụ 2 nhãn sàn, 11 nhãn ngành] |
| `ban_ghi_trung` | [ĐIỀN] | [ĐIỀN] |
| `gia_tri_thieu` | [ĐIỀN] | [ĐIỀN] |

## Ket qua chinh

<!-- Gợi ý: TV3. CHỈ chép số từ ket_qua/tom_tat.json của lần chạy cuối, không gõ tay. Số ở đây phải trùng báo cáo và slide. -->

Lần chạy: [ĐIỀN: ngày], `so_dong_tho` = [ĐIỀN], `so_dong_sach` = [ĐIỀN].

### Vế (1): độ biến động theo ngành, từng giai đoạn

| Giai đoạn | Ngành cao nhất (%/năm) | Ngành thấp nhất (%/năm) | Cao gấp (lần) |
|---|---|---|---|
| hau_khung_hoang_trai_phieu | [ĐIỀN] | [ĐIỀN] | [ĐIỀN] |
| cho_nang_hang | [ĐIỀN] | [ĐIỀN] | [ĐIỀN] |
| sau_xac_nhan_nang_hang | [ĐIỀN] | [ĐIỀN] | [ĐIỀN] |

Thứ hạng ngành có giữ nguyên qua các giai đoạn không: [ĐIỀN: một câu].

### Vế (2): mức giảm khi sốc thuế 3–9/4/2025

Ngành giảm sâu nhất: [ĐIỀN] (lợi suất tích luỹ [ĐIỀN]%).

### Vế (3): quá mua sau khi nâng hạng được xác nhận

Ngành có tỷ lệ phiên RSI(14) > 70 cao nhất: [ĐIỀN] ([ĐIỀN]% số phiên).

### Hình và bảng

- `ket_qua/hinh/h1_bien_dong_theo_giai_doan.png`, `h2_giam_khi_soc_thue.png`, `h3_qua_mua_sau_nang_hang.png`, `h4_bien_dong_truot_su_kien.png`
- `ket_qua/bang/b1_tong_hop_theo_nganh.csv`, `b2_tong_hop_theo_giai_doan_nganh.csv`

### Giới hạn

Thống kê mô tả, không nhân quả. Giai đoạn sốc chỉ [ĐIỀN] phiên. Số mã đủ thanh khoản mỗi ngành: [ĐIỀN]. Ngành lấy theo phân loại HOSE hiện tại. Kết quả khi loại mã nhảy giá (SIP) và khi đổi ngưỡng: [ĐIỀN, nếu đã chạy độ nhạy].

## Moi truong

<!-- Gợi ý: TV1 điền số thật bằng `python --version`; ghi hệ điều hành thật đã chạy thử, không chép mẫu. -->

| Mục | Giá trị |
|---|---|
| Python | [ĐIỀN: kết quả `python --version`] |
| Hệ điều hành đã chạy thử | [ĐIỀN: ví dụ Windows 11] |
| Thư viện | Ghim phiên bản trong `requirements.txt` (pandas, numpy, requests, pyyaml, pyarrow, matplotlib, pytest) |
| Thời gian `--giai-doan tat-ca` | [ĐIỀN: giây] |
| Mạng | Không cần khi bộ đệm API và tệp CafeF đã có trong `data/raw/` |