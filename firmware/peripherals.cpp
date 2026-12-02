#include "peripherals.h"

#include <avr/interrupt.h>

void initializePeripherals() {
    cli();
    pinMode(9, OUTPUT);

    TCCR1A = 0;
    TCCR1B = 0;
    TCNT1 = 0;
    OCR1A = TOP;
    TCCR1A = _BV(COM1A0);
    TCCR1B = _BV(WGM12) | _BV(CS11);

    TIMSK0 = 0;
    TCCR0A = 0;
    TCCR0B = _BV(CS01) | _BV(CS00);
    TCNT0 = 0;

    UCSR0B = 0;
    UCSR0A = _BV(U2X0);
    UBRR0 = F_CPU / (8UL * BAUD) - 1;
    UCSR0C = _BV(UCSZ01) | _BV(UCSZ00);
    UCSR0B = _BV(TXEN0);

    const char *message = "UART OK\n";
    while (*message) {
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = *message++;
    }

    ADMUX = _BV(REFS0) | _BV(ADLAR);
    ADCSRB = 0;
    DIDR0 = _BV(ADC0D);
}
