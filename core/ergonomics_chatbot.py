"""
Biomechanical & OSHA Ergonomics AI Assistant - Knowledge & Conversational Engine
================================================================================
Comprehensive domain-expert chatbot for ergonomics, postural analysis, lifting mechanics,
REBA / NIOSH equations, workstation setup, MSD prevention, and live telemetry diagnosis.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple


def _normalize(text: str) -> str:
    """Removes diacritics, punctuation, and converts to lowercase for robust matching."""
    text = text.lower()
    text = unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode('utf-8')
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    return ' '.join(text.split())


class ErgonomicsChatbot:
    """
    Intelligent ergonomics advisory engine capable of:
    1. Real-time posture diagnosis reading live kinematics from the vision stream.
    2. Safe manual material handling guidelines (OSHA & ISO 11228-1).
    3. Joint-specific angle thresholds (spine, knees, elbows, shoulders, neck).
    4. Methodological explanations (REBA, NIOSH Lifting Equation, RULA, OWAS).
    5. Workstation and VDT office ergonomics (90-90-90 rule, screen height).
    6. Musculoskeletal disorder (MSD) prevention and active break routines.
    """

    def __init__(self):
        self.knowledge_topics = self._build_knowledge_base()

    def answer_query(self, query: str, live_telemetry: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Processes a user query, checks for live posture diagnosis intents,
        and matches against ergonomic knowledge categories.
        """
        raw_query = query.strip()
        norm_q = _normalize(raw_query)

        # 1. Live Posture Diagnostic Intent
        live_intent_keywords = [
            "mi postura", "como estoy", "como va mi postura", "postura actual",
            "que tal mi postura", "que debo corregir", "corregir mi postura",
            "por que mi riesgo", "estoy bien", "como estan mis rodillas",
            "como esta mi espalda", "evalua mi postura", "diagnostico", "analisis actual",
            "como lo estoy haciendo", "mi cuerpo", "estoy cargando bien"
        ]

        if any(kw in norm_q for kw in live_intent_keywords):
            return self._diagnose_live_posture(live_telemetry)

        # 2. Knowledge Base Query Matching
        best_match = None
        best_score = 0.0

        for topic in self.knowledge_topics:
            score = 0.0
            for kw, weight in topic["keywords"].items():
                if kw in norm_q:
                    score += weight
            if score > best_score:
                best_score = score
                best_match = topic

        # Threshold for relevance
        if best_match and best_score >= 1.5:
            return {
                "category": best_match["category"],
                "title": best_match["title"],
                "answer": best_match["content"],
                "recommendations": best_match.get("recommendations", []),
                "references": best_match.get("references", []),
                "matched_score": best_score,
            }

        # 3. Fallback General Assistance
        return self._generate_fallback(raw_query)

    def _diagnose_live_posture(self, telemetry: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyzes real-time kinematic telemetry from the vision model."""
        if not telemetry or not telemetry.get("trunk_angle_deg"):
            return {
                "category": "Diagnóstico en Vivo",
                "title": "Evaluación Postural en Tiempo Real",
                "answer": (
                    "**No hay datos biométricos activos en este instante.**\n\n"
                    "Asegúrate de que la cámara esté activa o se esté reproduciendo un video con una persona visible de cuerpo completo. "
                    "El motor MediaPipe detectará automáticamente 33 puntos clave y podré analizar tus ángulos articulares en milisegundos."
                ),
                "recommendations": [
                    "Selecciona 'Live: Optical Video Stream' o una demostración en el selector superior.",
                    "Ubícate a una distancia de 2 a 3 metros donde se vean cabeza, tronco, rodillas y pies.",
                    "Pregúntame nuevamente: '¿Cómo está mi postura ahora?'",
                ],
                "references": ["OSHA Ergonomics Guidelines", "MediaPipe 3D Kinematics Engine"],
            }

        trunk = float(telemetry.get("trunk_angle_deg", 0.0))
        knee_l = float(telemetry.get("left_knee_angle_deg", telemetry.get("knee_angle_deg", 0.0)))
        knee_r = float(telemetry.get("right_knee_angle_deg", telemetry.get("knee_angle_deg", 0.0)))
        active_knee = float(telemetry.get("knee_angle_deg", (knee_l + knee_r) / 2.0))
        neck = float(telemetry.get("neck_angle_deg", 0.0))
        elbow_l = float(telemetry.get("left_elbow_angle_deg", telemetry.get("elbow_angle_deg", 0.0)))
        elbow_r = float(telemetry.get("right_elbow_angle_deg", telemetry.get("elbow_angle_deg", 0.0)))
        sh_l = float(telemetry.get("left_shoulder_angle_deg", telemetry.get("shoulder_angle_deg", 0.0)))
        sh_r = float(telemetry.get("right_shoulder_angle_deg", telemetry.get("shoulder_angle_deg", 0.0)))
        torque = float(telemetry.get("l5s1_torque_nm", 0.0))
        comp = float(telemetry.get("compressive_load_n", 0.0))
        reba = int(telemetry.get("reba_score", 1))
        risk = telemetry.get("risk_level", "SAFE")
        pose_name = telemetry.get("pose_name", "Postura Detectada")
        pose_verdict = telemetry.get("pose_verdict", "Evaluación Normal")
        recommendation = telemetry.get("pose_recommendation", "")

        # Detailed Diagnostic Report
        lines = [
            f"### Diagnóstico Biomecánico en Vivo: **{pose_name}**",
            f"**Nivel de Riesgo Global:** `{risk}` | **Puntaje REBA:** `{reba}/15`",
            f"**Dictamen de Seguridad:** {pose_verdict}\n",
            "#### Desglose Articular Específico:",
            f"- **Columna / Tronco:** Inclinación actual de `{trunk:.1f}°` (Límite ergonómico seguro: `20.0°`). "
            + ("Exceso de flexión anterior; genera alto momento flector lumbar." if trunk > 25.0 else "Alineación vertical dentro de rango seguro."),
            f"- **Piernas / Rodillas:** Rodilla Izquierda `{knee_l:.0f}°` | Rodilla Derecha `{knee_r:.0f}°` (Objetivo sentadilla: `90°-100°`). "
            + ("Piernas excesivamente extendidas; no estás usando la musculatura del tren inferior para amortiguar el peso." if active_knee > 140 and trunk > 25.0 else "Buena flexión activa de rodillas."),
            f"- **Brazos y Codos:** Codo Izquierdo `{elbow_l:.0f}°` | Codo Derecho `{elbow_r:.0f}°`. "
            + ("Brazos muy extendidos; acércalos al cuerpo para reducir el brazo de palanca." if max(elbow_l, elbow_r) > 135 else "Codos en rango funcional adecuado."),
            f"- **Hombros / Elevación:** Hombro Izquierdo `{sh_l:.0f}°` | Hombro Derecho `{sh_r:.0f}°`. "
            + ("Alerta de sobrecarga del manguito rotador por elevación excesiva." if max(sh_l, sh_r) > 60.0 else "Hombros relajados en zona neutral."),
            f"- **Cinética Lumbar L5/S1:** Torque de `{torque:.1f} Nm` (Alerta: 150 Nm, Crítico: 250 Nm) con una fuerza compresiva discal de `{comp:,.0f} N` (Límite NIOSH: 3,400 N).\n",
        ]

        recs = []
        if trunk > 25.0:
            recs.append("Doble más las rodillas a 90° e incline menos la espalda. Mantenga el pecho abierto.")
        if max(elbow_l, elbow_r) > 130:
            recs.append("Pegue la carga al abdomen. Reducir la distancia horizontal en 10 cm reduce el torque a la mitad.")
        if max(sh_l, sh_r) > 60:
            recs.append("Baje la superficie de trabajo o use un escalón para evitar trabajar con los brazos sobre los hombros.")
        if recommendation:
            recs.append(recommendation)
        if not recs:
            recs.append("Excelente postura de trabajo. Mantén el ritmo y realiza pausas activas cada 45 minutos.")

        return {
            "category": "Diagnóstico en Vivo",
            "title": f"Análisis de Postura: {pose_name}",
            "answer": "\n".join(lines),
            "recommendations": recs,
            "references": [
                "Ecuación Biomecánica L5/S1 (Chaffin & Andersson)",
                "Norma ISO 11228-1 (Manejo Manual de Cargas)",
                "REBA (Rapid Entire Body Assessment - Hignett & McAtamney)",
            ],
            "live_metrics": {
                "trunk": trunk,
                "knees": f"{knee_l:.0f}° / {knee_r:.0f}°",
                "elbows": f"{elbow_l:.0f}° / {elbow_r:.0f}°",
                "torque_nm": torque,
                "reba": reba,
                "risk": risk,
            },
        }

    def _build_knowledge_base(self) -> List[Dict[str, Any]]:
        """Constructs an extensive, authoritative ergonomics knowledge repository."""
        return [
            # 1. Levantamiento de Cargas / Squat vs Stoop
            {
                "category": "Técnicas de Levantamiento",
                "title": "Técnica Correcta de Levantamiento Manual de Cargas (Squat Lift vs Stoop)",
                "keywords": {
                    "levantar": 2.0, "caja": 2.0, "carga": 2.0, "peso": 2.0, "squat": 2.5,
                    "stoop": 2.5, "sentadilla": 2.0, "levantamiento": 2.5, "bulto": 1.5,
                    "espalda recta": 1.5, "alzar": 1.5, "cargar": 1.5, "como levantar": 3.0,
                },
                "content": (
                    "### ¿Cómo levantar una carga pesada de forma segura?\n\n"
                    "El levantamiento incorrecto es la causa #1 de lumbalgias y hernias discales en la industria. "
                    "Se debe utilizar **siempre la técnica de levantamiento tipo sentadilla (Squat Lift)** y evitar a toda costa el levantamiento tipo **Stoop** (doblar solo la cintura con piernas rectas).\n\n"
                    "#### Los 6 Pasos Fundamentales del Levantamiento Seguro:\n"
                    "1. **Planifique el levantamiento:** Conozca el peso exacto, verifique el trayecto libre de obstáculos y asegúrese de tener buen agarre.\n"
                    "2. **Base de sustentación amplia:** Coloque los pies separados al ancho de hombros, con un pie ligeramente adelantado para mejorar la estabilidad sagital.\n"
                    "3. **Flexione las rodillas y caderas:** Descienda doblando las piernas (rodillas entre 90° y 110°), manteniendo la columna en sus curvaturas anatómicas neutras.\n"
                    "4. **Pegue la carga al cuerpo:** Mantenga el objeto lo más cercano posible al ombligo y abdomen. Cada centímetro de separación multiplica exponencialmente el torque en el disco L5/S1.\n"
                    "5. **Agarre firme y fuerza de piernas:** Use las palmas de las manos (agarre envolvente). Inicie la elevación empujando el suelo con los talones y cuádriceps, no tirando con la espalda baja.\n"
                    "6. **Prohibido girar el tronco con carga:** Nunca realice una torsión axial de columna durante la elevación. Gire pivotando con los pies paso a paso."
                ),
                "recommendations": [
                    "Límite máximo recomendado por NIOSH en condiciones ideales: 23 kg (51 lbs).",
                    "Para cargas > 25 kg o voluminosas, solicite ayuda para levantamiento en equipo o use ayudas mecánicas (transpaleta, carretilla).",
                    "Evite levantar objetos directamente desde el suelo; utilice tarimas o mesas elevadoras a nivel de cadera.",
                ],
                "references": ["OSHA 29 CFR 1910", "ISO 11228-1: Ergonomics - Manual handling", "NIOSH Lifting Equation Manual"],
            },

            # 2. Ángulos Articulares Seguros
            {
                "category": "Biomecánica Articular",
                "title": "Límites Angulares Seguros para Espalda, Rodillas, Brazos y Cuello",
                "keywords": {
                    "angulos": 2.5, "grados": 2.0, "limites": 2.0, "rodillas": 2.5,
                    "brazos": 2.0, "codos": 2.0, "hombros": 2.0, "cuello": 2.0,
                    "articulaciones": 1.5, "angulos seguros": 3.0, "flexion": 1.5,
                },
                "content": (
                    "### Rangos Angulares Biomecánicos Seguros según Normas Internacionales\n\n"
                    "Cada articulación humana tiene rangos funcionales óptimos. Salirse de estos rangos genera estrés tisular acumulativo:\n\n"
                    "#### 1. Columna Lumbar / Tronco (Inclinación Sagital)\n"
                    "- **0° a 20° (Zona Segura - Verde):** Curvatura neutra, mínima presión en discos L4-L5 y L5-S1.\n"
                    "- **20° a 60° (Zona de Precaución - Amarillo):** Fatiga muscular de erectores espinales. Se requiere soporte o flexión de piernas.\n"
                    "- **> 60° (Zona Crítica - Rojo):** Tensión máxima sobre ligamentos supraespinosos y compresión discal superior a 3,400 N.\n\n"
                    "#### 2. Articulación de Rodilla (Flexión)\n"
                    "- **180° a 140°:** Posición erguida o leve apoyo.\n"
                    "- **90° a 110° (Objetivo en Levantamiento):** Ángulo ideal para generar torque en cuádriceps y glúteos protegiendo la columna.\n"
                    "- **< 75° (Hiperflexión / Cuclillas profundas):** Peligro de pinzamiento meniscal y sobrecarga patelofemoral severa.\n\n"
                    "#### 3. Extremidades Superiores (Hombros y Codos)\n"
                    "- **Hombro:** Elevación < 20° (neutro). Elevación de 20° a 60° aceptable por periodos cortos. > 60° o trabajo sobre la cabeza (overhead) provoca pinzamiento subacromial y tendinitis de manguito rotador.\n"
                    "- **Codo:** Rango funcional óptimo entre 80° y 110°. Extensión completa (> 150°) al sostener peso multiplica el momento flector.\n\n"
                    "#### 4. Columna Cervical (Cuello)\n"
                    "- Flexión o extensión < 20°. Rotación axial < 15°. Giros bruscos o flexión continua > 30° causan contractura de trapecio y cefaleas tensionales."
                ),
                "recommendations": [
                    "Ajuste los puestos de trabajo para que el 80% de las tareas se realicen con los codos a 90° cerca del cuerpo.",
                    "Nunca mantenga las rodillas completamente bloqueadas (hiperextensión) durante periodos prolongados de pie.",
                ],
                "references": ["ISO 11226: Evaluation of static working postures", "REBA Scoring Criteria (Hignett & McAtamney 2000)"],
            },

            # 3. Metodología REBA y RULA
            {
                "category": "Normativas y Evaluación",
                "title": "Método REBA (Rapid Entire Body Assessment) y Niveles de Acción",
                "keywords": {
                    "reba": 3.0, "rula": 2.5, "evaluacion": 2.0, "score": 2.0,
                    "action level": 2.0, "nivel de accion": 2.5, "que es reba": 3.0,
                    "metodologia": 1.5, "metodo": 1.5,
                },
                "content": (
                    "### ¿Qué es el método REBA y cómo se interpreta?\n\n"
                    "**REBA (Rapid Entire Body Assessment)** es una de las herramientas ergonómicas observacionales más reconocidas a nivel mundial para evaluar el riesgo de trastornos músculo-esqueléticos de cuerpo entero en tareas industriales y de servicios.\n\n"
                    "#### Estructura de Puntuación REBA:\n"
                    "- **Grupo A (Tronco, Cuello y Piernas):** Evalúa la postura del eje central del cuerpo, sumando puntos por inclinación de tronco, torsión, flexión de cuello y soporte de piernas, más una adición por carga o fuerza aplicada.\n"
                    "- **Grupo B (Brazos, Antebrazos y Muñecas):** Evalúa las extremidades superiores sumando puntos por elevación de hombros, flexión de codos, desviación de muñecas y calidad del acoplamiento (agarre manual).\n"
                    "- **Puntaje Final REBA (Escala de 1 a 15):**\n"
                    "  - **1:** Nivel de Acción 0 — *Riesgo Inapreciable.* No es necesaria ninguna acción.\n"
                    "  - **2 - 3:** Nivel de Acción 1 — *Riesgo Bajo.* El cambio puede ser necesario, pero no urgente.\n"
                    "  - **4 - 7:** Nivel de Acción 2 — *Riesgo Medio.* Se requiere investigación e implementar cambios pronto.\n"
                    "  - **8 - 10:** Nivel de Acción 3 — *Riesgo Alto.* Se requiere investigación e intervención rápida.\n"
                    "  - **11 - 15:** Nivel de Acción 4 — *Riesgo Muy Alto / Crítico.* Se requiere intervención INMEDIATA."
                ),
                "recommendations": [
                    "Si tu tarea arroja un REBA >= 8, modifica de inmediato la altura de trabajo, aproxima la carga o divide el peso.",
                    "Un agarre deficiente (cajas sin asas) añade automáticamente +1 a +2 puntos al REBA.",
                ],
                "references": ["Hignett, S., & McAtamney, L. (2000). Rapid Entire Body Assessment (REBA). Applied Ergonomics, 31(2), 201-205."],
            },

            # 4. Ecuación NIOSH y Esfuerzo Lumbar L5/S1
            {
                "category": "Biomecánica de la Columna",
                "title": "Ecuación de Levantamiento NIOSH y Fuerzas Compresivas en Disco L5/S1",
                "keywords": {
                    "niosh": 3.0, "l5s1": 3.0, "l5": 2.5, "s1": 2.5, "torque": 2.5,
                    "compresion": 2.0, "newton": 1.5, "fuerza compresiva": 2.5,
                    "ecuacion niosh": 3.0, "disco": 2.0, "lumbar": 2.0,
                },
                "content": (
                    "### Compresión Discal L5/S1 y la Ecuación NIOSH\n\n"
                    "La articulación lumbosacra **L5/S1** soporta el mayor momento flector de toda la columna humana durante la manipulación de objetos.\n\n"
                    "#### Criterios de Riesgo Biomecánico NIOSH:\n"
                    "- **Límite de Advertencia de Compresión:** `3,400 N (~340 kgf)`. Por encima de este valor, microfracturas en las placas terminales vertebrales comienzan a aparecer en trabajadores susceptibles.\n"
                    "- **Límite de Carga Máxima Fisiológica (MPL):** `6,400 N`. Superar este umbral conlleva riesgo inminente de ruptura anular y extrusión del núcleo pulposo (hernia discal aguda).\n"
                    "- **Torque Lumbar L5/S1:**\n"
                    "  - `< 150 Nm:` Nivel Seguro.\n"
                    "  - `150 - 250 Nm:` Zona de Alerta (requiere optimización biomecánica).\n"
                    "  - `> 250 Nm:` Crítico (estrés lesivo inmediato).\n\n"
                    "#### La Ecuación de Levantamiento NIOSH (RWL):\n"
                    "`RWL = LC (23 kg) × HM × VM × DM × AM × FM × CM`\n"
                    "- **HM (Factor Distancia Horizontal):** Es el factor que más castiga. Pasar de 25 cm a 50 cm de distancia de la carga reduce la capacidad de carga a la MITAD.\n"
                    "- **AM (Factor Asimetría):** Cada grado de torsión reduce la capacidad de carga en un 0.32%."
                ),
                "recommendations": [
                    "Mantén la carga siempre a menos de 25 cm del centro del cuerpo para maximizar el factor HM.",
                    "Diseñe el origen del levantamiento entre 75 cm y 100 cm del suelo (nivel nudillos) para maximizar el factor vertical VM.",
                ],
                "references": ["Waters, T. R., et al. (1993). Revised NIOSH equation for the design and evaluation of manual lifting tasks."],
            },

            # 5. Ergonomía de Oficina / Escritorio
            {
                "category": "Ergonomía de Oficina",
                "title": "Ergonomía para Puestos con Pantallas (VDT / Oficina / Teletrabajo)",
                "keywords": {
                    "oficina": 2.5, "escritorio": 2.5, "computador": 2.0, "pantalla": 2.0,
                    "monitor": 2.5, "silla": 2.5, "sentado": 2.0, "mouse": 1.5,
                    "teclado": 1.5, "teletrabajo": 1.5, "90 90 90": 3.0, "vista": 1.5,
                },
                "content": (
                    "### Ergonomía de Puesto de Trabajo con Pantallas y Computador\n\n"
                    "El trabajo sedentario prolongado sin ajuste ergonómico genera cervicalgias, túnel carpiano y síndrome cruzado superior.\n\n"
                    "#### La Regla Ergonómica del 90-90-90:\n"
                    "1. **Codos a 90° - 100°:** Brazos descansando sobre los apoyabrazos o el escritorio con hombros totalmente relajados. Muñecas neutras, sin flexionar hacia arriba ni hacia abajo.\n"
                    "2. **Caderas a 90° - 100°:** La pelvis debe estar colocada hasta el fondo del asiento, con el respaldo brindando apoyo firme a la curva lordótica lumbar.\n"
                    "3. **Rodillas a 90°:** Espacio de 2 a 3 dedos entre el borde delantero del asiento y el hueco poplíteo (detrás de la rodilla) para no comprimir la circulación sanguínea.\n"
                    "4. **Pies firmemente apoyados:** Completamente planos sobre el suelo. Si las piernas quedan colgando, use un reposapiés inclinado de 10° a 15°.\n\n"
                    "#### Ajuste del Monitor y Visión:\n"
                    "- **Altura de la pantalla:** La línea superior del monitor debe coincidir con la altura horizontal de tus ojos.\n"
                    "- **Distancia de la pantalla:** A una distancia equivalente a la longitud de tu brazo extendido (50 a 70 cm).\n"
                    "- **Regla 20-20-20 para fatiga visual:** Cada 20 minutos, enfoca la vista en un objeto situado a 20 pies (~6 metros) durante al menos 20 segundos."
                ),
                "recommendations": [
                    "Evite usar la laptop apoyada en el regazo o directamente plana sobre la mesa; use soporte elevador con teclado y mouse externos.",
                    "Alterne entre trabajar sentado y de pie (escritorio sit-stand) en bloques de 45 min sentado / 15 min de pie.",
                ],
                "references": ["OSHA Computer Workstations eTool", "ISO 9241-5: Workstation layout and postural requirements"],
            },

            # 6. Pausas Activas y Prevención de Lesiones
            {
                "category": "Pausas Activas y Salud",
                "title": "Pausas Activas, Estiramientos y Prevención de Trastornos Músculo-Esqueléticos",
                "keywords": {
                    "pausa": 2.5, "pausas activas": 3.0, "estiramiento": 2.5, "estirar": 2.0,
                    "ejercicio": 2.0, "dolor": 2.0, "lumbalgia": 2.5, "tunel carpiano": 2.5,
                    "carpiano": 2.0, "tendinitis": 2.0, "rutina": 1.5, "cansancio": 1.5,
                },
                "content": (
                    "### Guía de Pausas Activas y Prevención de Lesiones Laborales\n\n"
                    "Las **micro-pausas activas de 5 minutos cada 2 horas** restauran el flujo de oxígeno a los tejidos, eliminan el ácido láctico y reducen hasta un 65% la incidencia de bajas laborales por dolor de espalda.\n\n"
                    "#### Rutina de 4 Ejercicios Clave:\n"
                    "1. **Extensión Lumbar de Pie (Método McKenzie):**\n"
                    "   - *Cómo:* De pie, manos en la cintura, incline suavemente el tronco hacia atrás manteniendo rodillas rectas durante 5 segundos. Repita 5 veces.\n"
                    "   - *Beneficio:* Desplaza el núcleo pulposo discal hacia adelante, aliviando la compresión posterior acumulada por estar sentado o inclinado.\n"
                    "2. **Liberación Cervical y Trapecio:**\n"
                    "   - *Cómo:* Lleve la oreja derecha hacia el hombro derecho con ayuda suave de la mano diestra por 15 segundos. Repita al lado izquierdo. Evite rotaciones violentas.\n"
                    "3. **Deslizamiento Tendinoso para Muñecas (Anti Túnel Carpiano):**\n"
                    "   - *Cómo:* Extienda el brazo al frente con la palma hacia arriba; con la otra mano lleve suavemente los dedos hacia abajo. Sostenga 15 segundos.\n"
                    "4. **Activación de Cadera y Glúteos:**\n"
                    "   - *Cómo:* De pie, contraiga glúteos firmemente durante 10 segundos para despertar la musculatura estabilizadora tras periodos sedentarios."
                ),
                "recommendations": [
                    "No espere a sentir dolor para estirar; las pausas activas son preventivas, no paliativas.",
                    "Beba al menos 2 vasos de agua durante la jornada; la deshidratación debilita la capacidad hidrostática de amortiguación discal.",
                ],
                "references": ["NIOSH Elements of Ergonomics Programs", "CDC Workplace Health Promotion Guidelines"],
            },
        ]

    def _generate_fallback(self, raw_query: str) -> Dict[str, Any]:
        """Provides a helpful guidance response when a query doesn't match a specific topic."""
        return {
            "category": "Asistente General de Ergonomía",
            "title": "Centro de Conocimiento Ergonómico OSHA & Biomecánica",
            "answer": (
                f"Entiendo tu consulta sobre *\"{raw_query}\"*. "
                "Como especialista en ergonomía industrial y biomecánica computacional, puedo asistirte en temas clave como:\n\n"
                "- **Diagnóstico de tu postura en vivo:** Pregúntame *'¿Cómo está mi postura ahora?'* y analizaré tus ángulos de articulaciones en tiempo real.\n"
                "- **Técnicas seguras de levantamiento:** Squat vs Stoop, manejo de pesos y prevención de hernias discales.\n"
                "- **Límites articulares seguros:** Ángulos ideales para rodillas (90°-100°), inclinación lumbar (< 20°) y elevación de brazos.\n"
                "- **Cálculos y normativas:** Metodología REBA, Ecuación NIOSH de levantamiento y torque L5/S1.\n"
                "- **Ergonomía de oficina y teletrabajo:** Regla 90-90-90, altura de pantalla y pausas activas."
            ),
            "recommendations": [
                "Intenta preguntar: '¿Cómo levantar una carga pesada correctamente?'",
                "Intenta preguntar: '¿Cuáles son los ángulos seguros para rodillas y espalda?'",
                "Intenta preguntar: '¿Qué es el score REBA y qué significan los niveles de riesgo?'",
                "Intenta preguntar: '¿Cómo debo ajustar mi silla y monitor de computadora?'",
            ],
            "references": ["OSHA Safety & Health Regulations", "ISO 11228-1: Ergonomics Standards"],
        }
