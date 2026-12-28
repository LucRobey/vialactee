"""
core/SetupStore.py - The saved setup of one chandelier: its scenes, colour lists, cue lists, zones.

One JSON file per chandelier, config/setups/<profile>.json, on this computer only (not in git). It is
made of sections with one owner each; docs/contracts/app_contract.md lists them. The owner checks what
it saves and what it reads: this file only keeps it.

- A save is all or nothing, and the version before stays beside it (.before). A file that cannot be
  read is set aside, never overwritten, and the version before is used.
- `revision` counts the saves. A page sends the revision it was made from, so that two screens never
  overwrite each other without knowing.
"""
import copy
import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

from light_guard import show_memory

logger = logging.getLogger("SetupStore")

FORMAT = 1
FOLDER = Path(__file__).resolve().parents[1] / "config" / "setups"


class SetupError(ValueError):
    """Nothing was saved, for a reason a person can act on."""


class SetupStore:
    def __init__(self, profile: str = "full", folder: Path = FOLDER) -> None:
        self._file = Path(folder) / f"{profile}.json"
        self._before = self._file.with_suffix(".before")
        self._values = self._load()

    @property
    def revision(self) -> int:
        return self._values["revision"]

    def get(self, section: str, default: Any = None) -> Any:
        """A copy: changing it saves nothing."""
        return copy.deepcopy(self._values["sections"].get(section, default))

    def save(self, section: str, value: Any, made_from: Optional[int] = None) -> int:
        """Keep this section on the disk. Returns the new revision, or raises SetupError."""
        if made_from is not None and made_from != self.revision:
            raise SetupError("Another screen changed this in the meantime. Look at it again, then save.")
        values = {"format": FORMAT, "revision": self.revision + 1,
                  "sections": {**self._values["sections"], section: copy.deepcopy(value)}}
        if self._file.exists():
            show_memory.write(self._before, self._values)
        if not show_memory.write(self._file, values):
            raise SetupError("The computer could not write the setup. Is the disk full?")
        self._values = values
        return self.revision

    def _load(self) -> Dict[str, Any]:
        for file in (self._file, self._before):
            values = self._read(file)
            if values is not None:
                return values
        return {"format": FORMAT, "revision": 0, "sections": {}}

    @staticmethod
    def _read(file: Path) -> Optional[Dict[str, Any]]:
        try:
            values = json.loads(file.read_text(encoding="utf-8"))
            if (values["format"] == FORMAT and type(values["revision"]) is int
                    and isinstance(values["sections"], dict)):
                return values
            problem = "it is not a setup of this version"
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError, TypeError) as exc:
            problem = repr(exc)
        aside = file.with_name(f"{file.name}.unreadable-{time.strftime('%Y%m%d-%H%M%S')}")
        try:
            os.replace(file, aside)
        except OSError:
            pass
        logger.error("(SS) %s cannot be used (%s). It is kept as %s.", file.name, problem, aside.name)
        return None
