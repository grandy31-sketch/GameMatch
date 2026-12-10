async function request(path, { method = 'GET', body } = {}) {
  let res;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error('Could not reach the server. Is the API running?');
  }

  if (res.status === 204) return null;                  // successful DELETE: no body
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = new Error(data?.error ?? `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request('/health'),
  searchGames: (q, limit = 10) =>
    request(`/games/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  similar: (appId, n = 10) => request(`/games/${appId}/similar?n=${n}`),
  listUsers: () => request('/users'),
  createUser: (username) => request('/users', { method: 'POST', body: { username } }),
  getUser: (id) => request(`/users/${id}`),
  deleteUser: (id) => request(`/users/${id}`, { method: 'DELETE' }),
  listGames: (id) => request(`/users/${id}/games`),
  setGame: (id, appId, weight) =>
    request(`/users/${id}/games/${appId}`, { method: 'PUT', body: { weight } }),
  removeGame: (id, appId) => request(`/users/${id}/games/${appId}`, { method: 'DELETE' }),
  recommendations: (id, n = 10) => request(`/users/${id}/recommendations?n=${n}`)
};