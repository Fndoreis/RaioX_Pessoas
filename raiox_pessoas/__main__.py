"""Linha de comando: python -m raiox_pessoas <comando>.

Comandos:
  validar   lê e valida config/, edicoes/ e manual/anbima/
  site      gera site/dados/edicoes.js (use --verificar para só conferir se está em dia)
  varrer    procura e-mail, segredo, domínio proibido e workflow inseguro nos arquivos versionados
  ciclo     coleta as fontes abertas do mês e grava fatos, checagem e brutos (I1, I2)
  disponibilidade  rodada leve: diz se cada fonte já tem o mês esperado
  manual    valida e grava manual/AAAA-MM.json (chamado pelo workflow dados-manuais)
  ia        IA do mês (I5): checagem e rascunho sobre o ciclo gravado, ou --conferir a camada manual
  anbima    lê as planilhas da ANBIMA em dados_manuais/anbima/ e grava manual/anbima/AAAA-MM.json (I3)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import anbima, ciclo, config, edicao, ia, manual, seguranca, site
from .datas import mes_atual, validar_mes
from .fontes import Cliente


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="raiox_pessoas", description="Raio-X PF: ciclo mensal e painel")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("validar", help="valida config/, edicoes/ e manual/anbima/")
    ps = sub.add_parser("site", help="gera site/dados/edicoes.js")
    ps.add_argument("--verificar", action="store_true", help="só confere se o arquivo está em dia")
    sub.add_parser("varrer", help="varredura de segurança dos arquivos versionados")
    pc = sub.add_parser("ciclo", help="coleta e calcula o mês (SGS, SIDRA, SCR.data, CVM, Tesouro)")
    pc.add_argument("--mes", default="", help="AAAA-MM; vazio = mês atual")
    pc.add_argument("--saida", default="saida", help="pasta de saída (fora do git)")
    pc.add_argument("--se-disponivel", action="store_true", help="só roda se todas as fontes já têm o mês esperado")
    pd = sub.add_parser("disponibilidade", help="rodada leve das fontes")
    pd.add_argument("--mes", default="", help="AAAA-MM; vazio = mês atual")
    pm = sub.add_parser("manual", help="valida e grava manual/AAAA-MM.json (workflow dados-manuais)")
    pm.add_argument("--mes", required=True, help="AAAA-MM")
    pm.add_argument("--autor", required=True, help="apelido do sócio (nunca o e-mail)")
    pm.add_argument("--registros", required=True, help="JSON: lista de registros, até 64 KB")
    pa = sub.add_parser("anbima", help="planilhas da ANBIMA -> manual/anbima/AAAA-MM.json")
    pa.add_argument("--mes", default="", help="AAAA-MM; vazio = a planilha mais recente")
    pa.add_argument("--pasta", default=str(anbima.PASTA_PLANILHAS), help="pasta com varejo/ e private/")
    pa.add_argument("--sem-commit", action="store_true", help="só grava o JSON, sem commit local")
    pi = sub.add_parser("ia", help="checagem e rascunho da IA (I5); com --conferir, a conferência da digitação")
    pi.add_argument("--mes", default="", help="AAAA-MM; vazio = a pasta mais recente em --saida")
    pi.add_argument("--saida", default="saida", help="pasta de saída do ciclo")
    pi.add_argument("--conferir", action="store_true", help="confere manual/AAAA-MM.json (H07)")
    args = p.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")

    try:
        if args.comando == "validar":
            cfg = config.carregar()
            tudo = edicao.carregar_tudo(cfg)
            meses = manual.carregar(cfg)
            print(f"ok: {len(tudo['edicoes'])} edições; ANBIMA {tudo['anbima']['ref'] if tudo['anbima'] else 'ausente'}; "
                  f"{len(meses)} mês(es) de dados manuais")
            return 0
        if args.comando == "site":
            if args.verificar:
                if site.em_dia():
                    print("ok: site/dados/edicoes.js em dia")
                    return 0
                print("site/dados/edicoes.js desatualizado: rode `python -m raiox_pessoas site`", file=sys.stderr)
                return 1
            print(f"gerado: {site.gerar().relative_to(config.RAIZ).as_posix()}")
            return 0
        if args.comando == "varrer":
            achados = seguranca.varrer_tudo()
            for a in achados:
                print(a, file=sys.stderr)
            print("ok: nada encontrado" if not achados else f"{len(achados)} achado(s)")
            return 1 if achados else 0
        if args.comando == "manual":
            cfg = config.carregar()
            destino = manual.aplicar(validar_mes(args.mes.strip()), args.autor.strip(), args.registros, cfg)
            ids = sorted(str(r.get("id")) for r in json.loads(args.registros))
            print(f"gravado: {destino.relative_to(config.RAIZ).as_posix()} ({', '.join(ids)})")
            return 0
        if args.comando == "anbima":
            mes = validar_mes(args.mes.strip()) if args.mes.strip() else None
            dados = anbima.processar(Path(args.pasta), mes)
            destino = anbima.destino(dados)
            if destino.exists() and edicao.ler_json(destino) == dados:
                print(f"ok: {destino.relative_to(config.RAIZ).as_posix()} já está igual; nada a fazer")
                return 0
            anbima.gravar(dados)
            for seg, d in dados["volume"].items():
                print(f"{seg}: R$ {d['total']['BR']:,.1f} milhões; {dados['contas'][seg]['total']['BR']:,.0f} contas")
            print(f"gravado: {destino.relative_to(config.RAIZ).as_posix()}")
            if not args.sem_commit:
                anbima.commitar(destino)
                print("commit local feito; envie com git push quando quiser")
            return 0
        if args.comando == "ia":
            cfg = config.carregar()
            if args.conferir:
                feito = ia.comando_conferir(validar_mes(args.mes.strip()), cfg)
                if feito is None:
                    print(f"{args.mes}: sem dados manuais; nada a conferir")
                    return 0
                doc, destino = feito
            else:
                saida = Path(args.saida)
                meses = sorted(q.name for q in saida.glob("*") if (q / "fatos.json").exists()) if saida.exists() else []
                mes = validar_mes(args.mes.strip()) if args.mes.strip() else (meses[-1] if meses else "")
                if not mes or not (saida / mes / "fatos.json").exists():
                    print("nenhum ciclo gravado em --saida; nada a fazer")
                    return 0
                doc = ia.comando_ciclo(saida / mes, cfg)
                destino = saida / mes / "ia.json"
                for parte in ("checagem", "rascunho"):
                    if doc[parte].get("aviso"):
                        print(f"aviso ({parte}): {doc[parte]['aviso']}")
                for prob in doc["rascunho"].get("problemas", []):
                    print(f"trava de números: {prob['tipo']}: {prob['trecho']}")
            if doc.get("aviso"):
                print(f"aviso: {doc['aviso']}")
            print(f"gravado: {destino.as_posix()}")
            return 0
        if args.comando in ("ciclo", "disponibilidade"):
            mes = validar_mes(args.mes.strip() or mes_atual())
            cfg = config.carregar()
            cli = Cliente()
            if args.comando == "disponibilidade" or args.se_disponivel:
                disp = ciclo.disponibilidade(cli, mes, cfg)
                for iid, d in disp.items():
                    situacao = "disponível" if d["disponivel"] else "ainda não"
                    print(f"{iid}: último {d['ultima'] or '—'}, esperado {d['esperada']}: {situacao}")
                completo = all(d["disponivel"] for d in disp.values())
                if args.comando == "disponibilidade":
                    return 0 if completo else 3
                if not completo:
                    print(f"{mes}: nem todas as fontes chegaram; o ciclo não roda agora")
                    return 0
            fatos, checagem, brutos = ciclo.rodar(cli, mes, cfg)
            pasta = ciclo.gravar(Path(args.saida), fatos, checagem, brutos)
            for f in fatos["fatos"]:
                print(f"{f['id']}: {f.get('valor', '—')} {f['unidade']} · ref. {f['ref']} · {f['estado']}")
            for a in checagem["alertas"]:
                print(f"alerta {a['tipo']}: {a['id'] or ''} {a['detalhe']}")
            print(f"gravado em {pasta.as_posix()}")
            return 0
    except ValueError as e:  # inclui ErroConfig, ErroEdicao e mês inválido
        print(f"erro: {e}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
