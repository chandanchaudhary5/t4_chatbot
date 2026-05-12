import React from 'react';
import { createRoot } from 'react-dom/client';
import ChatWidget from './ChatWidget.jsx';
import './styles.css';

function init() {
  const el = document.getElementById('t4-chatbot-root');
  if (!el) return;
  const endpoint = el.dataset.endpoint || '/api/t4cb/chat';
  const csrf     = el.dataset.csrf || '';
  const lang     = el.dataset.lang || 'en';
  createRoot(el).render(
    <ChatWidget endpoint={endpoint} csrfToken={csrf} lang={lang} />
  );
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}
