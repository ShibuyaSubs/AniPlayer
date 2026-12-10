import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
    Message, KeyboardButton, ReplyKeyboardMarkup
)
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from aiogram.types import FSInputFile
import uvicorn
import secrets
import re

load_dotenv()
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("aniplayer")
TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000").rstrip("/")
DB_PATH = os.getenv("DATABASE_PATH", "./data/aniplayer.db")
MEDIA_DIR = Path(os.getenv("MEDIA_DIR", "./media"))
POSTER_DIR = MEDIA_DIR / "posters"
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
POSTER_DIR.mkdir(parents=True, exist_ok=True)
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

bot = Bot(TOKEN) if TOKEN else None
dp = Dispatcher()
router = Router()
dp.include_router(router)

class CreatePlayer(StatesGroup):
    title = State()
    source_type = State()
    video_url = State()
    poster = State()
    subtitle_format = State()
    subtitle_url = State()

class EditPlayer(StatesGroup):
    value = State()

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

def valid_url(value: str) -> bool:
    return bool(re.match(r"^https?://[^\s]+$", value.strip(), re.I))

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS players (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          public_id TEXT UNIQUE NOT NULL,
          owner_id INTEGER NOT NULL,
          title TEXT NOT NULL,
          source_type TEXT NOT NULL CHECK(source_type IN ('direct','iframe')),
          video_url TEXT NOT NULL,
          poster_url TEXT,
          subtitle_format TEXT,
          subtitle_url TEXT,
          active INTEGER NOT NULL DEFAULT 1,
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        await db.commit()

async def get_player(public_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM players WHERE public_id=?", (public_id,))
        row = await cur.fetchone()
        return dict(row) if row else None

async def list_players(owner_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM players WHERE owner_id=? ORDER BY id DESC", (owner_id,))
        return [dict(r) for r in await cur.fetchall()]

async def add_player(data: dict, owner_id: int):
    public_id = secrets.token_urlsafe(7).replace("-", "").replace("_", "")[:10]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""INSERT INTO players
        (public_id,owner_id,title,source_type,video_url,poster_url,subtitle_format,subtitle_url)
        VALUES(?,?,?,?,?,?,?,?)""",
        (public_id, owner_id, data["title"], data["source_type"], data["video_url"],
         data.get("poster_url"), data.get("subtitle_format"), data.get("subtitle_url")))
        await db.commit()
    return public_id

async def update_field(public_id: str, owner_id: int, field: str, value):
    allowed = {"title","source_type","video_url","poster_url","subtitle_format","subtitle_url","active"}
    if field not in allowed:
        return False
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            f"UPDATE players SET {field}=?, updated_at=CURRENT_TIMESTAMP WHERE public_id=? AND owner_id=?",
            (value, public_id, owner_id))
        await db.commit()
        return cur.rowcount > 0

def player_keyboard(public_id: str):
    rows = [
      [InlineKeyboardButton(text="✏️ Editar título", callback_data=f"edit:title:{public_id}"),
       InlineKeyboardButton(text="🎬 Cambiar video", callback_data=f"edit:video_url:{public_id}")],
      [InlineKeyboardButton(text="🖼 Cambiar poster", callback_data=f"edit:poster_url:{public_id}"),
       InlineKeyboardButton(text="💬 Editar subtítulo", callback_data=f"edit:subtitle_url:{public_id}")],
      [InlineKeyboardButton(text="🔁 Cambiar tipo", callback_data=f"edit:source_type:{public_id}"),
       InlineKeyboardButton(text="⏯ Activar/pausar", callback_data=f"toggle:{public_id}")],
      [InlineKeyboardButton(text="🔗 Abrir reproductor", url=f"{BASE_URL}/p/{public_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(CommandStart())
async def start(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("AniPlayer está en configuración privada. Tu cuenta no está autorizada.")
        return
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="➕ Crear reproductor"), KeyboardButton(text="📚 Mis reproductores")]], resize_keyboard=True)
    await message.answer(
      "🎬 AniPlayer Bot\n\nAdministra reproductores web con enlaces permanentes. Puedes cambiar el video, poster y subtítulos después sin cambiar el enlace.",
      reply_markup=kb)

@router.message(Command("id"))
async def my_id(message: Message):
    await message.answer(f"Tu ID de Telegram: {message.from_user.id}")

@router.message(Command("new"))
@router.message(F.text == "➕ Crear reproductor")
async def new_player(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.clear()
    await state.set_state(CreatePlayer.title)
    await message.answer("¿Qué título tendrá el reproductor?")

@router.message(CreatePlayer.title)
async def create_title(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.update_data(title=message.text.strip()[:150])
    await state.set_state(CreatePlayer.source_type)
    kb=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Video directo"),KeyboardButton(text="Iframe")]],resize_keyboard=True,one_time_keyboard=True)
    await message.answer("Selecciona el tipo de fuente:",reply_markup=kb)

@router.message(CreatePlayer.source_type)
async def create_type(message: Message, state: FSMContext):
    value={"Video directo":"direct","Iframe":"iframe"}.get(message.text)
    if not value:
        await message.answer("Elige Video directo o Iframe."); return
    await state.update_data(source_type=value)
    await state.set_state(CreatePlayer.video_url)
    await message.answer("Envía la URL del video o la URL del iframe (http/https).")

@router.message(CreatePlayer.video_url)
async def create_video(message: Message, state: FSMContext):
    if not message.text or not valid_url(message.text):
        await message.answer("Necesito una URL http o https válida."); return
    await state.update_data(video_url=message.text.strip())
    await state.set_state(CreatePlayer.poster)
    await message.answer("Envía el poster como imagen (foto) o pega una URL. Escribe «omitir» si no quieres poster.")

@router.message(CreatePlayer.poster)
async def create_poster(message: Message, state: FSMContext):
    poster_url = None
    if message.photo:
        photo=message.photo[-1]
        file=await bot.get_file(photo.file_id)
        dest=POSTER_DIR / f"{secrets.token_hex(12)}.jpg"
        await bot.download_file(file.file_path,destination=dest)
        poster_url=f"{BASE_URL}/media/posters/{dest.name}"
    elif message.text and message.text.lower() not in ("omitir","saltar"):
        if not valid_url(message.text):
            await message.answer("Envía una foto o una URL http/https, o escribe «omitir»."); return
        poster_url=message.text.strip()
    await state.update_data(poster_url=poster_url)
    await state.set_state(CreatePlayer.subtitle_format)
    kb=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="ASS"),KeyboardButton(text="SRT")],[KeyboardButton(text="Sin subtítulos")]],resize_keyboard=True,one_time_keyboard=True)
    await message.answer("¿Qué formato de subtítulo vas a vincular?",reply_markup=kb)

@router.message(CreatePlayer.subtitle_format)
async def create_sub_format(message: Message, state: FSMContext):
    fmt={"ASS":"ass","SRT":"srt","Sin subtítulos":None}.get(message.text)
    if message.text not in ("ASS","SRT","Sin subtítulos"):
        await message.answer("Elige ASS, SRT o Sin subtítulos."); return
    await state.update_data(subtitle_format=fmt)
    if fmt is None:
        data=await state.get_data()
        pid=await add_player(data,message.from_user.id)
        await state.clear()
        await message.answer(f"✅ Reproductor creado\n\n{BASE_URL}/p/{pid}",reply_markup=player_keyboard(pid))
    else:
        await state.set_state(CreatePlayer.subtitle_url)
        await message.answer(f"Envía el enlace directo al archivo .{fmt.upper()}.")

@router.message(CreatePlayer.subtitle_url)
async def create_sub_url(message: Message, state: FSMContext):
    if not message.text or not valid_url(message.text):
        await message.answer("Envía un enlace http/https válido al archivo."); return
    await state.update_data(subtitle_url=message.text.strip())
    data=await state.get_data()
    pid=await add_player(data,message.from_user.id)
    await state.clear()
    await message.answer(f"✅ Reproductor creado\n\n{BASE_URL}/p/{pid}",reply_markup=player_keyboard(pid))

@router.message(Command("my"))
@router.message(F.text == "📚 Mis reproductores")
async def my_players(message: Message):
    if not is_admin(message.from_user.id): return
    items=await list_players(message.from_user.id)
    if not items:
        await message.answer("Todavía no creaste reproductores. Usa /new."); return
    for p in items[:30]:
        state="Activo" if p["active"] else "Pausado"
        await message.answer(f"🎬 {p['title']}\nEstado: {state}\n{BASE_URL}/p/{p['public_id']}",reply_markup=player_keyboard(p["public_id"]))

@router.callback_query(F.data.startswith("edit:"))
async def edit_callback(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): await callback.answer("No autorizado",show_alert=True); return
    _,field,pid=callback.data.split(":",2)
    await state.set_state(EditPlayer.value)
    await state.update_data(edit_id=pid,edit_field=field)
    prompts={"title":"Envía el nuevo título.","video_url":"Envía la nueva URL de video.","poster_url":"Envía una URL de poster o una foto.","subtitle_url":"Envía la nueva URL del subtítulo (o escribe quitar).","source_type":"Escribe directo o iframe."}
    await callback.message.answer(prompts[field])
    await callback.answer()

@router.message(EditPlayer.value)
async def save_edit(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data=await state.get_data(); field=data["edit_field"]; pid=data["edit_id"]
    value=message.text.strip() if message.text else ""
    if field=="poster_url" and message.photo:
        photo=message.photo[-1]; f=await bot.get_file(photo.file_id)
        dest=POSTER_DIR/f"{secrets.token_hex(12)}.jpg"
        await bot.download_file(f.file_path,destination=dest)
        value=f"{BASE_URL}/media/posters/{dest.name}"
    elif field=="subtitle_url" and value.lower()=="quitar":
        value=None
    elif field=="source_type":
        value={"direct":"direct","iframe":"iframe"}.get(value.lower())
        if not value: await message.answer("Escribe directo o iframe."); return
    elif field in ("video_url","poster_url","subtitle_url") and value and not valid_url(value):
        await message.answer("La URL no parece válida. Prueba con http:// o https://."); return
    ok=await update_field(pid,message.from_user.id,field,value)
    await state.clear()
    await message.answer("✅ Cambios guardados. El enlace permanente no cambia." if ok else "No se encontró ese reproductor.")
    p=await get_player(pid)
    if p: await message.answer(f"{p['title']}\n{BASE_URL}/p/{pid}",reply_markup=player_keyboard(pid))

@router.callback_query(F.data.startswith("toggle:"))
async def toggle_player(callback: CallbackQuery):
    if not is_admin(callback.from_user.id): await callback.answer("No autorizado",show_alert=True); return
    pid=callback.data.split(":",1)[1]; p=await get_player(pid)
    if not p or p["owner_id"]!=callback.from_user.id: await callback.answer("No encontrado",show_alert=True); return
    new=0 if p["active"] else 1
    await update_field(pid,callback.from_user.id,"active",new)
    await callback.answer("Estado actualizado")
    await callback.message.answer("Reproductor activado." if new else "Reproductor pausado.")

@asynccontextmanager
async def lifespan(app):
    await init_db()
    yield

web=FastAPI(title="AniPlayer",lifespan=lifespan)
web.mount("/media",StaticFiles(directory=str(MEDIA_DIR),check_dir=False),name="media")
web.mount("/static",StaticFiles(directory=str(STATIC_DIR),check_dir=False),name="static")

@web.get("/health")
async def health():
    return {"ok":True,"service":"AniPlayer"}

@web.get("/p/{public_id}",response_class=HTMLResponse)
async def public_player(public_id: str, request: Request):
    p=await get_player(public_id)
    if not p or not p["active"]: raise HTTPException(status_code=404,detail="Reproductor no disponible")
    poster=p["poster_url"] or ""
    sub=p["subtitle_url"] or ""
    fmt=p["subtitle_format"] or ""
    if p["source_type"]=="iframe":
        body=f'<div class="frame"><iframe src="{html_escape(p["video_url"])}" allow="autoplay; fullscreen; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div><p class="hint">La disponibilidad de subtítulos en iframe depende del proveedor externo.</p>'
    else:
        body=f'<video id="v" controls playsinline preload="metadata" poster="{html_escape(poster)}"><source src="{html_escape(p["video_url"])}"></video><div class="subs"><label>Subtítulos</label><button id="subToggle">Activar / desactivar</button><span id="subInfo">{fmt.upper() if fmt else "Sin subtítulos"}</span></div>'
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html_escape(p['title'])} · AniPlayer</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#080b13;color:#f8fafc;font:15px system-ui,sans-serif}}header{{padding:14px 4%;background:#111827;border-bottom:1px solid #263449}}.logo{{font-size:21px;font-weight:800}}.logo b{{color:#f97316}}main{{max-width:1100px;margin:30px auto;padding:0 16px}}h1{{font-size:20px}}video{{display:block;width:100%;max-height:78vh;aspect-ratio:16/9;background:#000}}.frame{{position:relative;aspect-ratio:16/9;background:#000}}iframe{{position:absolute;width:100%;height:100%;border:0}}.subs{{display:flex;align-items:center;gap:14px;padding:14px;background:#111827}}button{{background:#f97316;border:0;border-radius:7px;padding:9px 13px;font-weight:700}}.hint{{color:#9caac0;font-size:13px}}footer{{color:#64748b;text-align:center;padding:25px;font-size:12px}}</style></head><body><header><div class="logo">Ani<b>Player</b></div></header><main><h1>{html_escape(p['title'])}</h1>{body}</main><footer>AniPlayer · Reproductor</footer>
    <script>
    const subUrl={js_string(sub)},subFmt={js_string(fmt)};
    window.ANIPLAYER_ASS_URL=subFmt==="ass"?subUrl:"";
    const v=document.getElementById('v'),btn=document.getElementById('subToggle');
    let trackUrl=null,enabled=false;
    async function loadSub(){{if(!v||!subUrl)return;try{{const res=await fetch(subUrl);if(!res.ok)throw Error('HTTP '+res.status);let txt=await res.text();if(subFmt==='srt')txt='WEBVTT\\n\\n'+txt.replace(/\\r/g,'').replace(/^(\\d{{2}}:\\d{{2}}:\\d{{2}}),(\\d{{3}})/gm,'$1.$2');if(subFmt==='ass'){{document.getElementById('subInfo').textContent='ASS: cargando motor libass…';return;}}trackUrl=URL.createObjectURL(new Blob([txt],{{type:'text/vtt'}}));const t=document.createElement('track');t.kind='subtitles';t.label='Subtítulos';t.srclang='es';t.src=trackUrl;v.appendChild(t);t.addEventListener('load',()=>{{t.track.mode='showing';enabled=true;}});}}catch(e){{document.getElementById('subInfo').textContent='No se pudo cargar el subtítulo (revisa CORS y el enlace directo).';}}}}
    if(btn)btn.onclick=()=>{{const t=v?.querySelector('track');if(!t)return;enabled=!enabled;t.track.mode=enabled?'showing':'disabled';}};
    if(subFmt==='srt')loadSub();
    if(subFmt==='ass'&&document.getElementById('subInfo'))document.getElementById('subInfo').textContent='ASS: inicializando libass/WASM…';
    </script><script type="module" src="/static/player-ass.js"></script></body></html>"""

def html_escape(value):
    import html
    return html.escape(str(value or ""), quote=True)

def js_string(value):
    import json
    return json.dumps(str(value or ""))

async def run():
    if not TOKEN:
        raise RuntimeError("Falta BOT_TOKEN. Copia .env.example a .env y configura el token de BotFather.")
    if not ADMIN_IDS:
        raise RuntimeError("Falta ADMIN_IDS. Usa /id en Telegram para conocer tu ID.")
    await init_db()
    config=uvicorn.Config(web,host=os.getenv("WEB_HOST","0.0.0.0"),port=int(os.getenv("WEB_PORT","8000")),log_level="info")
    server=uvicorn.Server(config)
    await asyncio.gather(dp.start_polling(bot),server.serve())

if __name__=="__main__":
    asyncio.run(run())
