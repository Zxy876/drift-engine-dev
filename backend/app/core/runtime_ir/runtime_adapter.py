from __future__ import annotations

from typing import Any, Dict, List

from .runtime_action import RuntimeAction


class RuntimeAdapter:
    def compile(self, actions: List[RuntimeAction]) -> Dict[str, Any]:
        """
        Convert RuntimeAction IR into engine-specific commands.
        """
        raise NotImplementedError