# 供电候选复核 · 2026-12-14

[A0 基线](../rk3588-a0/README.md) · [实查结果](result.txt) · [两级计算](cascade.csv) · [输入哈希](inputs.sha256)

**结论**　暂不为 DDR 余量更换 PMIC。两条参考路径的 VDD_DDR_S0 名义容量均为 2.5 A，等于旧资料中该模块的独立参考峰值。还缺持续时间、并发工况、容差、限流阈值及热降额，无法确定目标板会否过载。VDD_DDR_S0 与颗粒 VDD2、VDDQ 分列。

|项目|双 RK806-2|RK806-1 加三路 RK860|工程影响|
|---|---|---|---|
|VDD_DDR_S0|从侧 DCDC10|BUCK5|用表 2-13 的 2.5 A 比较，两者名义差均为 0。不能取图 2-63 的 2.3 A 直接宣称有 0.2 A 余量|
|GPU 与 GPU_MEM|两个独立通道|合并到 DCDC1|共享通道要看同步电流，先核两项定义是否已包含彼此，再作合并|
|控制|两路 SPI2 片选|一路 SPI2 片选，另占 I²C0、I²C1 的 M2|单 PMIC 方案所查 22 个复用点无冲突。I²C0 的 BIG0、BIG1 为 0x42、0x43，I²C1 的 NPU 为 0x42，两个 0x42 不可直接合在同一总线|

依据为[指南 V1.0 镜像](https://dl.xkwy2018.com/downloads/RK3588/01_Official%20Release/01_Common%20Document/RK3588%20Hardware%20Design%20Guide-V1.0.pdf)图 2-60、2-63 与表 2-13、[厂商单 PMIC](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3588-rk806-single.dtsi)、[同提交 pinctrl](https://github.com/rockchip-linux/kernel/blob/77168c8d5ab82399f65a80e9f807b50ba37cf483/arch/arm64/boot/dts/rockchip/rk3588s-pinctrl.dtsi)及 [Linux v6.18 ROCK 5B 共用定义](https://github.com/torvalds/linux/blob/v6.18/arch/arm64/boot/dts/rockchip/rk3588-rock-5b-5bp-5t.dtsi)。软件显式声明不能证明实装版本或上电电压。

## 参考板供电路径

对照 [ROCK 5B 1.423](https://dl.radxa.com/rock5/5b/docs/hw/radxa_rock_5b_v1423_sch.pdf) 和 [1.45](https://dl.radxa.com/rock5/5b/docs/hw/radxa_rock_5b_v1450_schematic.pdf) 第 20、22、23 页。两版同源。原图目读与文字坐标相互核对，未从 PDF 提取铜连接。

- 图示 U90086 → 5.148 V 系统轨 → U90089 → 4.039 V → PMIC。软件把相关供电引用到 5 V，不能因此跳过第二级。此项只解释该参考板，双 PMIC EVB 的实际输入仍未核准。
- 根据 [MPS MP8759](https://www.monolithicpower.com/en/products/power-management/switching-converters-controllers/mp8759.html) 的标称 0.6 V 反馈和两组 47 kΩ / 6.2 kΩ、47 kΩ / 8.2 kΩ，按 0.6 × (1 + 上阻 / 下阻) 复算。仅考虑电阻各 ±1%，输出分别为 5.058–5.240 V、3.971–4.108 V。交换两只下阻时能检出错误。第二级输入低于图纸旁注的 5.5 V 下界，芯片参数页给出 4.5 V 最小输入。不能用芯片下界消除图纸疑点，仍要核对具体器件、使能、掉压和实际工作点。
- [15 组假设](cascade.csv)中，4 V 口功率包含下游损耗，5 V 支路额外负载接在级间阻抗之前，两个变换级效率各假设 90%。沿用 A0 恒功率高压根，核两级功率守恒。若 4 V 口 20 W 且无额外负载，标称分压下级间 30 mΩ 时第二级输入约 5.016 V，150 mΩ 时仅 4.389 V，跌出芯片输入范围，该行已失去稳压前提。25 W 加 5 V 侧另取 3 A 时第一级约 8.58 A，超出 8 A 连续值。24 W 时分压偏差可令电流从 5.94 A 上升至 6.04 A，跨过 L5002 图中 6 A 的文字标记。该标记不等于已知饱和电流。以上均为边界算例，不是目标工况。

## 反例与更正

Claude Code 的 modelUsage 仅列 claude-opus-5-5。评审输入为虚构分轨假设，SHA-256 为 `41e1f0f5001b7bc11ff9ef76f5219181b2f29369bbedeacc232fc080ad0f0dff`。空目录、无工具，项目及技能读取探针被拒绝。评审认可区分软件与图纸、峰值与持续额定。**接受**同时窗反例。模拟 1 ms 两个窗口，6 A 与 1 A 同时出现时共享 6.5 A 通道差 −0.5 A，错开时为 +0.5 A。此处只比较额定数值，实际瞬态结论未知。

[更正前原件和旧清单](A0-before.zip)只含本轮变动文件及旧哈希。旧 OE 函数把未采集的使能当成低、0.5 当成高，对非有限电压也可能误判。旧恢复检查未区分先前写入的内容和本次写入，介质为空字段也可能有条件成立。已改成在供电正常但使能未知时返回未知，保留供电本身能决定高阻的情形。恢复记录须写明本次写入、回读与独立启动。旧 8 个场景不变，新增 4 项及 48 种缺字段组合。[恢复复验](../rk3588-a0/recovery.txt) · [供电复验](../rk3588-a0/budget.txt)。未重跑无关 CAD。

复算时在本目录执行 `python3 -B check.py 资料目录`。两个 PDF 按清单分别命名 rock.pdf 和 rock145.pdf。单 PMIC 和 pinctrl 用上述瑞芯微固定提交，另外三个 ROCK 5B 软件文件取 Linux v6.18 同一路径。执行 `python3 -B cascade.py` 重算串级表。额定与反馈常数来自上述图纸和产品页，校验仅覆盖列出的节点。
