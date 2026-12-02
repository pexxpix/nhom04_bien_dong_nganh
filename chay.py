"""Điểm vào dòng lệnh (CLI) điều phối quy trình phân tích biến động cổ phiếu theo ngành.

Hỗ trợ chạy từng giai đoạn độc lập hoặc chạy toàn bộ quy trình 4 giai đoạn:
    1. nap       : Nạp dữ liệu thô (CafeF, VNDirect, HOSE) và ghép bảng tạm.
    2. lam-sach  : Chuẩn hóa kiểu, danh mục, khử trùng, lấp phiên và lọc thiếu.
    3. phan-tich : Tính chỉ báo lợi suất, RSI, biến động theo ngành/giai đoạn.
    4. bieu-do   : Xuất bộ biểu đồ trực quan H1–H4 vào thư mục kết quả.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

THU_TU_GIAI_DOAN: tuple[str, ...] = ("nap", "lam-sach", "phan-tich", "bieu-do")
LUA_CHON_GIAI_DOAN: tuple[str, ...] = (*THU_TU_GIAI_DOAN, "tat-ca")
MUC_LOG_HOP_LE: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR")

DINH_DANG_LOG = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DINH_DANG_THOI_GIAN = "%Y-%m-%d %H:%M:%S"


def doc_cau_hinh_so_bo(duong_dan_cau_hinh: Path) -> dict[str, Any]:
    """Đọc tệp cấu hình YAML nếu đã có; trả về từ điển rỗng ở giai đoạn khung."""
    if not duong_dan_cau_hinh.is_file():
        return {}
    try:
        import yaml
    except ImportError:
        return {}

    with duong_dan_cau_hinh.open("r", encoding="utf-8") as tep:
        noi_dung = yaml.safe_load(tep)
    return noi_dung if isinstance(noi_dung, dict) else {}


def xac_dinh_thu_muc_ket_qua(cau_hinh: dict[str, Any]) -> Path:
    """Lấy đường dẫn thư mục kết quả từ cấu hình (mặc định là ``ket_qua``)."""
    duong_dan = cau_hinh.get("duong_dan", {})
    if isinstance(duong_dan, dict) and duong_dan.get("ket_qua"):
        return Path(str(duong_dan["ket_qua"]))
    if isinstance(cau_hinh.get("thu_muc_ket_qua"), str):
        return Path(cau_hinh["thu_muc_ket_qua"])
    return THU_MUC_GOC / "ket_qua"


def thiet_lap_nhat_ky(
    duong_dan_log: Path,
    muc_log: str = "INFO",
) -> logging.Logger:
    """Thiết lập ghi nhật ký đồng thời ra màn hình và tệp ``ket_qua/nhat_ky.log``."""
    duong_dan_log.parent.mkdir(parents=True, exist_ok=True)
    cap_do = getattr(logging, muc_log.upper(), logging.INFO)

    logger_goc = logging.getLogger("bien_dong_nganh")
    logger_goc.setLevel(cap_do)
    logger_goc.propagate = False

    for handler_cu in list(logger_goc.handlers):
        handler_cu.close()
        logger_goc.removeHandler(handler_cu)

    bo_dinh_dang = logging.Formatter(fmt=DINH_DANG_LOG, datefmt=DINH_DANG_THOI_GIAN)

    handler_man_hinh = logging.StreamHandler(sys.stdout)
    handler_man_hinh.setLevel(cap_do)
    handler_man_hinh.setFormatter(bo_dinh_dang)

    handler_tep = logging.FileHandler(duong_dan_log, mode="a", encoding="utf-8")
    handler_tep.setLevel(cap_do)
    handler_tep.setFormatter(bo_dinh_dang)

    logger_goc.addHandler(handler_man_hinh)
    logger_goc.addHandler(handler_tep)
    return logger_goc


def chay_nap(cau_hinh: dict[str, Any], logger: logging.Logger) -> None:
    """Giai đoạn 1: Nạp dữ liệu thô từ bộ đệm và ghép bảng sơ bộ."""
    _ = cau_hinh
    logger.info(
        "[nap] Khung giai đoạn nạp dữ liệu sẵn sàng (sẽ nối BoNapDuLieu ở Giai đoạn 2)."
    )


def chay_lam_sach(cau_hinh: dict[str, Any], logger: logging.Logger) -> None:
    """Giai đoạn 2: Làm sạch, đối chiếu nguồn, lấp phiên và lọc thiếu."""
    _ = cau_hinh
    logger.info(
        "[lam-sach] Khung giai đoạn làm sạch sẵn sàng (sẽ nối mô-đun lam_sach ở Giai đoạn 3)."
    )


def chay_phan_tich(cau_hinh: dict[str, Any], logger: logging.Logger) -> None:
    """Giai đoạn 3: Tính chỉ báo lợi suất, RSI và tổng hợp biến động theo ngành."""
    _ = cau_hinh
    logger.info(
        "[phan-tich] Khung giai đoạn phân tích sẵn sàng (sẽ nối PhanTichNganh ở Giai đoạn 3)."
    )


def chay_bieu_do(cau_hinh: dict[str, Any], logger: logging.Logger) -> None:
    """Giai đoạn 4: Vẽ và xuất bộ biểu đồ H1–H4 ra thư mục kết quả."""
    _ = cau_hinh
    logger.info(
        "[bieu-do] Khung giai đoạn vẽ biểu đồ sẵn sàng (sẽ nối VeBieuDo ở Giai đoạn 3)."
    )


BANG_DIEU_PHOI: dict[str, Callable[[dict[str, Any], logging.Logger], None]] = {
    "nap": chay_nap,
    "lam-sach": chay_lam_sach,
    "phan-tich": chay_phan_tich,
    "bieu-do": chay_bieu_do,
}


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Khởi tạo bộ phân tích tham số dòng lệnh cho ``chay.py``."""
    parser = argparse.ArgumentParser(
        prog="chay.py",
        description=(
            "Chương trình điều phối quy trình phân tích biến động cổ phiếu theo ngành "
            "trên sàn HSX (Đồ án MTH10605 - Nhóm 04)."
        ),
    )
    parser.add_argument(
        "--giai-doan",
        choices=LUA_CHON_GIAI_DOAN,
        default="tat-ca",
        help=(
            "Giai đoạn cần thực thi: nap, lam-sach, phan-tich, bieu-do, "
            "hoặc tat-ca (mặc định: tat-ca)."
        ),
    )
    parser.add_argument(
        "--cau-hinh",
        type=Path,
        default=Path("cau_hinh.yaml"),
        help="Đường dẫn tới tệp cấu hình YAML (mặc định: cau_hinh.yaml).",
    )
    parser.add_argument(
        "--muc-log",
        choices=MUC_LOG_HOP_LE,
        default="INFO",
        help="Mức độ chi tiết của nhật ký chạy (mặc định: INFO).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Hàm chính điều phối thực thi từ dòng lệnh."""
    parser = tao_bo_phan_tich_tham_so()
    tham_so = parser.parse_args(argv)

    cau_hinh = doc_cau_hinh_so_bo(tham_so.cau_hinh)
    thu_muc_ket_qua = xac_dinh_thu_muc_ket_qua(cau_hinh)
    duong_dan_log = thu_muc_ket_qua / "nhat_ky.log"

    logger = thiet_lap_nhat_ky(duong_dan_log=duong_dan_log, muc_log=tham_so.muc_log)
    thoi_diem_bat_dau = time.perf_counter()

    logger.info(
        "Bắt đầu chạy chương trình | giai_doan=%s | cau_hinh=%s",
        tham_so.giai_doan,
        tham_so.cau_hinh,
    )
    if not tham_so.cau_hinh.is_file():
        logger.info(
            "Chưa có tệp cấu hình '%s'; sử dụng thiết lập mặc định của khung khởi động.",
            tham_so.cau_hinh,
        )

    cac_buoc = (
        THU_TU_GIAI_DOAN if tham_so.giai_doan == "tat-ca" else (tham_so.giai_doan,)
    )

    try:
        for ten_buoc in cac_buoc:
            bat_dau_buoc = time.perf_counter()
            logger.info("--- Bắt đầu giai đoạn: %s ---", ten_buoc)
            BANG_DIEU_PHOI[ten_buoc](cau_hinh, logger)
            thoi_gian_buoc = time.perf_counter() - bat_dau_buoc
            logger.info(
                "--- Hoàn tất giai đoạn: %s (%.3f giây) ---",
                ten_buoc,
                thoi_gian_buoc,
            )
    except Exception:
        logger.exception("Lỗi trong quá trình thực thi giai đoạn '%s'.", tham_so.giai_doan)
        return 1

    tong_thoi_gian = time.perf_counter() - thoi_diem_bat_dau
    logger.info(
        "Hoàn tất toàn bộ yêu cầu '%s' trong %.3f giây. Nhật ký lưu tại: %s",
        tham_so.giai_doan,
        tong_thoi_gian,
        duong_dan_log,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
