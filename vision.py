#!/usr/bin/env python3
# =============================================================================
#  VISION V2 — Advanced CLI Port Scanner
#  Author  : Vision V2 Project
#  Version : 2.0.0
#  License : MIT
#  Platform: Linux / Termux (Android)
# =============================================================================

import socket
import threading
import argparse
import json
import time
import os
import sys
import random
import struct
import select
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# ── Graceful imports ──────────────────────────────────────────────────────────
try:
    from colorama import Fore, Back, Style, init as colorama_init
    colorama_init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    class _Stub:
        def __getattr__(self, _): return ""
    Fore = Back = Style = _Stub()

try:
    import socks
    HAS_SOCKS = True
except ImportError:
    HAS_SOCKS = False

# =============================================================================
#  CONSTANTS & CONFIG
# =============================================================================

VERSION = "2.0.0"
TOOL_NAME = "VISION V2"

# Top-1000 ports (representative common services)
TOP_1000_PORTS = [
    21,22,23,25,53,80,110,111,119,135,139,143,194,443,445,465,
    514,515,587,631,993,995,1080,1194,1433,1521,1723,1883,
    2049,2181,2375,2376,3000,3306,3389,3690,4369,5000,5432,
    5672,5900,5985,5986,6379,6443,7001,7077,7199,7474,8000,
    8008,8080,8081,8082,8083,8088,8443,8888,9000,9090,9092,
    9200,9300,9418,9999,10000,10250,11211,15672,16379,25565,
    27017,27018,28017,50000,50030,50070,61616,
] + list(range(1, 1025))

# Deduplicate and sort
TOP_1000_PORTS = sorted(set(TOP_1000_PORTS))[:1000]

# Scan speed profiles: (timeout_sec, delay_between_scans_sec)
SPEED_PROFILES = {
    "slow":       (3.0,  0.5),
    "normal":     (1.5,  0.05),
    "aggressive": (0.5,  0.0),
}

# Common service banner fingerprints
SERVICE_HINTS = {
    21: "FTP",   22: "SSH",   23: "Telnet", 25: "SMTP",
    53: "DNS",   80: "HTTP",  110: "POP3",  143: "IMAP",
    443: "HTTPS",445: "SMB",  3306: "MySQL",3389: "RDP",
    5432:"PostgreSQL", 6379:"Redis", 8080:"HTTP-Alt",
    27017:"MongoDB", 9200:"Elasticsearch",
}

# =============================================================================
#  QUOTES
# =============================================================================

QUOTES = [
    ("Sun Tzu", "Know thy enemy and know thyself; in a hundred battles, you will never be defeated."),
    ("Sun Tzu", "All warfare is based on deception."),
    ("Sun Tzu", "If you know the enemy and know yourself, you need not fear the result of a hundred battles."),
    ("Sun Tzu", "Let your plans be dark and impenetrable as night, and when you move, fall like a thunderbolt."),
    ("Sun Tzu", "Supreme excellence consists in breaking the enemy's resistance without fighting."),
    ("Sun Tzu", "Appear weak when you are strong, and strong when you are weak."),
    ("Sun Tzu", "The supreme art of war is to subdue the enemy without fighting."),
    ("Sun Tzu", "Move swift as the wind, and closely formed as the wood. Attack like the fire, and be still as the mountain."),
    ("Kevin Mitnick", "Companies spend millions of dollars on firewalls and secure access devices, and it's money wasted. The human element is the weakest link in security."),
    ("Robert Morris", "The key to security is eternal vigilance."),
    ("Bruce Schneier", "Security is not a product, but a process."),
    ("Bruce Schneier", "The internet is a giant machine designed to give people what they want. It's not a utopia. It's not a place."),
    ("Tsun Tzu", "Victorious warriors win first and then go to war, while defeated warriors go to war first and then seek to win."),
    ("Ancient Proverb", "He who has information, has power."),
    ("Marcus Aurelius", "The best revenge is not to be like your enemy."),
    ("Miyamoto Musashi", "Think lightly of yourself and deeply of the world."),
    ("Lao Tzu", "Knowing others is intelligence; knowing yourself is true wisdom."),
    ("Lao Tzu", "A journey of a thousand miles begins with a single step."),
    ("Epictetus", "It's not what happens to you, but how you react to it that matters."),
    ("Anonymous", "Reconnaissance is not hacking. It is intelligence gathering — the oldest art of war."),
    ("Anonymous", "The attacker only needs to be right once. The defender must be right every time."),
    ("Anonymous", "In the digital age, information is the ultimate weapon."),
    ("Heraclitus", "Much learning does not teach understanding."),
    ("Francis Bacon", "Knowledge is power."),
]

