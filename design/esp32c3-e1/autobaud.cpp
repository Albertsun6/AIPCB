// Simulator-only peripheral probe. Separate image, never part of R1.
#include <Arduino.h>
#include <hal/uart_ll.h>
#include <soc/uart_reg.h>

static void snapshot(const char *phase) {
  unsigned id = REG_READ(UART_ID_REG(0));
  unsigned conf = REG_READ(UART_CONF0_REG(0));
  unsigned filter = REG_READ(UART_RX_FILT_REG(0));
  unsigned edges = REG_READ(UART_RXD_CNT_REG(0)) & UART_RXD_EDGE_CNT;
  unsigned low = REG_READ(UART_LOWPULSE_REG(0)) & UART_LOWPULSE_MIN_CNT;
  unsigned high = REG_READ(UART_HIGHPULSE_REG(0)) & UART_HIGHPULSE_MIN_CNT;
  unsigned pos = REG_READ(UART_POSPULSE_REG(0)) & UART_POSEDGE_MIN_CNT;
  unsigned neg = REG_READ(UART_NEGPULSE_REG(0)) & UART_NEGEDGE_MIN_CNT;
  Serial.printf("%s ID=%08x CONF=%08x FILTER=%08x EDGE=%u PULSE=%u,%u,%u,%u\n",
                phase, id, conf, filter, edges, low, high, pos, neg);
}

static bool syncDone() {
  for (int i = 0; i < 10000; ++i)
    if (!(REG_READ(UART_ID_REG(0)) & UART_UPDATE)) return true;
  return false;
}

static void probe(const char *trigger) {
  snapshot("BEFORE");
  Serial.println(trigger);
  for (unsigned i = 0; i < 32; ++i) {
    while (!Serial.available()) delay(1);
    if (Serial.read() != 0x55) {
      Serial.println("BAD RX");
      return;
    }
  }
  snapshot("AFTER");
  Serial.println("RECEIVED 32");
}

void setup() {
  Serial.begin(115200, SERIAL_8N1, 20, 21);
  delay(50);
  Serial.println("E1 HAL");
  auto *hw = UART_LL_GET_HW(0);
  uart_ll_set_autobaud_en(hw, false);
  uart_ll_set_autobaud_en(hw, true);
  probe("SEND HAL");
  Serial.println("E1 TRM");
  Serial.flush();
  REG_CLR_BIT(UART_ID_REG(0), UART_HIGH_SPEED);
  if (!syncDone()) {
    Serial.println("SYNC BUSY");
    return;
  }
  REG_WRITE(UART_RX_FILT_REG(0), UART_GLITCH_FILT_EN | 4);
  REG_CLR_BIT(UART_CONF0_REG(0), UART_AUTOBAUD_EN);
  REG_SET_BIT(UART_ID_REG(0), UART_UPDATE);
  if (!syncDone()) {
    snapshot("CLEAR_BUSY");
    return;
  }
  REG_SET_BIT(UART_CONF0_REG(0), UART_AUTOBAUD_EN);
  REG_SET_BIT(UART_ID_REG(0), UART_UPDATE);
  if (!syncDone()) {
    snapshot("SET_BUSY");
    return;
  }
  probe("SEND TRM");
  Serial.println("E1 END");
}

void loop() { delay(100); }
