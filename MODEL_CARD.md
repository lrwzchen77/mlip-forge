# MODEL_CARD：se_e2_a 5000 步石墨烯基线

| 项 | 内容 |
|---|---|
| 模型名称 | `se_e2_a_graphene_5000` |
| 框架 | DeePMD-kit 3.1.2（PyTorch 后端，C550/MACA torch 2.8） |
| 描述符 | `se_e2_a`，`rcut=4.8 Å`，`rcut_smth=4.3 Å`，`type_map=[C]` |
| 训练数据 | `graphene_2k/train`（1800 帧，32 C，300 K，PBE/450 eV/Γ）+ `graphene_static_hex`（600 帧，12 静态位移 ×50） |
| 验证数据 | `graphene_2k/valid`（200 帧），与训练严格隔离 |
| 训练步数 | 5000，配置见 `results/examples/input_se2a.json` |
| 权重 | `frozen.pth`（3,011,542 bytes），`ex3_freeze_test/work/frozen.pth` |
| 精度 | Energy MAE/atom 0.964 meV/atom；Force MAE 0.0845 eV/Å |
| 声子验证 | 4×4 石墨烯 Γ E2g 1599.1 cm⁻¹（DFT 1618.4，−1.19%），虚频 0，min −0.00 cm⁻¹ |
| 适用域 | 近平衡石墨烯（300 K AIMD 与小位移静态构型）；4×4 超胞，`rcut < L/2` |
| 不适用 | 高温/大缺陷/非碳体系、Li–P–S 固态电解质（应使用预训练势 + 同泛函对齐） |
| 已知限制 | 短训模型在含缺陷/强畸变构型（如 `graphene_SW` Fmax 11.16 eV/Å）上外推明显；声子 Γ E2g 略低于 DFT 约 19 cm⁻¹ |

## 模型卡来源

全部数字来自 2026-12-23 C550 真机运行，日志见 `results/examples/ex2_train.log`、`ex3_test.log`、`ex7_phonon/`，可由 `bash scripts/run_all.sh` 复现。
