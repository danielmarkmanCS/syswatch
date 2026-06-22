#!/usr/bin/env python3
"""SysWatch - Real-time Terminal System Monitor"""

import os
import time
import signal
import sys
from datetime import datetime, timedelta

from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.live import Live
from rich.bar import Bar
from rich import box


console = Console()


def read_file(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except (FileNotFoundError, PermissionError):
        return ""


def get_cpu_times():
    line = read_file("/proc/stat").split("\n")[0]
    fields = line.split()[1:]
    fields = [int(f) for f in fields]
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
    total = sum(fields)
    return idle, total


def get_cpu_percent(prev_idle, prev_total):
    idle, total = get_cpu_times()
    idle_delta = idle - prev_idle
    total_delta = total - prev_total
    if total_delta == 0:
        return 0.0, idle, total
    usage = (1.0 - idle_delta / total_delta) * 100
    return usage, idle, total


def get_per_core_usage(prev_cores):
    lines = read_file("/proc/stat").split("\n")
    cores = []
    new_prev = []
    idx = 0
    for line in lines[1:]:
        if not line.startswith("cpu"):
            break
        fields = [int(f) for f in line.split()[1:]]
        idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
        total = sum(fields)
        if idx < len(prev_cores):
            p_idle, p_total = prev_cores[idx]
            d_idle = idle - p_idle
            d_total = total - p_total
            usage = (1.0 - d_idle / d_total) * 100 if d_total > 0 else 0
        else:
            usage = 0
        cores.append(usage)
        new_prev.append((idle, total))
        idx += 1
    return cores, new_prev


def get_memory():
    data = {}
    for line in read_file("/proc/meminfo").split("\n"):
        if ":" in line:
            key, val = line.split(":", 1)
            data[key.strip()] = int(val.strip().split()[0])

    total = data.get("MemTotal", 0)
    available = data.get("MemAvailable", 0)
    buffers = data.get("Buffers", 0)
    cached = data.get("Cached", 0)
    used = total - available
    swap_total = data.get("SwapTotal", 0)
    swap_free = data.get("SwapFree", 0)
    swap_used = swap_total - swap_free

    return {
        "total": total,
        "used": used,
        "available": available,
        "buffers": buffers,
        "cached": cached,
        "percent": (used / total * 100) if total > 0 else 0,
        "swap_total": swap_total,
        "swap_used": swap_used,
        "swap_percent": (swap_used / swap_total * 100) if swap_total > 0 else 0,
    }


def get_disk_usage():
    disks = []
    try:
        statvfs = os.statvfs("/")
        total = statvfs.f_frsize * statvfs.f_blocks
        free = statvfs.f_frsize * statvfs.f_bfree
        used = total - free
        percent = (used / total * 100) if total > 0 else 0
        disks.append({
            "mount": "/",
            "total": total,
            "used": used,
            "free": free,
            "percent": percent,
        })
    except Exception:
        pass

    for mount in ["/home", "/tmp", "/var"]:
        try:
            statvfs = os.statvfs(mount)
            total = statvfs.f_frsize * statvfs.f_blocks
            if total == disks[0]["total"]:
                continue
            free = statvfs.f_frsize * statvfs.f_bfree
            used = total - free
            percent = (used / total * 100) if total > 0 else 0
            disks.append({
                "mount": mount,
                "total": total,
                "used": used,
                "free": free,
                "percent": percent,
            })
        except Exception:
            pass

    return disks


def get_network_stats():
    stats = []
    for line in read_file("/proc/net/dev").split("\n")[2:]:
        if ":" not in line:
            continue
        iface, data = line.split(":", 1)
        iface = iface.strip()
        if iface == "lo":
            continue
        fields = data.split()
        rx_bytes = int(fields[0])
        tx_bytes = int(fields[8])
        rx_packets = int(fields[1])
        tx_packets = int(fields[9])
        stats.append({
            "iface": iface,
            "rx_bytes": rx_bytes,
            "tx_bytes": tx_bytes,
            "rx_packets": rx_packets,
            "tx_packets": tx_packets,
        })
    return stats


def get_load_average():
    parts = read_file("/proc/loadavg").split()
    return float(parts[0]), float(parts[1]), float(parts[2])


def get_uptime():
    secs = float(read_file("/proc/uptime").split()[0])
    return timedelta(seconds=int(secs))


def get_top_processes(n=8):
    procs = []
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                stat = read_file(f"/proc/{pid}/stat")
                if not stat:
                    continue
                parts = stat.split()
                comm = parts[1].strip("()")
                state = parts[2]
                mem_pages = int(parts[23])
                mem_kb = mem_pages * 4

                cmdline = read_file(f"/proc/{pid}/cmdline").replace("\x00", " ").strip()
                name = cmdline[:30] if cmdline else comm

                procs.append({"pid": pid, "name": name, "state": state, "mem_kb": mem_kb})
            except (IndexError, ValueError, FileNotFoundError, PermissionError):
                continue
    except Exception:
        pass

    procs.sort(key=lambda x: x["mem_kb"], reverse=True)
    return procs[:n]


def get_connections_count():
    count = 0
    content = read_file("/proc/net/tcp")
    if content:
        count += len(content.split("\n")) - 2
    content = read_file("/proc/net/tcp6")
    if content:
        count += len(content.split("\n")) - 2
    return max(0, count)


def fmt_bytes(b):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} PB"


