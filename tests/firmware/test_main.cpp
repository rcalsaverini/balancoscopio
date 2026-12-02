#include <cstdio>
#include <cstdlib>

#include "acquisition_logic.h"
#include "config.h"
#include "protocol.h"

namespace {
int checks = 0;

void check(bool condition, const char *expression, int line) {
    ++checks;
    if (!condition) {
        std::fprintf(stderr, "Check failed on line %d: %s\n", line, expression);
        std::exit(1);
    }
}

#define CHECK(expression) check((expression), #expression, __LINE__)

uint16_t read16(const uint8_t *bytes) {
    return uint16_t(bytes[0]) | (uint16_t(bytes[1]) << 8);
}

void testHeaderEncodingAndChecksum() {
    uint8_t header[HEADER_SIZE] = {};
    finishHeader(header, 0x12345678, 0xABCD, 0x0102, 0x03F0);

    const uint8_t expected[] = {
        0xBA, 0x1A, 0xC0, 0x54,
        0x78, 0x56, 0x34, 0x12,
        0x00, 0x04, 0x10, 0x01,
        0xCD, 0xAB, 0x02, 0x01,
        0x94, 0x06,
    };
    for (uint8_t i = 0; i < HEADER_SIZE; ++i) {
        CHECK(header[i] == expected[i]);
    }

    finishHeader(header, 0x12345678, 0xABCD, 0x0102, 0xFFFF);
    CHECK(read16(header + 16) == 0x02A3);
}

void testBurstTimingAndTimerWraparound() {
    SampleTiming timing;

    accountSample(timing, 250, true, true, PERIOD_CYCLES);
    CHECK(timing.elapsedTicks == 0);
    CHECK(timing.lateIntervals == 0);
    CHECK(timing.sampleSeen);

    accountSample(timing, 4, false, true, PERIOD_CYCLES);
    CHECK(timing.elapsedTicks == 10);
    CHECK(timing.lateIntervals == 1);
}

void testLateIntervalThreshold() {
    SampleTiming timing;
    accountSample(timing, 100, true, true, PERIOD_CYCLES);

    accountSample(timing, 105, false, true, PERIOD_CYCLES);
    CHECK(timing.lateIntervals == 0);
    CHECK(timing.elapsedTicks == 5);

    accountSample(timing, 111, false, true, PERIOD_CYCLES);
    CHECK(timing.lateIntervals == 1);
    CHECK(timing.elapsedTicks == 11);
}

void testContinuousBlockBoundary() {
    SampleTiming timing;
    accountSample(timing, 250, true, false, PERIOD_CYCLES);

    accountSample(timing, 4, true, false, PERIOD_CYCLES);
    CHECK(timing.elapsedTicks == 0);
    CHECK(timing.lateIntervals == 1);

    accountSample(timing, 8, false, false, PERIOD_CYCLES);
    CHECK(timing.elapsedTicks == 4);
    CHECK(timing.lateIntervals == 1);
}
}

int main() {
    testHeaderEncodingAndChecksum();
    testBurstTimingAndTimerWraparound();
    testLateIntervalThreshold();
    testContinuousBlockBoundary();
    std::printf("Firmware tests passed (%d checks).\n", checks);
}
