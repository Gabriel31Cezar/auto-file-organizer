from pathlib import Path
from typing import Any, Dict, List
from app.core.config_manager import ConfigManager


class DirectoryAnalyzer:
    """Realiza a analise previa de alta velocidade com contagem semantica, tamanhos e modo In-Place."""

    def __init__(self, config_manager: ConfigManager | None = None):
        self.config = config_manager if config_manager else ConfigManager()

    @staticmethod
    def format_size(size_bytes: int) -> str:
        """Converte bytes para leitura amigavel (KB, MB, GB)."""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        if size_bytes < 1024 ** 2:
            return f"{size_bytes / 1024:.1f} KB"
        if size_bytes < 1024 ** 3:
            return f"{size_bytes / (1024 ** 2):.1f} MB"
        return f"{size_bytes / (1024 ** 3):.2f} GB"

    def analyze_directory(self, target_path: str) -> Dict[str, Any]:
        """Varre o diretorio alvo recursivamente e mapeia arquivos, tamanhos e grupos."""
        root_folder = Path(target_path).resolve()
        if not root_folder.exists() or not root_folder.is_dir():
            raise ValueError("O caminho especificado nao e uma pasta valida.")

        category_map = self.config.get_category_map()
        semantic_groups = self.config.SEMANTIC_FILTER_GROUPS
        reserved_categories = set(category_map.keys()) | {"Outros"}
        project_mode = self.config.config_data.get("project_mode", "ignore")

        eligible_files_list: List[Dict[str, Any]] = []
        ignored_project_files_count = 0
        ignored_system_files_count = 0
        project_folders_detected: List[str] = []

        total_size_bytes = 0
        categories_breakdown: Dict[str, int] = {cat: 0 for cat in category_map.keys()}
        categories_breakdown["Outros"] = 0
        semantic_breakdown: Dict[str, int] = {grp: 0 for grp in semantic_groups.keys()}
        extensions_breakdown: Dict[str, int] = {}

        # Cache local para evitar verificar a mesma pasta pai repetidamente em 3.000+ arquivos
        project_dir_cache: Dict[Path, bool] = {}

        def check_is_project(folder: Path) -> bool:
            if folder not in project_dir_cache:
                project_dir_cache[folder] = self.config.is_project_directory(folder)
            return project_dir_cache[folder]

        for item in root_folder.rglob("*"):
            if item.is_dir():
                if check_is_project(item):
                    rel_path = str(item.relative_to(root_folder))
                    if rel_path not in project_folders_detected:
                        project_folders_detected.append(rel_path)
                continue

            relative_path = item.relative_to(root_folder)

            # Ignora pastas de categorias ja organizadas na raiz
            if relative_path.parts[0] in reserved_categories:
                continue

            # Verifica se pertence a alguma pasta de projeto
            detected_project_root: Path | None = None
            for parent in item.parents:
                if parent == root_folder:
                    break
                if check_is_project(parent):
                    detected_project_root = parent
                    break

            if detected_project_root is not None:
                if project_mode == "ignore":
                    ignored_project_files_count += 1
                    continue
                # Se project_mode == "in_place", organiza internamente dentro da pasta do projeto

            # Ignora arquivos ocultos ou temporarios de download
            if item.name.startswith(".") or item.suffix.lower() in {".tmp", ".crdownload", ".part"}:
                ignored_system_files_count += 1
                continue

            try:
                file_size = item.stat().st_size
            except OSError:
                file_size = 0

            total_size_bytes += file_size
            file_ext = item.suffix.lower() if item.suffix else ".sem_extensao"
            extensions_breakdown[file_ext] = extensions_breakdown.get(file_ext, 0) + 1

            # Mapeamento de Categoria Principal
            category_found = "Outros"
            for category, extensions in category_map.items():
                if file_ext in extensions:
                    category_found = category
                    break
            categories_breakdown[category_found] = categories_breakdown.get(category_found, 0) + 1

            # Mapeamento de Grupos Semanticos (para os filtros rapidos)
            matched_groups: List[str] = []
            for group_name, group_exts in semantic_groups.items():
                if file_ext in group_exts:
                    semantic_breakdown[group_name] += 1
                    matched_groups.append(group_name)

            file_entry: Dict[str, Any] = {
                "path": item,
                "name": item.name,
                "relative_path": str(relative_path),
                "extension": file_ext,
                "size_bytes": file_size,
                "size_formatted": self.format_size(file_size),
                "suggested_category": category_found,
                "semantic_groups": matched_groups,
            }

            if detected_project_root is not None and project_mode == "in_place":
                file_entry["in_place_root"] = detected_project_root

            eligible_files_list.append(file_entry)

        return {
            "target_path": str(root_folder),
            "files": eligible_files_list,
            "total_files": len(eligible_files_list),
            "total_size_bytes": total_size_bytes,
            "total_size_formatted": self.format_size(total_size_bytes),
            "ignored_project_files_count": ignored_project_files_count,
            "ignored_system_files_count": ignored_system_files_count,
            "project_folders_detected": project_folders_detected,
            "categories_breakdown": categories_breakdown,
            "semantic_breakdown": semantic_breakdown,
            "extensions_breakdown": extensions_breakdown,
        }