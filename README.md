# Verificador de Força de Senhas

Ferramenta de linha de comando (CLI) que avalia a força de uma senha — **100% local**.
Nada é enviado para a internet: a senha digitada nunca sai do seu computador.

Projeto de portfólio em segurança da informação, na prática.

## O problema

A maioria das pessoas usa senhas fracas e repetidas: `123456`, `senha123`, nome + ano
de nascimento. Atacantes sabem disso: a primeira coisa que um programa de invasão
testa são as senhas mais comuns de vazamentos públicos. Uma senha fraca pode ser
descoberta em segundos, mesmo que "pareça" complicada.

Esta ferramenta responde, em linguagem simples: **"essa senha é segura?"** — e explica
o porquê, com sugestões concretas de melhoria.

## O que o projeto faz (explicação simples)

Pense na senha como a fechadura da sua porta digital. O verificador olha 4 coisas:

1. **Tamanho** — quanto mais caracteres, mais combinações um atacante precisa testar.
   Uma senha de 6 caracteres tem milhares de combinações; uma de 16 tem trilhões.
2. **Variedade de caracteres** — misturar minúsculas, maiúsculas, números e símbolos
   aumenta muito o "alfabeto" que o atacante precisa tentar em cada posição.
3. **Entropia** — uma medida de "quantidade de surpresa" da senha, em bits. É como
   medir o tamanho do universo de possibilidades: 20 bits = cerca de 1 milhão de
   combinações; 60 bits = mais de 1 quintilhão. Quanto maior, mais tempo leva para
   adivinhar por força bruta. A entropia é estimada pela fórmula
   `tamanho × log₂(alfabeto)` — por exemplo, 8 caracteres só com letras minúsculas
   dão `8 × log₂(26) ≈ 37,6 bits`.
4. **Padrões previsíveis** — sequências (`123`, `abc`), repetições (`aaa`), datas
   (`2024`, aniversário), sequências de teclado (`qwerty`) e palavras comuns
   (`senha`, `admin`). O atacante testa esses padrões primeiro, então eles derrubam
   a nota mesmo que a senha pareça longa.
5. **Senha comum/vazada** — a senha é comparada com uma lista local de 84 senhas
   famosas de vazamentos (arquivo `senhas_comuns.txt`). Se estiver na lista, é
   **Fraca** na hora: milhões de pessoas já usaram essa senha e ela está nos
   dicionários de ataque.

No final, a ferramenta dá uma **pontuação de 0 a 100** e uma classificação:

| Pontuação | Classificação | Significado |
|-----------|---------------|-------------|
| 0 – 29 | Fraca | Pode ser quebrada em segundos ou minutos. Troque já. |
| 30 – 54 | Média | Aguenta um ataque casual, mas não um ataque sério. Melhore. |
| 55 – 79 | Forte | Boa para o dia a dia, com margem para melhorar. |
| 80 – 100 | Muito forte | Difícil de quebrar por força bruta. Ideal. |

## Tecnologias

- **Python 3.8+** — apenas a **biblioteca padrão** (`argparse`, `getpass`, `math`,
  `re`, `json`). Nenhuma dependência externa (ver `requirements.txt`).
- Arquivo de dados local `senhas_comuns.txt` (84 senhas famosas de vazamentos).
- Funciona em Linux, Windows e macOS.

## Pré-requisitos

- Python 3.8 ou superior. Não precisa instalar nada além disso.

## Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/ikariskoda/verificador-senhas.git
cd verificador-senhas

# 2. Pronto — não há dependências para instalar.
```

## Como usar

```bash
# 1. Avaliar passando a senha como argumento
python3 verificador.py "MinhaSenha123"

# 2. Modo interativo — a senha não aparece na tela enquanto você digita
python3 verificador.py
# Digite a senha (não será exibida):

# 3. Saída em JSON (útil para usar o resultado em outro programa)
python3 verificador.py --json "MinhaSenha123"
```

> ⚠️ **Atenção:** passar a senha como argumento deixa ela visível no histórico do
> terminal. Para senhas reais, prefira o **modo interativo**.

## Como funciona (por dentro)

```
senha digitada
    │
    ├─► variedade()      → quais tipos de caracteres existem (a-z, A-Z, 0-9, símbolos)
    ├─► entropia()       → tamanho × log₂(alfabeto), em bits
    ├─► detectar_padroes() → sequências, repetições, datas, teclado, palavras comuns
    ├─► lista local      → a senha está entre as 84 mais usadas/vazadas?
    │
    └─► avaliar()        → soma pontos, aplica penalidades e classifica
                           (Fraca / Média / Forte / Muito forte)
```

A pontuação soma: até 36 pontos pelo tamanho + até 40 pela variedade + até 20 pela
entropia. Depois desconta: −50 se a senha é comum/vazada, −10 por padrão detectado
e −10 se tiver menos de 12 caracteres.

## Testes (saídas reais)

Rodados com Python 3.12.3 no Linux:

### 1. `123456` — a senha mais usada do mundo

```
$ python3 verificador.py "123456"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              6 caracteres
Tipos de caracteres:  números (1/4)
Entropia estimada:   19.9 bits
Senha comum/vazada:  SIM — perigo!
Padrões detectados:
  - sequência '123456'

Pontuação: 0/100  [░░░░░░░░░░░░░░░░░░░░]
Classificação: Fraca

