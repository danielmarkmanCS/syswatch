# SysWatch

```
 ███████╗██╗   ██╗███████╗██╗    ██╗ █████╗ ████████╗ ██████╗██╗  ██╗
 ██╔════╝╚██╗ ██╔╝██╔════╝██║    ██║██╔══██╗╚══██╔══╝██╔════╝██║  ██║
 ███████╗ ╚████╔╝ ███████╗██║ █╗ ██║███████║   ██║   ██║     ███████║
 ╚════██║  ╚██╔╝  ╚════██║██║███╗██║██╔══██║   ██║   ██║     ██╔══██║
 ███████║   ██║   ███████║╚███╔███╔╝██║  ██║   ██║   ╚██████╗██║  ██║
 ╚══════╝   ╚═╝   ╚══════╝ ╚══╝╚══╝ ╚═╝  ╚═╝   ╚═╝    ╚═════╝╚═╝  ╚═╝
```

**A beautiful real-time terminal system monitor for Linux.**

SysWatch renders a full-screen dashboard that updates live — CPU per-core usage, memory + swap, disk utilization, network throughput with per-second rates, and top processes by memory. All from `/proc`, no root needed.

## Features

- **CPU Monitoring** — Overall + per-core usage with color-coded progress bars
- **Memory** — RAM usage, cache, buffers, and swap with visual bars
- **Disk** — Mount point utilization with used/total breakdown
- **Network** — Per-interface RX/TX totals and live throughput (bytes/sec)
- **Processes** — Top processes ranked by memory with PID, state, and command
- **System Info** — Hostname, kernel version, uptime, load averages
- **Zero Dependencies** — Reads directly from `/proc` (only `rich` for rendering)
- **Full-screen** — Uses Rich's Live display for flicker-free updates

## Installation

```bash
git clone https://github.com/danielmarkcs/syswatch.git
cd syswatch
pip install rich
```

## Usage

```bash
python3 syswatch.py
```

Press `Ctrl+C` to exit.

## Screenshot

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ SysWatch • kali • 6.1.0-kali • Up 2:14:33 • Load 0.42 0.31 0.28     ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
╭── CPU ─────────────────╮╭── Memory ─────────────────╮
│ Overall: ████████░░ 78%││ RAM:  ██████░░░░  62.3%   │
│ Core 0:  ██████░░ 61%  ││       3.8 / 6.1 GB        │
│ Core 1:  █████████ 92% ││ Swap: ██░░░░░░░░  18.0%   │
│ Core 2:  ████░░░░ 45%  ││       184 / 1024 MB        │
╰────────────────────────╯╰───────────────────────────╯
╭── Disk ────────────────╮╭── Top Processes ──────────╮
│ /  ██████░░░ 58%  used ││ PID   S   Mem    Process   │
│    24.1 / 41.5 GB      ││ 1234  S  412MB  firefox    │
╰────────────────────────╯│ 5678  S  256MB  code       │
╭── Network ─────────────╮│ 9012  R  128MB  python3    │
│ eth0  ↓ 1.2MB/s        ││ 3456  S   64MB  bash       │
│       ↑ 256KB/s        │╰───────────────────────────╯
╰────────────────────────╯
```

## Requirements

- Python 3.8+
- Linux (reads from `/proc`)
- `rich` — terminal rendering

## License

MIT
