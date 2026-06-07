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
  const voiceStatus = document.getElementById('voice-status');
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
    if (voiceStatus) voiceStatus.textContent = message;
    if (voiceStatePill) voiceStatePill.textContent = pillMessage || message;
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
  }

  function latestAssistantBubbleText() {
    if (!chatLog) return '';
    const bubbles = Array.from(chatLog.querySelectorAll('.bubble.assistant, .bubble.completion'));
    return bubbles.length ? bubbles[bubbles.length - 1].innerText.trim() : '';
  }

  function getArabicVoices() {
    return state.voices.filter((voice) => {
      const lang = String(voice.lang || '').toLowerCase();
      const name = String(voice.name || '').toLowerCase();
      return lang.startsWith('ar') || name.includes('arabic');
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
    const cleaned = String(text || '')
      .replace(/<[^>]+>/g, ' ')
      .replace(/\b(K2 Think V2|IPIP-50|Big Five|Student report|Educator summary|Educational conversation|Voice input|Enable voice|Disable voice|Test connection|Arabic|English|TTS|SpeechRecognition|MediaRecorder)\b/gi, ' ')
      .replace(/\bQuestion\s+\d+\s+of\s+\d+\b/gi, ' ')
      .replace(/السؤال\s+[\d٠-٩]+\s+من\s+[\d٠-٩]+/g, ' ')
      .replace(/[A-Za-z][A-Za-z0-9'’_-]*/g, ' ')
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
    setStatus(tr('جارٍ النطق...', 'Speaking...'), tr('يتحدث', 'Speaking'));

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
      setStatus(tr('تعذر نطق الرسالة', 'Could not speak message'));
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
        // ignore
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
    setStatus(tr('جارٍ تسجيل الصوت...', 'Recording audio...'));
    updateDiagnostics();

    const recorder = new MediaRecorder(state.micStream);
    state.mediaRecorder = recorder;
    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) state.recorderChunks.push(event.data);
    };
    recorder.onstop = async () => {
      state.currentInputMode = 'transcribing';
      setStatus(tr('جارٍ التفريغ...', 'Transcribing...'));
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
        setStatus(tr('تعذر تفريغ الصوت', 'Could not transcribe audio'));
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
      voiceToggle.textContent = state.voiceEnabled ? tr('إيقاف الصوت', 'Disable voice') : tr('تشغيل الصوت', 'Enable voice');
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
      micToggle.textContent = tr('الإدخال الصوتي غير مدعوم', 'Voice input not supported');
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
      if (k2Status) k2Status.textContent = tr('جارٍ الاختبار...', 'Testing...');
      if (k2Result) k2Result.textContent = '';
      try {
        const response = await fetch('/api/k2/test', { method: 'POST' });
        const data = await response.json();
        if (k2Status) k2Status.textContent = data.ok ? tr('الاتصال ناجح', 'Connection ok') : tr('فشل الاتصال', 'Connection failed');
        if (k2Result) k2Result.textContent = JSON.stringify(data, null, 2);
      } catch (error) {
        if (k2Status) k2Status.textContent = tr('فشل الاختبار', 'Test failed');
        if (k2Result) k2Result.textContent = String(error);
      }
    });
  }

  async function initialize() {
    bindVoiceToggle();
    bindMicToggle();
    bindInputAutoSubmit();
    bindK2TestButton();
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
    speakText,
    startListening,
    stopListening,
  };

  initialize();
})();
