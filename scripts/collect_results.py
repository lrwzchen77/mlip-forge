#!/usr/bin/env python3
"""Collect topic 03 experimental artifacts from the C550 instance.

Connection parameters come from environment variables (MLIP_SSH_HOST,
MLIP_SSH_PORT, MLIP_SSH_USER); the password is read from MLIP_SSH_PWD or the
local file ~/.ssh/c500_pass. No credentials or host addresses are stored in
this repository. Uses the Paramiko exec channel (SFTP is disabled on this host).
"""
from __future__ import annotations

import argparse
import base64
import io
import os
import pathlib
import tarfile

import paramiko

HOST = os.environ["MLIP_SSH_HOST"]
PORT = int(os.environ.get("MLIP_SSH_PORT", "22"))
USER = os.environ["MLIP_SSH_USER"]
ENV = "export PATH=/data/mlip_work/venv/bin:/opt/conda/bin:$PATH\n"


def connect():
    pwd = os.environ.get("MLIP_SSH_PWD") or (
        pathlib.Path.home() / ".ssh" / "c500_pass").read_text().strip()
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, port=PORT, username=USER, password=pwd, timeout=25,
              allow_agent=False, look_for_keys=False, banner_timeout=25, auth_timeout=25)
    return c


def exec_cmd(c, cmd, timeout=600):
    ch = c.get_transport().open_session()
    ch.settimeout(timeout)
    ch.exec_command(ENV + cmd + "\n")
    out, err = b"", b""
    while True:
        if ch.recv_ready():
            out += ch.recv(65536)
        if ch.recv_stderr_ready():
            err += ch.recv(65536)
        if ch.exit_status_ready() and not ch.recv_ready() and not ch.recv_stderr_ready():
            break
    return ch.recv_exit_status(), out.decode(errors="replace"), err.decode(errors="replace")


def get_file(c, remote, local):
    rc, out, err = exec_cmd(c, f"base64 -w0 '{remote}'")
    if rc != 0:
        raise RuntimeError(f"failed {remote}: {err[:300]}")
    p = pathlib.Path(local)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(base64.b64decode("".join(out.split())))
    print(f"GET {remote} -> {local}")


def get_dir(c, remote, local):
    tgz = "/data/mlip_work/_collect.tar.gz"
    rc, out, err = exec_cmd(c, f"tar czf {tgz} -C '{remote}' . && base64 -w0 {tgz}", timeout=300)
    if rc != 0:
        raise RuntimeError(f"failed {remote}: {err[:300]}")
    data = base64.b64decode("".join(out.split()))
    pathlib.Path(local).mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        tf.extractall(local)
    exec_cmd(c, f"rm -f {tgz}")
    print(f"GETDIR {remote} -> {local}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent / "results"))
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    c = connect()
    try:
        base = "/data/mlip_work/camp/examples"
        for ex, names in {
            "ex3_freeze_test": ["test.log"],
            "ex2_train": ["train.log", "lcurve.out"],
            "ex6_dpa": ["dpa3_test.log", "dpa4_test.log"],
            "ex5_ase": ["batch.csv", "single_point.log", "batch.log"],
        }.items():
            for fn in names:
                get_file(c, f"{base}/{ex}/work/{fn}", out / "examples" / fn if len(names) == 1 else out / "examples" / f"{ex}_{fn}")
        for ex in ["ex7_phonon", "ex8_screen", "ex10_hull"]:
            get_dir(c, f"{base}/{ex}/work", out / "examples" / ex)
        get_file(c, "/data/mlip_work/ablation/summary.csv", out / "ablation" / "summary.csv")
        get_file(c, "/data/mlip_work/ablation/summary.json", out / "ablation" / "summary.json")
        get_file(c, "/data/mlip_work/figs/fig_disp_vs_dft.png", out.parent / "figs" / "fig_disp_vs_dft.png")
    finally:
        c.close()


if __name__ == "__main__":
    main()
