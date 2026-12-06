"""
buque_ascii.py - um buque de rosas 3D feito so de "pixels" (caracteres),
que se monta girando no terminal. Nada de video: tudo e calculado em codigo.

Uso:
    python buque_ascii.py --modo pixels
    python buque_ascii.py --mensagem "Eu te amo"
    python buque_ascii.py --velocidade 0.8

Ctrl+C para sair.
"""

import argparse
import os
import shutil
import sys
import time

import numpy as np

RAMPA = ".,:;-~=+*ixzoaeOQ#%&@"
CORACAO = -2   # codigo especial na grade: desenha um coracao
ESC = "\x1b["
RESET = ESC + "0m"

rng = np.random.default_rng(14)
CIMA = np.array([0.0, 1.0, 0.0])

VERDE = (45, 140, 60)
VERDE_ESCURO = (30, 105, 45)
LACO = (225, 30, 85)


# ---------------------------------------------------------------- utilidades

def normalizar(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


def rotacao_para(eixo):
    """Matriz que leva o eixo +y para a direcao 'eixo'."""
    a = eixo / np.linalg.norm(eixo)
    v = np.cross(CIMA, a)
    c = float(np.dot(CIMA, a))
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)


class Nuvem:
    """Junta todos os pontos (posicao, normal, cor, brilho, grupo, tipo).
    tipo 0 = petala, tipo 1 = resto (caule, folha, laco...)."""

    def __init__(self):
        self.partes = []

    def add(self, pos, nrm, cor, brilho, grupo, tipo=1):
        n = len(pos)
        cor = np.asarray(cor, float)
        if cor.ndim == 1:
            cor = np.tile(cor, (n, 1))
        brilho = np.broadcast_to(np.asarray(brilho, float), (n,))
        self.partes.append((pos, nrm, cor, brilho, np.full(n, grupo), np.full(n, tipo)))

    def montar(self):
        return [np.concatenate(x) for x in zip(*self.partes)]


# ---------------------------------------------------------------- geometria

def superficie_rosa(x, t):
    """Superficie classica de rosa em 3D: petalas em espiral que abrem para fora.
    x: 0 = base da petala, 1 = borda.  t: angulo da espiral (grande = miolo)."""
    p = (np.pi / 2) * np.exp(-t / (8 * np.pi))                 # inclinacao: miolo fechado, fora aberto
    u = 1 - (1 - np.mod(3.6 * t, 2 * np.pi) / np.pi) ** 4 / 2  # recorte de cada petala
    u = u + np.sin(15 * t) / 150                               # ondulacao na borda
    y = 1.95653 * x ** 2 * (1.27689 * x - 1) ** 2 * np.sin(p)  # petala curva (borda virada)
    r = u * (x * np.sin(p) + y * np.cos(p))
    h = u * (x * np.cos(p) - y * np.sin(p))
    return np.stack([r * np.cos(t), h, r * np.sin(t)], 1)


DENSIDADE = 1.0   # multiplica a quantidade de pontos (o modo pixels usa mais)


def qtd(n):
    return max(1, int(n * DENSIDADE))


