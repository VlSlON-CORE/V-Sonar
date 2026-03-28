# 👁 VISION V2 — Advanced CLI Port Scanner

```
██╗   ██╗██╗███████╗██╗ ██████╗ ███╗   ██╗    ██╗   ██╗██████╗
██║   ██║██║██╔════╝██║██╔═══██╗████╗  ██║    ██║   ██║╚════██╗
██║   ██║██║███████╗██║██║   ██║██╔██╗ ██║    ██║   ██║ █████╔╝
╚██╗ ██╔╝██║╚════██║██║██║   ██║██║╚██╗██║    ╚██╗ ██╔╝██╔═══╝
 ╚████╔╝ ██║███████║██║╚██████╔╝██║ ╚████║     ╚████╔╝ ███████╗
  ╚═══╝  ╚═╝╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═══╝      ╚═══╝  ╚══════╝
```

> *"Know thy enemy and know thyself; in a hundred battles, you will never be defeated."*  
> — Sun Tzu

**Version:** 2.0.0  
**Platform:** Linux · Termux (Android)  
**Language:** Python 3.8+

---

## ⚠️ Legal Disclaimer

> Vision V2 is designed **for authorized penetration testing, network administration, and educational use only.**  
> Scanning systems without explicit written permission from the owner is **illegal** in most jurisdictions.  
> The author assumes **no liability** for misuse of this tool.

---

## ✨ Features

| Feature | Details |
|---|---|
| **Dual-Mode** | Interactive guided flow or direct CLI flags |
| **Scan Types** | TCP Connect · UDP · SYN (raw socket, root required) |
| **Multithreading** | Up to 100 threads via `ThreadPoolExecutor` |
| **Speed Profiles** | Slow (stealthy) · Normal · Aggressive |
| **Banner Grabbing** | Captures service version headers on open ports |
| **Proxy Rotation** | SOCKS4/5 proxy support via `PySocks` |
| **Output Formats** | `.txt` report or structured `.json` |
| **Post-Scan Menu** | Rerun, slow-mode firewall bypass, or exit |
| **Colorized UI** | Full `colorama` powered terminal interface |
| **Top-1000 Ports** | Default scans the most impactful ports |

---

## 📦 Installation

### Linux (Debian/Ubuntu/Kali)

```bash
# 1. Clone or download the project
git clone https://github.com/yourname/vision-v2.git
cd vision-v2

# 2. Install dependencies
pip3 install -r requirements.txt

# 3. Make executable
chmod +x vision.py

# 4. Run
python3 vision.py
```

### Termux (Android)

```bash
# 1. Update packages
pkg update && pkg upgrade

# 2. Install Python
pkg install python

# 3. Install pip dependencies
pip install -r requirements.txt

# 4. Run
python vision.py
```

> **SYN Scan on Termux:**  
> Raw socket SYN scans require root. On a rooted device, prefix with `su -c`.  
> Without root, Vision V2 automatically falls back to TCP Connect.

---

## 🚀 Usage

### Interactive Mode

Run without any flags to enter the guided step-by-step configuration:

```bash
python3 vision.py
```

You will be prompted for:
1. **Target** — IP address or hostname
2. **Port Range** — e.g. `80`, `1-1024`, `22,80,443` or press Enter for Top-1000
3. **Scan Type** — `tcp` / `udp` / `syn`
4. **Thread Count** — 1–100 (recommended: 50)
5. **Speed** — `slow` / `normal` / `aggressive`
6. **Banner Grabbing** — `y/n`
7. **Verbose Output** — `y/n`
8. **Output Format** — `txt` / `json`
9. **Output File Name** — leave blank to skip
10. **Proxy List Path** — leave blank to skip

A **confirmation table** is shown before scanning begins.

---

### CLI Flag Mode

Run directly with flags — ideal for scripting and automation:

```bash
python3 vision.py -t 192.168.1.1 -p 1-1024 -st tcp -tc 75 -sp aggressive -b -v -o report -of json
```

---

## 🏁 Flags Reference

| Flag | Long Form | Description | Default |
|------|-----------|-------------|---------|
| `-t` | `-T` | Target IP address or hostname | *(required)* |
| `-p` | `-P` | Port range: `80`, `1-1024`, `22,80,443` | top1000 |
| `-st` | `-ST` | Scan type: `tcp`, `udp`, `syn` | `tcp` |
| `-pr` | `-PR` | Path to `proxies.txt` file | *(none)* |
| `-tc` | `-TC` | Thread count (max 100) | `50` |
| `-sp` | `-SP` | Speed: `slow`, `normal`, `aggressive` | `normal` |
| `-v` | `-V` | Enable verbose output (show closed ports) | `false` |
| `-b` | `-B` | Enable banner grabbing on open ports | `false` |
| `-o` | `-O` | Output file name (no extension) | *(none)* |
| `-of` | `-OF` | Output format: `txt` or `json` | `txt` |

