# atopile 单板实测

**结论：本板从一次文字提交自动完成了摆放、走线并导出制造包。** 从点 Build it 到返回结果约 10 分 20 秒。只试了排名第一的 atopile，未切换工具、未付费、未下单、未发布。账号登录与人机验证需要人工参与，设计期间未手工修板。没有制造和通电，不能认定可直接量产。

## 最终交付及核验

|项目|最终记录|证据边界|
|---|---|---|
|布局布线|50 × 32 mm，双层，4 件、4 网、10 焊盘，6/6 连接，未连 0|首轮与最终坐标、原生布线记录和 CAM 一致|
|PCB DRC|0 错误，0 警告，报告未决项 0，工具回复无排除|在编辑器重跑并核对[规则文件](trial/deliverables/default.layout_rules.json)|
|电气构建检查|0 错误、2 警告，未豁免|按工具最终回复，缺工作环境与器件功耗，未做热仿真。未取得独立 ERC 报告|
|制造数据检查|0 开路、0 短路、0 缺铜，2 个铜层和 2 个钻孔文件|核对[原生 CAM 报告](trial/deliverables/default.cam_signoff.json)，并检查归档完整性、坐标及位号，未做第三方 DFM|

[完整可编辑工程（来源说明）](publication/README.md)含 ato 电路源码与原生 .pcb.hl 布局，没有另存 KiCad 工程。三份快照均剔除 .git 元数据，保留原始设计和报告。[制造文件目录](trial/deliverables/)含 [Gerber 与钻孔（来源说明）](publication/README.md)、[ODB++（来源说明）](publication/README.md)、[BOM](trial/deliverables/default.bom.csv)、[贴片坐标](trial/deliverables/default.cpl.csv)、[装配标注](trial/deliverables/assembly_placement.csv)、[网表与焊盘](trial/deliverables/netlist_pads.csv)。[本地复核结果](trial/run-audit.txt)可追溯到三次快照。

**制造前待核实**　工具将 10.3 mm 间距的电阻库封装改成 7.62 mm，应复查实物弯脚空间。通用坐标表含全部器件，仅 BT1 贴片，另三件为通孔。BOM 中 BT1 封装栏为短横线，应按 Keystone 1058 核实极性和装入空间。工具估计的约 11 mA 按理想电池计算，未验证带载压降和实际亮度。一次小板的结果不推及高密度或高速板。

## 测试对象与隔离

