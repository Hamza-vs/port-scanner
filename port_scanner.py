import socket
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

def scan_port(host, port, timeout=1.0):
    """Attempt to connect to host:port. Returns (port, is_open, service_name_or_none)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        try:
            result = s.connect_ex((host, port))
            if result == 0:
                # Try to map a known service name; fallback to None
                try:
                    service = socket.getservbyport(port)
                except Exception:
                    service = None
                return (port, True, service)
            else:
                return (port, False, None)
        except Exception:
            return (port, False, None)

def parse_ports(port_range_str):
    """Parse port range string like '1-1024' or comma separated single ports '22,80,443'"""
    ports = set()
    parts = port_range_str.split(',')
    for part in parts:
        part = part.strip()
        if '-' in part:
            start, end = part.split('-', 1)
            ports.update(range(int(start), int(end) + 1))
        else:
            ports.add(int(part))
    return sorted(ports)

def main():
    parser = argparse.ArgumentParser(description="Educational Python Port Scanner (use responsibly)")
    parser.add_argument("host", help="Target hostname or IP (must be authorized)")
    parser.add_argument("-p", "--ports", default="1-1024",
                        help="Ports to scan. Examples: '1-1024' or '22,80,443' or '20-25,80,443'")
    parser.add_argument("-t", "--threads", type=int, default=100, help="Number of concurrent threads")
    parser.add_argument("--timeout", type=float, default=1.0, help="Socket timeout in seconds")
    args = parser.parse_args()

    try:
        ip = socket.gethostbyname(args.host)
    except Exception as e:
        print(f"Could not resolve host {args.host}: {e}")
        return

    ports = parse_ports(args.ports)
    print(f"Scanning {args.host} ({ip}) -- {len(ports)} ports -- threads={args.threads} timeout={args.timeout}")
    start_time = datetime.now()

    open_ports = []
    with ThreadPoolExecutor(max_workers=args.threads) as executor:
        future_to_port = {executor.submit(scan_port, ip, port, args.timeout): port for port in ports}
        for future in as_completed(future_to_port):
            port = future_to_port[future]
            try:
                p, is_open, service = future.result()
            except Exception:
                continue
            if is_open:
                open_ports.append((p, service))
                svc = f" ({service})" if service else ""
                print(f"[+] Port {p} is OPEN{svc}")

    duration = (datetime.now() - start_time).total_seconds()
    print("\n--- Scan complete ---")
    if open_ports:
        print("Open ports found:")
        for p, svc in sorted(open_ports):
            svc_txt = svc if svc else "-"
            print(f"  - {p}  service: {svc_txt}")
    else:
        print("No open ports found.")
    print(f"Elapsed time: {duration:.2f}s")

if __name__ == "__main__":
    main()