"""
Pre-generates ultra-realistic neural female voice clips (Microsoft Edge Neural Voice)
for all ergonomic alerts and guided stretch exercises.
Voice used: es-CO-SalomeNeural (warm, clear, friendly Colombian/Latin female human voice)
"""

import asyncio
import os
import edge_tts

AUDIO_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets", "audio", "neural")
VOICE = "es-CO-SalomeNeural"  # Friendly, natural, positive female human voice

CLIPS = {
    # Ergonomic violation alerts
    "alert_stoop": "Oye, cuidado con la espalda. La estás doblando demasiado al levantar. Dobla las rodillas y mantén la espalda derecha, como si te sentaras en una silla.",
    "alert_trunk": "Para un momento. Tienes la espalda muy inclinada hacia adelante. Enderézate, saca el pecho y lleva los hombros hacia atrás.",
    "alert_overhead": "Cuidado, tienes los brazos muy arriba. Baja la altura de trabajo o usa un escalón para no forzar los hombros.",
    "alert_squat": "Cuidado con las rodillas. Estás agachándote demasiado. No bajes tanto para proteger tus articulaciones.",
    "alert_reach": "Oye, acerca ese objeto a tu cuerpo. Con los brazos tan estirados le estás cargando mucho peso a la espalda.",
    "alert_neck": "Levanta la cabeza. Llevas el cuello muy agachado y eso te puede causar dolor. Sube la mirada para quedar derecho.",
    "alert_general": "Ojo con la postura. Algo no está bien ahorita. Párate derecho, relaja los hombros y respira un momento.",
    "alert_safe": "Excelente postura. Continúa manteniendo la espalda recta.",

    # Stretch break routine
    "stretch_intro": "Oye, ya llevas dos horas trabajando. Es hora de levantarte y mover el cuerpo un momento. Sigue los ejercicios en pantalla.",
    "stretch_ex_0": "Vamos, arranca el primero: Flexión lateral de cuello. Inclina la cabeza lentamente hacia el hombro derecho, mantén tres segundos y repite al lado izquierdo.",
    "stretch_ex_1": "Muy bien. Ahora vamos con rotación de hombros. Gira los hombros hacia adelante en círculos amplios, y luego hacia atrás.",
    "stretch_ex_2": "Siguiente ejercicio: Apertura de pecho. Lleva los codos hacia atrás abriendo el pecho, manteniendo la columna erguida.",
    "stretch_ex_3": "Ahora rotación de tronco. Sentado, gira el torso despacio hacia la derecha y luego repite al otro lado.",
    "stretch_ex_4": "Vamos con flexión lateral de tronco. De pie, levanta un brazo y dóblate hacia un lado, sintiendo el estiramiento en el costado.",
    "stretch_ex_5": "Ahora bisagra de cadera. Lleva las caderas hacia atrás doblando levemente las rodillas y deja caer el torso suavemente.",
    "stretch_ex_6": "Estiramiento de cuádriceps. Dobla una rodilla llevando el talón al glúteo. Mantén el equilibrio con calma.",
    "stretch_ex_7": "Estiramiento de pantorrillas. Apoya las manos y lleva una pierna hacia atrás, empujando el talón hacia el suelo.",
    "stretch_ex_8": "Estiramiento de muñecas. Extiende un brazo y con la otra mano lleva los dedos suavemente hacia arriba y hacia abajo.",
    "stretch_ex_9": "Y para terminar, postura erguida. Inhala profundo inflando el pecho, estira toda la columna hacia arriba y exhala despacio.",
    "stretch_complete": "Listo, terminaste todos los ejercicios. Muy bien hecho. Ya puedes volver al trabajo, nos vemos en dos horas.",
}

async def generate_all():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    print(f"Generating {len(CLIPS)} neural female voice clips into {AUDIO_DIR}...")
    for key, text in CLIPS.items():
        out_path = os.path.join(AUDIO_DIR, f"{key}.mp3")
        print(f"  Synthesizing [{key}]...")
        # Use a slightly warmer rate (-4%) and natural pitch
        communicate = edge_tts.Communicate(text, VOICE, rate="-4%", pitch="+2Hz")
        await communicate.save(out_path)
        size_kb = os.path.getsize(out_path) / 1024
        print(f"  [OK] {key}.mp3 ({size_kb:.1f} KB)")
    print("All neural voice clips generated successfully!")

if __name__ == "__main__":
    asyncio.run(generate_all())
