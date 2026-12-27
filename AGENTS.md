# Instruções para agentes de IA

Biblioteca Python que gera, a partir do XML, os PDFs dos documentos fiscais
brasileiros (DANFE, DANFCe, DACTE, DACCe, DAMDFE e DANFSe) usando `fpdf2`.

Antes de mexer em código, testes ou PDFs de referência, leia
[`docs/contributing.pt.md`](docs/contributing.pt.md) (em inglês:
[`docs/contributing.md`](docs/contributing.md)). Aqui fica só o que não está
lá.

## Código

- Regra fiscal vem da norma oficial (NT, MOC, manual ou XSD), não da memória do
  modelo. Se a norma for omissa ou você não conseguiu conferir, diga isso na PR
  em vez de apresentar a interpretação como regra.
- Leiaute novo do DANFE não entra no `danfe_moc_7_0.py`: ele está congelado
  até ser removido e só recebe correções e as opções comuns aos dois leiautes.
- `danfe_nt_2026_010.py`, `xfpdf.py` e `municipios_ibge.csv` usam CRLF. Preserve
  o fim de linha.

## Testes

- O teste principal de um documento é um XML em `tests/fixtures/<documento>/`
  com o cenário dentro, comparado com o PDF de referência em `tests/generated/`
  por `assert_pdf_equal`. Em teste de PDF, não monte o cenário alterando o XML
  dentro do teste (`re.sub`, `.replace`), mesmo que outros testes façam isso.
- Teste de valor só quando há regra (escolha de campo, cálculo). No DANFE, vai
  em `tests/test_danfe_rules.py`. Esse tipo de teste pode trocar uma tag do
  fixture para variar o caso.
- Se a comparação de PDF falhar, descubra a causa antes de regenerar, e regenere
  só os testes afetados.

## Commits e PRs

- Prefira português, com o documento como prefixo quando couber. Exemplo:
  `DACTE: imprime a observação geral (xObs)`. Inglês é aceito quando quem envia
  não escreve português. Não reescreva mensagens que já existem.
- Não abra PR ou issue nem responda a comentários sem que quem conduz a sessão
  tenha revisado e aprovado o texto que você escreveu.
- Não mude a versão (`__version__`) nem crie tags ou releases por conta própria:
  o merge de uma mudança de versão publica o pacote no PyPI.
