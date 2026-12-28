# updates: the bot that proposes newer versions

**English** · [中文](README-zh.md)

This project holds one job. It runs [Renovate](https://docs.renovatebot.com/), a free program that reads the versions
written in `front`, `back` and this project, asks the public registries for newer ones, and opens a **merge request**
for each. It never merges: you do, or you close it.

| File | What it does |
| --- | --- |
| `.gitlab-ci.yml` | The job `renovate`: by the schedule, or by hand. A push starts nothing |
| `renovate.json` | The rules for this project itself: Renovate updates its own version too |

`front` and `back` have their own `renovate.json`, at their root. A repo without that file is left alone.

## What it needs, once

1. **A token**, that you create yourself: **App Lab › Settings › Access tokens**, role **Developer**, scope **api**.
2. **A variable** in this project, **Settings › CI/CD › Variables**: key `RENOVATE_TOKEN`, **masked** and **protected**.
   Never write the token in a file.
3. **A schedule**: **Build › Pipeline schedules**, for example every Monday at 6:00, on `main`.

Step by step, with the scan that judges each proposal: [Know what you ship](../../docs/local/UPDATES.md).
