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
