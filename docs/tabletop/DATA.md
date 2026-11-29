# 数据格式与实验记录

## 三类数据分别标记

- synthetic_fixture：软件测试人工生成数据，无训练或实验结论。
- simulation：从仿真采集的实际轨迹，保留任务、种子和环境版本。
- real_robot：真实机械臂轨迹，保留标定、控制频率、相机同步和采集版本。

课题材料记载的 135 段示教和 137 次评测未提供原文件，本项目不生成替代品。需要后续补充同步图像、状态、动作、指令、时间戳、逐次成败与模型检查点。

## 中间格式

同一目录下存放 manifest.json 和 episodes.jsonl，图片采用相对路径。这里定义的是 tabletop-staging-v1，不应称为 LeRobot 数据集。

manifest 要声明 schema_version、data_kind、fps、state_convention、action_convention 和 units。当前导出器仅支持 `eef_xyz_rotvec_finger_positions` 的 8 维状态，以及 `delta_ee_controller_6d_gripper` 的 7 维动作。必须明确动作的真实单位／控制器缩放和夹爪正负号；Franka 的关节位置或速度指令不能直接替代该动作格式。

每行字段：episode_id、frame_index、timestamp、task、data_kind、image、wrist_image、state、actions。episode 连续排列；frame_index 从零连续递增；timestamp 为 episode 内秒数且对应固定 fps；单条轨迹指令保持不变。转换前应先完成相机、状态和控制命令的同步采样；本工具不补偿传感器延迟。

导出器保存原始统一分辨率 RGB 图片，由 openpi 的训练变换完成模型输入尺寸处理。不会对底层记录自动做状态／动作归一化；应使用 compute_norm_stats.py 基于训练集另行计算。训练和测试应按 episode 分割，不能让同一轨迹的相邻帧分入不同集合。

上游 openpi 锁定 LeRobot 提交 `0cf864870cf29f4738d3ade893e6fd13fbd7cdb5`。导出器使用该版本的 `lerobot.common.datasets` 接口。不能无检查地替换为 LeRobot v3；公共数据卡标记为 v2.0。

## 评测 CSV

复制 data/synthetic_demo/trials.csv 的表头，替换所有演示记录。每次完整尝试一行，trial_id 全局唯一；suite 可为 libero_spatial、libero_object、libero_goal、libero_10 或真实实验分组。model 和 checkpoint 必须记录实际模型与检查点。

success、localization_success、grasp_success、placement_success 必须是 0 或 1，空缺不能自动当作失败。分阶段成功率分母统一是该组全部尝试数，并非“已完成上一步的次数”。不适用的阶段应先扩展评分规范，本工具不会自动推断。

duration_s 记录该次尝试总耗时；completed_steps/total_steps 记录预先定义的子任务完成数。工具分别输出全部尝试平均耗时和成功尝试平均耗时，无成功尝试时后者为 null。

## 待补充的真实数据

需要明确 135 段示教的五类任务分布、训练验证划分；137 次评测的14类任务明细；三档自定义仿真任务的 BDDL／资产和初始化种子；所有模型权重与 norm_stats.json。当前项目只提供可填写的格式和校验入口。
