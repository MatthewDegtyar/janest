"""
LibreLane plugin: end the antenna repair when nothing is left to repair.

LibreLane 3.1.0 means to do this, but OpenROAD always reports that it added something, so every allowed pass ran. The step here is
LibreLane's own, run through antenna_stop.tcl, which gives the right answer and then runs LibreLane's script unchanged. The antenna check
that follows is untouched. The "meta" block in src/config.json puts it in place of the original.
"""
import os

from librelane.steps import Step
from librelane.steps.openroad import RepairAntennasPostDRT

HERE = os.path.dirname(os.path.abspath(__file__))
Repair, Check = RepairAntennasPostDRT.Steps


class _RepairAndStop(Repair):
    def get_script_path(self):
        return os.path.join(HERE, "antenna_stop.tcl")

    def prepare_env(self, env, state):
        env = super().prepare_env(env, state)
        env["ANTENNA_REPAIR_SCRIPT"] = super().get_script_path()
        return env


@Step.factory.register()
class AntennaRepairAndStop(RepairAntennasPostDRT):
    id = "Project.AntennaRepairAndStop"
    name = "Antenna Repair post-DRT, Until Nothing Is Left"
    Steps = [_RepairAndStop, Check]
