# EduCast — projecció de pantalla per a Linux

EduCast permet projectar la pantalla o una finestra d'un equip Linux en el navegador d'un altre dispositiu. La versió **0.1.0 alfa** és experimental: s'ha provat amb GNOME/Wayland en una xarxa local i mitjançant Tailscale; encara falten proves sistemàtiques amb Firefox i Chromium i en xarxes de centres. No cal instal·lar res en el receptor. No transmet àudio.

**Seguretat:** usa esta versió només en xarxes de confiança. El PIN i la senyalització viatgen sense xifrar; no exposes el port a Internet. Consulta [Xarxa i seguretat](#xarxa-i-seguretat).

## Arquitectura i decisions

En l'emissor, Chromium o Firefox obert en `127.0.0.1` sol·licita la pantalla o una finestra mitjançant `getDisplayMedia`. En GNOME Wayland, el navegador utilitza XDG Desktop Portal i PipeWire i mostra el selector i l'autorització del sistema. El navegador codifica i envia vídeo amb WebRTC; el receptor el reproduïx en el seu navegador. Python i aiohttp servixen la pàgina i transmeten la senyalització per WebSocket. La connexió WebRTC utilitza únicament candidats locals, sense STUN ni TURN. L'adreça de l'emissor usa localhost perquè la captura web requerix un context segur; la del receptor pot usar HTTP en la xarxa local perquè només reproduïx vídeo.

GStreamer, `pipewiresrc` i `webrtcbin` són una alternativa per a un futur emissor GTK4/Libadwaita sense navegador, però requerixen gestionar la sessió del portal, el descriptor PipeWire, SDP i els candidats ICE. Abans d'assumir eixa complexitat cal confirmar la captura i la interoperabilitat d'esta prova. La resolució i els fotogrames són preferències que el navegador i la font poden ajustar. La qualitat depén del control de congestió de WebRTC.

## Instal·lació del paquet DEB

Configura el repositori seguint la [guia APT d'EduTicTac](https://edutictac.es/repositoris.html). Després instal·la la versió alfa amb:

```sh
sudo apt update
sudo apt install educast
```

També pots descarregar el DEB des de les [versions publicades](https://github.com/Edutictac/EduCast/releases) i instal·lar el fitxer descarregat amb `sudo apt install ./NOMBRE_DEL_ARCHIVO.deb`, substituint el marcador pel nom del fitxer.

Obri **EduCast** des del menú d'aplicacions o executa `educast`. Necessites un navegador compatible i una sessió gràfica GNOME/Wayland amb el portal i PipeWire actius. El paquet recomana Firefox ESR i el portal de GNOME; també es pot utilitzar Chromium. La projecció des del paquet i el funcionament en LliureX encara no s'han validat.

GitHub canvia `~` per `.` en el nom del fitxer descarregat. Per a desinstal·lar-lo: `sudo apt remove educast`.

## Execució des del codi font en Debian

```sh
sudo apt install python3-aiohttp python3-gi python3-qrcode gir1.2-gtk-4.0 gir1.2-adw-1 firefox-esr xdg-desktop-portal xdg-desktop-portal-gnome pipewire
/usr/bin/python3 gui.py
```

També es pot usar Chromium, amb el suport de captura Wayland/portal habilitat segons la seua versió. Executa el servidor **des d'una sessió gràfica de l'usuari**, sense sudo. La selecció de la pantalla té lloc en el navegador; si no apareix el selector, comprova que el portal GNOME i PipeWire estiguen actius. No cal connexió a Internet.

La interfície actual està en castellà:

1. Prem **Iniciar sesión**. Si el port 8765 ja està ocupat, detín l'altra sessió abans de tornar-ho a intentar.
2. Prem **Copiar dirección del emisor** i apega-la en el navegador del portàtil. Esta adreça conté una clau privada: no la compartisques. Prem «Compartir pantalla» i selecciona una pantalla o finestra en el diàleg del sistema.
3. En el receptor, obri l'adreça de la xarxa compartida que mostra la finestra o escaneja el seu QR; introduïx el PIN. Tria la interfície correcta: les interfícies virtuals o VPN poden no ser accessibles. El receptor pot activar la pantalla completa.
4. Prem **Detener sesión** per a tancar les connexions i detindre la captura. El PIN canvia en iniciar una altra sessió. També pots detindre només la captura des del navegador.

L'aplicació ha de romandre oberta mentre es compartix la pantalla. Admet un receptor simultani. Pots recarregar la pestanya de l'emissor durant la mateixa sessió: conserva l'accés mentre la sessió estiga oberta. Si es reinicia la sessió, copia la nova adreça de l'emissor.

## Construcció del paquet

En Debian, instal·la `debhelper`, `dh-python` i `dpkg-dev`, i executa `dpkg-buildpackage -us -uc -b`. El paquet es crea en el directori pare. Les proves de senyalització s'executen amb `/usr/bin/python3 tests/test_signalling.py` i requerixen `python3-aiohttp`.

Com a alternativa per a depuració, `/usr/bin/python3 server.py` inicia únicament el servidor en la terminal i accepta `--port`. La interfície gràfica encara usa el port 8765 i està només en castellà.

## Xarxa i seguretat

Els dos equips han de poder comunicar-se directament en la xarxa local; algunes xarxes escolars aïllen els clients Wi-Fi o bloquegen UDP. Permet el port TCP indicat (8765 per defecte; `--port` permet canviar-lo) i el trànsit UDP entre els dos equips. Prova una altra xarxa si la pàgina carrega però el vídeo no arriba. El servidor escolta en totes les interfícies IPv4; comprova quines són apropiades abans d'usar-lo.

El PIN de sis xifres es genera amb un generador segur per sessió i limita a 20 els intents fallits globals. No obstant això, la pàgina i la senyalització usen HTTP/WS sense xifrar: **el PIN i la senyalització són visibles per a qui puga observar el trànsit de la xarxa**. WebRTC xifra el vídeo, però sense autenticació de la senyalització davant d'un atacant actiu no es garantix la identitat de l'altre extrem. Esta prova només s'ha d'usar en una xarxa local de confiança. No exposes el port a Internet. Un límit global també permet que una tercera persona bloquege els accessos fins a reiniciar. No és una solució de seguretat per a xarxes hostils.

## Comprovacions pendents

- En Debian 13 amb GNOME/Wayland, comprovar per separat pantalla i finestra i que, en detindre la sessió, es revoca la captura.
- Des d'un altre equip, provar la recepció amb Firefox i Chromium, la pantalla completa, la reconnexió i el bloqueig entre clients de la xarxa.
- Mesurar la latència i l'ús de CPU amb diferents resolucions, velocitats i xarxes reals.
- Provar la interfície GTK4/Libadwaita i el QR amb un receptor real. Afegir traduccions al valencià i a l'anglés i controls de qualitat. El prototip actual està en castellà.

## Llicència i codi font

EduCast és programari lliure sota la [GNU AGPL versió 3 o posterior](LICENSE), sense garantia. El codi font està disponible en [github.com/Edutictac/EduCast](https://github.com/Edutictac/EduCast).
