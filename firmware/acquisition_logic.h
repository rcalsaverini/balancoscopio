#pragma once

#include <stdint.h>

struct SampleTiming {
    uint16_t elapsedTicks = 0;
    uint16_t lateIntervals = 0;
    uint8_t previousTick = 0;
    bool sampleSeen = false;
};

inline void accountSample(
    SampleTiming &timing,
    uint8_t now,
    bool first,
    bool burst,
    uint16_t periodCycles
) {
    if (!first || (!burst && timing.sampleSeen)) {
        uint8_t interval = now - timing.previousTick;
        if (!first) {
            timing.elapsedTicks += interval;
        }
        if (uint16_t(interval) * 128U > 3U * periodCycles) {
            ++timing.lateIntervals;
        }
    }
    timing.previousTick = now;
    timing.sampleSeen = true;
}
