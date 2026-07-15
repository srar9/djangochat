# Chat App · Django

Aplicación de chat en tiempo real con diseño minimalista estilo Apple. Soporta chats privados 1-a-1, grupos, mensajes instantáneos por WebSocket, indicador de "escribiendo...", estados en línea y búsqueda de usuarios.

## Stack

- **Django 6.0** + **Django Channels 4.x** (WebSockets asíncronos)
- **Daphne** como servidor ASGI
- **Whitenoise** para servir static files
- **SQLite** como base de datos (configurable a PostgreSQL/MySQL)
- CSS vanilla (sin frameworks) inspirado en iOS / macOS

## Cómo arrancar el servidor

```bash
cd /home/z/my-project/chatapp

# 1) Migraciones (solo la primera vez)
python3 manage.py migrate

# 2) Datos demo (solo la primera vez)
python3 seed_data.py

# 3) Recolectar static files (después de cambios en CSS/JS)
python3 manage.py collectstatic --noinput

# 4) Arrancar servidor (ASGI para WebSocket)
daphne -b 0.0.0.0 -p 8000 chatapp.asgi:application
```

Abrir: http://localhost:8000

## Cuentas de demo

| Usuario | Contraseña |
|---------|------------|
| admin   | admin1234  |
| ana     | demo1234   |
| bruno   | demo1234   |
| carla   | demo1234   |
| diego   | demo1234   |
| elena   | demo1234   |

## Estructura del proyecto

```
chatapp/
├── chatapp/              # Configuración del proyecto
│   ├── settings.py       # Settings (apps, channels, whitenoise, static)
│   ├── asgi.py           # ASGI entrypoint (ProtocolTypeRouter: HTTP + WS)
│   ├── urls.py           # URLs HTTP
│   └── wsgi.py
├── core/                 # App principal
│   ├── models.py         # UserProfile, Conversation, Message
│   ├── views.py          # Vistas (auth, chats, grupos, APIs)
│   ├── consumers.py      # WebSocket Consumer (mensajes en tiempo real)
│   ├── routing.py        # URL routing de WebSockets
│   ├── signals.py        # Crear UserProfile automáticamente
│   ├── admin.py
│   ├── templatetags/
│   │   └── chat_tags.py  # Tags: conv_display_name, is_online, etc.
│   └── migrations/
├── templates/
│   ├── base.html
│   ├── auth/             # login.html, register.html
│   └── chat/             # home.html, new_chat.html, new_group.html, profile.html, group_info.html
├── static/
│   ├── css/style.css     # Estilos Apple-style
│   └── js/chat.js        # WebSocket client, composer, typing indicator
├── seed_data.py          # Datos demo
├── test_server.sh        # Test end-to-end
├── test_websocket.py     # Test WebSocket
├── manage.py
└── db.sqlite3
```

## Funcionalidades

### Chats
- Lista de conversaciones en la barra lateral con preview del último mensaje
- Búsqueda de conversaciones en la barra lateral
- Chats privados 1-a-1 (crea conversación al hacer clic en usuario)
- Indicador "en línea / última vez visto"
- Burbujas estilo iMessage (azul para enviados, gris para recibidos)
- Avatares con iniciales y color personalizable

### Grupos
- Crear grupos con nombre, descripción y participantes
- Página de info del grupo: ver/eliminar/añadir participantes, renombrar, salir
- Rol "Admin" para el creador del grupo

### Mensajería en tiempo real
- WebSocket por conversación (URL: `/ws/chat/<id>/`)
- Mensajes instantáneos sin recargar
- Indicador "X está escribiendo..."
- Marcar mensajes como leídos al abrir la conversación
- Contador de no leídos por conversación

### Perfil
- Editar nombre, apellido, email, biografía
- Elegir color de avatar (10 colores estilo iOS)
- Cierre de sesión

## URLs disponibles

| URL | Descripción |
|-----|-------------|
| `/`                 | Home con lista de chats |
| `/auth/login/`      | Inicio de sesión |
| `/auth/register/`   | Registro |
| `/auth/logout/`     | Cerrar sesión |
| `/chat/<id>/`       | Conversación (privada o grupo) |
| `/chat/new/`        | Buscar usuarios para nuevo chat |
| `/chat/new-group/`  | Crear nuevo grupo |
| `/chat/start/<id>/` | Iniciar chat con usuario X |
| `/chat/<id>/info/`  | Info del grupo |
| `/profile/`         | Editar mi perfil |
| `/api/search-users/`     | API: buscar usuarios (JSON) |
| `/api/unread/`           | API: mensajes no leídos |
| `/api/last-seen/`        | API: actualizar última conexión |
| `/api/chat/<id>/mark-read/` | API: marcar mensajes como leídos |
| `/ws/chat/<id>/`         | WebSocket: mensajes en tiempo real |
| `/admin/`            | Panel de administración de Django |

## Notas de diseño (estilo Apple)

- Paleta: sistema iOS (azul #007AFF, verde #34C759, rojo #FF3B30, etc.)
- Tipografía: SF Pro Display / Text (con fallback a Helvetica Neue)
- Tarjetas con esquinas redondeadas (12-24px)
- Sombras suaves con baja opacidad
- Backdrop blur en cabeceras (efecto frosted glass)
- Animaciones sutiles (mensajes aparecen con fade-in)
- Estados hover con bg rgba(0,0,0,0.04)
