# 🌹 Very — Buquê de rosas 3D em ASCII

Um buquê de rosas em 3D, animado direto no terminal, feito só com Python e NumPy.

A animação começa com uma única rosa vermelha de caule comprido. Os pontos dela se soltam, giram num redemoinho e se reorganizam até formar um buquê completo: 14 rosas coloridas, folhas, florzinhas brancas e um laço. Enquanto isso, a câmera gira em volta. No fim, sobem coraçõezinhos ao fundo e, se você quiser, aparece uma mensagem sendo digitada.

```
                                ~-;--=+x#
                              o+ii=*ixiaOaOe
                             %Qeoeoeaz+=OO#z
                    -~~ziiQx@@@OzoxQ@#OOeaoox*~~~,-,,
                   *~~*iO%@&&O@%&eeee~ea~eoxox-:,,;,~~z
                  +-+zzaOQxzQ#iz:,:=*+io+eeixi~:-:,:+ioz ♥
                Qz*oax#*@@@#&Qi~~;:,,eQzaez=Qxx;=:i;+iaO
             :xz#Q&@&&eQ&aOQQe++x=*eoOO&O#Oxao*,:%=i-ezo:
            *@@o%#e-#z#e;~eQaax@Q*xoo&%%Oa:-:#z==~O**+;;~+i-:,:~
        :-=xOxe@@OOQ#eaoQaoea#o*-aaOazeooz+=;e*~+;;zx;~,-:xx;:::~
       *~-o+:@Q%+:x-:-zoae,&&&aoooz+oo-~x=+;:,aea*=+++:,:;:==:;::,*
      Qx+i&O#xeO#Q,,,&o=;:;-ixiaxi++-*;;:::,:&z+*;::-~:=~:-;~:z*:+:
      %%#QoO~;eoo:::Qz;,,,;;x*#ooe~,o~:::;;Q&;;=,,;:;~;=*-,;,i;:,;
       O#OaOaOoi:,,,o*,~,-eoiOeaoax,::::+;,ai#z;:~--,+*ae**,,:::~-
         aoo=*     :+aoxoOo&QQzaei+:~:;;~~-;+-i=;**;*+QO;; ♥ ;;
                    oxzz%&QQz~oo;=,,,::;,+;-:;===:a~=~x*=
                     zieaQOoixz::~,,,::+;-,,,-Q~--o;;;-::♥
                      +i*;-::;:::~,,,:::,:;;    ;:-:,
                           : ;:,,::,,;;,;;
                             ~:-::,:-,:,;;
                             ,~,:;-:-:--x:,                     ♥
                        ♥    -;;;-;;::-,~:::
                    ♥       ;;;;;:;;-x;;  :::
                           ♥;   ,,;zoi*;    :            ♥
                               ::::iii,,          ♥
                                 :,~x:,,
                                 :::;~:,,
          ♥                       ,::~:
```

*Um quadro do buquê pronto, sem cores. No terminal, cada caractere tem a cor da pétala, da folha ou do laço.*

## ✨ O que tem dentro

- **Rosas em 3D de verdade**: cada rosa é uma superfície matemática em espiral, com pétalas que abrem para fora, borda ondulada, receptáculo e sépalas.
- **Transformação rosa → buquê**: cada ponto da rosa inicial tem um destino no buquê e voa até ele com uma curva suave, brilhando no meio do caminho.
- **Iluminação**: luz difusa, reflexo, escurecimento por profundidade e um *shadow map* simples, que faz as partes escondidas da luz ficarem na sombra.
- **Z-buffer**: em cada posição da tela aparece só o ponto mais próximo da câmera.
- **Dois modos de desenho**:
  - `letras`: estilo ASCII clássico, em que a densidade do caractere (`.,:;-~=+*ixzoaeOQ#%&@`) mostra a luz;
  - `pixels`: usa o meio-bloco `▀` para desenhar 2 pixels por caractere, com o dobro de resolução vertical e uma imagem mais lisa.
