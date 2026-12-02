#pragma once

#include <Arduino.h>

#include "config.h"

void initializePeripherals();

inline void startADC() {
    ADCSRA = 0;
    PRR &= ~_BV(PRADC);
    ADMUX = _BV(REFS0) | _BV(ADLAR);
    ADCSRB = 0;
    ADCSRA = _BV(ADEN) | PS;
    ADCSRA |= _BV(ADATE);
    ADCSRA |= _BV(ADSC);
}

inline uint8_t readADC() {
    uint8_t value = ADCH;
    ADCSRA |= _BV(ADIF);
    return value;
}
