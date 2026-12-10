# AniPlayer

Proyecto independiente de reproductores web embebibles, desarrollado en PHP y MySQL/MariaDB.

> Estado: base inicial de desarrollo. La reproducción de subtítulos ASS/SSA y la conversión SRT a WebVTT todavía están pendientes de integración y pruebas.

## Requisitos
- PHP 8.1+ (recomendado PHP 8.2).
- MySQL 5.7+ o MariaDB compatible.
- Extensiones PDO, pdo_mysql, mbstring y openssl.
- HTTPS.

## Instalación
1. Crear una base de datos y un usuario MySQL.
2. Importar `database/schema.sql`.
3. Copiar `config/config.example.php` a `config/config.php` y completar las credenciales.
4. Publicar el contenido del repositorio en la raíz del subdominio.
5. Abrir `/setup.php`, crear el primer administrador y eliminar `setup.php` inmediatamente.
6. Acceder a `/admin/login.php`.

## Funciones incluidas en esta base
- Instalador inicial protegido por token.
- Autenticación de administrador.
- Panel básico de gestión.
- Creación de reproductores con fuente directa o iframe.
- Registro de subtítulos externos ASS y SRT.
- URL de inserción `/embed/?id=IDENTIFICADOR`.
- Flujo GitHub Actions para comprobar sintaxis PHP.

## Limitaciones actuales
- ASS/SSA aún no se renderiza: se integrará JASSUB/libass en una siguiente etapa.
- SRT aún no se convierte a WebVTT.
- Los subtítulos superpuestos no pueden controlar arbitrariamente iframes de terceros.
- Las URLs externas deben apuntar al archivo real y permitir acceso desde el navegador (CORS).
- GitHub Pages no ejecuta PHP ni ofrece MySQL; GitHub se usa aquí para versionado y validación automática.

## Seguridad
- No subir `config/config.php`, `.env`, contraseñas ni tokens.
- Cambiar la clave de aplicación y mantener HTTPS.
- Eliminar `setup.php` tras la instalación.
