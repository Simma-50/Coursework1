import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import threading
import requests
import urllib.parse as urlparse
import re
import socket
from colorama import Fore, init

init(autoreset=True)

# Import the enumeration functions you provided or paste them here (get_ip, get_headers, etc.)


def check_url(url):
    if not url.startswith("http://") and not url.startswith("https://"):
        return "http://" + url
    return url

def get_ip(domain):
    try:
        ip = socket.gethostbyname(domain)
        return f"[+] IP Address: {ip}\n"
    except socket.gaierror:
        return "[x] Could not resolve IP (DNS lookup failed).\n"

def get_headers(url, mode):
    output = "\n[+] HTTP Headers:\n"
    try:
        res = requests.get(url, timeout=3)
        headers = res.headers
        if mode in ["standard", "all"]:
            for k, v in headers.items():
                output += f"{k}: {v}\n"
        if mode in ["custom", "all"]:
            custom = ["Server", "X-Powered-By", "Content-Security-Policy"]
            output += "\n[+] Custom Headers:\n"
            for header in custom:
                if header in headers:
                    output += f"{header}: {headers[header]}\n"
    except Exception as e:
        output += f"[x] Failed to get headers: {e}\n"
    return output

def login_detect(url):
    output = "\n[+] Login Page Detection:\n"
    try:
        res = requests.get(url, timeout=3)
        forms = re.findall(r"<form", res.text, re.IGNORECASE)
        if forms:
            output += f"[✓] Found {len(forms)} form(s) at {url}\n"
        else:
            output += f"[x] No forms found at {url}\n"
    except Exception as e:
        output += f"[x] Error detecting forms: {e}\n"
    return output

def subdomain_enum(base_url, wordlist, verbose):
    output = "\n[+] Subdomain Enumeration:\n"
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
                        output += f"[✓] {full_url}\n"
                    elif verbose == "true":
                        output += f"[x] {full_url} - {res.status_code}\n"
                except:
                    if verbose == "true":
                        output += f"[x] {full_url} - failed\n"
    except FileNotFoundError:
        output += "[x] Wordlist not found.\n"
    return output

def dir_enum(base_url, wordlist, verbose):
    output = "\n[+] Directory Enumeration:\n"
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
                        output += f"[✓] {full_url}\n"
                    elif verbose == "true":
                        output += f"[x] {full_url} - {res.status_code}\n"
                except:
                    if verbose == "true":
                        output += f"[x] {full_url} - failed\n"
    except FileNotFoundError:
        output += "[x] Wordlist not found.\n"
    return output

def spider(url):
    output = "\n[+] Spidering URLs:\n"
    try:
        res = requests.get(url, timeout=3)
        links = re.findall(r'href=[\'"]?([^\'" >]+)', res.text)
        for link in set(links):
            parsed = urlparse.urljoin(url, link)
            output += f"{parsed}\n"
    except Exception as e:
        output += f"[x] Spidering failed: {e}\n"
    return output

def port_scan(domain, full_scan=False):
    output = ""
    if full_scan:
        output += "\n[+] Full Port Scan (0–65535):\n"
        try:
            ip = socket.gethostbyname(domain)
            for port in range(0, 65536):
                try:
                    sock = socket.socket()
                    sock.settimeout(0.05)
                    result = sock.connect_ex((ip, port))
                    if result == 0:
                        output += f"[✓] Open: {port}\n"
                    sock.close()
                except:
                    pass
        except:
            output += "[x] Failed to resolve domain or scan.\n"
    else:
        output += "\n[+] Quick Port Scan (Top Ports):\n"
        common_ports = [21, 22, 23, 25, 53, 80, 110, 143, 443, 3306, 8080]
        try:
            ip = socket.gethostbyname(domain)
            for port in common_ports:
                sock = socket.socket()
                sock.settimeout(0.3)
                result = sock.connect_ex((ip, port))
                if result == 0:
                    output += f"[✓] Open: {port}\n"
                sock.close()
        except:
            output += "[x] Failed to resolve domain or scan ports.\n"
    return output

