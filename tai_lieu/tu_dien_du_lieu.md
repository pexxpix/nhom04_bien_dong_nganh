# Từ điển dữ liệu

Số liệu theo lần chạy cuối 19/12/2026 (`ket_qua/tom_tat.json`, `ket_qua/bang/`).

## 1. Bảng sạch `data/processed/bang_sach.parquet`

360.196 dòng, 17 cột, mỗi (`ma_ck`, `ngay`) đúng một dòng; 434 mã, 952 phiên từ 03/01/2023 đến 30/10/2026. Bảng ghép `data/interim/bang_ghep.parquet` có 16 cột đầu của bảng này, tức mọi cột trừ `lap_tu_nguon_phu` (757.789 dòng), mọi cột ở dạng chuỗi như trong tệp gốc.

| Cột | Kiểu | Đơn vị / miền giá trị | Ý nghĩa | Lấy từ |
|---|---|---|---|---|
| `ma_ck` | string | 3 ký tự chữ hoặc số, vd `FPT` | Mã chứng khoán | CafeF `<Ticker>`, VNDirect `code` |
| `ngay` | datetime64 | 2023-01-03 … 2026-10-30 | Ngày phiên giao dịch | CafeF `<DTYYYYMMDD>` (`%Y%m%d`), VNDirect `date` (`%Y-%m-%d`) |
| `san` | string | `HOSE` (347.954 dòng), `UPCOM` (12.242 dòng) | Sàn của phiên, đã chuẩn hoá (`HSX` → `HOSE`); `UPCOM` là phiên trên UPCoM của các mã từng chuyển sàn: 6.772 dòng của 17 mã trước khi lên HOSE, 5.470 dòng của 14 mã sau khi rời HOSE | tên tệp CafeF, VNDirect `floor` |
| `mo` | float64 | nghìn đồng | Giá mở cửa đã điều chỉnh | CafeF `<Open>`, VNDirect `adOpen` |
| `cao` | float64 | nghìn đồng | Giá cao nhất đã điều chỉnh | CafeF `<High>`, VNDirect `adHigh` |
| `thap` | float64 | nghìn đồng | Giá thấp nhất đã điều chỉnh | CafeF `<Low>`, VNDirect `adLow` |
| `dong_dc` | float64 | nghìn đồng, > 0 | Giá đóng cửa đã điều chỉnh; dùng để tính mọi chỉ báo | CafeF `<Close>`, VNDirect `adClose` |
| `khoi_luong` | float64 | cổ phiếu, ≥ 0 | Khối lượng khớp lệnh; dùng để lọc thanh khoản | CafeF `<Volume>`, VNDirect `nmVolume` |
| `dong` | float64 | nghìn đồng; rỗng ở dòng CafeF | Giá đóng cửa chưa điều chỉnh, để kiểm biên độ | VNDirect `close` |
| `gia_tran` | float64 | nghìn đồng; rỗng ở dòng CafeF | Giá trần của phiên | VNDirect `ceilingPrice` |
| `gia_san` | float64 | nghìn đồng; rỗng ở dòng CafeF | Giá sàn của phiên | VNDirect `floorPrice` |
| `nguon` | string | `cafef`, `vndirect` | Nguồn của dòng được giữ sau bỏ trùng | gán khi nạp |
| `tep_nguon` | string | tên tệp | Tệp thô chứa dòng này, để truy ngược | gán khi nạp |
| `ten_cty` | string | rỗng ở 13.506 dòng của 28 mã không có trong danh sách HOSE | Tên doanh nghiệp | HOSE `name` |
| `nganh` | string | 11 ngành GICS tiếng Việt hoặc `Chua phan loai` | Nhóm ngành theo phân loại HOSE hiện tại | HOSE, tên nhóm ngành |
| `kl_luu_hanh` | float64 | cổ phiếu; rỗng ở 13.506 dòng như `ten_cty` | Số cổ phiếu đang lưu hành ngày tải 27/11/2026, giống nhau ở mọi phiên của một mã; dùng làm trọng số vốn hoá khi tính mức giảm khi sốc theo vốn hoá (bảng b4) | HOSE `outStanding` (bỏ dấu phẩy) |
| `lap_tu_nguon_phu` | bool | | `True` nếu phiên CafeF thiếu, được lấp bằng dòng VNDirect (856 dòng) | sinh khi làm sạch |

