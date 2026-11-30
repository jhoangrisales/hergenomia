/**
 * OSHA Ergonomics Suite - Stretch Break Timer & Animated Exercise Guide
 * Fires a 2-hour countdown; on expiry shows a full-screen animated mannequin
 * performing a guided full-body stretching routine with voice narration.
 */

import { speak, cancelSpeech } from './voice_engine.js';

// ---------------------------------------------------------------------------
// Stretching exercise catalogue
// Each entry drives the stick-figure animator and the voice narration.
// ---------------------------------------------------------------------------
const STRETCH_EXERCISES = [
  {
    id: 'neck_tilt',
    name: 'Flexión Lateral de Cuello',
    duration_s: 15,
    reps: '5 repeticiones cada lado',
    instruction: 'Inclina la cabeza lentamente hacia el hombro derecho, mantén 3 segundos. Repite al lado izquierdo.',
    area: 'Cuello y trapecios',
    pose: 'neck_tilt',
  },
  {
    id: 'shoulder_roll',
    name: 'Rotación de Hombros',
    duration_s: 12,
    reps: '10 círculos hacia adelante y 10 hacia atrás',
    instruction: 'Gira los hombros hacia adelante en círculos amplios. Luego invierte el sentido.',
    area: 'Hombros y manguito rotador',
    pose: 'shoulder_roll',
  },
  {
    id: 'chest_open',
    name: 'Apertura de Pecho',
    duration_s: 15,
    reps: 'Mantener 10 segundos, 3 veces',
    instruction: 'Lleva los codos hacia atrás abriendo el pecho. Mantén la columna erguida.',
    area: 'Pectorales y columna torácica',
    pose: 'chest_open',
  },
  {
    id: 'trunk_rotation',
    name: 'Rotación de Tronco',
    duration_s: 15,
    reps: '8 giros cada lado',
    instruction: 'Sentado, gira el torso despacio hacia la derecha apoyando la mano en la rodilla. Repite al otro lado.',
    area: 'Columna lumbar y oblicuos',
    pose: 'trunk_rotation',
  },
  {
    id: 'lateral_bend',
    name: 'Flexión Lateral de Tronco',
    duration_s: 15,
    reps: 'Mantener 8 segundos, 3 veces cada lado',
    instruction: 'De pie, levanta un brazo y dóblate lateralmente. Siente el estiramiento en el costado.',
    area: 'Cuadrado lumbar y oblicuos',
    pose: 'lateral_bend',
  },
  {
    id: 'hip_hinge',
    name: 'Bisagra de Cadera (Estiramiento Lumbar)',
    duration_s: 15,
    reps: 'Mantener 10 segundos, 3 veces',
    instruction: 'De pie, lleva las caderas hacia atrás doblando levemente las rodillas. Deja caer el torso suavemente.',
    area: 'Cadena posterior y lumbar',
    pose: 'hip_hinge',
  },
  {
    id: 'quad_stretch',
    name: 'Estiramiento de Cuádriceps',
    duration_s: 15,
    reps: 'Mantener 15 segundos, 2 veces cada pierna',
    instruction: 'De pie, dobla una rodilla llevando el talón al glúteo. Mantén el equilibrio sujetando una silla si es necesario.',
    area: 'Cuádriceps y rodilla',
    pose: 'quad_stretch',
  },
  {
    id: 'calf_stretch',
    name: 'Estiramiento de Pantorrillas',
    duration_s: 15,
    reps: 'Mantener 15 segundos cada pierna',
    instruction: 'Apoya las manos en la pared. Lleva una pierna hacia atrás estirando el talón hacia el suelo.',
    area: 'Gastrocnemio y sóleo',
    pose: 'calf_stretch',
  },
  {
    id: 'wrist_flex',
    name: 'Estiramiento de Muñecas',
    duration_s: 12,
    reps: '10 segundos en extensión y 10 en flexión',
    instruction: 'Extiende un brazo. Con la otra mano, lleva los dedos hacia arriba y luego hacia abajo.',
    area: 'Muñecas y antebrazos',
    pose: 'wrist_flex',
  },
  {
    id: 'standing_tall',
    name: 'Postura Erguida Final',
    duration_s: 10,
    reps: 'Respiracion profunda 3 veces',
    instruction: 'De pie, pies al ancho de hombros. Inhala profundo, estira toda la columna hacia arriba. Exhala lentamente.',
    area: 'Cuerpo completo - Relajacion',
    pose: 'standing_tall',
  },
];

// ---------------------------------------------------------------------------
// Chibi 3D Character Renderer - Styled after user reference image
// (Bald dome, retro thick glasses, glossy eyes, combed grey beard & mustache,
//  crimson button-up shirt, antique buckle, open grey wool overcoat, cuffed denim,
//  and rich brown moc-toe leather work boots)
// ---------------------------------------------------------------------------

/** Color palette calibrated to the reference character */
const CHIBI_CLR = {
  bgCenter:      '#262B36',
  bgOuter:       '#0B0D13',
  skinHighlight: '#FFE4D6',
  skinLight:     '#F8BFA1',
  skinBase:      '#E5A17F',
  skinDark:      '#C37852',
  skinDeep:      '#995133',
  glasses:       '#111317',
  glassesSheen:  'rgba(255,255,255,0.12)',
  hairLight:     '#F8FAFC',
  hairBase:      '#D8DCE3',
  hairDark:      '#9BA3AF',
  hairDeep:      '#64748B',
  shirtLight:    '#DC2626',
  shirtBase:     '#B91C1C',
  shirtDark:     '#7F1D1D',
  shirtDeep:     '#450A0A',
  coatLight:     '#828A9A',
  coatBase:      '#636B7C',
  coatDark:      '#474E5D',
  coatDeep:      '#2F3440',
  pantsLight:    '#2E3644',
  pantsBase:     '#1E2430',
  pantsDark:     '#12161E',
  cuffLight:     '#B0B7C4',
  cuffBase:      '#788091',
  bootLight:     '#B45309',
  bootBase:      '#8C420D',
  bootDark:      '#562304',
  bootSole:      '#181513',
  goldStitch:    '#D97706',
  accent:        '#38BDF8',
};

const CLR = CHIBI_CLR;

// ---------------------------------------------------------------------------
// Low-level drawing functions for the Chibi Character
// ---------------------------------------------------------------------------

/**
 * Draw denim trousers with gold stitching and rolled-up turn-up cuffs.
 */
