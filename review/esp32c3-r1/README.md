# ESP32-C3-MINI-1-N4X · R1 整板设计评审

**评审结论待定，整板数字验收未通过。** 首版已进入主分支。本包把评审输入固定在 [1ec1e4e](https://github.com/Albertsun6/AIPCB/tree/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1)。本次变更只增加评审资料和清单。电气候选没有装入 R1，不应据此下单、接线或上电。

[从首版引入前到冻结版的完整比较](https://github.com/Albertsun6/AIPCB/compare/61ad0a95bd1d4275252f53afec41fb3cd6c9cda9...1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1)包含其他项目文件。可筛选 design/esp32c3-r1/，或查看[首次整板提交](https://github.com/Albertsun6/AIPCB/commit/6c512e50883fd95edf437ea92d48d4611ad1353e)与[按键、串阻和焊盘修订](https://github.com/Albertsun6/AIPCB/commit/5d64a1b95edcfe6cfa91860db55b3c5454227b07)。大型文件在网页上可能折叠，可用下方 Git 命令取得逐文件差异。

## 从元件面核对

![R1 元件面装配图，板载天线在上方，左侧为电源，右侧为调试串口](assembly.png)

外形 48 × 41 mm，模组天线伸出上边缘。右上方 J2 的 RX、TX 以外接桥命名。J2.2 接桥 RX，J2.3 接桥 TX，J2.1 只接桥端 3.3 V，J2.4 共地。左上 D1 由 GPIO3 驱动。左下 SW1 复位、右下 SW2 拉低 GPIO9。两个按键内部短接方向与装配旋转需要一并审查。

## 逐层布线

四层全部从元件面向下看，底层未作装配镜像。点击图像可放大。铜色只表示所在层。以源板、Gerber、钻孔和网络对照作几何判断。

|L1 · F.Cu · 信号、焊盘与局部电源|L2 · In1.Cu · GND 参考平面|
|---|---|
|![顶层信号与模组焊盘](copper-1.png)|![内层地平面](copper-2.png)|
|**L3 · In2.Cu · V33 电源平面**|**L4 · B.Cu · GND 铺铜与少量信号**|
|![内层三点三伏电源](copper-3.png)|![底面地铜与信号线](copper-4.png)|

## 请求逐项评审

|项目|建议复核的具体问题|冻结版证据与结论|
|---|---|---|
|天线与模组|61 个焊盘、EP 倒角、天线起点和板边是否在同一基准？将铣边和贴装公差叠加后仍有净空吗？|[独立回读](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/reports/readback.txt)名义重叠为零，但净间隔只有 0.020 mm。0.10 mm 内移反例被检出。尚无公差及射频结论。|
|电源与热|J1 下限、U2 压差、负载阶跃、散热焊盘与关断反向电流能否同时满足？|[R1 电气记录](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/reports/electrical.txt)与 [E1 电气复算](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-e1/README.md)。有效电容、ESR、实际热阻和瞬态仍缺保证。|
|冷启和手动恢复|SW1、SW2 的时序能否覆盖慢升和瞬断？应用损坏时，实际按键绑带能否同步并恢复？|[启动证据](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/evidence.md)及[外设对照](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-e1/uart.md)。冻结版目标模拟组未达到 20/20。0x2 专用模式仅为对照。RC 在 30 ms 慢升下提前释放，监控候选没有装上 R1。|
|串口和掉电|U3 必须是 ISO6721RB 方向。VBR 消失时，TX 是否仍被驱动？|[原理图](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/assembly/schematic.pdf)和[端口计算](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-e1/report.txt)。虚拟命令有响应，实桥带载、断电注入、热插拔未放行。|
|铜与生产资料|检查四层连通、开窗、孔位、元件方向及板层约定。|[ERC](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/reports/erc.txt)、[DRC](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/reports/drc.json)、[制造回读](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/reports/readback.txt)支持名义图板一致。25 件、20 个贴片、22 个器件孔和 37 个过孔。工厂能力与实装另验。|

请按位号、网络或波形留下可复验的异议，标注工况、预期结果和实际读数。合入资料包不会改变任何验收状态。

## 固定版本入口

- [KiCad 原理图](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/cad/c3.kicad_sch) · [PCB](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/cad/c3.kicad_pcb) · [项目与本地库](https://github.com/Albertsun6/AIPCB/tree/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/cad) · [XML 网表](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/cad/c3.xml)
- [BOM](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/bom.csv) · [装配说明](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/assembly/README.md) · [装配 PDF](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/assembly/assembly.pdf) · [四层铜 PDF](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/assembly/copper.pdf)
- [Gerber 与制板数据](https://github.com/Albertsun6/AIPCB/tree/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/fab) · [钻孔](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/fab/c3.drl) · [贴片坐标](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/assembly/smt.csv) · [全件坐标](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/assembly/all.csv)
- [测试固件及构建](https://github.com/Albertsun6/AIPCB/tree/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/firmware) · [版本与复跑](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/replay.md) · [102 项校验清单](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/SHA256SUMS) · [原始资料索引](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/sources.csv)

## 审查输入复现

在仓库根目录核验。输出目录仅包含预览，不能用于制板。铜层依 [R1 导出顺序](https://github.com/Albertsun6/AIPCB/blob/1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1/design/esp32c3-r1/export.sh)，从归档 PDF 第 1～4 页直接渲染。装配预览从同版 PCB 用 KiCad CLI 10.0.8 重新导出黑白 PDF，增强白底上丝印的可读性。Poppler pdftoppm 26.12.0 仅裁去纸张白边。原始源文件及 PDF 均未改动。

```sh
git diff 61ad0a95bd1d4275252f53afec41fb3cd6c9cda9 1ec1e4e31622f075d1f9e5cc238c974dd4a77ff1 -- design/esp32c3-r1/
shasum -a 256 -c SHA256SUMS
cd design/esp32c3-r1
shasum -a 256 -c SHA256SUMS
out=$(mktemp -d)
kicad-cli pcb export pdf --mode-single --scale 0 --no-property-popups --exclude-value --black-and-white -l F.Fab,F.Silkscreen,Edge.Cuts -o "$out/asm.pdf" cad/c3.kicad_pcb
pdftoppm -singlefile -png -scale-to 2900 -x 530 -y 150 -W 1840 -H 1760 "$out/asm.pdf" "$out/assembly"
pdftoppm -png -scale-to 2900 -x 530 -y 335 -W 1840 -H 1580 assembly/copper.pdf "$out/copper"
```
