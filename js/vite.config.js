import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

// Library mode with IIFE wrapper: the bundle's top-level `let`/`const`
// declarations stay inside the IIFE, so if Drupal/PWA/aggregation ever
// evaluates the script twice in the same global scope, there's no
// "Identifier 'dl' has already been declared" SyntaxError.
export default defineConfig({
  plugins: [react()],
  // Library mode does NOT auto-substitute `process.env.NODE_ENV` the way
  // application mode does. React's production runtime branches reference
  // it directly, so without this define the browser throws
  // "ReferenceError: process is not defined" on load.
  define: {
    'process.env.NODE_ENV': JSON.stringify('production'),
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    lib: {
      entry: resolve(__dirname, 'src/index.jsx'),
      name: 'T4Chatbot',
      formats: ['iife'],
      fileName: () => 'chat-widget.js',
    },
    rollupOptions: {
      output: {
        assetFileNames: 'chat-widget[extname]',
      },
    },
  },
});