def rosa(nuvem, centro, eixo, tamanho, cor, n, grupo):
    n = qtd(n)
    T0, T = -0.6 * np.pi, 15 * np.pi      # t < 0: petalas de fora levemente viradas pra fora
    x = rng.random(n) ** 0.8
    t = T0 + (T - T0) * rng.random(n) ** 1.5   # mais pontos nas petalas de fora (sao maiores)
    pos = superficie_rosa(x, t)
    # normal da superficie (para a luz mostrar o relevo de cada petala)
    dx = superficie_rosa(x + 1e-3, t) - pos
    dt = superficie_rosa(x, t + 1e-3) - pos
    nrm = normalizar(np.cross(dx, dt))

    k = (t - T0) / (T - T0)                # 0 = petalas de fora, 1 = miolo
    cor = np.asarray(cor, float)
    cores = cor * (1.08 - 0.5 * k)[:, None] * (0.8 + 0.3 * x)[:, None]
    cores = np.clip(cores + 40 * (x ** 6)[:, None], 0, 255)   # bordas um pouco mais claras
    brilho = (0.55 + 0.45 * x) * (1 - 0.4 * k)
    # contorno: escurece onde uma petala encontra a outra e clareia a borda de cada petala
    f = np.mod(3.6 * t, 2 * np.pi) / (2 * np.pi)
    junta = np.clip(np.minimum(f, 1 - f) / 0.12, 0, 1) ** 0.6
    brilho = brilho * (0.3 + 0.7 * junta) + 0.12 * (x > 0.92)
    cores = np.clip(cores * (0.55 + 0.45 * junta)[:, None], 0, 255)

    Rm = rotacao_para(np.asarray(eixo, float))
    nuvem.add(np.asarray(centro) + tamanho * (pos @ Rm.T), nrm @ Rm.T, cores, brilho, grupo, tipo=0)

    P, N, C, S = [], [], [], []

    # base verde (receptaculo)
    m = max(80, int(n * 0.03))
    y = -rng.random(m) * 0.18
    a = rng.uniform(0, 2 * np.pi, m)
    rho = 0.14 * (1 + y / 0.18) ** 0.7 + 0.02
    bx, bz = rho * np.cos(a), rho * np.sin(a)
    P.append(np.stack([bx, y, bz], 1))
    N.append(normalizar(np.stack([bx, np.zeros_like(bx), bz], 1)))
    C.append(np.tile(np.array(VERDE, float), (m, 1)))
    S.append(np.full(m, 0.7))

    # sepalas: 5 folhinhas verdes viradas para baixo, embaixo da flor
    for j in range(5):
        a = j * 2 * np.pi / 5 + 0.3
        m = max(60, int(n * 0.012))
        s = rng.random(m)
        w = rng.uniform(-1, 1, m)
        meia = 0.07 * np.sin(np.pi * s ** 0.7)
        radial = 0.05 + 0.42 * s
        alt = -0.05 - 0.25 * s ** 2
        ang = a + w * meia / np.maximum(radial, 0.05)
        sx, sz = radial * np.cos(ang), radial * np.sin(ang)
        P.append(np.stack([sx, alt, sz], 1))
        N.append(normalizar(np.stack([sx, np.full(m, 0.6), sz], 1)))
        C.append(np.tile(np.array(VERDE, float), (m, 1)))
        S.append(0.6 + 0.3 * (1 - np.abs(w)))

    pos = np.asarray(centro) + tamanho * (np.concatenate(P) @ Rm.T)
    nuvem.add(pos, np.concatenate(N) @ Rm.T, np.concatenate(C), np.concatenate(S), grupo)


def tubo(nuvem, p0, p1, p2, raio, n, cor, brilho, grupo):
    """Tubo ao longo de uma curva de Bezier (caules, fitas)."""
    p0, p1, p2 = map(np.asarray, (p0, p1, p2))
    n = qtd(n)
    t = rng.random(n)[:, None]
    pos = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
    tan = normalizar(2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1))
    ref = np.where(np.abs(tan[:, :1]) < 0.9, [[1.0, 0, 0]], [[0, 0, 1.0]])
    e1 = normalizar(np.cross(tan, ref))
    e2 = np.cross(tan, e1)
    th = rng.uniform(0, 2 * np.pi, n)[:, None]
    d = np.cos(th) * e1 + np.sin(th) * e2
    nuvem.add(pos + raio * d, d, cor, brilho, grupo)


def folha(nuvem, base, direcao, comprimento, largura, n, grupo):
    d = normalizar(np.asarray(direcao, float))
    lado = normalizar(np.cross(d, CIMA))
    nl = np.cross(lado, d)
    n = qtd(n)
    s = rng.random(n)
    w = rng.uniform(-1, 1, n)
    meia = largura * np.sin(np.pi * s ** 0.8)
    pos = (np.asarray(base) + d * (s * comprimento)[:, None] + lado * (w * meia)[:, None]
           + nl * (0.35 * np.abs(w) * meia - 0.25 * comprimento * s ** 2)[:, None])
    brilho = 0.55 + 0.35 * (1 - np.abs(w))
    brilho[np.abs(w) < 0.07] = 1.0                       # nervura central
    cor = np.where((np.abs(w) < 0.07)[:, None], VERDE, VERDE_ESCURO).astype(float)
    nuvem.add(pos, np.tile(nl, (n, 1)), cor, brilho, grupo)


def mosquitinhos(nuvem, n_cachos, grupo):
    """Florzinhas brancas de preenchimento entre as rosas."""
    for _ in range(n_cachos):
        ang = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.25, 0.95)
        centro = np.array([r * np.cos(ang), 0.55 - 0.55 * r ** 2 + rng.uniform(0, 0.1), r * np.sin(ang)])
        for _ in range(6):
            c = centro + rng.normal(0, 0.06, 3)
            d = normalizar(rng.normal(size=(qtd(14), 3)))
            nuvem.add(c + 0.022 * d, d, (250, 248, 240), 0.95, grupo)


