# Guia Maestra de Prompts para Google Flow / Video AI
## Pausas Activas y Ejercicios Ergonomicos con Personaje Estilizado Anime

Este documento contiene la especificacion completa de diseno de personaje (Character Reference Sheet) y la libreria de 10 prompts cinematograficos optimizados para motores de generacion de video por inteligencia artificial (Google Flow, Google VEO, Runway Gen-3 Alpha, Luma Dream Machine, Kling AI, Haiper).

---

## 1. Hoja de Referencia de Personaje (Character Model Sheet)

Para garantizar consistencia absoluta entre todos los videos generados, se debe utilizar el siguiente bloque de anclaje de personaje (`Character Anchor Prompt`) al inicio de cada prompt de video.

### Ficha Tecnica del Personaje
- **Nombre Clave:** Ren (Entrenador Biomecanico & Ergonomico)
- **Arquetipo:** Instructor de bienestar y ergonomia laboral, sereno, energico, empatico y profesional.
- **Estilo Visual:** Animacion estilizada 2.5D moderna de alta definicion (influencia Makoto Shinkai x Kyoto Animation x Disney/Pixar anime estilizado). Lineas limpias, iluminacion volumetrica suave, sombreado sutil y texturas legibles sin caer en hiperrealismo inquietante (cero efecto "uncanny valley").
- **Edad Aparente:** 26 - 28 anos.
- **Rostro y Cabello:** Cabello castano cenizo oscuro, peinado moderno ligeramente despeinado y prolijo; ojos castanos calidos y expresivos; sonrisa tranquila, relajada y confiable.
- **Complexion Fisica:** Atletica, proporcionada y saludable (1.78 m aprox.), postura erguida impecable con hombros relajados y columna alineada.
- **Indumentaria Ergonomica:**
  - **Parte superior:** Camiseta deportiva tecnica transpirable de manga corta, color azul marino oscuro (#0F172A) con discretas costuras biomecanicas en cian suave (#38BDF8) y blanco que delinean la alineacion de los hombros y la columna.
  - **Parte inferior:** Joggers deportivos ergonomicos color grafito pizarra (#1E293B) con cintura elastica y tobilleras ajustadas que permiten ver con precision el angulo de las rodillas y tobillos.
  - **Calzado:** Zapatillas deportivas barefoot/running modernas con suela ergonomica blanca y detalles azul marino (#0284C7).
- **Entorno / Escenario Base:**
  - Estudio de bienestar laboral moderno, iluminado con luz natural lateral suave.
  - Piso de madera clara satinada, paredes en tonos neutros calidos (#F8FAFC / #E2E8F0), fondo minimalista desenfocado con una planta natural tipo Monstera y cristales de oficina desenfocados.
  - Cero cables, cero pantallas complejas, cero elementos cyberpunk invasivos.

### Bloque de Consistencia de Personaje (Copiar en cada generador)
```text
[CHARACTER CONSISTENCY TOKEN: Ren-ErgoTrainer]
A handsome young athletic anime-style male trainer named Ren, 27 years old, neat short dark ash-brown hair, friendly warm hazel eyes, gentle welcoming smile. Clean modern 2.5D anime aesthetic, Makoto Shinkai cinematic lighting style, high production value. Wearing a fitted navy blue athletic ergonomic t-shirt with subtle cyan structural seams, dark slate athletic jogger pants, and clean white-and-navy supportive sneakers. Impeccable posture, perfectly clear anatomical limb articulation. Bright, serene minimalist wellness studio with light warm wood floor, soft diffused natural daylight, shallow depth of field.
```

### Prompt Negativo Universal (Negative Prompt)
```text
deformed body, broken joints, extra limbs, mutated hands, missing fingers, realistic uncanny face, hyperrealistic skin pores, creepy eyes, 3D clay robot, robotic armor, mechanical joints, cyber cables, neon matrix grid, dark dystopian room, abrupt camera cuts, stuttering motion, fast aggressive movements, low resolution, blurry, watermark, text overlays, logo.
```

---

## 2. Especificaciones de Produccion de Video (Google Flow / VEO)

- **Relacion de Aspecto:** 16:9 (1920x1080) para el dashboard web, o 9:16 (1080x1920) para dispositivos moviles.
- **Cuadros por Segundo (FPS):** 30 fps o 60 fps (interpolado) con desenfoque de movimiento natural.
- **Ritmo de Animacion:** Movimientos lentos, fluidos, controlados y pausados, imitando una sesion real de fisioterapia ergonomica laboral.
- **Estructura de cada video (10 a 15 segundos en bucle fluido):**
  1. Segundos 0-2: Postura neutra inicial y contacto visual con sonrisa amable.
  2. Segundos 2-8: Ejecucion suave del estiramiento hasta el rango seguro ergonomico.
  3. Segundos 8-12: Mantenimiento estatico de la postura con respiracion tranquila visible.
  4. Segundos 12-15: Retorno suave a la posicion neutra para bucle perfecto (seamless loop).

---

## 3. Libreria de Prompts por Ejercicio (10 Ejercicios de Pausa Activa)

### Ejercicio 01: Flexion Lateral de Cuello (Trapecio y Cervical)
- **Zona Ergonomica:** Cuello, trapecios superiores y columna cervical.
- **Descripcion del Movimiento:** Cabeza inclinada suavemente hacia un hombro, manteniendo hombros nivelados y tronco erguido.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] standing tall in a bright wellness studio. Medium close-up shot focusing from chest to head. Ren looks directly at the camera with a calm, reassuring smile. Slowly and gently, he tilts his head to his right side toward his right shoulder without lifting his shoulders. The stretch is smooth, controlled, and comfortable, demonstrating safe cervical flexion. He holds the stretch steadily for 4 seconds, taking a deep visible breath, then slowly brings his head back to the upright centered position. Soft volumetric natural morning lighting, beautiful warm studio ambient, smooth 60fps cinematic slow motion, perfectly anatomical movement.
```
- **Parametros:** Camera: Medium Close-up, Motion: Slow & Gentle, Duration: 10s.

---

### Ejercicio 02: Rotacion de Hombros (Escapula y Manguito Rotador)
- **Zona Ergonomica:** Cintura escapular, deltoides y zona dorsal alta.
- **Descripcion del Movimiento:** Circulos amplios, lentos y continuos con ambos hombros hacia atras, abriendo el torax.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] performing shoulder rolls in a modern bright studio. Medium shot from waist up. Ren stands with an upright relaxed posture and smiles warmly. He smoothly raises both shoulders upward toward his ears, rolls them backward with an open chest, lowers them fully, and circles them forward in a continuous, rhythmic, deeply relaxing circular motion. Two complete slow, graceful backward shoulder circles. The fabric of his navy athletic shirt subtly stretches showing natural scapular movement. Soft warm studio lighting, 4K crisp details, fluid seamless animation, relaxing cadence.
```
- **Parametros:** Camera: Medium Waist-up, Motion: Rhythmic & Circular, Duration: 10s.

---

### Ejercicio 03: Apertura de Pecho y Extension Toracica
- **Zona Ergonomica:** Pectorales, claviculas y descompresion toracica por postura sentada.
- **Descripcion del Movimiento:** Brazos abiertos hacia atras a 90 grados, expandiendo el pecho e inhalando profundamente.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] demonstrating a chest opener stretch. Medium full shot. Ren stands tall, breathes in visibly, and extends both arms gently outward and slightly backward, elbows comfortably flexed at 90 degrees, opening his chest and thoracic spine. His shoulder blades gently pinch together behind him. He tilts his chin up slightly with a relaxed, refreshed expression. He holds this open posture with calm posture for 5 seconds before releasing arms back to the sides smoothly. High-end Makoto Shinkai anime aesthetic, golden soft hour rim lighting, smooth gentle animation.
```
- **Parametros:** Camera: Medium Full Shot, Motion: Expansive & Deep, Duration: 12s.

---

### Ejercicio 04: Rotacion Suave de Tronco (Columna Lumbar y Oblicuos)
- **Zona Ergonomica:** Desbloqueo de vertebras dorsolumbares y musculos rotadores.
- **Descripcion del Movimiento:** Tronco girando suavemente de izquierda a derecha con los brazos relajados balanceandose con soltura.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] performing a gentle standing torso rotation. Medium shot. Ren stands with feet shoulder-width apart, knees soft and unlocked. With arms relaxed and flowing, he gently turns his torso and shoulders to the right, letting his arms softly wrap around his waist, then smoothly glides across center to rotate toward his left. The movement is fluid, organic, and tension-releasing like Tai Chi. Friendly, serene expression on Ren's face. Beautiful clean daylight studio, smooth motion blur, graceful anime animation.
```
- **Parametros:** Camera: Eye-level Medium, Motion: Flowing & Organic, Duration: 12s.

---

### Ejercicio 05: Flexion Lateral de Tronco (Cuadrado Lumbar y Costillas)
- **Zona Ergonomica:** Musculos laterales de la espalda, cuadrado lumbar y cadena costal.
- **Descripcion del Movimiento:** Un brazo elevado sobre la cabeza mientras el tronco se curva suavemente hacia el lado opuesto.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] doing a standing side body stretch. Full body medium shot. Ren raises his right arm gracefully above his head in an elegant curve, while placing his left hand gently on his left hip. He bends his torso sideways to the left, creating a long, smooth lateral arc along his right ribcage and waist. His feet remain firmly planted on the warm wooden floor. He maintains the lateral stretch calmly for 5 seconds with a relaxed smile, then returns gracefully to upright standing. Soft pastel lighting, high quality anime visual aesthetic.
```
- **Parametros:** Camera: Medium Full Shot, Motion: Controlled Lateral Arc, Duration: 12s.

---

### Ejercicio 06: Bisagra de Cadera (Hip Hinge / Alivio Lumbar e Isquiotibiales)
- **Zona Ergonomica:** Cadena posterior, gluteos, isquiotibiales y descompresion de la zona L5/S1.
- **Descripcion del Movimiento:** Flexion desde la cadera empujando los gluteos hacia atras con la espalda 100% recta y rodillas ligeramente flexionadas.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] demonstrating an ergonomic hip hinge stretch. Side profile three-quarters full body shot. Ren stands with feet hip-width apart. Keeping his spine completely neutral and straight, he gently pushes his hips backward while hinging at the pelvis, allowing his torso to incline forward 45 degrees. His knees are slightly bent, showing textbook ergonomic form without rounding his back. Hands rest lightly on thighs. He holds the stretch for 4 seconds, demonstrating perfect spine alignment, then drives hips forward to return to standing tall. Clean architectural studio background, crisp vector-like anime rendering.
```
- **Parametros:** Camera: 3/4 Side Profile Shot, Motion: Precise Ergonomic Hinge, Duration: 12s.

---

### Ejercicio 07: Estiramiento de Cuadriceps (Bilateral de Pierna)
- **Zona Ergonomica:** Musculo cuadriceps femoral, flexores de cadera y rodilla.
- **Descripcion del Movimiento:** De pie en un solo pie, flexionando la otra pierna hacia atras y sosteniendo el tobillo cerca del gluteo con equilibrio firme.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] performing a standing quad stretch. Full body camera shot. Ren stands balanced on his left leg, bending his right knee behind him and gently grasping his right ankle with his right hand, bringing the heel near his glutes. His torso remains perfectly upright and knees stay close together, showing excellent posture and stability. His left hand rests lightly on his hip. He smiles encouragingly at the viewer while holding the quad stretch steadily for 5 seconds, then lowers his foot softly to the ground. Crisp clean animation, warm natural daylight.
```
- **Parametros:** Camera: Full Body Static, Motion: Balanced & Controlled, Duration: 12s.

---

### Ejercicio 08: Estiramiento de Pantorrillas (Zancada / Gemelos y Tendon de Aquiles)
- **Zona Ergonomica:** Musculos gastrocnemios, soleo y tendon de Aquiles.
- **Descripcion del Movimiento:** Zancada hacia atras, talon trasero apoyado en el suelo y pierna delantera flexionada.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] demonstrating a calf lunge stretch. Three-quarter side angle full body view. Ren steps his right leg back into a gentle lunge stance, keeping his right back heel firmly pressed against the floor and right leg straight. His left front knee is comfortably bent at 90 degrees. His hands rest on his hips, spine held upright with shoulders back. The stretch along the posterior calf is clearly visible and clean. He holds for 5 seconds with steady relaxed breathing, then steps forward smoothly together. Premium anime visual style, soft studio lighting.
```
- **Parametros:** Camera: 3/4 Side Angle, Motion: Stable Lunge Hold, Duration: 12s.

