import requests
import argparse
from colorama import Fore, init
import urllib.parse as urlparse
import re
import socket
import sys
from tqdm import tqdm  # For progress bar during full port scan

# Initialize colorama for colored terminal output and auto-reset color after each print
init(autoreset=True)

# Function to print banner on program start
def print_banner():
    print(Fore.CYAN + "\n=== Website Enumeration Tool ===" + Fore.RESET)
    print(Fore.YELLOW + "[!] For ethical testing only!\n" + Fore.RESET)

# === Utility Functions ===

# Checks if URL starts with http:// or https://; if not, prepend http://
def check_url(url):
    if not url.startswith("http://") and not url.startswith("https://"):
        return "http://" + url
    return url

# Resolves domain name to IP address and prints it
def get_ip(domain):
    try:
        ip = socket.gethostbyname(domain)  # DNS lookup
        print(Fore.GREEN + f"[+] IP Address: {ip}" + Fore.RESET)
    except socket.gaierror:
        print(Fore.RED + "[x] Could not resolve IP (DNS lookup failed)." + Fore.RESET)

# Fetches HTTP headers from the given URL and prints them according to the mode
def get_headers(url, mode):
    print(Fore.GREEN + "\n[+] HTTP Headers:" + Fore.RESET)
    try:
        res = requests.get(url, timeout=3)
        headers = res.headers
        if mode in ["standard", "all"]:
            for k, v in headers.items():
                print(Fore.CYAN + f"{k}: {v}" + Fore.RESET)
        if mode in ["custom", "all"]:
            custom = ["Server", "X-Powered-By", "Content-Security-Policy"]
            print(Fore.YELLOW + "\n[+] Custom Headers:" + Fore.RESET)
            for header in custom:
                if header in headers:
                    print(Fore.CYAN + f"{header}: {headers[header]}" + Fore.RESET)
    except Exception as e:
        print(Fore.RED + f"[x] Failed to get headers: {e}" + Fore.RESET)

# Detects if there are any HTML forms (like login forms) on the page
def login_detect(url):
    print(Fore.GREEN + "\n[+] Login Page Detection:" + Fore.RESET)
    try:
        res = requests.get(url, timeout=3)
        forms = re.findall(r"<form", res.text, re.IGNORECASE)
        if forms:
            print(Fore.CYAN + f"[✓] Found {len(forms)} form(s) at {url}" + Fore.RESET)
        else:
            print(Fore.YELLOW + f"[x] No forms found at {url}" + Fore.RESET)
    except Exception as e:
        print(Fore.RED + f"[x] Error detecting forms: {e}" + Fore.RESET)

# Subdomain enumeration using a wordlist file
def subdomain_enum(base_url, wordlist, verbose):
    print(Fore.GREEN + "\n[+] Subdomain Enumeration:" + Fore.RESET)
    domain = urlparse.urlparse(base_url).netloc
    try:
        with open(wordlist, "r") as file:
            for line in file:
                sub = line.strip()
                if not sub:
                    continue
                full_url = f"http://{sub}.{domain}"
                try:
                    res = requests.get(full_url, timeout=2)
                    if res.status_code == 200:
                        print(Fore.GREEN + f"[✓] {full_url}" + Fore.RESET)
                    elif verbose == "true":
                        print(Fore.YELLOW + f"[x] {full_url} - {res.status_code}" + Fore.RESET)
                except:
                    if verbose == "true":
                        print(Fore.RED + f"[x] {full_url} - failed" + Fore.RESET)
    except FileNotFoundError:
        print(Fore.RED + "[x] Wordlist not found." + Fore.RESET)

# Directory enumeration using a wordlist file
def dir_enum(base_url, wordlist, verbose):
    print(Fore.GREEN + "\n[+] Directory Enumeration:" + Fore.RESET)
    try:
        with open(wordlist, "r") as file:
            for line in file:
                directory = line.strip()
                if not directory:
                    continue
                full_url = f"{base_url.rstrip('/')}/{directory}"
                try:
                    res = requests.get(full_url, timeout=2)
                    if res.status_code == 200:
                        print(Fore.GREEN + f"[✓] {full_url}" + Fore.RESET)
                    elif verbose == "true":
                        print(Fore.YELLOW + f"[x] {full_url} - {res.status_code}" + Fore.RESET)
                except:
                    if verbose == "true":
                        print(Fore.RED + f"[x] {full_url} - failed" + Fore.RESET)
    except FileNotFoundError:
        print(Fore.RED + "[x] Wordlist not found." + Fore.RESET)

