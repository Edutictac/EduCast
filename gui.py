#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Interfaz experimental de EduCast; la captura la realiza el navegador."""
import asyncio
import secrets
import sys
import threading

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk
from aiohttp import web
import qrcode
import server

PORT = 8765


def qr_texture(url):
    qr = qrcode.QRCode(border=4, box_size=1)
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    size = len(matrix)
    pixels = bytes(channel for row in matrix for black in row
                   for channel in ((0, 0, 0, 255) if black else (255, 255, 255, 255)))
    return Gdk.MemoryTexture.new(size, size, Gdk.MemoryFormat.R8G8B8A8, GLib.Bytes.new(pixels), size * 4)


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='EduCast', default_width=560, default_height=680)
        self.loop = None
        self.stop_event = None
        self.running = False
        self.sender_url = ''
        self.urls = []
        self.set_content(self.build_content())
        self.connect('close-request', self.close_window)

    def build_content(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(Adw.HeaderBar())
        scroll = Gtk.ScrolledWindow(vexpand=True)
        root.append(scroll)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=20,
                      margin_bottom=20, margin_start=24, margin_end=24)
        scroll.set_child(box)
        self.status = Gtk.Label(label='Inicia una sesión para compartir la pantalla.', wrap=True, xalign=0)
        box.append(self.status)
        self.start = Gtk.Button(label='Iniciar sesión')
        self.start.add_css_class('suggested-action')
        self.start.connect('clicked', self.start_session)
        box.append(self.start)
        self.panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.panel.set_visible(False)
        box.append(self.panel)
        instructions = Gtk.Label(label='1. Copia la dirección del emisor y pégala en el navegador de este portátil. Pulsa «Compartir pantalla» y selecciona qué mostrar.', wrap=True, xalign=0)
        self.panel.append(instructions)
        copy_sender = Gtk.Button(label='Copiar dirección del emisor')
        copy_sender.connect('clicked', self.copy_sender)
        self.panel.append(copy_sender)
        self.panel.append(Gtk.Label(label='2. En el receptor, abre la dirección de la red que compartís:', wrap=True, xalign=0))
        self.addresses = Gtk.DropDown()
        self.addresses.connect('notify::selected', self.address_selected)
        self.panel.append(self.addresses)
        self.address_label = Gtk.Label(selectable=True, wrap=True, xalign=0)
        self.panel.append(self.address_label)
        self.qr = Gtk.Picture(height_request=200, can_shrink=True)
        if hasattr(Gtk, 'ContentFit'):
            self.qr.set_content_fit(Gtk.ContentFit.CONTAIN)
        else:
            self.qr.set_keep_aspect_ratio(True)
        self.panel.append(self.qr)
        self.pin_label = Gtk.Label(selectable=True, xalign=0)
        self.pin_label.add_css_class('title-2')
        self.panel.append(self.pin_label)
        self.panel.append(Gtk.Label(label='Comparte el PIN solo con quien deba ver la pantalla. Usa esta versión únicamente en una red de confianza.', wrap=True, xalign=0))
        stop = Gtk.Button(label='Detener sesión')
        stop.add_css_class('destructive-action')
        stop.connect('clicked', self.stop_session)
        self.panel.append(stop)
        return root

    def start_session(self, _button):
        self.start.set_sensitive(False)
        self.status.set_text('Iniciando sesión…')
        threading.Thread(target=self.run_server, daemon=True).start()

    def run_server(self):
        asyncio.run(self.serve())

    async def serve(self):
        server.PIN = f'{secrets.randbelow(1000000):06d}'
        server.OWNER = secrets.token_urlsafe(32)
        server.attempts.clear()
        app = web.Application(client_max_size=65536)
        app.router.add_get('/', server.page)
        app.router.add_get('/ws', server.websocket)
        app.router.add_static('/static/', server.ROOT / 'static')
        app.on_shutdown.append(server.cleanup)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        try:
            await web.TCPSite(runner, '0.0.0.0', PORT).start()
        except OSError:
            await runner.cleanup()
            GLib.idle_add(self.failed)
            return
        self.loop = asyncio.get_running_loop()
        self.stop_event = asyncio.Event()
        self.sender_url = f'http://127.0.0.1:{PORT}/#sender={server.OWNER}'
        self.urls = [(name, f'http://{address}:{PORT}/') for name, address in server.addresses()]
        GLib.idle_add(self.started, server.PIN)
        await self.stop_event.wait()
        await runner.cleanup()
        self.loop = None
        self.stop_event = None
        GLib.idle_add(self.stopped)

    def started(self, pin):
        self.running = True
        self.status.set_text('Sesión activa. Sigue los pasos para conectar los equipos.')
        self.start.set_visible(False)
        self.panel.set_visible(True)
        self.pin_label.set_text(f'PIN: {pin}')
        self.addresses.set_model(Gtk.StringList.new([f'{name} — {url}' for name, url in self.urls]))
        if self.urls:
            self.addresses.set_selected(0)
            self.address_selected()
        else:
            self.address_label.set_text('No se ha encontrado ninguna interfaz de red IPv4 activa.')
            self.qr.set_paintable(None)
        return False

    def failed(self):
        self.status.set_text(f'No se puede iniciar: comprueba si el puerto {PORT} ya está ocupado por otra sesión de EduCast.')
        self.start.set_sensitive(True)
        return False

    def address_selected(self, *_args):
        index = self.addresses.get_selected()
        if index < len(self.urls):
            url = self.urls[index][1]
            self.address_label.set_text(url)
            self.qr.set_paintable(qr_texture(url))

    def copy_sender(self, _button):
        self.get_clipboard().set(self.sender_url)
        self.status.set_text('Dirección copiada. Pégala en el navegador de este portátil; no la compartas.')

    def stop_session(self, _button=None):
        if self.loop and self.stop_event:
            self.loop.call_soon_threadsafe(self.stop_event.set)
            self.status.set_text('Deteniendo sesión…')
            self.panel.set_sensitive(False)

    def stopped(self):
        self.running = False
        self.sender_url = ''
        self.pin_label.set_text('')
        self.panel.set_visible(False)
        self.panel.set_sensitive(True)
        self.start.set_visible(True)
        self.start.set_sensitive(True)
        self.status.set_text('Sesión detenida. La captura se detiene al cerrarse la conexión del emisor.')
        return False

    def close_window(self, *_args):
        self.stop_session()
        return False


class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id='es.edutictac.EduCast', flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self):
        window = self.props.active_window or Window(self)
        window.present()


if __name__ == '__main__':
    sys.exit(Application().run(sys.argv))
