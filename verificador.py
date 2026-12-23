#!/usr/bin/env python3
"""
Verificador de Força de Senhas. Ferramenta 100% local.

Avalia uma senha sem enviar nada para a internet:
  - tamanho e variedade de caracteres
  - entropia estimada (bits)
  - padrões comuns (sequências, repetições, datas, teclado)
  - presença numa lista local de senhas comuns/vazadas

Também gera senhas fortes aleatórias (--gerar) e estima quanto tempo
um ataque de força bruta levaria para quebrar a senha.

Uso:
    python verificador.py "MinhaSenha123"
    python verificador.py            # modo interativo (senha oculta)
    python verificador.py --json "MinhaSenha123"
    python verificador.py --gerar    # gera uma senha forte e a avalia
"""

import argparse
import getpass
import json
import math
import os
import re
import secrets
import string
import sys

# Caminho da lista local de senhas comuns (mesma pasta do script).
LISTA_SENHAS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "senhas_comuns.txt")

# Sequências de teclado (linhas do teclado QWERTY) para detectar padrões.
TECLADO = [
    "qwertyuiop", "asdfghjkl", "zxcvbnm",
    "1234567890", "0987654321",
]

# Anos prováveis de datas (nascimento, ano atual etc.).
ANOS = [str(a) for a in range(1950, 2031)]


def carregar_senhas_comuns():
    """Lê a lista local de senhas comuns/vazadas."""
    try:
        with open(LISTA_SENHAS, encoding="utf-8") as f:
            return {linha.strip().lower() for linha in f if linha.strip()}
    except FileNotFoundError:
        return set()


def variedade(senha):
    """Retorna quais tipos de caracteres a senha contém."""
    return {
        "minúsculas": any(c.islower() for c in senha),
        "maiúsculas": any(c.isupper() for c in senha),
        "números": any(c.isdigit() for c in senha),
        "símbolos": any(not c.isalnum() for c in senha),
    }


def tamanho_alfabeto(senha):
    """Tamanho do 'alfabeto' usado: quantos caracteres diferentes
    um atacante teria que testar em cada posição."""
    tipos = variedade(senha)
    tamanho = 0
    if tipos["minúsculas"]:
        tamanho += 26
    if tipos["maiúsculas"]:
        tamanho += 26
    if tipos["números"]:
        tamanho += 10
    if tipos["símbolos"]:
        tamanho += 33  # símbolos imprimíveis comuns do teclado
    return tamanho


def entropia(senha):
    """Entropia estimada em bits: log2(alfabeto ^ tamanho).

    É uma estimativa: assume caracteres aleatórios. Padrões previsíveis
    reduzem a entropia real, por isso a pontuação final penaliza padrões.
    """
    alfabeto = tamanho_alfabeto(senha)
    if alfabeto == 0 or not senha:
        return 0.0
    return round(len(senha) * math.log2(alfabeto), 1)


# Tentativas por segundo de um ataque de força bruta potente.
TENTATIVAS_POR_SEGUNDO = 10_000_000_000  # 10 bilhões


def tempo_quebra_segundos(bits):
    """Segundos para quebrar por força bruta: 2^entropia / 10^10.

    É uma estimativa otimista: assume que o atacante precisa testar
    todas as combinações. Na prática, dicionários e padrões conhecidos
    quebram senhas previsíveis bem mais rápido.
    """
    return (2.0 ** bits) / TENTATIVAS_POR_SEGUNDO


def formatar_tempo_quebra(segundos):
    """Converte segundos em uma unidade legível."""
    if segundos < 1:
        return "menos de 1 segundo"
    unidades = [
        ("século", "séculos", 100 * 365.25 * 24 * 3600),
        ("ano", "anos", 365.25 * 24 * 3600),
        ("dia", "dias", 24 * 3600),
        ("hora", "horas", 3600),
        ("minuto", "minutos", 60),
        ("segundo", "segundos", 1),
    ]
    for singular, plural, tamanho in unidades:
        valor = segundos / tamanho
        if valor >= 1:
            if valor >= 1_000_000:
                return f"{valor:.2e} {plural}"
            arredondado = round(valor, 1)
            if arredondado == int(arredondado):
                n = int(arredondado)
                return f"{n} {singular if n == 1 else plural}"
            return f"{arredondado} {plural}"
    return "menos de 1 segundo"


# Símbolos usados na geração de senhas (teclado comum, sem espaço).
SIMBOLOS = "!@#$%&*?+-="


