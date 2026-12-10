export function upsertGame(games, saved) {
  const exists = games.some((g) => g.app_id === saved.app_id);
  return exists
    ? games.map((g) => (g.app_id === saved.app_id ? { ...g, weight: saved.weight } : g))
    : [...games, { app_id: saved.app_id, name: saved.name, weight: saved.weight }];
}

export function removeGame(games, appId) {
  return games.filter((g) => g.app_id !== appId);
}

// app_id -> weight, for showing a game's current rating on any screen
export function ratingsById(games) {
  return new Map(games.map((g) => [g.app_id, g.weight]));
}
export function librarySignature(games) {
  return games.map((g) => `${g.app_id}:${g.weight}`).sort().join(',');
}