# GUI Application
class EnumToolGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Website Enumeration Tool")
        self.root.geometry("800x600")

        # URL Input
        ttk.Label(root, text="Target URL / Domain:").pack(anchor='w', padx=10, pady=5)
        self.url_entry = ttk.Entry(root, width=60)
        self.url_entry.pack(anchor='w', padx=10)

        # Wordlist Input
        ttk.Label(root, text="Wordlist File (for subdomain or dir enumeration):").pack(anchor='w', padx=10, pady=5)
        frame_wordlist = ttk.Frame(root)
        frame_wordlist.pack(anchor='w', padx=10)
        self.wordlist_entry = ttk.Entry(frame_wordlist, width=50)
        self.wordlist_entry.pack(side='left')
        ttk.Button(frame_wordlist, text="Browse", command=self.browse_wordlist).pack(side='left', padx=5)

        # Scan Mode Selection
        ttk.Label(root, text="Scan Mode:").pack(anchor='w', padx=10, pady=5)
        self.mode_var = tk.StringVar(value="all")
        mode_options = ["sub", "dir", "spy", "all"]
        self.mode_combo = ttk.Combobox(root, textvariable=self.mode_var, values=mode_options, state="readonly", width=10)
        self.mode_combo.pack(anchor='w', padx=10)

        # Header mode
        ttk.Label(root, text="Header Mode:").pack(anchor='w', padx=10, pady=5)
        self.header_var = tk.StringVar(value="none")
        header_options = ["none", "custom", "standard", "all"]
        self.header_combo = ttk.Combobox(root, textvariable=self.header_var, values=header_options, state="readonly", width=10)
        self.header_combo.pack(anchor='w', padx=10)

        # Checkbuttons
        self.verbose_var = tk.BooleanVar()
        self.ip_var = tk.BooleanVar()
        self.login_var = tk.BooleanVar()
        self.portscan_var = tk.BooleanVar()
        self.fullportscan_var = tk.BooleanVar()

        chk_frame = ttk.Frame(root)
        chk_frame.pack(anchor='w', padx=10, pady=5)

        ttk.Checkbutton(chk_frame, text="Verbose Output", variable=self.verbose_var).pack(side='left', padx=5)
        ttk.Checkbutton(chk_frame, text="Show IP Address", variable=self.ip_var).pack(side='left', padx=5)
        ttk.Checkbutton(chk_frame, text="Login Detection", variable=self.login_var).pack(side='left', padx=5)
        ttk.Checkbutton(chk_frame, text="Port Scan", variable=self.portscan_var).pack(side='left', padx=5)
        ttk.Checkbutton(chk_frame, text="Full Port Scan", variable=self.fullportscan_var).pack(side='left', padx=5)

        # Run button
        ttk.Button(root, text="Run Scan", command=self.run_scan_thread).pack(pady=10)

        # Output box
        self.output_text = scrolledtext.ScrolledText(root, height=20, width=95)
        self.output_text.pack(padx=10, pady=5)

    def browse_wordlist(self):
        filename = filedialog.askopenfilename(title="Select Wordlist File")
        if filename:
            self.wordlist_entry.delete(0, tk.END)
            self.wordlist_entry.insert(0, filename)

    def run_scan_thread(self):
        # Run scan in separate thread to avoid freezing GUI
        thread = threading.Thread(target=self.run_scan)
        thread.start()

    def run_scan(self):
        self.output_text.delete(1.0, tk.END)
        url_input = self.url_entry.get().strip()
        if not url_input:
            messagebox.showerror("Input Error", "Please enter a target URL or domain.")
            return

        url = check_url(url_input)
        domain = urlparse.urlparse(url).hostname

        verbose = "true" if self.verbose_var.get() else "false"
        header_mode = self.header_var.get()
        if header_mode == "none":
            header_mode = None

        # Collect output
        output = f"=== Website Enumeration Tool Output ===\nTarget: {url}\n"

        if self.ip_var.get():
            output += get_ip(domain)

        if header_mode:
            output += get_headers(url, header_mode)

        if self.login_var.get():
            output += login_detect(url)

        mode = self.mode_var.get()
        wordlist = self.wordlist_entry.get()

        if mode in ["sub", "all"] and wordlist:
            output += subdomain_enum(url, wordlist, verbose)

        if mode in ["dir", "all"] and wordlist:
            output += dir_enum(url, wordlist, verbose)

        if mode in ["spy", "all"]:
            output += spider(url)

        if self.portscan_var.get():
            full_scan = self.fullportscan_var.get()
            output += port_scan(domain, full_scan)

        # Update output box
        self.output_text.insert(tk.END, output)
        self.output_text.see(tk.END)


if __name__ == "__main__":
    root = tk.Tk()
    app = EnumToolGUI(root)
    root.mainloop()

