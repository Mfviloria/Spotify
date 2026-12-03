
# =====================================================================
# libreria_musica.py  v4  -  Instrumentos animados + muñequito de pie feliz
# Paleta Spotify. Todo SVG + CSS, sin archivos externos.
# =====================================================================
import math

G, G2, BK = "#1ED760", "#1DB954", "#0b0f0c"

ANIM_CSS = """
<style>
*{box-sizing:border-box}
body{margin:0;background:transparent;font-family:'Outfit',system-ui,sans-serif;color:#fff;overflow:hidden}
svg{width:100%;height:100%;display:block;overflow:visible}
.st{fill:none;stroke:#1ED760;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}
.thin{stroke-width:3}
.fl{fill:#1ED760}.fk{fill:#0b0f0c}.ey{fill:#1ED760}
.hd{fill:#0b0f0c;stroke:#1ED760;stroke-width:5}
.bd{fill:#0b0f0c;stroke:#1ED760;stroke-width:4.5;stroke-linejoin:round}
.cuerda{fill:none;stroke:#1ED760;stroke-width:1.4;opacity:.85}
.bob{animation:bob .9s ease-in-out infinite alternate}
@keyframes bob{from{transform:translateY(0)}to{transform:translateY(-4px)}}
.wave{animation:wave .45s ease-in-out infinite alternate;transform-box:view-box;transform-origin:0px 12px}
@keyframes wave{from{transform:rotate(-10deg)}to{transform:rotate(16deg)}}
.hop{animation:hop .6s ease-in-out infinite alternate}
@keyframes hop{from{transform:translateY(0)}to{transform:translateY(-9px)}}
.blink{animation:blink 3.4s infinite;transform-box:fill-box;transform-origin:center}
@keyframes blink{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}
.walk{animation:walk 1.4s linear infinite}
@keyframes walk{from{transform:translateX(-50px)}to{transform:translateX(140px)}}
.meet-a{animation:ma .9s cubic-bezier(.3,.8,.3,1) forwards}
.meet-b{animation:mb .9s cubic-bezier(.3,.8,.3,1) forwards}
@keyframes ma{from{transform:translateX(-46px)}to{transform:translateX(0)}}
@keyframes mb{from{transform:translateX(46px)}to{transform:translateX(0)}}
.ring{fill:none;stroke:#1ED760;stroke-width:4;opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 1s ease-out infinite}
@keyframes ring{0%{opacity:.95;transform:scale(.25)}100%{opacity:0;transform:scale(2.2)}}
.note{fill:#1ED760;font-family:serif;opacity:0;animation:nu 1.2s ease-out infinite}
@keyframes nu{0%{opacity:0;transform:translate(0,0) rotate(0)}20%{opacity:1}100%{opacity:0;transform:translate(24px,-64px) rotate(22deg)}}
.pop{animation:pop .5s cubic-bezier(.2,1.8,.4,1) both;transform-box:fill-box;transform-origin:center}
@keyframes pop{from{transform:scale(.2);opacity:0}to{transform:scale(1);opacity:1}}
.twinkle{animation:tw .5s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}
@keyframes tw{from{opacity:.3;transform:scale(.7)}to{opacity:1;transform:scale(1.15)}}
.beat{animation:bt .45s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes bt{0%,100%{transform:scale(1)}50%{transform:scale(1.25)}}
.spin{animation:sp 1.1s linear infinite;transform-box:fill-box;transform-origin:center}
@keyframes sp{to{transform:rotate(360deg)}}
.eqb{transform-box:fill-box;transform-origin:50% 100%;animation:eq .38s ease-in-out infinite alternate}
@keyframes eq{from{transform:scaleY(.25)}to{transform:scaleY(1)}}
.win{animation:wn .55s ease-in-out infinite alternate}
@keyframes wn{from{opacity:.2}to{opacity:1}}
.dash{stroke-dasharray:10 9;animation:ds .45s linear infinite}
@keyframes ds{to{stroke-dashoffset:-38}}
.draw{stroke-dasharray:400;stroke-dashoffset:400;animation:dr .8s ease forwards}
@keyframes dr{to{stroke-dashoffset:0}}
.bow{animation:bow .5s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:50% 50%}
@keyframes bow{from{transform:translate(-6px,4px) rotate(-6deg)}to{transform:translate(8px,-4px) rotate(6deg)}}
.key{transform-box:fill-box;transform-origin:50% 0%;animation:key .5s ease-in-out infinite alternate}
@keyframes key{from{transform:scaleY(1)}to{transform:scaleY(.82)}}
.stick{transform-box:fill-box;transform-origin:100% 100%;animation:stk .32s ease-in infinite alternate}
@keyframes stk{from{transform:rotate(-26deg)}to{transform:rotate(10deg)}}
.stick2{transform-box:fill-box;transform-origin:0% 100%;animation:stk2 .32s ease-in infinite alternate-reverse}
@keyframes stk2{from{transform:rotate(26deg)}to{transform:rotate(-10deg)}}
.drum{transform-box:fill-box;transform-origin:center;animation:dm .32s ease-in-out infinite alternate}
@keyframes dm{from{transform:scale(1)}to{transform:scale(1.07)}}
.vib{animation:vib .09s linear infinite alternate}
@keyframes vib{from{transform:translateY(-1.2px)}to{transform:translateY(1.2px)}}
.pulse{animation:pls .5s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}
@keyframes pls{from{transform:scale(.9)}to{transform:scale(1.12)}}
.pistn{animation:pst .28s ease-in-out infinite alternate}
@keyframes pst{from{transform:translateY(0)}to{transform:translateY(6px)}}
.mart{transform-box:fill-box;transform-origin:0% 100%;animation:ham .3s ease-in infinite alternate}
@keyframes ham{from{transform:rotate(-28deg)}to{transform:rotate(14deg)}}
</style>
"""


