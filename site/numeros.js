// Trava de números (RN07; ARQUITETURA 6.3; PLAN T5.6). Gêmeo de raiox_pessoas/numeros.py:
// os dois rodam tests/fixtures/u_num.json e precisam dar o mesmo resultado. Mude os dois juntos.
// No navegador: window.RaioxNumeros.validar(texto, citados, fatos, catalogo). No Node: require().
(function (raiz) {
  "use strict";
  var ESCALAS = { "mil": 1e3, "mi": 1e6, "milhão": 1e6, "milhões": 1e6, "bi": 1e9, "bilhão": 1e9, "bilhões": 1e9,
    "tri": 1e12, "trilhão": 1e12, "trilhões": 1e12 };
  var ESCALA_UNIDADE = { "R$ trilhões": 1e12, "milhões": 1e6, "milhões de pessoas": 1e6, "milhões de adultos": 1e6 };
  var MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
    "novembro", "dezembro"];
  var ABREV = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  var LETRA = "A-Za-z0-9_À-ÿ";
  var NOME_MES = "janeiro|fevereiro|março|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro";
  var NOME_MES_SO = NOME_MES.replace("|marco", "");
  var AB = "jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez";
  var ESC = "milhões|milhão|mil|mi|bilhões|bilhão|bi|trilhões|trilhão|tri";
  var RE_DATA = "(?<![" + LETRA + "])(" + NOME_MES + "|" + AB + ")\\.?(?:\\s+de\\s+|\\s*/\\s*)([0-9]{4}|[0-9]{2})(?![" + LETRA + "])";
  var RE_ISO = "(?<![" + LETRA + "])([0-9]{4})-(0[1-9]|1[0-2])(?![" + LETRA + "])";
  var RE_MES_SO = "(?<![" + LETRA + "])(" + NOME_MES_SO + ")(?![" + LETRA + "])";
  var RE_FAIXA = "(?<![" + LETRA + "])(" + AB + ")\\s*[–-]\\s*(?=(?:" + AB + "|" + NOME_MES + ")(?![" + LETRA + "]))";
  var RE_NUM = "(?<![" + LETRA + ".,/])([+\\-−]\\s?)?(R\\$\\s?)?([0-9]{1,3}(?:\\.[0-9]{3})+|[0-9]+)(?:,([0-9]+))?" +
    "(?:\\s?(" + ESC + ")(?![" + LETRA + "]))?(?:\\s?(%|p\\.\\s?p\\.))?([ºª])?";

  function mesNum(nome) {
    var n = nome.toLowerCase().replace("marco", "março");
    var i = MESES.indexOf(n);
    return (i >= 0 ? i : ABREV.indexOf(n.slice(0, 3))) + 1;
  }
  function ano(a) { return a.length === 4 ? parseInt(a, 10) : 2000 + parseInt(a, 10); }
  function dois(n) { return (n < 10 ? "0" : "") + n; }

  function ler(m) {
    var sinal = m[1], rs = m[2], inteiro = m[3], dec = m[4], esc = m[5], uni = m[6], ordem = m[7];
    var mant = parseFloat(inteiro.split(".").join("") + (dec ? "." + dec : ""));
    var neg = !!sinal && (sinal.trim() === "-" || sinal.trim() === "−");
    uni = uni && uni.charAt(0) === "p" ? "p.p." : (uni || "");
    return { trecho: m[0].trim(), mantissa: mant, casas: (dec || "").length,
      escala: esc ? ESCALAS[esc.toLowerCase()] : 1, unidade: uni, real: !!rs,
      com_sinal: !!sinal, negativo: neg, ordinal: !!ordem, milhar: inteiro.indexOf(".") >= 0,
      simples: !(sinal || rs || dec || esc || uni || ordem) };
  }

  function lerValor(texto) {
    var t = String(texto).trim();
    var m = new RegExp("^(?:" + RE_NUM + ")$").exec(t);
    return m ? ler(m) : null;
  }
  function assinado(n) { return (n.negativo ? -1 : 1) * n.mantissa * n.escala; }
  function ehNumero(v) { return typeof v === "number" && isFinite(v); }

  function mesesValidos(fatos) {
    var s = {};
    function add(m) { if (m) s[m] = true; }
    add(fatos.edicao);
    (fatos.fatos || []).forEach(function (f) {
      add(f.ref); add(f.ref_inicio); add(f.base_ipca);
      (f.serie || []).forEach(function (p) { add(p.ref); });
    });
    ["por_uf", "por_renda"].forEach(function (g) {
      var grupo = fatos[g] || {};
      Object.keys(grupo).forEach(function (k) { add(grupo[k] && grupo[k].ref); });
    });
    return s;
  }

  function tipo(u) { return u === "%" ? "%" : u === "p.p." ? "p.p." : u.indexOf("R$") === 0 ? "R$" : ""; }
  function absoluto(v, u) { return [v * (ESCALA_UNIDADE[u] || 1), tipo(u)]; }

  function alvo(idFato, fatos, catalogo) {
    var porId = {};
    (fatos.fatos || []).forEach(function (f) { if (f.estado !== "indisponivel") porId[f.id] = f; });
    var partes = idFato.split(".");
    var v, u, f;
    if ((partes[0] === "por_uf" || partes[0] === "por_renda") && partes.length === 3) {
      var r = (fatos[partes[0]] || {})[partes[1]];
      if (!r || typeof r !== "object") return null;
      if (partes[2] === "brasil") v = r.brasil;
      else if (partes[0] === "por_uf") v = (r.valores || {})[partes[2]];
      else {
        var x = (r.faixas || []).filter(function (q) { return q.faixa === partes[2]; })[0];
        v = x ? x.valor : null;
      }
      if (!ehNumero(v)) return null;
      if (partes[0] === "por_uf") {
        var cat = ((catalogo || {}).por_uf || {})[partes[1]] || {};
        u = cat.unidade || { "A4": "%", "M2": "%", "A7_POR_MIL": "por mil adultos" }[partes[1]] || "";
      } else {
        u = (porId[partes[1]] || {}).unidade || "%";
      }
      return absoluto(v, u);
    }
    f = porId[partes[0]];
    if (!f) return null;
    if (partes.length === 1) return absoluto(f.valor, f.unidade);
    if (partes.length === 2 && partes[1] === "var" && f["var"]) return absoluto(f["var"].valor, f["var"].unidade);
    if (partes.length === 3 && partes[1] === "serie") {
      var p = (f.serie || []).filter(function (q) { return q.ref === partes[2]; })[0];
      return p ? absoluto(p.valor, f.unidade) : null;
    }
    return null;
  }

  function bate(x, n) {
    var a = n.com_sinal ? x : Math.abs(x);
    var m = n.mantissa * (n.negativo ? -1 : 1);
    var q = a / n.escala;
    return Math.abs(q - m) <= 0.5 * Math.pow(10, -n.casas) + 1e-9 * Math.max(1, Math.abs(q));
  }
  function unidadeOk(n, t) {
    if (n.unidade !== (t === "%" || t === "p.p." ? t : "")) return false;
    return !(n.real && t !== "R$");
  }

  function todos(re, s, fn) {
    var rx = new RegExp(re, "gi"), m, ms = [];
    while ((m = rx.exec(s)) !== null) { ms.push(m); if (m[0].length === 0) rx.lastIndex++; }
    ms.forEach(fn);
  }

  // Problemas de mês e os números do texto que precisam de fato ({n, pos, invalido}).
  function varrer(texto, fatos) {
    var meses = [], tokens = [];
    var validos = mesesValidos(fatos);
    var numerosMeses = {};
    Object.keys(validos).forEach(function (m) { numerosMeses[parseInt(m.slice(5, 7), 10)] = true; });
    var mascara = String(texto).split("");
    function tampar(m) { for (var i = m.index; i < m.index + m[0].length; i++) mascara[i] = " "; }
    function mp(trecho, detalhe, pos) { meses.push({ tipo: "mes_sem_fato", trecho: trecho, detalhe: detalhe, _pos: pos }); }
    todos(RE_DATA, String(texto), function (m) {
      var mes = ano(m[2]) + "-" + dois(mesNum(m[1]));
      if (!validos[mes]) mp(m[0], mes + " não é referência de nenhum fato", m.index);
      tampar(m);
    });
    todos(RE_ISO, mascara.join(""), function (m) {
      if (!validos[m[1] + "-" + m[2]]) mp(m[0], m[0] + " não é referência de nenhum fato", m.index);
      tampar(m);
    });
    [RE_FAIXA, RE_MES_SO].forEach(function (re) {
      todos(re, mascara.join(""), function (m) {
        if (!numerosMeses[mesNum(m[1])]) mp(m[1], m[1] + ": nenhum fato tem esse mês", m.index);
        tampar(m);
      });
    });
    var limpo = mascara.join("");
    var rx = new RegExp(RE_NUM, "g"), m;
    while ((m = rx.exec(limpo)) !== null) {
      if (m[0].length === 0) { rx.lastIndex++; continue; }
      var fim = m.index + m[0].length;
      if (fim + 1 < limpo.length && ".,".indexOf(limpo.charAt(fim)) >= 0 && "0123456789".indexOf(limpo.charAt(fim + 1)) >= 0) {
        tokens.push({ n: null, pos: m.index, invalido: limpo.slice(m.index, fim + 2) });
        continue;
      }
      var n = ler(m);
      if (n.simples && !n.milhar) {
        var v = Math.floor(n.mantissa);
        if (v <= 10 || (m[3].length === 4 && v >= 1900 && v <= 2100)) continue;
      }
      if (n.ordinal && n.mantissa <= 10) continue;
      tokens.push({ n: n, pos: m.index, invalido: null });
    }
    return { meses: meses, tokens: tokens };
  }

  // Todos os id_fato possíveis, na mesma ordem do Python.
  function alvos(fatos) {
    var ids = [];
    (fatos.fatos || []).forEach(function (f) {
      if (f.estado === "indisponivel") return;
      ids.push(f.id);
      if (f["var"]) ids.push(f.id + ".var");
      (f.serie || []).forEach(function (p) { ids.push(f.id + ".serie." + p.ref); });
    });
    var pu = fatos.por_uf || {};
    Object.keys(pu).sort().forEach(function (uid) {
      if (uid === "A7_PERFIL" || uid === "ADULTOS") return;
      ids.push("por_uf." + uid + ".brasil");
      Object.keys(pu[uid].valores || {}).sort().forEach(function (u) { ids.push("por_uf." + uid + "." + u); });
    });
    var pr = fatos.por_renda || {};
    Object.keys(pr).sort().forEach(function (iid) {
      ids.push("por_renda." + iid + ".brasil");
      (pr[iid].faixas || []).forEach(function (x) { ids.push("por_renda." + iid + "." + x.faixa); });
    });
    return ids;
  }

  // Citação automática do texto editado pelo sócio (gêmea de numeros.citar em Python).
  function citar(texto, fatos, catalogo) {
    var cand = alvos(fatos).map(function (i) { return [i, alvo(i, fatos, catalogo)]; });
    var out = [], vistos = {};
    varrer(texto, fatos).tokens.forEach(function (t) {
      var n = t.n;
      if (!n || n.casas > 2) return;
      for (var k = 0; k < cand.length; k++) {
        var a = cand[k][1];
        if (a && unidadeOk(n, a[1]) && bate(a[0], n)) {
          var chave = cand[k][0] + "|" + n.trecho;
          if (!vistos[chave]) { vistos[chave] = true; out.push({ id_fato: cand[k][0], valor_exibido: n.trecho }); }
          break;
        }
      }
    });
    return out;
  }

  function validar(texto, citados, fatos, catalogo) {
    var problemas = [];
    function p(tipo_, trecho, detalhe, pos) {
      problemas.push({ tipo: tipo_, trecho: trecho, detalhe: detalhe, _pos: pos === undefined ? 1e9 : pos });
    }
    var lidos = [];
    (Array.isArray(citados) ? citados : []).forEach(function (c) {
      var idf = String(c.id_fato === undefined ? "" : c.id_fato);
      var exib = String(c.valor_exibido === undefined ? "" : c.valor_exibido);
      var n = lerValor(exib);
      if (!n) { p("formato_invalido", exib, idf + ": valor exibido não é um número só"); return; }
      lidos.push(n);
      var a = alvo(idf, fatos, catalogo);
      if (!a) p("citacao_sem_fato", exib, idf + " não existe nos fatos (ou está indisponível)");
      else if (n.casas > 2) p("casas_demais", exib, idf + ": no máximo 2 casas decimais");
      else if (!unidadeOk(n, a[1])) p("unidade_trocada", exib, idf + ": a unidade do fato é " + (a[1] || "sem %/p.p."));
      else if (!bate(a[0], n)) p("valor_nao_bate", exib, idf + ": não é o valor do fato arredondado");
    });

    var v = varrer(texto, fatos);
    v.meses.forEach(function (x) { problemas.push(x); });
    v.tokens.forEach(function (t) {
      if (t.invalido) { p("formato_invalido", t.invalido, "use vírgula para decimais e ponto para milhar", t.pos); return; }
      var n = t.n, alvoN = assinado(n);
      var achou = lidos.some(function (c) {
        return Math.abs(assinado(c) - alvoN) <= 1e-9 * Math.max(1, Math.abs(alvoN)) && c.unidade === n.unidade;
      });
      if (!achou) p("numero_sem_citacao", n.trecho, "número no texto que não está em numeros_citados", t.pos);
    });
    problemas.sort(function (a, b) { return a._pos - b._pos; });
    problemas.forEach(function (x) { delete x._pos; });
    return problemas;
  }

  var api = { validar: validar, citar: citar, alvos: alvos, lerValor: lerValor, alvo: alvo, mesesValidos: mesesValidos };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.RaioxNumeros = api;
})(typeof window !== "undefined" ? window : this);
