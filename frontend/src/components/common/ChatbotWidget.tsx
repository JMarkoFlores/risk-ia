import React, { useState, useRef, useEffect } from 'react';
import {
  Bot,
  X,
  Send,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Sparkles,
  RotateCcw,
  Sun,
  Moon,
  Languages,
} from 'lucide-react';
import api from '../../api/client';
import { useTheme } from '../../context/ThemeContext';
import { useLanguage } from '../../context/LanguageContext';

interface ChatAction {
  type: 'set_theme' | 'set_language';
  value: string;
}

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  provider?: string;
  actions?: ChatAction[];
}

export const ChatbotWidget: React.FC = () => {
  const { theme, setTheme } = useTheme();
  const { lang, setLang, t } = useLanguage();

  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [groqConfigured, setGroqConfigured] = useState<boolean | null>(null);
  const [voiceError, setVoiceError] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>(() => [
    {
      id: 'welcome',
      role: 'assistant',
      content: t('chat.welcome'),
      provider: 'system',
    },
  ]);

  const recognitionRef = useRef<any>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  // Sync welcome message if it is the only message and language changed
  useEffect(() => {
    setMessages((prev) => {
      if (prev.length === 1 && prev[0].id === 'welcome') {
        return [{ ...prev[0], content: t('chat.welcome') }];
      }
      return prev;
    });
  }, [lang, t]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isOpen]);

  useEffect(() => {
    if (!isOpen || groqConfigured !== null) return;
    api
      .get('/chat/status')
      .then((res) => setGroqConfigured(Boolean(res.data?.groq_configured)))
      .catch(() => setGroqConfigured(false));
  }, [isOpen, groqConfigured]);

  useEffect(() => {
    return () => {
      try {
        recognitionRef.current?.stop();
        window.speechSynthesis?.cancel();
      } catch {
        // ignore cleanup errors
      }
    };
  }, []);

  const speakText = (text: string, targetLang: 'es' | 'en') => {
    if (!ttsEnabled || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    try {
      window.speechSynthesis.cancel();
      const plain = text.replace(/[*_`#]/g, '').trim();
      if (!plain) return;
      const utter = new SpeechSynthesisUtterance(plain);
      utter.lang = targetLang === 'en' ? 'en-US' : 'es-ES';
      utter.rate = 1.03;
      window.speechSynthesis.speak(utter);
    } catch {
      // ignore TTS failures
    }
  };

  const sendMessage = async (rawText: string, fromVoice = false) => {
    const trimmed = rawText.trim();
    if (!trimmed || loading) return;

    setVoiceError('');
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: trimmed,
    };

    const historyPayload = messages
      .filter((m) => m.id !== 'welcome')
      .slice(-8)
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const resp = await api.post('/chat', {
        message: trimmed,
        history: historyPayload,
        current_theme: theme,
        current_language: lang,
      });

      const data = resp.data;
      const actions: ChatAction[] = Array.isArray(data.actions) ? data.actions : [];
      if (typeof data.groq_configured === 'boolean') {
        setGroqConfigured(data.groq_configured);
      }

      let resultingLang: 'es' | 'en' = lang;
      for (const act of actions) {
        if (act.type === 'set_theme' && (act.value === 'dark' || act.value === 'light')) {
          setTheme(act.value);
        } else if (act.type === 'set_language' && (act.value === 'es' || act.value === 'en')) {
          setLang(act.value);
          resultingLang = act.value;
        }
      }

      const botMsg: ChatMessage = {
        id: `a-${Date.now()}`,
        role: 'assistant',
        content: data.reply,
        provider: data.provider,
        actions,
      };
      setMessages((prev) => [...prev, botMsg]);

      if (fromVoice || ttsEnabled) {
        speakText(data.reply, resultingLang);
      }
    } catch (err: any) {
      const errTxt =
        err?.response?.data?.detail ||
        (lang === 'en'
          ? 'Could not reach the assistant backend. Please try again.'
          : 'No se pudo conectar con el servidor del asistente. Intenta nuevamente.');
      setMessages((prev) => [
        ...prev,
        { id: `e-${Date.now()}`, role: 'assistant', content: errTxt, provider: 'error' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const toggleVoiceInput = () => {
    setVoiceError('');
    if (isListening) {
      try {
        recognitionRef.current?.stop();
      } catch {
        // ignore
      }
      setIsListening(false);
      return;
    }

    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      setVoiceError(t('chat.voiceUnsupported'));
      return;
    }

    try {
      window.speechSynthesis?.cancel();
      const recognition = new SpeechRec();
      recognition.lang = lang === 'en' ? 'en-US' : 'es-ES';
      recognition.interimResults = true;
      recognition.continuous = false;

      let finalTranscript = '';

      recognition.onstart = () => {
        setIsListening(true);
      };

      recognition.onresult = (event: any) => {
        let interim = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const piece = event.results[i][0]?.transcript || '';
          if (event.results[i].isFinal) {
            finalTranscript += piece + ' ';
          } else {
            interim += piece;
          }
        }
        setInput((finalTranscript + interim).trim());
      };

      recognition.onerror = (event: any) => {
        setIsListening(false);
        if (event.error && event.error !== 'aborted') {
          setVoiceError(
            lang === 'en'
              ? `Voice error: ${event.error}`
              : `Error de micrófono: ${event.error}`,
          );
        }
      };

      recognition.onend = () => {
        setIsListening(false);
        const textToSend = finalTranscript.trim();
        if (textToSend) {
          sendMessage(textToSend, true);
        }
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch {
      setIsListening(false);
      setVoiceError(t('chat.voiceUnsupported'));
    }
  };

  const handleReset = () => {
    window.speechSynthesis?.cancel();
    setMessages([
      {
        id: 'welcome',
        role: 'assistant',
        content: t('chat.welcome'),
        provider: 'system',
      },
    ]);
  };

  const suggestions = [
    t('chat.suggestion1'),
    t('chat.suggestion2'),
    t('chat.suggestion3'),
    t('chat.suggestion4'),
  ];

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col items-end">
      {isOpen && (
        <div className="mb-3 w-[360px] sm:w-[410px] h-[540px] max-h-[80vh] bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl flex flex-col overflow-hidden">
          {/* Header */}
          <div className="px-4 py-3 bg-slate-950 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center space-x-2.5">
              <div className="p-2 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-400">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center space-x-2">
                  <h3 className="text-xs font-bold text-white">{t('chat.title')}</h3>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[9px] font-bold border ${
                      groqConfigured
                        ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                        : 'bg-amber-500/15 text-amber-400 border-amber-500/30'
                    }`}
                  >
                    {groqConfigured ? t('chat.groqActive') : t('chat.groqPending')}
                  </span>
                </div>
                <p className="text-[10px] text-slate-400">{t('chat.subtitle')}</p>
              </div>
            </div>

            <div className="flex items-center space-x-1">
              <button
                type="button"
                onClick={() => {
                  if (ttsEnabled) window.speechSynthesis?.cancel();
                  setTtsEnabled((v) => !v);
                }}
                title={ttsEnabled ? t('chat.ttsOn') : t('chat.ttsOff')}
                className="p-1.5 rounded-lg text-slate-400 hover:text-sky-400 hover:bg-slate-800 transition-colors"
              >
                {ttsEnabled ? <Volume2 className="w-4 h-4 text-sky-400" /> : <VolumeX className="w-4 h-4" />}
              </button>
              <button
                type="button"
                onClick={handleReset}
                title={lang === 'en' ? 'Clear chat' : 'Limpiar chat'}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => {
                  window.speechSynthesis?.cancel();
                  setIsOpen(false);
                }}
                title={t('common.close')}
                className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-slate-800 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-slate-900/70">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-line shadow-sm ${
                    msg.role === 'user'
                      ? 'bg-emerald-600 text-white rounded-br-sm'
                      : 'bg-slate-950 border border-slate-800 text-slate-200 rounded-bl-sm'
                  }`}
                >
                  {msg.content}
                </div>
                {msg.actions && msg.actions.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-1.5">
                    {msg.actions.map((act, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-sky-500/15 text-sky-300 border border-sky-500/30"
                      >
                        {act.type === 'set_theme' ? (
                          act.value === 'dark' ? <Moon className="w-3 h-3" /> : <Sun className="w-3 h-3" />
                        ) : (
                          <Languages className="w-3 h-3" />
                        )}
                        <span>
                          {act.type === 'set_theme'
                            ? act.value === 'dark'
                              ? t('common.darkMode')
                              : t('common.lightMode')
                            : act.value === 'en'
                            ? 'English'
                            : 'Español'}
                        </span>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="flex items-start">
                <div className="px-3.5 py-2 rounded-2xl bg-slate-950 border border-slate-800 text-xs text-slate-400 flex items-center space-x-2">
                  <Sparkles className="w-3.5 h-3.5 text-emerald-400 animate-spin" />
                  <span>{lang === 'en' ? 'Thinking with GroqCloud...' : 'Consultando GroqCloud y BD...'}</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Quick suggestions */}
          <div className="px-3 py-2 border-t border-slate-800/80 bg-slate-950/60 flex gap-1.5 overflow-x-auto">
            {suggestions.map((sug, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => sendMessage(sug, false)}
                disabled={loading}
                className="px-2.5 py-1 rounded-full bg-slate-900 hover:bg-slate-800 border border-slate-700 text-[10px] text-slate-300 whitespace-nowrap transition-colors"
              >
                {sug}
              </button>
            ))}
          </div>

          {voiceError && (
            <div className="px-3 py-1 bg-rose-950/50 border-t border-rose-500/30 text-[10px] text-rose-300">
              {voiceError}
            </div>
          )}

          {/* Input & Voice Controls */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage(input, false);
            }}
            className="p-3 bg-slate-950 border-t border-slate-800 flex items-center space-x-2"
          >
            <button
              type="button"
              onClick={toggleVoiceInput}
              title={isListening ? t('chat.voiceStop') : t('chat.voiceStart')}
              className={`p-2 rounded-xl border transition-all flex-shrink-0 ${
                isListening
                  ? 'bg-rose-600 text-white border-rose-400 animate-pulse shadow-lg shadow-rose-600/30'
                  : 'bg-slate-900 hover:bg-slate-800 text-sky-400 border-slate-700'
              }`}
            >
              {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            </button>

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={isListening ? t('chat.listening') : t('chat.placeholder')}
              className="flex-1 bg-slate-900 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
            />

            <button
              type="submit"
              disabled={loading || !input.trim()}
              title={t('chat.send')}
              className="p-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white disabled:opacity-40 transition-colors flex-shrink-0"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}

      {/* Floating Toggle Button */}
      <button
        type="button"
        onClick={() => setIsOpen((v) => !v)}
        title={t('chat.openTooltip')}
        className="h-13 px-4 py-3 rounded-full bg-gradient-to-r from-emerald-600 to-sky-600 hover:from-emerald-500 hover:to-sky-500 text-white shadow-2xl shadow-emerald-600/30 border border-emerald-400/40 flex items-center space-x-2 transition-all"
      >
        <Bot className="w-5 h-5" />
        <span className="text-xs font-bold hidden sm:inline">RiskIA Chat</span>
        <Mic className="w-3.5 h-3.5 opacity-80" />
      </button>
    </div>
  );
};
