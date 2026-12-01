# EduCast — proyección de pantalla para Linux

EduCast permite proyectar la pantalla o una ventana de un equipo Linux en el navegador de otro dispositivo. La versión **0.1.0 alfa** es experimental: se ha probado con GNOME/Wayland en una red local y mediante Tailscale; aún faltan pruebas sistemáticas con Firefox y Chromium y en redes de centros. No requiere instalar nada en el receptor. No transmite audio.

**Seguridad:** usa esta versión solo en redes de confianza. El PIN y la señalización viajan sin cifrar; no expongas el puerto a Internet. Consulta [Red y seguridad](#red-y-seguridad).

## Arquitectura y decisiones

En el emisor, Chromium o Firefox abierto en `127.0.0.1` solicita pantalla o ventana mediante `getDisplayMedia`. En GNOME Wayland, el navegador emplea XDG Desktop Portal y PipeWire y presenta el selector y la autorización del sistema. El navegador codifica y envía vídeo con WebRTC; el receptor lo reproduce en su navegador. Python y aiohttp sirven la página y transmiten la señalización por WebSocket. La conexión WebRTC utiliza únicamente candidatos locales, sin STUN ni TURN. La dirección del emisor usa localhost porque la captura web requiere un contexto seguro; la del receptor puede usar HTTP en la LAN porque solo reproduce vídeo.

GStreamer, `pipewiresrc` y `webrtcbin` son una alternativa para un futuro emisor GTK4/Libadwaita sin navegador, pero requieren gestionar la sesión del portal, el descriptor PipeWire, SDP y los candidatos ICE. Antes de asumir esa complejidad hay que confirmar la captura y la interoperabilidad de esta prueba. La resolución y los fotogramas son preferencias que el navegador y la fuente pueden ajustar. La calidad depende del control de congestión de WebRTC.

## Instalación del paquete DEB

Configura el repositorio siguiendo la [guía APT de EduTicTac](https://edutictac.es/repositoris.html). Después instala la versión alfa con:

```sh
sudo apt update
sudo apt install educast
```

También puedes descargar el DEB desde las [versiones publicadas](https://github.com/Edutictac/EduCast/releases) e instalarlo con `sudo apt install ./educast_0.1.0.alpha3_all.deb`.

Abre **EduCast** desde el menú de aplicaciones o ejecuta `educast`. Necesitas un navegador compatible y una sesión gráfica GNOME/Wayland con el portal y PipeWire activos. El paquete recomienda Firefox ESR y el portal de GNOME; Chromium también puede utilizarse. La proyección desde el paquete y el funcionamiento en LliureX todavía no se han validado.

GitHub cambia `~` por `.` en el nombre del archivo descargado; la versión interna del paquete es `0.1.0~alpha3`. Para desinstalarlo: `sudo apt remove educast`.

## Ejecución desde el código fuente en Debian

```sh
sudo apt install python3-aiohttp python3-gi python3-qrcode gir1.2-gtk-4.0 gir1.2-adw-1 firefox-esr xdg-desktop-portal xdg-desktop-portal-gnome pipewire
/usr/bin/python3 gui.py
```

También puede usarse Chromium, con soporte de captura Wayland/portal habilitado según su versión. Ejecuta el servidor **desde una sesión gráfica del usuario**, sin sudo. La selección de la pantalla sucede en el navegador; si no aparece el selector, revisa que el portal GNOME y PipeWire estén activos. No se necesita conexión a Internet.

1. Pulsa **Iniciar sesión**. Si el puerto 8765 ya está ocupado, detén la otra sesión antes de volver a intentarlo.
2. Pulsa **Copiar dirección del emisor** y pégala en el navegador del portátil. Esta dirección contiene una clave privada: no la compartas. Pulsa «Compartir pantalla» y selecciona una pantalla o ventana en el diálogo del sistema.
3. En el receptor, abre la dirección de la red compartida que muestra la ventana o escanea su QR; introduce el PIN. Elige la interfaz correcta: las interfaces virtuales o VPN pueden no ser accesibles. El receptor puede activar pantalla completa.
4. Pulsa **Detener sesión** para cerrar las conexiones y detener la captura. El PIN cambia al iniciar otra sesión. También puedes detener solo la captura desde el navegador.

La aplicación debe permanecer abierta mientras se comparte la pantalla. Admite un receptor simultáneo. Puedes recargar la pestaña del emisor durante la misma sesión: conserva su acceso mientras permanezca abierta. Si se reinicia la sesión, copia la nueva dirección de emisor.

## Construir el paquete

En Debian, instala `debhelper`, `dh-python` y `dpkg-dev`, y ejecuta `dpkg-buildpackage -us -uc -b`. El paquete se crea en el directorio padre. Las pruebas de señalización se ejecutan con `/usr/bin/python3 tests/test_signalling.py` y requieren `python3-aiohttp`.

Como alternativa para depuración, `/usr/bin/python3 server.py` inicia únicamente el servidor en la terminal y acepta `--port`. La interfaz gráfica todavía usa el puerto 8765 y está solo en castellano.

## Red y seguridad

Ambos equipos deben poder comunicarse directamente en la red local; algunas redes escolares aíslan clientes Wi-Fi o bloquean UDP. Permite el puerto TCP mostrado (8765 por defecto; `--port` permite cambiarlo) y tráfico UDP entre ambos equipos. Prueba otra red si la página carga pero el vídeo no llega. El servidor escucha en todas las interfaces IPv4; verifica cuáles son apropiadas antes de usarlo.

El PIN de seis cifras se genera con un generador seguro por sesión y limita a 20 los intentos fallidos globales. No obstante, la página y la señalización usan HTTP/WS sin cifrar: **el PIN y la señalización son visibles para quien pueda observar el tráfico de la red**. WebRTC cifra el vídeo, pero sin autenticación de la señalización frente a un atacante activo no se garantiza la identidad del extremo. Esta prueba solo debe usarse en una red local de confianza. No expongas el puerto a Internet. Un límite global también permite que un tercero bloquee los accesos hasta reiniciar. No es una solución de seguridad para redes hostiles.

## Comprobaciones pendientes

- En Debian 13 con GNOME/Wayland, comprobar por separado pantalla y ventana y que al detener se revoca la captura.
- Desde otro equipo LliureX, probar recepción con Firefox y Chromium, pantalla completa, reconexión y bloqueo entre clientes de la red.
- Medir latencia y CPU en distintas resoluciones, velocidades y redes reales.
- Probar la interfaz GTK4/Libadwaita y el QR con el receptor real. Añadir traducciones castellano/valenciano/inglés, controles de calidad y paquete DEB. El prototipo actual está en castellano.

## Licencia y código fuente

EduCast es software libre bajo la [GNU AGPL versión 3 o posterior](LICENSE), sin garantía. El código fuente está disponible en [github.com/Edutictac/EduCast](https://github.com/Edutictac/EduCast).
