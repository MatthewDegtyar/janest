# Runs a LibreLane script with every global_route call told to favour the slowest signals (see librelane_plugin_critical_routes.py)
source $::env(_TCL_ENV_IN)   ;# the settings; LibreLane's script loads them again
rename global_route plain_global_route
proc global_route {args} { uplevel 1 [list plain_global_route -critical_nets_percentage $::env(CRITICAL_ROUTES_PCT) {*}$args]; puts "\[INFO\] slowest $::env(CRITICAL_ROUTES_PCT)% of signals routed first" }
source $::env(CRITICAL_ROUTES_SCRIPT)
