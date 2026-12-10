import { useState } from 'react';

const KEY = 'gamematch.user';

export function useCurrentUser() {
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(KEY));
    } catch {
      return null;
    }
  });

  const save = (u) => {
    setUser(u);
    localStorage.setItem(KEY, JSON.stringify(u));
  };
  const clear = () => {
    setUser(null);
    localStorage.removeItem(KEY);
  };

  return { user, save, clear };
}