---

### Ejercicio 09: Flexion y Extension de Munecas (Tunel Carpiano y Antebrazos)
- **Zona Ergonomica:** Tendones flexores y extensores de los dedos, nervio mediano y muneca.
- **Descripcion del Movimiento:** Brazo extendido hacia el frente con la palma hacia afuera, dedos apuntando hacia arriba y luego hacia abajo ayudado por la otra mano.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] demonstrating an ergonomic wrist flexor and extensor stretch. Close-up medium shot focusing on chest, arms, and hands. Ren extends his right arm forward at shoulder height, palm facing forward, fingers pointing up. With his left hand, he gently presses the fingers of his right hand backward toward his body, showing a soothing wrist stretch. Ren smiles warmly and nods encouragingly. After 4 seconds, he flips his right palm downward and gently presses down, demonstrating wrist extension. Clear fingers, pristine hand anatomy, soft studio lighting, sharp 4K anime illustration.
```
- **Parametros:** Camera: Chest and Arms Close-up, Motion: Precise Hand & Wrist Stretch, Duration: 12s.

---

### Ejercicio 10: Postura Erguida Final y Respiracion Profunda
- **Zona Ergonomica:** Columna completa, diafragma, descompresion toracica y relajacion general.
- **Descripcion del Movimiento:** De pie con pies firmes, manos a los costados, inspiracion profunda expandiendo el pecho y exhalacion relajada con sonrisa.
- **Prompt para Generador de Video:**
```text
Cinematic 2.5D anime video of [Ren-ErgoTrainer] concluding the ergonomic session with mindful posture and deep breathing. Full body medium shot. Ren stands tall with feet grounded shoulder-width apart, arms resting naturally at his sides with open palms. He takes a deep, calm inhalation through his nose, subtly elevating his chest and elongating his entire spine toward the ceiling. He closes his eyes serenely for a moment, then exhales slowly, lowering his shoulders with profound relaxation, opening his eyes and offering a warm, confident thumbs-up to the viewer. Golden hour natural sunlight beaming through studio window, inspiring, high quality anime scene.
```
- **Parametros:** Camera: Centered Full Body, Motion: Calming & Elevating, Duration: 12s.

---

## 4. Instrucciones de Implementacion en Google Flow / VEO

1. **Configuracion de Semilla y Personaje:** En la interfaz de Google Flow / VEO, subir la imagen generada de la Hoja de Referencia (Model Sheet) como referencia de consistencia (`Image-to-Video` o `Character Reference`).
2. **Generacion por Lotes:** Generar los 10 videos con el mismo seed o utilizando el token de anclaje `[CHARACTER CONSISTENCY TOKEN: Ren-ErgoTrainer]`.
3. **Exportacion de Video:** Guardar los 10 archivos en formato MP4 H.264 o WebM optimizados en la carpeta del proyecto:
   `frontend/assets/video/stretches/ex_01_neck.mp4` a `ex_10_standing.mp4`.
4. **Integracion en el Frontend:** En [stretch_timer.js](file:///c:/Users/mazoj/Downloads/proyecto%20hergonomia/frontend/js/stretch_timer.js), reemplazar el `<canvas>` por un elemento `<video id="stretch-video" loop autoplay muted playsinline>` que cargue el video correspondiente a cada ejercicio, manteniendo la sincronizacion con la voz neuronal Salome.
