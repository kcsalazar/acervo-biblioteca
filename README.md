# Acervo — Sistema de Biblioteca

Aplicação desktop em Python (`tkinter`) para gerenciamento de acervo de livros, controle de empréstimos e devoluções, cadastro de leitores, histórico de movimentações e emissão de relatório do catálogo. Projeto desenvolvido para a disciplina de **Algoritmos e Programação**.

## Funcionalidades

- **Cadastro e edição de obras (CRUD):** cadastro de livros com ISBN/ID automático, título, autor, ano, gênero, status e imagem de capa.
- **Busca e ordenação:** pesquisa em tempo real por título, autor, gênero, ano, status, leitor ou ISBN, além de ordenação clicando nos cabeçalhos da tabela.
- **Controle de empréstimos e usuários:** cadastro e login de leitores (`usuarios.json`), vinculação do empréstimo ao usuário autenticado e bloqueio de exclusão de livros emprestados.
- **Histórico de movimentações:** registro automático com data e hora de cada empréstimo e devolução em `historico.txt`.
- **Gestão portável de capas:** as capas são salvas com caminho relativo dentro da pasta `Capas/`. Ao selecionar uma imagem de qualquer outra pasta do computador, o sistema copia o arquivo para `Capas/` e grava o caminho relativo em `livros.json`, permitindo que o projeto funcione em qualquer máquina.
- **Exportação de relatório:** geração do catálogo completo em PDF (via `reportlab`, quando instalado) ou fallback automático em HTML pronto para impressão.

## Estrutura do Repositório

```text
acervo-biblioteca/
├── Capas/             # Imagens das capas dos livros cadastrados
├── biblioteca.py      # Código principal da aplicação (lógica e interface gráfica)
├── livros.json        # Base de dados dos livros do acervo
├── usuarios.json      # Cadastro de leitores
├── historico.txt      # Registro de empréstimos e devoluções
└── README.md
```

## Como Executar

Pré-requisito: **Python 3** (com `tkinter`, que já acompanha a instalação padrão do Python no Windows).

1. Clone ou baixe o repositório:
   ```bash
   git clone https://github.com/kcsalazar/acervo-biblioteca.git
   cd acervo-biblioteca
   ```
2. Execute a aplicação:
   ```bash
   python biblioteca.py
   ```

### Dependências Opcionais

O sistema funciona apenas com a biblioteca padrão do Python. Caso queira suporte ampliado para formatos de imagem em outros sistemas operacionais ou exportação direta em PDF, você pode instalar:

```bash
pip install pillow reportlab
```
