# 公开交付

[仓库](https://github.com/Albertsun6/AIPCB) · [双环任务表](../看板.md) · [审查中的改动](https://github.com/Albertsun6/AIPCB/pulls) · [自动检查](https://github.com/Albertsun6/AIPCB/actions) · [范围](../docs/adr/0017-公开交付与资料边界.md)

公开版本按里程碑更新。原版留在本机，公开版删去环境信息，把无权一并发布的附件链接指向这里。旧文的私有范围以 ADR-0017 为准。检查运行成功仅说明当次检查项符合要求，不能用来批准制造。

|保留在本地或需另取的资料|公开来源与定位|
|---|---|
|原始设计包、原作者库、位号衍生表、受限走线图|[样板索引](../boards/README.md)、[上游及版本](../boards/RK3588.md)、[样板校验值](../boards/SHA256SUMS)、[研究输入](../research/rk3588-balls.sha256)|
|旧流程试验压缩包、参考板与第三方库|[试验说明](../02-atopile实测.md)、[校验值](../trial/checksums.sha256)、[LED 源板](https://github.com/Ziegen-EE/KiCad-LED-Key/tree/2dcdb8e72065eb6cd8a07c45829a6733ef5a8b55)|
|固件及原厂工具|[固定版本及校验清单](../design/rk3588-b1/boot/inputs.csv)、[许可](https://github.com/rockchip-linux/rkbin/blob/3e288fe814e059dd06833495f845cab04ac20a5c/LICENSE)|
|不适用或权利受限的手册与模板|[证据边界](../docs/RK3588可行性.md)、[原厂公开资料](https://www.rock-chips.com/a/en/products/RK35_Series/2022/0926/1660.html)。未采用限制性镜像作设计依据。|

复查时先看[各项验收](../docs/RK3588最小系统核心板.md)和[实际结果](../docs/验证记录.md)，再从相应目录复算。原始样板分析需具备合法授权并自行取得列明的版次。此前校验清单如引用未发布原件，仅为出处证据。

## C3 R1 发布与更新

[工程及验收](../design/esp32c3-r1/README.md) · [方法与反例](../design/esp32c3-r1/evidence.md) · [复跑](../design/esp32c3-r1/replay.md) · [第三方出处](../design/esp32c3-r1/sources.csv) · [公开网页](https://albertsun6.github.io/AIPCB/)

2026-12-14。里程碑 cad3a70 切换看板并冻结旧板，6c512e5 提交第一份整板候选，后续以主分支最新 [R1 清单](../design/esp32c3-r1/SHA256SUMS) 和仓库根 SHA256SUMS 为准。通过干净导出提交自有资料。原始固件编译产物含框架及构建环境信息，保留在本地。排除 .pio、授权材料、厂商模型、第三方库、工具和用户会话。公开文件不含这些附件。

每个里程碑先在原工作区复验受影响项，更新双环看板、设计索引、待审讨论和 R1 哈希。以发布白名单从工作区导出到独立干净副本，审查内容与链接、PDF 元信息、授权和敏感字符串，核对远端分支。同次刷新首页、FILES.md、state.json、index.html 和总哈希。在副本中运行 `python3 -B publication/check.py` 和 R1 校验，检查暂存差异后推送普通快进提交。网页按 Pages 部署更新，非本机实时串流。用新浏览器会话测试交互，按提交号回读制品并对比清单。

[PR #1](https://github.com/Albertsun6/AIPCB/pull/1) 审查 C3 命令协议 CI。工作流只读，未使用付费评审。独立模型在最小公开材料上提出反例，和仓库协作者审批分开。PR 保留开放，不自批、不自动合并。主分支仍有公开清单校验，新增协议工作流通过 PR 实测，未自动启用于主分支。

原生 GitHub Project 暂缺授权。GraphQL viewer.projectsV2 返回 INSUFFICIENT_SCOPES，连 title 的 read:project 权限都没有。仓库写入和 Pages 权限不能代替 Projects。需要账户本人给现有 GitHub CLI 授予 project 后，先查重，再创建或关联公开 AIPCB，把实际 PR 和任务加入，最后无登录复核。当前交付入口为网页和仓库。

### 公开回读实证

在 5d64a1b 快照用未携带登录凭据的下载重新计算仓库清单 266 项和当时 R1 清单 72 项，全部匹配。另直接对比 PCB、钻孔、装配 PDF、ROM 日志和验证文档，逐字节相同。浏览器 360 px 视口打开 12 个阶段、25 个任务与验收条目，无脚本或横向溢出错误。24 个匿名入口均可读，包括 [PR](https://github.com/Albertsun6/AIPCB/pull/1)、[检查](https://github.com/Albertsun6/AIPCB/actions/runs/49188193964)与制品页面。[主分支清单检查](https://github.com/Albertsun6/AIPCB/actions/runs/49190271293)和 [Pages 部署](https://github.com/Albertsun6/AIPCB/actions/runs/49190269639)成功。后续快照增加独立模拟器证据，文件总数以当版清单为准。

在 [0fd7510](https://github.com/Albertsun6/AIPCB/commit/0fd75107e7b9875a47b9f05b2d7798434fbeb8ab) 更正 N4X 模拟修订适用性。匿名下载对照 286 项仓库清单与 92 项 R1 清单，全部相同。另核 16 份源文件和制品、24 个网页入口。手机宽度 360 px 下 12 个阶段和 28 个任务均显示验收文字。公开 state.json 与本次导出一致。[清单检查](https://github.com/Albertsun6/AIPCB/actions/runs/49192253089)和 [Pages](https://github.com/Albertsun6/AIPCB/actions/runs/49192252043) 成功，不能据此关闭联合下载与电源验证项。

从 [a869836 的公开压缩包](https://github.com/Albertsun6/AIPCB/archive/a8698363f62ffc481a5f31c0bb2cd61a146fa27b.zip) 匿名取回 289 项仓库清单和 95 项 R1 清单，逐文件校验后仅提取 R1 受控文件。在空目录按[重建步骤](../design/esp32c3-r1/replay.md)重新出图和制造资料，比较报告与独立回读输出均与公开记录逐字节一致。另抽取 19 份原始文件单独核验，24 个入口和网页任务交互均通过。[主分支检查](https://github.com/Albertsun6/AIPCB/actions/runs/49192812785)和 [Pages 部署](https://github.com/Albertsun6/AIPCB/actions/runs/49192811340)成功。后续 ROM 诊断不改变该版铜层、物料或固件。

## E1 电气和外设证据

从 [78f756c](https://github.com/Albertsun6/AIPCB/commit/78f756ccf829a9df368b81f1a2e18ec840d23b88) 匿名下载完整快照并核对 312 项仓库清单、102 项 R1 清单与 16 份 E1 原始文件。使用公开脚本，在空目录重算[电气预算与复位电路](../design/esp32c3-e1/README.md)，从固定摘要的三份外取资料重新读图。三份结果均与快照一致。公开网页首批 26 个入口可读，360 px 视口打开 12 个阶段和 37 条任务。[清单 CI](https://github.com/Albertsun6/AIPCB/actions/runs/49196670401)和 [Pages 部署](https://github.com/Albertsun6/AIPCB/actions/runs/49196669036)成功。

[PR #2](https://github.com/Albertsun6/AIPCB/pull/2) 单独提交 E1 只读 CI。[远端实跑](https://github.com/Albertsun6/AIPCB/actions/runs/49196851122)重算纯 Python 预算、检查存档并在临时副本中将 0x5 的 50 ms 样本改为虚构的 8 帧应答。快照断言确实拒绝改动。[公开文件检查](https://github.com/Albertsun6/AIPCB/actions/runs/49196851081)另行通过。此提案暂未合并。自动检查未运行模拟器、PDF 读图或 ngspice。跨模型复核结果见 [E1](../design/esp32c3-e1/README.md)和[联合下载诊断](../design/esp32c3-e1/uart.md)，GitHub 未有独立批准。

## R1 整板评审与 E2 联合下载

[PR #3 整板设计评审](https://github.com/Albertsun6/AIPCB/pull/3) 增加评审文档、装配和四层铜图，设计早已在 main。清单中评审条目与变化的看板摘要相邻，发布 E2 后出现冲突，仅将六条摘要移到清单开头，文件不变。[复查](https://github.com/Albertsun6/AIPCB/actions/runs/49202521177)通过。评审包保留当时未通过项，最新模型进展见 [E2](../design/esp32c3-e2/README.md)。旧版单包失败仍在。

从 [ee09d32](https://github.com/Albertsun6/AIPCB/commit/ee09d3234f3d7a7763bd2504e2fd61d46ee81848) 匿名取回 333 项仓库清单与 R1 的 102 项清单，逐项校验。另逐字节比对 21 份 E2 文件及 [9d548c3 的评审资料](https://github.com/Albertsun6/AIPCB/tree/9d548c332197882cb7f7fed6bafc89552b5f6f78/review/esp32c3-r1) 共 6 份。重新运行离线回归与 ngspice 47。将下载的装载程序和适配器应用于另取的上游输入，生成的 ROM 与三份适配后源码均与仿真用文件一致。原厂输入不随项目再分发。

[PR #4](https://github.com/Albertsun6/AIPCB/pull/4) 单独增加只读 CI。[远端实跑](https://github.com/Albertsun6/AIPCB/actions/runs/49202402580)核对两组记录和电气计算，拒绝 8 个反例。CI 没有重跑 QEMU 或 ngspice。[独立算例复核](../design/esp32c3-e2/README.md)与 GitHub 审批分别记录。两份 PR 未合并，不能作为投产许可。