def muñeco(x=0, y=0, s=1.0, flip=False, saluda=False, salta=False, delay=0.0):
    """Muñequito de pie con carita feliz; brazos relajados, opcional saludo o saltito."""
    fx = -1 if flip else 1
    if saluda:
        bder = ('<g class="wave"><polyline class="st" points="0,12 30,0 46,-22"/>'
                '<circle class="fl" cx="46" cy="-22" r="5"/></g>')
    else:
        bder = '<polyline class="st" points="0,12 22,40 28,62"/><circle class="fl" cx="28" cy="62" r="5"/>'
    bizq = '<polyline class="st" points="0,12 -22,40 -28,62"/><circle class="fl" cx="-28" cy="62" r="5"/>'
    cabeza = ('<circle class="hd" cx="0" cy="-26" r="22"/>'
              '<circle class="ey blink" cx="-7.5" cy="-31" r="2.8"/><circle class="ey blink" cx="7.5" cy="-31" r="2.8"/>'
              '<path class="st thin" d="M-9 -20 Q0 -9 9 -20"/>'
              '<ellipse class="fl" cx="-14" cy="-20" rx="3.4" ry="2" opacity=".35"/>'
              '<ellipse class="fl" cx="14" cy="-20" rx="3.4" ry="2" opacity=".35"/>')
    cuerpo = ('<polyline class="st" points="0,0 0,76"/>'
              '<polyline class="st" points="0,76 -18,116"/><polyline class="st" points="0,76 18,116"/>'
              '<polyline class="st" points="-18,116 -30,116"/><polyline class="st" points="18,116 30,116"/>')
    mov = "hop" if salta else "bob"
    return (f'<g transform="translate({x},{y}) scale({s * fx},{s})">'
            f'<g class="{mov}" style="animation-delay:{delay}s">{cabeza}{cuerpo}{bizq}{bder}</g></g>')


