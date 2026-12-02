#pragma once

#include <Arduino.h>

#include "config.h"

void finishHeader(
    uint8_t *packet,
    uint32_t sequence,
    uint16_t elapsedTicks,
    uint16_t lateIntervals,
    uint16_t sampleSum
);
