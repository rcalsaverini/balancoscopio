#pragma once

#include <Arduino.h>

constexpr bool BURST = true;
constexpr uint16_t PRESCALER = 16;
constexpr uint32_t SIGNAL_FREQ = 1000;
constexpr uint32_t BAUD = 1000000;
constexpr uint16_t N = BURST ? 1024 : 256;
constexpr uint8_t PS =
    PRESCALER == 16 ? 4 : PRESCALER == 32 ? 5 : PRESCALER == 64 ? 6 : 7;
constexpr uint8_t HEADER_SIZE = 18;
constexpr uint16_t PERIOD_CYCLES = 14 * PRESCALER;
constexpr uint32_t TOP = F_CPU / (16UL * SIGNAL_FREQ) - 1;

static_assert(
    PRESCALER == 16 || PRESCALER == 32 || PRESCALER == 64 || PRESCALER == 128,
    "Invalid prescaler"
);
static_assert(F_CPU == 16000000UL, "Requires 16 MHz");
static_assert(TOP <= 65535 && SIGNAL_FREQ > 0, "Frequency outside timer range");
