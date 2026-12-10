# AniPlayer Telegram Bot + Web Player

MVP inicial para administrar reproductores desde Telegram y publicar una URL permanente por cada reproductor.

## Funciones incluidas

- Acceso restringido por lista de IDs de Telegram (`ADMIN_IDS`).
- Crear reproductores de video directo o iframe.
- Poster personalizado: enviar una foto al bot o pegar una URL.
- Vincular una URL externa de subtítulos ASS o SRT.
- Listar tus reproductores.
- Editar título, video, poster, tipo de fuente y URL de subtítulos.
- Activar o pausar reproductores sin cambiar su URL.
- Página web pública en `/p/ID`.

## Requisitos

- Python 3.12+
- Un bot creado con @BotFather.
- Un servidor/VPS o plataforma que mantenga un proceso Python activo y almacenamiento persistente.
- URL pública HTTPS para la web.

GitHub Pages no puede ejecutar el bot, FastAPI ni SQLite. Este directorio debe ejecutarse en un hosting compatible con Python o Docker.

## Configuración

1. En Telegram, abre @BotFather, crea el bot con `/newbot` y copia el token.
2. Copia `.env.example` como `.env`.
3. Completa `BOT_TOKEN`, `ADMIN_IDS` y `BASE_URL`.
4. Instala dependencias y ejecuta:

```bash
cd telegram_bot
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
python main.py
```

Para conocer tu ID de Telegram, configura temporalmente el bot y usa el comando `/id`. Después agrega ese número a `ADMIN_IDS` y reinicia.

## Docker

```bash
cd telegram_bot
docker build -t aniplayer-bot .
docker run -d --name aniplayer \
  --env-file .env \
  -p 8000:8000 \
  -v aniplayer-data:/app/data \
  -v aniplayer-media:/app/media \
  --restart unless-stopped aniplayer-bot
```

Configura un proxy HTTPS (por ejemplo, Caddy o Nginx) para dirigir tu dominio a puerto 8000. Conserva los volúmenes: contienen la base de datos y los posters subidos.

## Flujo del bot

- `/start`: menú principal.
- `/new`: crear reproductor.
- `/my`: listar reproductores.
- `/id`: mostrar el ID de Telegram.

Cada reproductor recibe un identificador estable. Las modificaciones posteriores conservan la misma URL.

## Limitaciones conocidas de esta versión

- SRT se convierte en el navegador a WebVTT. Para cargar un subtítulo alojado en otro dominio, ese servidor debe permitir CORS.
- Los enlaces ASS quedan registrados, pero el renderizado ASS/SSA con libass/JASSUB todavía debe integrarse. La interfaz lo indica expresamente; no se presenta como una función ya terminada.
- Los subtítulos externos no pueden superponerse de forma genérica sobre un iframe de terceros. El propio proveedor del iframe debe ofrecerlos.
- Los enlaces de video deben ser accesibles directamente y el formato debe ser compatible con el navegador.
- El bot utiliza polling de Telegram; ejecuta una sola instancia del proceso.
- Esta versión es un MVP. Antes de uso público conviene añadir controles de dominio permitido para iframe, límites de tamaño de posters, protección contra abuso, backups y gestión multiusuario.

## Seguridad

- No subas el archivo `.env` ni compartas el token del bot.
- Usa una contraseña/credenciales seguras en el servidor y HTTPS.
- El bot solo responde a IDs incluidos en `ADMIN_IDS`.
