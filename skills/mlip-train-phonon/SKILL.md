---
name: mlip-train-phonon
description: "在沐曦 C550/MACA 上从石墨烯 AIMD 训练 se_e2_a 机器学习势，完成 freeze、dp test、ASE 推理与有限位移声子验证。USE FOR: 从冻结 AIMD/静态位移数据训练专家势、冻结并验证能量/力误差与声子色散；DO NOT USE FOR: 直接做 Li-P-S 候选筛选、跨泛函绝对能量比较或现场 DFT 计算。"
---

# mlip-train-phonon（C550 实测版）

## 何时用

- 拿到冻结的石墨烯 AIMD（`graphene_2k/train|valid`）与静态位移（`graphene_static_hex`）数据，需要训练一个可验证的机器学习势（MLIP）。
- 需要产出 `dp --pt test` 能量/力 MAE、声子色散（虚频数、Γ 点 E2g）、ASE 单点/批量推理和模型卡。
- 需要在国产 GPU（沐曦 C550 + MACA）上排查 DeePMD-kit 与 PyTorch 版本匹配、DPA4 `.pt2` 冻结与加载问题。

## 不适用场景

- 仅使用预训练势做候选筛选、排序或 convex hull → 改用 `mlip-screening` / `mlip-hull-screening`。
- 需要长时间 MD、RDF/MSD 或高温失效分析 → 改用 `mlip-md-stability`。
- 需要跨泛函（GGA/PBE vs r2SCAN）绝对能量比较 → 本 Skill 明确禁止；只比较同泛函内的相对排序。
- 需要现场跑 DFT 标注 → 课程环境不提供 DFT，所有标签来自冻结数据包。

## 输入 / 输出

| 项 | 路径 / 内容 |
|---|---|
| 输入数据 | `data/dft/train/graphene_2k/{train,valid}`（1800/200 帧，32 C，300 K）、`data/dft/train/graphene_static_hex`（600 帧，12 构型 ×50）、`data/dft/reference/phonon_hex4g`（DFT 色散参考） |
| 输入配置 | `examples/ex2_train/input.template.json`（`se_e2_a`，`rcut=4.8`，`rcut_smth=4.3`，5000 步） |
| 输出 | `frozen.pth` + md5、`train.log`、`lcurve.out`、`test.log`、`disp.npz`、`disp.csv`、`fig_disp.png`、`acceptance/report.json` |

## 环境依赖（C550 实测）

- GPU 训练环境 `/data/mlip_work/venv`：`deepmd-kit==3.1.2`（与 C550 自带 `torch 2.8.0+maca` 的 C++ 扩展 ABI 匹配）、`ase`、`pymatgen`、`mpich`、`numpy`、`scipy`、`matplotlib`。
- CPU 冻结/推理环境 `/data/mlip_work/venv_dpa`：`torch==2.11.0 (cpu)`、`deepmd-kit==3.2.0`、`e3nn`、`ase`、`pymatgen`、`mpich`；用于 DPA4-Neo-MatPES 的 `.pt2` 冻结（`dp --pt-expt`）。
- 环境变量：`MACA_PATH=/opt/maca`、`TORCHDYNAMO_DISABLE=1`、`LD_LIBRARY_PATH=/opt/maca/lib:...`（见 `scripts/env.sh`）。
- 数据软链：`ln -s /mnt/moark-models/wintercamp-2027/03-atomistic-simulation/data data`。

## 硬规则

1. **不要用 `legacy_3T` 700 帧训练**：其温度标签错误（`SMASS=-3`），只能作测试集；训练只用 `graphene_2k/train` 与 `graphene_static_hex`。
2. **`dp --pt freeze` 前先 `rm -f model.ckpt*.pt`，再用 `-c <checkpoint>` 显式指定**，否则会静默冻结残留旧 checkpoint，导致 `test` 结果与另一分支逐位相同。
3. **C550/MACA 上 `deepmd-kit==3.2.0` 官方 wheel 与 torch 2.8 的 C++ 扩展不兼容**（`ENABLE_CUSTOMIZED_OP=False` 或编译触及 PyTorch `static_assert`）；GPU 训练固定用 `3.1.2`，DPA4 `.pt2` 冻结用独立 CPU torch 2.11 + `3.2.0` 环境，不要混装。
4. **声子后处理必须在 `work/` 目录内执行**（`dp_phi_hex.py` 默认加载相对路径 `frozen.pth`；从别处调用需传 `--model` 绝对路径），并验证对称化幂等性与置换取逆；只检查力 RMSE 不能替代声子验证。
5. **核对声子使用的模型**：`ex7_phonon/run.sh` 默认加载 `model_dpa3_rc55.pth`（DPA3 对照模型），不是 `ex3` 自训的 `se_e2_a`；自训模型声子必须显式传 `--model <se2a frozen.pth>`。
6. **`rcut < L/2`**：4×4 石墨烯胞晶格 9.868 Å，上限 4.93 Å；`rcut=4.8` 是安全值。
7. **跨泛函绝对能量不可比**：DPA4-Neo-MatPES 在石墨烯 AIMD 上 E MAE 0.681 eV/atom（能量零点/参考不同），但 F MAE 0.056 eV/Å 合格；跨模型只比力与同泛函内的相对排序。

## 工作流

