import JASSUB from '@scrpr/jassub';

const video = document.querySelector('#v');
const subtitleUrl = window.ANIPLAYER_ASS_URL;
const status = document.querySelector('#subInfo');

if (video && subtitleUrl) {
  try {
    if (status) status.textContent = 'ASS: iniciando libass/WASM…';
    const base = '/static/jassub/';
    const renderer = new JASSUB({
      video,
      subUrl: subtitleUrl,
      workerUrl: base + 'worker.js',
      wasmUrl: base + 'jassub-worker.wasm',
      modernWasmUrl: base + 'jassub-worker-modern.wasm',
      defaultFont: 'Noto Sans',
    });
    await renderer.ready;
    window.aniPlayerAssRenderer = renderer;
    if (status) status.textContent = 'Subtítulos ASS activos · motor libass/WASM';
  } catch (error) {
    console.error('AniPlayer JASSUB error:', error);
    if (status) status.textContent = 'No se pudo iniciar ASS. Comprueba CORS, URL del archivo y compatibilidad WebGL/WASM.';
  }
}