## 2. Cột thêm khi phân tích (trong bộ nhớ, không ghi tệp)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `loi_suat` | float64 | `dong_dc / dong_dc phiên trước − 1`, tính riêng từng mã (`LoiSuatNgay`) |
| `rsi_14` | float64 | RSI 14 phiên theo trung bình Wilder, từ 0 đến 100; 14 phiên đầu mỗi mã rỗng (`Rsi`) |
| `bien_dong_60` | float64 | Độ biến động trượt, %/năm: độ lệch chuẩn của 60 lợi suất ngày gần nhất × √250 × 100; 60 phiên đầu mỗi mã rỗng (`BienDongTruot`, dùng cho hình H4) |
| `giai_doan` | string | Tên giai đoạn trong `cau_hinh.yaml` theo `ngay`; ngày ngoài mọi giai đoạn để rỗng |

Số trong tên `rsi_14` và `bien_dong_60` lấy từ `chu_ky_rsi` và `cua_so_truot` trong `cau_hinh.yaml`, đổi cấu hình thì tên cột đổi theo.

## 3. Bảng kết quả `ket_qua/bang/`

Sáu tệp CSV mã hoá UTF-8 có BOM để Excel đọc đúng dấu. Cột `nganh` và `giai_doan` ghi tên có dấu theo mục `nhan_hien_thi` của `cau_hinh.yaml`.

### b1 và b2: thống kê lợi suất ngày

`b1_tong_hop_theo_nganh.csv` (12 dòng, mỗi ngành một dòng, kể cả `Chưa phân loại`) và `b2_tong_hop_theo_giai_doan_nganh.csv` (48 dòng, mỗi cặp giai đoạn và ngành một dòng), cùng do hàm `tong_hop` sinh:

| Cột | Ý nghĩa |
|---|---|
| `nganh` (và `giai_doan` ở b2) | Khoá nhóm |
| `so_phien` | Số lợi suất ngày không rỗng trong nhóm |
| `trung_binh`, `trung_vi` | Trung bình và trung vị lợi suất ngày (số thập phân, 0,01 = 1%) |
| `do_lech_chuan` | Độ lệch chuẩn lợi suất ngày (chưa năm hoá) |
| `phan_vi_25`, `phan_vi_75` | Phân vị 25% và 75% của lợi suất ngày |

### b3: xếp hạng ngành

`b3_xep_hang_nganh.csv` (39 dòng), do `PhanTichNganh.bang_xep_hang` sinh: mỗi dòng một ngành đủ 5 mã trong một giai đoạn, xếp giảm dần theo độ biến động trong từng giai đoạn. Không có giai đoạn sốc vì chỉ có 4 phiên.

| Cột | Đơn vị | Ý nghĩa |
|---|---|---|
| `giai_doan` | | Ba giai đoạn của vế (1), thêm `Cả kỳ` cho toàn bộ dữ liệu |
| `nganh` | | Ngành được xếp hạng |
| `so_ma` | mã | Số mã đủ thanh khoản và đủ 100 lợi suất của ngành trong giai đoạn |
| `bien_dong_pct_nam` | %/năm | Trung vị độ biến động các mã trong ngành; trả lời vế (1) |
| `ty_le_qua_mua_pct` | % | Số phiên RSI(14) > 70 trên số phiên có RSI, gộp các mã của ngành; dòng `Sau xác nhận nâng hạng` trả lời vế (3) |

### b4: mức giảm khi sốc, tính hai cách

`b4_giam_khi_soc_hai_cach.csv` (10 dòng), do `PhanTichNganh.giam_khi_soc_hai_cach` sinh: mỗi ngành đủ 5 mã một dòng, xếp từ giảm sâu nhất theo trung vị.

