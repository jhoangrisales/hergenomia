/**
 * OSHA Ergonomics Suite - HUD Canvas Renderer
 * Handles client-side AR viewfinder brackets and overlay telemetry.
 */

export class HUDCanvasRenderer {
  constructor(canvasElement) {
    this.canvas = canvasElement;
    this.ctx = canvasElement.getContext('2d');
    this.showBrackets = true;
    this.resizeCanvas();
    window.addEventListener('resize', () => this.resizeCanvas());
  }

  resizeCanvas() {
    if (!this.canvas) return;
    const rect = this.canvas.getBoundingClientRect();
    this.canvas.width = rect.width;
    this.canvas.height = rect.height;
  }

  clear() {
    if (!this.ctx) return;
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  drawViewfinder(color = 'rgba(255, 255, 255, 0.75)', length = 28, thickness = 2) {
    if (!this.showBrackets || !this.ctx) return;
    const w = this.canvas.width;
    const h = this.canvas.height;
    const m = 18; // Margin

    this.ctx.save();
    this.ctx.strokeStyle = color;
    this.ctx.lineWidth = thickness;
    this.ctx.lineCap = 'square';

    // Top-Left
    this.ctx.beginPath();
    this.ctx.moveTo(m, m + length);
    this.ctx.lineTo(m, m);
    this.ctx.lineTo(m + length, m);
    this.ctx.stroke();

    // Top-Right
    this.ctx.beginPath();
    this.ctx.moveTo(w - m - length, m);
    this.ctx.lineTo(w - m, m);
    this.ctx.lineTo(w - m, m + length);
    this.ctx.stroke();

    // Bottom-Left
    this.ctx.beginPath();
    this.ctx.moveTo(m, h - m - length);
    this.ctx.lineTo(m, h - m);
    this.ctx.lineTo(m + length, h - m);
    this.ctx.stroke();

    // Bottom-Right
    this.ctx.beginPath();
    this.ctx.moveTo(w - m - length, h - m);
    this.ctx.lineTo(w - m, h - m);
    this.ctx.lineTo(w - m, h - m - length);
    this.ctx.stroke();

    // Corner Telemetry Marks
    this.ctx.font = '10px "JetBrains Mono", monospace';
    this.ctx.fillStyle = 'rgba(255, 255, 255, 0.5)';
    this.ctx.fillText('CAM 01 // 1080P', m + 6, m + 16);
    this.ctx.fillText('REC [LIVE]', w - m - 80, m + 16);
    this.ctx.fillText('OSHA-STD 1910', m + 6, h - m - 6);

    this.ctx.restore();
  }
}
