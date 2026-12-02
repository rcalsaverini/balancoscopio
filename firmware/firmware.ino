#include <Arduino.h>
#include <avr/interrupt.h>

// Change these for each experiment, then compile and upload.
constexpr bool BURST = true;
constexpr uint16_t PRESCALER = 16; // 16, 32, 64, 128
constexpr uint32_t SIGNAL_FREQ = 1000;
constexpr uint32_t BAUD = 1000000;
constexpr uint16_t N = BURST ? 1024 : 256;
constexpr uint8_t PS = PRESCALER == 16 ? 4 : PRESCALER == 32 ? 5 : PRESCALER == 64 ? 6 : 7;
constexpr uint8_t ADC_CONFIG = _BV(ADEN) | _BV(ADATE) | _BV(ADSC) | PS;
static_assert(PRESCALER == 16 || PRESCALER == 32 || PRESCALER == 64 || PRESCALER == 128, "Invalid prescaler");
static_assert(F_CPU == 16000000UL, "Requires 16 MHz");
// Timer1 /8, output OC1A (D9).
constexpr uint32_t TOP = F_CPU / (16UL * SIGNAL_FREQ) - 1;
static_assert(TOP <= 65535 && SIGNAL_FREQ > 0, "Frequency outside timer range");
// Timer0 /64: 4 us per tick. ADC interval in timer ticks.
constexpr uint16_t PERIOD_CYCLES = 14 * PRESCALER;
// Packet: magic(4), seq(4), n(2), prescaler(1), mode(1),
// elapsed ticks between first/last samples(2), late intervals(2), sum(2), data(n).
constexpr uint8_t H = 18;
uint8_t packet[BURST ? 1 : 2][H + N];
uint32_t sequence = 0;
uint8_t active = 0;
uint16_t txPos = H + N;
uint8_t txBuffer = 0;
uint8_t index8 = 0;
uint16_t elapsed = 0, late = 0, sum = 0;
uint8_t prevTick = 0;
bool sampleSeen = false;

static inline void put16(uint8_t *p, uint16_t x) {
    p[0] = x; p[1] = x >> 8;
}
static inline void put32(uint8_t *p, uint32_t x) {
    put16(p, x); put16(p+2, x >> 16);
}
void finishHeader(uint8_t *p, uint32_t seq, uint16_t ticks, uint16_t gaps, uint16_t checksum) {
    p[0]=0xBA; p[1]=0x1A; p[2]=0xC0; p[3]=0x54;
    put32(p+4, seq); put16(p+8, N);
    p[10]=PRESCALER; p[11]=BURST;
    put16(p+12, ticks); put16(p+14, gaps);
    for (uint8_t i=4; i<16; ++i) checksum += p[i];
    put16(p+16, checksum);
}
static inline void startADC() {
    // Disable ADC.
    ADCSRA = 0;

    // Ensure ADC power is enabled.
    PRR &= ~_BV(PRADC);

    // Select AVCC, A0, left-adjusted result.
    ADMUX = _BV(REFS0) | _BV(ADLAR);

    // Select free-running trigger.
    ADCSRB = 0;

    // Enable ADC with selected prescaler.
    ADCSRA = _BV(ADEN) | PS;

    // Enable automatic triggering.
    ADCSRA |= _BV(ADATE);

    // Start first conversion.
    ADCSRA |= _BV(ADSC);
}
static inline uint8_t readADC() {
    uint8_t value = ADCH;

    // Clear conversion-complete flag.
    ADCSRA |= _BV(ADIF);

    return value;
}
static inline void account(uint8_t now, bool first) {
    if (!first || (!BURST && sampleSeen)) {
        uint8_t dt = now - prevTick;
        if (!first) elapsed += dt;
        // Flag intervals > 1.5 nominal conversion periods.
        // 4 us tick = 64 CPU cycles. This is a diagnostic, not a proof.
        if (uint16_t(dt) * 128U > 3U * PERIOD_CYCLES) ++late;
    }
    prevTick = now;
    sampleSeen = true;
}

void debug(const char* msg) {
    while (*msg) {
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = *msg++;
    }
}

void setup() {
    cli(); // All peripheral work is polling or hardware; no Arduino time API.
    pinMode(9, OUTPUT);
    TCCR1A = 0; TCCR1B = 0; TCNT1 = 0;
    OCR1A = TOP;
    TCCR1A = _BV(COM1A0);
    TCCR1B = _BV(WGM12) | _BV(CS11);
    TIMSK0 = 0; TCCR0A = 0; TCCR0B = _BV(CS01) | _BV(CS00);
    TCNT0 = 0;
    // UART 8N1, 1 Mbaud exact at 16 MHz with U2X.
    UCSR0B = 0; UCSR0A = _BV(U2X0);
    UBRR0 = F_CPU / (8UL * BAUD) - 1;
    UCSR0C = _BV(UCSZ01) | _BV(UCSZ00);
    UCSR0B = _BV(TXEN0);
    
    const char* msg = "UART OK\n";

    while (*msg) {
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = *msg++;
    }

    ADMUX = _BV(REFS0) | _BV(ADLAR); // AVCC, A0, 8 MSBs
    ADCSRB = 0; DIDR0 = _BV(ADC0D);

    if (!BURST) startADC();


}
void loop() {
    if (BURST) {
        elapsed = late = sum = 0;
        startADC();
        for (uint16_t i=0; i<N; ++i) {
            while (!(ADCSRA & _BV(ADIF))) {}
            uint8_t now = TCNT0;
            uint8_t v = readADC();
            packet[0][H+i] = v;
            account(now, i==0);
            sum += v;
        }
        ADCSRA = 0;
        finishHeader(packet[0], sequence++, elapsed, late, sum);
        UCSR0A = _BV(U2X0) | _BV(TXC0);
        for (uint16_t i=0; i<H+N; ++i) {
            while (!(UCSR0A & _BV(UDRE0))) {}
            UDR0 = packet[0][i];
        }
        while (!(UCSR0A & _BV(TXC0))) {}
        return;
    }
    // Continuous: ADC has priority; UART sends at most one byte per iteration.
    if (ADCSRA & _BV(ADIF)) {
   
        uint8_t now = TCNT0;
        uint8_t v = readADC();
        account(now, index8 == 0);
        packet[active][H+index8] = v;
        sum += v;
        if (++index8 == 0) {

      
            uint32_t seq = sequence++;
            if (txPos == H+N) {
                finishHeader(packet[active], seq, elapsed, late, sum);
                txBuffer = active;
                active ^= 1;
                txPos = 0;
            }
            // If transmitter still busy, discard completed block.
            elapsed = late = sum = 0;
        }
    }
    if (txPos < H+N && (UCSR0A & _BV(UDRE0))) {
        UDR0 = packet[txBuffer][txPos++];
    }
}
