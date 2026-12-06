// AlphaQuant AI - Shared Core Utilities

export function escapeHTML(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export async function fetchJSON(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`API HTTP Error ${response.status}: ${response.statusText}`);
  }
  return await response.json();
}

export function isDataEmpty(data) {
  if (data === null || data === undefined) return true;
  if (Array.isArray(data)) return data.length === 0;
  if (typeof data === 'object') {
    if (data.positions && Array.isArray(data.positions) && data.positions.length === 0) return true;
    if (data.signals && Array.isArray(data.signals) && data.signals.length === 0) return true;
    return Object.keys(data).length === 0;
  }
  return false;
}
