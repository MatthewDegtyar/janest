# Makefile
# See https://docs.cocotb.org/en/stable/quickstart.html for more info

# defaults
SIM ?= icarus
FST ?= -fst # Use more efficient FST format
TOPLEVEL_LANG ?= verilog
SRC_DIR = $(PWD)/../src
PROJECT_SOURCES = project.v codec.v pin_engine.v pin_sync.v $(patsubst $(SRC_DIR)/%,%,$(wildcard $(SRC_DIR)/serv/*.v))
export REPO = $(abspath $(PWD)/..)

# The memories are the PDK's own models, so the RTL tests need the PDK too
PDK ?= ihp-sg13cmos5l
SRAM = $(PDK_ROOT)/$(PDK)/libs.ref/sg13cmos5l_sram/verilog
VERILOG_SOURCES += $(SRAM)/RM_IHPSG13_1P_256x16_c2_bm_bist.v $(SRAM)/RM_IHPSG13_1P_512x32_c2_bm_bist.v
COMPILE_ARGS += -DFUNCTIONAL -DSIM

ifneq ($(GATES),yes)

# RTL simulation:
SIM_BUILD				= sim_build/rtl
VERILOG_SOURCES += $(addprefix $(SRC_DIR)/,$(PROJECT_SOURCES)) $(SRAM)/RM_IHPSG13_1P_core_behavioral_bm_bist.v

else

# Gate level simulation:
SIM_BUILD				= sim_build/gl
COMPILE_ARGS    += -DGL_TEST
# Storage starts at random values, as in silicon: SERV leaves registers it does not need unreset, and "unknown" would spread from them.
CELLS = $(PDK_ROOT)/$(PDK)/libs.ref/sg13cmos5l_stdcell/verilog
$(shell mkdir -p sim_build/models && python3 random_start.py $(CELLS)/sg13cmos5l_stdcell.v $(SRAM)/RM_IHPSG13_1P_core_behavioral_bm_bist.v sim_build/models)
VERILOG_SOURCES += $(PWD)/sim_build/models/cells.v $(PWD)/sim_build/models/core.v $(wildcard $(CELLS)/*udp*.v)

# this gets copied in by the GDS action workflow
VERILOG_SOURCES += $(PWD)/gate_level_netlist.v

endif

# Allow sharing configuration between design and testbench via `include`:
COMPILE_ARGS 		+= -I$(SRC_DIR)

# Include the testbench sources:
VERILOG_SOURCES += $(PWD)/tb.v
TOPLEVEL = tb

# List test modules to run, separated by commas and without the .py suffix:
COCOTB_TEST_MODULES = test

# include cocotb's make rules to take care of the simulator setup
include $(shell cocotb-config --makefiles)/Makefile.sim