# =============================================================================
#  BANNER & UI UTILITIES
# =============================================================================

ASCII_BANNER = r"""
██╗   ██╗██╗███████╗██╗ ██████╗ ███╗   ██╗    ██╗   ██╗██████╗
██║   ██║██║██╔════╝██║██╔═══██╗████╗  ██║    ██║   ██║╚════██╗
██║   ██║██║███████╗██║██║   ██║██╔██╗ ██║    ██║   ██║ █████╔╝
╚██╗ ██╔╝██║╚════██║██║██║   ██║██║╚██╗██║    ╚██╗ ██╔╝██╔═══╝
 ╚████╔╝ ██║███████║██║╚██████╔╝██║ ╚████║     ╚████╔╝ ███████╗
  ╚═══╝  ╚═╝╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═══╝      ╚═══╝  ╚══════╝
"""

def print_banner():
    """Print the startup ASCII banner with a random quote."""
    width = 80
    print(Fore.RED + Style.BRIGHT + ASCII_BANNER)
    print(Fore.RED + "─" * width)
    print(
        Fore.YELLOW + Style.BRIGHT +
        f"  {TOOL_NAME}  ".center(width) +
        Fore.RED + f"  v{VERSION}"
    )
    print(Fore.RED + "─" * width)

    # Random quote
    author, quote = random.choice(QUOTES)
    # Word-wrap quote to 74 chars
    words = quote.split()
    lines, line = [], []
    for w in words:
        if sum(len(x)+1 for x in line) + len(w) > 72:
            lines.append(" ".join(line))
            line = [w]
        else:
            line.append(w)
    if line:
        lines.append(" ".join(line))

    for l in lines:
        print(Fore.CYAN + "  \"" + l)
    print(Fore.CYAN + f"                              — {author}")
    print(Fore.RED + "─" * width)
    print(Fore.WHITE + "  [!] For authorized testing and educational use only.")
    print(Fore.RED + "─" * width + "\n")


def c(color, text, bright=False):
    """Shorthand colorizer."""
    b = Style.BRIGHT if bright else ""
    return color + b + text + Style.RESET_ALL


def print_table(rows, headers, title=None):
    """Pretty-print a simple table."""
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))

    sep = "┼".join("─" * (w + 2) for w in col_widths)
    top = "┬".join("─" * (w + 2) for w in col_widths)
    bot = "┴".join("─" * (w + 2) for w in col_widths)

    if title:
        total_w = sum(col_widths) + 3 * len(col_widths) - 1
        print(Fore.YELLOW + Style.BRIGHT + f"  ┌{'─' * (total_w)}┐")
        print(Fore.YELLOW + Style.BRIGHT + f"  │{title.center(total_w)}│")
        print(Fore.YELLOW + Style.BRIGHT + f"  ├{top}┤")
    else:
        print(Fore.YELLOW + Style.BRIGHT + f"  ┌{top}┐")

    header_row = "│".join(
        f" {Fore.CYAN + Style.BRIGHT + h.center(col_widths[i]) + Style.RESET_ALL + Fore.YELLOW + Style.BRIGHT} "
        for i, h in enumerate(headers)
    )
    print(Fore.YELLOW + Style.BRIGHT + f"  │{header_row}│")
    print(Fore.YELLOW + Style.BRIGHT + f"  ├{sep}┤")

    for row in rows:
        cells = "│".join(
            f" {Fore.WHITE}{str(cell).ljust(col_widths[i])}{Fore.YELLOW + Style.BRIGHT} "
            for i, cell in enumerate(row)
        )
        print(Fore.YELLOW + Style.BRIGHT + f"  │{cells}│")

    print(Fore.YELLOW + Style.BRIGHT + f"  └{bot}┘")


