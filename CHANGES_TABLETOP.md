# 本项目改动清单

日期：2026-11-29。上游：Physical-Intelligence/openpi @ 215abfb217dbac7d5f1273282331b9b1866c0479。

1. `src/openpi/training/config.py`：注册 pi05_tabletop_lora 与 pi05_tabletop_lora_d，设置状态消融、固定种子、批次和 checkpoint 周期；冻结所有非 LoRA 参数。
2. `tabletop/data.py`：新增双视角中间格式校验，包括 episode 连续性、时间戳、维度、数值与图片路径检查。
3. `tabletop/export_lerobot.py`：对接上游锁定的 LeRobot create/add_frame/save_episode 接口；拒绝覆盖已有输出，默认拒绝将合成样例当成训练数据。仅完成接口核对和语法检查，尚未实际完成 LeRobot 导出。
4. `tabletop/metrics.py`：按数据来源、任务套件、模型和检查点分组汇总，给出四类成功率、Wilson 区间、耗时及任务完成度。
5. `tabletop/tasks.json`：定义五类桌面任务，不含自定义 BDDL 场景。
6. `data/synthetic_demo/`：2 段 6 帧生成测试样例、双视角 PNG、4 条统计测试记录；不含任何真实课题组实验数据。
7. `tests_tabletop/` 和 `.github/workflows/tabletop-offline.yml`：独立 CPU 检查。上游依赖私有 runner 的测试及上游专用 pre-commit workflow 保留，但只在上游仓库启用。
8. README、数据说明、第三方来源、数据目录与验证记录：补充复现入口和事实边界。上游 README 原文保存为 README.upstream.md。

模型、LoRA 算法、流匹配、视觉编码器、LIBERO 仿真器和 WebSocket 服务均沿用上游，不主张这些为本项目原创。当前交付为研究工程工具初版，不是对课题组全部训练和真机结果的复现。
