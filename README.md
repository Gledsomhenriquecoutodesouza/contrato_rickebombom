# Gerador de Contratos Rick e Bombom

Aplicação Flask para gerar contratos em PDF para apresentações musicais da Rick e Bombom Produções Artísticas.

## Recursos

- Geração de contrato em PDF com timbrado.
- Escolha entre contratante pessoa física ou pessoa jurídica.
- Dados específicos para pessoa física: nome completo, CPF e RG.
- Dados específicos para pessoa jurídica: razão social e CNPJ.
- Planos de formação da banda:
  - Plano Bronze: 2 vozes + violão.
  - Plano Prata: 2 vozes + violão + contrabaixo + bateria + teclado.
  - Plano Ouro: 2 vozes + violão + contrabaixo + bateria + teclado + sax/sanfona + percussão + guitarra.
- Download automático do PDF gerado.
- Compatível com execução local e empacotamento com PyInstaller.

## Como rodar localmente

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python launcher.py
```

Depois acesse:

```text
http://127.0.0.1:5000
```

## Estrutura

```text
app.py                 Aplicação Flask e geração do PDF
launcher.py            Inicializador local que abre o navegador
requirements.txt       Dependências Python
templates/index.html   Formulário do contrato
static/style.css       Estilos da interface
static/timbrado.png    Imagem usada como timbrado do PDF
```

## Observações

Os PDFs gerados ficam na pasta `pdfs/` durante a execução local, ou ao lado do executável quando empacotado.
