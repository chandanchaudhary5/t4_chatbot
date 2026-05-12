import React, { useState, useRef, useEffect } from 'react';
import { sendMessage } from './api.js';

export default function ChatWidget({ endpoint, csrfToken, lang = 'en' }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const listRef = useRef(null);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, busy]);

  const t = (en, fr) => (lang === 'fr' ? fr : en);

  async function handleSubmit(e) {
    e.preventDefault();
    const q = input.trim();
    if (!q || busy) return;
    setMessages((m) => [...m, { role: 'user', text: q }]);
    setInput('');
    setBusy(true);
    try {
      const res = await sendMessage(endpoint, csrfToken, q, lang);
      setMessages((m) => [...m, {
        role: 'bot',
        text: res.answer,
        fallback: res.fallback,
        sources: res.sources || [],
      }]);
    } catch (err) {
      setMessages((m) => [...m, {
        role: 'bot',
        text: t(
          'Please contact support@gov.nu.ca',
          'Veuillez contacter support@gov.nu.ca',
        ),
        fallback: true,
        sources: [],
      }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="t4cb">
      <h3 className="t4cb__title">{t('Ask about jobs', 'Posez une question')}</h3>
      <div className="t4cb__messages" ref={listRef}>
        {messages.map((m, i) => (
          <div key={i} className={`t4cb__msg t4cb__msg--${m.role}`}>
            <div className="t4cb__bubble">{m.text}</div>
            {m.sources && m.sources.length > 0 && (
              <ul className="t4cb__sources">
                {m.sources.map((s, j) => (
                  <li key={j}>
                    <a href={s.url}>{s.title}</a>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
        {busy && (
          <div className="t4cb__msg t4cb__msg--bot" aria-live="polite">
            <div className="t4cb__bubble t4cb__bubble--typing">
              <span className="t4cb__dot"></span>
              <span className="t4cb__dot"></span>
              <span className="t4cb__dot"></span>
            </div>
          </div>
        )}
      </div>
      <form className="t4cb__form" onSubmit={handleSubmit}>
        <input
          className="t4cb__input"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={t(
            'Do not enter personal info. Ask a question…',
            "N'entrez pas d'informations personnelles. Posez une question…",
          )}
          maxLength={1000}
          disabled={busy}
        />
        <button type="submit" className="t4cb__send" disabled={busy || !input.trim()}>
          {t('Send', 'Envoyer')}
        </button>
      </form>
    </div>
  );
}
