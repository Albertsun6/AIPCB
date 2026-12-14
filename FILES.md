# 各版制品与记录

[双环任务](看板.md) · [阶段判据](GOAL-ESP32-C3.md) · [R1 工程](design/esp32c3-r1/README.md) · [旧板暂停](RK3588-总纲.md) · [验证记录](docs/验证记录.md) · [设计决策](docs/adr/README.md) · [规范与反例](docs/规则与反例.md) · [方法论](docs/行业与复用.md) · [经验待审](docs/讨论记录.md) · [各版文件](FILES.md) · [公开范围](publication/README.md) · [变更与 PR](https://github.com/Albertsun6/AIPCB/pulls) · [自动检查](https://github.com/Albertsun6/AIPCB/actions)

整板 BOM、Gerber、钻孔、贴装与装配包尚未交付。试验板文件不适用于目标板。版本以 Git 提交与 [SHA-256 清单](SHA256SUMS) 为准。

## .agents

- [.agents/skills/pcb-discussion-evolve/SKILL.md](.agents/skills/pcb-discussion-evolve/SKILL.md)

## .github

- [.github/workflows/verify.yml](.github/workflows/verify.yml)

## 总览

- [01-方案排名.md](01-%E6%96%B9%E6%A1%88%E6%8E%92%E5%90%8D.md)
- [02-atopile实测.md](02-atopile%E5%AE%9E%E6%B5%8B.md)
- [GOAL-ESP32-C3.md](GOAL-ESP32-C3.md)
- [GOAL-phase1.md](GOAL-phase1.md)
- [README.md](README.md)
- [RK3588-总纲.md](RK3588-%E6%80%BB%E7%BA%B2.md)
- [RK3588-看板.md](RK3588-%E7%9C%8B%E6%9D%BF.md)

## boards

- [boards/README.md](boards/README.md)
- [boards/RK3588.md](boards/RK3588.md)
- [boards/RK3588回流.md](boards/RK3588%E5%9B%9E%E6%B5%81.md)
- [boards/SHA256SUMS](boards/SHA256SUMS)
- [boards/inventory.txt](boards/inventory.txt)
- [boards/rk3588-balls.csv](boards/rk3588-balls.csv)
- [boards/rk3588-balls.txt](boards/rk3588-balls.txt)
- [boards/rk3588-copper.txt](boards/rk3588-copper.txt)
- [boards/rk3588-return.txt](boards/rk3588-return.txt)

## dashboard

- [dashboard/README.md](dashboard/README.md)
- [dashboard/index.html](dashboard/index.html)
- [dashboard/serve.py](dashboard/serve.py)

## design/esp32c3-r1

- [design/esp32c3-r1/README.md](design/esp32c3-r1/README.md)
- [design/esp32c3-r1/firmware/platformio.ini](design/esp32c3-r1/firmware/platformio.ini)
- [design/esp32c3-r1/firmware/src/main.cpp](design/esp32c3-r1/firmware/src/main.cpp)
- [design/esp32c3-r1/firmware/src/protocol.h](design/esp32c3-r1/firmware/src/protocol.h)

## design/power-review

- [design/power-review/A0-before.zip](design/power-review/A0-before.zip)
- [design/power-review/README.md](design/power-review/README.md)
- [design/power-review/SHA256SUMS](design/power-review/SHA256SUMS)
- [design/power-review/cascade.csv](design/power-review/cascade.csv)
- [design/power-review/cascade.py](design/power-review/cascade.py)
- [design/power-review/check.py](design/power-review/check.py)
- [design/power-review/dual/SHA256SUMS](design/power-review/dual/SHA256SUMS)
- [design/power-review/dual/check_phy.py](design/power-review/dual/check_phy.py)
- [design/power-review/dual/check_power.py](design/power-review/dual/check_power.py)
- [design/power-review/dual/connections.csv](design/power-review/dual/connections.csv)
- [design/power-review/dual/domains.csv](design/power-review/dual/domains.csv)
- [design/power-review/dual/driver.sha256](design/power-review/dual/driver.sha256)
- [design/power-review/dual/phy-check.txt](design/power-review/dual/phy-check.txt)
- [design/power-review/dual/phy/P0.kicad_sym](design/power-review/dual/phy/P0.kicad_sym)
- [design/power-review/dual/phy/erc.txt](design/power-review/dual/phy/erc.txt)
- [design/power-review/dual/phy/phy.kicad_pro](design/power-review/dual/phy/phy.kicad_pro)
- [design/power-review/dual/phy/phy.kicad_sch](design/power-review/dual/phy/phy.kicad_sch)
- [design/power-review/dual/phy/phy.pdf](design/power-review/dual/phy/phy.pdf)
- [design/power-review/dual/phy/sym-lib-table](design/power-review/dual/phy/sym-lib-table)
- [design/power-review/dual/power-check.txt](design/power-review/dual/power-check.txt)
- [design/power-review/dual/sleep-check.txt](design/power-review/dual/sleep-check.txt)
- [design/power-review/dual/sleep_check.py](design/power-review/dual/sleep_check.py)
- [design/power-review/dual/topology.csv](design/power-review/dual/topology.csv)
- [design/power-review/inputs.sha256](design/power-review/inputs.sha256)
- [design/power-review/result.txt](design/power-review/result.txt)

## design/rk3588-a0

- [design/rk3588-a0/README.md](design/rk3588-a0/README.md)
- [design/rk3588-a0/SHA256SUMS](design/rk3588-a0/SHA256SUMS)
- [design/rk3588-a0/bench.csv](design/rk3588-a0/bench.csv)
- [design/rk3588-a0/budget.py](design/rk3588-a0/budget.py)
- [design/rk3588-a0/budget.txt](design/rk3588-a0/budget.txt)
- [design/rk3588-a0/cell.txt](design/rk3588-a0/cell.txt)
- [design/rk3588-a0/check_cell.py](design/rk3588-a0/check_cell.py)
- [design/rk3588-a0/evidence.py](design/rk3588-a0/evidence.py)
- [design/rk3588-a0/evidence.txt](design/rk3588-a0/evidence.txt)
- [design/rk3588-a0/geometry.py](design/rk3588-a0/geometry.py)
- [design/rk3588-a0/geometry.txt](design/rk3588-a0/geometry.txt)
- [design/rk3588-a0/inputs.sha256](design/rk3588-a0/inputs.sha256)
- [design/rk3588-a0/mux.py](design/rk3588-a0/mux.py)
- [design/rk3588-a0/mux.txt](design/rk3588-a0/mux.txt)
- [design/rk3588-a0/parts.csv](design/rk3588-a0/parts.csv)
- [design/rk3588-a0/rails.csv](design/rk3588-a0/rails.csv)
- [design/rk3588-a0/rails.py](design/rk3588-a0/rails.py)
- [design/rk3588-a0/recovery.csv](design/rk3588-a0/recovery.csv)
- [design/rk3588-a0/recovery.py](design/rk3588-a0/recovery.py)
- [design/rk3588-a0/recovery.txt](design/rk3588-a0/recovery.txt)
- [design/rk3588-a0/sequence.csv](design/rk3588-a0/sequence.csv)
- [design/rk3588-a0/sequence.py](design/rk3588-a0/sequence.py)
- [design/rk3588-a0/sequence.txt](design/rk3588-a0/sequence.txt)
- [design/rk3588-a0/uart/A0.kicad_sym](design/rk3588-a0/uart/A0.kicad_sym)
- [design/rk3588-a0/uart/A0.pretty/C0603.kicad_mod](design/rk3588-a0/uart/A0.pretty/C0603.kicad_mod)
- [design/rk3588-a0/uart/A0.pretty/DCU8.kicad_mod](design/rk3588-a0/uart/A0.pretty/DCU8.kicad_mod)
- [design/rk3588-a0/uart/A0.pretty/Probe.kicad_mod](design/rk3588-a0/uart/A0.pretty/Probe.kicad_mod)
- [design/rk3588-a0/uart/A0.pretty/R0603.kicad_mod](design/rk3588-a0/uart/A0.pretty/R0603.kicad_mod)
- [design/rk3588-a0/uart/copper.svg](design/rk3588-a0/uart/copper.svg)
- [design/rk3588-a0/uart/drc.txt](design/rk3588-a0/uart/drc.txt)
- [design/rk3588-a0/uart/erc.txt](design/rk3588-a0/uart/erc.txt)
- [design/rk3588-a0/uart/fp-lib-table](design/rk3588-a0/uart/fp-lib-table)
- [design/rk3588-a0/uart/layout.pdf](design/rk3588-a0/uart/layout.pdf)
- [design/rk3588-a0/uart/sym-lib-table](design/rk3588-a0/uart/sym-lib-table)
- [design/rk3588-a0/uart/uart.kicad_pcb](design/rk3588-a0/uart/uart.kicad_pcb)
- [design/rk3588-a0/uart/uart.kicad_pro](design/rk3588-a0/uart/uart.kicad_pro)
- [design/rk3588-a0/uart/uart.kicad_sch](design/rk3588-a0/uart/uart.kicad_sch)
- [design/rk3588-a0/uart/uart.pdf](design/rk3588-a0/uart/uart.pdf)

## design/rk3588-b1

- [design/rk3588-b1/README.md](design/rk3588-b1/README.md)
- [design/rk3588-b1/boot/inputs.csv](design/rk3588-b1/boot/inputs.csv)
- [design/rk3588-b1/boot/result.txt](design/rk3588-b1/boot/result.txt)
- [design/rk3588-b1/boot/settings.txt](design/rk3588-b1/boot/settings.txt)
- [design/rk3588-b1/boot/verify.py](design/rk3588-b1/boot/verify.py)

## design/uart-a1

- [design/uart-a1/README.md](design/uart-a1/README.md)
- [design/uart-a1/SHA256SUMS](design/uart-a1/SHA256SUMS)
- [design/uart-a1/result.txt](design/uart-a1/result.txt)
- [design/uart-a1/uart/A0.kicad_sym](design/uart-a1/uart/A0.kicad_sym)
- [design/uart-a1/uart/A0.pretty/C0603.kicad_mod](design/uart-a1/uart/A0.pretty/C0603.kicad_mod)
- [design/uart-a1/uart/A0.pretty/DCU8.kicad_mod](design/uart-a1/uart/A0.pretty/DCU8.kicad_mod)
- [design/uart-a1/uart/A0.pretty/Probe.kicad_mod](design/uart-a1/uart/A0.pretty/Probe.kicad_mod)
- [design/uart-a1/uart/A0.pretty/R0603.kicad_mod](design/uart-a1/uart/A0.pretty/R0603.kicad_mod)
- [design/uart-a1/uart/copper.svg](design/uart-a1/uart/copper.svg)
- [design/uart-a1/uart/drc.txt](design/uart-a1/uart/drc.txt)
- [design/uart-a1/uart/erc.txt](design/uart-a1/uart/erc.txt)
- [design/uart-a1/uart/fp-lib-table](design/uart-a1/uart/fp-lib-table)
- [design/uart-a1/uart/layout.pdf](design/uart-a1/uart/layout.pdf)
- [design/uart-a1/uart/sym-lib-table](design/uart-a1/uart/sym-lib-table)
- [design/uart-a1/uart/uart.kicad_pcb](design/uart-a1/uart/uart.kicad_pcb)
- [design/uart-a1/uart/uart.kicad_pro](design/uart-a1/uart/uart.kicad_pro)
- [design/uart-a1/uart/uart.kicad_sch](design/uart-a1/uart/uart.kicad_sch)
- [design/uart-a1/uart/uart.pdf](design/uart-a1/uart/uart.pdf)
- [design/uart-a1/verify.py](design/uart-a1/verify.py)

## design/uart-join

- [design/uart-join/S0.kicad_sym](design/uart-join/S0.kicad_sym)
- [design/uart-join/SHA256SUMS](design/uart-join/SHA256SUMS)
- [design/uart-join/check.py](design/uart-join/check.py)
- [design/uart-join/erc.txt](design/uart-join/erc.txt)
- [design/uart-join/interfaces.csv](design/uart-join/interfaces.csv)
- [design/uart-join/result.txt](design/uart-join/result.txt)
- [design/uart-join/series.kicad_pro](design/uart-join/series.kicad_pro)
- [design/uart-join/series.kicad_sch](design/uart-join/series.kicad_sch)
- [design/uart-join/series.pdf](design/uart-join/series.pdf)
- [design/uart-join/sym-lib-table](design/uart-join/sym-lib-table)
- [design/uart-join/transitions.py](design/uart-join/transitions.py)
- [design/uart-join/transitions.sha256](design/uart-join/transitions.sha256)
- [design/uart-join/transitions.txt](design/uart-join/transitions.txt)

## docs

- [docs/RK3588可行性.md](docs/RK3588%E5%8F%AF%E8%A1%8C%E6%80%A7.md)
- [docs/RK3588最小系统核心板.md](docs/RK3588%E6%9C%80%E5%B0%8F%E7%B3%BB%E7%BB%9F%E6%A0%B8%E5%BF%83%E6%9D%BF.md)
- [docs/adr/0001-分项验收与修复边界.md](docs/adr/0001-%E5%88%86%E9%A1%B9%E9%AA%8C%E6%94%B6%E4%B8%8E%E4%BF%AE%E5%A4%8D%E8%BE%B9%E7%95%8C.md)
- [docs/adr/0002-工程目标与阶段边界.md](docs/adr/0002-%E5%B7%A5%E7%A8%8B%E7%9B%AE%E6%A0%87%E4%B8%8E%E9%98%B6%E6%AE%B5%E8%BE%B9%E7%95%8C.md)
- [docs/adr/0003-工具复用与自研边界.md](docs/adr/0003-%E5%B7%A5%E5%85%B7%E5%A4%8D%E7%94%A8%E4%B8%8E%E8%87%AA%E7%A0%94%E8%BE%B9%E7%95%8C.md)
- [docs/adr/0004-双环学习与经验裁决.md](docs/adr/0004-%E5%8F%8C%E7%8E%AF%E5%AD%A6%E4%B9%A0%E4%B8%8E%E7%BB%8F%E9%AA%8C%E8%A3%81%E5%86%B3.md)
- [docs/adr/0005-量产板反向学习与资料边界.md](docs/adr/0005-%E9%87%8F%E4%BA%A7%E6%9D%BF%E5%8F%8D%E5%90%91%E5%AD%A6%E4%B9%A0%E4%B8%8E%E8%B5%84%E6%96%99%E8%BE%B9%E7%95%8C.md)
- [docs/adr/0006-公开基准与留出复验.md](docs/adr/0006-%E5%85%AC%E5%BC%80%E5%9F%BA%E5%87%86%E4%B8%8E%E7%95%99%E5%87%BA%E5%A4%8D%E9%AA%8C.md)
- [docs/adr/0007-异构评审与可证伪验证.md](docs/adr/0007-%E5%BC%82%E6%9E%84%E8%AF%84%E5%AE%A1%E4%B8%8E%E5%8F%AF%E8%AF%81%E4%BC%AA%E9%AA%8C%E8%AF%81.md)
- [docs/adr/0008-正式目标板由用户指定.md](docs/adr/0008-%E6%AD%A3%E5%BC%8F%E7%9B%AE%E6%A0%87%E6%9D%BF%E7%94%B1%E7%94%A8%E6%88%B7%E6%8C%87%E5%AE%9A.md)
- [docs/adr/0009-首板锁定RK3588.md](docs/adr/0009-%E9%A6%96%E6%9D%BF%E9%94%81%E5%AE%9ARK3588.md)
- [docs/adr/0010-工程协作与推理强度.md](docs/adr/0010-%E5%B7%A5%E7%A8%8B%E5%8D%8F%E4%BD%9C%E4%B8%8E%E6%8E%A8%E7%90%86%E5%BC%BA%E5%BA%A6.md)
- [docs/adr/0011-真实进度与右侧看板.md](docs/adr/0011-%E7%9C%9F%E5%AE%9E%E8%BF%9B%E5%BA%A6%E4%B8%8E%E5%8F%B3%E4%BE%A7%E7%9C%8B%E6%9D%BF.md)
- [docs/adr/0012-RK3588分级验证.md](docs/adr/0012-RK3588%E5%88%86%E7%BA%A7%E9%AA%8C%E8%AF%81.md)
- [docs/adr/0013-闭环优先.md](docs/adr/0013-%E9%97%AD%E7%8E%AF%E4%BC%98%E5%85%88.md)
- [docs/adr/0014-随做随记与集中待审.md](docs/adr/0014-%E9%9A%8F%E5%81%9A%E9%9A%8F%E8%AE%B0%E4%B8%8E%E9%9B%86%E4%B8%AD%E5%BE%85%E5%AE%A1.md)
- [docs/adr/0015-首版运行范围与工程委托.md](docs/adr/0015-%E9%A6%96%E7%89%88%E8%BF%90%E8%A1%8C%E8%8C%83%E5%9B%B4%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%A7%94%E6%89%98.md)
- [docs/adr/0016-首阶段整板数字交付.md](docs/adr/0016-%E9%A6%96%E9%98%B6%E6%AE%B5%E6%95%B4%E6%9D%BF%E6%95%B0%E5%AD%97%E4%BA%A4%E4%BB%98.md)
- [docs/adr/0017-公开交付与资料边界.md](docs/adr/0017-%E5%85%AC%E5%BC%80%E4%BA%A4%E4%BB%98%E4%B8%8E%E8%B5%84%E6%96%99%E8%BE%B9%E7%95%8C.md)
- [docs/adr/0018-首板改用ESP32-C3模组.md](docs/adr/0018-%E9%A6%96%E6%9D%BF%E6%94%B9%E7%94%A8ESP32-C3%E6%A8%A1%E7%BB%84.md)
- [docs/adr/README.md](docs/adr/README.md)
- [docs/adr/模板.md](docs/adr/%E6%A8%A1%E6%9D%BF.md)
- [docs/行业与复用.md](docs/%E8%A1%8C%E4%B8%9A%E4%B8%8E%E5%A4%8D%E7%94%A8.md)
- [docs/规则与反例.md](docs/%E8%A7%84%E5%88%99%E4%B8%8E%E5%8F%8D%E4%BE%8B.md)
- [docs/讨论记录.md](docs/%E8%AE%A8%E8%AE%BA%E8%AE%B0%E5%BD%95.md)
- [docs/需求与验收.md](docs/%E9%9C%80%E6%B1%82%E4%B8%8E%E9%AA%8C%E6%94%B6.md)
- [docs/验证记录.md](docs/%E9%AA%8C%E8%AF%81%E8%AE%B0%E5%BD%95.md)

## publication

- [publication/README.md](publication/README.md)
- [publication/check.py](publication/check.py)

## research

- [research/audit_rk3588_copper.py](research/audit_rk3588_copper.py)
- [research/check_ddr_projection.py](research/check_ddr_projection.py)
- [research/check_rk3588_balls.py](research/check_rk3588_balls.py)
- [research/check_rk3588_byte.py](research/check_rk3588_byte.py)
- [research/check_rk3588_interfaces.py](research/check_rk3588_interfaces.py)
- [research/check_rk3588_paths.py](research/check_rk3588_paths.py)
- [research/check_rk3588_startup.py](research/check_rk3588_startup.py)
- [research/ddr-projection.txt](research/ddr-projection.txt)
- [research/plot_rk3588_return.py](research/plot_rk3588_return.py)
- [research/pretrial.sha256](research/pretrial.sha256)
- [research/review.swift](research/review.swift)
- [research/review.txt](research/review.txt)
- [research/rk3588-balls.sha256](research/rk3588-balls.sha256)
- [research/rk3588-byte-result.txt](research/rk3588-byte-result.txt)
- [research/rk3588-interfaces.csv](research/rk3588-interfaces.csv)
- [research/rk3588-interfaces.txt](research/rk3588-interfaces.txt)
- [research/rk3588-paths.txt](research/rk3588-paths.txt)
- [research/rk3588-startup.txt](research/rk3588-startup.txt)
- [research/rk3588_parts.py](research/rk3588_parts.py)
- [research/rk3588_return.py](research/rk3588_return.py)
- [research/score.py](research/score.py)
- [research/scores.txt](research/scores.txt)

## trial

- [trial/audit_run.py](trial/audit_run.py)
- [trial/check_reference.py](trial/check_reference.py)
- [trial/checksums.sha256](trial/checksums.sha256)
- [trial/deliverables/assembly_placement.csv](trial/deliverables/assembly_placement.csv)
- [trial/deliverables/default.bom.csv](trial/deliverables/default.bom.csv)
- [trial/deliverables/default.cam_signoff.json](trial/deliverables/default.cam_signoff.json)
- [trial/deliverables/default.cpl.csv](trial/deliverables/default.cpl.csv)
- [trial/deliverables/default.layout_rules.json](trial/deliverables/default.layout_rules.json)
- [trial/deliverables/default.manufacturing.json](trial/deliverables/default.manufacturing.json)
- [trial/deliverables/default.processes.json](trial/deliverables/default.processes.json)
- [trial/deliverables/main.ato](trial/deliverables/main.ato)
- [trial/deliverables/netlist_pads.csv](trial/deliverables/netlist_pads.csv)
- [trial/prompt.txt](trial/prompt.txt)
- [trial/reference-audit.txt](trial/reference-audit.txt)
- [trial/run-audit.txt](trial/run-audit.txt)

## 总览

- [看板.md](%E7%9C%8B%E6%9D%BF.md)
