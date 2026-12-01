# EduCast

Prototipo libre de proyección de pantalla desde Linux a un navegador. El README y el registro de cambios se mantienen en valenciano; sigue las convenciones del código existente.

- `gui.py`: interfaz GTK4; `server.py`: señalización aiohttp; `static/`: emisor y receptor web; `tests/`: pruebas; `debian/`: paquete DEB.
- Prueba la señalización con `/usr/bin/python3 tests/test_signalling.py` y construye el paquete con `dpkg-buildpackage -us -uc -b`.
- No incluyas datos internos ni secretos en el repositorio. La señalización actual no está cifrada; no presentes esta versión como segura para redes no confiables.
- Documenta los cambios en `CHANGELOG.md`, respeta AGPL-3.0-or-later y mantén la URL pública del código accesible desde el receptor.
