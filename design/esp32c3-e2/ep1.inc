// Single virtual CDC OUT packet, and a TX buffer. No USB host by default.
static unsigned ep1_count, ep1_cursor;
static bool ep1_busy, ep1_started;
static unsigned ep1_read(unsigned addr)
{
    const char *packet = g_getenv("E2_USB");
    bool available = packet && packet[ep1_cursor];
    if (addr == 4) {
        unsigned status = (available ? 4 : 0) | (ep1_busy ? 0 : 2);
        if (!ep1_started) {
            ep1_started = true;
            fprintf(stderr, "E2 ep1-status %u\n", status);
        }
        return status;
    }
    if (addr == 0 && available) {
        assert(!(strlen(packet) & 1) && strlen(packet) <= 128);
        int h = g_ascii_xdigit_value(packet[ep1_cursor++]);
        int l = g_ascii_xdigit_value(packet[ep1_cursor++]);
        assert(h >= 0 && l >= 0);
        fprintf(stderr, "E2 ep1-pop %u\n", ep1_cursor / 2);
        return (h << 4) | l;
    }
    return 0;
}
static void ep1_write(unsigned addr, uint64_t value)
{
    if (ep1_busy) return;
    if (addr == 0) {
        ep1_count++;
        if (g_getenv("E2_PROBE")) fprintf(stderr,"E2 ep1-tx %u\n",(unsigned)value & 255);
    }
    if (ep1_count == 64 || (addr == 4 && (value & 1))) {
        fprintf(stderr, "E2 ep1-flush %u\n", ep1_count);
        ep1_busy = !g_getenv("E2_USB");
        ep1_count = 0;
    }
}
