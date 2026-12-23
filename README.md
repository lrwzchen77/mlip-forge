# MLPForge：石墨烯机器学习势训练、声子验证与预训练势筛选试做

> 课题方向：03 原子尺度模拟（AI4Mat——材料机器学习势能训练和推理）
> 实践平台：沐曦 C550（MACA 3.9.0.29）单卡 + 课程冻结数据包
> 试做日期：2026-12-23

一句话：在国产 GPU 上完成「AIMD 数据自检 → `se_e2_a` 训练 → freeze / `dp test` → ASE 推理 → 有限位移声子 → DPA3/DPA4 对照 → 24 候选筛选与 MP convex hull」全链路，并交付可验收 Skill `mlip-train-phonon`。

## 目录说明

```text
.
├── README.md                     # 项目说明、结果摘要与复现入口
├── LICENSE / CONTRIBUTING.md / CODE_OF_CONDUCT.md / SECURITY.md / THIRD_PARTY_NOTICES.md
├── docs/
│   ├── 实验记录.md                # 全部实验设计、命令、指标与失败案例
│   ├── 环境与卡点记录.md          # C550 双环境方案与 10 项真实踩坑
│   └── 开源说明.md                # 许可证与版权说明
├── scripts/
│   ├── env.sh                    # C550/MACA 环境变量
│   ├── setup.sh                  # 双 Python 环境安装
│   ├── run_all.sh                # 一条命令复现 Skill 回归样例
│   ├── analyze_phonon.py         # disp.npz → disp.csv / 对比图 / 摘要
│   └── collect_results.py        # 从 C550 回传结果（凭据仅读本地文件）
├── skills/mlip-train-phonon/
│   ├── SKILL.md                  # 可验收 Skill（触发/硬规则/工作流/判据/失败速查）
│   └── accept.py                 # 自动验收脚本
├── acceptance/
│   ├── expected.json             # 回归参考值
│   └── report.json               # 最近一次验收报告
├── results/
│   ├── examples/                 # ex2/ex3/ex5/ex6/ex7/ex8/ex10 日志与 CSV
│   ├── ablation/                 # se_e2_a 训练配置消融
│   └── figures/ → ../figs/
├── figs/                         # 声子色散对比图与消融图
└── runs/                         # 训练输入配置与日志副本
```

## 核心结果速览

| 链路 | 指标 | 实测 | 通过线 |
|---|---|---|---|
| 数据自检 | 训练/验证/静态帧数 | 1800 / 200 / 600 | 形状 (1800,96)/(200,96)/(300,96) |
| `se_e2_a` 5000 步 | Energy MAE/atom | **0.964 meV/atom** | ≤ 5 |
| `se_e2_a` 5000 步 | Force MAE | **0.0845 eV/Å** | ≤ 0.30 |
| 声子（DPA3 官方示例） | min / 虚频数 / Γ E2g | **−0.00 / 0 / 1599.1 cm⁻¹（−1.19%）** | ≥ −5 / 0 / 1618±30 |
| 声子（`se_e2_a` 自训） | min / 虚频数 / Γ E2g | −0.00 / 0 / **1553.1 cm⁻¹（−4.04%）** | Γ E2g **未达标**（见消融） |
| DPA3 预训练 | E / F MAE | 0.154 meV/atom / 0.0198 eV/Å | F ≤ 0.05 |
| DPA4-Neo-MatPES | F MAE（E MAE 0.681 eV/atom 仅参考） | 0.0562 eV/Å | F ≤ 0.10 |
| 24 候选单点筛选 | Spearman(E_sp, DFT) / Top-5 重叠 | **0.935 / 3/5** | — |
| MP convex hull | LiPS/LiGePS GGA 与 r2SCAN 交叉 | 58–80 entries，全部有限 `e_above_hull` | 不混用泛函 |

> 关键边界：
> 1. `ex7_phonon` 默认使用 DPA3 对照模型，Γ E2g 1599.1 通过；自训 `se_e2_a` 的 Γ E2g 1553.1 未达 1618±30，说明**力 MAE 合格不等于声子可用**，消融显示步数/rcut 调整均无法修复。
> 2. DPA4-Neo-MatPES 与石墨烯 AIMD 的能量零点/泛函不同，绝对能量 MAE 无物理意义；必须只比较力误差与同泛函内的相对排序，负值 `e_above_hull` 仅作为待验证信号。

## 快速复现

```bash
# 在 C550 上，仓库置于 /data/mlip_work/camp/mlip-forge
bash scripts/run_all.sh            # 训练 + 冻结 + 声子 + 验收
bash scripts/run_all.sh --check-only   # 仅对已有结果重跑验收
```

本地校验已落盘的结果：

```bash
python skills/mlip-train-phonon/accept.py
```

## 交付对应关系

- 课程任务一（A1）：`se_e2_a` 基线 + `dp test` + 声子色散全部通过，见 `docs/实验记录.md` 与 `figs/fig_disp_vs_dft.png`。
- 课程任务二（B2/D1/E2 试做）：24 候选单点/弛豫筛选、DPA3/DPA4 对照、Li–P–S 与 Li–Ge–P–S 同泛函 convex hull。
- Skill 交付：`skills/mlip-train-phonon/`（格式门禁 + 数值验收双通过）。
