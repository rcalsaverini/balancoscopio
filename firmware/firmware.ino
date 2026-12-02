#include "config.h"
#include "acquisition_logic.h"
#include "peripherals.h"
#include "protocol.h"

uint8_t packet[BURST ? 1 : 2][HEADER_SIZE + N];
uint32_t sequence = 0;
uint8_t active = 0;
uint16_t txPosition = HEADER_SIZE + N;
uint8_t txBuffer = 0;
uint8_t sampleIndex = 0;
uint16_t sampleSum = 0;
SampleTiming sampleTiming;

void captureBurst() {
    sampleTiming.elapsedTicks = sampleTiming.lateIntervals = sampleSum = 0;
    startADC();
    for (uint16_t i = 0; i < N; ++i) {
        while (!(ADCSRA & _BV(ADIF))) {}
        uint8_t now = TCNT0;
        uint8_t value = readADC();
        packet[0][HEADER_SIZE + i] = value;
        accountSample(sampleTiming, now, i == 0, BURST, PERIOD_CYCLES);
        sampleSum += value;
    }
    ADCSRA = 0;
    finishHeader(
        packet[0], sequence++, sampleTiming.elapsedTicks,
        sampleTiming.lateIntervals, sampleSum
    );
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
        accountSample(sampleTiming, now, sampleIndex == 0, BURST, PERIOD_CYCLES);
        packet[active][HEADER_SIZE + sampleIndex] = value;
        sampleSum += value;
        if (++sampleIndex == 0) {
            uint32_t completedSequence = sequence++;
            if (txPosition == HEADER_SIZE + N) {
                finishHeader(
                    packet[active], completedSequence, sampleTiming.elapsedTicks,
                    sampleTiming.lateIntervals, sampleSum
                );
                txBuffer = active;
                active ^= 1;
                txPosition = 0;
            }
            sampleTiming.elapsedTicks = sampleTiming.lateIntervals = sampleSum = 0;
        }
    }

    if (txPosition < HEADER_SIZE + N && (UCSR0A & _BV(UDRE0))) {
        UDR0 = packet[txBuffer][txPosition++];
    }
}