def laco(nuvem, B, grupo):
    B = np.asarray(B, float)
    # anel em volta dos caules
    n = qtd(1500)
    a = rng.uniform(0, 2 * np.pi, n)
    b = rng.uniform(0, 2 * np.pi, n)
    R, r = 0.1, 0.035
    d = np.stack([np.cos(a) * np.cos(b), np.sin(b), np.sin(a) * np.cos(b)], 1)
    pos = B + np.stack([np.cos(a) * R, np.zeros(n), np.sin(a) * R], 1) + r * d
    nuvem.add(pos, d, LACO, 0.9, grupo)
    # duas alcas do laco, na frente
    frente = B + np.array([0, 0, 0.12])
    for lado in (-1, 1):
        n = qtd(900)
        th = rng.uniform(0, 2 * np.pi, n)
        c = frente + np.array([lado * 0.13, 0.03, 0])
        eixo = np.stack([lado * 0.12 * np.cos(th), 0.06 * np.sin(th), np.zeros(n)], 1)
        dd = normalizar(rng.normal(size=(n, 3)))
        nuvem.add(c + eixo + 0.02 * dd, dd, LACO, 0.95, grupo)
        # pontas da fita caindo
        tubo(nuvem, frente, frente + [lado * 0.05, -0.15, 0.02],
             frente + [lado * 0.14, -0.38, 0.03], 0.018, 500, LACO, 0.85, grupo)


def montar_buque():
    nuvem = Nuvem()
    inicio, espalha = {}, {}
    B = np.array([0.0, -0.75, 0.0])           # onde os caules se juntam (o laco)

    def caule_ate_laco(cabeca, grupo):
        h = np.asarray(cabeca, float)
        meio = np.array([h[0] * 0.3, (h[1] + B[1]) / 2, h[2] * 0.3])
        tubo(nuvem, h, meio, B, 0.022, 700, VERDE, 0.75, grupo)
        tubo(nuvem, B, B + [h[0] * 0.05, -0.3, h[2] * 0.05],
             B + [h[0] * 0.15, -0.6, h[2] * 0.15], 0.022, 450, VERDE, 0.7, grupo)

    g = 0
    # (os tempos abaixo sao quando cada parte comeca a se formar a partir da rosa inicial)
    # 1) rosa do centro do buque
    rosa(nuvem, (0, 0.6, 0), CIMA, 0.36, (225, 25, 55), 14000, g)
    caule_ate_laco((0, 0.6, 0), g)
    inicio[g], espalha[g] = 4.0, 2.0
    g += 1

    # 2) primeiro anel de rosas
    cores1 = [(255, 80, 140), (235, 35, 65), (255, 175, 205),
              (250, 240, 245), (205, 125, 255), (255, 150, 100)]
    for j in range(6):
        ang = j * np.pi / 3
        dirh = np.array([np.cos(ang), 0, np.sin(ang)])
        c = dirh * 0.55 + [0, 0.4, 0]
        rosa(nuvem, c, dirh * 0.7 + CIMA, 0.31, cores1[j], 7000, g)
        caule_ate_laco(c, g)
        inicio[g], espalha[g] = 5.0 + 0.5 * j, 1.5
        g += 1

    # 3) anel de fora
    cores2 = [(230, 30, 60), (255, 120, 170), (250, 240, 245), (255, 90, 120),
              (255, 190, 210), (225, 20, 50), (210, 140, 255)]
    for j in range(7):
        ang = j * 2 * np.pi / 7 + 0.45
        dirh = np.array([np.cos(ang), 0, np.sin(ang)])
        c = dirh * 0.95 + [0, 0.08, 0]
        rosa(nuvem, c, dirh * 1.2 + CIMA * 0.8, 0.27, cores2[j], 6000, g)
        caule_ate_laco(c, g)
        inicio[g], espalha[g] = 7.5 + 0.45 * j, 1.5
        g += 1

    # 4) folhas
    for j in range(8):
        ang = j * np.pi / 4 + 0.2
        dirh = np.array([np.cos(ang), 0, np.sin(ang)])
        if j % 2 == 0:
            folha(nuvem, B + [0, 0.25, 0] + dirh * 0.08, dirh * 0.9 + CIMA * 0.7, 0.5, 0.13, 1600, g)
        else:
            folha(nuvem, B + dirh * 0.06, dirh * 0.9 - CIMA * 0.5, 0.4, 0.11, 1200, g)
    inicio[g], espalha[g] = 10.5, 1.5
    g += 1

    # 5) florzinhas brancas e o laco
    mosquitinhos(nuvem, 12, g)
    inicio[g], espalha[g] = 11.0, 1.5
    g += 1
    laco(nuvem, B, g)
    inicio[g], espalha[g] = 11.5, 1.0

    pos, nrm, cor, brilho, grupo, tipo = nuvem.montar()
    atraso = np.array([inicio[x] for x in grupo]) + rng.random(len(pos)) * np.array([espalha[x] for x in grupo])
    fim = max(inicio[x] + espalha[x] for x in inicio)
    return pos, nrm, cor, brilho, atraso, tipo, fim