def guitarra_electrica(x=0, y=0, s=1.0, rot=-18):
    cuerpo = ('<path class="bd" d="M0 20 C-26 14 -44 34 -34 58 C-48 70 -40 100 -14 104 C10 110 34 98 34 74 '
              'C48 60 40 30 14 24 Z"/>')
    past = ('<rect class="fl" x="-14" y="48" width="28" height="7" rx="3"/>'
            '<rect class="fl" x="-14" y="66" width="28" height="7" rx="3"/>'
            '<circle class="st thin" cx="20" cy="88" r="3.5"/><circle class="st thin" cx="8" cy="92" r="3.5"/>')
    puente = '<path class="st thin" d="M-14 84 L14 84"/>'
    mastil = '<rect class="bd" x="-7" y="-92" width="14" height="116" rx="3"/>'
    trastes = "".join(f'<path class="st thin" d="M-7 {-84 + i * 16} L7 {-84 + i * 16}"/>' for i in range(7))
    clav = ('<path class="bd" d="M-10 -92 L10 -92 L12 -118 L-12 -118 Z"/>'
            '<circle class="fl" cx="-6" cy="-100" r="2.4"/><circle class="fl" cx="6" cy="-100" r="2.4"/>'
            '<circle class="fl" cx="-6" cy="-110" r="2.4"/><circle class="fl" cx="6" cy="-110" r="2.4"/>')
    cuerdas = "".join(f'<path class="cuerda" d="M{k} -92 L{k} 84"/>' for k in (-3.5, 0, 3.5))
    return (f'<g transform="translate({x},{y}) rotate({rot}) scale({s})"><g class="vib">'
            f'{mastil}{trastes}{clav}{cuerpo}{past}{puente}{cuerdas}</g></g>')


def violin(x=0, y=0, s=1.0):
    cuerpo = ('<path class="bd" d="M0 -30 C-22 -34 -30 -10 -18 4 C-30 16 -30 44 0 46 C30 44 30 16 18 4 '
              'C30 -10 22 -34 0 -30Z"/>')
    efes = '<path class="st thin" d="M-9 -4 Q-12 8 -8 20 M9 -4 Q12 8 8 20"/>'
    mastil = '<rect class="bd" x="-4" y="-78" width="8" height="52" rx="2"/><circle class="fl" cx="0" cy="-84" r="6"/>'
    cuerda = '<path class="cuerda" d="M-1.5 -78 L-1.5 40 M1.5 -78 L1.5 40"/>'
    arco = ('<g class="bow"><path class="st" d="M-52 22 L52 -2"/>'
            '<path class="st thin" d="M-50 26 L50 2" opacity=".6"/></g>')
    return f'<g transform="translate({x},{y}) rotate(-24) scale({s})">{mastil}{cuerpo}{efes}{cuerda}{arco}</g>'


def teclado(x=0, y=0, s=1.0):
    blancas = "".join(f'<rect class="fl key" x="{i * 18}" y="0" width="16" height="60" rx="3" '
                      f'style="animation-delay:{(i % 4) * .12}s;animation-duration:{.4 + (i % 3) * .1}s"/>'
                      for i in range(9))
    negras = "".join(f'<rect class="fk" x="{i * 18 + 12}" y="0" width="11" height="36" rx="2"/>'
                     for i in (0, 1, 3, 4, 5, 7))
    return (f'<g transform="translate({x},{y}) scale({s})"><rect class="bd" x="-8" y="-14" width="178" height="82" rx="8"/>'
            f'{blancas}{negras}</g>')


