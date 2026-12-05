"""Linha de comando: python -m raiox_pessoas <comando>.

Comandos:
  validar   lê e valida config/, edicoes/ e manual/anbima/
  site      gera site/dados/edicoes.js (use --verificar para só conferir se está em dia)
  varrer    procura e-mail, segredo, domínio proibido e workflow inseguro nos arquivos versionados
  ciclo     coleta as fontes abertas do mês e grava fatos, checagem e brutos (I1, I2)
  disponibilidade  rodada leve: diz se cada fonte já tem o mês esperado
  manual    valida e grava manual/AAAA-MM.json (chamado pelo workflow dados-manuais)
  ia        IA do mês (I5): checagem e rascunho sobre o ciclo gravado, ou --conferir a camada manual
  preparar  copia o ciclo gravado em --saida para edicoes/AAAA-MM/ (a prévia; I6)
  assinar   grava a leitura assinada (workflow assinar; RN07 refeita aqui)
  publicar  grava publicado.json se nada bloqueia (workflow publicar; RN08, RN21)
  erro      registra um erro numa edição publicada (workflow registrar-erro; RN09)
  anbima    lê as planilhas da ANBIMA em dados_manuais/anbima/ e grava manual/anbima/AAAA-MM.json (I3)
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from . import anbima, ciclo, config, edicao, ia, manual, publicacao, seguranca, site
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
    pi.add_argument("--gravar", action="store_true", help="grava checagem e rascunho na prévia em edicoes/ (I6)")
    pi.add_argument("--edicao", action="store_true", help="roda sobre edicoes/MES (novo rascunho) em vez de --saida")
    pp = sub.add_parser("preparar", help="ciclo gravado em --saida -> edicoes/AAAA-MM/ (prévia)")
    pp.add_argument("--saida", default="saida", help="pasta de saída do ciclo")
    pas = sub.add_parser("assinar", help="grava a leitura assinada (workflow assinar)")
    pas.add_argument("--mes", required=True)
    pas.add_argument("--autor", required=True, help="apelido do sócio (nunca o e-mail)")
    pas.add_argument("--texto", required=True, help="a leitura, até 6000 caracteres")
    pas.add_argument("--video", default="", help="link do YouTube (opcional)")
    ppu = sub.add_parser("publicar", help="publica a edição assinada (workflow publicar)")
    ppu.add_argument("--mes", required=True)
    ppu.add_argument("--autor", required=True)
    ppu.add_argument("--sha256", required=True, help="sha256 da leitura que o sócio viu")
    ppu.add_argument("--video-confirmado", choices=("true", "false"), default="false")
    ppu.add_argument("--justificativas", default="{}", help="JSON {id: texto} dos indicadores indisponíveis")
    per = sub.add_parser("erro", help="registra erro numa edição publicada (workflow registrar-erro)")
    per.add_argument("--mes", required=True)
    per.add_argument("--autor", required=True)
    per.add_argument("--registro", required=True, help="JSON com indicador, valores, fonte, achado_em e descrição")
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
            elif args.edicao:
                mes = validar_mes(args.mes.strip()) if args.mes.strip() else publicacao.mes_da_previa()
                if not mes or publicacao.publicada(edicao.PASTA_EDICOES / mes):
                    print("nenhuma prévia aberta; nada a fazer")
                    return 0
                with tempfile.TemporaryDirectory() as tmp:
                    for nome in ("fatos.json", "checagem.json"):
                        shutil.copy(edicao.PASTA_EDICOES / mes / nome, Path(tmp) / nome)
                    doc = ia.comando_ciclo(Path(tmp), cfg)
                publicacao.gravar_ia(mes, doc)
                destino = edicao.PASTA_EDICOES / mes / "leitura.json"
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
                if args.gravar:
                    if publicacao.publicada(edicao.PASTA_EDICOES / mes):
                        print(f"{mes}: edição já publicada; a prévia não muda")
                    else:
                        publicacao.gravar_ia(mes, doc)
                        print(f"prévia: edicoes/{mes}/leitura.json e checagem.json")
            if doc.get("aviso"):
                print(f"aviso: {doc['aviso']}")
            print(f"gravado: {destino.as_posix()}")
            return 0
        if args.comando == "preparar":
            saida = Path(args.saida)
            meses = sorted(q.name for q in saida.glob("*") if (q / "fatos.json").exists()) if saida.exists() else []
            if not meses:
                print("nenhum ciclo gravado em --saida; nada a fazer")
                return 0
            if publicacao.publicada(edicao.PASTA_EDICOES / meses[-1]):
                print(f"{meses[-1]}: edição já publicada; a prévia não muda")
                return 0
            destino = publicacao.preparar(saida / meses[-1], config.carregar())
            print(f"prévia: {destino.relative_to(config.RAIZ).as_posix()}")
            return 0
        if args.comando == "assinar":
            cfg = config.carregar()
            lei = publicacao.assinar(validar_mes(args.mes.strip()), args.autor.strip(), args.texto, args.video, cfg)
            print(f"assinada por {lei['autor']}: {len(lei['numeros_citados'])} número(s) citados, sha256 {lei['sha256']}")
            return 0
        if args.comando == "publicar":
            cfg = config.carregar()
            mes = validar_mes(args.mes.strip())
            pub = publicacao.publicar(mes, args.autor.strip(), args.sha256.strip(), args.video_confirmado == "true",
                                      json.loads(args.justificativas or "{}"), cfg)
            print(f"publicada: {mes} por {pub['por']} em {pub['quando']}")
            return 0
        if args.comando == "erro":
            cfg = config.carregar()
            e = publicacao.registrar_erro(validar_mes(args.mes.strip()), args.autor.strip(), json.loads(args.registro),
                                          cfg)
            print(f"erro registrado: {e['indicador']} ({e['valor_publicado']} -> {e['valor_correto']}); contador zerado")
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
