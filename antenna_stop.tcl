# Runs LibreLane's antenna repair, which stops early once a pass adds no diodes. OpenROAD's repair_antennas answers 1 even then, so all the
# passes always ran, each one checking the whole chip's wiring again. Here the answer is worked out by counting cells (see librelane_plugin_antenna_stop.py)
source $::env(_TCL_ENV_IN)   ;# the settings; LibreLane's script loads them again
rename repair_antennas plain_repair_antennas
proc repair_antennas {args} {
    set before [llength [[ord::get_db_block] getInsts]]; uplevel 1 [list plain_repair_antennas {*}$args]
    set added [expr {[llength [[ord::get_db_block] getInsts]] - $before}]; puts "\[INFO\] cells added by this antenna repair pass: $added"
    return [expr {$added != 0}]
}
source $::env(ANTENNA_REPAIR_SCRIPT)
