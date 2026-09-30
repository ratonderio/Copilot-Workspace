"""Phase 2 addendum: history-depth wording in SPG_SIM_TEST_CONTROL.History_Index_Delta."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch  # noqa: E402

P = Patch(Path(__file__).resolve().parents[2] / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
P.replace_once("Normalized 0..29 delta", "Normalized 0..99 delta")
P.save()
