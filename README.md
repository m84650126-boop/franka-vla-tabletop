# Franka VLA Tabletop

基于 [Physical Intelligence openpi](https://github.com/Physical-Intelligence/openpi) 的桌面操作实验工具项目。提供 π0.5 LoRA 无状态／离散状态配置、双视角数据校验、LeRobot 导出入口与分阶段评测汇总。

**状态：离线工具已测试；新增训练配置、LeRobot 导出及真机接口尚未进行端到端验证。** 该仓库不包含课题组的原始 135 段示教、137 次实验日志或训练权重，也没有新的实测成功率。Franka 真机控制继续由用户的已有控制栈接入；这里的工具不会向机械臂发送命令。

仓库网址：https://github.com/m84650126-boop/franka-vla-tabletop

## 来源与新增工作

代码从官方 openpi 克隆并保留完整 Git 历史、Apache-2.0 许可证、Gemma 条款和 LIBERO 子模块。基准提交为 `215abfb217dbac7d5f1273282331b9b1866c0479`。原始说明见 [README.upstream.md](README.upstream.md)。模型架构、预训练权重、Rank 16/32 的 LoRA 实现和 WebSocket 服务均来自上游；本项目新增的实验配置与工具见 [CHANGES_TABLETOP.md](CHANGES_TABLETOP.md)。

## 不需要 GPU 的快速开始

在仓库根目录使用 Python 3.11 或以上版本：

```bash
python -m unittest discover -s tests_tabletop -v
python -m tabletop validate data/synthetic_demo/episodes.jsonl
python -m tabletop metrics data/synthetic_demo/trials.csv --output work/metrics.json
```

内置数据是 **2 段、6 帧合成测试样例**，CSV 是 **4 条人工构造测试记录**。示例得到的 50% 成功率只用于验证统计代码，不能用作模型指标。校验器检查字段、时间步、维度、有限数值、图片存在性与目录边界；导出器另外检查图片能否以 RGB 解码。

## π0.5 LoRA 实验

使用上游支持的 Linux GPU 环境和锁定依赖；本次仅在 Windows 运行了离线工具。以下是待执行的训练流程，未声称已训练完成：

```bash
git submodule update --init --recursive
GIT_LFS_SKIP_SMUDGE=1 uv sync
uv run scripts/compute_norm_stats.py --config-name pi05_tabletop_lora
uv run scripts/train.py pi05_tabletop_lora --exp-name=libero_lora
uv run scripts/compute_norm_stats.py --config-name pi05_tabletop_lora_d
uv run scripts/train.py pi05_tabletop_lora_d --exp-name=libero_lora_d
```

两组使用同一公共 LIBERO 数据，batch 24、30000 训练更新、动作块 10、seed 42；仅 `discrete_state_input` 不同。视觉语言专家 Rank 16、动作专家 Rank 32，沿用上游 attention + FFN LoRA；冻结所有非 LoRA 参数。上游训练循环从 0 计数，最终 checkpoint 目录为 `29999`，中间保留 `5000/10000/15000/20000/25000`。本项目没有把“只在注意力层添加 LoRA”当成已实现特性。

24GB GPU 是否能容纳此批次取决于环境与优化设置，未在本次验证。配置走 JAX 路线；不能把它直接视为已验证的 PyTorch LoRA 训练配置。

## 数据和真实日志

真实数据先整理为 [docs/tabletop/DATA.md](docs/tabletop/DATA.md) 的中间格式，再导出到 openpi 锁定的 LeRobot 版本。导出过程不会上传数据，也不会删除已有目录。

```bash
uv run python -m tabletop.export_lerobot /path/to/episodes.jsonl --repo-id YOUR_HF_ACCOUNT/franka-tabletop --root /path/to/NEW_DATASET_DIR
```

导出的目录与训练加载路径需要按锁定的 LeRobot 环境配置，且训练配置的 `repo_id` 必须指向实际数据集。本项目的默认配置仍使用公共 LIBERO，不能直接当成真机训练配置。

公共数据入口：[LeRobot LIBERO](https://huggingface.co/datasets/physical-intelligence/libero)；[RLDS LIBERO](https://huggingface.co/datasets/openvla/modified_libero_rlds)。完整数据集、模型权重需单独下载。源码许可与数据／权重许可分别适用。

## 推理与评测

```bash
uv run scripts/serve_policy.py policy:checkpoint --policy.config=pi05_tabletop_lora --policy.dir=checkpoints/pi05_tabletop_lora/libero_lora/20000
```

仅在相应 checkpoint 已训练且归一化资产齐全后使用。LIBERO 环境安装和客户端操作见 [上游评测说明](examples/libero/README.md)。真实抓取系统必须另外实现动作单位、坐标系、夹爪符号、限位及急停映射；这里没有提供经过实机验证的驱动。

将逐次评测记录按 `data/synthetic_demo/trials.csv` 的表头填写后运行 `python -m tabletop metrics YOUR_TRIALS.csv`。成功率按全部尝试次数计算，返回 Wilson 95% 区间；成功任务耗时与全部尝试耗时分别统计。五类桌面任务定义见 `tabletop/tasks.json`，目前是任务规格，不是已实现的五个仿真环境。

## 许可与引用

本项目新增代码采用 Apache-2.0。保留 [LICENSE](LICENSE)、[LICENSE_GEMMA.txt](LICENSE_GEMMA.txt) 及上游署名；LIBERO 子模块使用其自身 MIT 许可。公共 LeRobot LIBERO 数据卡标记 CC-BY-4.0，RLDS 数据卡标记 MIT。请引用 openpi、LIBERO 和所用模型／数据的原始工作。详情见 [THIRD_PARTY.md](THIRD_PARTY.md)。
