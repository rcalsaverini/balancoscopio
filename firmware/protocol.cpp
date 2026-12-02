#include "protocol.h"

namespace {
void put16(uint8_t *destination, uint16_t value) {
    destination[0] = value;
    destination[1] = value >> 8;
}

void put32(uint8_t *destination, uint32_t value) {
    put16(destination, value);
    put16(destination + 2, value >> 16);
}
}

void finishHeader(
    uint8_t *packet,
    uint32_t sequence,
    uint16_t elapsedTicks,
    uint16_t lateIntervals,
    uint16_t sampleSum
) {
    packet[0] = 0xBA;
    packet[1] = 0x1A;
    packet[2] = 0xC0;
    packet[3] = 0x54;
    put32(packet + 4, sequence);
    put16(packet + 8, N);
    packet[10] = PRESCALER;
    packet[11] = BURST;
    put16(packet + 12, elapsedTicks);
    put16(packet + 14, lateIntervals);
    for (uint8_t i = 4; i < 16; ++i) {
        sampleSum += packet[i];
    }
    put16(packet + 16, sampleSum);
}
