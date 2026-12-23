# Verificador de Força de Senhas

Ferramenta de linha de comando que diz se uma senha é fraca ou forte e explica o
porquê. Roda 100% no seu computador: nada é enviado para a internet, e a senha
avaliada nunca sai da sua máquina. Também gera senhas fortes quando você precisa de
uma. Só usa a biblioteca padrão do Python, então não precisa instalar nada além do
próprio Python.

## O que ela verifica

A avaliação olha cinco coisas e junta tudo numa nota de 0 a 100:

1. **Tamanho.** Cada caractere vale 3 pontos, até 36. Senha curta é o primeiro
   problema de quase toda senha fraca.
2. **Variedade.** 10 pontos para cada tipo de caractere presente: minúsculas,
   maiúsculas, números e símbolos, até 40.
3. **Entropia.** Uma medida do tamanho do espaço de possibilidades, em bits,
   calculada como `tamanho x log2(alfabeto)`. Até 20 pontos. Por exemplo, 8
   caracteres só com letras minúsculas dão cerca de 37,6 bits.
4. **Padrões previsíveis.** Sequências como `123` e `abc`, repetições como `aaa`,
   datas como `2024`, sequências de teclado como `qwerty` e palavras comuns como
   `senha` e `admin`. Cada padrão encontrado tira 10 pontos, porque é exatamente
   o que um ataque testa primeiro.
5. **Senha comum ou vazada.** A senha é comparada com uma lista local de 84 senhas
   famosas de vazamentos (`senhas_comuns.txt`). Se estiver na lista, perde 50
   pontos e cai para Fraca na hora.

Também perde 10 pontos se tiver menos de 12 caracteres. A nota final vira uma
classificação:

| Nota | Classificação | O que significa |
|-----------|---------------|-------------|
| 0 a 29 | Fraca | Pode ser quebrada em segundos ou minutos. Troque já. |
| 30 a 54 | Média | Aguenta um ataque casual, mas não um ataque sério. Melhore. |
| 55 a 79 | Forte | Boa para o dia a dia, com margem para melhorar. |
| 80 a 100 | Muito forte | Difícil de quebrar por força bruta. Ideal. |

## Instalação

```bash
git clone https://github.com/ikariskoda/verificador-senhas.git
cd verificador-senhas
```

Só isso. Não há dependências para instalar. Requer Python 3.8 ou superior e funciona
em Linux, Windows e macOS.

## Uso

```bash
# Avaliar uma senha
python3 verificador.py "MinhaSenha123"

# Modo interativo: a senha não aparece na tela enquanto você digita
python3 verificador.py

# Saída em JSON, para usar o resultado em outro programa
python3 verificador.py --json "MinhaSenha123"

# Gerar uma senha forte aleatória (16 caracteres por padrão) e avaliá-la
python3 verificador.py --gerar

# Gerar com outro tamanho, ou sem símbolos
python3 verificador.py --gerar --tamanho 24
python3 verificador.py --gerar --sem-simbolos
python3 verificador.py --gerar --tamanho 20 --sem-simbolos

# Gerar e receber o resultado em JSON
python3 verificador.py --gerar --json
```

Passar a senha como argumento deixa ela visível no histórico do terminal. Para
senhas reais, use o modo interativo.

### Gerador de senhas

O `--gerar` usa o módulo `secrets`, que é feito para gerar valores seguros. A senha
sempre inclui pelo menos um caractere de cada tipo usado (minúsculas, maiúsculas,
números e, por padrão, símbolos) e é embaralhada antes de sair. Depois de gerar, a
ferramenta avalia a própria senha e repete o processo até ela ficar Forte ou Muito
forte. O tamanho padrão é 16 caracteres. Com `--sem-simbolos`, ela usa só letras e
números.

O tamanho mínimo é 4 com símbolos e 3 sem símbolos. Tamanhos muito pequenos não
conseguem chegar a Forte nem com sorte: uma senha de 4 caracteres marcou 50 pontos
(Média) nos testes.

Exemplo real de execução (a senha muda a cada vez que você roda):