def status(msg, kind="info"):
    """Formatted status line."""
    icons = {
        "info":    Fore.CYAN   + "[*]",
        "ok":      Fore.GREEN  + "[+]",
        "warn":    Fore.YELLOW + "[!]",
        "error":   Fore.RED    + "[-]",
        "open":    Fore.GREEN  + "[OPEN]",
        "closed":  Fore.RED    + "[CLOSED]",
        "verbose": Fore.MAGENTA+ "[~]",
    }
    icon = icons.get(kind, Fore.WHITE + "[?]")
    print(f"  {icon} {Style.RESET_ALL}{msg}")


# =============================================================================
#  PROXY MANAGEMENT
# =============================================================================

class ProxyManager:
    def __init__(self, proxy_file=None):
        self.proxies = []
        self._lock = threading.Lock()
        self._index = 0
        if proxy_file:
            self._load(proxy_file)

    def _load(self, path):
        if not os.path.exists(path):
            status(f"Proxy file '{path}' not found. Proceeding without proxies.", "warn")
            return
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    self.proxies.append(line)
        status(f"Loaded {len(self.proxies)} proxies from {path}", "ok")

    def next_proxy(self):
        if not self.proxies:
            return None
        with self._lock:
            proxy = self.proxies[self._index % len(self.proxies)]
            self._index += 1
        return proxy

    def parse_proxy(self, proxy_str):
        """Parse 'socks5://host:port' or 'host:port' → (type, host, port)."""
        if "://" in proxy_str:
            proto, rest = proxy_str.split("://", 1)
        else:
            proto, rest = "socks5", proxy_str
        host, port = rest.rsplit(":", 1)
        return proto.lower(), host, int(port)


# =============================================================================
#  SCANNER CORE
# =============================================================================

