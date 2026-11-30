"""Convert public/manuals/*.docx into static JSON (content/manuals/*.json) + extracted images.
Run: python -I scripts/convert-manuals.py
Replace the JSON with a DB/API later; lib/manuals.ts is the only consumer."""
import zipfile, re, json, glob, os, shutil
import xml.etree.ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'

ROLES = {
    'Requestor User Manual': ('Requestor', 'Create and submit purchase requisitions, track their status and manage your requests.'),
    'Request Reviewer User Manual': ('Request Reviewer', 'Review submitted requisitions and approve, reject or return them for changes.'),
    'Safety Reviewer User Manual': ('Safety Reviewer', 'Review requisitions for safety compliance before they proceed.'),
    'Approver User Manual': ('Approver', 'Approve purchase requisitions and manage your approval queue.'),
    'Purchasing User Manual': ('Purchasing', 'Process approved requisitions, source items and manage purchase orders.'),
    'Travel Coordinator Manual': ('Travel Coordinator', 'Handle travel-related requisitions and bookings.'),
    'Travel Coordinator Manual with Purchase Order abilities': ('Travel Coordinator (with PO)', 'Travel coordination plus the ability to create and manage purchase orders.'),
    'Warehouse User Manual': ('Warehouse', 'Receive goods, manage inventory movements and fulfil requisitions.'),
    'Site User Manual': ('Site', 'Site-level requisition workflows and receiving.'),
}
ORDER = list(ROLES.keys())


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def flag(rpr, tag):
    if rpr is None:
        return False
    e = rpr.find(W + tag)
    return e is not None and e.get(W + 'val') not in ('0', 'false')


def runs_of(p):
    out = []
    for r in p.iter(W + 'r'):
        rpr = r.find(W + 'rPr')
        b, i = flag(rpr, 'b'), flag(rpr, 'i')
        txt = ''
        for c in r:
            if c.tag == W + 't':
                txt += c.text or ''
            elif c.tag in (W + 'tab', W + 'br'):
                txt += ' '
        if not txt:
            continue
        if out and out[-1].get('b', False) == b and out[-1].get('i', False) == i:
            out[-1]['t'] += txt
        else:
            d = {'t': txt}
            if b:
                d['b'] = True
            if i:
                d['i'] = True
            out.append(d)
    if out:
        out[0]['t'] = out[0]['t'].lstrip()
        out[-1]['t'] = out[-1]['t'].rstrip()
        out = [o for o in out if o['t']]
    return out


def convert(path):
    name = os.path.splitext(os.path.basename(path))[0]
    slug = slugify(name)
    z = zipfile.ZipFile(path)
    rels = {rel.get('Id'): rel.get('Target') for rel in ET.fromstring(z.read('word/_rels/document.xml.rels'))}
    numfmt = {}
    if 'word/numbering.xml' in z.namelist():
        n = ET.fromstring(z.read('word/numbering.xml'))
        absfmt = {}
        for an in n.findall(W + 'abstractNum'):
            lv = an.find(W + 'lvl')
            f = lv.find(W + 'numFmt') if lv is not None else None
            absfmt[an.get(W + 'abstractNumId')] = f.get(W + 'val') if f is not None else 'bullet'
        for num in n.findall(W + 'num'):
            numfmt[num.get(W + 'numId')] = absfmt.get(num.find(W + 'abstractNumId').get(W + 'val'), 'bullet')
    body = ET.fromstring(z.read('word/document.xml')).find(W + 'body')
    imgdir = f'public/manual-images/{slug}'
    shutil.rmtree(imgdir, ignore_errors=True)
    os.makedirs(imgdir)
    blocks, title, used = [], None, {}
    for p in body.iter(W + 'p'):
        ppr = p.find(W + 'pPr')
        style = None
        if ppr is not None and ppr.find(W + 'pStyle') is not None:
            style = ppr.find(W + 'pStyle').get(W + 'val')
        runs = runs_of(p)
        text = ''.join(r['t'] for r in runs)
        # headings come before their images; text first, then images in the same paragraph
        if runs:
            if style == 'Heading1':
                if title is None:
                    title = text
                else:
                    blocks.append({'type': 'h2', 'text': text})
            elif style in ('Heading2', 'Heading3', 'Heading4'):
                blocks.append({'type': {'Heading2': 'h2', 'Heading3': 'h3', 'Heading4': 'h4'}[style], 'text': text})
            elif ppr is not None and ppr.find(W + 'numPr') is not None:
                np_ = ppr.find(W + 'numPr')
                nid = np_.find(W + 'numId').get(W + 'val')
                lvl = np_.find(W + 'ilvl')
                blocks.append({'type': 'li', 'ordered': numfmt.get(nid, 'bullet') != 'bullet',
                               'level': int(lvl.get(W + 'val')) if lvl is not None else 0, 'runs': runs})
            elif style == 'Quote':
                blocks.append({'type': 'callout', 'runs': runs})
            else:
                blocks.append({'type': 'p', 'runs': runs})
        for blip in p.iter(A + 'blip'):
            rid = blip.get(R + 'embed')
            if rid not in rels:
                continue
            src = 'word/' + rels[rid]
            if src not in used:
                fn = os.path.basename(src)
                with open(f'{imgdir}/{fn}', 'wb') as f:
                    f.write(z.read(src))
                used[src] = fn
            alt = ''
            for d in p.iter(WP + 'docPr'):
                alt = (d.get('descr') or '').strip()
                break
            blocks.append({'type': 'image', 'src': f'/manual-images/{slug}/{used[src]}', 'alt': alt})
    # drop the Word table-of-contents section (the portal builds its own)
    # some manuals have a plain "Contents" paragraph (not a heading) followed by the TOC lines
    if blocks and blocks[0]['type'] == 'p' and ''.join(r['t'] for r in blocks[0]['runs']).strip().lower() in ('contents', 'table of contents'):
        while blocks and blocks[0]['type'] not in ('h2', 'h3', 'h4'):
            blocks.pop(0)
    cleaned, skip = [], False
    for b in blocks:
        if b['type'] == 'h2':
            skip = b['text'].strip().lower() in ('table of contents', 'contents')
        if not skip:
            cleaned.append(b)
    blocks = cleaned
    role, desc = ROLES.get(name, (name, ''))
    seen = {}
    for b in blocks:
        if b['type'] in ('h2', 'h3', 'h4'):
            s = slugify(b['text']) or 'section'
            seen[s] = seen.get(s, 0) + 1
            b['id'] = s if seen[s] == 1 else f'{s}-{seen[s]}'
    return {'slug': slug, 'role': role, 'title': title or name, 'description': desc,
            'source': f'{name}.docx', 'blocks': blocks}


if __name__ == '__main__':
    os.makedirs('content/manuals', exist_ok=True)
    for f in glob.glob('content/manuals/*.json'):
        os.remove(f)
    docs = {os.path.splitext(os.path.basename(f))[0]: f for f in glob.glob('public/manuals/*.docx')}
    index = []
    for name in ORDER + sorted(set(docs) - set(ORDER)):
        if name not in docs:
            continue
        m = convert(docs[name])
        with open(f'content/manuals/{m["slug"]}.json', 'w', encoding='utf8') as fh:
            json.dump(m, fh, indent=2, ensure_ascii=False)
        index.append(m['slug'])
        print(m['slug'], len(m['blocks']), 'blocks')
    with open('content/manuals/_index.json', 'w') as fh:
        json.dump(index, fh, indent=2)
