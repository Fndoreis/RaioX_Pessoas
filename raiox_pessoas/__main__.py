"""Linha de comando: python -m raiox_pessoas <comando>.

Comandos do I0:
  validar   lê e valida config/, edicoes/ e manual/anbima/
  site      gera site/dados/edicoes.js (use --verificar para só conferir se está em dia)
  varrer    procura e-mail, segredo, domínio proibido e workflow inseguro nos arquivos versionados

Os comandos 'ciclo' (I1) e 'anbima' (I3) entram nos incrementos seguintes.
"""

from __future__ import annotations

import argparse
import sys

from . import config, edicao, seguranca, site


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="raiox_pessoas", description="Raio-X PF: ciclo mensal e painel")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("validar", help="valida config/, edicoes/ e manual/anbima/")
    ps = sub.add_parser("site", help="gera site/dados/edicoes.js")
    ps.add_argument("--verificar", action="store_true", help="só confere se o arquivo está em dia")
    sub.add_parser("varrer", help="varredura de segurança dos arquivos versionados")
    args = p.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")

    try:
        if args.comando == "validar":
            cfg = config.carregar()
            tudo = edicao.carregar_tudo(cfg)
            print(f"ok: {len(tudo['edicoes'])} edições; ANBIMA {tudo['anbima']['ref'] if tudo['anbima'] else 'ausente'}")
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
    except (config.ErroConfig, edicao.ErroEdicao) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
