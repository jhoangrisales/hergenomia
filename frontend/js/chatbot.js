/**
 * OSHA Ergonomics Suite - AI Chatbot Controller
 * Interactive conversational assistant for biomechanical guidance,
 * posture troubleshooting, REBA/NIOSH evaluation, and live postural diagnostics.
 */

export class ChatbotController {
  constructor(api) {
    this.api = api;
    this.isOpen = false;
    this.messages = [];
    this.isAwaitingResponse = false;

    // DOM Elements
    this.btnTrigger = document.getElementById('btn-open-chatbot');
    this.chatPanel = document.getElementById('chatbot-panel');
    this.btnClose = document.getElementById('btn-close-chatbot');
    this.messagesContainer = document.getElementById('chat-messages-container');
    this.inputField = document.getElementById('chat-input-text');
    this.btnSend = document.getElementById('btn-send-chat');
    this.quickChipsContainer = document.getElementById('chat-quick-chips');

    this.init();
  }

  init() {
    this.bindEvents();
    this.loadQuickQuestions();
    this.addWelcomeMessage();
  }

  bindEvents() {
    // Open / Close Toggle
    if (this.btnTrigger) {
      this.btnTrigger.addEventListener('click', () => this.toggleChat(true));
    }
    if (this.btnClose) {
      this.btnClose.addEventListener('click', () => this.toggleChat(false));
    }

    // Send Button
    if (this.btnSend) {
      this.btnSend.addEventListener('click', () => this.handleSendMessage());
    }

    // Enter Key
    if (this.inputField) {
      this.inputField.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          this.handleSendMessage();
        }
      });
    }
  }

  toggleChat(open) {
    this.isOpen = open !== undefined ? open : !this.isOpen;
    if (this.chatPanel) {
      this.chatPanel.classList.toggle('active', this.isOpen);
      if (this.isOpen && this.inputField) {
        setTimeout(() => this.inputField.focus(), 200);
      }
    }
    if (this.btnTrigger) {
      this.btnTrigger.classList.toggle('hidden', this.isOpen);
    }
  }

  async loadQuickQuestions() {
    if (!this.quickChipsContainer) return;
    try {
      const data = await this.api.getChatQuickQuestions();
      const questions = data.questions || [];
      this.quickChipsContainer.innerHTML = '';

      questions.forEach((q) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'chat-chip-btn';
        btn.textContent = q;
        btn.addEventListener('click', () => {
          if (this.inputField) {
            this.inputField.value = q;
            this.handleSendMessage();
          }
        });
        this.quickChipsContainer.appendChild(btn);
      });
    } catch (err) {
      console.warn('[Chatbot] Failed to load quick questions:', err);
    }
  }

  addWelcomeMessage() {
    const welcome = {
      sender: 'bot',
      title: 'Especialista Biomecánico & OSHA AI',
      category: 'Asistencia en Vivo',
      text: (
        'Hola. Soy tu **Asistente Especialista en Ergonomía y Biomecánica Ocupacional**.\n\n' +
        'Estoy conectado en tiempo real al motor de visión artificial MediaPipe. Puedes preguntarme sobre:\n' +
        '- **Diagnóstico instantáneo:** Pregunta *"¿Cómo está mi postura ahora?"* para evaluar tus ángulos articulares.\n' +
        '- **Técnicas de levantamiento:** Reglas de oro para levantar cargas, sentadilla vs flexión lumbar.\n' +
        '- **Límites angulares:** Ángulos seguros de rodillas, codos, columna y hombros.\n' +
        '- **Evaluaciones:** Puntuación REBA, compresión discal L5/S1 y ecuación NIOSH.\n' +
        '- **Puesto de trabajo:** Ajuste de silla, altura de monitor y pausas activas.'
      ),
      recommendations: [
        'Haz clic en una de las preguntas sugeridas abajo o escribe tu consulta directamente.',
      ],
      references: ['OSHA Safety & Health Regulations', 'ISO 11228-1 Ergonomics'],
      timestamp: this.getTimestamp(),
    };
    this.renderMessage(welcome);
  }

  async handleSendMessage() {
    if (!this.inputField || this.isAwaitingResponse) return;
    const text = this.inputField.value.trim();
    if (!text) return;

    // Render user message immediately
    const userMsg = {
      sender: 'user',
      text: text,
      timestamp: this.getTimestamp(),
    };
    this.renderMessage(userMsg);
    this.inputField.value = '';

    // Show typing indicator
    this.isAwaitingResponse = true;
    const typingId = this.showTypingIndicator();

    try {
      const response = await this.api.sendChatMessage(text);
      this.removeTypingIndicator(typingId);

      const botMsg = {
        sender: 'bot',
        title: response.title || 'Asistente de Ergonomía',
        category: response.category || 'Biomecánica',
        text: response.answer || '',
        recommendations: response.recommendations || [],
        references: response.references || [],
        liveMetrics: response.live_metrics || null,
        timestamp: this.getTimestamp(),
      };
      this.renderMessage(botMsg);
    } catch (err) {
      this.removeTypingIndicator(typingId);
      this.renderMessage({
        sender: 'bot',
        title: 'Error de Comunicación',
        category: 'Sistema',
        text: 'Ocurrió un problema al procesar la respuesta. Intenta de nuevo.',
        timestamp: this.getTimestamp(),
      });
    } finally {
      this.isAwaitingResponse = false;
    }
  }

  renderMessage(msg) {
    if (!this.messagesContainer) return;

    const msgEl = document.createElement('div');
    msgEl.className = `chat-message-row ${msg.sender === 'user' ? 'row-user' : 'row-bot'}`;

    if (msg.sender === 'user') {
      msgEl.innerHTML = `
        <div class="chat-bubble chat-bubble-user">
          <div class="chat-text">${this.escapeHTML(msg.text)}</div>
          <span class="chat-time">${msg.timestamp}</span>
        </div>
      `;
    } else {
      let recsHtml = '';
      if (msg.recommendations && msg.recommendations.length > 0) {
        const items = msg.recommendations.map(r => `<li>${this.formatMarkdown(r)}</li>`).join('');
        recsHtml = `
          <div class="chat-recommendations-box">
            <span class="chat-recs-title">Recomendaciones Ergonómicas:</span>
            <ul class="chat-recs-list">${items}</ul>
          </div>
        `;
      }

      let refsHtml = '';
      if (msg.references && msg.references.length > 0) {
        const refItems = msg.references.map(ref => `<span class="chat-ref-tag">${this.escapeHTML(ref)}</span>`).join('');
        refsHtml = `<div class="chat-refs-row">${refItems}</div>`;
      }

      let metricsBadge = '';
      if (msg.liveMetrics) {
        metricsBadge = `
          <div class="chat-live-metrics-bar">
            <span class="metric-pill">Tronco: ${msg.liveMetrics.trunk}°</span>
            <span class="metric-pill">Rodillas: ${msg.liveMetrics.knees}</span>
            <span class="metric-pill">REBA: ${msg.liveMetrics.reba}</span>
            <span class="metric-pill risk-${(msg.liveMetrics.risk || 'safe').toLowerCase().replace(/\s+/g, '-')}">${msg.liveMetrics.risk}</span>
          </div>
        `;
      }

      msgEl.innerHTML = `
        <div class="chat-bubble chat-bubble-bot">
          <div class="chat-bot-header">
            <span class="chat-category-badge">${this.escapeHTML(msg.category || 'Ergonomía')}</span>
            <span class="chat-title-text">${this.escapeHTML(msg.title || '')}</span>
          </div>
          ${metricsBadge}
          <div class="chat-text">${this.formatMarkdown(msg.text)}</div>
          ${recsHtml}
          ${refsHtml}
          <span class="chat-time">${msg.timestamp}</span>
        </div>
      `;
    }

    this.messagesContainer.appendChild(msgEl);
    this.scrollToBottom();
  }

  showTypingIndicator() {
    const id = `typing-${Date.now()}`;
    const el = document.createElement('div');
    el.id = id;
    el.className = 'chat-message-row row-bot';
    el.innerHTML = `
      <div class="chat-bubble chat-bubble-bot typing-indicator">
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
      </div>
    `;
    this.messagesContainer.appendChild(el);
    this.scrollToBottom();
    return id;
  }

  removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  }

  scrollToBottom() {
    if (this.messagesContainer) {
      this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }
  }

  getTimestamp() {
    const d = new Date();
    return d.toTimeString().split(' ')[0];
  }

  escapeHTML(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  formatMarkdown(text) {
    if (!text) return '';
    let out = this.escapeHTML(text);

    // Headers
    out = out.replace(/^#### (.*?)$/gm, '<h5 class="chat-h4">$1</h5>');
    out = out.replace(/^### (.*?)$/gm, '<h4 class="chat-h3">$1</h4>');

    // Bold
    out = out.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

    // Italic
    out = out.replace(/\*(.*?)\*/g, '<em>$1</em>');

    // Inline Code
    out = out.replace(/`(.*?)`/g, '<code class="chat-code">$1</code>');

    // Line breaks
    out = out.replace(/\n\n/g, '<br><br>');
    out = out.replace(/\n/g, '<br>');

    return out;
  }
}