先完成[对比报告](01-方案排名.md)并保存[校验值](research/pretrial.sha256)，再选择 [Ziegen-EE / KiCad-LED-Key](https://github.com/Ziegen-EE/KiCad-LED-Key/tree/2dcdb8e72065eb6cd8a07c45829a6733ef5a8b55)（MIT）。保留原始 [KiCad 9 原理图（来源说明）](publication/README.md)、[PCB（来源说明）](publication/README.md)、[BOM（来源说明）](publication/README.md) 和 [制板包（来源说明）](publication/README.md)。原仓库未带 .kicad_pro。

2026-12-13 香港时间。在空白测试环境运行。在空白工作区 Start → Build it 提交[完整英文需求](trial/prompt.txt)。只测试 atopile，没上传原板，没提供坐标或走线。自行指定不超过 60 × 35 mm 的矩形双层板，原板的异形外轮廓和装饰不作比对。测试限定四个电气器件和基本拓扑，属于有器件约束的自然语言生成，无法验证无约束选型。

## 本地独立核查原始样例

[脚本](trial/check_reference.py)及[输出](trial/reference-audit.txt)用 Python 3 和 pdftotext 复算，执行 `python3 trial/check_reference.py`。只读公开原件，反例在内存中执行。

* 4 个电气器件、10 个物理焊盘、4 组网络。电池正极接开关，开关另一端接电阻，电阻接 LED 阳极，阴极回电池负极。按焊盘中心与正面铜线的端点图检查，四组均相通。12 个 segment 外还有 1 个带网络的 F.Cu 图元 gr_line，漏算会误报阴极断线。逐条移除 13 个图元，13 次均检出断路。移除全部铜线后四网均断。仅是该板的连通性检查，未覆盖跨网短路、间距、规则或生产公差，未运行原板 ERC/DRC。
* 原 BOM 的 [WP56BID 数据手册](https://kingbrightusa.com/images/catalog/SPEC/WP56BID.pdf)标注内置闪烁电路和 3.5–14 V，单节 [CR2032 标称 3 V](https://energy.panasonic.com/dam/common/content/business/pdf/en/datasheet/lithium/CR2032_Datasheet_EN_240701.pdf)。原组合超出 LED 保证范围。测试增加了按住常亮的明确要求，允许同封装替换，提示了应查型号，但没有告诉 Agent 冲突的答案。不能将该项当成盲测发现缺陷。
* ODB++ 正面铜层的 10 个焊盘中心都对应源板。Gerber 两个 R1 焊盘相对源板各偏移约 0.524 mm，8 个镀通孔坐标与其同包 Gerber 一致。这说明导出物版本不一致，不能混用，未证明原 Gerber 包自身无法制造。

## 首次构建，仍在自动设计中的中间结果

工程名 cr2032-button-led。一次 Build it 后约两分钟，界面状态从 Not built 到 Built，出现 Layouts/default。下载[首次构建快照（来源说明）](publication/README.md)。其中 src/main.ato 选择 50 × 32 mm 双层板、Keystone 1058、B3F-1000、100 Ω 电阻与 [WP7113ID 常亮红灯](https://www.kingbrightusa.com/images/catalog/SPEC/WP7113ID.pdf)，源码注释正确指出原 LED 的闪烁和电压限制。起始 .ato/reports/default/default/default.connectivity.json 有 4 个器件、4 网。器件库编号与原板不同，比较按电气功能而非直接比较脚号。

第一次构建的 .ato/agent/output/pcb_inspect-99aedf40.txt 中 missing_connections 为 6，分布为 GND 1、LED_A 1、VBAT 2、VSW 2，仅见 pad 操作。约第 3 分钟在同一工程手动点一次 Checks → Run checks，四个网络均有 No opens 失败行，另有 Edge clearance、Body overhang、IPC clearance 提示。检查未手工改动设计。这证伪了“Built 就等于已布通”。中间结果不能代替最终 DRC。

## 自动摆放、布线与修正

约第 6 分钟板边失败项消失，仍有四组开路。约第 8 分钟，[已布线快照（来源说明）](publication/README.md)中 .ato/agent/output/pcb_route-78161f72.txt 显示 6/6，remaining 0，路由阶段增加 11 条 track、0 个过孔，之后路由器还做了整理。因此 11 不是最终 Gerber 线段数。四个器件的放置坐标相对首轮全部改变。以板中心为原点，电池座 (0,6.5)、按钮 (−17,−10)、LED (12,−10)、电阻 (−3,−10) mm。各器件在四个网络中的分组与原板一致。没有手工摆放、拉线、输入坐标、补发设计要求或改文件。

此时原生布局报告 .ato/reports/default/default.layout_rules.json 显示 fabrication、physics 和 validator 已通过，但 design 仍有 1 项 IPC clearance 未判定，原因是 LED_A 电压关系不全。约 8 分 35 秒新构建后再次手动运行只读 Checks，显示 No problems found。人工核对采用不同时点的下载文件和当前板上的检查按钮，不把浏览器的历史结果当成当前结果。

[解析脚本](trial/audit_run.py)及[输出](trial/run-audit.txt)可用 `python3 trial/audit_run.py` 复核。检查坐标变化、逻辑网分组、路由记录和原生规则报告。脚本没有另造一套几何 DRC 或电路仿真。库中引脚编号不同，例如 D1 在原板以 1 标阴极，生成项目以 2 接地，需确认真实器件方向，不能机械按编号替换。