- **Cor real (24 bits)** usando códigos ANSI.
- Ajusta-se sozinho ao tamanho do terminal e roda a cerca de 30 quadros por segundo.

## 📦 Requisitos

- Python 3.8 ou mais novo
- [NumPy](https://numpy.org/)
- Um terminal com suporte a **true color** (cor de 24 bits), como Windows Terminal, o terminal do VS Code, iTerm2, GNOME Terminal ou Konsole

```bash
pip install numpy
```

## ▶️ Como rodar

```bash
git clone https://github.com/LucasNegri7/very.git
cd very
python buque_ascii.py
```

Para sair, aperte **Ctrl+C**.

> 💡 Deixe o terminal em tela cheia e diminua um pouco a fonte: quanto mais colunas e linhas, mais detalhado fica o buquê.

### Exemplos

```bash
# modo pixels (imagem mais lisa)
python buque_ascii.py --modo pixels

# mostra uma mensagem digitada depois que o buque fica pronto
python buque_ascii.py --mensagem "Feliz aniversário! ❤"

# animação mais lenta
python buque_ascii.py --velocidade 0.7

# para sozinho depois de 30 segundos
python buque_ascii.py --duracao 30

# mais pontos (mais detalhe, mas pesa mais no computador)
python buque_ascii.py --modo pixels --qualidade 1.8
```

## ⚙️ Opções

| Opção | Padrão | O que faz |
|---|---|---|
| `--modo {letras,pixels}` | `letras` | `letras` = estilo ASCII; `pixels` = resolução 2x maior com meio-blocos |
| `--mensagem "texto"` | *(nenhuma)* | Frase que aparece sendo digitada embaixo do buquê depois que ele fica pronto |
| `--velocidade N` | `1.0` | Velocidade da animação (`0.7` = mais lento, `1.5` = mais rápido) |
| `--duracao N` | `0` | Segundos até parar (`0` = roda até apertar Ctrl+C) |
| `--qualidade N` | `1` (letras) / `1.35` (pixels) | Multiplica a quantidade de pontos da cena |

## 🧠 Como funciona (resumo)

1. **Montagem da cena**: `montar_buque()` gera uma nuvem de pontos (posição, normal, cor e brilho) para cada parte do buquê: rosas do centro, anel interno, anel externo, folhas, florzinhas e laço. Cada grupo recebe um horário em que começa a se formar.
2. **Rosa inicial**: `montar_inicial()` cria a rosa de caule comprido com exatamente o mesmo número de pontos do buquê. Os pontos são pareados pela altura, então a "massa" de pontos escorre de forma organizada.
3. **Cada quadro** (`Cena.quadro`):
   - interpola cada ponto entre a rosa e o buquê (com *smoothstep* e um giro no meio do voo);
   - gira a câmera e projeta em perspectiva;
   - aplica o z-buffer, a luz e a sombra;
   - converte a luminosidade em caractere (ou pixel) e cor;
   - tapa furinhos e desenha os corações.
4. **Saída**: o quadro é escrito no terminal com códigos ANSI de cor e posicionamento do cursor, sem limpar a tela, para não piscar.

## 📁 Estrutura

```
very/
├── buque_ascii.py   # todo o programa (geometria, animação e desenho no terminal)
└── README.md
```

## 🛠️ Problemas comuns

- **Aparecem códigos estranhos como `[38;2;...m`**: o terminal não suporta cores ANSI. Use o Windows Terminal ou o terminal do VS Code em vez do `cmd.exe` antigo.
- **Cores erradas ou "pulando"**: o terminal não tem true color. Teste outro terminal.
- **Animação travando**: diminua o terminal, use o modo `letras` ou baixe a qualidade (`--qualidade 0.7`).
- **`ModuleNotFoundError: No module named 'numpy'`**: rode `pip install numpy`.

---

Feito com 🌹 e Python por [Lucas Negri](https://github.com/LucasNegri7).
