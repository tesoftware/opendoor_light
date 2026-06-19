from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path


from .config import Settings


class LightAction:
    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self.settings = settings
        self.logger = logger

    def turn_on(self) -> bool:
        try:
            result = self._run_light_on_script()
        except subprocess.TimeoutExpired:
            self.logger.error("执行开灯脚本超时")
            return False
        except OSError as exc:
            self.logger.error("执行开灯脚本失败: %s", exc)
            return False

        if result.returncode != 0:
            self.logger.error(
                "开灯脚本执行失败: returncode=%s, stdout=%s, stderr=%s",
                result.returncode,
                result.stdout.strip(),
                result.stderr.strip(),
            )
            return False

        self.logger.info("开灯脚本执行成功: %s", result.stdout.strip())
        return True

    def _run_light_on_script(self) -> subprocess.CompletedProcess[str]:
        project_root = Path(__file__).resolve().parents[1]
        script_path = Path(self.settings.light_on_script_path)
        if not script_path.is_absolute():
            script_path = project_root / script_path

        return subprocess.run(
            [sys.executable, str(script_path)],
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=self.settings.light_on_timeout_seconds,
            check=False,
        )