def bateria(x=0, y=0, s=1.0):
    bombo = ('<g class="drum"><ellipse class="bd" cx="0" cy="60" rx="46" ry="46"/>'
             '<circle class="st thin" cx="0" cy="60" r="30"/><circle class="fl pulse" cx="0" cy="60" r="8"/></g>')
    tom1 = '<g class="drum"><ellipse class="bd" cx="-52" cy="10" rx="26" ry="9"/><path class="st thin" d="M-78 10 L-78 32 M-26 10 L-26 32"/></g>'
    tom2 = '<g class="drum" style="animation-delay:.1s"><ellipse class="bd" cx="52" cy="10" rx="26" ry="9"/><path class="st thin" d="M26 10 L26 32 M78 10 L78 32"/></g>'
    plato = '<g class="drum" style="animation-delay:.05s"><path class="st thin" d="M-110 -18 L-70 -26"/><path class="st thin" d="M-90 -22 L-90 40"/></g>'
    pal1 = '<g class="stick"><path class="st" d="M-34 -30 L-52 -2"/></g>'
    pal2 = '<g class="stick2"><path class="st" d="M34 -30 L52 -2"/></g>'
    return f'<g transform="translate({x},{y}) scale({s})">{plato}{tom1}{tom2}{bombo}{pal1}{pal2}</g>'


def microfono(x=0, y=0, s=1.0):
    return (f'<g transform="translate({x},{y}) scale({s})"><g class="pulse">'
            '<circle class="bd" cx="0" cy="0" r="22"/><path class="st thin" d="M-22 -4 L22 -4 M-22 6 L22 6 M-14 -16 L-14 16 M0 -22 L0 22 M14 -16 L14 16"/></g>'
            '<path class="bd" d="M-12 18 L12 18 L8 70 L-8 70 Z"/>'
            '<path class="st" d="M-26 -12 C-34 -26 -34 -40 -26 -52" opacity=".7"/>'
            '<path class="st" d="M26 -12 C34 -26 34 -40 26 -52" opacity=".7"/></g>')


def tornamesa(x=0, y=0, s=1.0):
    return (f'<g transform="translate({x},{y}) scale({s})"><rect class="bd" x="-70" y="0" width="140" height="22" rx="6"/>'
            '<g class="spin"><circle class="hd" cx="-36" cy="-6" r="32"/><circle class="st thin" cx="-36" cy="-6" r="22"/>'
            '<circle class="st thin" cx="-36" cy="-6" r="13"/><circle class="fl" cx="-36" cy="-6" r="5"/></g>'
            '<g class="spin" style="animation-direction:reverse"><circle class="hd" cx="36" cy="-6" r="32"/><circle class="st thin" cx="36" cy="-6" r="22"/>'
            '<circle class="st thin" cx="36" cy="-6" r="13"/><circle class="fl" cx="36" cy="-6" r="5"/></g></g>')


def trompeta(x=0, y=0, s=1.0):
    pist = "".join(f'<g class="pistn" style="animation-delay:{i * .09}s"><rect class="fl" x="{-6 + i * 20}" y="-18" width="8" height="18" rx="2"/>'
                   f'<circle class="fl" cx="{-2 + i * 20}" cy="-22" r="5"/></g>' for i in range(3))
    return (f'<g transform="translate({x},{y}) rotate(-8) scale({s})">'
            '<path class="st" d="M-70 0 L40 0 C74 -2 74 34 40 32 L-48 32 C-70 34 -70 8 -50 8"/>'
            '<path class="bd" d="M40 -18 L92 -42 L92 54 L40 40 Z"/>'
            f'{pist}</g>')


def notas(puntos=((150, 70), (200, 60), (250, 75)), size=28):
    s = ""
    for i, (x, y) in enumerate(puntos):
        sym = ["&#9835;", "&#9834;", "&#9836;"][i % 3]
        s += f'<text class="note" x="{x}" y="{y}" font-size="{size}" style="animation-delay:{i * .35}s">{sym}</text>'
    return s


def edificio(x=0, y=0, s=1.0):
    v = ""
    for r in range(4):
        for c in range(3):
            v += (f'<rect class="fk win" x="{14 + c * 24}" y="{14 + r * 26}" width="14" height="16" rx="2" '
                  f'style="animation-delay:{(r * 3 + c) * .1}s"/>')
    return (f'<g transform="translate({x},{y}) scale({s})"><rect class="fl" x="0" y="0" width="92" height="124" rx="6"/>'
            f'{v}<rect class="fk" x="34" y="94" width="24" height="30"/></g>')


