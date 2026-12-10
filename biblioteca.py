import base64
import ctypes
import json
import math
import os
import random
import re
import shutil
import string
import struct
import zlib
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk, filedialog

PASTA_BASE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
PASTA_CAPAS = os.path.join(PASTA_BASE, "Capas")
ARQUIVO_DB = os.path.join(PASTA_BASE, "livros.json")
ARQUIVO_HISTORICO_TXT = os.path.join(PASTA_BASE, "historico.txt")
ARQUIVO_USUARIOS = os.path.join(PASTA_BASE, "usuarios.json")


def resolver_caminho_capa(caminho_capa):
    """Resolve o caminho de uma capa (relativo ou legado) para um caminho existente no dispositivo atual."""
    if not caminho_capa:
        return ""

    caminho_limpo = str(caminho_capa).strip()
    if not caminho_limpo:
        return ""

    partes = [p for p in re.split(r"[\\/]+", caminho_limpo) if p]

    if not os.path.isabs(caminho_limpo):
        candidato = os.path.join(PASTA_BASE, *partes)
        if os.path.exists(candidato):
            return candidato

    if os.path.exists(caminho_limpo):
        return caminho_limpo

    nome_arquivo = partes[-1] if partes else os.path.basename(caminho_limpo)
    if nome_arquivo and os.path.isdir(PASTA_CAPAS):
        candidato_capas = os.path.join(PASTA_CAPAS, nome_arquivo)
        if os.path.exists(candidato_capas):
            return candidato_capas

        nome_lower = nome_arquivo.lower()
        for arquivo in os.listdir(PASTA_CAPAS):
            if arquivo.lower() == nome_lower:
                return os.path.join(PASTA_CAPAS, arquivo)

    return ""


def preparar_caminho_capa(caminho_origem):
    """Garante que a capa fique salva com caminho relativo dentro do projeto (pasta Capas)."""
    if not caminho_origem:
        return ""

    caminho_real = resolver_caminho_capa(caminho_origem)
    if not caminho_real:
        return str(caminho_origem).replace("\\", "/")

    base_abs = os.path.abspath(PASTA_BASE)
    origem_abs = os.path.abspath(caminho_real)

    try:
        if os.path.commonpath([base_abs, origem_abs]) == base_abs:
            return os.path.relpath(origem_abs, base_abs).replace(os.sep, "/")
    except ValueError:
        pass

    os.makedirs(PASTA_CAPAS, exist_ok=True)
    nome_arquivo = os.path.basename(origem_abs)
    nome_base, extensao = os.path.splitext(nome_arquivo)
    destino = os.path.join(PASTA_CAPAS, nome_arquivo)

    contador = 1
    while os.path.exists(destino):
        try:
            if os.path.samefile(origem_abs, destino):
                break
        except OSError:
            pass
        destino = os.path.join(PASTA_CAPAS, f"{nome_base}_{contador}{extensao}")
        contador += 1

    if not os.path.exists(destino):
        shutil.copy2(origem_abs, destino)

    return os.path.relpath(destino, base_abs).replace(os.sep, "/")


# ---------------------------------------------------------------------------
# Decoração floral desenhada em código (sem imagens externas)
# ---------------------------------------------------------------------------
def _png_rgba(largura, altura, linhas):
    """Codifica um PNG RGBA (com transparência) só com a biblioteca padrão."""
    bruto = b"".join(b"\x00" + linha for linha in linhas)

    def bloco(tipo, dados):
        corpo = tipo + dados
        return struct.pack(">I", len(dados)) + corpo + struct.pack(">I", zlib.crc32(corpo) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + bloco(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 6, 0, 0, 0))
        + bloco(b"IDAT", zlib.compress(bruto, 6))
        + bloco(b"IEND", b"")
    )


class TelaFloral:
    """Tela RGBA (alfa pré-multiplicado) onde as flores são pintadas com anti-aliasing."""

    def __init__(self, n):
        self.n = n
        self.R = [0.0] * (n * n)
        self.G = [0.0] * (n * n)
        self.B = [0.0] * (n * n)
        self.A = [0.0] * (n * n)

    def petala(self, cx, cy, ang, comp, larg, curva, cor_fn, onda=0.0, fase=0.0, expo=0.6, afunila=0.12, redonda=False):
        """Pétala/folha: eixo curvo a partir de (cx, cy), largura em forma de lança."""
        n = self.n
        R, G, B, A = self.R, self.G, self.B, self.A
        ca, sa = math.cos(ang), math.sin(ang)
        sin, pi = math.sin, math.pi

        xs, ys = [], []
        for k in range(7):
            t = k / 6.0
            u = comp * t
            v = curva * comp * t * t
            xs.append(cx + u * ca - v * sa)
            ys.append(cy + u * sa + v * ca)
        m = larg * 1.25 + 3
        x0 = max(0, int(min(xs) - m))
        x1 = min(n - 1, int(max(xs) + m) + 1)
        y0 = max(0, int(min(ys) - m))
        y1 = min(n - 1, int(max(ys) + m) + 1)

        for y in range(y0, y1 + 1):
            dy = y - cy
            base = y * n
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = dx * ca + dy * sa
                if u <= 0.0 or u >= comp:
                    continue
                t = u / comp
                vc = curva * comp * t * t
                if redonda:
                    q = 1.0 - t ** 2.4
                    hw = larg * (t ** 0.45) * (q ** 0.5) * 1.35 if q > 0 else 0.0
                else:
                    hw = larg * sin(pi * t ** expo) * (1.0 - afunila * t)
                if onda:
                    hw *= 1.0 + onda * sin(fase + 17.0 * t)
                if hw <= 0.4:
                    continue
                v = -dx * sa + dy * ca
                d = abs(v - vc)
                cov = hw - d + 0.5
                if cov <= 0.0:
                    continue
                if cov > 1.0:
                    cov = 1.0
                r, g, b = cor_fn(t, d / hw, v - vc, x, y)
                i = base + x
                inv = 1.0 - cov
                R[i] = r * cov + R[i] * inv
                G[i] = g * cov + G[i] * inv
                B[i] = b * cov + B[i] * inv
                A[i] = cov + A[i] * inv

    def disco(self, cx, cy, raio, cor, alfa=1.0):
        n = self.n
        x0, x1 = int(cx - raio - 1), int(cx + raio + 2)
        y0, y1 = int(cy - raio - 1), int(cy + raio + 2)
        for y in range(max(0, y0), min(n, y1)):
            for x in range(max(0, x0), min(n, x1)):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                cov = (raio - d + 0.5) * alfa
                if cov <= 0:
                    continue
                if cov > alfa:
                    cov = alfa
                i = y * n + x
                inv = 1.0 - cov
                self.R[i] = cor[0] * cov + self.R[i] * inv
                self.G[i] = cor[1] * cov + self.G[i] * inv
                self.B[i] = cor[2] * cov + self.B[i] * inv
                self.A[i] = cov + self.A[i] * inv

    def fio(self, cx, cy, ang, comp, curva, raio, cor, ini=0.0, fim=1.0, passos=None):
        """Traço curvo feito de pequenos discos (filetes dos estames)."""
        ca, sa = math.cos(ang), math.sin(ang)
        passos = passos or max(8, int(comp * 0.8))
        for k in range(passos + 1):
            t = ini + (fim - ini) * k / passos
            u = comp * t
            v = curva * comp * t * t
            self.disco(cx + u * ca - v * sa, cy + u * sa + v * ca, raio, cor)

    def png(self, x0, y0, larg, alt, girar180=False, espelho=False, opacidade=0.35):
        n, R, G, B, A = self.n, self.R, self.G, self.B, self.A
        linhas = []
        for j in range(alt):
            yy = y0 + ((alt - 1 - j) if girar180 else j)
            linha = bytearray()
            for i in range(larg):
                xx = x0 + ((larg - 1 - i) if (girar180 or espelho) else i)
                if 0 <= xx < n and 0 <= yy < n:
                    k = yy * n + xx
                    a = A[k]
                    if a > 0.004:
                        linha += bytes((
                            min(255, int(R[k] / a + 0.5)),
                            min(255, int(G[k] / a + 0.5)),
                            min(255, int(B[k] / a + 0.5)),
                            min(255, int(a * opacidade * 255 + 0.5)),
                        ))
                        continue
                linha += b"\xff\xff\xff\x00"
            linhas.append(bytes(linha))
        return _png_rgba(larg, alt, linhas)


# ---------------------------------------------------------------------------
# Paletas
# ---------------------------------------------------------------------------
def _mist(c, alvo, k):
    return (c[0] + (alvo[0] - c[0]) * k, c[1] + (alvo[1] - c[1]) * k, c[2] + (alvo[2] - c[2]) * k)


def _cor_lirio(t, s, vrel, x, y):
    f = s ** 1.5
    c = (238 + 13 * f, 148 + 66 * f, 184 + 46 * f)                 # centro rosa -> borda clara
    if t > 0.1 and s < 0.15:                                       # nervura central
        c = _mist(c, (212, 98, 146), (1.0 - s / 0.15) * 0.6)
    if t > 0.6:                                                    # ponta mais clara
        c = _mist(c, (254, 232, 240), (t - 0.6) * 0.9)
    if t < 0.34:                                                   # garganta verde-amarelada
        k = (0.34 - t) / 0.34
        c = _mist(c, (214, 228, 148), k * k * (0.95 - 0.35 * s))
    if 0.16 < t < 0.66 and s < 0.8 and (((x >> 1) * 73856093) ^ ((y >> 1) * 19349663)) % 15 == 0:
        c = _mist(c, (158, 56, 92), 0.6 * (1.0 - s / 0.8))         # pintinhas
    if vrel > 0:
        c = (c[0] * 0.985, c[1] * 0.975, c[2] * 0.98)              # luz lateral suave
    return c


