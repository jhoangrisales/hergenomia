/**
 * VoiceEngine - Motor de Voz Femenina Neural Ultra-Realista en Español
 *
 * Utiliza grabaciones y síntesis neuronal de alta fidelidad (Microsoft Neural AI Speech:
 * voz de mujer natural es-CO-Salome / es-MX-Dalia con respiración, prosodia y calidez humana real),
 * reproduciendo audio MP3 directamente y con respaldo transparente a la síntesis del navegador.
 */

let _currentAudio = null;

// Mapa de clips neuronales pre-generados de alta calidad
const PRESET_CLIPS = [
  { match: /doblando demasiado|levantar|stoop/i, file: 'alert_stoop.mp3' },
  { match: /inclinada hacia adelante|tronco|enderézate/i, file: 'alert_trunk.mp3' },
  { match: /brazos muy arriba|aéreo|escalón/i, file: 'alert_overhead.mp3' },
  { match: /agachándote|rodillas|noventa grados/i, file: 'alert_squat.mp3' },
  { match: /acerca ese objeto|estirados|cargando mucho peso/i, file: 'alert_reach.mp3' },
  { match: /cuello|cabeza|pantalla/i, file: 'alert_neck.mp3' },
  { match: /postura|riesgo ergonómico|algo no está bien/i, file: 'alert_general.mp3' },
  { match: /correcta|segura|excelente postura/i, file: 'alert_safe.mp3' },
  { match: /dos horas trabajando|pausa activa/i, file: 'stretch_intro.mp3' },
  { match: /terminaste todos|completada|excelente trabajo/i, file: 'stretch_complete.mp3' },
];

// Nombres de voces del navegador para fallback local
const FEMALE_VOICE_HINTS = [
  'salome', 'dalia', 'sabina', 'helena', 'laura', 'conchita',
  'elvira', 'mónica', 'monica', 'lucia', 'marina', 'carmen',
  'penelope', 'jimena', 'paloma', 'francisca', 'camila', 'lupe',
  'paulina', 'rosa', 'sofia', 'female', 'mujer', 'femenin'
];

/** Limpia tecnicismos para que el habla sea 100% conversacional y natural */
function _humanizeText(raw) {
  if (!raw) return '';
  return raw
    .replace(/\ba\s+\d+(\.\d+)?\s*grados?/gi, '')
    .replace(/\d+(\.\d+)?\s*°/g, '')
    .replace(/\d+(\.\d+)?\s*Nm\b/gi, '')
    .replace(/\d+(\.\d+)?\s*N\b/g, '')
    .replace(/\b(Score\s+)?REBA\s*[\d\.]+/gi, '')
    .replace(/ISO\s*[\d\-]+/gi, '')
    .replace(/OSHA/gi, '')
    .replace(/L5\/S1/gi, 'la parte baja de la espalda')
    .replace(/lumbosacra/gi, 'lumbar')
    .replace(/paravertebrales/gi, '')
    .replace(/patelofemoral/gi, 'de la rodilla')
    .replace(/subacromial/gi, 'del hombro')
    .replace(/subdeltoidea/gi, 'del hombro')
    .replace(/supraespinoso/gi, '')
    .replace(/discal/gi, 'de la espalda')
    .replace(/cizallamiento/gi, 'presión')
    .replace(/\(\s*\)/g, '')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

/** Encuentra el clip de audio neuronal adecuado para el texto */
function _findAudioUrl(text, clipId = null) {
  if (clipId) {
    return `/assets/audio/neural/${clipId}.mp3`;
  }
  for (const item of PRESET_CLIPS) {
    if (item.match.test(text)) {
      return `/assets/audio/neural/${item.file}`;
    }
  }
  // Si no coincide con ninguno pre-grabado, sintetizar dinámicamente con IA Neural
  return `/api/tts-audio?text=${encodeURIComponent(text)}&voice=es-CO-SalomeNeural`;
}

/**
 * Reproduce un audio mediante HTML5 Audio (calidad de estudio humano).
 * Retorna true si se reprodujo con éxito, false si falló para activar fallback.
 */
function _playNeuralAudio(url) {
  return new Promise((resolve) => {
    try {
      const audio = new Audio(url);
      _currentAudio = audio;

      audio.onended = () => {
        if (_currentAudio === audio) _currentAudio = null;
        resolve(true);
      };

      audio.onerror = (e) => {
        console.warn('[VoiceEngine] Audio file error, using fallback:', e);
        if (_currentAudio === audio) _currentAudio = null;
        resolve(false);
      };

      const playPromise = audio.play();
      if (playPromise !== undefined) {
        playPromise.then(() => resolve(true)).catch((err) => {
          console.warn('[VoiceEngine] Autoplay/Audio play blocked:', err);
          if (_currentAudio === audio) _currentAudio = null;
          resolve(false);
        });
      }
    } catch (err) {
      console.warn('[VoiceEngine] Audio constructor error:', err);
      resolve(false);
    }
  });
}

/** Fallback a la síntesis del navegador con voz femenina y entonación humana */
function _speakBrowserFallback(text) {
  if (!('speechSynthesis' in window)) return;
  try {
    const utt = new SpeechSynthesisUtterance(text);
    utt.lang = 'es-ES';
    utt.rate = 0.88;
    utt.pitch = 1.08;

    const voices = window.speechSynthesis.getVoices();
    const esVoices = voices.filter(v => v.lang.startsWith('es') || v.lang.toLowerCase().includes('spanish'));

    const femVoice = esVoices.find(v =>
      FEMALE_VOICE_HINTS.some(h => v.name.toLowerCase().includes(h))
    ) || esVoices.find(v => !v.remote) || esVoices[0];

    if (femVoice) utt.voice = femVoice;
    window.speechSynthesis.speak(utt);
  } catch (e) {
    console.warn('[VoiceEngine] Browser synthesis error:', e);
  }
}

// ---------------------------------------------------------------------------
// API Pública
// ---------------------------------------------------------------------------

/**
 * Habla el texto proporcionado usando voz femenina humana real (Audio Neuronal).
 * @param {string} text - Texto o instrucción
 * @param {object} opts - { clipId: string } identificador opcional de clip pre-grabado
 */
export async function speak(text, opts = {}) {
  if (!text) return;

  cancelSpeech();

  const clean = _humanizeText(text);
  const audioUrl = _findAudioUrl(clean, opts.clipId);

  // Intentar primero audio neuronal humano (calidad de estudio)
  const played = await _playNeuralAudio(audioUrl);

  // Si falló por políticas de autoplay o conexión, fallback inmediato
  if (!played) {
    _speakBrowserFallback(clean);
  }
}

/**
 * Cancela cualquier audio o voz que se esté reproduciendo actualmente.
 */
export function cancelSpeech() {
  if (_currentAudio) {
    try {
      _currentAudio.pause();
      _currentAudio.currentTime = 0;
    } catch (_) {}
    _currentAudio = null;
  }
  if ('speechSynthesis' in window) {
    try {
      window.speechSynthesis.cancel();
    } catch (_) {}
  }
}
