import { useEffect, useState } from 'react';
import { notifications } from '@mantine/notifications';
import { api } from './api';
import { removeGame, upsertGame } from './libraryState';

const showError = (e) => notifications.show({ color: 'red', message: e.message });

export function useLibrary(userId) {
  const [games, setGames] = useState([]);
  const [loading, setLoading] = useState(false);

  // Load the library whenever the user changes
  useEffect(() => {
    setGames([]);
    if (userId == null) {
      setLoading(false);
      return;
    }
    let ignore = false;
    setLoading(true);
    api
      .listGames(userId)
      .then((data) => {
        if (!ignore) setGames(data);
      })
      .catch((e) => {
        if (!ignore) showError(e);
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, [userId]);

  // Add a game or change its rating (the API's PUT does both)
  async function rate(game, weight) {
    const isNew = !games.some((g) => g.app_id === game.app_id);
    try {
      const saved = await api.setGame(userId, game.app_id, weight);
      setGames((prev) => upsertGame(prev, saved));
      if (isNew) {
        notifications.show({ color: 'green', message: `Added ${saved.name} to your library` });
      }
    } catch (e) {
      showError(e);
    }
  }

  async function remove(game) {
    try {
      await api.removeGame(userId, game.app_id);
      setGames((prev) => removeGame(prev, game.app_id));
    } catch (e) {
      showError(e);
    }
  }

  return { games, loading, rate, remove };
}   