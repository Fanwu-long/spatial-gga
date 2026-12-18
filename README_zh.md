# Spatial-GGA

[English](README.md) | **简体中文** | [**在线视频展示页（中文 / EN）**](https://fanwu-long.github.io/spatial-gga/)

面向 Kaggle **Generalist Gaming Agent (GGA)** 评测的 20 FPS 非阻塞实时网页游戏智能体与离线仿真评测框架。

**这个项目做什么？**  
智能体直接读取 20 FPS 原始网页 JPEG 画面，并在严格的 **200 ms** 实时步长预算内输出归一化 `0–999` 鼠标/键盘动作；实测 **P95 决策延迟仅 `0.048 ms`（超过 4,000 倍实时余量）**，具备跨游戏重置检测、静止卡死恢复与离线 Kaggle 提交一键打包能力。

![Collector Score](https://img.shields.io/badge/collector_avg-1.00-2ea043)
![P95 Latency](https://img.shields.io/badge/P95_latency-0.048_ms-1f6feb)
![Tests](https://img.shields.io/badge/tests-15%20passing-6e7681)

![Spatial-GGA 离线仿真器 20 FPS 实时运行录制](docs/assets/gga_live_gameplay.gif)

---

## 解决的核心工程问题

在 GGA 实时评测环境中，浏览器以 **20 FPS** 持续推进，每 4 帧（**200 ms**）触发一次决策且**环境绝不等待模型推理**。传统大模型视觉循环（1–3 秒/步）会严重丢帧，而简单固定脚本会在菜单页或跨游戏切换时卡死。

`spatial-gga` 通过三部分工程原语解决上述问题：
1. **非阻塞动作序列调度**（[`agent.py`](spatial_gga/agent.py)）：将多步原子操作编排为 `sequence` 并在执行期间返回 `skip`，本地实测吞吐 **736–827 turns/s**，**P95 延迟 `0.048 ms`**。
2. **自主重置检测与卡死恢复**：通过时间回退（`obs.elapsed_s`）识别跨游戏切换并执行开局点击，通过感知帧差检测静止画面卡死并触发 `0–999` 空间巡检扫图。
3. **离线仿真协议孪生与打包工具链**（[`protocol.py`](spatial_gga/protocol.py)、[`simulator.py`](spatial_gga/simulator.py)、[`packager.py`](spatial_gga/packager.py)）：完整复刻官方 GGA 协议，内置确定性 `collector` / `reactor` 视觉仿真器、延迟压测工具、Spec Gate 校验与自包含 Kaggle Notebook 打包器。

---

## 系统架构与控制循环

![Spatial-GGA 系统架构图](docs/assets/architecture_gga_pipeline.png)

---

## 本地基准实测（`spatial-gga bench`）

| 仿真环境 | 评测轮数 | 总步数 | 平均得分 | 吞吐率（turns/s） | 平均单步耗时（ms） | P95 单步延迟（ms） |
|---|---:|---:|---:|---:|---:|---:|
| `collector` | 5 | 755 | **`1.00`** | `736.17` | `0.035` | **`0.048`** |
| `reactor` | 5 | 755 | **`0.46`** | `826.64` | `0.032` | **`0.049`** |

![仿真环境画面与步长延迟分布](docs/assets/gga_gameplay_and_latency.png)

---

## 快速运行与验证

```bash
pip install -e .
spatial-gga bench                           # 运行 5 轮得分与 P95 延迟基准测试
spatial-gga play --game collector --minutes 0.5
spatial-gga check-specs                     # 校验实验账本
python -m unittest discover -s tests -v     # 运行全部 15 项单元测试
spatial-gga build-notebook --user <kaggle-username>
```