```
$ python3 verificador.py --gerar
Senha gerada: h9s4Fr48?&YQOZrY

==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              16 caracteres
Tipos de caracteres:  minúsculas, maiúsculas, números, símbolos (4/4)
Entropia estimada:   105.1 bits
Tempo p/ quebrar:    1.38e+12 séculos (força bruta, 10 bilhões de tentativas/segundo)
Senha comum/vazada:  não
Padrões detectados:  nenhum

Pontuação: 96/100  [███████████████████░]
Classificação: Muito forte

Sugestões:
  • Boa senha! Guarde-a num gerenciador de senhas e não a reutilize em outros serviços.
==================================================
```

## O que sai no relatório

Além da nota e da classificação, o relatório mostra o tempo estimado para quebrar a
senha por força bruta, calculado a partir da entropia: `2^entropia / 10 bilhões` de
tentativas por segundo. É uma estimativa otimista, porque assume que o atacante
precisa testar todas as combinações. Na prática, senhas com padrões ou palavras
conhecidas caem bem mais rápido, por isso a nota já penaliza esses casos.

Na saída `--json`, o tempo aparece em dois campos: `tempo_quebra_estimado`, com o
texto legível, e `tempo_quebra_segundos`, com o valor em segundos. Exemplo real:

```json
{
  "senha_tamanho": 9,
  "variedade": {
    "minúsculas": true,
    "maiúsculas": true,
    "números": true,
    "símbolos": true
  },
  "tipos_presentes": 4,
  "entropia_bits": 59.1,
  "tempo_quebra_segundos": 61783533.651251726,
  "tempo_quebra_estimado": "2 anos",
  "padroes": [
    "ano/data '2024'"
  ],
  "senha_comum": false,
  "pontuacao": 66,
  "classificacao": "Forte",
  "sugestoes": [
    "Use pelo menos 12 caracteres (ideal: 16 ou mais).",
    "Evite o padrão detectado: ano/data '2024'."
  ]
}
```

## Testes

Saídas reais, rodadas com Python 3.12 no Linux.

### 1. `123456`, a senha mais usada do mundo

```
$ python3 verificador.py "123456"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              6 caracteres
Tipos de caracteres:  números (1/4)
Entropia estimada:   19.9 bits
Tempo p/ quebrar:    menos de 1 segundo (força bruta, 10 bilhões de tentativas/segundo)
Senha comum/vazada:  SIM, perigo!
Padrões detectados:
  - sequência '123456'

Pontuação: 0/100  [░░░░░░░░░░░░░░░░░░░░]
Classificação: Fraca

Sugestões:
  • Use pelo menos 12 caracteres (ideal: 16 ou mais).
  • Adicione letras minúsculas.
  • Adicione letras maiúsculas.
  • Adicione símbolos (ex.: ! @ # $ % & *).
  • Essa senha está numa lista de senhas vazadas. Nunca a use, troque imediatamente.
  • Evite o padrão detectado: sequência '123456'.
==================================================
```

### 2. `senha123`, palavra comum com sequência

```
$ python3 verificador.py "senha123"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              8 caracteres
Tipos de caracteres:  minúsculas, números (2/4)
Entropia estimada:   41.4 bits
Tempo p/ quebrar:    4.8 minutos (força bruta, 10 bilhões de tentativas/segundo)
Senha comum/vazada:  SIM, perigo!
Padrões detectados:
  - sequência '123'
  - palavra comum 'senha'

Pontuação: 0/100  [░░░░░░░░░░░░░░░░░░░░]
Classificação: Fraca

Sugestões:
  • Use pelo menos 12 caracteres (ideal: 16 ou mais).
  • Adicione letras maiúsculas.
  • Adicione símbolos (ex.: ! @ # $ % & *).
  • Essa senha está numa lista de senhas vazadas. Nunca a use, troque imediatamente.
  • Evite o padrão detectado: sequência '123'.
  • Evite o padrão detectado: palavra comum 'senha'.
==================================================
```

### 3. `Erik2024`, nome com ano (parece forte, mas não é)

