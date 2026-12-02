/**
 * Helper to open or download authenticated media and documents.
 */
export const openAuthenticatedUrl = (url: string): void => {
  const token = localStorage.getItem('riskia_token');
  const separator = url.includes('?') ? '&' : '?';
  const finalUrl = token ? `${url}${separator}token=${encodeURIComponent(token)}` : url;
  window.open(finalUrl, '_blank');
};