function drawTrousers(ctx, hip, knee, ankle, isRight) {
  ctx.save();

  const legGrad = ctx.createLinearGradient(hip[0] - 16, hip[1], hip[0] + 16, ankle[1]);
  legGrad.addColorStop(0,    CHIBI_CLR.pantsLight);
  legGrad.addColorStop(0.35, CHIBI_CLR.pantsBase);
  legGrad.addColorStop(1,    CHIBI_CLR.pantsDark);

  // Pant leg tube with solid chibi volume
  ctx.fillStyle = legGrad;
  ctx.beginPath();
  ctx.moveTo(hip[0] - 15, hip[1]);
  ctx.lineTo(hip[0] + 15, hip[1]);
  ctx.lineTo(knee[0] + 13.5, knee[1]);
  ctx.lineTo(ankle[0] + 13.5, ankle[1] - 4);
  ctx.lineTo(ankle[0] - 13.5, ankle[1] - 4);
  ctx.lineTo(knee[0] - 13.5, knee[1]);
  ctx.closePath();
  ctx.fill();

  // Crotch / Pelvis bridge
  ctx.beginPath();
  ctx.arc(isRight ? hip[0] - 16 : hip[0] + 16, hip[1] + 6, 13, 0, Math.PI);
  ctx.fill();

  // Inseam depth shadow
  ctx.fillStyle = 'rgba(0,0,0,0.35)';
  ctx.beginPath();
  ctx.rect(isRight ? hip[0] - 16 : hip[0] + 13, hip[1] + 4, 3, (ankle[1] - hip[1]) * 0.7);
  ctx.fill();

  // Orange/gold denim contrast stitching on fly
  ctx.strokeStyle = 'rgba(217, 119, 6, 0.45)';
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(isRight ? hip[0] - 12 : hip[0] + 12, hip[1] + 2);
  ctx.lineTo(isRight ? hip[0] - 5 : hip[0] + 5, hip[1] + 18);
  ctx.stroke();

  // Soft vertical denim highlight
  ctx.strokeStyle = 'rgba(255,255,255,0.07)';
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(hip[0], hip[1] + 10);
  ctx.lineTo(ankle[0], ankle[1] - 6);
  ctx.stroke();

  // Thick Rolled-Up Cuff (Turn-up hem at ankle)
  ctx.translate(ankle[0], ankle[1] - 3);
  const cuffGrad = ctx.createLinearGradient(-15, 0, 15, 0);
  cuffGrad.addColorStop(0,   CHIBI_CLR.cuffBase);
  cuffGrad.addColorStop(0.5, CHIBI_CLR.cuffLight);
  cuffGrad.addColorStop(1,   CHIBI_CLR.cuffBase);
  ctx.fillStyle = cuffGrad;
  ctx.shadowColor = 'rgba(0,0,0,0.55)';
  ctx.shadowBlur = 5;
  ctx.beginPath();
  ctx.roundRect(-15, -9, 30, 11, 4);
  ctx.fill();

  // Cuff heathered texture line
  ctx.strokeStyle = 'rgba(0,0,0,0.3)';
  ctx.lineWidth = 1.1;
  ctx.beginPath();
  ctx.moveTo(-14, -3.5);
  ctx.lineTo(14, -3.5);
  ctx.stroke();

  ctx.restore();
}

/**
 * Draw chunky moc-toe brown leather boots with lug soles and laces.
 */
function drawBoots(ctx, ax, ay, isRight) {
  ctx.save();
  ctx.translate(ax, ay + 2);

  const dir = isRight ? 1 : -1;

  // Contact shadow under boot
  ctx.shadowColor = 'rgba(0,0,0,0.6)';
  ctx.shadowBlur = 8;
  ctx.shadowOffsetY = 4;

  // Chunky Boot Body
  const bootGrad = ctx.createLinearGradient(-10 * dir, 0, 15 * dir, 24);
  bootGrad.addColorStop(0,   CHIBI_CLR.bootLight);
  bootGrad.addColorStop(0.3, CHIBI_CLR.bootBase);
  bootGrad.addColorStop(0.7, '#78350F');
  bootGrad.addColorStop(1,   CHIBI_CLR.bootDark);

  ctx.beginPath();
  ctx.moveTo(-11 * dir, 0);
  ctx.lineTo(12 * dir, 0);
  ctx.lineTo(16 * dir, 10);
  ctx.bezierCurveTo(22 * dir, 14, 23 * dir, 21, 17 * dir, 23); // rounded moc toe
  ctx.lineTo(-13 * dir, 23); // heel
  ctx.bezierCurveTo(-15 * dir, 20, -14 * dir, 10, -11 * dir, 0);
  ctx.closePath();
  ctx.fillStyle = bootGrad;
  ctx.fill();

  // Thick Dark Lug Sole & Heel
  ctx.fillStyle = CHIBI_CLR.bootSole;
  ctx.beginPath();
  ctx.roundRect(-15 * dir, 21, 35 * dir, 4.8, [0, 0, 2.5, 2.5]);
  ctx.fill();
  ctx.beginPath();
  ctx.roundRect(-14 * dir, 24, 11 * dir, 2.8, [0, 0, 1.5, 1.5]);
  ctx.fill();

  // Moc Toe U-Seam stitch (tan accent curve)
  ctx.strokeStyle = 'rgba(254, 215, 170, 0.45)';
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.arc(8 * dir, 16, 7.5, -0.6, Math.PI * 0.75, false);
  ctx.stroke();

  // Cross Laces on Vamp
  ctx.strokeStyle = '#271202';
  ctx.lineWidth = 1.6;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(-3 * dir, 5);  ctx.lineTo(6 * dir, 7);
  ctx.moveTo(6 * dir, 5);   ctx.lineTo(-3 * dir, 7);
  ctx.moveTo(-3 * dir, 9);  ctx.lineTo(6 * dir, 11);
  ctx.moveTo(6 * dir, 9);   ctx.lineTo(-3 * dir, 11);
  ctx.moveTo(-3 * dir, 13); ctx.lineTo(6 * dir, 15);
  ctx.stroke();

  // Leather toe highlight
  ctx.strokeStyle = 'rgba(255,255,255,0.2)';
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.arc(10 * dir, 17, 5, -0.4, Math.PI * 0.6);
  ctx.stroke();

  ctx.restore();
}

/**
 * Draw coat sleeves, sleeve cuffs, and rounded hands.
 */
function drawCoatArm(ctx, sh, elb, wrist, isRight) {
  ctx.save();

  // Continuous natural coat sleeve
  const armGrad = ctx.createLinearGradient(sh[0], sh[1], wrist[0], wrist[1]);
  armGrad.addColorStop(0,   CHIBI_CLR.coatLight);
  armGrad.addColorStop(0.5, CHIBI_CLR.coatBase);
  armGrad.addColorStop(1,   CHIBI_CLR.coatDark);

  const dx1 = elb[0] - sh[0];
  const dy1 = elb[1] - sh[1];
  const len1 = Math.sqrt(dx1 * dx1 + dy1 * dy1) || 1;
  const nx1 = -dy1 / len1;
  const ny1 =  dx1 / len1;

  const dx2 = wrist[0] - elb[0];
  const dy2 = wrist[1] - elb[1];
  const len2 = Math.sqrt(dx2 * dx2 + dy2 * dy2) || 1;
  const nx2 = -dy2 / len2;
  const ny2 =  dx2 / len2;

  ctx.fillStyle = armGrad;
  ctx.shadowColor = 'rgba(0,0,0,0.35)';
  ctx.shadowBlur = 6;

  // Sleeve geometry
  ctx.beginPath();
  ctx.moveTo(sh[0] + nx1 * 12, sh[1] + ny1 * 12);
  ctx.lineTo(elb[0] + nx1 * 11, elb[1] + ny1 * 11);
  ctx.lineTo(wrist[0] + nx2 * 9.5, wrist[1] + ny2 * 9.5);
  ctx.lineTo(wrist[0] - nx2 * 9.5, wrist[1] - ny2 * 9.5);
  ctx.lineTo(elb[0] - nx1 * 11, elb[1] - ny1 * 11);
  ctx.lineTo(sh[0] - nx1 * 12, sh[1] - ny1 * 12);
  ctx.closePath();
  ctx.fill();

  // Shoulder blend
  ctx.beginPath();
  ctx.arc(sh[0], sh[1], 11, 0, Math.PI * 2);
  ctx.fill();

  // Elbow fold lines
  ctx.strokeStyle = 'rgba(0,0,0,0.25)';
  ctx.lineWidth = 1.3;
  ctx.beginPath();
  ctx.moveTo(elb[0] - nx1 * 7, elb[1] - ny1 * 7);
  ctx.lineTo(elb[0] + nx1 * 3, elb[1] + ny1 * 3);
  ctx.stroke();

  // Wide Sleeve Cuff
  ctx.translate(wrist[0], wrist[1]);
  const rot = Math.atan2(wrist[1] - elb[1], wrist[0] - elb[0]);
  ctx.rotate(rot);

  ctx.fillStyle = CHIBI_CLR.coatLight;
  ctx.shadowBlur = 3;
  ctx.beginPath();
  ctx.roundRect(-4, -11, 8, 22, 3.5);
  ctx.fill();

  // Rounded peach hand
  const handGrad = ctx.createRadialGradient(3, 0, 1, 5, 0, 8);
  handGrad.addColorStop(0,   CHIBI_CLR.skinLight);
  handGrad.addColorStop(0.65,CHIBI_CLR.skinBase);
  handGrad.addColorStop(1,   CHIBI_CLR.skinDark);
  ctx.fillStyle = handGrad;
  ctx.beginPath();
  ctx.ellipse(8, 0, 8.5, 7, 0, 0, Math.PI * 2);
  ctx.fill();

  // Knuckle indent
  ctx.strokeStyle = CHIBI_CLR.skinDark;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(7, 2, 3, 0, Math.PI * 0.8);
  ctx.stroke();

  ctx.restore();
}