def color_for_percent(pct):
    if pct < 50:
        return "green"
    elif pct < 80:
        return "yellow"
    return "red"


def make_bar(pct, width=20):
    filled = int(pct / 100 * width)
    empty = width - filled
    color = color_for_percent(pct)
    bar = f"[{color}]{'█' * filled}[/{color}][dim]{'░' * empty}[/dim]"
    return bar


def build_header():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    uptime = get_uptime()
    load1, load5, load15 = get_load_average()
    hostname = read_file("/proc/sys/kernel/hostname") or "unknown"
    kernel = read_file("/proc/version").split()[2] if read_file("/proc/version") else "?"

    text = (
        f"[bold cyan]SysWatch[/bold cyan] [dim]•[/dim] "
        f"[bold]{hostname}[/bold] [dim]•[/dim] "
        f"[dim]{kernel}[/dim] [dim]•[/dim] "
        f"Up [green]{uptime}[/green] [dim]•[/dim] "
        f"Load [yellow]{load1:.2f}[/yellow] {load5:.2f} {load15:.2f} [dim]•[/dim] "
        f"[dim]{now}[/dim]"
    )
    return Panel(text, box=box.HEAVY, border_style="bright_blue")


def build_cpu_panel(cpu_pct, core_usages):
    lines = []
    lines.append(f"  Overall: {make_bar(cpu_pct)} [bold]{cpu_pct:5.1f}%[/bold]\n")

    for i, usage in enumerate(core_usages):
        label = f"  Core {i:<2}"
        lines.append(f"{label}: {make_bar(usage, 15)} {usage:5.1f}%")

    content = "\n".join(lines)
    return Panel(
        content,
        title="[bold magenta]CPU[/bold magenta]",
        border_style="magenta",
        box=box.ROUNDED,
    )


def build_memory_panel(mem):
    total_gb = mem["total"] / 1024 / 1024
    used_gb = mem["used"] / 1024 / 1024
    cached_mb = mem["cached"] / 1024
    buffers_mb = mem["buffers"] / 1024

    lines = []
    lines.append(f"  RAM:  {make_bar(mem['percent'])} [bold]{mem['percent']:5.1f}%[/bold]")
    lines.append(f"        {used_gb:.1f} / {total_gb:.1f} GB")
    lines.append(f"  [dim]Cache: {cached_mb:.0f} MB  Buffers: {buffers_mb:.0f} MB[/dim]")
    lines.append("")
    lines.append(f"  Swap: {make_bar(mem['swap_percent'])} [bold]{mem['swap_percent']:5.1f}%[/bold]")
    swap_used_mb = mem["swap_used"] / 1024
    swap_total_mb = mem["swap_total"] / 1024
    lines.append(f"        {swap_used_mb:.0f} / {swap_total_mb:.0f} MB")

    content = "\n".join(lines)
    return Panel(
        content,
        title="[bold green]Memory[/bold green]",
        border_style="green",
        box=box.ROUNDED,
    )


def build_disk_panel(disks):
    table = Table(box=None, show_header=True, header_style="bold", pad_edge=False, expand=True)
    table.add_column("Mount", style="cyan", width=8)
    table.add_column("Usage", width=24)
    table.add_column("Used", justify="right", width=10)
    table.add_column("Total", justify="right", width=10)
    table.add_column("%", justify="right", style="bold", width=6)

    for d in disks:
        table.add_row(
            d["mount"],
            make_bar(d["percent"], 18),
            fmt_bytes(d["used"]),
            fmt_bytes(d["total"]),
            f"{d['percent']:.1f}%",
        )

    return Panel(
        table,
        title="[bold yellow]Disk[/bold yellow]",
        border_style="yellow",
        box=box.ROUNDED,
    )


