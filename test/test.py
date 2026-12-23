# SPDX-FileCopyrightText: © 2026 Matthew Degtyar
# SPDX-License-Identifier: Apache-2.0
"""UART TX tests. They only touch the pins, so they also run on the gate-level netlist.

Two receivers check the line: cocotbext-uart (third party, not our code), and
an edge-timing check that every bit is exactly `div` clocks long.
"""
import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, Timer, with_timeout
from cocotbext.uart import UartSink

CLK_PS = 16_666
SEND, DIV_LO, DIV_HI = 1, 2, 4
SEED = int(os.environ.get("TEST_SEED", "20261223"))


async def setup(dut):
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    cocotb.start_soon(Clock(dut.clk, CLK_PS, unit="ps").start())
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 3)


def line(dut):
    return int(dut.uo_out.value) & 1


def busy(dut):
    return (int(dut.uo_out.value) >> 1) & 1


async def strobe(dut, which, value):
    await FallingEdge(dut.clk)
    dut.ui_in.value = value
    dut.uio_in.value = which
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.uio_in.value = 0
    await ClockCycles(dut.clk, 3)


async def set_div(dut, div):
    await strobe(dut, DIV_LO, div & 0xFF)
    await strobe(dut, DIV_HI, div >> 8)


async def capture(dut, div):
    """Sample the line on every clock from the start bit until busy falls."""
    samples = []
    for _ in range(20 + 11 * div):
        await FallingEdge(dut.clk)
        if busy(dut):
            samples.append(line(dut))
        elif samples:
            return samples
    raise AssertionError("busy never rose, or never fell")


def expected(byte, div):
    bits = [0] + [(byte >> i) & 1 for i in range(8)] + [1]
    return [b for b in bits for _ in range(div)]


@cocotb.test()
async def reset_state(dut):
    """Line is high and idle during and after reset, and unused pins are inputs."""
    dut.ena.value = 1
    dut.ui_in.value = 0xFF
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await Timer(100, "ns")
    assert int(dut.uo_out.value) == 0b01
    await setup(dut)
    for _ in range(50):
        await FallingEdge(dut.clk)
        assert int(dut.uo_out.value) == 0b01
        assert int(dut.uio_oe.value) == 0


@cocotb.test()
async def exact_bit_timing(dut):
    """Every bit lasts exactly `div` clocks, including the shortest dividers."""
    await setup(dut)
    rng = random.Random(SEED)
    for div in [1, 2, 3, 16, 255, 256, 257, 521]:
        await set_div(dut, div)
        for byte in [0x00, 0xFF, 0x55, 0xAA, rng.randrange(256)]:
            cap = cocotb.start_soon(capture(dut, div))
            await strobe(dut, SEND, byte)
            assert await cap == expected(byte, div), f"div={div} byte={byte:#x}"


@cocotb.test()
async def independent_receiver(dut):
    """cocotbext-uart decodes random bytes at the reset-default 115200 baud."""
    await setup(dut)
    # cocotbext-uart needs a one-bit handle; tb.v breaks uo_out[0] out for it.
    sink = UartSink(dut.uart_txd, baud=115200, bits=8)
    rng = random.Random(SEED + 1)
    sent = bytes(rng.randrange(256) for _ in range(24))
    for b in sent:
        await strobe(dut, SEND, b)
        while busy(dut):
            await ClockCycles(dut.clk, 20)
    got = bytearray()
    while len(got) < len(sent):
        got += await with_timeout(sink.read(), 1, "ms")
    assert bytes(got) == sent


@cocotb.test()
async def ignores_changes_mid_frame(dut):
    """A send, new data or new divider during a frame must not disturb it."""
    await setup(dut)
    await set_div(dut, 40)
    cap = cocotb.start_soon(capture(dut, 40))
    await strobe(dut, SEND, 0xA5)
    await strobe(dut, SEND, 0x00)
    await strobe(dut, DIV_LO, 7)
    assert await cap == expected(0xA5, 40)
    for _ in range(100):
        await FallingEdge(dut.clk)
        assert int(dut.uo_out.value) == 0b01


@cocotb.test()
async def reset_mid_frame(dut):
    """Reset during a frame returns the line to idle without needing a clock."""
    await setup(dut)
    await set_div(dut, 50)
    await strobe(dut, SEND, 0x00)
    await ClockCycles(dut.clk, 60)
    assert line(dut) == 0
    dut.rst_n.value = 0
    await Timer(5, "ns")
    await ReadOnly()
    assert int(dut.uo_out.value) == 0b01
