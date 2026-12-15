# basalt GPU queue

From the repo root on Linux (requires Bash and util-linux):
```bash
sudo ln -s "$PWD/scripts/basalt/gpu-run" /usr/local/bin/gpu-run
gpu-run sleep 5 &
gpu-run sleep 2 &
wait
tail -n 2 ~/.local/share/aeneid/gpu_runs.tsv
```