```
$ python3 verificador.py "Erik2024"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              8 caracteres
Tipos de caracteres:  minúsculas, maiúsculas, números (3/4)
Entropia estimada:   47.6 bits
Tempo p/ quebrar:    5.9 horas (força bruta, 10 bilhões de tentativas/segundo)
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

### 4. `cachorro123`, palavra com sequência, 11 caracteres

```
$ python3 verificador.py "cachorro123"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              11 caracteres
Tipos de caracteres:  minúsculas, números (2/4)
Entropia estimada:   56.9 bits
Tempo p/ quebrar:    155.6 dias (força bruta, 10 bilhões de tentativas/segundo)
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

### 5. `Café2024!`, 4 tipos de caracteres, mas curta e com ano

```
$ python3 verificador.py "Café2024!"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              9 caracteres
Tipos de caracteres:  minúsculas, maiúsculas, números, símbolos (4/4)
Entropia estimada:   59.1 bits
Tempo p/ quebrar:    2 anos (força bruta, 10 bilhões de tentativas/segundo)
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

### 6. `Tr0p1c@l!9xQz#2026`, longa, variada e sem padrão óbvio

```
$ python3 verificador.py "Tr0p1c@l!9xQz#2026"
==================================================
        VERIFICADOR DE FORÇA DE SENHAS
==================================================
Tamanho:              18 caracteres
Tipos de caracteres:  minúsculas, maiúsculas, números, símbolos (4/4)
Entropia estimada:   118.3 bits
Tempo p/ quebrar:    1.30e+16 séculos (força bruta, 10 bilhões de tentativas/segundo)
Senha comum/vazada:  não
Padrões detectados:
  - ano/data '2026'

Pontuação: 86/100  [█████████████████░░░]
Classificação: Muito forte

Sugestões:
  • Evite o padrão detectado: ano/data '2026'.
==================================================
```

### Resumo

| Senha | Tamanho | Entropia | Pontos | Classificação | Tempo p/ quebrar |
|-------|---------|----------|--------|---------------|------------------|
| `123456` | 6 | 19,9 bits | 0 | Fraca | menos de 1 segundo |
| `senha123` | 8 | 41,4 bits | 0 | Fraca | 4,8 minutos |
| `Erik2024` | 8 | 47,6 bits | 49 | Média | 5,9 horas |
| `cachorro123` | 11 | 56,9 bits | 51 | Média | 155,6 dias |
| `Café2024!` | 9 | 59,1 bits | 66 | Forte | 2 anos |
| `Tr0p1c@l!9xQz#2026` | 18 | 118,3 bits | 86 | Muito forte | 1,30e+16 séculos |

O gerador também foi testado: 5 gerações com o padrão de 16 caracteres saíram todas
com 96 pontos e Muito forte (105,1 bits). Com 12 caracteres, 96 pontos e Muito
forte. Com 24 caracteres, 96 pontos e Muito forte. Com `--sem-simbolos`, 16
caracteres marcaram 86 pontos e Muito forte, e 20 caracteres sem símbolos também
marcaram 86 pontos e Muito forte. O modo interativo e a saída `--json` foram
testados e funcionam.

## Por que senha comum é tão perigosa

Quando um site vaza senhas, os atacantes publicam listas com milhões delas. Num
ataque de dicionário, o programa testa essas listas primeiro: `123456`, `password`
e `qwerty` caem em menos de 1 segundo. Por isso:

- Nunca use uma senha que já apareceu em vazamento.
- Nunca reutilize a mesma senha em dois sites: se um vazar, todos caem.
- Use senhas longas (12 caracteres ou mais) e únicas. O ideal é guardá-las num
  gerenciador de senhas e ativar a autenticação em dois fatores (2FA) onde for
  possível.

## Estrutura do projeto

```
verificador-senhas/
├── verificador.py       # programa principal (CLI): avaliação, geração e relatório
├── senhas_comuns.txt    # lista local de 84 senhas comuns/vazadas
├── requirements.txt     # só biblioteca padrão, sem dependências externas
└── README.md            # este arquivo
```

## Autor

**Erik Luan Rodrigues Florêncio**, estudante de Ciência da Computação (UFCG) e de
Análise e Desenvolvimento de Sistemas (IF Goiano EaD), participante do programa
Hackers do Bem. Projeto de portfólio em Python e segurança da informação.
