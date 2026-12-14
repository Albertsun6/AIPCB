"""Install the isolated C3 adapter in a clean copy of the pinned Espressif QEMU source."""
from pathlib import Path
import hashlib,sys
if not __debug__: raise SystemExit('Assertions required')
src=Path(sys.argv[1])/'hw'
def load(path,digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    return path.read_text()
def at(text,needle,extra):
    assert text.count(needle)==1,needle
    return text.replace(needle,extra+needle)
p=src/'char/esp32_uart.c'
s=load(p,'55d315ac0691582e1d8f78f1d0a8068cb0bfad5b00260e2e189d0be796e99aa2')
j=src/'misc/esp32c3_jtag.c'
js=load(j,'0c62c7e2a68a4fb3101193b70bb82554d09a0d3425e7311573c552b17e265f79')
c=src/'char/esp32c3_uart.c'
cs=load(c,'8dcba1a5542d5fe2a0b3dda4560fa57cb72335298d3deab191a1c5fc1760ea03')
s=at(s,'void esp32_uart_update_irq(', 'static void uart_event(void *, QEMUChrEvent);\n'+Path(__file__).with_name('wave.inc').read_text())
s=at(s,'    qemu_chr_fe_set_handlers(&s->chr, uart_can_receive,','''    if (g_getenv("E2_BAUD") && qemu_chr_fe_backend_connected(&s->chr)) {
        e2_setup(s);
        return;
    }
''')
s=at(s,'            esp32_uart_rx_fifo_reset(s);',r'''            if (s == wire.uart) fprintf(stderr, "E2 flush %u %u\n",wire.index,s->rx_cnt);
''')
s=at(s,'    memset(s->reg,','    if (s == wire.uart) e2_reset();\n')
start=s.index('static uint64_t uart_read(')
i=s.index('    switch (addr)',start)
s=s[:i]+r'''
    if (s == wire.uart) {
        if (addr == 0x30 && wire.last_poll != wire.edges) {
            fprintf(stderr, "E2 poll %u %u %u %u %u\n", wire.edges, wire.lows, wire.highs, wire.pos, wire.neg);
            wire.last_poll = wire.edges;
        }
        switch (addr) {
        case 0: if (wire.index <= 100) fprintf(stderr, "E2 pop %u %u\n", wire.index, s->rx_cnt); break;
        case 0x18: return wire.filter;
        case 0x28: case 0x2c:
            fprintf(stderr, "E2 pulse %u %u\n", (unsigned)addr, addr == 0x28 ? wire.lows : wire.highs);
            return addr == 0x28 ? wire.lows : wire.highs;
        case 0x30: return wire.edges;
        case 0x70: return wire.pos;
        case 0x74: return wire.neg;
        case 0x78: if (!g_getenv("E2_OLD")) return wire.clock; break;
        }
    }
'''+s[i:]
i=s.index('    switch (addr)',s.index('static void uart_write('))
s=s[:i]+r'''
    if (s == wire.uart) {
        if (addr == 0 && wire.index && wire.index < 160 && g_getenv("E2_PROBE")) {
            fprintf(stderr,"E2 sent %u %u\n",wire.index,(unsigned)value & 255);
        }
        if (addr == 0x78 && !g_getenv("E2_OLD")) {
            wire.clock = value;
            fprintf(stderr,"E2 clock %u %08x\n",wire.index,wire.clock);
            return;
        }
        if (addr == 0x18) {
            wire.filter = value;
            fprintf(stderr,"E2 filter %u\n",wire.filter);
            return;
        }
        if (addr == 0x20) {
            bool en = (value >> 27) & 1;
            if (en != wire.detect) {
                if (en) e2_counters();
                wire.detect = en;
                fprintf(stderr, "E2 detect %d %u %u\n", en, wire.index, wire.edges);
            }
        }
        if (addr == 0x14) {
            wire.div = ((value & 0xfff) << 4) + ((value >> 20) & 15);
            fprintf(stderr, "E2 divisor %u %u\n", wire.index, wire.div);
        }
    }
'''+s[i:]
# The inherited ESP32 register 0x18 collides with the C3 glitch filter.
cs=at(cs,'            class->parent_uart_write(opaque, ESP32_UART_AUTOBAUD,','            if (!g_getenv("E2_BAUD"))\n    ')
js=at(js,'static uint64_t esp32c3_jtag_read(',Path(__file__).with_name('ep1.inc').read_text())
start=js.index('static uint64_t esp32c3_jtag_read(')
i=js.index('    return 0;',start)
js=js[:i]+'    if (g_getenv("E2_BAUD")) return ep1_read(addr);\n'+js[i:]
i=js.index('\n}',js.index('static void esp32c3_jtag_write('))
js=js[:i]+'\n    if (g_getenv("E2_BAUD")) ep1_write(addr, value);'+js[i:]
p.write_text(s)
c.write_text(cs)
j.write_text(js)
