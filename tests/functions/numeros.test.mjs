// U-NUM (TESTS): trava de números no navegador (site/numeros.js). Os mesmos casos rodam em Python
// (tests/test_numeros.py); os dois lados precisam dar o mesmo resultado.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';

const require = createRequire(import.meta.url);
const { validar } = require('../../site/numeros.js');
const dados = JSON.parse(readFileSync(new URL('../fixtures/u_num.json', import.meta.url), 'utf8'));

for (const caso of dados.casos) {
  test(`U-NUM: ${caso.nome}`, () => {
    const tipos = validar(caso.texto, caso.citados, dados.fatos).map((p) => p.tipo);
    assert.deepEqual(tipos, caso.esperado);
  });
}

const { citar } = require('../../site/numeros.js');
for (const caso of dados.citar) {
  test(`U-NUM citação: ${caso.nome}`, () => {
    const c = citar(caso.texto, dados.fatos);
    assert.deepEqual(c, caso.esperado);
    assert.deepEqual(validar(caso.texto, c, dados.fatos).map((p) => p.tipo), caso.problemas);
  });
}