| Cột | Đơn vị | Ý nghĩa |
|---|---|---|
| `nganh` | | Ngành |
| `so_ma` | mã | Số mã đủ thanh khoản trong giai đoạn sốc |
| `trung_vi_pct` | % | Trung vị lợi suất tích luỹ 3–9/4/2025 của các mã; trả lời vế (2) |
| `theo_von_hoa_pct` | % | Trung bình lợi suất tích luỹ theo trọng số vốn hoá |
| `ma_lon_nhat` | | Mã có vốn hoá lớn nhất trong các mã được tính của ngành |
| `ty_trong_ma_lon_nhat_pct` | % | Phần vốn hoá của mã đó trong ngành |
| `tich_luy_ma_lon_nhat_pct` | % | Lợi suất tích luỹ của riêng mã đó |

Vốn hoá = `dong_dc` của phiên cuối trước cú sốc × `kl_luu_hanh`. Số cổ phiếu lấy theo ngày tải 27/11/2026, không phải tháng 4/2025, nên trọng số chỉ là ước tính.

### b5: độ nhạy

`b5_do_nhay.csv` (6 dòng), do `PhanTichDoNhay.chay` sinh: mỗi dòng trả lời lại câu hỏi với một phương án.

| Cột | Ý nghĩa |
|---|---|
| `phuong_an` | `goc` (cấu hình gốc), `loai_tru_SIP` (bỏ mã SIP), `nguong_rsi_80` (ngưỡng RSI 80), `chu_ky_rsi_21` (chu kỳ RSI 21), `rsi_21_nguong_80` (chu kỳ 21 và ngưỡng 80), `thanh_khoan_80pct` (ngưỡng thanh khoản 80%); khai ở mục `do_nhay` của `cau_hinh.yaml` |
| `<giai đoạn>_nganh_bien_dong_cao_nhat`, `<giai đoạn>_nganh_bien_dong_thap_nhat` | Ngành biến động cao nhất và thấp nhất của giai đoạn |
| `<giai đoạn>_bien_dong_cao_nhat_phan_tram_nam`, `<giai đoạn>_bien_dong_thap_nhat_phan_tram_nam` | Độ biến động của hai ngành đó (%/năm) |
| `<giai đoạn>_ty_so_cao_tren_thap` | Ngành cao nhất gấp bao nhiêu lần ngành thấp nhất |
| `soc_thue_nganh_giam_sau_nhat`, `soc_thue_muc_giam_tich_luy_phan_tram` | Vế (2): ngành giảm sâu nhất theo trung vị và mức giảm (%) |
| `nang_hang_nganh_qua_mua_nhieu_nhat`, `nang_hang_ty_le_phien_qua_mua_phan_tram` | Vế (3): ngành có tỷ lệ phiên quá mua cao nhất và tỷ lệ đó (%) |

`<giai đoạn>` là `hau_khung_hoang_trai_phieu`, `cho_nang_hang` hoặc `sau_xac_nhan_nang_hang`. Mười chín cột sau `phuong_an` trùng tên với các khoá của `ket_qua` trong `tom_tat.json`; tên ngành trong các cột này ghi không dấu như trong tệp đó.

### b6: bước nhảy giá cần soát tay

`b6_buoc_nhay_gia.csv` (954 dòng, 55 mã, phiên từ 06/01/2023 đến 30/10/2026), do `BoLamSach.buoc_nhay` sinh ở bước `lam-sach`: mỗi dòng một phiên có |lợi suất `dong_dc`| so với phiên có giá liền trước của cùng mã vượt `kiem_tra.nguong_nhay_gia` (7,5%). Chỉ gắn cờ để soát tay, giá trong bảng sạch không bị sửa. Xếp theo `ma_ck`, `ngay`.

