# Smoke test without the game: python3 tools/smoke_test.py .  (needs: pip install lupa)
# Loads the addon against mocked Apollo/window APIs and clicks through every instance.
import sys, xml.etree.ElementTree as ET
from lupa import LuaRuntime
root = sys.argv[1]
# toc name, Gemini name and texture paths must all use the addon folder's name
import os, re
name = ET.parse(f'{root}/toc.xml').getroot().get('Name')
assert name == 'NexCatalog', f'toc.xml Name is {name}'
for dirpath, _, files in os.walk(root):
    if 'Libs' in dirpath: continue
    for f in files:
        if f.endswith('.lua'):
            src = open(os.path.join(dirpath, f), encoding='utf-8').read()
            for n in re.findall(r'(?:NewAddon|GetAddon|GetLocale|NewLocale)\("([^"]+)"', src):
                assert n == name, f'{f}: {n}'
for t in ET.parse(f'{root}/CatalogImages.xml').getroot().iter('Frame'):
    folder, rel = t.get('Texture').split('\\', 1)
    assert folder == name and os.path.isfile(os.path.join(root, rel.replace('\\', '/'))), t.get('Texture')
lua = LuaRuntime(unpack_returned_tuples=True)
# form definitions -> python dict passed to lua
def conv(el):
    return {'name': el.get('Name', ''), 'cls': el.get('Class', ''), 'text': el.get('Text', ''),
            'visible': el.get('Visible', '1') != '0',
            'anchors': [int(float(el.get(k, 0))) for k in ('LAnchorOffset','TAnchorOffset','RAnchorOffset','BAnchorOffset')],
            'children': [conv(c) for c in el if c.tag in ('Control',)]}
forms = {}
for f in ET.parse(f'{root}/Forms/Browser.xml').getroot():
    forms[f.get('Name')] = conv(f)
for xf in ['Settings', 'Wishlist']:
    for f in ET.parse(f'{root}/Forms/{xf}.xml').getroot():
        forms[f.get('Name')] = conv(f)
def tolua(d):
    t = lua.table()
    for k, v in d.items():
        if isinstance(v, dict): t[k] = tolua(v)
        elif isinstance(v, list): 
            lt = lua.table()
            for i, x in enumerate(v): lt[i+1] = tolua(x) if isinstance(x, dict) else x
            t[k] = lt
        else: t[k] = v
    return t
lua.globals().FORMS = tolua(forms)
lua.globals().ROOT = root
lua.execute(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'smoke_mock.lua')).read())
