// Rota /api/situacao (ARQUITETURA 9.3). A lógica e a segurança estão em painel_api/acesso.mjs.
import { rota } from '../../painel_api/acesso.mjs';

export const onRequest = rota('situacao');
