# PCB 验证资源库

[返回项目](../README.md) · [样本策略 ADR-0006](../docs/adr/0006-公开基准与留出复验.md) · [校验清单](SHA256SUMS) · [包内文件证据](inventory.txt)

2026-12-14 首批。按实际启用铜层降序。只读取原始 ZIP 的目录和设计数据，未运行下载内容、未导入云端、未改版或再发布。首批三块，另增两块 [RK3588 公开样本](RK3588.md)，后两包为本机从固定提交按原路径选取的文件合集。五块均有原理图和可量走线的原生 PCB。未取得与各自版次对应的独立实物验收数据。

|铜层|原始设计包|版次及 PCB 中的层表|建议用途与当前分工|
|---:|---|---|---|
|12|[Antmicro RDIMM DDR5 Tester（来源说明）](../publication/README.md)|2.2.0，KiCad 9，第 16 行起，F.Cu、In1–10.Cu、B.Cu|高层结构与换层模型边界样本，留作扩展。不作为正式目标板|
|10|[nzevh Barebones（来源说明）](../publication/README.md)|90c73e0c，KiCad 10，F.Cu、In1–8.Cu、B.Cu|在制主板，精确 RK3588。用于端点相符但布线未证实的反例，许可说明有冲突|
|6|[SuperPixelElectronics 核心板（来源说明）](../publication/README.md)|69064b64，Altium 与制造文件，GTL、GP1、G1、G2、GP2、GBL|RK3588 非商业研究。原生走线、钻孔与 Gerber 互证，作者有启动记录。CC BY-NC-SA 4.0|
|4|[Raspberry Pi CM4IO（来源说明）](../publication/README.md)|CM4IOv5，README 指 KiCad 6，第 8 行起，F.Cu、In1–2.Cu、B.Cu|跨文件版本一致性、规则迁移，留出复验。仅完成入库核验|
|2|[Raspberry Pi RP2040 Minimal（来源说明）](../publication/README.md)|R3-S1，KiCad 10，第 18 行起，F.Cu、B.Cu|候选流程基准，用于图板一致性和 R-03。未执行工程验收|

## 来源、权利边界与缺口

- **12 层**　[Antmicro (2026/12 查阅), 官方库固定提交](https://github.com/antmicro/rdimm-ddr5-tester/tree/85de45ca7921ddf26fcff6d561ce1719204d6ddd) · [原包](https://codeload.github.com/antmicro/rdimm-ddr5-tester/zip/85de45ca7921ddf26fcff6d561ce1719204d6ddd)。包内 LICENSE 为 Apache-2.0。实验平台，README 配图与板版需另核。缺本次可复算的整组延迟预算、提取与实测对照，不能从层表确认时序。
- **10、6 层**　[原作者链接、许可与板版证据](RK3588.md) · [逐网结果](rk3588-copper.txt) · [DQ4、DQ5 换层与回流](RK3588回流.md) · [六层板位号对照（来源说明）](../publication/README.md)。这两块已用于研究，不能再列为独立留出样本。
- **4 层**　[Raspberry Pi (2025/10), CM4IO 设计入口](https://pip.raspberrypi.com/categories/1210-design-files) · [原包](https://pip-assets.raspberrypi.com/categories/1210-design-files/documents/RP-008173-DS-1-CM4IO-KiCAD.zip)。包含 Gerber 和钻孔。README.TXT 说明部分 3D 模型须另取、部分为近似，厂商条款分别适用。未在本包核实统一的设计再分发许可，仅限本地评估，复用前另核。未证明导出物与源板同版。
- **2 层**　[Raspberry Pi (2026/07), RP2040 的 Minimal-KiCAD](https://pip.raspberrypi.com/categories/814-rp2040) · [原包](https://pip-assets.raspberrypi.com/categories/814-rp2040/documents/RP-008296-DS-2-Minimal-KiCAD.zip)。包内 LICENSE.txt 为 MIT，含免责声明，保留版权及许可。此为最小参考设计，不能当作 Pico 生产原件。包中未见制板包或上电记录。

## 怎么复查及追加

在本目录执行 `shasum -a 256 -c SHA256SUMS`。先核来源、授权、版次、ZIP CRC，首批按 [inventory.txt](inventory.txt)、新增两包按 [RK3588](RK3588.md) 定位包内 PCB 和原理图。在 PCB 顶层 layers 表只数启用的铜层名，复核 setup 的 stackup 内实际 copper 层序，二者不符就隔离待查。不能用层编号最大值、走线出现层数或宣传数字代替。

新样本保留原包、来源、版本与哈希，标明“仅原理图 / 可量布局布线 / 有同版实测”以及材料缺口。按验证命题登记开发、回归、留出角色。只在锁定判据后检查留出板目标数据。私有板不放进此公开资料目录。若使用中形成争议，用[讨论短表](../docs/讨论记录.md)留痕。