/**
 * Draw torso: Crimson button-up shirt + Antique bronze buckle + Open grey wool overcoat.
 */
function drawBodyAndCoat(ctx, lsh, rsh, lhp, rhp) {
  const midX = (lsh[0] + rsh[0]) / 2;
  const shY  = (lsh[1] + rsh[1]) / 2;
  const hpY  = (lhp[1] + rhp[1]) / 2;
  const coatBottomY = hpY + 28;

  ctx.save();

  // --- 1. Inner Red Dress Shirt ---
  const shirtGrad = ctx.createLinearGradient(midX - 22, shY, midX + 22, shY);
  shirtGrad.addColorStop(0,    CHIBI_CLR.shirtDeep);
  shirtGrad.addColorStop(0.25, CHIBI_CLR.shirtBase);
  shirtGrad.addColorStop(0.5,  CHIBI_CLR.shirtLight);
  shirtGrad.addColorStop(0.75, CHIBI_CLR.shirtBase);
  shirtGrad.addColorStop(1,    CHIBI_CLR.shirtDeep);

  ctx.beginPath();
  ctx.moveTo(midX - 22, shY - 14);
  ctx.lineTo(midX + 22, shY - 14);
  ctx.lineTo(midX + 20, hpY);
  ctx.lineTo(midX - 20, hpY);
  ctx.closePath();
  ctx.fillStyle = shirtGrad;
  ctx.fill();

  // Collar points
  ctx.fillStyle = CHIBI_CLR.shirtLight;
  ctx.beginPath();
  ctx.moveTo(midX - 18, shY - 12);
  ctx.lineTo(midX - 5,  shY - 1);
  ctx.lineTo(midX - 20, shY + 2);
  ctx.closePath();
  ctx.fill();

  ctx.beginPath();
  ctx.moveTo(midX + 18, shY - 12);
  ctx.lineTo(midX + 5,  shY - 1);
  ctx.lineTo(midX + 20, shY + 2);
  ctx.closePath();
  ctx.fill();

  // Center button placket
  ctx.strokeStyle = CHIBI_CLR.shirtDark;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(midX, shY - 8);
  ctx.lineTo(midX, hpY - 6);
  ctx.stroke();

  // Shirt buttons
  ctx.fillStyle = '#450A0A';
  for (let by = shY + 4; by < hpY - 8; by += 14) {
    ctx.beginPath();
    ctx.arc(midX, by, 1.8, 0, Math.PI * 2);
    ctx.fill();
  }

  // --- 2. Leather Belt & Buckle ---
  const beltY = hpY - 7;
  ctx.fillStyle = '#1A1816';
  ctx.fillRect(midX - 20, beltY, 40, 8);

  ctx.strokeStyle = '#D97706';
  ctx.lineWidth = 2.2;
  ctx.strokeRect(midX - 8, beltY - 1, 16, 10);
  ctx.fillStyle = '#92400E';
  ctx.fillRect(midX - 1, beltY + 1, 2, 6);

  // --- 3. Open Grey Wool Overcoat with Lapels ---
  // Left coat panel
  const coatGradL = ctx.createLinearGradient(lsh[0] - 14, shY - 6, midX - 8, coatBottomY);
  coatGradL.addColorStop(0,   CHIBI_CLR.coatLight);
  coatGradL.addColorStop(0.3, CHIBI_CLR.coatBase);
  coatGradL.addColorStop(0.8, CHIBI_CLR.coatDark);
  coatGradL.addColorStop(1,   CHIBI_CLR.coatDeep);

  ctx.shadowColor = 'rgba(0,0,0,0.5)';
  ctx.shadowBlur = 8;

  ctx.beginPath();
  ctx.moveTo(lsh[0] - 14, shY);
  ctx.quadraticCurveTo(lsh[0] - 4, shY - 8, midX - 14, shY - 6);
  ctx.lineTo(midX - 24, shY + 12);
  ctx.lineTo(midX - 18, shY + 18);
  ctx.lineTo(midX - 24, shY + 24);
  ctx.lineTo(midX - 14, shY + 36);
  ctx.lineTo(midX - 12, coatBottomY);
  ctx.lineTo(lsh[0] - 13, coatBottomY - 2);
  ctx.quadraticCurveTo(lsh[0] - 14, shY + 20, lsh[0] - 14, shY);
  ctx.closePath();
  ctx.fillStyle = coatGradL;
  ctx.fill();

  // Right coat panel
  const coatGradR = ctx.createLinearGradient(rsh[0] + 14, shY - 6, midX + 8, coatBottomY);
  coatGradR.addColorStop(0,   CHIBI_CLR.coatLight);
  coatGradR.addColorStop(0.3, CHIBI_CLR.coatBase);
  coatGradR.addColorStop(0.8, CHIBI_CLR.coatDark);
  coatGradR.addColorStop(1,   CHIBI_CLR.coatDeep);

  ctx.beginPath();
  ctx.moveTo(rsh[0] + 14, shY);
  ctx.quadraticCurveTo(rsh[0] + 4, shY - 8, midX + 14, shY - 6);
  ctx.lineTo(midX + 24, shY + 12);
  ctx.lineTo(midX + 18, shY + 18);
  ctx.lineTo(midX + 24, shY + 24);
  ctx.lineTo(midX + 14, shY + 36);
  ctx.lineTo(midX + 12, coatBottomY);
  ctx.lineTo(rsh[0] + 13, coatBottomY - 2);
  ctx.quadraticCurveTo(rsh[0] + 14, shY + 20, rsh[0] + 14, shY);
  ctx.closePath();
  ctx.fillStyle = coatGradR;
  ctx.fill();

  ctx.shadowBlur = 0;

  // Chest pocket welt
  ctx.strokeStyle = '#2F3440';
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(rsh[0] - 4, shY + 18);
  ctx.lineTo(rsh[0] - 18, shY + 18);
  ctx.stroke();

  // Double-breasted buttons
  const buttonYs = [shY + 36, shY + 54, shY + 72];
  buttonYs.forEach(by => {
    ctx.fillStyle = '#18181B';
    ctx.beginPath();
    ctx.arc(midX - 18, by, 3, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#52525B';
    ctx.lineWidth = 0.8;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(midX + 18, by, 3, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  });

  // Coat side pockets
  ctx.strokeStyle = 'rgba(0,0,0,0.35)';
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(lsh[0] - 4, hpY + 4);
  ctx.lineTo(lsh[0] + 10, hpY + 7);
  ctx.moveTo(rsh[0] + 4, hpY + 4);
  ctx.lineTo(rsh[0] - 10, hpY + 7);
  ctx.stroke();

  ctx.restore();
}

/**
 * Draw head: Bald dome, ears, thick black glasses, glossy eyes, combed grey beard & mustache.
 */
function drawChibiHead(ctx, hx, hy, tilt = 0) {
  ctx.save();
  ctx.translate(hx, hy);
  ctx.rotate(tilt);

  const HR_X = 34;
  const HR_Y = 36;

  // 1. Ears
  for (const side of [-1, 1]) {
    const earX = side * (HR_X + 2);
    const earY = 2;
    const earGrad = ctx.createRadialGradient(earX, earY, 1, earX, earY, 9);
    earGrad.addColorStop(0,   CHIBI_CLR.skinHighlight);
    earGrad.addColorStop(0.6, CHIBI_CLR.skinBase);
    earGrad.addColorStop(1,   CHIBI_CLR.skinDark);
    ctx.fillStyle = earGrad;
    ctx.beginPath();
    ctx.ellipse(earX, earY, 6.5, 8.5, side * 0.15, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = CHIBI_CLR.skinDark;
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    ctx.arc(earX, earY, 3.8, side > 0 ? Math.PI * 0.5 : -Math.PI * 0.5, side > 0 ? -Math.PI * 0.5 : Math.PI * 0.5);
    ctx.stroke();
  }

  // 2. Cranium (Bald dome)
  const craniumGrad = ctx.createRadialGradient(0, -16, 2, 0, -4, HR_Y * 1.15);
  craniumGrad.addColorStop(0,    CHIBI_CLR.skinHighlight);
  craniumGrad.addColorStop(0.35, CHIBI_CLR.skinLight);
  craniumGrad.addColorStop(0.7,  CHIBI_CLR.skinBase);
  craniumGrad.addColorStop(1,    CHIBI_CLR.skinDark);

  ctx.shadowColor = 'rgba(0,0,0,0.4)';
  ctx.shadowBlur = 12;
  ctx.beginPath();
  ctx.ellipse(0, -2, HR_X, HR_Y, 0, 0, Math.PI * 2);
  ctx.fillStyle = craniumGrad;
  ctx.fill();
  ctx.shadowBlur = 0;

  // Specular dome highlight
  const specGrad = ctx.createRadialGradient(0, -20, 0, 0, -20, 22);
  specGrad.addColorStop(0,   'rgba(255,255,255,0.4)');
  specGrad.addColorStop(0.5, 'rgba(255,255,255,0.1)');
  specGrad.addColorStop(1,   'rgba(255,255,255,0)');
  ctx.fillStyle = specGrad;
  ctx.beginPath();
  ctx.ellipse(0, -20, 20, 10, 0, 0, Math.PI * 2);
  ctx.fill();

  // Grey hair fringe behind ears
  ctx.fillStyle = CHIBI_CLR.hairBase;
  for (const side of [-1, 1]) {
    ctx.beginPath();
    ctx.arc(side * (HR_X - 1), 3, 7, side > 0 ? -Math.PI * 0.3 : Math.PI * 0.7, side > 0 ? Math.PI * 0.5 : Math.PI * 1.3);
    ctx.fill();
  }

  // 3. Cheeks soft blush
  for (const side of [-1, 1]) {
    const blush = ctx.createRadialGradient(side * 18, 5, 0, side * 18, 5, 9);
    blush.addColorStop(0,   'rgba(244,114,182,0.24)');
    blush.addColorStop(1,   'rgba(244,114,182,0)');
    ctx.fillStyle = blush;
    ctx.beginPath();
    ctx.arc(side * 18, 5, 9, 0, Math.PI * 2);
    ctx.fill();
  }

  // 4. Bushy Grey Eyebrows
  ctx.shadowColor = 'rgba(0,0,0,0.25)';
  ctx.shadowBlur = 3;
  ctx.lineWidth = 3.8;
  ctx.lineCap = 'round';
  ctx.strokeStyle = CHIBI_CLR.hairLight;

  ctx.beginPath();
  ctx.moveTo(-24, -15);
  ctx.quadraticCurveTo(-14, -20, -5, -15);
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(5, -15);
  ctx.quadraticCurveTo(14, -20, 24, -15);
  ctx.stroke();
  ctx.shadowBlur = 0;

  // 5. Glossy Eyes
  for (const side of [-1, 1]) {
    const eyeX = side * 14;
    const eyeY = -4;

    const pupilGrad = ctx.createRadialGradient(eyeX - 1, eyeY - 1, 0, eyeX, eyeY, 8.5);
    pupilGrad.addColorStop(0,   '#1E293B');
    pupilGrad.addColorStop(0.55,'#0F172A');
    pupilGrad.addColorStop(1,   '#020617');

    ctx.beginPath();
    ctx.arc(eyeX, eyeY, 7.8, 0, Math.PI * 2);
    ctx.fillStyle = pupilGrad;
    ctx.fill();

    // Catchlights
    ctx.beginPath();
    ctx.arc(eyeX - 2.5, eyeY - 2.8, 2.6, 0, Math.PI * 2);
    ctx.fillStyle = '#FFFFFF';
    ctx.fill();

    ctx.beginPath();
    ctx.arc(eyeX + 2.6, eyeY + 2.2, 1.3, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,255,255,0.8)';
    ctx.fill();
  }

  // 6. Retro Black Glasses
  ctx.save();
  ctx.strokeStyle = CHIBI_CLR.glasses;
  ctx.lineWidth = 3.6;
  ctx.lineJoin = 'round';
  ctx.shadowColor = 'rgba(0,0,0,0.5)';
  ctx.shadowBlur = 4;
  ctx.shadowOffsetY = 1.5;

  ctx.beginPath();
  ctx.roundRect(-25, -14, 21, 19, 6);
  ctx.stroke();

  ctx.beginPath();
  ctx.roundRect(4, -14, 21, 19, 6);
  ctx.stroke();

  // Keyhole bridge
  ctx.beginPath();
  ctx.moveTo(-4, -5);
  ctx.lineTo(4, -5);
  ctx.stroke();

  // Temples
  ctx.beginPath();
  ctx.moveTo(-25, -5);
  ctx.lineTo(-33, -2);
  ctx.moveTo(25, -5);
  ctx.lineTo(33, -2);
  ctx.stroke();

  // Lens sheen
  ctx.fillStyle = CHIBI_CLR.glassesSheen;
  ctx.beginPath();
  ctx.roundRect(-24, -13, 19, 17, 5);
  ctx.fill();
  ctx.beginPath();
  ctx.roundRect(5, -13, 19, 17, 5);
  ctx.fill();
  ctx.restore();

  // 7. Button Nose
  const noseGrad = ctx.createRadialGradient(-1, 0, 0, 0, 1.5, 6.5);
  noseGrad.addColorStop(0,   CHIBI_CLR.skinHighlight);
  noseGrad.addColorStop(0.4, CHIBI_CLR.skinLight);
  noseGrad.addColorStop(0.8, CHIBI_CLR.skinBase);
  noseGrad.addColorStop(1,   CHIBI_CLR.skinDark);
  ctx.fillStyle = noseGrad;
  ctx.beginPath();
  ctx.ellipse(0, 1.5, 6, 5, 0, 0, Math.PI * 2);
  ctx.fill();

  // 8. Sculpted Combed Beard & Walrus Mustache
  ctx.save();
  ctx.shadowColor = 'rgba(0,0,0,0.35)';
  ctx.shadowBlur = 6;
  ctx.shadowOffsetY = 3;

  // Chin beard
  const beardGrad = ctx.createLinearGradient(0, 8, 0, 38);
  beardGrad.addColorStop(0,   CHIBI_CLR.hairLight);
  beardGrad.addColorStop(0.4, CHIBI_CLR.hairBase);
  beardGrad.addColorStop(0.8, CHIBI_CLR.hairDark);
  beardGrad.addColorStop(1,   CHIBI_CLR.hairDeep);

  ctx.beginPath();
  ctx.moveTo(-28, 4);
  ctx.bezierCurveTo(-31, 18, -22, 36, 0, 38);
  ctx.bezierCurveTo(22, 36, 31, 18, 28, 4);
  ctx.bezierCurveTo(20, 14, -20, 14, -28, 4);
  ctx.closePath();
  ctx.fillStyle = beardGrad;
  ctx.fill();

  // Combed beard striations
  ctx.strokeStyle = 'rgba(255,255,255,0.45)';
  ctx.lineWidth = 1;
  const beardLines = [-20, -15, -10, -5, 0, 5, 10, 15, 20];
  beardLines.forEach(x => {
    const topY = 16 + Math.abs(x) * 0.2;
    const botY = 35 - Math.abs(x) * 0.45;
    ctx.beginPath();
    ctx.moveTo(x, topY);
    ctx.lineTo(x * 0.9, botY);
    ctx.stroke();
  });

  // Mustache lobes
  const mustacheGrad = ctx.createLinearGradient(0, 3, 0, 15);
  mustacheGrad.addColorStop(0,   '#FFFFFF');
  mustacheGrad.addColorStop(0.35,CHIBI_CLR.hairLight);
  mustacheGrad.addColorStop(0.8, CHIBI_CLR.hairBase);
  mustacheGrad.addColorStop(1,   CHIBI_CLR.hairDark);

  ctx.beginPath();
  ctx.moveTo(0, 3.5);
  ctx.bezierCurveTo(-6, 2.5, -18, 4.5, -23, 13);
  ctx.bezierCurveTo(-16, 16.5, -4, 13, 0, 7);
  ctx.closePath();
  ctx.fillStyle = mustacheGrad;
  ctx.fill();

  ctx.beginPath();
  ctx.moveTo(0, 3.5);
  ctx.bezierCurveTo(6, 2.5, 18, 4.5, 23, 13);
  ctx.bezierCurveTo(16, 16.5, 4, 13, 0, 7);
  ctx.closePath();
  ctx.fillStyle = mustacheGrad;
  ctx.fill();

  // Combed mustache strokes
  ctx.strokeStyle = 'rgba(156,163,175,0.5)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, 2.5);   ctx.lineTo(0, 7);
  ctx.moveTo(-7, 6);    ctx.lineTo(-14, 12);
  ctx.moveTo(-3, 6);    ctx.lineTo(-7, 13);
  ctx.moveTo(7, 6);     ctx.lineTo(14, 12);
  ctx.moveTo(3, 6);     ctx.lineTo(7, 13);
  ctx.stroke();

  ctx.restore();

  ctx.restore();
}

/**
 * Composite function to render the full Chibi Character.
 */
function drawChibiFigure(ctx, kp, headTilt = 0) {
  const j = (n) => kp[n];

  // 1. Trousers (Denim with cuffs)
  drawTrousers(ctx, j('lhip'), j('lknee'), j('lankle'), false);
  drawTrousers(ctx, j('rhip'), j('rknee'), j('rankle'), true);

  // 2. Leather Work Boots
  drawBoots(ctx, j('lankle')[0], j('lankle')[1], false);
  drawBoots(ctx, j('rankle')[0], j('rankle')[1], true);

  // 3. Arms FIRST (so coat body overlaps cleanly over shoulder seams)
  drawCoatArm(ctx, j('lshoulder'), j('lelbow'), j('lwrist'), false);
  drawCoatArm(ctx, j('rshoulder'), j('relbow'), j('rwrist'), true);

  // 4. Torso: Red Shirt + Open Grey Overcoat
  drawBodyAndCoat(ctx, j('lshoulder'), j('rshoulder'), j('lhip'), j('rhip'));

  // 5. Head: Bald dome, glasses, beard, mustache
  drawChibiHead(ctx, j('head')[0], j('head')[1], headTilt);
}

// Backwards-compatible alias
function drawHumanFigure(ctx, kp) {
  const dx = kp.head[0] - kp.neck[0];
  const tilt = dx * 0.035;
  drawChibiFigure(ctx, kp, tilt);
}

/**
 * Build a pose keypoints object from named joints.
 * All coordinates normalised to a 200x320 canvas; scaled externally.
 */
function buildPose(overrides) {
  const base = {
    head:      [100,  54],
    neck:      [100,  78],
    lshoulder: [ 66,  96],
    rshoulder: [134,  96],
    lelbow:    [ 56, 138],
    relbow:    [144, 138],
    lwrist:    [ 58, 176],
    rwrist:    [142, 176],
    spine_mid: [100, 126],
    lhip:      [ 85, 168],
    rhip:      [115, 168],
    lknee:     [ 85, 218],
    rknee:     [115, 218],
    lankle:    [ 84, 260],
    rankle:    [116, 260],
  };
  return { ...base, ...overrides };
}

/** Keypoint sets for every exercise pose, animated with a t [0..1] parameter */
function getPoseKeypoints(poseId, t) {
  const osc  = (amp, phase = 0) => amp * Math.sin(t * Math.PI * 2 + phase);
  const ramp = (a, b) => a + (b - a) * Math.abs(Math.sin(t * Math.PI));

  switch (poseId) {
    case 'neck_tilt': {
      const tilt = osc(12);
      return buildPose({
        head: [100 + tilt, 54],
        neck: [100 + tilt * 0.35, 78],
      });
    }
    case 'shoulder_roll': {
      const angle = t * Math.PI * 2;
      return buildPose({
        lshoulder: [66 + 8 * Math.cos(angle + Math.PI), 96 + 6 * Math.sin(angle + Math.PI)],
        rshoulder: [134 + 8 * Math.cos(angle),          96 + 6 * Math.sin(angle)],
        lelbow:    [56 + 6 * Math.cos(angle + Math.PI), 138 + 5 * Math.sin(angle + Math.PI)],
        relbow:    [144 + 6 * Math.cos(angle),          138 + 5 * Math.sin(angle)],
      });
    }
    case 'chest_open': {
      const open = ramp(0, 24);
      return buildPose({
        lelbow: [56 - open, 138], relbow: [144 + open, 138],
        lwrist: [48 - open * 1.2, 160], rwrist: [152 + open * 1.2, 160],
      });
    }
    case 'trunk_rotation': {
      const rot = osc(16);
      return buildPose({
        lshoulder: [66 + rot, 96], rshoulder: [134 + rot, 96],
        lelbow: [56 + rot * 1.2, 138], relbow: [144 + rot * 1.2, 138],
        lwrist: [58 + rot * 1.1, 176], rwrist: [142 + rot * 1.1, 176],
      });
    }
    case 'lateral_bend': {
      const bend = osc(16);
      return buildPose({
        head: [100 + bend * 0.35, 54], neck: [100 + bend * 0.25, 78],
        lshoulder: [66 + bend * 0.2, 96], rshoulder: [134 + bend * 0.2, 96],
        relbow: [144 + bend * 1.0, 115], rwrist: [148 + bend * 1.8, 80],
        spine_mid: [100 + bend * 0.25, 126],
      });
    }
    case 'hip_hinge': {
      const fwd = ramp(0, 1) * 22;
      return buildPose({
        head: [100 - fwd * 0.4, 54 + fwd * 0.7], neck: [100 - fwd * 0.3, 78 + fwd * 0.6],
        lshoulder: [66 - fwd * 0.25, 96 + fwd * 0.5], rshoulder: [134 - fwd * 0.25, 96 + fwd * 0.5],
        lelbow: [56 - fwd * 0.2, 138 + fwd * 0.4], relbow: [144 - fwd * 0.2, 138 + fwd * 0.4],
        lwrist: [62 - fwd * 0.1, 176 + fwd * 0.3], rwrist: [138 + fwd * 0.1, 176 + fwd * 0.3],
        spine_mid: [100 - fwd * 0.15, 126 + fwd * 0.3],
        lknee: [81, 218], rknee: [119, 218],
      });
    }
    case 'quad_stretch': {
      const up = ramp(260, 205);
      return buildPose({
        rknee: [122, 225], rankle: [128, up],
        rwrist: [134, up + 5],
      });
    }
    case 'calf_stretch': {
      const fwd = ramp(0, 22);
      return buildPose({
        head: [100 - fwd * 0.2, 54], neck: [100 - fwd * 0.15, 78],
        lshoulder: [66 - fwd * 0.1, 98], rshoulder: [134 - fwd * 0.1, 98],
        lwrist: [52 - fwd * 1.5, 165], rwrist: [136 - fwd * 1.5, 165],
        lankle: [84 - fwd * 0.4, 260],
        rankle: [116 + fwd * 0.8, 262],
      });
    }
    case 'wrist_flex': {
      const flex = osc(18);
      return buildPose({
        lelbow: [54, 134], relbow: [146, 134],
        lwrist: [56, 172 + flex], rwrist: [144, 172 - flex],
      });
    }
    case 'standing_tall': {
      const breath = osc(3.5);
      return buildPose({
        head: [100, 54 - breath * 0.4],
        neck: [100, 78 - breath * 0.3],
        lshoulder: [66, 96 - breath * 0.2], rshoulder: [134, 96 - breath * 0.2],
        spine_mid: [100, 126 - breath * 0.15],
      });
    }
    default:
      return buildPose({});
  }
}

// ---------------------------------------------------------------------------
// StretchAnimator class
// ---------------------------------------------------------------------------
class StretchAnimator {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.raf = null;
    this.startTime = null;
    this.exerciseIndex = 0;
    this.onExerciseChange = null;  // callback(exercise, indexRemaining)
    this.onComplete = null;        // callback()
    this.running = false;
  }

  start() {
    this.running = true;
    this.exerciseIndex = 0;
    this.startTime = performance.now();
    this._loop(performance.now());
  }

  stop() {
    this.running = false;
    if (this.raf) cancelAnimationFrame(this.raf);
  }

  _loop(now) {
    if (!this.running) return;

    const ex = STRETCH_EXERCISES[this.exerciseIndex];
    const elapsed = (now - this.startTime) / 1000;
    const t = (elapsed % ex.duration_s) / ex.duration_s;

    // Check for exercise transition
    if (elapsed >= ex.duration_s) {
      this.exerciseIndex++;
      if (this.exerciseIndex >= STRETCH_EXERCISES.length) {
        this.running = false;
        if (this.onComplete) this.onComplete();
        return;
      }
      this.startTime = now;
      if (this.onExerciseChange) {
        this.onExerciseChange(
          STRETCH_EXERCISES[this.exerciseIndex],
          STRETCH_EXERCISES.length - this.exerciseIndex - 1
        );
      }
    }

    this._draw(ex, t);
    this.raf = requestAnimationFrame((ts) => this._loop(ts));
  }

  _draw(exercise, t) {
    const { ctx, canvas } = this;
    const W = canvas.width;
    const H = canvas.height;

    // 1. Studio Backdrop (radial vignette matching user reference image)
    const bgGrad = ctx.createRadialGradient(W / 2, H * 0.42, 20, W / 2, H * 0.42, W * 0.95);
    bgGrad.addColorStop(0,    CHIBI_CLR.bgCenter);
    bgGrad.addColorStop(0.55, '#141720');
    bgGrad.addColorStop(1,    CHIBI_CLR.bgOuter);
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, W, H);

    // 2. Soft floor contact shadow
    const floorY = H * 0.93;
    const floorShadow = ctx.createRadialGradient(W / 2, floorY, 10, W / 2, floorY, W * 0.38);
    floorShadow.addColorStop(0,   'rgba(0,0,0,0.75)');
    floorShadow.addColorStop(0.5, 'rgba(0,0,0,0.3)');
    floorShadow.addColorStop(1,   'rgba(0,0,0,0)');
    ctx.fillStyle = floorShadow;
    ctx.beginPath();
    ctx.ellipse(W / 2, floorY, W * 0.36, 14, 0, 0, Math.PI * 2);
    ctx.fill();

    // 3. Scale Chibi figure to canvas (mapped from 200x320 space)
    ctx.save();
    const scaleX = W / 200;
    const scaleY = H / 320;
    ctx.scale(scaleX, scaleY);

    const kp = getPoseKeypoints(exercise.pose, t);

    // Head tilt from neck lateral displacement
    const dx = kp.head[0] - kp.neck[0];
    const headTilt = dx * 0.035;

    // Draw the Chibi character with natural lighting
    drawChibiFigure(ctx, kp, headTilt);

    ctx.restore();

    // 4. Exercise Label & Progress overlay
    this._drawLabel(exercise, t, W, H);
  }

  _drawGrid(W, H) {
    // Grid intentionally omitted to preserve the clean 3D studio background
  }

  _drawLabel(exercise, t, W, H) {
    const { ctx } = this;

    // Progress bar at bottom
    const barH = 5;
    ctx.fillStyle = 'rgba(16,185,129,0.12)';
    ctx.fillRect(0, H - barH, W, barH);
    const barGrad = ctx.createLinearGradient(0, 0, W * t, 0);
    barGrad.addColorStop(0, '#10B981');
    barGrad.addColorStop(1, '#38BDF8');
    ctx.fillStyle = barGrad;
    ctx.fillRect(0, H - barH, W * t, barH);

    // Area label chip (top-left)
    const label = exercise.area.toUpperCase();
    ctx.font = `bold 10px "JetBrains Mono", monospace`;
    const labelW = ctx.measureText(label).width + 16;
    ctx.fillStyle = 'rgba(7,9,14,0.75)';
    ctx.beginPath();
    ctx.roundRect(8, 8, labelW, 20, 4);
    ctx.fill();
    ctx.fillStyle = CLR.accent;
    ctx.textAlign = 'left';
    ctx.fillText(label, 16, 22);

    // Rep indicator (bottom-left, above bar)
    ctx.font = `10px "JetBrains Mono", monospace`;
    ctx.fillStyle = 'rgba(203,213,225,0.65)';
    ctx.textAlign = 'left';
    ctx.fillText(exercise.reps, 8, H - barH - 6);
  }
}

// ---------------------------------------------------------------------------
// StretchBreakTimer - countdown + notification + modal controller
// ---------------------------------------------------------------------------
export class StretchBreakTimer {
  constructor(intervalMs = 2 * 60 * 60 * 1000) {
    this.intervalMs = intervalMs;
    this.remaining = intervalMs;
    this.ticker = null;
    this.animator = null;
    this.voiceEnabled = true;
    this._currentExercise = STRETCH_EXERCISES[0];
    this._notifGranted = false;

    this._buildUI();
    this._requestNotifPermission();
    this._startCountdown();
  }

  // -------------------------------------------------------------------------
  // Build all DOM elements
  // -------------------------------------------------------------------------
  _buildUI() {
    // --- Timer pill in header controls ---
    const header = document.querySelector('.header-controls');
    if (header) {
      const pill = document.createElement('div');
      pill.id = 'stretch-timer-pill';
      pill.className = 'stretch-timer-pill';
      pill.title = 'Tiempo hasta el siguiente descanso de estiramiento';
      pill.innerHTML = `
        <span class="timer-pill-dot pulse-green"></span>
        <span class="timer-pill-label">Pausa en</span>
        <span class="timer-pill-clock" id="stretch-clock">02:00:00</span>
        <button id="btn-stretch-now" class="btn-stretch-now" title="Iniciar estiramiento ahora">Estirar Ahora</button>
      `;
      header.prepend(pill);
    }

    // --- Stretch notification toast (screen top) ---
    const body = document.body;
    const notify = document.createElement('div');
    notify.id = 'stretch-notification';
    notify.className = 'stretch-notification hidden';
    notify.innerHTML = `
      <div class="stretch-notif-bar">
        <div class="stretch-notif-left">
          <span class="stretch-notif-dot"></span>
          <div>
            <p class="stretch-notif-title">PAUSA ACTIVA - HORA DE ESTIRAR</p>
            <p class="stretch-notif-sub">Han pasado 2 horas. Realiza los estiramientos guiados.</p>
          </div>
        </div>
        <div class="stretch-notif-right">
          <button id="btn-open-stretch-modal" class="btn btn-primary btn-sm">Ver Guia</button>
          <button id="btn-dismiss-stretch" class="btn btn-ghost-small">Ahora no</button>
        </div>
      </div>
    `;
    body.appendChild(notify);

    // --- Full-screen stretch modal ---
    const modal = document.createElement('div');
    modal.id = 'modal-stretch';
    modal.className = 'modal-backdrop hidden';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', 'stretch-modal-title');
    modal.innerHTML = `
      <div class="modal-card modal-stretch-card">
        <header class="modal-header">
          <div class="modal-title-group">
            <div class="modal-icon-badge badge-safe">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>
              </svg>
            </div>
            <div>
              <h3 id="stretch-modal-title" class="modal-title">PAUSA ACTIVA - ESTIRAMIENTOS GUIADOS</h3>
              <p class="modal-subtitle" id="stretch-modal-subtitle">Serie completa de 10 ejercicios para todo el cuerpo</p>
            </div>
          </div>
          <button id="btn-close-stretch-modal" class="btn btn-icon-only btn-ghost" aria-label="Cerrar">
            <img src="assets/icons/x.svg" alt="Cerrar" width="16" height="16">
          </button>
        </header>

        <div class="modal-body stretch-modal-body">
          <!-- Animated figure column -->
          <div class="stretch-anim-col">
            <div class="stretch-canvas-wrap">
              <canvas id="stretch-canvas" width="260" height="380"></canvas>
            </div>
            <div class="stretch-progress-track">
              <div class="stretch-progress-fill" id="stretch-overall-progress"></div>
            </div>
            <p class="stretch-progress-label" id="stretch-progress-label">Ejercicio 1 de 10</p>
          </div>

          <!-- Instructions column -->
          <div class="stretch-info-col">
            <div class="stretch-exercise-header">
              <span class="stretch-exercise-number" id="stretch-ex-num">01</span>
              <div>
                <h4 class="stretch-exercise-name" id="stretch-ex-name">Flexion Lateral de Cuello</h4>
                <span class="stretch-exercise-area" id="stretch-ex-area">Cuello y trapecios</span>
              </div>
            </div>

            <p class="stretch-exercise-instruction" id="stretch-ex-instruction">
              Inclina la cabeza lentamente hacia el hombro derecho, mantén 3 segundos. Repite al lado izquierdo.
            </p>

            <div class="stretch-reps-badge" id="stretch-ex-reps">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 014-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 01-4 4H3"/>
              </svg>
              <span>5 repeticiones cada lado</span>
            </div>

            <!-- Exercise list -->
            <ul class="stretch-exercise-list" id="stretch-exercise-list">
              ${STRETCH_EXERCISES.map((ex, i) => `
                <li class="stretch-ex-item ${i === 0 ? 'active' : ''}" data-idx="${i}">
                  <span class="stretch-ex-item-num">${String(i+1).padStart(2,'0')}</span>
                  <span class="stretch-ex-item-name">${ex.name}</span>
                  <span class="stretch-ex-item-area">${ex.area}</span>
                  <span class="stretch-ex-item-status" id="stretch-status-${i}"></span>
                </li>
              `).join('')}
            </ul>
          </div>
        </div>

        <footer class="modal-footer stretch-modal-footer">
          <div class="stretch-footer-left">
            <button id="btn-stretch-restart" class="btn btn-secondary">Reiniciar Serie</button>
            <button id="btn-stretch-voice-toggle" class="btn btn-voice active">
              <span class="voice-dot"></span>
              <span id="stretch-voice-label">Voz: Activada</span>
            </button>
          </div>
          <div class="stretch-footer-right">
            <span class="stretch-footer-tip">Los estiramientos se realizan cada 2 horas para prevenir fatiga muscular.</span>
          </div>
        </footer>
      </div>
    `;
    body.appendChild(modal);

    // --- Bind UI events ---
    this._bindEvents();
  }

  _bindEvents() {
    document.getElementById('btn-stretch-now')?.addEventListener('click', () => this._triggerBreak());
    document.getElementById('btn-open-stretch-modal')?.addEventListener('click', () => this._openModal());
    document.getElementById('btn-dismiss-stretch')?.addEventListener('click', () => this._hideNotification());
    document.getElementById('btn-close-stretch-modal')?.addEventListener('click', () => this._closeModal());
    document.getElementById('btn-stretch-restart')?.addEventListener('click', () => this._restartAnimation());
    document.getElementById('btn-stretch-voice-toggle')?.addEventListener('click', () => this._toggleVoice());
  }

  // -------------------------------------------------------------------------
  // Countdown logic
  // -------------------------------------------------------------------------
  _startCountdown() {
    if (this.ticker) clearInterval(this.ticker);
    this.remaining = this.intervalMs;
    this._updateClock();
    this.ticker = setInterval(() => {
      this.remaining -= 1000;
      if (this.remaining <= 0) {
        this.remaining = 0;
        this._updateClock();
        this._triggerBreak();
        this.remaining = this.intervalMs; // Reset for next cycle
      } else {
        this._updateClock();
      }
    }, 1000);
  }

  _updateClock() {
    const el = document.getElementById('stretch-clock');
    if (!el) return;
    const h = Math.floor(this.remaining / 3600000);
    const m = Math.floor((this.remaining % 3600000) / 60000);
    const s = Math.floor((this.remaining % 60000) / 1000);
    el.textContent = `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;

    // Color transitions as deadline approaches
    const pill = document.getElementById('stretch-timer-pill');
    if (pill) {
      if (this.remaining <= 5 * 60 * 1000) {
        pill.classList.add('urgent');
      } else {
        pill.classList.remove('urgent');
      }
    }
  }

  // -------------------------------------------------------------------------
  // Break trigger
  // -------------------------------------------------------------------------
  _triggerBreak() {
    this._sendDesktopNotification();
    this._showNotification();
    this._openModal();
    if (this.voiceEnabled) {
      this._speak('Oye, ya llevas dos horas trabajando. Es hora de levantarte y mover el cuerpo un momento. Sigue los ejercicios en pantalla.', 'stretch_intro');
    }
  }

  // -------------------------------------------------------------------------
  // Desktop Notification API
  // -------------------------------------------------------------------------
  async _requestNotifPermission() {
    if (!('Notification' in window)) return;
    if (Notification.permission === 'granted') {
      this._notifGranted = true;
    } else if (Notification.permission !== 'denied') {
      const perm = await Notification.requestPermission();
      this._notifGranted = perm === 'granted';
    }
  }

  _sendDesktopNotification() {
    if (!this._notifGranted) return;
    const n = new Notification('PAUSA ACTIVA - Estiramientos', {
      body: 'Han pasado 2 horas. Realiza los 10 ejercicios de estiramiento para prevenir lesiones musculo-esqueléticas.',
      icon: '/frontend/assets/logo.svg',
      badge: '/frontend/assets/logo.svg',
      tag: 'stretch-break',
      requireInteraction: true,
    });
    n.onclick = () => { this._openModal(); n.close(); };
  }

  // -------------------------------------------------------------------------
  // In-page notification banner
  // -------------------------------------------------------------------------
  _showNotification() {
    const el = document.getElementById('stretch-notification');
    if (el) el.classList.remove('hidden');
  }

  _hideNotification() {
    const el = document.getElementById('stretch-notification');
    if (el) el.classList.add('hidden');
  }

  // -------------------------------------------------------------------------
  // Modal open / close
  // -------------------------------------------------------------------------
  _openModal() {
    const modal = document.getElementById('modal-stretch');
    if (!modal) return;
    modal.classList.remove('hidden');
    this._hideNotification();
    this._startAnimation();
  }

  _closeModal() {
    const modal = document.getElementById('modal-stretch');
    if (modal) modal.classList.add('hidden');
    if (this.animator) this.animator.stop();
    cancelSpeech();
  }

  // -------------------------------------------------------------------------
  // Animation controller
  // -------------------------------------------------------------------------
  _startAnimation() {
    const canvas = document.getElementById('stretch-canvas');
    if (!canvas) return;

    if (this.animator) this.animator.stop();
    this.animator = new StretchAnimator(canvas);
    this.animator.onExerciseChange = (ex, remaining) => this._onExerciseChange(ex, remaining);
    this.animator.onComplete = () => this._onSeriesComplete();
    this.animator.start();

    // Show first exercise info
    this._updateExerciseInfo(STRETCH_EXERCISES[0], STRETCH_EXERCISES.length - 1);
    if (this.voiceEnabled) {
      this._speak(`Vamos, arranca el primero: ${STRETCH_EXERCISES[0].name}. ${STRETCH_EXERCISES[0].instruction}`, 'stretch_ex_0');
    }
  }

  _restartAnimation() {
    // Reset all status indicators
    STRETCH_EXERCISES.forEach((_, i) => {
      const statusEl = document.getElementById(`stretch-status-${i}`);
      if (statusEl) statusEl.textContent = '';
      const item = document.querySelector(`[data-idx="${i}"]`);
      if (item) { item.classList.remove('active', 'done'); if (i === 0) item.classList.add('active'); }
    });
    this._startAnimation();
  }

  _onExerciseChange(ex, remaining) {
    const idx = STRETCH_EXERCISES.length - 1 - remaining;
    this._updateExerciseInfo(ex, remaining);

    // Mark previous as done
    const prevItem = document.querySelector(`[data-idx="${idx - 1}"]`);
    if (prevItem) {
      prevItem.classList.remove('active');
      prevItem.classList.add('done');
      const prevStatus = document.getElementById(`stretch-status-${idx - 1}`);
      if (prevStatus) prevStatus.textContent = 'Listo';
    }

    // Activate current
    const currItem = document.querySelector(`[data-idx="${idx}"]`);
    if (currItem) currItem.classList.add('active');

    if (this.voiceEnabled) {
      this._speak(`Muy bien. Ahora vamos con el ejercicio ${idx + 1}: ${ex.name}. ${ex.instruction}`, `stretch_ex_${idx}`);
    }
  }

  _updateExerciseInfo(ex, remaining) {
    const total = STRETCH_EXERCISES.length;
    const idx = total - 1 - remaining;

    const setTxt = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt; };
    setTxt('stretch-ex-num', String(idx + 1).padStart(2, '0'));
    setTxt('stretch-ex-name', ex.name);
    setTxt('stretch-ex-area', ex.area);
    setTxt('stretch-ex-instruction', ex.instruction);
    setTxt('stretch-progress-label', `Ejercicio ${idx + 1} de ${total}`);

    const repsEl = document.querySelector('#stretch-ex-reps span');
    if (repsEl) repsEl.textContent = ex.reps;

    const pct = ((idx) / total) * 100;
    const fill = document.getElementById('stretch-overall-progress');
    if (fill) fill.style.width = `${pct}%`;

    const sub = document.getElementById('stretch-modal-subtitle');
    if (sub) sub.textContent = `${remaining + 1} ejercicio${remaining !== 0 ? 's' : ''} restante${remaining !== 0 ? 's' : ''}`;
  }

  _onSeriesComplete() {
    const sub = document.getElementById('stretch-modal-subtitle');
    if (sub) sub.textContent = 'Serie completa. Excelente trabajo.';
    const fill = document.getElementById('stretch-overall-progress');
    if (fill) fill.style.width = '100%';

    STRETCH_EXERCISES.forEach((_, i) => {
      const item = document.querySelector(`[data-idx="${i}"]`);
      if (item) { item.classList.remove('active'); item.classList.add('done'); }
      const s = document.getElementById(`stretch-status-${i}`);
      if (s) s.textContent = 'Listo';
    });

    if (this.voiceEnabled) {
      this._speak('Listo, terminaste todos los ejercicios. Muy bien hecho. Ya puedes volver al trabajo, el próximo descanso es en dos horas.', 'stretch_complete');
    }
  }

  // -------------------------------------------------------------------------
  // Voice
  // -------------------------------------------------------------------------
  _speak(text, clipId = null) {
    if (!this.voiceEnabled) return;
    speak(text, { clipId });
  }

  _toggleVoice() {
    this.voiceEnabled = !this.voiceEnabled;
    const btn = document.getElementById('btn-stretch-voice-toggle');
    const label = document.getElementById('stretch-voice-label');
    if (btn) btn.classList.toggle('active', this.voiceEnabled);
    if (label) label.textContent = this.voiceEnabled ? 'Voz: Activada' : 'Voz: Silenciada';
    if (!this.voiceEnabled) cancelSpeech();
  }
}
