# 复现指南

## 1. 环境准备（C550）

```bash
bash scripts/setup.sh
source scripts/env.sh
```

`setup.sh` 建立两套 venv：GPU 训练用 `deepmd-kit==3.1.2` + 系统 torch 2.8(MACA)；DPA4 `.pt2` 冻结/推理用 CPU torch 2.11 + `deepmd-kit==3.2.0` + `e3nn`。原理与卡点见 `docs/环境与卡点记录.md`。

## 2. 课程示例与数据软链

```bash
cd /data/mlip_work/camp
ln -sfn /data/mlip_work/data data
find examples -name '*.sh' -exec sed -i 's/\r$//' {} +
```

## 3. 一条命令复现 Skill 回归样例

```bash
bash scripts/run_all.sh
```

该命令依次执行 `ex0_env`、`ex1_data`、`ex2_train`（se_e2_a 5000 步）、`ex3_freeze_test`（freeze + `dp test`）、`ex7_phonon`（有限位移声子）、`analyze_phonon.py`，最后运行 `skills/mlip-train-phonon/accept.py` 进行数值与回归验收。

仅校验已落盘结果：

```bash
bash scripts/run_all.sh --check-only
```

## 4. 关键命令（分步）

```bash
# 训练
cd /data/mlip_work/camp/examples/ex2_train && bash run.sh
# 冻结（显式 -c，先清理残留 ckpt）
cd ../ex3_freeze_test && rm -f work/model.ckpt*.pt && bash run.sh && python3 check.py
# 声子（必须在 work/ 内）
cd ../ex7_phonon && bash run.sh && python3 check.py
# DPA4 冻结与 ASE 推理（CPU venv）
cd ../ex5_ase/work && /data/mlip_work/venv_dpa/bin/dp --pt freeze -c /data/mlip_work/camp/data/models/dpa/DPA4-Neo-MatPES-v20260628.pt -o dpa4_neo
```

## 5. 回传结果

```bash
export MLIP_SSH_HOST=<c550-host> MLIP_SSH_PORT=<port> MLIP_SSH_USER=<user>
python scripts/collect_results.py --out results
```

密码从 `MLIP_SSH_PWD` 或本地 `~/.ssh/c500_pass` 读取，主机与账号均不写入仓库。

## 6. 本地验收

```bash
python skills/mlip-train-phonon/accept.py
python /path/to/camp/topics/03-atomistic-simulation/examples/ex9_skill/check_skill.py skills/mlip-train-phonon/SKILL.md
```
