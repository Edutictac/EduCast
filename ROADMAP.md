# Hoja de ruta del prototipo

## Estado actual

Con GNOME/Wayland se ha probado la proyección a otro equipo por la red local y por Tailscale. El servidor de señalización, la captura y la página receptora son una prueba de concepto con un receptor simultáneo. Falta documentar qué navegadores se probaron y ensayar pantalla y ventana por separado.

## Próxima fase: validar y simplificar

1. Repetir la prueba en Firefox y Chromium del receptor, incluyendo pantalla completa, parada, desconexión y reconexión. Probar pantalla y ventana en el emisor y anotar versiones y resultados. Repetir en una red de centro cuando sea posible.
2. Probar con usuarios la interfaz experimental GTK4 y Libadwaita: inicia y detiene la sesión, permite copiar la dirección local de captura y muestra interfaces, QR y PIN. El navegador y el portal realizan la captura; queda por simplificar su apertura y mejorar la selección de direcciones.
3. Mejorar los mensajes de estado y errores de red, y añadir castellano, valenciano e inglés. Verificar los ajustes de resolución y velocidad y valorar un control de calidad si se puede aplicar de forma fiable.
4. Revisar la seguridad antes de recomendar su uso en redes compartidas: el PIN y la señalización viajan actualmente sin cifrar. La autenticación y el transporte deben protegerse frente a observadores y ataques activos; documentar la solución y sus límites.
5. Validar la proyección desde el paquete DEB alfa en un escritorio Debian y en LliureX. La instalación, el arranque gráfico y la desinstalación se han comprobado en un contenedor Debian 13.

GStreamer y PipeWire nativos se evaluarán solo si la dependencia de un navegador emisor causa problemas reales. No se utilizarán STUN/TURN externos.
