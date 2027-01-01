# 重建 search-index.json 的搜尋文字（洪吟系列以外的書）
# 規則：與閱讀器顯示的內文（index.html 的 extractContent）相同，並去掉所有空白與換行
#       〈新經文〉只取標題與內文，頁尾的 PDF 下載連結不收
#       洪吟系列的頁面是圖片，文字另有來源（見 HANDOVER.md），這裡原樣保留
#       書單（index.html 的 BOOKS_DATA）裡已經沒有的頁面，文字會一併移除
# 用法：python3 tools/build_search_index.py          重建並存檔
#       python3 tools/build_search_index.py --check  只檢查、不存檔（有差異時結束碼為 1）
# 存檔後記得：把 index.html 裡 search-index.json?v= 的數字加 1，並重跑 tools/count_words.py
import json, os, re, sys
from html.parser import HTMLParser

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.stdout.reconfigure(encoding='utf-8')
HONGYIN = {15, 26, 39, 45, 46, 51}


class PageText(HTMLParser):
    """收集 <body> 內的文字；若有 jingwenTitle / jingwenBody（明慧網格式）則只收這兩塊，內文遇到 <hr> 即止"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.body, self.parts = [], {}
        self.in_body = self.in_script = False
        self.block = None  # (class 名, 標籤名, 巢狀深度)

    def handle_starttag(self, tag, attrs):
        if tag == 'body':
            self.in_body = True
        elif tag == 'script':
            self.in_script = True
        if self.block:
            name, block_tag, depth = self.block
            if tag == 'hr' and name == 'jingwenBody':
                self.block = None
            elif tag == block_tag:
                self.block = (name, block_tag, depth + 1)
            return
        for name in (dict(attrs).get('class') or '').split():
            if name in ('jingwenTitle', 'jingwenBody') and name not in self.parts:
                self.parts[name] = []
                self.block = (name, tag, 1)

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_script = False
        if self.block and tag == self.block[1]:
            name, block_tag, depth = self.block
            self.block = (name, block_tag, depth - 1) if depth > 1 else None

    def handle_data(self, data):
        if self.in_script or not self.in_body:
            return
        self.body.append(data)
        if self.block:
            self.parts[self.block[0]].append(data)

    def text(self):
        found = self.parts.get('jingwenTitle'), self.parts.get('jingwenBody')
        chunks = found[0] + found[1] if all(found) else self.body
        return re.sub(r'[\s\ufeff]+', '', ''.join(chunks))


def page_text(path):
    parser = PageText()
    with open(path, encoding='utf-8-sig') as f:
        parser.feed(f.read())
    parser.close()
    return parser.text()


def main():
    with open('search-index.json', encoding='utf-8') as f:
        index = json.load(f)
    with open('index.html', encoding='utf-8-sig') as f:
        site = f.read()
    books = json.JSONDecoder().raw_decode(site.split('const BOOKS_DATA = ', 1)[1])[0]
    changed, listed = [], set()
    for book in books:
        files = [book['file']] if book['type'] == 'single' else [c['file'] for c in book['chapters']]
        listed.update(files)
        if book['id'] in HONGYIN:
            continue
        for path in files:
            text = page_text(path)
            if index.get(path) != text:
                changed.append(f"{book['name']}  {path}  {len(index.get(path, ''))} → {len(text)} 字元")
                index[path] = text
    for path in [p for p in index if p not in listed]:
        changed.append(f'書單裡已經沒有  {path}')
        del index[path]
    print('\n'.join(changed))
    print(f'與書頁不同：{len(changed)} 頁')
    if '--check' in sys.argv:
        sys.exit(1 if changed else 0)
    if changed:
        with open('search-index.json', 'w', encoding='utf-8') as f:
            f.write(json.dumps(index, ensure_ascii=False, indent=2))
        print('已更新 search-index.json')


main()
