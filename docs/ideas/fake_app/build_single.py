"""Put the whole fake app in one HTML file that opens with a double-click, for people without Claude.
Usage: python build_single.py out.html . The fonts are put inside too, so the file needs no internet."""
import base64, pathlib, re, sys, urllib.request
here = pathlib.Path(__file__).parent
read = lambda n: (here / n).read_text(encoding='utf8')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140 Safari/537.36'}  # asks for woff2


def fonts(url):
    css = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode()
    latin = [b for b in re.findall(r'/\* (latin(?:-ext)?) \*/\s*(@font-face \{.*?\})', css, re.S)]
    get = lambda m: 'url(data:font/woff2;base64,' + base64.b64encode(urllib.request.urlopen(m[1], timeout=30).read()).decode() + ')'
    return '\n'.join(re.sub(r'url\((https://[^)]+)\)', get, b) for n, b in latin)


h = read('index.html')
h = re.sub(r'<meta name="claude:search"[^>]*>\n?', '', h)
h = re.sub(r'<link rel="stylesheet" href="(https://[^"]+)">', lambda m: '<style>' + fonts(m[1].replace('&amp;', '&')) + '</style>', h)
h = re.sub(r'<link rel="stylesheet" href="([^":]+)">', lambda m: '<style>\n' + read(m[1]) + '</style>', h)
h = re.sub(r'<script src="([^":]+)"></script>', lambda m: '<script>\n' + re.sub(r'</(script)', r'<\\/\1', read(m[1])) + '</script>\n', h)
assert not re.search(r'(?:src|href)="(?!data:)', h.split('<body>')[0]) and '<script src' not in h
pathlib.Path(sys.argv[1]).write_text(h, encoding='utf8', newline='\n')
print(len(h) // 1024, 'KB')
