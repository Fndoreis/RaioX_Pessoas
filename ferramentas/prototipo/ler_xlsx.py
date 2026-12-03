"""Le um .xlsx so com a biblioteca padrao e imprime as abas e as primeiras linhas.
Uso: python -I ler_xlsx.py ARQUIVO [max_linhas] [aba_filtro]"""
import sys, zipfile, re
import xml.etree.ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

def col_idx(ref):
    letras = re.match(r'[A-Z]+', ref).group(0)
    n = 0
    for c in letras:
        n = n * 26 + ord(c) - 64
    return n - 1

def ler(caminho):
    z = zipfile.ZipFile(caminho)
    sst = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            sst.append(''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])))
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    alvo = {r.get('Id'): r.get('Target') for r in rels}
    abas = []
    for s in wb.find('m:sheets', NS):
        rid = s.get('{%s}id' % NS['r'])
        t = alvo[rid].lstrip('/')
        if not t.startswith('xl/'):
            t = 'xl/' + t
        abas.append((s.get('name'), t))
    out = {}
    for nome, arq in abas:
        root = ET.fromstring(z.read(arq))
        linhas = []
        for row in root.iter('{%s}row' % NS['m']):
            vals = {}
            for c in row.findall('m:c', NS):
                v = c.find('m:v', NS)
                tipo = c.get('t')
                if tipo == 'inlineStr':
                    txt = ''.join(t.text or '' for t in c.iter('{%s}t' % NS['m']))
                elif v is None:
                    continue
                elif tipo == 's':
                    txt = sst[int(v.text)]
                else:
                    txt = v.text
                vals[col_idx(c.get('r'))] = txt
            if vals:
                linhas.append([vals.get(i, '') for i in range(max(vals) + 1)])
        out[nome] = linhas
    return out

if __name__ == '__main__':
    arq = sys.argv[1]
    mx = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    filtro = sys.argv[3] if len(sys.argv) > 3 else None
    for nome, linhas in ler(arq).items():
        if filtro and filtro.lower() not in nome.lower():
            continue
        print(f'=== ABA: {nome} ({len(linhas)} linhas)')
        for l in linhas[:mx]:
            print(' | '.join(str(x)[:28] for x in l)[:400])