# Basic spidering: extracts all links on the page
def spider(url):
    print(Fore.GREEN + "\n[+] Spidering URLs:" + Fore.RESET)
    try:
        res = requests.get(url, timeout=3)
        links = re.findall(r'href=[\'"]?([^\'" >]+)', res.text)
        for link in set(links):
            parsed = urlparse.urljoin(url, link)
            print(Fore.CYAN + parsed + Fore.RESET)
    except Exception as e:
        print(Fore.RED + f"[x] Spidering failed: {e}" + Fore.RESET)

# Port scanning function
def port_scan(domain, full_scan=False):
    if full_scan:
        print(Fore.GREEN + "\n[+] Full Port Scan (0–65535):" + Fore.RESET)
        try:
            ip = socket.gethostbyname(domain)
            for port in tqdm(range(0, 65536), desc="Scanning Ports", unit="port"):
                try:
                    sock = socket.socket()
                    sock.settimeout(0.05)
                    result = sock.connect_ex((ip, port))
                    if result == 0:
                        print(Fore.CYAN + f"\n[✓] Open: {port}" + Fore.RESET)
                    sock.close()
                except:
                    pass
        except:
            print(Fore.RED + "[x] Failed to resolve domain or scan." + Fore.RESET)
    else:
        print(Fore.GREEN + "\n[+] Quick Port Scan (Top Ports):" + Fore.RESET)
        common_ports = [21, 22, 23, 25, 53, 80, 110, 143, 443, 3306, 8080]
        try:
            ip = socket.gethostbyname(domain)
            for port in common_ports:
                sock = socket.socket()
                sock.settimeout(0.3)
                result = sock.connect_ex((ip, port))
                if result == 0:
                    print(Fore.CYAN + f"[✓] Open: {port}" + Fore.RESET)
                sock.close()
        except:
            print(Fore.RED + "[x] Failed to resolve domain or scan ports." + Fore.RESET)

# Function to parse CLI arguments with argparse
def get_arguments():
    parser = argparse.ArgumentParser(description="Website Enumeration Tool")
    parser.add_argument("-u", "--url", help="Target domain (e.g. example.com)")
    parser.add_argument("-w", "--wordlist", help="Wordlist file for enumeration")
    parser.add_argument("-m", "--mode", help="Scan mode: sub, dir, spy, or all", choices=["sub", "dir", "spy", "all"])
    parser.add_argument("-v", "--verbose", help="Verbose output", choices=["true", "false"], default="false")
    parser.add_argument("-i", "--ipaddress", help="Show IP address", choices=["true", "false"], default="false")
    parser.add_argument("-r", "--header", help="Header mode: custom, standard, all")
    parser.add_argument("-l", "--login-detection", help="Detect login forms", choices=["true", "false"], default="false")
    parser.add_argument("-p", "--port-scan", help="Perform port scan", choices=["true", "false"], default="false")
    parser.add_argument("--full-port-scan", help="Scan all ports (0–65535)", choices=["true", "false"], default="false")
    return parser.parse_args()

# === MAIN EXECUTION ===
if __name__ == "__main__":
    print_banner()
    args = get_arguments()

    if not args.url:
        print(Fore.RED + "[x] No arguments provided. Use -h for help." + Fore.RESET)
        sys.exit()

    url = check_url(args.url)

    if args.ipaddress == "true":
        get_ip(urlparse.urlparse(url).hostname)

    if args.header:
        get_headers(url, args.header)

    if args.login_detection == "true":
        login_detect(url)

    if args.mode in ["sub", "all"] and args.wordlist:
        subdomain_enum(url, args.wordlist, args.verbose)

    if args.mode in ["dir", "all"] and args.wordlist:
        dir_enum(url, args.wordlist, args.verbose)

    if args.mode in ["spy", "all"]:
        spider(url)

    if args.port_scan == "true":
        full_scan = True if args.full_port_scan == "true" else False
        port_scan(urlparse.urlparse(url).hostname, full_scan)

