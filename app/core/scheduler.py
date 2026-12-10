import subprocess
import sys
from pathlib import Path
from typing import Tuple


class WindowsTaskScheduler:
    """Gerencia tarefas agendadas no Agendador de Tarefas do Windows (schtasks) para execucao automatica."""

    TASK_NAME = "AutoFileOrganizer_AutoRun"

    @classmethod
    def _get_executable_command(cls, target_folder: str) -> str:
        """Retorna o comando exato tanto para o .exe compilado quanto para execucao via Python."""
        clean_folder = str(Path(target_folder).resolve())

        if getattr(sys, "frozen", False):
            # Executavel compilado pelo PyInstaller
            exe_path = Path(sys.executable).resolve()
            return f'"{exe_path}" --auto "{clean_folder}"'

        # Ambiente de desenvolvimento (.venv / pythonw.exe para rodar sem console)
        python_exe = Path(sys.executable).resolve()
        pythonw = python_exe.with_name("pythonw.exe")
        runner = pythonw if pythonw.exists() else python_exe
        main_script = Path(__file__).resolve().parent.parent.parent / "main.py"
        return f'"{runner}" "{main_script}" --auto "{clean_folder}"'

    @classmethod
    def create_or_update_task(
        cls,
        target_folder: str,
        schedule_type: str = "DAILY",
        start_time: str = "18:00",
    ) -> Tuple[bool, str]:
        """
        Cria ou atualiza uma tarefa agendada no Windows.
        schedule_type: 'DAILY' (diario), 'ONLOGON' (ao iniciar sessao) ou 'HOURLY' (a cada hora).
        """
        folder_path = Path(target_folder).resolve()
        if not folder_path.exists() or not folder_path.is_dir():
            return False, "A pasta selecionada para o agendamento nao existe."

        task_cmd = cls._get_executable_command(str(folder_path))
        schedule = schedule_type.upper()

        cmd = [
            "schtasks",
            "/Create",
            "/TN",
            cls.TASK_NAME,
            "/TR",
            task_cmd,
            "/SC",
            schedule,
            "/F",  # Sobrescreve se ja existir
        ]

        if schedule == "DAILY":
            cmd.extend(["/ST", start_time])

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if result.returncode == 0:
                return True, f"Agendamento ativo ({schedule}) para: {folder_path}"
            error_detail = result.stderr.strip() or result.stdout.strip()
            return False, f"Falha ao registrar tarefa no Windows: {error_detail}"
        except OSError as e:
            return False, f"Erro ao acessar o Agendador de Tarefas: {e}"

    @classmethod
    def remove_task(cls) -> Tuple[bool, str]:
        """Remove a tarefa agendada do Agendador de Tarefas do Windows."""
        cmd = ["schtasks", "/Delete", "/TN", cls.TASK_NAME, "/F"]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if result.returncode == 0:
                return True, "Agendamento removido com sucesso."
            return False, "Nenhuma tarefa agendada estava ativa."
        except OSError as e:
            return False, f"Erro ao remover tarefa: {e}"

    @classmethod
    def get_task_status(cls) -> Tuple[bool, str]:
        """Verifica se ja existe uma tarefa ativa no Windows."""
        cmd = ["schtasks", "/Query", "/TN", cls.TASK_NAME, "/FO", "LIST"]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if result.returncode == 0:
                return True, "Ativo no Agendador do Windows"
            return False, "Inativo"
        except OSError:
            return False, "Indisponivel"