Sugestões:
  • Use pelo menos 12 caracteres (ideal: 16 ou mais).
  • Adicione letras minúsculas.
  • Adicione letras maiúsculas.
  • Adicione símbolos (ex.: ! @ # $ % & *).
  • Essa senha está numa lista de senhas vazadas — nunca a use, troque imediatamente.
  • Evite o padrão detectado: sequência '123456'.
==================================================
```

### 2. `senha123` — palavra comum + sequência

```
$ python3 verificador.py "senha123"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              8 caracteres
Tipos de caracteres:  minúsculas, números (2/4)
Entropia estimada:   41.4 bits
Senha comum/vazada:  SIM — perigo!
Padrões detectados:
  - sequência '123'
  - palavra comum 'senha'

Pontuação: 0/100  [░░░░░░░░░░░░░░░░░░░░]
Classificação: Fraca

Sugestões:
  • Use pelo menos 12 caracteres (ideal: 16 ou mais).
  • Adicione letras maiúsculas.
  • Adicione símbolos (ex.: ! @ # $ % & *).
  • Essa senha está numa lista de senhas vazadas — nunca a use, troque imediatamente.
  • Evite o padrão detectado: sequência '123'.
  • Evite o padrão detectado: palavra comum 'senha'.
==================================================
```

### 3. `Erik2024` — nome + ano (parece forte, mas não é)

```
$ python3 verificador.py "Erik2024"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              8 caracteres
Tipos de caracteres:  minúsculas, maiúsculas, números (3/4)
Entropia estimada:   47.6 bits
Senha comum/vazada:  não
Padrões detectados:
  - ano/data '2024'

Pontuação: 49/100  [█████████░░░░░░░░░░░]
Classificação: Média

Sugestões:
  • Use pelo menos 12 caracteres (ideal: 16 ou mais).
  • Adicione símbolos (ex.: ! @ # $ % & *).
  • Evite o padrão detectado: ano/data '2024'.
==================================================
```

### 4. `cachorro123` — palavra + sequência, 11 caracteres

```
$ python3 verificador.py "cachorro123"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              11 caracteres
Tipos de caracteres:  minúsculas, números (2/4)
Entropia estimada:   56.9 bits
Senha comum/vazada:  não
Padrões detectados:
  - sequência '123'

Pontuação: 51/100  [██████████░░░░░░░░░░]
Classificação: Média

Sugestões:
  • Use pelo menos 12 caracteres (ideal: 16 ou mais).
  • Adicione letras maiúsculas.
  • Adicione símbolos (ex.: ! @ # $ % & *).
  • Evite o padrão detectado: sequência '123'.
==================================================
```

### 5. `Café2024!` — 4 tipos de caracteres, mas curta e com ano

```
$ python3 verificador.py "Café2024!"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              9 caracteres
Tipos de caracteres:  minúsculas, maiúsculas, números, símbolos (4/4)
Entropia estimada:   59.1 bits
Senha comum/vazada:  não
Padrões detectados:
  - ano/data '2024'

Pontuação: 66/100  [█████████████░░░░░░░]
Classificação: Forte

Sugestões:
  • Use pelo menos 12 caracteres (ideal: 16 ou mais).
  • Evite o padrão detectado: ano/data '2024'.
==================================================
```

### 6. `Tr0p1c@l!9xQz#2026` — longa, variada e sem padrão óbvio

```
$ python3 verificador.py "Tr0p1c@l!9xQz#2026"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              18 caracteres
Tipos de caracteres:  minúsculas, maiúsculas, números, símbolos (4/4)
Entropia estimada:   118.3 bits
Senha comum/vazada:  não
Padrões detectados:
  - ano/data '2026'

Pontuação: 86/100  [█████████████████░░░]
Classificação: Muito forte

Sugestões:
  • Evite o padrão detectado: ano/data '2026'.
==================================================
```

### Resumo dos testes

| Senha | Tamanho | Entropia | Pontos | Classificação |
|-------|---------|----------|--------|---------------|
| `123456` | 6 | 19,9 bits | 0 | Fraca |
| `senha123` | 8 | 41,4 bits | 0 | Fraca |
| `Erik2024` | 8 | 47,6 bits | 49 | Média |
| `cachorro123` | 11 | 56,9 bits | 51 | Média |
| `Café2024!` | 9 | 59,1 bits | 66 | Forte |
| `Tr0p1c@l!9xQz#2026` | 18 | 118,3 bits | 86 | Muito forte |

O modo interativo (com `getpass`, sem exibir a senha digitada) e a saída `--json`
também foram testados e funcionam.

## Por que senhas comuns são perigosas?

Quando um site vaza senhas, os atacantes publicam listas com milhões delas. Em um
ataque de **dicionário**, o programa testa essas listas primeiro — `123456`,
`password`, `qwerty` caem em menos de 1 segundo. Por isso:

- **Nunca** use uma senha que já apareceu em vazamento.
- **Nunca** reutilize a mesma senha em dois sites: se um vazar, todos caem.
- Use senhas longas (12+ caracteres) e únicas — o ideal é guardá-las num
  **gerenciador de senhas** e ativar a **autenticação em dois fatores (2FA)**.

## Estrutura do projeto

```
verificador-senhas/
├── verificador.py       # programa principal (CLI)
├── senhas_comuns.txt    # lista local de 84 senhas comuns/vazadas
├── requirements.txt     # só biblioteca padrão — sem dependências externas
└── README.md            # este arquivo
```

## Autor

**Erik Luan Rodrigues Florêncio** — estudante de Ciência da Computação (UFCG) e de
Análise e Desenvolvimento de Sistemas (IF Goiano EaD), participante do programa
Hackers do Bem. Projeto de portfólio em Python e segurança da informação.
