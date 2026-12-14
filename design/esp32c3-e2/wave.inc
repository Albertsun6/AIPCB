// C3 UART0 laboratory model for the simulator only. 8N1. Times are virtual ns.
typedef struct {
    ESP32UARTState *uart;
    QEMUTimer timer;
    uint8_t bytes[2048];
    unsigned head, count, bit, rate, hz, index, switch_at, next_rate;
    uint32_t clock, filter, lows, highs, pos, neg, edges, div, last_poll;
    int64_t epoch, last, fall, rise;
    bool high, detect;
    unsigned offset;
} E2Wire;
static E2Wire wire;

static void e2_counters(void)
{
    wire.last = wire.rise = wire.fall = -1;
    wire.lows = wire.highs = wire.pos = wire.neg = 4095;
    wire.edges = 0;
    wire.last_poll = UINT32_MAX;
}

static void e2_transition(bool level, int64_t ns)
{
    if (level == wire.high) {
        return;
    }
    wire.high = level;
    if (!wire.detect) {
        return;
    }
    int64_t tick = ns / 1000000000 * wire.hz + ns % 1000000000 * wire.hz / 1000000000;
    if (wire.last >= 0) {
        uint32_t *width = level ? &wire.lows : &wire.highs;
        *width = MIN(*width, tick - wire.last - wire.offset);
    }
    int64_t *prev = level ? &wire.rise : &wire.fall;
    if (*prev >= 0) {
        uint32_t *period = level ? &wire.pos : &wire.neg;
        *period = MIN(*period, tick - *prev - wire.offset);
    }
    *prev = wire.last = tick;
    wire.edges = MIN(wire.edges + 1, 1023);
    if (wire.index < 5) {
        fprintf(stderr, "E2 edge %lld %d %u\n", (long long)ns, level, wire.edges);
    }
}

static unsigned e2_rate(void)
{
    return wire.index >= wire.switch_at ? wire.next_rate : wire.rate;
}

static void e2_event(void *opaque)
{
    ESP32UARTState *s = opaque;
    unsigned rate = e2_rate();
    if (wire.filter & 256) assert(wire.hz / rate > (wire.filter & 255));
    uint32_t frame = (wire.bytes[wire.head] << 1) | 0x200;
    int64_t ns = wire.epoch + wire.bit * 1000000000ULL / rate;
    if (wire.bit < 10) {
        e2_transition((frame >> wire.bit) & 1, ns);
        wire.bit++;
    } else {
        // Once calibrated, sample data at receiver bit centres. Model isolated
        // frames only. Out-of-frame samples signal a framing fault.
        uint8_t decoded = 0;
        unsigned sel = (wire.clock >> 20) & 3;
        unsigned rx = (sel == 1 ? 80000000 : 40000000) / (1 + ((wire.clock >> 12) & 255));
        if (g_getenv("E2_OLD")) rx = 40000000;
        if (wire.index == 0) fprintf(stderr, "E2 sampling %08x %u\n", wire.clock, rx);
        bool valid = wire.div != 0 && (sel == 1 || sel == 3) && !(wire.clock & 0xfff);
        for (int k = 0; k < 10; k++) {
            unsigned source = (uint64_t)(2*k+1) * wire.div * rate / (32ULL * rx);
            unsigned value = source < 10 ? (frame >> source) & 1 : 1;
            if (source >= 10 || (k == 0 && value) || (k == 9 && !value)) {
                valid = false;
            }
            if (k > 0 && k < 9) {
                decoded |= value << (k-1);
            }
        }
        if (valid && s->rx_cnt < UART_FIFO_LENGTH) {
            uart_receive(s, &decoded, 1);
        } else if (wire.index < 160) {
            fprintf(stderr, "E2 drop %u %d %u\n", wire.index, valid, s->rx_cnt);
        }
        if (wire.index < 100) {
            fprintf(stderr, "E2 frame %u %lld %u %u %d %u %u\n", wire.index,
                    (long long)ns, rate, wire.div, valid, s->rx_cnt, wire.edges);
        }
        wire.index++;
        wire.high = true;
        wire.head = (wire.head + 1) % sizeof(wire.bytes);
        wire.count--;
        wire.epoch = ns;
        wire.bit = 0;
        qemu_chr_fe_accept_input(&s->chr);
    }
    if (wire.count) {
        if (!wire.detect) {
            wire.bit = 10;
        }
        timer_mod_ns(&wire.timer, wire.epoch + wire.bit * 1000000000ULL / e2_rate());
    }
}

static int e2_room(void *opaque)
{
    return sizeof(wire.bytes) - wire.count;
}

static void e2_send(void *opaque, const uint8_t *buf, int size)
{
    assert(size >= 0 && size <= e2_room(opaque));
    bool idle = !wire.count;
    for (int i=0; i<size; i++) {
        wire.bytes[(wire.head + wire.count++) % sizeof(wire.bytes)] = buf[i];
    }
    if (idle && wire.count) {
        wire.epoch = qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL);
        wire.bit = wire.detect ? 0 : 10;
        timer_mod_ns(&wire.timer, wire.epoch + wire.bit * 1000000000ULL / e2_rate());
    }
}

static void e2_reset(void)
{
    timer_del(&wire.timer);
    wire.count = wire.head = wire.index = wire.bit = 0;
    wire.high = true;
    wire.detect = false;
    wire.filter = 8;
    wire.div = 0;
    wire.clock = 0x03701000;
    e2_counters();
}

static void e2_setup(ESP32UARTState *s)
{
    assert(!wire.uart);
    wire.uart = s;
    timer_init_ns(&wire.timer, QEMU_CLOCK_VIRTUAL, e2_event, s);
    wire.rate = atoi(g_getenv("E2_BAUD"));
    wire.offset = g_getenv("E2_DIRECT_COUNT") ? 0 : 1;
    wire.hz = g_getenv("E2_80MHZ") ? 80000000 : 40000000;
    wire.switch_at = g_getenv("E2_AFTER") ? atoi(g_getenv("E2_AFTER")) : UINT32_MAX;
    wire.next_rate = g_getenv("E2_NEW") ? atoi(g_getenv("E2_NEW")) : wire.rate;
    assert(wire.rate >= 9600 && wire.rate <= 921600);
    assert(wire.next_rate >= 9600 && wire.next_rate <= 921600);
    e2_reset();
    fprintf(stderr, "E2 model %u %u\n", wire.rate, wire.hz);
    qemu_chr_fe_set_handlers(&s->chr, e2_room, e2_send, uart_event, NULL, s, NULL, true);
}
