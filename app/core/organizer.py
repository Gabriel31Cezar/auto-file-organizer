import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config_manager import ConfigManager
from app.core.exif_reader import MESES_PT, get_file_datetime
from app.core.history_logger import HistoryLogger


def get_unique_path(destination_dir: Path, filename: str) -> Path:
    destination = destination_dir / filename
    if not destination.exists():
        return destination

    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1

    while destination.exists():
        new_name = f"{stem}_{counter}{suffix}"
        destination = destination_dir / new_name
        counter += 1

    return destination


def fast_move_file(source: Path, destination: Path) -> None:
    """Move arquivos instantaneamente via os.replace no mesmo disco, com fallback entre discos."""
    try:
        os.replace(source, destination)
    except OSError:
        shutil.move(str(source), str(destination))


def build_layered_directory(
    base_folder: Path,
    file_path: Path,
    file_dt: datetime,
    layers: List[str],
    category_name: str,
) -> Path:
    """Monta a arvore de subpastas dinamicamente com base nas camadas ativas."""
    semestre = f"{file_dt.year}-{'1' if file_dt.month <= 6 else '2'}"
    ext_clean = file_path.suffix.lstrip(".").upper() if file_path.suffix else "SEM_EXTENSAO"

    tokens: Dict[str, str] = {
        "categoria": category_name,
        "extensao": ext_clean,
        "ano": str(file_dt.year),
        "mes": MESES_PT[file_dt.month],
        "data": file_dt.strftime("%Y-%m-%d"),
        "semestre": semestre,
    }

    target_dir = base_folder
    for layer in layers:
        folder_part = tokens.get(layer.lower())
        if folder_part:
            target_dir = target_dir / folder_part

    return target_dir


def _remove_empty_folders(root_folder: Path, reserved_top_folders: set) -> None:
    for path in sorted(root_folder.rglob("*"), reverse=True):
        if path.is_dir():
            try:
                relative_path = path.relative_to(root_folder)
                if relative_path.parts[0] in reserved_top_folders:
                    continue
                path.rmdir()
            except (OSError, ValueError, IndexError):
                pass


def organize_selected_files(
    target_path: str,
    selected_files: List[Dict[str, Any]],
    custom_folder_names: Optional[Dict[str, str]] = None,
    custom_layers: Optional[List[str]] = None,
    progress_callback=None,
) -> Dict[str, int]:
    """Organiza os arquivos selecionados aplicando camadas dinamicas e leitura EXIF paralela."""
    root_folder = Path(target_path).resolve()
    if not root_folder.exists() or not root_folder.is_dir():
        raise ValueError("O caminho especificado nao e uma pasta valida.")

    config = ConfigManager()
    category_map = config.get_category_map()
    active_layers = custom_layers if custom_layers else config.get_active_layers()

    if custom_folder_names is None:
        custom_folder_names = {cat: cat for cat in category_map.keys()}
        custom_folder_names["Outros"] = "Outros"

    logger = HistoryLogger()
    logger.start_session(str(root_folder))

    summary = {custom_folder_names.get(cat, cat): 0 for cat in category_map.keys()}
    summary["Outros"] = 0

    existing_items = [info for info in selected_files if Path(info["path"]).exists()]
    total_files = len(existing_items)

    if total_files == 0:
        return summary

    # Leitura paralela das datas/EXIF para acelerar lotes grandes (3.000+ fotos RAW/JPEG)
    paths_to_read = [Path(info["path"]) for info in existing_items]
    with ThreadPoolExecutor(max_workers=8) as executor:
        extracted_dates = list(executor.map(get_file_datetime, paths_to_read))

    reserved_top_folders: set = set()

    for index, (file_info, file_dt) in enumerate(zip(existing_items, extracted_dates), start=1):
        item = Path(file_info["path"])
        if not item.exists():
            continue

        suggested_category = file_info["suggested_category"]
        custom_category_name = custom_folder_names.get(suggested_category, suggested_category)

        # Define a pasta base (raiz ou propria subpasta caso seja modo In-Place)
        base_dest = Path(file_info.get("in_place_root", root_folder))

        category_dir = build_layered_directory(
            base_folder=base_dest,
            file_path=item,
            file_dt=file_dt,
            layers=active_layers,
            category_name=custom_category_name,
        )
        category_dir.mkdir(parents=True, exist_ok=True)

        if base_dest == root_folder:
            rel_top = category_dir.relative_to(root_folder).parts[0]
            reserved_top_folders.add(rel_top)

        destination = get_unique_path(category_dir, item.name)

        try:
            logger.log_move(item, destination)
            fast_move_file(item, destination)
            summary[custom_category_name] = summary.get(custom_category_name, 0) + 1
        except OSError as e:
            print(f"Aviso: Nao foi possivel mover {item.name}. Motivo: {e}")

        if progress_callback:
            progress_callback(index, total_files)

    _remove_empty_folders(root_folder, reserved_top_folders)
    logger.save_session()

    return summary