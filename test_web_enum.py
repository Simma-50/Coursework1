import unittest
from unittest.mock import patch, mock_open, MagicMock
import web_enum  # assuming your script is saved as web_enum.py
import socket

class TestWebEnum(unittest.TestCase):
    # Test check_url adds http:// if missing
    def test_check_url(self):
        self.assertEqual(web_enum.check_url("example.com"), "http://example.com")
        self.assertEqual(web_enum.check_url("http://example.com"), "http://example.com")
        self.assertEqual(web_enum.check_url("https://example.com"), "https://example.com")

    # Test get_ip prints correct IP or error
    @patch('socket.gethostbyname')
    def test_get_ip_success(self, mock_gethost):
        mock_gethost.return_value = "1.2.3.4"
        with patch('builtins.print') as mock_print:
            web_enum.get_ip("example.com")
            mock_print.assert_any_call(web_enum.Fore.GREEN + "[+] IP Address: 1.2.3.4" + web_enum.Fore.RESET)

    @patch('socket.gethostbyname', side_effect=socket.gaierror)
    def test_get_ip_failure(self, mock_gethost
                            ):
        with patch('builtins.print') as mock_print:
            web_enum.get_ip("bad.domain")
            mock_print.assert_any_call(web_enum.Fore.RED + "[x] Could not resolve IP (DNS lookup failed)." + web_enum.Fore.RESET)

    # Test get_headers prints headers or error
    @patch('requests.get')
    def test_get_headers_standard(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.headers = {'Content-Type': 'text/html', 'Server': 'nginx'}
        mock_get.return_value = mock_resp
        with patch('builtins.print') as mock_print:
            web_enum.get_headers("http://example.com", "standard")
            mock_print.assert_any_call(web_enum.Fore.CYAN + "Content-Type: text/html" + web_enum.Fore.RESET)
            mock_print.assert_any_call(web_enum.Fore.CYAN + "Server: nginx" + web_enum.Fore.RESET)

    @patch('requests.get', side_effect=Exception("Fail"))
    def test_get_headers_exception(self, mock_get):
        with patch('builtins.print') as mock_print:
            web_enum.get_headers("http://example.com", "all")
            mock_print.assert_any_call(web_enum.Fore.RED + "[x] Failed to get headers: Fail" + web_enum.Fore.RESET)

    # Test login_detect finds forms or not
    @patch('requests.get')
    def test_login_detect_found(self, mock_get):
        mock_get.return_value.text = "<html><form></form></html>"
        with patch('builtins.print') as mock_print:
            web_enum.login_detect("http://example.com")
            mock_print.assert_any_call(web_enum.Fore.CYAN + "[✓] Found 1 form(s) at http://example.com" + web_enum.Fore.RESET)

    @patch('requests.get')
    def test_login_detect_none(self, mock_get):
        mock_get.return_value.text = "<html>No forms here</html>"
        with patch('builtins.print') as mock_print:
            web_enum.login_detect("http://example.com")
            mock_print.assert_any_call(web_enum.Fore.YELLOW + "[x] No forms found at http://example.com" + web_enum.Fore.RESET)

    @patch('requests.get', side_effect=Exception("Error"))
    def test_login_detect_exception(self, mock_get):
        with patch('builtins.print') as mock_print:
            web_enum.login_detect("http://example.com")
            mock_print.assert_any_call(web_enum.Fore.RED + "[x] Error detecting forms: Error" + web_enum.Fore.RESET)

    # Test subdomain_enum with mocked file and requests.get
    @patch("builtins.open", new_callable=mock_open, read_data="test\nwww\n")
    @patch("requests.get")
    def test_subdomain_enum(self, mock_get, mock_file):
        # First request success, second returns 404
        mock_get.side_effect = [
            MagicMock(status_code=200),
            MagicMock(status_code=404)
        ]
        with patch('builtins.print') as mock_print:
            web_enum.subdomain_enum("http://example.com", "dummy_wordlist.txt", "true")
            mock_print.assert_any_call(web_enum.Fore.GREEN + "[✓] http://test.example.com" + web_enum.Fore.RESET)
            mock_print.assert_any_call(web_enum.Fore.YELLOW + "[x] http://www.example.com - 404" + web_enum.Fore.RESET)

    @patch("builtins.open", side_effect=FileNotFoundError)
    def test_subdomain_enum_file_not_found(self, mock_file):
        with patch('builtins.print') as mock_print:
            web_enum.subdomain_enum("http://example.com", "missing.txt", "false")
            mock_print.assert_any_call(web_enum.Fore.RED + "[x] Wordlist not found." + web_enum.Fore.RESET)

    # Test dir_enum with mocked file and requests.get
    @patch("builtins.open", new_callable=mock_open, read_data="admin\nlogin\n")
    @patch("requests.get")
    def test_dir_enum(self, mock_get, mock_file):
        mock_get.side_effect = [
            MagicMock(status_code=200),
            MagicMock(status_code=403)
        ]
        with patch('builtins.print') as mock_print:
            web_enum.dir_enum("http://example.com", "dummy_wordlist.txt", "true")
            mock_print.assert_any_call(web_enum.Fore.GREEN + "[✓] http://example.com/admin" + web_enum.Fore.RESET)
            mock_print.assert_any_call(web_enum.Fore.YELLOW + "[x] http://example.com/login - 403" + web_enum.Fore.RESET)

    @patch("builtins.open", side_effect=FileNotFoundError)
    def test_dir_enum_file_not_found(self, mock_file):
        with patch('builtins.print') as mock_print:
            web_enum.dir_enum("http://example.com", "missing.txt", "false")
            mock_print.assert_any_call(web_enum.Fore.RED + "[x] Wordlist not found." + web_enum.Fore.RESET)

    # Test spider extracts and prints links
    @patch('requests.get')
    def test_spider(self, mock_get):
        mock_get.return_value.text = '''
            <a href="http://example.com/page1">link1</a>
            <a href="/page2">link2</a>
            <a href='page3'>link3</a>
            <a href="http://example.com/page1">duplicate</a>
        '''
        with patch('builtins.print') as mock_print:
            web_enum.spider("http://example.com")
            # Should print 3 unique URLs
            self.assertTrue(any("http://example.com/page1" in call.args[0] for call in mock_print.call_args_list))
            self.assertTrue(any("http://example.com/page2" in call.args[0] for call in mock_print.call_args_list))
            self.assertTrue(any("http://example.com/page3" in call.args[0] for call in mock_print.call_args_list))

    @patch('requests.get', side_effect=Exception("Fail"))
    def test_spider_exception(self, mock_get):
        with patch('builtins.print') as mock_print:
            web_enum.spider("http://example.com")
            mock_print.assert_any_call(web_enum.Fore.RED + "[x] Spidering failed: Fail" + web_enum.Fore.RESET)

    # Test port_scan quick scan finds open ports
    @patch('socket.gethostbyname')
    @patch('socket.socket')
    def test_port_scan_quick(self, mock_socket_class, mock_gethost):
        mock_gethost.return_value = "1.2.3.4"

        mock_socket = MagicMock()
        mock_socket.connect_ex.side_effect = lambda addr: 0 if addr[1] == 22 else 1  # Only port 22 open
        mock_socket_class.return_value = mock_socket

        with patch('builtins.print') as mock_print:
            web_enum.port_scan("example.com", full_scan=False)
            mock_print.assert_any_call(web_enum.Fore.CYAN + "[✓] Open: 22" + web_enum.Fore.RESET)

    # Test port_scan full scan (only test small range for speed in test)
    @patch('socket.gethostbyname')
    @patch('socket.socket')
    def test_port_scan_full(self, mock_socket_class, mock_gethost):
        mock_gethost.return_value = "1.2.3.4"

        mock_socket = MagicMock()
        # Open ports 80 and 443 only
        def connect_ex(addr):
            if addr[1] in [80, 443]:
                return 0
            return 1
        mock_socket.connect_ex.side_effect = connect_ex
        mock_socket_class.return_value = mock_socket

        # Patch tqdm to avoid progress bar in test
        with patch('tqdm.tqdm', lambda x, **kwargs: x):
            with patch('builtins.print') as mock_print:
                # Limit the port range by patching range inside port_scan to small range
                with patch('builtins.print') as mock_print:
                    # We'll patch the port range inside the function by monkeypatching range, but simpler is to test the normal function
                    # Just call and check that it prints open ports 80 and 443
                    web_enum.port_scan("example.com", full_scan=True)
                    mock_print.assert_any_call(web_enum.Fore.CYAN + "\n[✓] Open: 80" + web_enum.Fore.RESET)
                    mock_print.assert_any_call(web_enum.Fore.CYAN + "\n[✓] Open: 443" + web_enum.Fore.RESET)


if __name__ == "__main__":
    unittest.main()

