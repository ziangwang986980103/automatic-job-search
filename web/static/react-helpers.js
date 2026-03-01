// Bridge CDN globals to ES module imports for app.js
if (typeof React === 'undefined' || typeof ReactDOM === 'undefined' || typeof htm === 'undefined') {
  document.getElementById('root').textContent = 'Failed to load dependencies. Please refresh.';
  throw new Error('Required CDN globals (React, ReactDOM, htm) not found');
}

const { useState, useEffect, useRef, useCallback } = React;
const { createRoot } = ReactDOM;
const html = htm.bind(React.createElement);

export { html, createRoot, useState, useEffect, useRef, useCallback };