class VisionScanner:
    def __init__(self, target, ports, scan_type="tcp", threads=50,
                 speed="normal", banner_grab=False, verbose=False,
                 proxy_manager=None, output_file=None, output_format="txt"):
        self.target       = target
        self.ports        = ports
        self.scan_type    = scan_type.lower()
        self.threads      = min(threads, 100)
        self.speed        = speed.lower()
        self.banner_grab  = banner_grab
        self.verbose      = verbose
        self.proxy_mgr    = proxy_manager
        self.output_file  = output_file
        self.output_fmt   = output_format.lower().lstrip(".")
        self._lock        = threading.Lock()
        self.results      = {}   # port → {"state": ..., "banner": ...}
        self._stop        = threading.Event()
        self.start_time   = None
        self.end_time     = None

        timeout, self.delay = SPEED_PROFILES.get(self.speed, SPEED_PROFILES["normal"])
        self.timeout = timeout

    # ── Socket factory ────────────────────────────────────────────────────────

    def _make_socket(self, sock_type=socket.SOCK_STREAM):
        proxy = self.proxy_mgr.next_proxy() if self.proxy_mgr else None
        if proxy and HAS_SOCKS:
            proto, host, port = self.proxy_mgr.parse_proxy(proxy)
            s = socks.socksocket(socket.AF_INET, sock_type)
            ptype = socks.SOCKS5 if "5" in proto else socks.SOCKS4
            s.set_proxy(ptype, host, port)
        else:
            s = socket.socket(socket.AF_INET, sock_type)
        s.settimeout(self.timeout)
        return s

    # ── Individual scan methods ───────────────────────────────────────────────

    def _tcp_connect(self, port):
        """Standard TCP Connect scan (works without root)."""
        try:
            s = self._make_socket()
            result = s.connect_ex((self.target, port))
            if result == 0:
                banner = self._grab_banner(s, port) if self.banner_grab else ""
                s.close()
                return "open", banner
            s.close()
            return "closed", ""
        except (socket.timeout, ConnectionRefusedError, OSError):
            return "closed", ""
        except Exception as e:
            if self.verbose:
                status(f"Port {port} error: {e}", "verbose")
            return "error", ""

    def _udp_scan(self, port):
        """UDP scan — inherently unreliable; closed=ICMP unreachable."""
        try:
            s = self._make_socket(socket.SOCK_DGRAM)
            s.sendto(b"\x00" * 8, (self.target, port))
            # Wait briefly for ICMP port-unreachable
            ready = select.select([s], [], [], self.timeout)
            if ready[0]:
                data, _ = s.recvfrom(1024)
                s.close()
                return "open|filtered", ""
            s.close()
            return "open|filtered", ""   # No response = open|filtered for UDP
        except socket.error:
            return "closed", ""
        except Exception:
            return "error", ""

    def _syn_scan(self, port):
        """
        SYN (half-open) scan using raw sockets.
        Requires root. Falls back to TCP connect if unavailable.
        """
        if os.geteuid() != 0:
            return self._tcp_connect(port)
        try:
            # Build raw IP/TCP SYN packet
            s = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_TCP)
            s.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
            s.settimeout(self.timeout)

            src_ip  = socket.gethostbyname(socket.gethostname())
            src_port = random.randint(1024, 65535)
            packet   = self._build_syn(src_ip, self.target, src_port, port)
            s.sendto(packet, (self.target, 0))

            start = time.time()
            while time.time() - start < self.timeout:
                ready = select.select([s], [], [], self.timeout)
                if ready[0]:
                    raw, _ = s.recvfrom(1024)
                    # Parse TCP flags from response
                    ip_hdr_len = (raw[0] & 0x0F) * 4
                    tcp = raw[ip_hdr_len:]
                    if len(tcp) < 14:
                        continue
                    flags = tcp[13]
                    # SYN-ACK = 0x12 → open; RST-ACK = 0x14 → closed
                    if flags & 0x12 == 0x12:
                        s.close()
                        return "open", ""
                    elif flags & 0x04:
                        s.close()
                        return "closed", ""
            s.close()
            return "filtered", ""
        except PermissionError:
            return self._tcp_connect(port)
        except Exception:
            return "error", ""

    def _build_syn(self, src_ip, dst_ip, src_port, dst_port):
        """Construct a raw TCP SYN packet."""
        # IP header
        ip_ihl     = 5
        ip_ver     = 4
        ip_tos     = 0
        ip_tot_len = 0
        ip_id      = random.randint(1, 65535)
        ip_frag_off= 0
        ip_ttl     = 64
        ip_proto   = socket.IPPROTO_TCP
        ip_check   = 0
        ip_saddr   = socket.inet_aton(src_ip)
        ip_daddr   = socket.inet_aton(dst_ip)
        ip_ihl_ver = (ip_ver << 4) | ip_ihl
        ip_header  = struct.pack("!BBHHHBBH4s4s",
                                 ip_ihl_ver, ip_tos, ip_tot_len,
                                 ip_id, ip_frag_off,
                                 ip_ttl, ip_proto, ip_check,
                                 ip_saddr, ip_daddr)
        # TCP header
        tcp_seq    = random.randint(0, 2**32 - 1)
        tcp_ack    = 0
        tcp_doff   = 5
        tcp_flags  = 0x02          # SYN
        tcp_win    = socket.htons(5840)
        tcp_check  = 0
        tcp_urg    = 0
        tcp_off_res= (tcp_doff << 4) | 0
        tcp_header = struct.pack("!HHLLBBHHH",
                                 src_port, dst_port,
                                 tcp_seq, tcp_ack,
                                 tcp_off_res, tcp_flags,
                                 tcp_win, tcp_check, tcp_urg)
        # Pseudo-header for checksum
        placeholder= 0
        tcp_len    = len(tcp_header)
        psh        = struct.pack("!4s4sBBH",
                                 ip_saddr, ip_daddr,
                                 placeholder, ip_proto, tcp_len)
        tcp_check  = self._checksum(psh + tcp_header)
        tcp_header = struct.pack("!HHLLBBHHH",
                                 src_port, dst_port,
                                 tcp_seq, tcp_ack,
                                 tcp_off_res, tcp_flags,
                                 tcp_win, tcp_check, tcp_urg)
        return ip_header + tcp_header

    @staticmethod
    def _checksum(data):
        s = 0
        for i in range(0, len(data) - 1, 2):
            w = (data[i] << 8) + data[i + 1]
            s += w
        if len(data) % 2:
            s += data[-1] << 8
        s = (s >> 16) + (s & 0xFFFF)
        s += (s >> 16)
        return ~s & 0xFFFF

    # ── Banner grabbing ───────────────────────────────────────────────────────

    def _grab_banner(self, sock, port):
        """Attempt to read a service banner from an already-open socket."""
        try:
            # HTTP probe for common web ports
            if port in (80, 8080, 8000, 8888, 8008, 8081, 8082, 8083, 8443):
                sock.sendall(b"HEAD / HTTP/1.0\r\nHost: target\r\n\r\n")
            elif port == 25:
                pass   # SMTP sends banner first
            else:
                sock.sendall(b"\r\n")
            sock.settimeout(1.5)
            banner = sock.recv(1024).decode(errors="replace").strip()
            # Truncate to first 120 chars
            return banner[:120].replace("\r\n", " | ").replace("\n", " | ")
        except Exception:
            return SERVICE_HINTS.get(port, "")

    # ── Scan orchestration ────────────────────────────────────────────────────

    def _scan_port(self, port):
        """Dispatch to the correct scan method and record result."""
        if self._stop.is_set():
            return

        if self.delay > 0:
            time.sleep(self.delay)

        if self.scan_type == "udp":
            state, banner = self._udp_scan(port)
        elif self.scan_type == "syn":
            state, banner = self._syn_scan(port)
        else:
            state, banner = self._tcp_connect(port)

        with self._lock:
            self.results[port] = {"state": state, "banner": banner}

        if state in ("open", "open|filtered"):
            svc = SERVICE_HINTS.get(port, "unknown")
            banner_str = f"  {Fore.CYAN}↳ {banner}" if banner else f"  {Fore.CYAN}↳ {svc}"
            status(
                f"Port {Fore.GREEN + Style.BRIGHT}{port:>5}{Style.RESET_ALL}/"
                f"{self.scan_type.upper():<4}  {Fore.GREEN + Style.BRIGHT}OPEN"
                f"{Style.RESET_ALL}   {banner_str}",
                "ok"
            )
        elif self.verbose and state != "error":
            status(
                f"Port {Fore.RED}{port:>5}{Style.RESET_ALL}/{self.scan_type.upper():<4}  "
                f"{Fore.RED}CLOSED",
                "verbose"
            )

    def run(self):
        """Execute the full scan."""
        self.start_time = datetime.now()
        total = len(self.ports)

        print()
        status(f"Target   : {Fore.YELLOW + Style.BRIGHT}{self.target}", "info")
        status(f"Ports    : {Fore.YELLOW}{total} ports queued", "info")
        status(f"Mode     : {Fore.YELLOW}{self.scan_type.upper()}", "info")
        status(f"Threads  : {Fore.YELLOW}{self.threads}", "info")
        status(f"Speed    : {Fore.YELLOW}{self.speed.capitalize()}", "info")
        status(f"Banners  : {Fore.YELLOW}{'Enabled' if self.banner_grab else 'Disabled'}", "info")
        print(Fore.RED + "  " + "─" * 74)

        # SYN root check
        if self.scan_type == "syn" and os.geteuid() != 0:
            status(
                "SYN scan requires root privileges. Falling back to TCP Connect.",
                "warn"
            )
            self.scan_type = "tcp"

        try:
            with ThreadPoolExecutor(max_workers=self.threads) as executor:
                futures = {executor.submit(self._scan_port, p): p for p in self.ports}
                done = 0
                for future in as_completed(futures):
                    done += 1
                    pct = done * 100 // total
                    bar = ("█" * (pct // 2)).ljust(50)
                    print(
                        f"\r  {Fore.YELLOW}[{Fore.RED}{bar}{Fore.YELLOW}] "
                        f"{Fore.WHITE}{pct:>3}%  {done}/{total}",
                        end="", flush=True
                    )
                    try:
                        future.result()
                    except Exception:
                        pass
        except KeyboardInterrupt:
            self._stop.set()
            print()
            status("Scan interrupted by user (Ctrl+C). Partial results saved.", "warn")

        self.end_time = datetime.now()
        print()

    # ── Summary ───────────────────────────────────────────────────────────────

    def summary(self):
        """Print post-scan summary table and return open ports."""
        elapsed = (self.end_time - self.start_time).total_seconds()
        open_ports = {p: v for p, v in self.results.items()
                      if v["state"] in ("open", "open|filtered")}

        print()
        print(Fore.RED + "  " + "═" * 74)
        print(Fore.RED + Style.BRIGHT + "  SCAN SUMMARY".center(76))
        print(Fore.RED + "  " + "═" * 74)

        rows = [
            ["Target",         self.target],
            ["Scan Type",      self.scan_type.upper()],
            ["Total Ports",    len(self.results)],
            ["Open Ports",     len(open_ports)],
            ["Speed Profile",  self.speed.capitalize()],
            ["Duration",       f"{elapsed:.2f}s"],
            ["Timestamp",      self.start_time.strftime("%Y-%m-%d %H:%M:%S")],
        ]
        print_table(rows, ["Field", "Value"], title=" SCAN STATISTICS ")
        print()

        if open_ports:
            open_rows = [
                [p, self.scan_type.upper(),
                 SERVICE_HINTS.get(p, "unknown"),
                 v["banner"][:50] if v["banner"] else "—"]
                for p, v in sorted(open_ports.items())
            ]
            print_table(open_rows, ["PORT", "PROTO", "SERVICE", "BANNER"],
                        title=" OPEN PORTS ")
        else:
            status("No open ports found.", "warn")

        print()
        return open_ports

    # ── Output ────────────────────────────────────────────────────────────────

    def save_output(self):
        """Save results to .txt or .json file."""
        if not self.output_file:
            return
        open_ports = {p: v for p, v in self.results.items()
                      if v["state"] in ("open", "open|filtered")}

        if self.output_fmt == "json":
            payload = {
                "target":      self.target,
                "scan_type":   self.scan_type,
                "timestamp":   self.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "duration_s":  (self.end_time - self.start_time).total_seconds(),
                "open_ports":  {
                    str(p): {
                        "service": SERVICE_HINTS.get(p, "unknown"),
                        "banner":  v["banner"]
                    }
                    for p, v in sorted(open_ports.items())
                }
            }
            fname = self.output_file if self.output_file.endswith(".json") \
                    else self.output_file + ".json"
            with open(fname, "w") as f:
                json.dump(payload, f, indent=4)
        else:
            fname = self.output_file if self.output_file.endswith(".txt") \
                    else self.output_file + ".txt"
            with open(fname, "w") as f:
                f.write(f"VISION V2 — Scan Report\n")
                f.write(f"Target    : {self.target}\n")
                f.write(f"Scan Type : {self.scan_type.upper()}\n")
                f.write(f"Timestamp : {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Duration  : {(self.end_time - self.start_time).total_seconds():.2f}s\n")
                f.write("=" * 60 + "\n")
                f.write("OPEN PORTS\n")
                f.write("=" * 60 + "\n")
                for p, v in sorted(open_ports.items()):
                    svc = SERVICE_HINTS.get(p, "unknown")
                    f.write(f"  {p:<6}  {self.scan_type.upper():<5}  {svc:<20}  {v['banner']}\n")
        status(f"Results saved → {fname}", "ok")


# =============================================================================
#  PORT PARSING
# =============================================================================

def parse_ports(port_str):
    """
    Parse port string.
    Examples: "80", "22,80,443", "1-1024", "top1000", ""
    """
    if not port_str or port_str.lower() in ("top1000", "default", ""):
        return list(TOP_1000_PORTS)

    ports = set()
    for part in port_str.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            ports.update(range(int(start), int(end) + 1))
        else:
            ports.add(int(part))
    return sorted(ports)


def resolve_target(target):
    """Resolve hostname to IP and validate."""
    try:
        ip = socket.gethostbyname(target)
        return ip
    except socket.gaierror:
        status(f"Cannot resolve target: '{target}'", "error")
        sys.exit(1)


# =============================================================================
#  INTERACTIVE FLOW
# =============================================================================

def prompt(label, default=None, choices=None):
    """Styled input prompt."""
    default_hint = f" [{Fore.CYAN}{default}{Fore.YELLOW}]" if default is not None else ""
    choice_hint  = f" ({'/'.join(choices)})" if choices else ""
    try:
        val = input(
            Fore.YELLOW + f"  ► {label}{choice_hint}{default_hint}: "
            + Fore.WHITE
        ).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        status("Interrupted.", "warn")
        sys.exit(0)
    if not val and default is not None:
        return str(default)
    return val


def interactive_mode():
    """Walk the user through all scan options step by step."""
    print(Fore.RED + Style.BRIGHT + "  ◈ INTERACTIVE CONFIGURATION".center(76))
    print(Fore.RED + "  " + "─" * 74 + "\n")

    # 1. Target
    while True:
        target = prompt("Target IP / Hostname")
        if target:
            break
        status("Target cannot be empty.", "error")

    ip = resolve_target(target)
    if ip != target:
        status(f"Resolved {target} → {ip}", "ok")

    # 2. Port Range
    port_str = prompt("Port range", default="top1000",
                      choices=["22,80,443", "1-65535", "top1000"])
    ports = parse_ports(port_str)
    status(f"{len(ports)} ports queued.", "info")

    # 3. Scan Type
    scan_type = prompt("Scan type", default="tcp", choices=["tcp", "udp", "syn"])
    while scan_type.lower() not in ("tcp", "udp", "syn"):
        status("Invalid scan type. Choose tcp/udp/syn.", "error")
        scan_type = prompt("Scan type", default="tcp", choices=["tcp", "udp", "syn"])
    scan_type = scan_type.lower()

    if scan_type == "syn":
        if os.geteuid() != 0:
            status("SYN scan needs root. Falling back to TCP Connect.", "warn")
            scan_type = "tcp"
        else:
            status("Root detected — SYN scan enabled.", "ok")

    # 4. Threads
    while True:
        threads_str = prompt("Thread count (max 100)", default="50")
        try:
            threads = int(threads_str)
            if 1 <= threads <= 100:
                break
        except ValueError:
            pass
        status("Enter a number between 1 and 100.", "error")

    # 5. Speed
    speed = prompt("Scan speed", default="normal", choices=["slow", "normal", "aggressive"])
    while speed.lower() not in SPEED_PROFILES:
        status("Choose slow / normal / aggressive.", "error")
        speed = prompt("Scan speed", default="normal", choices=["slow", "normal", "aggressive"])
    speed = speed.lower()

    # 6. Advanced options
    print()
    print(Fore.YELLOW + Style.BRIGHT + "  ◈ ADVANCED OPTIONS")
    banner = prompt("Enable banner grabbing?", default="n", choices=["y", "n"]).lower() == "y"
    verbose = prompt("Enable verbose output?", default="n", choices=["y", "n"]).lower() == "y"
    out_fmt  = prompt("Output format", default="txt", choices=["txt", "json"])
    out_file = prompt("Output file name (blank to skip)", default="")

    # 7. Proxy
    proxy_file = prompt("Proxy list path (blank to skip)", default="")
    proxy_mgr  = ProxyManager(proxy_file if proxy_file else None)

    # ── Confirmation Table ────────────────────────────────────────────────────
    print()
    print(Fore.RED + "  " + "═" * 74)
    confirm_rows = [
        ["Target",        f"{target} ({ip})"],
        ["Ports",         f"{len(ports)} ports ({port_str or 'top1000'})"],
        ["Scan Type",     scan_type.upper()],
        ["Threads",       threads],
        ["Speed",         speed.capitalize()],
        ["Banner Grab",   "Yes" if banner else "No"],
        ["Verbose",       "Yes" if verbose else "No"],
        ["Output",        f"{out_file}.{out_fmt}" if out_file else "None"],
        ["Proxies",       f"{len(proxy_mgr.proxies)} loaded" if proxy_mgr.proxies else "None"],
    ]
    print_table(confirm_rows, ["Setting", "Value"], title=" CONFIGURATION REVIEW ")
    print()
    proceed = prompt("Proceed with scan?", default="y", choices=["y", "n"]).lower()
    if proceed != "y":
        status("Scan aborted by user.", "warn")
        sys.exit(0)

    return dict(
        target=ip, ports=ports, scan_type=scan_type, threads=threads,
        speed=speed, banner_grab=banner, verbose=verbose,
        proxy_manager=proxy_mgr,
        output_file=out_file if out_file else None,
        output_format=out_fmt,
    )


# =============================================================================
#  CLI FLAG MODE
# =============================================================================

def build_arg_parser():
    p = argparse.ArgumentParser(
        prog="vision.py",
        description=f"VISION V2 — Advanced Port Scanner v{VERSION}",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    p.add_argument("-t",  "-T",  dest="target",      help="Target IP or hostname")
    p.add_argument("-p",  "-P",  dest="ports",        help="Ports: '80', '1-1024', '22,80,443' (default: top1000)")
    p.add_argument("-st", "-ST", dest="scan_type",    default="tcp",
                   choices=["tcp","udp","syn"],        help="Scan type (default: tcp)")
    p.add_argument("-pr", "-PR", dest="proxy",        help="Path to proxies.txt")
    p.add_argument("-tc", "-TC", dest="threads",      type=int, default=50, help="Thread count 1-100 (default: 50)")
    p.add_argument("-sp", "-SP", dest="speed",        default="normal",
                   choices=["slow","normal","aggressive"], help="Scan speed")
    p.add_argument("-v",  "-V",  dest="verbose",      action="store_true", help="Verbose output")
    p.add_argument("-b",  "-B",  dest="banner",       action="store_true", help="Banner grabbing")
    p.add_argument("-o",  "-O",  dest="output",       help="Output file name (no extension)")
    p.add_argument("-of", "-OF", dest="output_format",default="txt",
                   choices=["txt","json"],             help="Output format (default: txt)")
    return p


def cli_mode(args):
    """Build scanner config from CLI args."""
    if not args.target:
        status("No target specified. Use -t <target>.", "error")
        sys.exit(1)
    ip     = resolve_target(args.target)
    ports  = parse_ports(args.ports)
    proxy_mgr = ProxyManager(args.proxy) if args.proxy else ProxyManager()

    status(f"Target resolved: {args.target} → {ip}", "ok")
    status(f"{len(ports)} ports queued.", "info")

    return dict(
        target=ip, ports=ports, scan_type=args.scan_type,
        threads=args.threads, speed=args.speed,
        banner_grab=args.banner, verbose=args.verbose,
        proxy_manager=proxy_mgr,
        output_file=args.output,
        output_format=args.output_format,
    )


# =============================================================================
#  POST-SCAN MENU
# =============================================================================

def post_scan_menu(config):
    """Offer rerun options after a completed scan."""
    print()
    print(Fore.RED + "  " + "═" * 74)
    print(Fore.YELLOW + Style.BRIGHT + "  ◈ WHAT'S NEXT?")
    print(Fore.WHITE + "    1. Run again with same settings")
    print(Fore.WHITE + "    2. Rerun in Slow Mode (firewall bypass)")
    print(Fore.WHITE + "    3. Exit")
    print()
    choice = prompt("Choice", default="3", choices=["1", "2", "3"])
    if choice == "1":
        return config
    elif choice == "2":
        new_cfg = dict(config)
        new_cfg["speed"] = "slow"
        status("Switching to Slow Mode for stealth firewall bypass...", "warn")
        return new_cfg
    else:
        status("Goodbye. Stay vigilant.", "info")
        sys.exit(0)


# =============================================================================
#  ENTRYPOINT
# =============================================================================

def run_scan(config):
    """Instantiate and run a VisionScanner from a config dict."""
    scanner = VisionScanner(**config)
    scanner.run()
    scanner.summary()
    if config.get("output_file"):
        scanner.save_output()
    return scanner


def main():
    print_banner()

    parser = build_arg_parser()
    args, _ = parser.parse_known_args()

    # Determine mode
    if args.target:
        config = cli_mode(args)
    else:
        config = interactive_mode()

    # Main scan loop
    while True:
        try:
            run_scan(config)
        except KeyboardInterrupt:
            print()
            status("Scan interrupted (Ctrl+C).", "warn")

        config = post_scan_menu(config)


if __name__ == "__main__":
    main()