def build_network_panel(net_stats, prev_net, interval):
    table = Table(box=None, show_header=True, header_style="bold", pad_edge=False, expand=True)
    table.add_column("Interface", style="cyan", width=12)
    table.add_column("RX Total", justify="right", width=12)
    table.add_column("TX Total", justify="right", width=12)
    table.add_column("RX/s", justify="right", style="green", width=12)
    table.add_column("TX/s", justify="right", style="red", width=12)

    prev_map = {s["iface"]: s for s in prev_net}

    for s in net_stats:
        rx_rate = 0
        tx_rate = 0
        if s["iface"] in prev_map and interval > 0:
            rx_rate = (s["rx_bytes"] - prev_map[s["iface"]]["rx_bytes"]) / interval
            tx_rate = (s["tx_bytes"] - prev_map[s["iface"]]["tx_bytes"]) / interval

        table.add_row(
            s["iface"],
            fmt_bytes(s["rx_bytes"]),
            fmt_bytes(s["tx_bytes"]),
            f"↓ {fmt_bytes(rx_rate)}/s",
            f"↑ {fmt_bytes(tx_rate)}/s",
        )

    conn_count = get_connections_count()
    footer = f"\n  [dim]Active TCP connections: {conn_count}[/dim]"

    from rich.console import Group
    return Panel(
        Group(table, Text.from_markup(footer)),
        title="[bold blue]Network[/bold blue]",
        border_style="blue",
        box=box.ROUNDED,
    )


def build_process_panel(procs):
    table = Table(box=None, show_header=True, header_style="bold", pad_edge=False, expand=True)
    table.add_column("PID", style="dim", width=7, justify="right")
    table.add_column("State", width=5, justify="center")
    table.add_column("Memory", justify="right", style="yellow", width=10)
    table.add_column("Process", style="cyan")

    state_colors = {"R": "green", "S": "blue", "D": "red", "Z": "magenta", "T": "yellow"}

    for p in procs:
        state = p["state"]
        color = state_colors.get(state, "white")
        table.add_row(
            p["pid"],
            f"[{color}]{state}[/{color}]",
            fmt_bytes(p["mem_kb"] * 1024),
            p["name"][:40],
        )

    return Panel(
        table,
        title="[bold red]Top Processes (by memory)[/bold red]",
        border_style="red",
        box=box.ROUNDED,
    )


def build_layout(cpu_pct, core_usages, mem, disks, net_stats, prev_net, interval, procs):
    layout = Layout()

    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="upper", ratio=2),
        Layout(name="lower", ratio=2),
    )

    layout["upper"].split_row(
        Layout(name="cpu", ratio=1),
        Layout(name="memory", ratio=1),
    )

    layout["lower"].split_row(
        Layout(name="left_lower", ratio=1),
        Layout(name="right_lower", ratio=1),
    )

    layout["left_lower"].split_column(
        Layout(name="disk", ratio=1),
        Layout(name="network", ratio=1),
    )

    layout["header"].update(build_header())
    layout["cpu"].update(build_cpu_panel(cpu_pct, core_usages))
    layout["memory"].update(build_memory_panel(mem))
    layout["disk"].update(build_disk_panel(disks))
    layout["network"].update(build_network_panel(net_stats, prev_net, interval))
    layout["right_lower"].update(build_process_panel(procs))

    return layout


def main():
    console.print("[bold cyan]SysWatch[/bold cyan] starting... [dim]Press Ctrl+C to exit[/dim]\n")

    prev_idle, prev_total = get_cpu_times()
    prev_cores = []
    prev_net = get_network_stats()
    interval = 1.0

    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))

    time.sleep(0.5)

    with Live(console=console, refresh_per_second=2, screen=True) as live:
        while True:
            cpu_pct, prev_idle, prev_total = get_cpu_percent(prev_idle, prev_total)
            core_usages, prev_cores = get_per_core_usage(prev_cores)
            mem = get_memory()
            disks = get_disk_usage()
            net_stats = get_network_stats()
            procs = get_top_processes(10)

            layout = build_layout(
                cpu_pct, core_usages, mem, disks,
                net_stats, prev_net, interval, procs,
            )

            live.update(layout)
            prev_net = net_stats
            time.sleep(interval)


if __name__ == "__main__":
    main()