def ecualizador(x=0, y=0, n=7, w=14, h=70):
    return "".join(f'<rect class="fl eqb" x="{x + i * (w + 6)}" y="{y - h}" width="{w}" height="{h}" rx="4" '
                   f'style="animation-delay:{i * .09}s;animation-duration:{.32 + (i % 3) * .12}s"/>' for i in range(n))


def vinilo(x=0, y=0, r=44):
    return (f'<g transform="translate({x},{y})"><g class="spin"><circle class="hd" r="{r}"/>'
            f'<circle class="st thin" r="{r * .7}"/><circle class="st thin" r="{r * .45}"/><circle class="fl" r="{r * .2}"/></g></g>')


def partitura(x=0, y=0):
    l = "".join(f'<path class="st thin" d="M0 {i * 12} L150 {i * 12}"/>' for i in range(5))
    return (f'<g transform="translate({x},{y})">{l}'
            '<ellipse class="fl beat" cx="30" cy="40" rx="9" ry="7"/><path class="st thin" d="M38 40 L38 4"/>'
            '<ellipse class="fl beat" cx="76" cy="28" rx="9" ry="7" style="animation-delay:.15s"/><path class="st thin" d="M84 28 L84 -8"/>'
            '<ellipse class="fl beat" cx="122" cy="16" rx="9" ry="7" style="animation-delay:.3s"/><path class="st thin" d="M130 16 L130 -20"/></g>')


def contrato(x=0, y=0):
    return (f'<g transform="translate({x},{y})"><rect class="hd" width="84" height="108" rx="8"/>'
            '<path class="st thin" d="M14 22 L70 22 M14 40 L58 40 M14 58 L64 58"/>'
            '<path class="st thin draw" d="M14 88 C26 70 34 100 46 82 S62 90 70 80" style="animation-delay:.3s"/></g>')


def estrella(x, y, r=14, d=0.0):
    pts = " ".join(f"{x + r * (1 if i % 2 == 0 else .45) * math.cos(math.pi * i / 5 - 1.5708):.1f},"
                   f"{y + r * (1 if i % 2 == 0 else .45) * math.sin(math.pi * i / 5 - 1.5708):.1f}" for i in range(10))
    return f'<polygon class="fl twinkle" points="{pts}" style="animation-delay:{d}s"/>'


def tarima(x=0, y=0):
    return (f'<g transform="translate({x},{y})"><path class="st" d="M0 120 L220 120"/>'
            '<path class="st" d="M12 120 L12 150 M208 120 L208 150"/>'
            '<path class="st thin" d="M30 120 L30 20 M190 120 L190 20 M30 20 L190 20"/>'
            '<path class="st thin dash" d="M30 20 L110 -6 L190 20"/></g>')


def martillo(x, y):
    return (f'<g transform="translate({x},{y})"><g class="mart">'
            '<path class="st" d="M0 0 L40 -44"/><rect class="fl" x="28" y="-62" width="34" height="18" rx="3" transform="rotate(-48 45 -53)"/></g></g>')


def _svg(c):
    return f'<svg viewBox="0 0 400 220">{c}</svg>'


def escena_conexion():
    r = "".join(f'<circle class="ring" cx="200" cy="104" r="34" style="animation-delay:{i * .33}s"/>' for i in range(3))
    return _svg(muñeco(70, 56, .85, saluda=True) + muñeco(330, 56, .85, flip=True, saluda=True) + r +
                '<path class="st thin dash" d="M118 100 Q200 30 282 100"/>' +
                violin(200, 118, .5) + notas([(160, 76), (200, 50), (236, 76)]))