def foliolo(base, direcao, comp, larg, m):
    """Uma folhinha oval com ponta e borda serrilhada. Devolve (pos, normal, cor, brilho)."""
    d = normalizar(np.asarray(direcao, float))
    ref = CIMA if abs(d[1]) < 0.9 else np.array([0.0, 0.0, 1.0])
    lado = normalizar(np.cross(d, ref))
    nl = np.cross(lado, d)
    s = rng.random(m)
    w = rng.uniform(-1, 1, m)
    meia = larg * np.sin(np.pi * s ** 0.85) * (1 + 0.07 * np.sin(s * 45))   # serrilhado
    pos = (np.asarray(base) + d * (s * comp)[:, None] + lado * (w * meia)[:, None]
           + nl * (0.25 * np.abs(w) * meia - 0.12 * comp * s ** 2)[:, None])
    nervura = np.abs(w) < 0.08
    cor = np.where(nervura[:, None], (120, 175, 80), (50, 125, 50)).astype(float)
    cor *= (0.85 + 0.3 * rng.random(m))[:, None]                             # textura
    brilho = np.where(nervura, 0.9, 0.55 + 0.35 * (1 - np.abs(w)))
    return pos, np.tile(nl, (m, 1)), cor, brilho


def montar_inicial(n_flor, n_verde):
    """A rosa do comeco: uma rosa vermelha de caule comprido, com folhas.
    Tem exatamente um ponto para cada ponto do buque (n_flor petalas + n_verde resto)."""
    P, N, C, S = [], [], [], []

    # cabeca: parte de dentro da superficie da rosa -> taca com as pontas viradas pra fora
    T0, T = 3.5 * np.pi, 15 * np.pi
    x = rng.random(n_flor) ** 0.7
    t = T0 + (T - T0) * rng.random(n_flor) ** 1.2
    p = superficie_rosa(x, t)
    nrm = normalizar(np.cross(superficie_rosa(x + 1e-3, t) - p, superficie_rosa(x, t + 1e-3) - p))
    estica = np.array([1.0, 1.2, 1.0])
    p, nrm = p * estica, normalizar(nrm / estica)
    tam, topo_caule = 0.48, 0.3
    P.append(np.array([0, topo_caule, 0]) + tam * p)
    N.append(nrm)
    k = (t - T0) / (T - T0)                              # 0 = petalas de fora, 1 = miolo
    f = np.mod(3.6 * t, 2 * np.pi) / (2 * np.pi)
    junta = np.clip(np.minimum(f, 1 - f) / 0.12, 0, 1) ** 0.6
    vermelho = np.array([215, 18, 35], float)
    C.append(np.clip(vermelho * (1.1 - 0.45 * k)[:, None] * (0.85 + 0.25 * x)[:, None], 0, 255))
    S.append((0.55 + 0.45 * x) * (0.35 + 0.65 * junta) * (1 - 0.3 * k))

    # quantos pontos vao para cada parte verde
    n_sep = int(n_verde * 0.06)
    n_cau = int(n_verde * 0.30)
    n_fol = n_verde - n_sep - n_cau

    # sepalas: 5 pontinhas verde-claras embaixo da flor, viradas pra fora
    s = rng.random(n_sep)
    w = rng.uniform(-1, 1, n_sep)
    a = rng.integers(0, 5, n_sep) * 2 * np.pi / 5 + 0.4 + w * 0.22 * np.sin(np.pi * s ** 0.7)
    r = 0.03 + 0.22 * s
    P.append(np.stack([r * np.cos(a), topo_caule - 0.01 - 0.1 * s ** 2, r * np.sin(a)], 1))
    N.append(normalizar(np.stack([np.cos(a), np.full(n_sep, 0.8), np.sin(a)], 1)))
    C.append(np.tile([120.0, 175, 80], (n_sep, 1)))
    S.append(np.full(n_sep, 0.8))

    # caule: reto e comprido, verde claro em cima e mais escuro embaixo
    base_caule = -1.65
    u = rng.random(n_cau)
    th = rng.uniform(0, 2 * np.pi, n_cau)
    d = np.stack([np.cos(th), np.zeros(n_cau), np.sin(th)], 1)
    eixo = np.stack([0.015 * np.sin(u * 3), topo_caule + (base_caule - topo_caule) * u, np.zeros(n_cau)], 1)
    P.append(eixo + 0.026 * d)
    N.append(d)
    C.append(np.array([150.0, 205, 75]) * (1 - u[:, None]) + np.array([95.0, 120, 55]) * u[:, None])
    S.append(np.full(n_cau, 0.95))

    # folhas compostas: um cabinho saindo do caule com folhinhas em pares + uma na ponta
    grupos = [(-0.3, 0.2, 1.35), (-0.5, np.pi + 0.3, 1.45), (-0.78, 2.0, 1.3), (-0.95, -1.1, 1.4)]
    total_folh = 5 * len(grupos)
    m = n_fol // total_folh
    sobra = n_fol - m * total_folh
    for gi, (y, ang, esc) in enumerate(grupos):
        saida = np.array([np.cos(ang), 0.25, np.sin(ang)])
        lado = normalizar(np.cross(saida, CIMA))
        raiz = np.array([0.0, y, 0.0])
        comp_cabo = 0.42 * esc
        folhas = [(0.95, saida, 0.22), (0.45, saida + 1.3 * lado, 0.17), (0.45, saida - 1.3 * lado, 0.17),
                  (0.75, saida + 1.0 * lado, 0.19), (0.75, saida - 1.0 * lado, 0.19)]
        for fi, (frac, direc, comp) in enumerate(folhas):
            mm = m + (sobra if (gi == len(grupos) - 1 and fi == len(folhas) - 1) else 0)
            mm_cabo = mm // 6                                    # uma parte vira o cabinho
            uu = rng.random(mm_cabo) * frac
            P.append(raiz + normalizar(saida) * (uu * comp_cabo)[:, None]
                     + np.array([0, -0.06, 0]) * (uu ** 2)[:, None])
            N.append(np.tile(CIMA, (mm_cabo, 1)))
            C.append(np.tile([90.0, 130, 55], (mm_cabo, 1)))
            S.append(np.full(mm_cabo, 0.7))
            ponto = raiz + normalizar(saida) * frac * comp_cabo + np.array([0, -0.06 * frac ** 2, 0])
            fp, fn, fc, fb = foliolo(ponto, direc, comp * esc, 0.085 * esc, mm - mm_cabo)
            P.append(fp); N.append(fn); C.append(fc); S.append(fb)

    return (np.concatenate(P), np.concatenate(N), np.concatenate(C), np.concatenate(S))