```bash
# 0. 环境与数据自检
source scripts/env.sh
bash examples/ex0_env/run.sh && python3 examples/ex0_env/check.py
bash examples/ex1_data/run.sh && python3 examples/ex1_data/check.py

# 1. 训练 se_e2_a 5000 步（GPU）
bash examples/ex2_train/run.sh

# 2. 冻结并校验（显式 -c）
cd examples/ex3_freeze_test && bash run.sh && python3 check.py

# 3. 有限位移声子（必须在 work/ 内）
cd ../ex7_phonon && bash run.sh && python3 check.py

# 4. 一条命令复现验收（含回归样例）
bash scripts/run_all.sh
```

## 验收判据

| 指标 | 通过线 | 证据 |
|---|---|---|
| 训练耗时 | `average training time` 为有限正数 | `train.log` |
| 基线 E MAE/atom | ≤ 5 meV/atom（实测 0.964） | `test.log` |
| 基线 F MAE | ≤ 0.30 eV/Å（实测 0.0845） | `test.log` |
| DPA3 官方示例声子最低频率 | ≥ −5 cm⁻¹（实测 −0.00） | `disp.csv` |
| DPA3 虚频数（< −1 cm⁻¹） | 0 | `disp.csv` |
| DPA3 Γ 点 E2g | 1618 ± 30 cm⁻¹（实测 1599.1，−1.19%） | `disp.csv` |
| `se_e2_a` 自训声子 | 虚频 0、min −0.00；**Γ E2g 1553.1（−65.3 cm⁻¹，未达 1618±30）** | `se2a_phonon/disp.csv` |
| 回归样例 | `bash run_all.sh` 重跑关键数字误差 ≤10% | `acceptance/report.json` |

> 重要判读：`se_e2_a` 5000 步 E/F MAE 均通过，但 Γ E2g 偏低 65 cm⁻¹；增加步数至 10000 或减小 `rcut` 至 4.0 均不能修复（见消融表）。必须通过模型/架构对照（DPA3）或补充更高质量静态位移数据解决，不能只看力 MAE 宣称“势可用”。

## 验收命令与回归样例

```bash
cd /data/mlip_work/camp
bash /path/to/mlip-forge/scripts/run_all.sh
python3 /path/to/mlip-forge/skills/mlip-train-phonon/accept.py
```

回归样例固定为 `se_e2_a` 5000 步基线（`rcut=4.8`，含 `graphene_static_hex`），使用仓库内 `results/examples/input_se2a.json`；历史参考值记录在 `acceptance/expected.json`。容差按实测训练随机性标定：E MAE ±15%（首次 0.964、完整重训 1.07 meV/atom，偏差 11.0%），力 MAE 与两个 Γ E2g 保持 ±10%（对应偏差 4.0% 与 0.1%），容差写在该文件的 `regression_tol_pct` 中，不得靠放宽容差掩盖架构性问题。

## 失败速查

| 现象 | 根因 | 处置 |
|---|---|---|
| `ENABLE_CUSTOMIZED_OP=False` / `cxx_op` 报错 | deepmd-kit 3.2.0 wheel 与 C550 torch 2.8 ABI 不匹配 | GPU 训练改用 `deepmd-kit==3.1.2`；DPA4 `.pt2` 用独立 CPU torch 2.11 + 3.2.0 环境 |
| `ValueError: The provided filename frozen.pth does not exist` | `dp_phi_hex.py` 从非 `work/` 目录执行 | `cd work` 后执行，或给 `--model` 传绝对路径 |
| DPA4 冻结报 `e3nn` / `torch.compile` 缺失 | CPU venv 未装 `e3nn` 或 `TORCHDYNAMO_DISABLE=1` 未设置 | 安装 `e3nn` 并导出 `TORCHDYNAMO_DISABLE=1`，用 `dp --pt-expt` 加载 `.pt2` |
| `dp test` 与另一分支逐位相同 | freeze 复用了残留 `model.ckpt.pt` | 删除 `model.ckpt*.pt`，用 `-c` 指定 checkpoint 重冻 |
| 声子出现虚频或 E2g 明显偏低 | `rcut` 过小、缺静态位移、对称化置换未取逆 | 检查 `rcut < L/2`，加入 `graphene_static_hex`，验对称化幂等性与 `np.argsort(perm)` |
| `se_e2_a` 力 MAE 合格但 Γ E2g 偏低 ~65 cm⁻¹ | `se_e2_a` 描述符容量/长程与曲率表达不足；与力 RMSE 不相关 | 换 DPA3/DPA4 或增加静态位移/曲率数据；不得仅凭 F MAE 断言声子可用 |
| 声子结果与预期模型不符 | `ex7_phonon/run.sh` 默认用 DPA3，非自训 `se_e2_a` | 用 `--model` 显式指定自训 `frozen.pth` 并记录模型 md5 |
| DPA4 能量 MAE 达 0.68 eV/atom | 预训练势与 AIMD 能量零点/泛函不同 | 不用于绝对能量验收；只验 F MAE 与同泛函相对排序 |
| LAMMPS 读取 `.pt2` 失败 | 缺少原子映射 | 输入脚本加 `atom_modify map yes` |
| `dp --pt train` 报 mpich 相关导入错 | 系统缺少 mpich 元数据 | `pip install mpich` |

## 参考

- `docs/环境与卡点记录.md`（本次 C550 真机踩坑全记录）
- `docs/实验记录.md`（基线、消融、DPA3/DPA4 对照与声子指标）
- 课程 `materials/06_skill_authoring.md`、`examples/ex2_train`、`examples/ex3_freeze_test`、`examples/ex7_phonon`