def escena_trabajo():
    return _svg('<g class="walk">' + muñeco(90, 56, .82, saluda=True) + '</g>' + edificio(292, 50, .95) +
                '<path class="st thin dash" d="M20 206 L380 206"/>' + notas([(226, 60), (262, 42)], 24))


def escena_habilidad():
    return _svg(ecualizador(54, 190, 7, 14, 110) + estrella(300, 46, 20) + estrella(346, 90, 13, .2) +
                estrella(276, 112, 10, .4) + muñeco(330, 60, .6, saluda=True, salta=True) +
                notas([(122, 54), (180, 38)], 26))


def escena_vinculo():
    return _svg('<g class="meet-a">' + muñeco(138, 56, .85, saluda=True) + '</g>' +
                '<g class="meet-b">' + muñeco(262, 56, .85, flip=True, saluda=True) + '</g>' +
                '<path class="fl beat" d="M200 70 C188 48 160 60 200 94 C240 60 212 48 200 70Z"/>' +
                notas([(184, 44), (222, 40)], 24))


def escena_proyecto():
    return _svg(tarima(90, 50) + muñeco(200, 70, .55, saluda=True) + martillo(246, 150) +
                '<g class="twinkle"><path class="st thin" d="M310 62 L328 54 M314 78 L336 78 M310 94 L328 102"/></g>' +
                ecualizador(122, 176, 4, 10, 30) + notas([(118, 44)], 24))


def escena_empresa():
    return _svg(edificio(150, 80, 1.0) + guitarra_electrica(196, 56, .30, -18) + estrella(90, 60, 14) +
                estrella(310, 80, 11, .3) + notas([(112, 110), (290, 120), (250, 58)], 26))


def escena_oferta():
    return _svg(partitura(110, 100) + estrella(320, 58, 17) + estrella(70, 50, 12, .3) +
                microfono(330, 100, .8) + notas([(130, 70), (190, 54), (240, 70)], 28))


def escena_requisito():
    return _svg('<g class="pop"><circle class="hd" cx="150" cy="108" r="56"/>'
                '<path class="st draw" d="M122 110 L144 134 L184 84"/></g>' +
                ecualizador(250, 160, 5, 12, 60) + notas([(220, 60), (270, 44)], 26) + estrella(330, 60, 14))


def escena_postula():
    return _svg('<g class="walk">' + muñeco(84, 56, .8, saluda=True) + '</g>' + contrato(290, 58) +
                notas([(230, 60), (262, 40)], 24) + estrella(352, 52, 12, .2))


def escena_usuario():
    return _svg(muñeco(150, 56, .9, saluda=True, salta=True) + vinilo(292, 108, 46) +
                notas([(222, 58), (252, 40), (192, 40)], 28))


def escena_actualiza():
    return _svg(tornamesa(200, 120, 1.3) + notas([(150, 70), (200, 50), (250, 70)], 28))


def escena_borrar():
    return _svg(muñeco(150, 56, .9, saluda=True) + notas([(240, 100), (270, 80), (300, 60)], 34) +
                '<path class="st thin dash" d="M236 150 L352 150"/>')


ESCENAS = {
    "conexion": escena_conexion, "trabajo": escena_trabajo, "habilidad": escena_habilidad,
    "vinculo": escena_vinculo, "proyecto": escena_proyecto, "empresa": escena_empresa,
    "oferta": escena_oferta, "requisito": escena_requisito, "postula": escena_postula,
    "usuario": escena_usuario, "actualiza": escena_actualiza, "borrar": escena_borrar,
}


def escena_html(nombre, alto=200):
    return (ANIM_CSS + f'<div style="background:radial-gradient(circle at 50% 30%,#10241a,#0b0f0c);'
            f'border-radius:18px;height:{alto}px;border:1px solid #1f2a23">{ESCENAS[nombre]()}</div>')


def escena_vinculo_html():
    return ANIM_CSS + f'<div style="background:#0e0e0e;border-radius:16px;height:150px">{escena_vinculo()}</div>'