---

## 🎯 Usage Examples

### Quick TCP scan of a single host
```bash
python3 vision.py -t 10.10.10.5
```

### Scan specific ports with banner grabbing
```bash
python3 vision.py -t scanme.nmap.org -p 22,80,443,8080 -b
```

### Full aggressive scan with JSON output
```bash
python3 vision.py -t 192.168.0.1 -p 1-65535 -st tcp -tc 100 -sp aggressive -b -v -o full_scan -of json
```

### Stealth scan through proxies (slow mode)
```bash
python3 vision.py -t 10.0.0.1 -pr proxies.txt -sp slow -tc 10 -o stealth_report
```

### SYN scan (requires root/sudo)
```bash
sudo python3 vision.py -t 192.168.1.100 -st syn -p 1-1024 -tc 50
```

### UDP scan of DNS/SNMP ports
```bash
python3 vision.py -t 192.168.1.1 -st udp -p 53,67,68,123,161,162,500
```

---

## ⚡ Scan Speed Profiles

| Profile | Timeout | Delay Between Scans | Use Case |
|---------|---------|---------------------|----------|
| `slow` | 3.0s | 0.5s | IDS/firewall evasion, stealthy recon |
| `normal` | 1.5s | 0.05s | Balanced speed and reliability |
| `aggressive` | 0.5s | 0s | Maximum speed, internal networks |

---

## 🔌 Proxy Setup

Populate `proxies.txt` with one proxy per line:

```
socks5://127.0.0.1:1080
socks5://45.76.100.10:1080
socks4://192.168.1.10:4145
```

Vision V2 rotates through proxies in round-robin order.  
Sources for free proxies: [spys.one](https://spys.one) · [socks-proxy.net](https://www.socks-proxy.net)

> **Note:** Free public proxies are often slow or unreliable. For professional use, deploy your own SOCKS5 proxy (e.g. via SSH tunnel: `ssh -D 1080 user@server`).

---

## 📂 Output Files

### Text Report (`.txt`)
```
VISION V2 — Scan Report
Target    : 192.168.1.1
Scan Type : TCP
Timestamp : 2025-01-15 14:32:10
Duration  : 12.45s
============================================================
OPEN PORTS
============================================================
  22     TCP    SSH                  SSH-2.0-OpenSSH_8.9p1
  80     TCP    HTTP                 HTTP/1.1 200 OK Server: nginx
  443    TCP    HTTPS                
```

### JSON Report (`.json`)
```json
{
    "target": "192.168.1.1",
    "scan_type": "tcp",
    "timestamp": "2025-01-15 14:32:10",
    "duration_s": 12.45,
    "open_ports": {
        "22":  { "service": "SSH",   "banner": "SSH-2.0-OpenSSH_8.9p1" },
        "80":  { "service": "HTTP",  "banner": "HTTP/1.1 200 OK" },
        "443": { "service": "HTTPS", "banner": "" }
    }
}
```

---

## 🏗 Project Structure

```
vision-v2/
├── vision.py          # Main scanner script
├── requirements.txt   # Python dependencies
├── proxies.txt        # Proxy list template
├── quotes.txt         # Wisdom quotes collection
└── README.md          # This file
```

---

## 🔬 Scan Type Details

### TCP Connect (`-st tcp`)
Standard three-way handshake scan. Works on all platforms without elevated privileges. Most compatible but leaves full connection logs on the target.

### UDP (`-st udp`)
Sends empty UDP datagrams and listens for ICMP port-unreachable responses. Inherently unreliable; open ports are reported as `open|filtered` due to UDP's stateless nature. Significantly slower than TCP.

### SYN / Half-Open (`-st syn`) ⚠️ Root Required
Sends a raw TCP SYN packet and inspects the response:
- `SYN-ACK` → **open**
- `RST-ACK` → **closed**
- No response → **filtered**

Because the connection is never completed, SYN scans are stealthier and avoid application-level logging. **Requires root/sudo on Linux.**  
On Termux without root, Vision V2 automatically falls back to TCP Connect and warns the user.

---

## 🛠 Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: colorama` | `pip3 install colorama` |
| `ModuleNotFoundError: socks` | `pip3 install PySocks` |
| SYN scan → falls back to TCP | Run with `sudo` / as root |
| All ports show closed | Firewall may be blocking; try `slow` speed profile |
| Proxy not working | Verify SOCKS proxy is live and format is `socks5://host:port` |
| Termux permission error | `pkg install python` and re-run |

---

## 📜 License

MIT License — free to use, modify, and distribute.  
**Always obtain explicit written authorization before scanning any system.**

---

*"Victorious warriors win first and then go to war." — Sun Tzu*