def _cor_broto(t, s, vrel, x, y):
    c = (244 + 8 * s, 196 + 30 * s, 216 + 20 * s)
    if t < 0.4:
        c = _mist(c, (206, 226, 150), (0.4 - t) / 0.4 * 0.7)
    if s < 0.12:
        c = _mist(c, (222, 130, 170), (1.0 - s / 0.12) * 0.4)
    return c


def _cor_folha(t, s, vrel, x, y):
    c = (116 + 30 * t, 166 + 24 * t, 108 + 24 * t)
    if s < 0.1:
        c = _mist(c, (196, 220, 176), (1.0 - s / 0.1) * 0.7)
    elif s > 0.8:
        c = _mist(c, (150, 192, 134), (s - 0.8) * 2.0)
    return c


def _cor_azaleia(t, s, vrel, x, y):
    c = (254, 244 - 10 * (1 - t), 249 - 6 * (1 - t))
    if t < 0.5:                                                    # miolo rosado
        c = _mist(c, (242, 168, 200), (0.5 - t) / 0.5 * (0.85 - 0.5 * s))
    if s < 0.07 and t > 0.1:
        c = _mist(c, (230, 150, 184), 0.5)
    elif 0.28 < s < 0.34 and t > 0.2:
        c = _mist(c, (238, 190, 212), 0.4)
    if s > 0.88:
        c = _mist(c, (246, 214, 230), (s - 0.88) * 3.0)           # borda rosada
    return c


# ---------------------------------------------------------------------------
# Peças de flor
# ---------------------------------------------------------------------------
def _lirio(tela, cx, cy, escala=1.0, giro=-90.0):
    L = 118.0 * escala
    # 3 tépalas externas (mais estreitas) e 3 internas (mais largas e onduladas)
    for k in range(3):
        a = math.radians(giro + 120 * k)
        tela.petala(cx, cy, a, L, 21 * escala, 0.16 if k % 2 == 0 else -0.14, _cor_lirio, expo=0.62)
    for k in range(3):
        a = math.radians(giro + 60 + 120 * k)
        tela.petala(cx, cy, a, L * 0.96, 27 * escala, -0.15 if k % 2 == 0 else 0.17, _cor_lirio,
                    onda=0.07, fase=k * 1.7, expo=0.6)
    tela.disco(cx, cy, 10 * escala, (204, 224, 146), 0.95)
    # estames: filetes que sobem em leque e anteras ferrugem
    for ang_g, comp, curva in ((-118, 66, 0.20), (-100, 74, 0.10), (-84, 80, -0.02), (-66, 76, -0.12), (-48, 68, -0.22)):
        a = math.radians(ang_g)
        c = comp * escala
        tela.fio(cx, cy, a, c, curva, 1.25 * escala, (216, 214, 150), 0.0, 0.86)
        tela.fio(cx, cy, a, c, curva, 3.0 * escala, (176, 72, 58), 0.86, 1.0, passos=7)
        tela.fio(cx, cy, a, c, curva, 1.5 * escala, (204, 112, 86), 0.88, 0.97, passos=5)
    a = math.radians(-76)                                          # pistilo
    tela.fio(cx, cy, a, 92 * escala, -0.06, 1.5 * escala, (210, 226, 146), 0.0, 0.94)
    px = cx + 92 * escala * math.cos(a) + (-0.06 * 92 * escala) * (-math.sin(a))
    py = cy + 92 * escala * math.sin(a) + (-0.06 * 92 * escala) * math.cos(a)
    tela.disco(px, py, 3.6 * escala, (150, 188, 88))


def _azaleia(tela, cx, cy, raio, giro=0.0):
    for k in range(5):
        a = math.radians(giro + 72 * k)
        tela.petala(cx, cy, a, raio, raio * 0.56, 0.04 if k % 2 else -0.04, _cor_azaleia,
                    onda=0.045, fase=k * 1.3, redonda=True)
    for k in range(11):                                            # anel de estames rosados
        a = math.radians(giro + 33 * k)
        tela.fio(cx, cy, a, raio * 0.52, 0.04, 0.7, (232, 158, 186), 0.0, 0.92)
        tela.disco(cx + raio * 0.52 * math.cos(a), cy + raio * 0.52 * math.sin(a), 1.7, (190, 84, 116))
    tela.disco(cx, cy, raio * 0.09, (236, 212, 140))


def _broto(tela, cx, cy, ang, comp, larg):
    a = math.radians(ang)
    tela.petala(cx, cy, a - 0.09, comp, larg, 0.06, _cor_broto, expo=0.72, afunila=0.3)
    tela.petala(cx, cy, a + 0.09, comp, larg, -0.06, _cor_broto, expo=0.72, afunila=0.3)


def gerar_artes(opacidade=0.35):
    """Devolve os PNGs (bytes) das decorações florais, já com transparência."""
    n = 400
    tela = TelaFloral(n)
    cx, cy = 190, 232                      # centro do lírio no buffer
    folhas = ((-62, 138), (-6, 168), (56, 142))
    for ang, comp in folhas:               # folhas atrás do lírio
        tela.petala(cx, cy, math.radians(ang), comp, 11, 0.10 if ang < 0 else -0.10, _cor_folha, expo=0.7, afunila=0.2)
    _azaleia(tela, cx - 55, cy - 120, 62, giro=10)       # florzinha atrás, no alto
    _azaleia(tela, cx + 138, cy + 74, 44, giro=33)       # florzinha menor, embaixo
    _broto(tela, cx + 22, cy - 50, -52, 92, 12)          # botão de lírio
    _lirio(tela, cx, cy)

    # recorte "de canto": lírio a 80 px da borda esquerda e 90 px acima da borda inferior
    larg, alt = 270, 240
    x0, y0 = cx - 80, cy + 90 - alt
    canto_esq = tela.png(x0, y0, larg, alt, opacidade=opacidade)
    canto_dir = tela.png(x0, y0, larg, alt, girar180=True, opacidade=opacidade)
    # recorte "de faixa": linha horizontal passando pelo centro do lírio (bloco da pesquisa)
    fl, fa = 250, 124
    fx0, fy0 = cx - 30, cy - fa // 2
    faixa_esq = tela.png(fx0, fy0, fl, fa, opacidade=opacidade)
    faixa_dir = tela.png(fx0, fy0, fl, fa, espelho=True, opacidade=opacidade)
    return {"canto_esq": canto_esq, "canto_dir": canto_dir, "faixa_esq": faixa_esq, "faixa_dir": faixa_dir}


class FundoFloral:
    """Fundo decorativo de um bloco branco.

    Desenha as flores num Canvas e deixa os rótulos "transparentes": cada rótulo recebe, como
    imagem de fundo, o pedaço das flores que está atrás dele (o Tk não tem widgets transparentes).
    Se algo falhar nessa parte, os rótulos simplesmente ficam com o fundo branco normal.
    """

    def __init__(self, canvas, cor_fundo):
        self.canvas = canvas
        self.cor = cor_fundo
        self.pecas = []      # (PhotoImage, âncora, dx, dy)
        self.rotulos = []
        self.fatias = {}     # mantém referência das imagens de fundo dos rótulos
        self.ultimo = {}
        canvas.bind("<Configure>", self.redesenhar)

    def definir_pecas(self, pecas):
        self.pecas = pecas
        self.redesenhar()

    def _retangulos(self):
        largura = self.canvas.winfo_width()
        altura = self.canvas.winfo_height()
        retangulos = []
        for img, ancora, dx, dy in self.pecas:
            iw, ih = img.width(), img.height()
            x = (largura - iw if "e" in ancora else 0) + dx
            if "n" in ancora:
                y = 0
            elif "s" in ancora:
                y = altura - ih
            else:
                y = (altura - ih) // 2
            retangulos.append((img, int(x), int(y + dy), iw, ih))
        return retangulos

    def redesenhar(self, event=None):
        self.canvas.delete("floral")
        for img, x, y, _, _ in self._retangulos():
            self.canvas.create_image(x, y, image=img, anchor="nw", tags="floral")
        self.ultimo.clear()
        self.atualizar_rotulos()

    def _registrar(self, lbl, observar=None):
        self.rotulos.append(lbl)
        lbl.bind("<Configure>", lambda e, l=lbl: self.fatiar(l))
        if observar is not None:
            observar.bind("<Configure>", lambda e, l=lbl: self.fatiar(l), add="+")

    def rotulo(self, texto, fonte, cor_texto):
        lbl = tk.Label(
            self.canvas, text=texto, font=fonte, fg=cor_texto, bg=self.cor,
            bd=0, padx=0, pady=0, highlightthickness=0
        )
        self._registrar(lbl)
        return lbl

    def fundo_de(self, quadro):
        """Cria, por trás dos widgets de um Frame, um rótulo que mostra as flores naquele trecho.
        Chame logo depois de criar o Frame, antes de colocar os botões dentro dele."""
        lbl = tk.Label(quadro, bd=0, highlightthickness=0, bg=self.cor)
        lbl.place(x=0, y=0, relwidth=1, relheight=1)
        self._registrar(lbl, observar=quadro)
        return lbl

    def atualizar_rotulos(self):
        for lbl in self.rotulos:
            self.fatiar(lbl)

    def atualizar_texto(self, lbl, texto):
        if lbl.cget("text") == texto:
            return
        lbl.configure(image="", text=texto)
        self.ultimo.pop(lbl, None)
        self.fatias.pop(lbl, None)
        lbl.update_idletasks()
        self.fatiar(lbl)

    def fatiar(self, lbl):
        if not self.pecas:
            return
        try:
            lw, lh = lbl.winfo_width(), lbl.winfo_height()
            if lw <= 1 or lh <= 1:
                return
            lx = lbl.winfo_rootx() - self.canvas.winfo_rootx()
            ly = lbl.winfo_rooty() - self.canvas.winfo_rooty()
            chave = (lx, ly, lw, lh, self.canvas.winfo_width(), self.canvas.winfo_height())
            if self.ultimo.get(lbl) == chave:
                return
            self.ultimo[lbl] = chave

            sobrepostos = []
            for img, x, y, iw, ih in self._retangulos():
                ox1, oy1 = max(lx, x), max(ly, y)
                ox2, oy2 = min(lx + lw, x + iw), min(ly + lh, y + ih)
                if ox1 < ox2 and oy1 < oy2:
                    sobrepostos.append((img, x, y, ox1, oy1, ox2, oy2))

            if not sobrepostos:
                lbl.configure(image="")
                self.fatias.pop(lbl, None)
                return

            fatia = tk.PhotoImage(width=lw, height=lh)
            fatia.put(self.cor, to=(0, 0, lw, lh))
            for img, x, y, ox1, oy1, ox2, oy2 in sobrepostos:
                fatia.tk.call(
                    fatia.name, "copy", img.name,
                    "-from", ox1 - x, oy1 - y, ox2 - x, oy2 - y,
                    "-to", ox1 - lx, oy1 - ly
                )
            lbl.configure(image=fatia, compound="center")
            self.fatias[lbl] = fatia
        except tk.TclError:
            pass