def gerar_senha(tamanho=16, com_simbolos=True):
    """Gera uma senha aleatória com o módulo secrets.

    Garante pelo menos um caractere de cada tipo usado e embaralha
    o resultado. Devolve a senha gerada.
    """
    grupos = [string.ascii_lowercase, string.ascii_uppercase,
              string.digits]
    if com_simbolos:
        grupos.append(SIMBOLOS)
    if tamanho < len(grupos):
        raise ValueError(
            f"tamanho mínimo é {len(grupos)} para incluir todos os tipos")
    senha = [secrets.choice(grupo) for grupo in grupos]
    todos = "".join(grupos)
    senha += [secrets.choice(todos) for _ in range(tamanho - len(grupos))]
    # Embaralhamento de Fisher-Yates com secrets (sem importar random).
    for i in range(len(senha) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        senha[i], senha[j] = senha[j], senha[i]
    return "".join(senha)


def gerar_senha_forte(tamanho=16, com_simbolos=True, senhas_comuns=None):
    """Gera uma senha e repete até ela ser Forte ou Muito forte.

    Avalia cada candidata com o próprio verificador. Devolve a senha.
    Se nenhuma tentativa atingir o nível em 200 tentativas (o que só
    acontece com tamanhos muito pequenos), devolve a melhor encontrada.
    """
    senhas_comuns = senhas_comuns or set()
    melhor = None
    melhor_pontos = -1
    for _ in range(200):
        candidata = gerar_senha(tamanho, com_simbolos)
        resultado = avaliar(candidata, senhas_comuns)
        if resultado["classificacao"] in ("Forte", "Muito forte"):
            return candidata
        if resultado["pontuacao"] > melhor_pontos:
            melhor_pontos = resultado["pontuacao"]
            melhor = candidata
    return melhor


def detectar_padroes(senha):
    """Detecta padrões fracos e devolve a lista encontrada."""
    minuscula = senha.lower()
    padroes = []

    # Sequências crescentes/decrescentes de 3+ caracteres (123, abc, cba...).
    # Detecta a sequência inteira de uma vez (ex.: "123456" e não
    # "123", "234", "345"...).
    i = 0
    while i < len(senha) - 2:
        trio = senha[i:i + 3]
        if trio.isdigit() or trio.isalpha():
            ords = [ord(c) for c in trio]
            direcao = 0
            if ords[1] == ords[0] + 1 and ords[2] == ords[1] + 1:
                direcao = 1
            elif ords[1] == ords[0] - 1 and ords[2] == ords[1] - 1:
                direcao = -1
            if direcao:
                fim = i + 3
                while fim < len(senha) and \
                        ord(senha[fim]) == ord(senha[fim - 1]) + direcao:
                    fim += 1
                seq = senha[i:fim]
                nome = "sequência" if direcao == 1 else "sequência reversa"
                padroes.append(f"{nome} '{seq}'")
                i = fim
                continue
        i += 1

    # Caracteres repetidos 3+ vezes seguidas (aaa, 111).
    if re.search(r"(.)\1\1", senha):
        padroes.append("caracteres repetidos (ex.: 'aaa', '111')")

    # Sequência de teclado com letras (qwerty, asdf...). Sequências de
    # dígitos (123...) já são cobertas pelo detector de sequências acima.
    for linha in TECLADO[:3]:
        for i in range(len(linha) - 2):
            trecho = linha[i:i + 3]
            if trecho in minuscula:
                padroes.append(f"sequência de teclado '{trecho}'")
                break

    # Data provável: ano de 4 dígitos (19xx ou 20xx).
    for ano in ANOS:
        if ano in senha:
            padroes.append(f"ano/data '{ano}'")
            break

    # Data no formato dd/mm ou ddmmaa (ex.: 1805, 2003).
    if re.search(r"(0[1-9]|[12][0-9]|3[01])(0[1-9]|1[0-2])\d{2}", senha):
        padroes.append("data no formato dia/mês/ano")

    # Palavra comum em português/inglês dentro da senha.
    palavras = ["senha", "password", "admin", "qwerty", "letmein",
                "welcome", "master", "login", "user", "teste", "test",
                "amor", "deus", "brasil", "futebol", "flamengo"]
    for palavra in palavras:
        if palavra in minuscula:
            padroes.append(f"palavra comum '{palavra}'")
            break

    # Remove duplicados mantendo a ordem.
    return list(dict.fromkeys(padroes))


def avaliar(senha, senhas_comuns):
    """Avalia a senha e devolve um dicionário com o resultado."""
    tipos = variedade(senha)
    n_tipos = sum(tipos.values())
    bits = entropia(senha)
    padroes = detectar_padroes(senha)
    comum = senha.lower() in senhas_comuns

    # --- Pontuação (0 a 100) ---
    pontos = 0

    # Tamanho: até 36 pontos (3 por caractere).
    pontos += min(len(senha) * 3, 36)
    # Variedade: 10 pontos por tipo de caractere, até 40.
    pontos += n_tipos * 10
    # Entropia: até 20 pontos (60+ bits = máximo).
    pontos += min(int(bits / 3), 20)

    # Penalidades.
    if comum:
        pontos -= 50
    pontos -= len(padroes) * 10
    if len(senha) < 12:
        pontos -= 10

    pontos = max(0, min(100, pontos))

    # --- Classificação ---
    if comum or pontos < 30:
        nivel = "Fraca"
    elif pontos < 55:
        nivel = "Média"
    elif pontos < 80:
        nivel = "Forte"
    else:
        nivel = "Muito forte"

    # --- Sugestões ---
    sugestoes = []
    if len(senha) < 12:
        sugestoes.append("Use pelo menos 12 caracteres (ideal: 16 ou mais).")
    if not tipos["minúsculas"]:
        sugestoes.append("Adicione letras minúsculas.")
    if not tipos["maiúsculas"]:
        sugestoes.append("Adicione letras maiúsculas.")
    if not tipos["números"]:
        sugestoes.append("Adicione números.")
    if not tipos["símbolos"]:
        sugestoes.append("Adicione símbolos (ex.: ! @ # $ % & *).")
    if comum:
        sugestoes.append("Essa senha está numa lista de senhas vazadas. "
                         "Nunca a use, troque imediatamente.")
    for p in padroes:
        sugestoes.append(f"Evite o padrão detectado: {p}.")
    if not sugestoes:
        sugestoes.append("Boa senha! Guarde-a num gerenciador de senhas "
                         "e não a reutilize em outros serviços.")

    segundos_quebra = tempo_quebra_segundos(bits)

    return {
        "senha_tamanho": len(senha),
        "variedade": tipos,
        "tipos_presentes": n_tipos,
        "entropia_bits": bits,
        "tempo_quebra_segundos": segundos_quebra,
        "tempo_quebra_estimado": formatar_tempo_quebra(segundos_quebra),
        "padroes": padroes,
        "senha_comum": comum,
        "pontuacao": pontos,
        "classificacao": nivel,
        "sugestoes": sugestoes,
    }


def imprimir_relatorio(resultado):
    """Imprime o relatório em texto, sem mostrar a senha avaliada."""
    barra = "█" * (resultado["pontuacao"] // 5) + \
            "░" * (20 - resultado["pontuacao"] // 5)
    tipos = [nome for nome, presente in resultado["variedade"].items()
             if presente]

    print("=" * 50)
    print("        VERIFICADOR DE FORÇA DE SENHAS")
    print("=" * 50)
    print(f"Tamanho:              {resultado['senha_tamanho']} caracteres")
    print(f"Tipos de caracteres:  {', '.join(tipos) or 'nenhum'} "
          f"({resultado['tipos_presentes']}/4)")
    print(f"Entropia estimada:   {resultado['entropia_bits']} bits")
    print(f"Tempo p/ quebrar:    {resultado['tempo_quebra_estimado']} "
          f"(força bruta, 10 bilhões de tentativas/segundo)")
    print(f"Senha comum/vazada:  {'SIM, perigo!' if resultado['senha_comum'] else 'não'}")
    if resultado["padroes"]:
        print("Padrões detectados:")
        for p in resultado["padroes"]:
            print(f"  - {p}")
    else:
        print("Padrões detectados:  nenhum")
    print()
    print(f"Pontuação: {resultado['pontuacao']}/100  [{barra}]")
    print(f"Classificação: {resultado['classificacao']}")
    print()
    print("Sugestões:")
    for s in resultado["sugestoes"]:
        print(f"  • {s}")
    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="Avalia a força de uma senha (100% local, nada é enviado).")
    parser.add_argument("senha", nargs="?",
                        help="senha a avaliar (opcional: sem ela, o modo "
                             "interativo pede a senha sem exibi-la)")
    parser.add_argument("--json", action="store_true",
                        help="imprime o resultado em JSON")
    parser.add_argument("--gerar", action="store_true",
                        help="gera uma senha forte aleatória e a avalia")
    parser.add_argument("--tamanho", type=int, default=16,
                        help="tamanho da senha gerada (padrão: 16)")
    parser.add_argument("--sem-simbolos", action="store_true",
                        help="gera a senha sem símbolos")
    args = parser.parse_args()

    senhas_comuns = carregar_senhas_comuns()

    gerada = None
    if args.gerar:
        try:
            gerada = gerar_senha_forte(args.tamanho,
                                       not args.sem_simbolos,
                                       senhas_comuns)
        except ValueError as erro:
            print(f"Erro: {erro}", file=sys.stderr)
            sys.exit(2)
        senha = gerada
    else:
        senha = args.senha
        if senha is None:
            senha = getpass.getpass("Digite a senha (não será exibida): ")
            if not senha:
                print("Nenhuma senha digitada.", file=sys.stderr)
                sys.exit(1)

    resultado = avaliar(senha, senhas_comuns)

    if args.json:
        saida = dict(resultado)
        if gerada is not None:
            saida = {"senha_gerada": gerada, **resultado}
        print(json.dumps(saida, ensure_ascii=False, indent=2))
    else:
        if gerada is not None:
            print(f"Senha gerada: {gerada}\n")
        imprimir_relatorio(resultado)


if __name__ == "__main__":
    main()
