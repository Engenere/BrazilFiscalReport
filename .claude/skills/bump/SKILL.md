---
name: bump
description: Sobe a versão do BrazilFiscalReport com scripts/bump.sh (PR de bump) e, depois do merge, acompanha o release e a publicação no PyPI, que são automáticos. Usar quando o usuário pedir para bumpar versão, lançar/publicar uma versão ou criar o release.
argument-hint: "[patch|minor|major|X.Y.Z]"
disable-model-invocation: true
---

# Bump de versão e release

A versão vive em um único lugar: `__version__` em `brazilfiscalreport/__init__.py`
(o `pyproject.toml` lê de lá).

- `scripts/bump.sh` abre a PR de bump, ou atualiza a que já estiver aberta.
- **O merge da PR de bump é o lançamento**: `.github/workflows/release.yml` roda
  os testes, cria a tag e o release e dispara o `publish.yml` (TestPyPI e PyPI).

Argumento recebido: `$ARGUMENTS`

## 1. Descobrir em que fase está

```bash
git fetch origin --tags
git show origin/main:brazilfiscalreport/__init__.py | head -1   # versão no main
git tag --sort=-v:refname | head -1                             # última tag
gh pr list --search "sobe a versão in:title" --state open       # bump em aberto?
gh run list --workflow release.yml --limit 3                    # lançamentos
```

- Versão do main **igual** à última tag, com ou sem PR de bump aberta →
  **Fase A**. Se o usuário só quer saber do lançamento que acabou de mergear,
  → **Fase B**.
- Versão do main **maior** que a última tag → **Fase B** (lançamento em
  andamento ou que falhou).

## Fase A — PR de bump

1. Definir o nível:
   - `patch` / `minor` / `major` → usar como veio.
   - `X.Y.Z` explícito → usar o nível que leva a essa versão. Se nenhum levar,
     avisar o usuário e parar: o script não aceita versão arbitrária.
   - Sem argumento, com PR de bump aberta → o nível dessa PR.
   - Sem argumento e sem PR aberta → ver o que entrou com
     `scripts/bump.sh patch --dry-run`, recomendar um nível (só fix/CI/docs →
     patch; funcionalidade nova → minor; quebra de API → major) e confirmar com
     o usuário antes de seguir.
2. Rodar `scripts/bump.sh <nível>`. Com a PR já aberta, o mesmo comando traz a
   main para a branch e atualiza a lista. Se o nível mudou, o script abre outra
   PR: avisar que a antiga precisa ser fechada.
3. Se algo na versão muda o resultado para quem atualiza (por exemplo, o PDF
   sai diferente), acrescentar uma frase na descrição, fora dos marcadores
   `<!-- bump: ... -->`. O que está entre eles é reescrito pelo script.
4. Passar o link da PR, lembrar que o merge publica no PyPI e parar. **Não
   fazer o merge sem o usuário pedir**: uma versão publicada no PyPI não pode
   ser substituída, e o pedido de bump não vale como autorização para o merge.

## Fase B — acompanhar o lançamento

Não criar tag nem release à mão enquanto o `release.yml` estiver rodando.

1. Acompanhar os dois workflows, um depois do outro:
   ```bash
   gh run list --workflow release.yml --limit 1
   gh run watch <run-id> --exit-status
   gh run list --workflow publish.yml --limit 1
   gh run watch <run-id> --exit-status
   ```
2. Se algo falhar, mostrar o log (`gh run view <run-id> --log-failed`) e propor
   a saída, sem executar antes de o usuário confirmar:
   - **Testes, falha passageira** → `gh run rerun <run-id> --failed`.
   - **Testes, bug de verdade** → nada foi lançado. O merge da correção sozinho
     não relança, porque o gatilho é a mudança no `__init__.py`. Com a correção
     na main e o CI verde:
     `gh release create vX.Y.Z --target main --title vX.Y.Z --generate-notes`
     (criado assim, o release dispara o `publish.yml` sozinho).
   - **Só a publicação** → `gh workflow run publish.yml --ref vX.Y.Z`. Não
     recriar a tag nem o release.
3. Confirmar que a versão apareceu:
   ```bash
   curl -s https://pypi.org/pypi/brazilfiscalreport/json | jq -r .info.version
   ```
4. Reportar: link do release, resultado dos workflows e versão no PyPI. Lembrar
   que o demo (`Engenere/bfrep-demo`) fixa a versão da lib em
   `requirements.txt` e oferecer a PR que sobe o pin. O índice do PyPI usado
   pelo `pip` pode demorar alguns minutos a listar a versão nova
   (`pip install --no-cache-dir`).

A branch `1.5.x` fica fora deste fluxo: lá o release continua manual.