class GdiplusStartupInput(ctypes.Structure):
    _fields_ = [
        ("GdiplusVersion", ctypes.c_uint32),
        ("DebugEventCallback", ctypes.c_void_p),
        ("SuppressBackgroundThread", ctypes.c_int),
        ("SuppressExternalCodecs", ctypes.c_int),
    ]


class GerenciadorBiblioteca:

    def __init__(self, caminho_arquivo=ARQUIVO_DB, caminho_historico=ARQUIVO_HISTORICO_TXT, caminho_usuarios=ARQUIVO_USUARIOS):
        self.caminho_arquivo = caminho_arquivo
        self.caminho_historico = caminho_historico
        self.caminho_usuarios = caminho_usuarios
        self.livros = {}
        self.historico = []
        self.usuarios = {}
        self.carregar_usuarios()
        self.carregar_dados()
        self.carregar_historico()
        self.salvar_historico()

    def gerar_id_unico(self):
        while True:
            novo_id = "".join(random.choices(string.digits, k=10))
            if novo_id not in self.livros:
                return novo_id

    def gerar_id_usuario(self):
        while True:
            novo_id = "".join(random.choices(string.digits, k=6))
            if novo_id not in self.usuarios:
                return novo_id

    def carregar_dados(self):
        if not os.path.exists(self.caminho_arquivo):
            self.livros = {}
            return

        try:
            with open(self.caminho_arquivo, "r", encoding="utf-8") as f:
                dados = json.load(f)
                if isinstance(dados, dict):
                    if "livros" in dados and isinstance(dados["livros"], dict):
                        acervo_bruto = dados.get("livros", {})
                    else:
                        acervo_bruto = dados

                    livros_limpos = {}
                    for isbn, info in acervo_bruto.items():
                        if isinstance(info, dict):
                            emp_id = info.get("emprestado_para_id", "")
                            emp_nome = info.get("emprestado_para_nome", "")
                            ultimo = info.get("ultimo_leitor", "")
                            if not emp_id and ultimo and "(ID:" in ultimo:
                                partes = ultimo.split("(ID:")
                                emp_nome = partes[0].strip()
                                emp_id = partes[1].replace(")", "").strip()
                            # Se só o ID foi gravado, recupera o nome no cadastro de usuários
                            if info.get("status") == "Emprestado" and emp_id and not emp_nome:
                                emp_nome = self.usuarios.get(emp_id, {}).get("nome", "")
                            livros_limpos[isbn] = {
                                "titulo": info.get("titulo", ""),
                                "autor": info.get("autor", ""),
                                "ano": int(info.get("ano", 2000)),
                                "genero": info.get("genero", "Outro"),
                                "status": info.get("status", "Disponível"),
                                "capa": info.get("capa", ""),
                                "emprestado_para_id": emp_id if info.get("status") == "Emprestado" else "",
                                "emprestado_para_nome": emp_nome if info.get("status") == "Emprestado" else ""
                            }
                    self.livros = livros_limpos
                else:
                    raise ValueError("Formato inválido.")
        except (json.JSONDecodeError, ValueError, UnicodeDecodeError):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_nome = f"{self.caminho_arquivo}_corrompido_{timestamp}.bak"
            shutil.copy(self.caminho_arquivo, backup_nome)
            self.livros = {}
        except Exception:
            self.livros = {}

    def carregar_historico(self):
        self.historico = []
        if os.path.exists(self.caminho_historico):
            try:
                with open(self.caminho_historico, "r", encoding="utf-8") as f:
                    linhas = [linha.strip() for linha in f.readlines() if linha.strip()]
                    self.historico = linhas
                return
            except Exception:
                self.historico = []

        caminho_json_antigo = os.path.join(PASTA_BASE, "historico.json")
        if os.path.exists(caminho_json_antigo):
            try:
                with open(caminho_json_antigo, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                    if isinstance(dados, list):
                        for item in dados:
                            if isinstance(item, str):
                                self.historico.append(item)
                            elif isinstance(item, dict):
                                usu = item.get("usuario", "-")
                                liv = item.get("livro", "-")
                                emp = item.get("emprestimo", item.get("data_hora", "-"))
                                self.historico.append(f"[{emp}] EMPRÉSTIMO | Usuário: {usu} | Livro: {liv}")
            except Exception:
                pass

    def carregar_usuarios(self):
        if not os.path.exists(self.caminho_usuarios):
            self.usuarios = {}
            return

        try:
            with open(self.caminho_usuarios, "r", encoding="utf-8") as f:
                dados = json.load(f)
                if isinstance(dados, dict):
                    self.usuarios = dados
                else:
                    self.usuarios = {}
        except Exception:
            self.usuarios = {}

    def salvar_dados(self):
        try:
            with open(self.caminho_arquivo, "w", encoding="utf-8") as f:
                json.dump(self.livros, f, indent=4, ensure_ascii=False)
            return True, "Dados salvos com sucesso."
        except Exception as e:
            return False, f"Erro ao gravar no disco: {e}"

    def salvar_historico(self):
        conteudo_txt = "\n".join(self.historico)
        try:
            with open(self.caminho_historico, "w", encoding="utf-8") as f:
                if conteudo_txt:
                    f.write(conteudo_txt + "\n")
                else:
                    f.write("")
        except Exception:
            pass

    def salvar_usuarios(self):
        try:
            with open(self.caminho_usuarios, "w", encoding="utf-8") as f:
                json.dump(self.usuarios, f, indent=4, ensure_ascii=False)
            return True, "Usuários salvos com sucesso."
        except Exception as e:
            return False, f"Erro ao salvar usuário: {e}"

    def cadastrar_usuario(self, user_id, nome, senha):
        if user_id in self.usuarios:
            return False, f"Já existe um usuário cadastrado com o ID: {user_id}"
        self.usuarios[user_id] = {
            "nome": nome,
            "senha": senha
        }
        sucesso, msg = self.salvar_usuarios()
        if not sucesso:
            return False, msg
        return True, f"Usuário '{nome}' (ID: {user_id}) cadastrado com sucesso!"

    def autenticar_usuario(self, user_id, senha):
        usuario = self.usuarios.get(user_id)
        if not usuario:
            return False, "ID de usuário não encontrado. Faça seu cadastro primeiro."
        if usuario.get("senha") != senha:
            return False, "Senha incorreta."
        return True, usuario.get("nome", "")

    def registrar_emprestimo(self, usuario_id, nome_usuario, titulo, isbn):
        agora = datetime.now().strftime("%d/%m/%Y às %H:%M:%S")
        identificacao = f"{nome_usuario} (ID: {usuario_id})"
        texto = f"[{agora}] EMPRÉSTIMO | Usuário: {identificacao} | Livro: {titulo} (ISBN: {isbn})"
        self.historico.insert(0, texto)
        self.salvar_historico()

    def registrar_devolucao(self, usuario_id, nome_usuario, titulo, isbn):
        agora = datetime.now().strftime("%d/%m/%Y às %H:%M:%S")
        identificacao = f"{nome_usuario} (ID: {usuario_id})"
        texto = f"[{agora}] DEVOLUÇÃO  | Usuário: {identificacao} | Livro: {titulo} (ISBN: {isbn})"
        self.historico.insert(0, texto)
        self.salvar_historico()

    def ler_historico_geral(self):
        return self.historico

    def formatar_status_exibicao(self, info):
        status = info.get("status", "Disponível")
        if status == "Emprestado":
            nome = info.get("emprestado_para_nome", "")
            uid = info.get("emprestado_para_id", "")
            if nome and uid:
                return f"Emprestado ({nome} - ID: {uid})"
            elif nome:
                return f"Emprestado ({nome})"
        return status

    def criar(self, isbn, titulo, autor, ano, genero, status, capa="", usuario_id=None):
        if not isbn:
            isbn = self.gerar_id_unico()
        if isbn in self.livros:
            return False, f"Já existe um livro cadastrado com o ISBN: {isbn}"

        emp_id = ""
        emp_nome = ""
        if status == "Emprestado":
            if not usuario_id or usuario_id not in self.usuarios:
                return False, "Erro: É necessário ter um cadastro e fazer login em 'Cadastro / Login' para emprestar um livro!"
            emp_id = usuario_id
            emp_nome = self.usuarios[usuario_id].get("nome", "")

        self.livros[isbn] = {
            "titulo": titulo,
            "autor": autor,
            "ano": int(ano),
            "genero": genero,
            "status": status,
            "capa": preparar_caminho_capa(capa),
            "emprestado_para_id": emp_id,
            "emprestado_para_nome": emp_nome
        }
        sucesso, msg = self.salvar_dados()
        if not sucesso:
            del self.livros[isbn]  # desfaz: não deixa um empréstimo "fantasma" só na memória
            return False, msg

        if status == "Emprestado":
            self.registrar_emprestimo(emp_id, emp_nome, titulo, isbn)
            return True, f"Livro cadastrado e emprestado para {emp_nome} (ID: {emp_id})!"

        return True, "Livro cadastrado no acervo com sucesso!"

    def ler_todos(self):
        return self.livros

    def buscar_por_termo(self, termo):
        if not termo:
            return self.livros

        termo_limpo = termo.strip().lower()
        resultado = {}
        for isbn, dados in self.livros.items():
            titulo = dados.get("titulo", "").lower()
            autor = dados.get("autor", "").lower()
            genero = dados.get("genero", "").lower()
            status = dados.get("status", "").lower()
            leitor = dados.get("emprestado_para_nome", "").lower()
            leitor_id = str(dados.get("emprestado_para_id", "")).lower()
            ano = str(dados.get("ano", "")).lower()
            if (termo_limpo in titulo or termo_limpo in autor or
                    termo_limpo in genero or termo_limpo in status or
                    termo_limpo in leitor or termo_limpo in leitor_id or
                    termo_limpo in ano or termo_limpo in isbn.lower()):
                resultado[isbn] = dados
        return resultado

    def atualizar(self, isbn_original, novo_isbn, titulo, autor, ano, genero, status, capa="", usuario_id=None):
        if isbn_original not in self.livros:
            return False, "Livro não encontrado no acervo."

        if isbn_original != novo_isbn and novo_isbn in self.livros:
            return False, f"O novo ISBN '{novo_isbn}' já pertence a outro livro."

        registro_antigo = self.livros.get(isbn_original, {})
        status_anterior = registro_antigo.get("status", "Disponível")
        dono_antigo_id = registro_antigo.get("emprestado_para_id", "")
        dono_antigo_nome = registro_antigo.get("emprestado_para_nome", "")

        emp_id = dono_antigo_id
        emp_nome = dono_antigo_nome

        if status == "Emprestado" and status_anterior != "Emprestado":
            if not usuario_id or usuario_id not in self.usuarios:
                return False, "Erro: É necessário ter um cadastro e estar logado em 'Cadastro / Login' para emprestar um livro!"
            emp_id = usuario_id
            emp_nome = self.usuarios[usuario_id].get("nome", "")

        elif status_anterior == "Emprestado" and status != "Emprestado":
            if not usuario_id or usuario_id not in self.usuarios:
                if dono_antigo_nome:
                    return False, (
                        f"Erro na Devolução: Você não está logado!\n\n"
                        f"Este livro está pendente na conta de {dono_antigo_nome} (ID: {dono_antigo_id}).\n"
                        f"Faça login na conta de {dono_antigo_nome} para devolver."
                    )
                return False, "Erro na Devolução: Faça login no sistema para devolver este livro!"

            if dono_antigo_id and usuario_id != dono_antigo_id:
                nome_logado = self.usuarios[usuario_id].get("nome", "")
                return False, (
                    f"Erro na Devolução: Conta incorreta!\n\n"
                    f"Você está logado como {nome_logado} (ID: {usuario_id}), mas este livro está pendente na conta de "
                    f"{dono_antigo_nome} (ID: {dono_antigo_id}).\n\n"
                    f"Apenas {dono_antigo_nome} pode devolver esta obra!"
                )
            emp_id = ""
            emp_nome = ""

        elif status == "Emprestado" and status_anterior == "Emprestado":
            if not emp_id:
                if not usuario_id or usuario_id not in self.usuarios:
                    return False, "Erro: É necessário ter um cadastro e estar logado para emprestar um livro!"
                emp_id = usuario_id
                emp_nome = self.usuarios[usuario_id].get("nome", "")

        livros_antes = dict(self.livros)

        if isbn_original != novo_isbn and isbn_original in self.livros:
            del self.livros[isbn_original]

        self.livros[novo_isbn] = {
            "titulo": titulo,
            "autor": autor,
            "ano": int(ano),
            "genero": genero,
            "status": status,
            "capa": preparar_caminho_capa(capa),
            "emprestado_para_id": emp_id,
            "emprestado_para_nome": emp_nome
        }
        sucesso, msg = self.salvar_dados()
        if not sucesso:
            # desfaz: se não gravou no disco, o empréstimo/devolução não pode valer só na memória
            self.livros.clear()
            self.livros.update(livros_antes)
            return False, msg

        if status != status_anterior:
            if status == "Emprestado":
                self.registrar_emprestimo(emp_id, emp_nome, titulo, novo_isbn)
                return True, f"Empréstimo registrado com sucesso na conta de {emp_nome} (ID: {emp_id})!"
            elif status_anterior == "Emprestado":
                id_dev = dono_antigo_id if dono_antigo_id else usuario_id
                nome_dev = dono_antigo_nome if dono_antigo_nome else self.usuarios.get(usuario_id, {}).get("nome", "")
                self.registrar_devolucao(id_dev, nome_dev, titulo, novo_isbn)
                return True, f"Devolução realizada com sucesso por {nome_dev} (ID: {id_dev})!"

        return True, "Dados do livro atualizados com sucesso!"

    def deletar(self, isbn):
        livro = self.livros.get(isbn)
        if livro is None:
            return False, "Livro não encontrado."

        # Um livro emprestado não pode sumir do acervo: o empréstimo ficaria sem devolução registrada
        if livro.get("status") == "Emprestado":
            nome = livro.get("emprestado_para_nome", "")
            uid = livro.get("emprestado_para_id", "")
            if nome and uid:
                quem = f"{nome} (ID: {uid})"
            else:
                quem = nome or "um leitor"
            return False, (
                f"Este livro está emprestado para {quem}.\n\n"
                f"Só é possível excluí-lo depois da devolução."
            )

        del self.livros[isbn]
        sucesso, msg = self.salvar_dados()
        if not sucesso:
            self.livros[isbn] = livro
            return False, msg
        return True, "Livro removido do acervo com sucesso!"

    def exportar_relatorio_pdf(self, caminho_destino):
        livros_ordenados = sorted(
            [{"isbn": isbn, **dados} for isbn, dados in self.livros.items()],
            key=lambda l: l["titulo"].lower()
        )

        try:
            from reportlab.lib.pagesizes import letter, landscape
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib import colors

            doc = SimpleDocTemplate(
                caminho_destino,
                pagesize=landscape(letter),
                leftMargin=30,
                rightMargin=30,
                topMargin=30,
                bottomMargin=30
            )
            styles = getSampleStyleSheet()
            elementos = []

            titulo = Paragraph("<b>Acervo Biblioteca</b>", styles["Title"])
            subtitulo = Paragraph(
                f"Emitido em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Total de Obras: {len(livros_ordenados)}",
                styles["Normal"]
            )
            elementos.extend([titulo, subtitulo, Spacer(1, 15)])

            dados_tabela = [["#", "ISBN", "Título da Obra", "Autor", "Ano", "Gênero", "Status"]]
            for i, liv in enumerate(livros_ordenados, start=1):
                dados_tabela.append([
                    str(i),
                    liv["isbn"],
                    liv["titulo"],
                    liv["autor"],
                    str(liv["ano"]),
                    liv["genero"],
                    self.formatar_status_exibicao(liv)
                ])

            tabela = Table(dados_tabela, colWidths=[25, 90, 210, 145, 45, 105, 125])
            tabela.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F8C8DC")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#6D4352")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#F5CAD8")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#FFF7FA"), colors.white]),
            ]))
            elementos.append(tabela)
            doc.build(elementos)
            return True, f"Relatório PDF gerado com sucesso em:\n{caminho_destino}"

        except ImportError:
            caminho_html = os.path.splitext(caminho_destino)[0] + ".html"
            linhas_html = "".join(
                f"<tr><td>{i}</td><td>{l['isbn']}</td><td>{l['titulo']}</td><td>{l['autor']}</td><td>{l['ano']}</td><td>{l['genero']}</td><td><b>{self.formatar_status_exibicao(l)}</b></td></tr>"
                for i, l in enumerate(livros_ordenados, 1)
            )
            conteudo_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Acervo Biblioteca</title>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; margin: 30px; background-color: #FFF7FA; color: #6D4352; }}
  h1 {{ color: #7A495A; margin-bottom: 5px; }}
  p.meta {{ color: #8E5B6D; font-size: 13px; margin-bottom: 20px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; background: white; border-radius: 8px; overflow: hidden; }}
  th, td {{ border: 1px solid #F5CAD8; padding: 9px 12px; text-align: center; font-size: 13px; color: #6D4352; }}
  th {{ background-color: #F8C8DC; color: #6D4352; }}
  tr:nth-child(even) {{ background-color: #FFF7FA; }}
</style>
</head>
<body onload="window.print()">
  <h1>Acervo Biblioteca</h1>
  <p class="meta">Emitido em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Total: {len(livros_ordenados)} obras cadastradas</p>
  <table>
    <thead><tr><th>#</th><th>ISBN</th><th>Título da Obra</th><th>Autor</th><th>Ano</th><th>Gênero</th><th>Status</th></tr></thead>
    <tbody>{linhas_html}</tbody>
  </table>
</body>
</html>"""
            with open(caminho_html, "w", encoding="utf-8") as f:
                f.write(conteudo_html)
            return True, (
                f"Relatório Web/Imprimível gerado em:\n{caminho_html}\n\n"
                f"(Para PDF direto: pip install reportlab)"
            )


class AppBiblioteca(tk.Tk):

    GENEROS = [
        "Aventura",
        "Biografia",
        "Clássico",
        "Comédia",
        "Conto",
        "Distopia",
        "Drama",
        "Fantasia",
        "Ficção Científica",
        "Mistério/Policial",
        "Poesia",
        "Romance",
        "Suspense/Thriller",
        "Terror/Horror",
        "Outro"
    ]

    STATUS_OPCOES = ["Disponível", "Emprestado"]

    COR_FUNDO = "#FFF8FB"
    COR_PAINEL = "#FFFFFF"
    COR_ROSA_CLARO = "#FCEEF4"
    COR_ROSA_MEDIO = "#F8C8DC"
    COR_ROSA_HOVER = "#F2B1CC"
    COR_BORDA = "#F5CAD8"
    COR_TEXTO = "#6D4352"

    FONTE_ROTULO = ("Segoe UI", 10, "bold")
    # Quão forte são as flores do fundo (0 = invisível, 1 = cor cheia). Valor baixo = fundo claro.
    OPACIDADE_FLORES = 0.42

    def __init__(self):
        super().__init__()
        self.db = GerenciadorBiblioteca()
        self.isbn_selecionado = None
        self.usuario_logado_id = None
        self.caminho_capa_atual = ""
        self.imagem_capa_tk = None
        self.imagens_florais = {}

        self.title("Acervo Biblioteca")
        self.geometry("980x660")
        self.minsize(880, 560)
        self.configure(bg=self.COR_FUNDO)

        self.configurar_estilo()
        self.criar_widgets()
        self.gerar_novo_id_campo()
        self.atualizar_tabela()
        # As flores são desenhadas logo depois de a janela aparecer (leva uma fração de segundo)
        self.after(30, self.carregar_decoracao)

    def carregar_decoracao(self):
        try:
            artes = gerar_artes(self.OPACIDADE_FLORES)
            self.imagens_florais = {
                nome: tk.PhotoImage(data=base64.b64encode(dados).decode("ascii"))
                for nome, dados in artes.items()
            }
        except Exception:
            return  # sem a decoração o programa funciona normalmente

        im = self.imagens_florais
        # Bloco do formulário: buquê no canto inferior esquerdo e outro (girado) no canto superior direito
        self.fundo_form.definir_pecas([(im["canto_esq"], "sw", 0, 0), (im["canto_dir"], "ne", 0, 0)])
        # Bloco da pesquisa: lírios sangrando pelas duas pontas da barra
        self.fundo_pesquisa.definir_pecas([(im["faixa_esq"], "w", 0, 0), (im["faixa_dir"], "e", 0, 0)])

    def criar_bloco_floral(self, **opcoes_pack):
        """Bloco branco com borda rosa cujo interior é um Canvas (onde ficam as flores)."""
        moldura = tk.Frame(self, bg=self.COR_PAINEL, highlightbackground=self.COR_BORDA, highlightthickness=2)
        moldura.pack(**opcoes_pack)
        canvas = tk.Canvas(moldura, bg=self.COR_PAINEL, highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)
        return canvas, FundoFloral(canvas, self.COR_PAINEL)

    def configurar_estilo(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.style.configure(".", background=self.COR_FUNDO, foreground=self.COR_TEXTO, font=("Segoe UI", 10))
        self.style.configure("TFrame", background=self.COR_FUNDO)
        self.style.configure("Card.TFrame", background=self.COR_PAINEL)

        self.style.configure(
            "Form.TLabel",
            background=self.COR_PAINEL,
            foreground=self.COR_TEXTO,
            font=("Segoe UI", 10, "bold")
        )

        self.style.configure(
            "TEntry",
            fieldbackground="#FFFFFF",
            foreground=self.COR_TEXTO,
            bordercolor=self.COR_BORDA,
            lightcolor=self.COR_ROSA_CLARO,
            darkcolor=self.COR_BORDA,
            padding=5
        )

        self.style.configure(
            "TCombobox",
            fieldbackground="#FFFFFF",
            background=self.COR_ROSA_CLARO,
            foreground=self.COR_TEXTO,
            arrowcolor=self.COR_TEXTO,
            bordercolor=self.COR_BORDA,
            padding=4
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#FFFFFF")],
            selectbackground=[("readonly", self.COR_ROSA_CLARO)],
            selectforeground=[("readonly", self.COR_TEXTO)]
        )

        self.style.configure(
            "TButton",
            background=self.COR_ROSA_MEDIO,
            foreground=self.COR_TEXTO,
            font=("Segoe UI", 10, "bold"),
            bordercolor=self.COR_BORDA,
            focuscolor=self.COR_ROSA_CLARO,
            padding=(12, 6)
        )
        self.style.map(
            "TButton",
            background=[("active", self.COR_ROSA_HOVER), ("disabled", self.COR_ROSA_CLARO)],
            foreground=[("disabled", "#B899A4")]
        )

        self.style.configure(
            "Secundario.TButton",
            background=self.COR_ROSA_CLARO,
            foreground=self.COR_TEXTO,
            font=("Segoe UI", 10, "bold"),
            bordercolor=self.COR_BORDA,
            padding=(10, 5)
        )
        self.style.map(
            "Secundario.TButton",
            background=[("active", self.COR_ROSA_MEDIO)]
        )

        self.style.configure(
            "TNotebook",
            background=self.COR_FUNDO,
            bordercolor=self.COR_BORDA
        )
        self.style.configure(
            "TNotebook.Tab",
            background=self.COR_ROSA_CLARO,
            foreground=self.COR_TEXTO,
            font=("Segoe UI", 10, "bold"),
            padding=(14, 6)
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", self.COR_ROSA_MEDIO)]
        )

        self.style.configure(
            "Treeview",
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            foreground=self.COR_TEXTO,
            rowheight=28,
            bordercolor=self.COR_BORDA,
            font=("Segoe UI", 10)
        )
        self.style.configure(
            "Treeview.Heading",
            background=self.COR_ROSA_MEDIO,
            foreground=self.COR_TEXTO,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=6
        )
        self.style.map(
            "Treeview.Heading",
            background=[("active", self.COR_ROSA_HOVER)]
        )
        self.style.map(
            "Treeview",
            background=[("selected", self.COR_ROSA_MEDIO)],
            foreground=[("selected", self.COR_TEXTO)]
        )

        self.style.configure(
            "Vertical.TScrollbar",
            background=self.COR_ROSA_CLARO,
            troughcolor="#FFFFFF",
            arrowcolor=self.COR_TEXTO,
            bordercolor=self.COR_BORDA
        )

    def criar_widgets(self):
        frame_topo = tk.Frame(self, bg=self.COR_PAINEL, highlightbackground=self.COR_BORDA, highlightthickness=2)
        frame_topo.pack(fill="x", padx=18, pady=(14, 6))

        lbl_titulo_app = tk.Label(
            frame_topo,
            text="Acervo Biblioteca",
            bg=self.COR_PAINEL,
            fg=self.COR_TEXTO,
            font=("Segoe UI", 15, "bold"),
            pady=6
        )
        lbl_titulo_app.pack()

        # ---------------- Bloco do formulário (com fundo floral) ----------------
        self.canvas_form, self.fundo_form = self.criar_bloco_floral(fill="x", padx=18, pady=6)
        self.canvas_form.columnconfigure(3, weight=1)

        def rotulo_form(texto):
            return self.fundo_form.rotulo(texto, self.FONTE_ROTULO, self.COR_TEXTO)

        rotulo_form("ISBN (ID Único):").grid(row=0, column=0, sticky="w", padx=(14, 6), pady=(12, 5))
        frame_id = tk.Frame(self.canvas_form, bg=self.COR_PAINEL)
        self.fundo_form.fundo_de(frame_id)
        frame_id.grid(row=0, column=1, padx=6, pady=(12, 5), sticky="w")

        self.txt_isbn = ttk.Entry(frame_id, width=16)
        self.txt_isbn.pack(side="left")
        btn_novo_id = ttk.Button(frame_id, text="Gerar ID", style="Secundario.TButton", command=self.gerar_novo_id_campo)
        btn_novo_id.pack(side="left", padx=(4, 0))

        rotulo_form("Título:").grid(row=0, column=2, sticky="w", padx=6, pady=(12, 5))
        self.txt_titulo = ttk.Entry(self.canvas_form, width=36)
        self.txt_titulo.grid(row=0, column=3, padx=6, pady=(12, 5), sticky="w")

        rotulo_form("Autor:").grid(row=1, column=0, sticky="w", padx=(14, 6), pady=5)
        self.txt_autor = ttk.Entry(self.canvas_form, width=25)
        self.txt_autor.grid(row=1, column=1, padx=6, pady=5, sticky="w")

        rotulo_form("Ano Publicação:").grid(row=1, column=2, sticky="w", padx=6, pady=5)
        self.txt_ano = ttk.Entry(self.canvas_form, width=15)
        self.txt_ano.grid(row=1, column=3, padx=6, pady=5, sticky="w")

        rotulo_form("Gênero:").grid(row=2, column=0, sticky="w", padx=(14, 6), pady=5)
        self.cb_genero = ttk.Combobox(self.canvas_form, values=self.GENEROS, state="readonly", width=23)
        self.cb_genero.current(0)
        self.cb_genero.grid(row=2, column=1, padx=6, pady=5, sticky="w")

        rotulo_form("Status:").grid(row=2, column=2, sticky="w", padx=6, pady=5)
        self.cb_status = ttk.Combobox(self.canvas_form, values=self.STATUS_OPCOES, state="readonly", width=18)
        self.cb_status.current(0)
        self.cb_status.grid(row=2, column=3, padx=6, pady=5, sticky="w")
        self.cb_status.bind("<<ComboboxSelected>>", self.ao_mudar_status_rapido)

        frame_botoes = tk.Frame(self.canvas_form, bg=self.COR_PAINEL)
        self.fundo_form.fundo_de(frame_botoes)
        frame_botoes.grid(row=3, column=0, columnspan=4, sticky="e", pady=(10, 12), padx=6)

        self.btn_salvar = ttk.Button(frame_botoes, text="Salvar Obra", command=self.acao_salvar)
        self.btn_salvar.pack(side="left", padx=4)

        self.btn_limpar = ttk.Button(frame_botoes, text="Limpar Campos", style="Secundario.TButton", command=self.limpar_campos)
        self.btn_limpar.pack(side="left", padx=4)

        self.btn_historico = ttk.Button(
            frame_botoes, text="Histórico Geral", style="Secundario.TButton",
            command=self.acao_ver_historico
        )
        self.btn_historico.pack(side="left", padx=4)

        self.btn_deletar = ttk.Button(
            frame_botoes, text="Excluir Livro", command=self.acao_deletar, state="disabled"
        )
        self.btn_deletar.pack(side="left", padx=4)

        self.lbl_preview_capa = tk.Label(
            self.canvas_form,
            text="Sem Capa",
            bg=self.COR_ROSA_CLARO,
            fg=self.COR_TEXTO,
            width=14,
            height=6,
            relief="ridge",
            bd=1
        )
        self.lbl_preview_capa.grid(row=0, column=4, rowspan=3, padx=(12, 16), pady=(12, 4))

        btn_escolher_capa = ttk.Button(
            self.canvas_form,
            text="Selecionar Capa",
            style="Secundario.TButton",
            command=self.acao_selecionar_capa
        )
        btn_escolher_capa.grid(row=3, column=4, padx=(12, 16), pady=(2, 12))

        # ---------------- Bloco da pesquisa (com fundo floral) ----------------
        self.canvas_pesquisa, self.fundo_pesquisa = self.criar_bloco_floral(fill="x", padx=18, pady=4)

        self.fundo_pesquisa.rotulo("🌸 Buscar no Acervo:", self.FONTE_ROTULO, self.COR_TEXTO).pack(
            side="left", padx=(12, 5), pady=10
        )
        self.txt_busca = ttk.Entry(self.canvas_pesquisa, width=28)
        self.txt_busca.pack(side="left", padx=5, pady=10)
        self.txt_busca.bind("<KeyRelease>", self.ao_digitar_busca)

        btn_limpar_busca = ttk.Button(self.canvas_pesquisa, text="✿ Limpar Filtro", style="Secundario.TButton", command=self.limpar_busca)
        btn_limpar_busca.pack(side="left", padx=4, pady=10)

        self.btn_login = ttk.Button(
            self.canvas_pesquisa,
            text="Cadastro / Login",
            style="Secundario.TButton",
            command=self.acao_abrir_cadastro_login
        )
        self.btn_login.pack(side="left", padx=4, pady=10)

        self.lbl_usuario_ativo = self.fundo_pesquisa.rotulo(
            "Leitor: Nenhum logado", ("Segoe UI", 9, "bold"), self.COR_TEXTO
        )
        self.lbl_usuario_ativo.pack(side="left", padx=8, pady=10)

        self.btn_pdf = ttk.Button(
            self.canvas_pesquisa, text="Gerar Relatório PDF", command=self.acao_gerar_pdf
        )
        self.btn_pdf.pack(side="right", padx=(5, 12), pady=10)

        # ---------------- Tabela ----------------
        frame_tabela = tk.Frame(self, bg=self.COR_PAINEL, highlightbackground=self.COR_BORDA, highlightthickness=2, padx=4, pady=4)
        frame_tabela.pack(fill="both", expand=True, padx=18, pady=(6, 10))

        colunas = ("isbn", "titulo", "autor", "ano", "genero", "status")
        self.tabela = ttk.Treeview(frame_tabela, columns=colunas, show="headings")

        self.tabela.heading("isbn", text="✿ ISBN", anchor="center", command=lambda: self.ordenar_coluna("isbn", False))
        self.tabela.heading("titulo", text="✿ Título da Obra", anchor="center", command=lambda: self.ordenar_coluna("titulo", False))
        self.tabela.heading("autor", text="✿ Autor", anchor="center", command=lambda: self.ordenar_coluna("autor", False))
        self.tabela.heading("ano", text="✿ Ano", anchor="center", command=lambda: self.ordenar_coluna("ano", False))
        self.tabela.heading("genero", text="✿ Gênero", anchor="center", command=lambda: self.ordenar_coluna("genero", False))
        self.tabela.heading("status", text="✿ Status", anchor="center", command=lambda: self.ordenar_coluna("status", False))

        self.tabela.column("isbn", width=110, minwidth=95, anchor="center")
        self.tabela.column("titulo", width=230, minwidth=170, anchor="center")
        self.tabela.column("autor", width=155, minwidth=115, anchor="center")
        self.tabela.column("ano", width=60, anchor="center")
        self.tabela.column("genero", width=145, minwidth=110, anchor="center")
        self.tabela.column("status", width=190, minwidth=150, anchor="center")

        self.tabela.tag_configure("par", background="#FFFFFF")
        self.tabela.tag_configure("impar", background="#FFF7FA")

        scrollbar = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=scrollbar.set)

        self.tabela.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.lbl_status = tk.Label(
            self,
            text="Acervo Biblioteca pronto para uso.",
            bg=self.COR_ROSA_CLARO,
            fg=self.COR_TEXTO,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            padx=10,
            pady=4
        )
        self.lbl_status.pack(side="bottom", fill="x")

        self.tabela.bind("<<TreeviewSelect>>", self.ao_selecionar_livro)

    def ao_mudar_status_rapido(self, event=None):
        if not self.isbn_selecionado:
            return
        isbn_atual = self.isbn_selecionado
        dados_atuais = self.db.ler_todos().get(isbn_atual)
        if not dados_atuais:
            return
        novo_status = self.cb_status.get()
        status_antigo = dados_atuais.get("status", "Disponível")
        if novo_status == status_antigo:
            return

        # A troca rápida altera SOMENTE o status: os demais dados vêm do acervo,
        # assim um campo digitado pela metade (ex.: ano inválido) nunca é gravado por acidente.
        sucesso, msg = self.db.atualizar(
            isbn_atual, isbn_atual,
            dados_atuais.get("titulo", ""),
            dados_atuais.get("autor", ""),
            dados_atuais.get("ano", 2000),
            dados_atuais.get("genero", "Outro"),
            novo_status,
            dados_atuais.get("capa", ""),
            self.usuario_logado_id
        )
        if sucesso:
            messagebox.showinfo("Movimentação Registrada", msg)
            self.atualizar_tabela()
            self.lbl_status.config(text=msg)
        else:
            self.cb_status.set(status_antigo)
            messagebox.showerror("Operação Bloqueada", msg)

    def atualizar_indicador_usuario(self):
        if self.usuario_logado_id and self.usuario_logado_id in self.db.usuarios:
            nome = self.db.usuarios[self.usuario_logado_id]["nome"]
            self.fundo_pesquisa.atualizar_texto(
                self.lbl_usuario_ativo,
                f"Leitor ativo: {nome} (ID: {self.usuario_logado_id})"
            )
        else:
            self.usuario_logado_id = None
            self.fundo_pesquisa.atualizar_texto(self.lbl_usuario_ativo, "Leitor: Nenhum logado")

    def acao_abrir_cadastro_login(self):
        janela_auth = tk.Toplevel(self)
        janela_auth.title("Cadastro e Login de Leitores")
        janela_auth.geometry("460x340")
        janela_auth.configure(bg=self.COR_FUNDO)
        janela_auth.transient(self)
        janela_auth.grab_set()

        abas = ttk.Notebook(janela_auth)
        abas.pack(fill="both", expand=True, padx=16, pady=14)

        aba_login = tk.Frame(abas, bg=self.COR_PAINEL, padx=18, pady=16)
        aba_cadastro = tk.Frame(abas, bg=self.COR_PAINEL, padx=18, pady=16)

        abas.add(aba_login, text="Fazer Login")
        abas.add(aba_cadastro, text="Novo Cadastro")

        tk.Label(
            aba_login,
            text="Acesse com seu ID e Senha para emprestar ou devolver livros",
            bg=self.COR_PAINEL,
            fg=self.COR_TEXTO,
            font=("Segoe UI", 9, "bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        ttk.Label(aba_login, text="ID do Usuário:", style="Form.TLabel").grid(row=1, column=0, sticky="w", pady=6)
        txt_login_id = ttk.Entry(aba_login, width=24)
        txt_login_id.grid(row=1, column=1, sticky="w", padx=8, pady=6)

        ttk.Label(aba_login, text="Senha:", style="Form.TLabel").grid(row=2, column=0, sticky="w", pady=6)
        txt_login_senha = ttk.Entry(aba_login, width=24, show="*")
        txt_login_senha.grid(row=2, column=1, sticky="w", padx=8, pady=6)

        if self.usuario_logado_id:
            txt_login_id.insert(0, self.usuario_logado_id)

        def confirmar_login():
            uid = txt_login_id.get().strip()
            senha = txt_login_senha.get().strip()
            if not uid or not senha:
                messagebox.showerror("Atenção", "Informe o ID do usuário e a senha.", parent=janela_auth)
                return
            ok, resultado = self.db.autenticar_usuario(uid, senha)
            if ok:
                self.usuario_logado_id = uid
                self.atualizar_indicador_usuario()
                messagebox.showinfo(
                    "Login Realizado",
                    f"Bem-vindo(a), {resultado} (ID: {uid})!",
                    parent=janela_auth
                )
                janela_auth.destroy()
            else:
                messagebox.showerror("Falha no Login", resultado, parent=janela_auth)

        def sair_conta():
            self.usuario_logado_id = None
            self.atualizar_indicador_usuario()
            messagebox.showinfo("Sessão Encerrada", "Nenhum leitor está logado no momento.", parent=janela_auth)
            janela_auth.destroy()

        frame_btn_login = tk.Frame(aba_login, bg=self.COR_PAINEL)
        frame_btn_login.grid(row=3, column=0, columnspan=2, pady=(16, 4))

        ttk.Button(frame_btn_login, text="Entrar", command=confirmar_login).pack(side="left", padx=5)
        ttk.Button(frame_btn_login, text="Desconectar Leitor", style="Secundario.TButton", command=sair_conta).pack(side="left", padx=5)

        tk.Label(
            aba_cadastro,
            text="Cadastre um novo leitor com ID único e senha pessoal",
            bg=self.COR_PAINEL,
            fg=self.COR_TEXTO,
            font=("Segoe UI", 9, "bold")
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))

        ttk.Label(aba_cadastro, text="ID do Usuário:", style="Form.TLabel").grid(row=1, column=0, sticky="w", pady=5)
        txt_cad_id = ttk.Entry(aba_cadastro, width=16)
        txt_cad_id.grid(row=1, column=1, sticky="w", padx=6, pady=5)
        txt_cad_id.insert(0, self.db.gerar_id_usuario())

        def gerar_outro_id_user():
            txt_cad_id.delete(0, tk.END)
            txt_cad_id.insert(0, self.db.gerar_id_usuario())

        ttk.Button(aba_cadastro, text="Gerar ID", style="Secundario.TButton", command=gerar_outro_id_user).grid(row=1, column=2, padx=4, pady=5)

        ttk.Label(aba_cadastro, text="Nome do Leitor:", style="Form.TLabel").grid(row=2, column=0, sticky="w", pady=5)
        txt_cad_nome = ttk.Entry(aba_cadastro, width=26)
        txt_cad_nome.grid(row=2, column=1, columnspan=2, sticky="w", padx=6, pady=5)

        ttk.Label(aba_cadastro, text="Criar Senha:", style="Form.TLabel").grid(row=3, column=0, sticky="w", pady=5)
        txt_cad_senha = ttk.Entry(aba_cadastro, width=26, show="*")
        txt_cad_senha.grid(row=3, column=1, columnspan=2, sticky="w", padx=6, pady=5)

        def confirmar_cadastro():
            uid = txt_cad_id.get().strip()
            nome = txt_cad_nome.get().strip()
            senha = txt_cad_senha.get().strip()
            if not uid or not nome or not senha:
                messagebox.showerror("Atenção", "Preencha ID, Nome e Senha para cadastrar.", parent=janela_auth)
                return
            ok, msg = self.db.cadastrar_usuario(uid, nome, senha)
            if ok:
                self.usuario_logado_id = uid
                self.atualizar_indicador_usuario()
                messagebox.showinfo("Cadastro Concluído", f"{msg}\nVocê já está conectado!", parent=janela_auth)
                janela_auth.destroy()
            else:
                messagebox.showerror("Erro no Cadastro", msg, parent=janela_auth)

        ttk.Button(aba_cadastro, text="Cadastrar e Entrar", command=confirmar_cadastro).grid(row=4, column=0, columnspan=3, pady=(14, 4))

    def acao_ver_historico(self):
        janela_hist = tk.Toplevel(self)
        janela_hist.title("Histórico Geral de Empréstimos e Devoluções")
        janela_hist.geometry("760x440")
        janela_hist.configure(bg=self.COR_FUNDO)
        janela_hist.transient(self)
        janela_hist.grab_set()

        quadro_topo = tk.Frame(janela_hist, bg=self.COR_PAINEL, highlightbackground=self.COR_BORDA, highlightthickness=2, padx=14, pady=10)
        quadro_topo.pack(fill="x", padx=16, pady=(14, 8))

        historico = self.db.ler_historico_geral()
        tk.Label(
            quadro_topo,
            text="Histórico Geral",
            bg=self.COR_PAINEL,
            fg=self.COR_TEXTO,
            font=("Segoe UI", 15, "bold"),
            anchor="w"
        ).pack(fill="x")

        quadro_texto = tk.Frame(janela_hist, bg=self.COR_PAINEL, highlightbackground=self.COR_BORDA, highlightthickness=2, padx=8, pady=8)
        quadro_texto.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        caixa_texto = tk.Text(
            quadro_texto,
            bg="#FFFFFF",
            fg=self.COR_TEXTO,
            font=("Consolas", 10),
            wrap="word",
            relief="flat",
            padx=10,
            pady=10
        )
        scroll_h = ttk.Scrollbar(quadro_texto, orient="vertical", command=caixa_texto.yview)
        caixa_texto.configure(yscrollcommand=scroll_h.set)

        if historico:
            conteudo = "\n\n".join(historico)
        else:
            conteudo = "Nenhum empréstimo ou devolução registrado até o momento."

        caixa_texto.insert("1.0", conteudo)
        caixa_texto.configure(state="disabled")

        caixa_texto.pack(side="left", fill="both", expand=True)
        scroll_h.pack(side="right", fill="y")

    def gerar_novo_id_campo(self):
        novo_id = self.db.gerar_id_unico()
        self.txt_isbn.delete(0, tk.END)
        self.txt_isbn.insert(0, novo_id)
        self.isbn_selecionado = None
        self.btn_deletar.configure(state="disabled")
        if hasattr(self, "tabela") and self.tabela.selection():
            self.tabela.selection_remove(self.tabela.selection())

    def acao_selecionar_capa(self):
        pasta_inicial = PASTA_CAPAS if os.path.isdir(PASTA_CAPAS) else PASTA_BASE
        caminho = filedialog.askopenfilename(
            title="Selecionar Imagem da Capa",
            initialdir=pasta_inicial,
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("Todos os arquivos", "*.*")]
        )
        if caminho:
            self.caminho_capa_atual = preparar_caminho_capa(caminho)
            self.exibir_preview_capa(self.caminho_capa_atual)

    def carregar_imagem_gdiplus(self, caminho, larg=100, alt=135):
        gdiplus = ctypes.windll.gdiplus
        token = ctypes.c_size_t()
        startup_in = GdiplusStartupInput(1, None, 0, 0)
        if gdiplus.GdiplusStartup(ctypes.byref(token), ctypes.byref(startup_in), None) != 0:
            raise RuntimeError("GDI+ indisponível")

        bitmap = ctypes.c_void_p()
        thumb = ctypes.c_void_p()
        try:
            status = gdiplus.GdipCreateBitmapFromFile(ctypes.c_wchar_p(os.path.abspath(caminho)), ctypes.byref(bitmap))
            if status != 0 or not bitmap:
                raise RuntimeError("Falha ao abrir imagem")

            status = gdiplus.GdipGetImageThumbnail(
                bitmap, ctypes.c_uint(larg), ctypes.c_uint(alt),
                ctypes.byref(thumb), None, None
            )
            if status != 0 or not thumb:
                raise RuntimeError("Falha ao redimensionar")

            foto = tk.PhotoImage(width=larg, height=alt)
            argb = ctypes.c_uint32()
            for y in range(alt):
                linha = []
                for x in range(larg):
                    gdiplus.GdipBitmapGetPixel(thumb, ctypes.c_int(x), ctypes.c_int(y), ctypes.byref(argb))
                    val = argb.value
                    a = (val >> 24) & 0xFF
                    if a < 30:
                        linha.append(self.COR_ROSA_CLARO)
                    else:
                        r = (val >> 16) & 0xFF
                        g = (val >> 8) & 0xFF
                        b = val & 0xFF
                        linha.append(f"#{r:02x}{g:02x}{b:02x}")
                foto.put("{" + " ".join(linha) + "}", to=(0, y))
            return foto
        finally:
            if thumb:
                gdiplus.GdipDisposeImage(thumb)
            if bitmap:
                gdiplus.GdipDisposeImage(bitmap)

    def exibir_preview_capa(self, caminho):
        caminho_real = resolver_caminho_capa(caminho)
        if not caminho_real or not os.path.exists(caminho_real):
            self.imagem_capa_tk = None
            self.lbl_preview_capa.config(image="", text="Sem Capa", width=14, height=6)
            return

        try:
            from PIL import Image, ImageTk
            img = Image.open(caminho_real)
            img = img.resize((100, 135))
            self.imagem_capa_tk = ImageTk.PhotoImage(img)
            self.lbl_preview_capa.config(image=self.imagem_capa_tk, text="", width=100, height=135)
            return
        except Exception:
            pass

        try:
            self.imagem_capa_tk = self.carregar_imagem_gdiplus(caminho_real, 100, 135)
            self.lbl_preview_capa.config(image=self.imagem_capa_tk, text="", width=100, height=135)
            return
        except Exception:
            pass

        try:
            img_tk = tk.PhotoImage(file=caminho_real)
            fator_x = max(1, img_tk.width() // 100)
            fator_y = max(1, img_tk.height() // 135)
            fator = max(fator_x, fator_y)
            self.imagem_capa_tk = img_tk.subsample(fator, fator)
            self.lbl_preview_capa.config(image=self.imagem_capa_tk, text="", width=100, height=135)
        except Exception:
            nome_arq = os.path.basename(caminho_real)
            self.imagem_capa_tk = None
            self.lbl_preview_capa.config(image="", text=f"Capa:\n{nome_arq[:12]}", width=14, height=6)

    def validar_isbn(self, isbn):
        isbn_limpo = re.sub(r"[-\s]", "", isbn)
        return bool(re.match(r"^(\w{10}|\d{13})$", isbn_limpo))

    def validar_ano(self, ano_str):
        if not ano_str.isdigit():
            return False
        ano = int(ano_str)
        ano_atual = datetime.now().year
        return 1450 <= ano <= (ano_atual + 1)

    def limpar_campos(self):
        self.txt_isbn.delete(0, tk.END)
        self.txt_titulo.delete(0, tk.END)
        self.txt_autor.delete(0, tk.END)
        self.txt_ano.delete(0, tk.END)
        self.cb_genero.current(0)
        self.cb_status.current(0)
        self.isbn_selecionado = None
        self.caminho_capa_atual = ""
        self.exibir_preview_capa("")
        self.gerar_novo_id_campo()
        self.btn_deletar.configure(state="disabled")
        if self.tabela.selection():
            self.tabela.selection_remove(self.tabela.selection())
        self.lbl_status.config(text="Formulário limpo e novo ID de 10 caracteres gerado.")

    def limpar_busca(self):
        self.txt_busca.delete(0, tk.END)
        self.atualizar_tabela()

    def ao_digitar_busca(self, event=None):
        self.atualizar_tabela()

    def atualizar_tabela(self, dados=None):
        for linha in self.tabela.get_children():
            self.tabela.delete(linha)

        # Sem dados explícitos, respeita o filtro que estiver digitado na busca
        if dados is None:
            dados = self.db.buscar_por_termo(self.txt_busca.get())
        acervo = dados
        disponiveis = 0
        for idx, (isbn, info) in enumerate(acervo.items()):
            if info.get("status") == "Disponível":
                disponiveis += 1
            tag_linha = "par" if idx % 2 == 0 else "impar"
            status_exibicao = self.db.formatar_status_exibicao(info)
            # iid = ISBN: o Tk transforma textos numéricos lidos da tabela em número
            # ("0123456789" viraria 123456789), então a seleção usa o iid, nunca os valores exibidos.
            self.tabela.insert(
                "", tk.END, iid=isbn,
                values=(isbn, info["titulo"], info["autor"], info["ano"], info["genero"], status_exibicao),
                tags=(tag_linha,)
            )

        total = len(acervo)
        self.atualizar_indicador_usuario()
        self.lbl_status.config(text=f"Total de obras exibidas: {total}  |  Disponíveis para empréstimo: {disponiveis}")

    def ao_selecionar_livro(self, event=None):
        selecao = self.tabela.selection()
        if not selecao:
            return

        isbn_str = str(selecao[0])
        dados_livro = self.db.ler_todos().get(isbn_str)
        if not dados_livro:
            return

        self.txt_isbn.delete(0, tk.END)
        self.txt_isbn.insert(0, isbn_str)

        self.txt_titulo.delete(0, tk.END)
        self.txt_titulo.insert(0, dados_livro.get("titulo", ""))

        self.txt_autor.delete(0, tk.END)
        self.txt_autor.insert(0, dados_livro.get("autor", ""))

        self.txt_ano.delete(0, tk.END)
        self.txt_ano.insert(0, dados_livro.get("ano", ""))

        # Mesmo que o valor não esteja na lista atual (livros de versões antigas), ele é exibido
        # como está; antes o combo mantinha o valor do livro anterior e o salvamento o sobrescrevia.
        self.cb_genero.set(dados_livro.get("genero", "Outro"))
        self.cb_status.set(dados_livro.get("status", "Disponível"))

        self.isbn_selecionado = isbn_str
        self.caminho_capa_atual = dados_livro.get("capa", "")
        self.exibir_preview_capa(self.caminho_capa_atual)

        self.btn_deletar.configure(state="normal")
        status_detalhado = self.db.formatar_status_exibicao(dados_livro)
        self.lbl_status.config(text=f"Livro selecionado: {dados_livro.get('titulo', '')} — {status_detalhado}")

    def acao_salvar(self):
        isbn = self.txt_isbn.get().strip()
        if not isbn:
            isbn = self.db.gerar_id_unico()
        titulo = self.txt_titulo.get().strip()
        autor = self.txt_autor.get().strip()
        ano = self.txt_ano.get().strip()
        genero = self.cb_genero.get()
        status = self.cb_status.get()

        if not titulo or not autor or not ano:
            messagebox.showerror("Erro de Preenchimento", "Preencha Título, Autor e Ano.")
            return

        if not self.validar_isbn(isbn):
            messagebox.showerror(
                "ID / ISBN Inválido",
                "O código deve conter 10 caracteres (ou 13 dígitos)."
            )
            return

        if not self.validar_ano(ano):
            messagebox.showerror(
                "Ano Inválido",
                "Informe um ano de publicação válido com 4 dígitos (ex: 2021)."
            )
            return

        if self.isbn_selecionado and self.isbn_selecionado == isbn:
            sucesso, msg = self.db.atualizar(
                self.isbn_selecionado, isbn, titulo, autor, ano, genero, status, self.caminho_capa_atual, self.usuario_logado_id
            )
        else:
            sucesso, msg = self.db.criar(
                isbn, titulo, autor, ano, genero, status, self.caminho_capa_atual, self.usuario_logado_id
            )

        if sucesso:
            messagebox.showinfo("Sucesso", msg)
            self.limpar_campos()
            self.atualizar_tabela()
        else:
            if self.isbn_selecionado and self.isbn_selecionado in self.db.livros:
                status_antigo = self.db.livros[self.isbn_selecionado].get("status", "Disponível")
                self.cb_status.set(status_antigo)
            messagebox.showerror("Operação Bloqueada", msg)

    def acao_deletar(self):
        if not self.isbn_selecionado:
            return

        confirmar = messagebox.askyesno(
            "Confirmar Exclusão de Livro",
            f"Deseja realmente remover do acervo o livro com ISBN:\n{self.isbn_selecionado}?",
        )
        if confirmar:
            sucesso, msg = self.db.deletar(self.isbn_selecionado)
            if sucesso:
                messagebox.showinfo("Removido", msg)
                self.limpar_campos()
                self.atualizar_tabela()
            else:
                messagebox.showerror("Exclusão Bloqueada", msg)

    def acao_gerar_pdf(self):
        acervo = self.db.ler_todos()
        if not acervo:
            messagebox.showwarning("Aviso", "O acervo está vazio. Cadastre obras antes de emitir o relatório.")
            return

        caminho_arquivo = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("Documento PDF", "*.pdf"), ("Todos os arquivos", "*.*")],
            initialfile="catalogo_biblioteca.pdf",
            title="Salvar Catálogo do Acervo"
        )
        if not caminho_arquivo:
            return

        sucesso, msg = self.db.exportar_relatorio_pdf(caminho_arquivo)
        if sucesso:
            messagebox.showinfo("Relatório Concluído", msg)
        else:
            messagebox.showerror("Falha ao Gerar", msg)

    def ordenar_coluna(self, col, reverso):
        linhas = [(self.tabela.set(k, col).lower(), k) for k in self.tabela.get_children("")]
        linhas.sort(reverse=reverso)

        for index, (val, k) in enumerate(linhas):
            self.tabela.move(k, "", index)

        self.tabela.heading(col, command=lambda: self.ordenar_coluna(col, not reverso))


if __name__ == "__main__":
    app = AppBiblioteca()
    app.mainloop()