# 结果总表（C550 实测，2026-12-23）

完整分析与证据索引见 `docs/实验记录.md`，指标文件在 `results/`。

## 任务一：AIMD → 可验证 MLIP

| 实验 | E MAE/atom | F MAE (eV/Å) | 声子 min / 虚频 | Γ E2g (cm⁻¹) | 结论 |
|---|---|---|---|---|---|
| `se_e2_a` 5000（基线） | 0.964 meV | 0.0845 | −0.00 / 0 | **1553.1** | E/F/虚频通过，Γ E2g 不达标 |
| `model_dpa3_rc55`（课程对照，ex7 默认） | 0.154 meV | 0.0198 | −0.00 / 0 | **1599.1** | A1 全部通过，同分布精度最高 |
| `DPA4-Neo-MatPES`（预训练） | 0.681 eV（基准不同） | 0.0562 | — | — | 力合格，绝对值不可比 |

- 训练耗时：0.0164 s/batch，5000 步约 83 s。
- 声子 DFT 参考：Γ E2g 1618.4，M 1387.8，K 1355.1 cm⁻¹；DPA3 偏差 −19.2 / −19.8 / −4.8 cm⁻¹；`se_e2_a` 偏差 −65.3 / +25.3 / +66.1 cm⁻¹。

## 任务二：预训练势筛选与热力学参考

| 实验 | 指标 | 实测 |
|---|---|---|
| 24 候选 DPA4 单点排序 | Spearman(E_sp, DFT) | 0.935 |
| 24 候选 DPA4 单点排序 | Top-5 重叠 | 3/5 |
| Li–P–S GGA hull | entries / stable | 58 / 14，有限值 58/58 |
| Li–Ge–P–S GGA hull | entries / stable | 66 / 17，有限值 66/66 |
| Li–P–S r2SCAN hull | entries / stable | 58 / 14，有限值 58/58 |
| Li–Ge–P–S r2SCAN hull | entries / stable | 80 / 21，有限值 80/80 |

## 验收

- Skill 格式门禁：PASS（frontmatter + 5 章节 + 6 硬规则 + 8 失败速查行）。
- Skill 数值验收：14/14 PASS（`acceptance/report.json`）。
- 消融实验（5 组）：见 `results/ablation/summary.csv` 与 `figs/fig_ablation.png`。
  - `nostatic5000` F MAE 0.0751 < 基线 0.0845，但 Γ E2g 1547.8 < 1553.1；
  - `steps10000` F MAE 0.0772，Γ E2g 1548.6；`rcut40_5000` F MAE 0.0762，Γ E2g 1525.6；
  - `steps2000` 206 虚频、Γ E2g 1018.6（训练不足）。
  - 结论：力 RMSE 与声子质量不相关；所有 `se_e2_a` 配置 Γ E2g 均低于 DFT 65–93 cm⁻¹。
