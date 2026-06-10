(function () {
  const state = {
    voices: [],
    speechSynthesisSupported: 'speechSynthesis' in window,
    speechRecognitionAvailable: Boolean(window.SpeechRecognition || window.webkitSpeechRecognition),
    mediaRecorderAvailable: Boolean(window.MediaRecorder),
    selectedTtsMode: 'text-only',
    selectedVoiceName: '-',
    selectedVoiceLang: '-',
    currentInputMode: 'idle',
    lastTranscriptionResult: '-',
    lastMicError: '-',
    lastTtsError: '-',
    voiceEnabled: false,
    recognition: null,
    micStream: null,
    mediaRecorder: null,
    recorderChunks: [],
    browserAudio: null,
  };

  const chatLog = document.getElementById('chat-log');
  const voiceToggle = document.getElementById('voice-toggle');
  const micToggle = document.getElementById('mic-toggle');
  const voiceStatePill = document.getElementById('voice-state-pill');
  const k2Button = document.getElementById('k2-test-button');
  const k2Status = document.getElementById('k2-status');
  const k2Result = document.getElementById('k2-result');
  const isArabicPage = document.documentElement.getAttribute('lang') === 'ar' || document.body.dir === 'rtl';

  const diagIds = {
    speechSynthesisSupported: 'diag-speech-supported',
    voicesLoadedCount: 'diag-voices-loaded',
    arabicVoicesFoundCount: 'diag-arabic-voices',
    selectedTtsMode: 'diag-tts-mode',
    selectedVoiceName: 'diag-tts-voice',
    selectedVoiceLang: 'diag-tts-voice-lang',
    getUserMediaGranted: 'diag-mic-granted',
    speechRecognitionAvailable: 'diag-speech-recognition',
    mediaRecorderAvailable: 'diag-media-recorder',
    currentInputMode: 'diag-input-mode',
    lastTranscriptionResult: 'diag-last-transcript',
    lastMicError: 'diag-last-mic-error',
    lastTtsError: 'diag-last-tts-error',
  };

  function tr(ar, en) {
    return isArabicPage ? ar : en;
  }

  function setStatus(message, pillMessage) {
    if (voiceStatePill) voiceStatePill.textContent = pillMessage || message;
  }

  function getArabicVoices() {
    return state.voices.filter((voice) => {
      const lang = String(voice.lang || '').toLowerCase();
      const name = String(voice.name || '').toLowerCase();
      return lang.startsWith('ar') || name.includes('arabic');
    });
  }

  function updateDiagnostics() {
    const arabicVoices = getArabicVoices();
    const values = {
      speechSynthesisSupported: state.speechSynthesisSupported ? tr('نعم', 'Yes') : tr('لا', 'No'),
      voicesLoadedCount: String(state.voices.length),
      arabicVoicesFoundCount: String(arabicVoices.length),
      selectedTtsMode: state.selectedTtsMode,
      selectedVoiceName: state.selectedVoiceName,
      selectedVoiceLang: state.selectedVoiceLang,
      getUserMediaGranted: state.micStream ? tr('نعم', 'Yes') : tr('لا', 'No'),
      speechRecognitionAvailable: state.speechRecognitionAvailable ? tr('نعم', 'Yes') : tr('لا', 'No'),
      mediaRecorderAvailable: state.mediaRecorderAvailable ? tr('نعم', 'Yes') : tr('لا', 'No'),
      currentInputMode: state.currentInputMode,
      lastTranscriptionResult: state.lastTranscriptionResult,
      lastMicError: state.lastMicError,
      lastTtsError: state.lastTtsError,
    };

    Object.entries(diagIds).forEach(([key, id]) => {
      const node = document.getElementById(id);
      if (node) node.textContent = values[key] ?? '-';
    });
    syncControlStates();
  }

  function latestAssistantBubbleText() {
    if (!chatLog) return '';
    const bubbles = Array.from(chatLog.querySelectorAll('.bubble.assistant, .bubble.completion'));
    if (!bubbles.length) return '';
    const latest = bubbles[bubbles.length - 1];
    return (latest.dataset.spokenText || latest.innerText || '').trim();
  }

  function isUserNearBottom(container = chatLog, threshold = 96) {
    if (!container) return true;
    const remaining = container.scrollHeight - container.scrollTop - container.clientHeight;
    return remaining <= threshold;
  }

  function scrollChatToBottom(options = {}) {
    if (!chatLog) return;
    const { force = false, smooth = true } = options;
    if (!force && !isUserNearBottom(chatLog)) return;
    chatLog.scrollTo({
      top: chatLog.scrollHeight,
      behavior: smooth ? 'smooth' : 'auto',
    });
  }

  function renderConversationHistory(container = chatLog) {
    if (!container) return;
    container.dataset.historyMode = 'full';
  }

  function preserveHistoryButFocusLatest(options = {}) {
    renderConversationHistory(chatLog);
    scrollChatToBottom(options);
  }

  function appendChatMessage(role, text, options = {}) {
    if (!chatLog) return null;
    const article = document.createElement('article');
    article.className = `bubble ${role === 'user' ? 'user' : 'assistant'}`;
    article.dataset.role = role === 'user' ? 'user' : 'assistant';
    const paragraph = document.createElement('p');
    paragraph.textContent = text || '';
    article.appendChild(paragraph);
    chatLog.appendChild(article);
    preserveHistoryButFocusLatest({ force: true, smooth: options.smooth !== false });
    return article;
  }

  function normalizeArabicTraitLabels(text) {
    const social = 'التفاعل الاجتماعي';
  const openness = 'الانفتاح على الخبرة';
  return String(text || '')
    .replace(/الانبساط/g, social)
    .replace(/الانفتاح الاجتماعي/g, social)
    .replace(/الانفتاح(?!\s+على\s+الخبرة)/g, openness)
    .replace(/الانفتاح على الأفكار/g, openness);
  }

  function updateTraitLabels(root = document) {
    if (!root || typeof document.createTreeWalker !== 'function') return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((node) => {
      const normalized = normalizeArabicTraitLabels(node.nodeValue);
      if (normalized !== node.nodeValue) node.nodeValue = normalized;
    });
  }

  function bindChatScrollState() {
    if (!chatLog) return;
    chatLog.addEventListener('scroll', () => {
      chatLog.dataset.userNearBottom = isUserNearBottom(chatLog) ? 'true' : 'false';
    }, { passive: true });
    chatLog.dataset.userNearBottom = isUserNearBottom(chatLog) ? 'true' : 'false';
  }

  function stripPromptLeakage(text) {
    const raw = String(text || '');
    const blocked = [
      'the user is asking',
      'target_construct',
      'target_label',
      'known_evidence_summary',
      'avoid_repeating',
      'base_question',
      'write exactly one',
      'do not mention scores',
      'questionnaire mechanics',
      'json with fields',
    ];
    const lower = raw.toLowerCase();
    if (!blocked.some((token) => lower.includes(token))) return raw;
    const withoutJson = raw.replace(/\{[\s\S]*?\}/g, ' ');
    const candidates = withoutJson
      .split(/(?<=[?؟])\s+|\n+/)
      .map((part) => part.replace(/^(the user is asking|question|final answer|student-visible output)\s*:?\s*/i, '').trim())
      .filter((part) => part.includes('?') && !blocked.some((token) => part.toLowerCase().includes(token)));
    return candidates.length ? candidates[candidates.length - 1] : '';
  }

  function sanitizeRenderedAssistantMessages() {
    if (!chatLog) return;
    chatLog.querySelectorAll('.bubble.assistant .bubble-text, .bubble.completion .bubble-text').forEach((node) => {
      const original = node.textContent;
      const cleaned = stripPromptLeakage(original);
      if (cleaned !== original) node.textContent = cleaned || tr('صف موقفًا مدرسيًا حديثًا مرتبطًا بالسؤال السابق، مثل مشروع أو نقاش صفي أو موعد تسليم.', 'Describe one recent school moment related to the question above, such as a project, class discussion, or deadline.');
    });
  }

  function selectBestArabicVoice() {
    const voices = getArabicVoices();
    if (!voices.length) return null;
    const preferredOrder = ['ar-sa-zariyah', 'ar-sa-hamed', 'ar-ae-fatima', 'ar-sa', 'ar-ae', 'ar-eg'];
    const normalized = voices.map((voice) => ({
      voice,
      key: `${String(voice.lang || '').toLowerCase()} ${String(voice.name || '').toLowerCase()}`,
    }));
    for (const preferred of preferredOrder) {
      const match = normalized.find((item) => item.key.includes(preferred));
      if (match) return match.voice;
    }
    return voices[0];
  }

  function loadVoices() {
    if (!state.speechSynthesisSupported) {
      updateDiagnostics();
      return Promise.resolve([]);
    }

    return new Promise((resolve) => {
      const synth = window.speechSynthesis;
      const finish = () => {
        state.voices = synth.getVoices() || [];
        updateTtsSelection();
        updateDiagnostics();
        resolve(state.voices);
      };

      if (synth.getVoices().length) {
        finish();
        return;
      }

      const onVoicesChanged = () => {
        synth.removeEventListener('voiceschanged', onVoicesChanged);
        finish();
      };
      synth.addEventListener('voiceschanged', onVoicesChanged);
      window.setTimeout(onVoicesChanged, 1200);
    });
  }

  function updateTtsSelection() {
    if (!state.speechSynthesisSupported) {
      state.selectedTtsMode = 'server';
      state.selectedVoiceName = 'server-arabic';
      state.selectedVoiceLang = 'ar';
      return;
    }

    const voice = isArabicPage ? selectBestArabicVoice() : state.voices.find((item) => String(item.lang || '').toLowerCase().startsWith('en'));
    if (voice) {
      state.selectedTtsMode = 'browser';
      state.selectedVoiceName = voice.name || 'default';
      state.selectedVoiceLang = voice.lang || (isArabicPage ? 'ar-SA' : 'en-US');
    } else {
      state.selectedTtsMode = 'server';
      state.selectedVoiceName = isArabicPage ? 'server-arabic' : 'server-english';
      state.selectedVoiceLang = isArabicPage ? 'ar' : 'en';
    }
  }

  function prepareArabicSpeechText(text) {
    const cleaned = normalizeArabicTraitLabels(String(text || ''))
      .replace(/<[^>]+>/g, ' ')
      .replace(/\b(K2 Think V2|IPIP-50|Big Five|Student report|Educator summary|Educational conversation|Voice input|Enable voice|Disable voice|Test connection|Arabic|English|TTS|SpeechRecognition|MediaRecorder)\b/gi, ' ')
      .replace(/\bQuestion\s+\d+\s+of\s+\d+\b/gi, ' ')
      .replace(/السؤال\s+[\d٠-٩]+\s+من\s+[\d٠-٩]+/g, ' ')
      .replace(/[A-Za-z][A-Za-z0-9'_-]*/g, ' ')
      .replace(/[0-9]+/g, ' ')
      .replace(/[()[\]{}<>#@*_~=^`|/\\]/g, ' ')
      .replace(/[.!]+/g, ' ')
      .replace(/\s+([؟،؛:])/g, '$1')
      .replace(/\s+/g, ' ')
      .replace(/^[\s:،؛؟.!-]+/g, '')
      .trim();
    return /[\u0600-\u06FF]/.test(cleaned) ? cleaned : '';
  }

  function cleanSpeechText(text, lang) {
    if (lang === 'ar') return prepareArabicSpeechText(text);
    return String(text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  }

  function stopAllSpeech() {
    if (state.speechSynthesisSupported) window.speechSynthesis.cancel();
    if (state.browserAudio) {
      state.browserAudio.pause();
      state.browserAudio.src = '';
      state.browserAudio = null;
    }
  }

  async function speakViaServer(text, lang) {
    const response = await fetch('/api/speak', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, lang }),
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.message || `TTS failed with status ${response.status}`);
    }
    const blob = await response.blob();
    const audioUrl = URL.createObjectURL(blob);
    const audio = new Audio(audioUrl);
    state.browserAudio = audio;
    audio.onended = () => URL.revokeObjectURL(audioUrl);
    await audio.play();
  }

  async function speakText(text, lang) {
    const cleaned = cleanSpeechText(text, lang);
    if (!cleaned) return;
    stopAllSpeech();
    setStatus(tr('جار القراءة الصوتية...', 'Speaking...'), tr('تتم القراءة', 'Speaking'));

    try {
      if (lang === 'ar') {
        const voice = selectBestArabicVoice();
        if (voice && state.speechSynthesisSupported) {
          const utterance = new SpeechSynthesisUtterance(cleaned);
          utterance.lang = voice.lang || 'ar-SA';
          utterance.voice = voice;
          utterance.rate = 0.92;
          utterance.pitch = 1;
          state.selectedTtsMode = 'browser';
          state.selectedVoiceName = voice.name || 'arabic-voice';
          state.selectedVoiceLang = voice.lang || 'ar-SA';
          updateDiagnostics();
          window.speechSynthesis.speak(utterance);
          return;
        }
      }

      await speakViaServer(cleaned, lang);
      state.selectedTtsMode = 'server';
      state.selectedVoiceName = lang === 'ar' ? 'server-arabic' : 'server-english';
      state.selectedVoiceLang = lang;
      updateDiagnostics();
    } catch (error) {
      state.lastTtsError = String(error.message || error);
      updateDiagnostics();
      setStatus(tr('تعذرت القراءة الصوتية', 'Could not speak message'));
    }
  }

  async function ensureMicPermission() {
    if (state.micStream) return true;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      state.lastMicError = 'getUserMedia unavailable';
      updateDiagnostics();
      return false;
    }
    try {
      state.micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      updateDiagnostics();
      return true;
    } catch (error) {
      state.lastMicError = String(error.message || error);
      state.currentInputMode = 'permission-denied';
      updateDiagnostics();
      setStatus(tr('تعذر التقاط الصوت', 'Could not capture audio'));
      return false;
    }
  }

  function appendTranscriptToInput(transcript) {
    const input = document.querySelector('input[name="message"]');
    if (input) input.value = transcript;
  }

  function submitConversationMessage(transcript) {
    appendTranscriptToInput(transcript);
    const form = document.querySelector('.answer-form');
    if (form) form.requestSubmit ? form.requestSubmit() : form.submit();
  }

  function stopListening() {
    if (state.recognition) {
      try {
        state.recognition.stop();
      } catch (error) {
        // Ignore stop races from browser speech recognition.
      }
      state.recognition = null;
    }
    if (state.mediaRecorder && state.mediaRecorder.state !== 'inactive') {
      state.mediaRecorder.stop();
    }
    if (state.micStream) {
      state.micStream.getTracks().forEach((track) => track.stop());
      state.micStream = null;
    }
    state.currentInputMode = 'idle';
    setStatus(tr('جاهز', 'Ready'));
    updateDiagnostics();
  }

  async function recordWithMediaRecorder() {
    if (!state.mediaRecorderAvailable || !(await ensureMicPermission())) return;
    state.currentInputMode = 'recorder';
    state.recorderChunks = [];
    setStatus(tr('جار تسجيل الصوت...', 'Recording audio...'));
    updateDiagnostics();

    const recorder = new MediaRecorder(state.micStream);
    state.mediaRecorder = recorder;
    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) state.recorderChunks.push(event.data);
    };
    recorder.onstop = async () => {
      state.currentInputMode = 'transcribing';
      setStatus(tr('جار تحويل الصوت إلى نص...', 'Transcribing...'));
      updateDiagnostics();
      try {
        const blob = new Blob(state.recorderChunks, { type: recorder.mimeType || 'audio/webm' });
        const formData = new FormData();
        formData.append('audio', blob, 'voice.webm');
        formData.append('lang', isArabicPage ? 'ar' : 'en');
        const response = await fetch('/api/transcribe', { method: 'POST', body: formData });
        const data = await response.json();
        if (!response.ok || !data.ok) throw new Error(data.message || `Transcription failed with status ${response.status}`);
        const transcript = String(data.text || '').trim();
        state.lastTranscriptionResult = transcript || '-';
        submitConversationMessage(transcript);
      } catch (error) {
        state.lastMicError = String(error.message || error);
        setStatus(tr('تعذر تحويل الصوت إلى نص', 'Could not transcribe audio'));
      } finally {
        stopListening();
      }
    };
    recorder.start();
    window.setTimeout(() => {
      if (recorder.state !== 'inactive') recorder.stop();
    }, 10000);
  }

  async function startListening() {
    stopAllSpeech();
    const RecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!RecognitionCtor || !(await ensureMicPermission())) {
      await recordWithMediaRecorder();
      return;
    }

    const recognition = new RecognitionCtor();
    state.recognition = recognition;
    recognition.lang = isArabicPage ? 'ar-SA' : 'en-US';
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      state.currentInputMode = 'recognition';
      setStatus(tr('أستمع الآن...', 'Listening now...'));
      updateDiagnostics();
    };
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => (result[0] && result[0].transcript ? result[0].transcript.trim() : ''))
        .filter(Boolean)
        .join(' ')
        .trim();
      state.lastTranscriptionResult = transcript || '-';
      if (transcript) submitConversationMessage(transcript);
    };
    recognition.onerror = async (event) => {
      state.lastMicError = event.error || 'recognition-error';
      updateDiagnostics();
      await recordWithMediaRecorder();
    };
    recognition.onend = () => {
      state.currentInputMode = 'idle';
      updateDiagnostics();
    };
    recognition.start();
  }

  function bindVoiceToggle() {
    if (!voiceToggle) return;
    voiceToggle.addEventListener('click', async () => {
      state.voiceEnabled = !state.voiceEnabled;
      voiceToggle.textContent = state.voiceEnabled ? tr('إيقاف القراءة الصوتية', 'Disable voice') : tr('تشغيل القراءة الصوتية', 'Enable voice');
      if (state.voiceEnabled) {
        await speakText(latestAssistantBubbleText(), isArabicPage ? 'ar' : 'en');
      } else {
        stopAllSpeech();
      }
    });
  }

  function bindMicToggle() {
    if (!micToggle) return;
    if (!state.speechRecognitionAvailable && !state.mediaRecorderAvailable) {
      micToggle.disabled = true;
      micToggle.textContent = tr('الإجابة الصوتية غير مدعومة', 'Voice input not supported');
      return;
    }
    micToggle.addEventListener('click', startListening);
  }

  function bindInputAutoSubmit() {
    const input = document.querySelector('input[name="message"]');
    if (!input) return;
    input.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && input.value.trim()) {
        event.preventDefault();
        const form = document.querySelector('.answer-form');
        if (form) form.requestSubmit ? form.requestSubmit() : form.submit();
      }
    });
  }

  function bindK2TestButton() {
    if (!k2Button) return;
    k2Button.addEventListener('click', async () => {
      k2Button.disabled = true;
      k2Button.classList.add('is-busy');
      if (k2Status) k2Status.textContent = tr('جار الاختبار...', 'Testing...');
      if (k2Result) k2Result.textContent = '';
      try {
        const response = await fetch('/api/k2/test', { method: 'POST' });
        const data = await response.json();
        if (k2Status) k2Status.textContent = data.ok ? tr('الاتصال ناجح', 'Connection ok') : tr('فشل الاتصال', 'Connection failed');
        if (k2Result) k2Result.textContent = JSON.stringify(data, null, 2);
      } catch (error) {
        if (k2Status) k2Status.textContent = tr('فشل الاختبار', 'Test failed');
        if (k2Result) k2Result.textContent = String(error);
      } finally {
        k2Button.disabled = false;
        k2Button.classList.remove('is-busy');
      }
    });
  }

  function syncControlStates() {
    if (voiceToggle) {
      voiceToggle.classList.toggle('is-active', state.voiceEnabled);
      voiceToggle.setAttribute('aria-pressed', state.voiceEnabled ? 'true' : 'false');
    }
    if (micToggle) {
      const listening = state.currentInputMode !== 'idle';
      micToggle.classList.toggle('is-listening', listening);
      micToggle.setAttribute('aria-pressed', listening ? 'true' : 'false');
    }
  }

  function setButtonBusy(button, busy) {
    if (!button) return;
    if (!button.dataset.originalText) button.dataset.originalText = button.textContent.trim();
    button.disabled = Boolean(busy);
    button.setAttribute('aria-busy', busy ? 'true' : 'false');
    if (busy && button.dataset.submitting) {
      button.textContent = button.dataset.submitting;
    } else if (!busy && button.dataset.originalText) {
      button.textContent = button.dataset.originalText;
    }
  }

  function markInvalidField(field) {
    if (!field) return;
    field.setAttribute('aria-invalid', 'true');
    field.classList.remove('field-shake');
    window.requestAnimationFrame(() => field.classList.add('field-shake'));
    window.setTimeout(() => field.classList.remove('field-shake'), 360);
    field.focus();
  }

  function bindSubmitFeedback() {
    document.querySelectorAll('form').forEach((form) => {
      form.addEventListener('submit', (event) => {
        const button = event.submitter || form.querySelector('button[type="submit"], button:not([type])');
        if (form.classList.contains('answer-form')) {
          const input = form.querySelector('input[name="message"]');
          if (input && !input.value.trim()) {
            event.preventDefault();
            markInvalidField(input);
            return;
          }
          if (input) input.removeAttribute('aria-invalid');
        }
        if (form.dataset.submitted === 'true') {
          event.preventDefault();
          return;
        }
        form.dataset.submitted = 'true';
        setButtonBusy(button, true);
      });
    });
  }

  function bindControlFeedback() {
    if (voiceToggle) {
      voiceToggle.setAttribute('aria-pressed', state.voiceEnabled ? 'true' : 'false');
      voiceToggle.addEventListener('click', () => {
        window.setTimeout(syncControlStates, 0);
      });
    }
    if (micToggle) {
      micToggle.setAttribute('aria-pressed', 'false');
      micToggle.addEventListener('click', () => {
        micToggle.classList.add('is-listening');
        micToggle.setAttribute('aria-pressed', 'true');
      });
    }
  }

  function bindReportTabs() {
    const tabs = Array.from(document.querySelectorAll('[data-report-tab]'));
    const panels = Array.from(document.querySelectorAll('[data-report-panel]'));
    if (!tabs.length || !panels.length) return;
    tabs.forEach((tab) => {
      tab.setAttribute('aria-pressed', tab.classList.contains('active') ? 'true' : 'false');
      tab.addEventListener('click', () => {
        const target = tab.dataset.reportTab;
        tabs.forEach((item) => {
          const active = item === tab;
          item.classList.toggle('active', active);
          item.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        panels.forEach((panel) => {
          panel.classList.toggle('active', panel.dataset.reportPanel === target);
        });
      });
      tab.addEventListener('keydown', (event) => {
        if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
        event.preventDefault();
        const direction = event.key === 'ArrowRight' ? 1 : -1;
        const nextIndex = (tabs.indexOf(tab) + direction + tabs.length) % tabs.length;
        tabs[nextIndex].focus();
        tabs[nextIndex].click();
      });
    });
  }

  function enhanceRevealTiming() {
    document.querySelectorAll('.bubble, .evidence-chip, .summary-card, .trait-card').forEach((node, index) => {
      node.style.animationDelay = `${Math.min(index * 22, 180)}ms`;
    });
  }

  function bindDiagnosticsDisclosure() {
    const diagnostics = document.getElementById('voice-diagnostics');
    if (!diagnostics) return;
    diagnostics.addEventListener('toggle', () => {
      diagnostics.dataset.state = diagnostics.open ? 'open' : 'closed';
    });
  }

  function bindReportPrint() {
    const printButton = document.querySelector('[data-print-report]');
    if (!printButton) return;
    printButton.addEventListener('click', () => {
      window.print();
    });
  }

  function bindButtonPressFeedback() {
    document.querySelectorAll('button, .secondary-link, .final-callout a').forEach((button) => {
      button.addEventListener('pointerdown', () => {
        button.classList.remove('press-pop');
        window.requestAnimationFrame(() => button.classList.add('press-pop'));
      });
      button.addEventListener('animationend', () => button.classList.remove('press-pop'));
    });
  }

  async function initialize() {
    bindVoiceToggle();
    bindMicToggle();
    bindInputAutoSubmit();
    bindK2TestButton();
    bindSubmitFeedback();
    bindControlFeedback();
    bindReportTabs();
    bindDiagnosticsDisclosure();
    bindReportPrint();
    bindButtonPressFeedback();
    bindChatScrollState();
    updateTraitLabels(document);
    sanitizeRenderedAssistantMessages();
    enhanceRevealTiming();
    preserveHistoryButFocusLatest({ force: true, smooth: false });
    updateDiagnostics();
    await loadVoices();
    setStatus(tr('جاهز', 'Ready'));
  }

  window.voiceDebug = {
    state,
    loadVoices,
    getArabicVoices,
    selectBestArabicVoice,
    prepareArabicSpeechText,
    appendChatMessage,
    renderConversationHistory,
    scrollChatToBottom,
    isUserNearBottom,
    preserveHistoryButFocusLatest,
    updateTraitLabels,
    normalizeArabicTraitLabels,
    stripPromptLeakage,
    sanitizeRenderedAssistantMessages,
    speakText,
    startListening,
    stopListening,
  };

  initialize();
})();
