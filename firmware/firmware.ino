#include "config.h"
#include "peripherals.h"
#include "protocol.h"

uint8_t packet[BURST ? 1 : 2][HEADER_SIZE + N];
uint32_t sequence = 0;
uint8_t active = 0;
uint16_t txPosition = HEADER_SIZE + N;
uint8_t txBuffer = 0;
uint8_t sampleIndex = 0;
uint16_t elapsed = 0;
uint16_t late = 0;
uint16_t sampleSum = 0;
uint8_t previousTick = 0;
bool sampleSeen = false;

static inline void accountSample(uint8_t now, bool first) {
    if (!first || (!BURST && sampleSeen)) {
        uint8_t interval = now - previousTick;
        if (!first) {
            elapsed += interval;
        }
        if (uint16_t(interval) * 128U > 3U * PERIOD_CYCLES) {
            ++late;
        }
    }
    previousTick = now;
    sampleSeen = true;
}

void captureBurst() {
    elapsed = late = sampleSum = 0;
    startADC();
    for (uint16_t i = 0; i < N; ++i) {
        while (!(ADCSRA & _BV(ADIF))) {}
        uint8_t now = TCNT0;
        uint8_t value = readADC();
        packet[0][HEADER_SIZE + i] = value;
        accountSample(now, i == 0);
        sampleSum += value;
    }
    ADCSRA = 0;
    finishHeader(packet[0], sequence++, elapsed, late, sampleSum);
    UCSR0A = _BV(U2X0) | _BV(TXC0);
    for (uint16_t i = 0; i < HEADER_SIZE + N; ++i) {
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = packet[0][i];
    }
    while (!(UCSR0A & _BV(TXC0))) {}
}

void setup() {
    initializePeripherals();
    if (!BURST) {
        startADC();
    }
}

void loop() {
    if (BURST) {
        captureBurst();
        return;
    }

    // Keep the continuous polling path in loop to avoid per-iteration call overhead.
    if (ADCSRA & _BV(ADIF)) {
        uint8_t now = TCNT0;
        uint8_t value = readADC();
        accountSample(now, sampleIndex == 0);
        packet[active][HEADER_SIZE + sampleIndex] = value;
        sampleSum += value;
        if (++sampleIndex == 0) {
            uint32_t completedSequence = sequence++;
            if (txPosition == HEADER_SIZE + N) {
                finishHeader(packet[active], completedSequence, elapsed, late, sampleSum);
                txBuffer = active;
                active ^= 1;
                txPosition = 0;
            }
            elapsed = late = sampleSum = 0;
        }
    }

    if (txPosition < HEADER_SIZE + N && (UCSR0A & _BV(UDRE0))) {
        UDR0 = packet[txBuffer][txPosition++];
    }
}
