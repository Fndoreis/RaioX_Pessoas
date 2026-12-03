"""Consolida as planilhas ANBIMA (Varejo e Private) em produtos x segmentos x regioes.
Uso: python -I -X utf8 anbima_extrai.py VAREJO.xlsx PRIVATE.xlsx SAIDA.js"""
import sys, os, json, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ler_xlsx import ler

def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().strip().upper()
    return ' '.join(s.split())

def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

def rotulo(r):
    for c in r:
        if str(c).strip() and num(c) is None:
            return norm(c)
    return ''

# produto -> caminho de rotulos (procura em sequencia dentro do bloco)
PROD = {
    'fundos':   [['1. FUNDOS DE INVESTIMENTO']],
    'estrut':   [['2. FUNDOS ESTRUTURADOS']],
    'tvm':      [['3. TITULOS E VALORES']],
    'acoes':    [['3. TITULOS E VALORES', 'RENDA VARIAVEL', 'ACOES']],
    'tesouro':  [['3. TITULOS E VALORES', 'TITULOS PUBLICOS']],
    'cdb':      [['CDB/RDB']],
    'lci':      [['LETRAS DE CREDITO IMOBILIARIO']],
    'lca':      [['LETRAS DE CREDITO AGRICOLA']],
    'cri':      [['CERTIFICADO DE RECEBIVEIS IMOBILIARIO']],
    'cra':      [['CERTIFICADO DE RECEBIVEIS AGRICOLA']],
    'deb':      [['3. TITULOS E VALORES', 'DEBENTURES']],
    'poup':     [['4. POUPANCA'], ['4. CAIXA', 'POUPANCA']],
    'caixa':    [['4. CAIXA', 'CAIXA']],
    'prev':     [['5. PREVIDENCIA']],
}

def acha(bloco, caminhos):
    for caminho in caminhos:
        i, ok = 0, True
        for alvo in caminho:
            while i < len(bloco) and not rotulo(bloco[i]).startswith(alvo):
                i += 1
            if i >= len(bloco):
                ok = False
                break
            achado = i
            i += 1
        if ok:
            return bloco[achado]
    return None

def colunas(linhas):
    for r in linhas[:8]:
        n = [norm(c) for c in r]
        if 'TOTAL' in n and 'SP' in n:
            return {nome: j for j, nome in enumerate(n) if nome}
    raise SystemExit('cabecalho de regioes nao encontrado')

REG = {'TOTAL': 'BR', 'SP': 'SP', 'RJ': 'RJ', 'MG': 'MG', 'ES': 'ES', 'SUL': 'S', 'CENTRO-OESTE': 'CO', 'NORDESTE': 'NE', 'NORTE': 'N'}

def valores(linha, cols):
    out = {}
    for nome, cod in REG.items():
        j = cols.get(nome)
        out[cod] = round(num(linha[j]) or 0.0, 1) if (linha is not None and j is not None and j < len(linha)) else 0.0
    return out

def blocos_varejo(linhas):
    idx = {}
    for i, r in enumerate(linhas):
        lab = rotulo(r)
        if lab.startswith('VAREJO TRADICIONAL'):
            idx['trad'] = i
        elif lab.startswith('VAREJO ALTA RENDA'):
            idx['alta'] = i
    fim = next(i for i, r in enumerate(linhas) if rotulo(r).startswith('1 NAO INCLUEM') or rotulo(r).startswith('1 NAO'))
    return {'trad': linhas[idx['trad']:idx['alta']], 'alta': linhas[idx['alta']:fim]}

def extrai(linhas, blocos):
    cols = colunas(linhas)
    seg = {}
    for nome, bloco in blocos.items():
        seg[nome] = {p: valores(acha(bloco, cam), cols) for p, cam in PROD.items()}
        seg[nome]['total'] = valores(bloco[0], cols)
    return seg

def main(var, pri, saida):
    v, p = ler(var), ler(pri)
    vvol = next(l for n, l in v.items() if 'Volume' in n)
    vcon = next(l for n, l in v.items() if 'Contas' in n)
    pvol = next(l for n, l in p.items() if 'Volume' in n)
    pcon = next(l for n, l in p.items() if 'contas' in n.lower())
    ref = next((str(c) for r in vvol[:5] for c in r if '/' in str(c) and len(str(c)) <= 7), '')
    vol = extrai(vvol, blocos_varejo(vvol))
    vol.update(extrai(pvol, {'private': pvol[4:]}))
    con = extrai(vcon, blocos_varejo(vcon))
    con.update(extrai(pcon, {'private': pcon[4:]}))
    # coerencia: soma dos produtos ~ total
    for s, d in vol.items():
        soma = sum(d[k]['BR'] for k in ['fundos', 'estrut', 'tvm', 'poup', 'caixa', 'prev'])
        print(f'{s}: total {d["total"]["BR"]:,.1f} | soma das partes {soma:,.1f}', file=sys.stderr)
    dados = {'fonte': 'ANBIMA, Estatisticas de Varejo e de Private (Consolidado da Industria). Informacao publica; credito a ANBIMA.',
             'ref': ref, 'unidade_volume': 'R$ milhoes', 'unidade_contas': 'contas (nao pessoas)', 'volume': vol, 'contas': con}
    with open(saida, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// Gerado por anbima_extrai.py a partir das planilhas baixadas pelo socio (camada manual).\n')
        f.write('const ANBIMA=' + json.dumps(dados, ensure_ascii=False) + ';\n')
    print('ok', ref, file=sys.stderr)

if __name__ == '__main__':
    main(*sys.argv[1:4])
