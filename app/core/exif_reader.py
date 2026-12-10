from datetime import datetime
from pathlib import Path
from typing import Tuple
from PIL import Image, UnidentifiedImageError

try:
    import exifread
    HAS_EXIFREAD = True
except ImportError:
    exifread = None
    HAS_EXIFREAD = False

MESES_PT = {
    1: "01-Janeiro",
    2: "02-Fevereiro",
    3: "03-Março",
    4: "04-Abril",
    5: "05-Maio",
    6: "06-Junho",
    7: "07-Julho",
    8: "08-Agosto",
    9: "09-Setembro",
    10: "10-Outubro",
    11: "11-Novembro",
    12: "12-Dezembro",
}

RAW_EXTENSIONS = {
    ".raw", ".cr2", ".cr3", ".nef", ".nrw",
    ".arw", ".srf", ".sr2", ".dng", ".raf",
    ".orf", ".rw2", ".pef", ".srw",
}

STANDARD_IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".tiff", ".tif", ".webp", ".heic"
}


def _parse_exif_date(date_str: str) -> datetime | None:
    """Converte string de data EXIF (YYYY:MM:DD HH:MM:SS) para datetime."""
    cleaned = str(date_str).strip()
    if not cleaned:
        return None
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y:%m:%d"):
        try:
            return datetime.strptime(cleaned[:19], fmt)
        except ValueError:
            continue
    return None


def _extract_fast_header_date(file_path: Path) -> datetime | None:
    """Le apenas o cabecalho EXIF sem carregar os pixels da imagem na memória."""
    if not HAS_EXIFREAD or exifread is None:
        return None

    try:
        with open(file_path, "rb") as f:
            tags = exifread.process_file(f, stop_tag="DateTimeOriginal", details=False)
            for tag_name in ("EXIF DateTimeOriginal", "EXIF DateTimeDigitized", "Image DateTime"):
                if tag_name in tags:
                    parsed = _parse_exif_date(str(tags[tag_name]))
                    if parsed:
                        return parsed
    except (OSError, ValueError, TypeError):
        return None
    return None


def _extract_pillow_date(file_path: Path) -> datetime | None:
    """Fallback via Pillow para imagens padrao caso exifread não encontre."""
    try:
        with Image.open(file_path) as img:
            exif_data = img.getexif()
            if exif_data:
                # 36867 = DateTimeOriginal, 36868 = DateTimeDigitized, 306 = DateTime
                for tag_id in (36867, 36868, 306):
                    raw_val = exif_data.get(tag_id)
                    if raw_val:
                        parsed = _parse_exif_date(str(raw_val))
                        if parsed:
                            return parsed
    except (OSError, UnidentifiedImageError, ValueError, TypeError, AttributeError):
        return None
    return None


def get_file_datetime(file_path: Path) -> datetime:
    """Retorna o objeto datetime completo do arquivo (EXIF rapido -> Pillow -> st_mtime)."""
    ext = file_path.suffix.lower()

    if ext in RAW_EXTENSIONS or ext in STANDARD_IMAGE_EXTENSIONS:
        dt = _extract_fast_header_date(file_path)
        if dt:
            return dt

        if ext in STANDARD_IMAGE_EXTENSIONS:
            dt = _extract_pillow_date(file_path)
            if dt:
                return dt

    timestamp = file_path.stat().st_mtime
    return datetime.fromtimestamp(timestamp)


def get_file_date(file_path: Path) -> Tuple[str, str]:
    """Mantem compatibilidade retornando (Ano, 'MM-NomeMes')."""
    dt = get_file_datetime(file_path)
    return str(dt.year), MESES_PT[dt.month]