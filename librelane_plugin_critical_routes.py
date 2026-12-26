"""
LibreLane plugin: plan the wires of the slowest signals first, so the others take the detours around crowded spots.

OpenROAD's global_route has the option (-critical_nets_percentage), but LibreLane 3.1.0 has no setting for it. The two steps
here are LibreLane's own, run through critical_routes.tcl, which adds the option and then runs LibreLane's script unchanged.
The "meta" block in src/config.json puts them in place of the originals. LibreLane loads this file automatically, as it
imports any librelane_plugin_* module from the directory it runs in.
"""
import os
from decimal import Decimal

from librelane.config import Variable
from librelane.steps import Step
from librelane.steps.openroad import GlobalRouting, ResizerTimingPostGRT

HERE = os.path.dirname(os.path.abspath(__file__))
PCT = Variable("CRITICAL_ROUTES_PCT", Decimal, "Share of the signals, slowest first, that get first pick of the direct routes.", units="%", default=Decimal("3"))


class _CriticalRoutes:
    def get_script_path(self):
        return os.path.join(HERE, "critical_routes.tcl")

    def prepare_env(self, env, state):
        env = super().prepare_env(env, state)
        env["CRITICAL_ROUTES_SCRIPT"] = super().get_script_path()
        return env


@Step.factory.register()
class CriticalGlobalRouting(_CriticalRoutes, GlobalRouting):
    id = "Project.CriticalGlobalRouting"
    name = "Global Routing, Slowest Signals First"
    config_vars = GlobalRouting.config_vars + [PCT]


@Step.factory.register()
class CriticalTimingRepair(_CriticalRoutes, ResizerTimingPostGRT):
    id = "Project.CriticalTimingRepair"
    name = "Timing Repair After Global Routing, Slowest Signals First"
    config_vars = ResizerTimingPostGRT.config_vars + [PCT]