# ---------------------------------------------------------------- animacao

class Cena:
    DURACAO_VOO = 1.6

    def __init__(self):
        pos, nrm, cor, brilho, atraso, tipo, fim = montar_buque()
        self.fim_montagem = fim + self.DURACAO_VOO
        f32 = lambda a: np.ascontiguousarray(a, dtype=np.float32)   # float32: mais rapido
        self.pos, self.nrm, self.cor, self.brilho, self.atraso = map(f32, (pos, nrm, cor, brilho, atraso))

        # a rosa inicial tem um ponto para cada ponto do buque:
        # petala da rosa inicial -> petala do buque, caule -> caule/folha/laco.
        # Pareamos pela altura, assim a "massa" de pontos escorre de forma organizada.
        petala = np.flatnonzero(tipo == 0)
        resto = np.flatnonzero(tipo == 1)
        ipos, inrm, icor, ibri = montar_inicial(len(petala), len(resto))
        destino = np.concatenate([petala[np.argsort(pos[petala, 1] + rng.normal(0, 0.08, len(petala)))],
                                  resto[np.argsort(pos[resto, 1] + rng.normal(0, 0.08, len(resto)))]])
        n_p = len(petala)
        origem = np.concatenate([np.argsort(ipos[:n_p, 1]), n_p + np.argsort(ipos[n_p:, 1])])
        self.ini_pos = np.empty_like(self.pos)
        self.ini_nrm = np.empty_like(self.nrm)
        self.ini_cor = np.empty_like(self.cor)
        self.ini_bri = np.empty_like(self.brilho)
        self.ini_pos[destino] = ipos[origem]
        self.ini_nrm[destino] = inrm[origem]
        self.ini_cor[destino] = icor[origem]
        self.ini_bri[destino] = ibri[origem]
        self.inicio_morph = float(self.atraso.min())
        # coracoes que sobem depois que o buque fica pronto: x, velocidade, fase, atraso
        self.coracoes = rng.random((16, 4))
        # luz vindo de cima, um pouco da esquerda e da frente (no espaco da camera)
        self.luz = normalizar(np.array([-0.45, 0.8, 0.45])).astype(np.float32)
        self.luz_e1 = normalizar(np.cross(self.luz, [0.0, 0.0, 1.0])).astype(np.float32)
        self.luz_e2 = np.cross(self.luz, self.luz_e1).astype(np.float32)

    RES_SOMBRA = 200

    def calcular_sombra(self, P, esc, zoom, ty, sub=1):
        """Shadow map: olha a cena do ponto de vista da luz e marca quem esta
        escondido atras de outra coisa (essas partes ficam na sombra)."""
        R = int(self.RES_SOMBRA * (1.4 if sub > 1 else 1))
        meio = 2.0 / zoom                                  # metade do tamanho da area coberta
        centro = np.array([0, ty, 0], np.float32)
        e1, e2, L = self.luz_e1, self.luz_e2, self.luz
        u0, v0 = centro @ e1, centro @ e2

        def celula_luz(Q):
            iu = ((Q @ e1 - u0) / meio * 0.5 + 0.5) * R
            iv = ((Q @ e2 - v0) / meio * 0.5 + 0.5) * R
            iu = np.clip(iu.astype(np.int64), 0, R - 1)
            iv = np.clip(iv.astype(np.int64), 0, R - 1)
            return iv * R + iu

        # metade dos pontos ja basta para "tampar" a luz
        Q = P[::2]
        cel = celula_luz(Q)
        d = Q @ L                                          # maior = mais perto da luz
        chave = cel * 4096 + np.clip((4 - d) * 400, 0, 4095).astype(np.int64)
        ordem = np.argsort(chave)
        cel_ord = cel[ordem]
        primeiro = ordem[np.flatnonzero(np.r_[True, cel_ord[1:] != cel_ord[:-1]])]
        mapa = np.full(R * R, -1e9, np.float32)
        mapa[cel[primeiro]] = d[primeiro]

        # um ponto esta na sombra se algo na frente dele (vista da luz) passa da margem
        Pe = P[esc]
        margem = 4.0 * (2 * meio / R) + 0.015
        return (Pe @ L) < mapa[celula_luz(Pe)] - margem

    def quadro(self, t, W, H, sub=1):
        """Devolve (indice do caractere, cor) para cada pixel da tela.
        sub=1: um pixel por caractere (modo letras).
        sub=2: dois pixels por caractere, um em cima do outro (modo pixels)."""
        if t >= self.fim_montagem:
            # buque pronto: usa tudo direto (bem mais rapido)
            pos, nrm, cor_base, brilho, e = self.pos, self.nrm, self.cor, self.brilho, None
        elif t < self.inicio_morph:
            # so a rosa inicial, parada no lugar
            pos, nrm, cor_base, brilho, e = self.ini_pos, self.ini_nrm, self.ini_cor, self.ini_bri, None
        else:
            # cada ponto viaja da rosa inicial ate o seu lugar no buque
            p = np.clip((t - self.atraso) / self.DURACAO_VOO, 0, 1)
            e = p * p * (3 - 2 * p)                       # acelera e desacelera suave
            e2 = e[:, None]
            pos = self.ini_pos + (self.pos - self.ini_pos) * e2
            giro = np.sin(np.pi * e) * 1.8                # redemoinho no meio do caminho
            c, s = np.cos(giro), np.sin(giro)
            pos = np.stack([pos[:, 0] * c - pos[:, 2] * s, pos[:, 1], pos[:, 0] * s + pos[:, 2] * c], 1)
            nrm = normalizar(self.ini_nrm + (self.nrm - self.ini_nrm) * e2)
            cor_base = self.ini_cor + (self.cor - self.ini_cor) * e2
            brilho = self.ini_bri + (self.brilho - self.ini_bri) * e

        # comeca enquadrando a rosa inicial e vai se afastando enquanto o buque se forma
        k = np.clip((t - self.inicio_morph) / 8.0, 0, 1)
        k = k * k * (3 - 2 * k)
        zoom = 1.2 + (0.98 - 1.2) * k
        ty = -0.02 + (-0.12 + 0.02) * k
        pitch = 0.3

        # camera gira em volta do buque
        yaw = t * 0.6
        cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
        M = (np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
             @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])).astype(np.float32)
        P = pos @ M.T
        Nn = nrm @ M.T

        D = 6.0
        f = D / (D - P[:, 2])
        escala = zoom * min(H * 0.88 / 2.3, W * 0.88 / (2 * 2.2))
        Hp = H * sub                        # linhas de pixels
        col = np.round(W / 2 + P[:, 0] * f * escala * 2).astype(np.int64)
        lin = np.round(Hp / 2 - (P[:, 1] - ty) * f * escala * sub).astype(np.int64)
        dentro = (col >= 0) & (col < W) & (lin >= 0) & (lin < Hp)

        # z-buffer: em cada celula fica so o ponto mais perto da camera
        idx = np.nonzero(dentro)[0]
        if len(idx) == 0:                   # ainda nao ha nada na tela
            return np.full((Hp, W), -1, np.int64), np.zeros((Hp, W, 3), np.int64)
        celula = lin[idx] * W + col[idx]
        # uma ordenacao so: por celula e, dentro dela, do mais perto pro mais longe
        longe = np.clip((4 - P[idx, 2]) * 32, 0, 255).astype(np.int64)
        ordem = np.argsort(celula * 256 + longe)
        cel_ord = celula[ordem]
        primeiro = np.flatnonzero(np.r_[True, cel_ord[1:] != cel_ord[:-1]])
        esc = idx[ordem[primeiro]]          # so os pontos que aparecem
        cel = cel_ord[primeiro]

        # luz e cor calculadas so para os pontos visiveis
        difusa = np.abs(Nn[esc] @ self.luz) ** 1.4         # mais contraste entre luz e sombra
        sombra = self.calcular_sombra(P, esc, zoom, ty, sub)
        luz = np.where(sombra, 0.3, 1.0)                     # quem esta na sombra recebe pouca luz
        lum = brilho[esc] * (0.1 + 0.9 * difusa * luz) + 0.2 * (difusa * luz) ** 10  # + reflexo
        lum *= 0.7 + 0.3 * np.clip((P[esc, 2] + 1.5) / 3, 0, 1)   # o que esta longe fica mais escuro
        lum = np.clip(lum, 0, 1)
        if sub == 1:
            cor = cor_base[esc] * (0.25 + 0.95 * lum)[:, None]   # letras: a densidade ja mostra a luz
        else:
            cor = cor_base[esc] * (0.06 + 1.15 * lum)[:, None]   # pixels: so a cor mostra a luz

        if e is not None:
            ee = e[esc]
            voando = (ee > 0) & (ee < 1)
            meio = np.sin(np.pi * ee[voando])                         # 1 no meio do voo
            lum[voando] = np.maximum(lum[voando], meio * (0.3 + 0.6 * rng.random(voando.sum())))
            mistura = (meio * 0.5)[:, None]
            cor[voando] = cor[voando] * (1 - mistura) + 255 * mistura  # pixels voando brilham

        chars = np.full(W * Hp, -1, np.int64)
        cores = np.zeros((W * Hp, 3), np.int64)
        n = len(RAMPA)
        idx_char = np.clip((lum * (n - 1)).astype(np.int64), 0, n - 1)
        idx_char[lum < 0.035] = -1                          # sombra bem escura vira vazio, como no video
        chars[cel] = idx_char
        cores[cel] = np.clip(cor, 0, 255).astype(np.int64) // 4 * 4
        chars, cores = chars.reshape(Hp, W), cores.reshape(Hp, W, 3)
        tapar_buracos(chars, cores)
        self.desenhar_coracoes(t, W, Hp, chars, cores, sub)
        return chars, cores

    # coracao em pixel art (modo pixels)
    FORMA_CORACAO = np.array([[0, 1, 0, 1, 0],
                              [1, 1, 1, 1, 1],
                              [1, 1, 1, 1, 1],
                              [0, 1, 1, 1, 0],
                              [0, 0, 1, 0, 0]], bool)

    def desenhar_coracoes(self, t, W, H, chars, cores, sub=1):
        idade = t - self.fim_montagem
        if idade <= 0:
            return
        tons = [(255, 105, 180), (255, 60, 110), (255, 170, 200), (230, 40, 80)]
        for i, (fx, vel, fase, atraso) in enumerate(self.coracoes):
            a = idade - atraso * 6
            if a <= 0:
                continue
            y = int(H - 1 - (a * (2 + 4 * vel) * sub) % (H + 6))
            x = int(fx * (W - 6) + 2 + 2 * np.sin(a * 1.5 + fase * 6))
            if sub == 1:
                if 0 <= y < H and 0 <= x < W and chars[y, x] < 0:   # so no fundo, atras do buque
                    chars[y, x] = CORACAO
                    cores[y, x] = tons[i % len(tons)]
            else:
                for dy, dx in zip(*np.nonzero(self.FORMA_CORACAO)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and chars[yy, xx] < 0:
                        chars[yy, xx] = len(RAMPA) - 1
                        cores[yy, xx] = tons[i % len(tons)]


def tapar_buracos(chars, cores):
    """Preenche furinhos: pixel vazio entre dois cheios (dos lados ou em cima/embaixo)."""
    cheio = chars >= 0
    esq = np.zeros_like(cheio); esq[:, 1:] = cheio[:, :-1]
    dir_ = np.zeros_like(cheio); dir_[:, :-1] = cheio[:, 1:]
    cima = np.zeros_like(cheio); cima[1:] = cheio[:-1]
    baixo = np.zeros_like(cheio); baixo[:-1] = cheio[1:]
    furo_h = ~cheio & esq & dir_
    furo_v = ~cheio & cima & baixo & ~furo_h
    ys, xs = np.nonzero(furo_h)
    chars[ys, xs] = chars[ys, xs - 1]
    cores[ys, xs] = cores[ys, xs - 1]
    ys, xs = np.nonzero(furo_v)
    chars[ys, xs] = chars[ys - 1, xs]
    cores[ys, xs] = cores[ys - 1, xs]


def desenhar_pixels(chars, cores):
    """Modo pixels: cada caractere mostra 2 pixels com o meio-bloco ▀
    (cor da frente = pixel de cima, cor de fundo = pixel de baixo)."""
    linhas = []
    cheio = (chars >= 0).tolist()
    co = cores.tolist()
    for r in range(len(cheio) // 2):
        partes, fg, bg = [], None, None
        c_cima, c_baixo = cheio[2 * r], cheio[2 * r + 1]
        k_cima, k_baixo = co[2 * r], co[2 * r + 1]
        for x in range(len(c_cima)):
            a, b = c_cima[x], c_baixo[x]
            if a and b:
                ca, cb = k_cima[x], k_baixo[x]
                if ca != fg:
                    partes.append(f"{ESC}38;2;{ca[0]};{ca[1]};{ca[2]}m"); fg = ca
                if cb != bg:
                    partes.append(f"{ESC}48;2;{cb[0]};{cb[1]};{cb[2]}m"); bg = cb
                partes.append("▀")
            elif a or b:
                c = k_cima[x] if a else k_baixo[x]
                if bg is not None:
                    partes.append(ESC + "49m"); bg = None
                if c != fg:
                    partes.append(f"{ESC}38;2;{c[0]};{c[1]};{c[2]}m"); fg = c
                partes.append("▀" if a else "▄")
            else:
                if bg is not None:
                    partes.append(ESC + "49m"); bg = None
                partes.append(" ")
        linhas.append("".join(partes) + RESET + ESC + "K")
    return linhas


def desenhar(chars, cores, colorido=True):
    linhas = []
    ch = chars.tolist()
    co = cores.tolist()
    for y in range(len(ch)):
        partes, ultima = [], None
        lc, lo = ch[y], co[y]
        for x in range(len(lc)):
            i = lc[x]
            if i == -1:
                partes.append(" ")
                continue
            if colorido:
                c = lo[x]
                if c != ultima:
                    partes.append(f"{ESC}38;2;{c[0]};{c[1]};{c[2]}m")
                    ultima = c
            partes.append("♥" if i == CORACAO else RAMPA[i])
        linhas.append("".join(partes) + (RESET if colorido else "") + (ESC + "K" if colorido else ""))
    return linhas


def linha_mensagem(mensagem, visiveis, largura, piscar):
    texto = mensagem[:visiveis]
    cursor = "▌" if (visiveis < len(mensagem) or piscar) else " "
    margem = max(0, (largura - len(mensagem)) // 2)
    return " " * margem + f"{ESC}1;38;2;255;105;180m{texto}{cursor}{RESET}{ESC}K"


def rodar(args):
    if os.name == "nt":
        os.system("")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    cena = Cena()
    reservadas = 2 if args.mensagem else 0
    inicio_msg = cena.fim_montagem + 0.5

    sys.stdout.write(ESC + "2J" + ESC + "?25l")
    t0 = time.perf_counter()
    try:
        while True:
            antes = time.perf_counter()
            t = (antes - t0) * args.velocidade
            if args.duracao and t > args.duracao:
                break
            term = shutil.get_terminal_size((100, 40))
            W, H = term.columns - 1, max(10, term.lines - reservadas - 1)
            if args.modo == "pixels":
                chars, cores = cena.quadro(t, W, H, sub=2)
                linhas = desenhar_pixels(chars, cores)
            else:
                chars, cores = cena.quadro(t, W, H)
                linhas = desenhar(chars, cores)
            tela = ESC + "H" + "\n".join(linhas)
            if args.mensagem:
                vis = int(max(0, t - inicio_msg) * 12)
                if vis > 0:
                    tela += "\n\n" + linha_mensagem(args.mensagem, min(vis, len(args.mensagem)),
                                                    W, int(t * 2) % 2 == 0)
            sys.stdout.write(tela)
            sys.stdout.flush()
            gasto = time.perf_counter() - antes
            if gasto < 1 / 30:
                time.sleep(1 / 30 - gasto)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + ESC + "?25h\n")
        sys.stdout.flush()


def main():
    p = argparse.ArgumentParser(description="Buque de rosas 3D em ASCII que se monta girando.")
    p.add_argument("--mensagem", default="", help="frase que aparece digitada depois que o buque fica pronto")
    p.add_argument("--velocidade", type=float, default=1.0, help="1.0 = normal, 0.7 = mais lento")
    p.add_argument("--duracao", type=float, default=0, help="segundos ate parar (0 = so com Ctrl+C)")
    p.add_argument("--modo", choices=["letras", "pixels"], default="letras",
                   help="letras = estilo ASCII do video; pixels = resolucao 2x maior, imagem mais lisa")
    p.add_argument("--qualidade", type=float, default=None,
                   help="multiplica a quantidade de pontos (padrao: 1 em letras, 1.35 em pixels)")
    p.add_argument("--foto", type=float, default=None, help=argparse.SUPPRESS)  # teste: imprime 1 quadro
    p.add_argument("--tam", default="120x45", help=argparse.SUPPRESS)
    args = p.parse_args()

    global DENSIDADE
    DENSIDADE = args.qualidade if args.qualidade else (1.35 if args.modo == "pixels" else 1.0)

    if args.foto is not None:
        W, H = map(int, args.tam.split("x"))
        chars, cores = Cena().quadro(args.foto, W, H)
        print("\n".join(desenhar(chars, cores, colorido=False)))
        return
    rodar(args)


if __name__ == "__main__":
    main()