| Cột | Kiểu | Đơn vị / miền giá trị | Ý nghĩa |
|---|---|---|---|
| `ma_ck` | chuỗi | 3 ký tự | Mã chứng khoán |
| `ngay` | ngày `YYYY-MM-DD` | 2023-01-06 … 2026-10-30 | Phiên có bước nhảy |
| `ngay_truoc` | ngày `YYYY-MM-DD` | | Phiên có giá liền trước của cùng mã |
| `dong_dc_truoc` | số thực | nghìn đồng, > 0 | Giá đóng cửa điều chỉnh ở `ngay_truoc` |
| `dong_dc` | số thực | nghìn đồng, > 0 | Giá đóng cửa điều chỉnh ở `ngay` |
| `loi_suat` | số thực | số thập phân (0,01 = 1%); \|giá trị\| > 0,075, hiện từ −0,702 đến 2,199 | `dong_dc / dong_dc_truoc − 1` |
| `so_phien_cach` | số nguyên | số phiên, ≥ 1, hiện từ 1 đến 162 | Số phiên của lịch chung giữa hai ngày; 1 là hai phiên liền kề, lớn hơn 1 là lợi suất nối qua phiên mất (589 dòng bằng 1, 365 dòng lớn hơn 1) |
| `nguon` | chuỗi | `cafef` (941 dòng), `vndirect` (13 dòng) | Nguồn của dòng ở `ngay` |
| `lap_tu_nguon_phu` | logic | `True` (13 dòng), `False` | Phiên ở `ngay` có phải phiên CafeF thiếu được lấp từ VNDirect |

## 4. `ket_qua/tom_tat.json`

| Khoá | Ý nghĩa |
|---|---|
| `nhom`, `thanh_vien`, `cau_hoi`, `nguon_du_lieu` | Chép từ `cau_hinh.yaml` |
| `so_dong_tho`, `so_dong_sach` | Số dòng bảng ghép và bảng sạch |
| `thong_ke_lam_sach` | Bốn bộ đếm `gia_tri_thieu`, `ban_ghi_trung`, `kieu_sai`, `danh_muc_chuan_hoa` |
| `ket_qua` | 19 con số trả lời ba vế: với mỗi giai đoạn của vế (1), ngành cao nhất, thấp nhất, độ biến động (%/năm) và tỷ số; vế (2) ngành giảm sâu nhất và mức giảm (%); vế (3) ngành có tỷ lệ phiên quá mua cao nhất và tỷ lệ (%) |
| `hinh`, `bang` | Đường dẫn các tệp PNG và CSV |
| `seed`, `phien_ban_python`, `thoi_gian_chay_giay` | Thông tin tái lập |

## 5. `data/processed/thong_ke_lam_sach.json`

Bộ đếm của lần chạy `lam-sach` cuối, ghi cạnh bảng sạch để xem lại mà không phải chạy lại. Khi chạy `tat-ca`, `tom_tat.json` lấy cùng các số này từ bộ nhớ, không đọc tệp này.

| Khoá | Đơn vị | Ý nghĩa |
|---|---|---|
| `so_dong_tho` | dòng | Số dòng bảng ghép trước làm sạch (757.789) |
| `so_dong_sach` | dòng | Số dòng bảng sạch (360.196) |
| `thong_ke_lam_sach` | ô hoặc dòng | Bốn bộ đếm giống khoá cùng tên trong `tom_tat.json`: kiểu sai và danh mục đếm theo ô, trùng và thiếu đếm theo dòng |
| `chi_tiet` | ô hoặc dòng | Bốn bộ đếm tách theo loại con, khoá dạng `nhom/loai` (vd `kieu_sai/ngay`, `ban_ghi_trung/hai_nguon`), cùng đơn vị với nhóm của nó; nhóm `bo_dong` là số dòng bị loại ngoài bốn bộ đếm (vd `bo_dong/khong_khop_lenh`). Loại bằng 0 không ghi. Hình H0 vẽ từ chính bộ đếm này (`BoLamSach.chi_tiet`), nhãn từng loại lấy ở `nhan_hien_thi.khuyet_tat.loai` |
