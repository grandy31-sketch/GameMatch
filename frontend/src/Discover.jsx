import { useEffect, useState } from 'react';
import { Alert, SimpleGrid, Skeleton, Stack, Text, TextInput } from '@mantine/core';
import { useDebouncedValue } from '@mantine/hooks';
import { api } from './api';
import GameActions from './GameActions';
import GameCard, { GRID } from './GameCard';
export default function Discover({ user, library, onSimilar }) {
  const [query, setQuery] = useState('');
  const [debounced] = useDebouncedValue(query, 300);
  const [games, setGames] = useState(null);          // null = nothing searched yet
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const q = debounced.trim();
    if (!q) {
      setGames(null);
      setError(null);
      setLoading(false);
      return;
    }

    let ignore = false;   // set when a newer search starts, so a slow old reply can't overwrite it
    setLoading(true);
    api
      .searchGames(q, 24)
      .then((data) => {
        if (!ignore) {
          setGames(data);
          setError(null);
        }
      })
      .catch((e) => {
        if (!ignore) setError(e.message);
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [debounced]);

  return (
    <Stack>
      <TextInput
        size="md"
        placeholder="Search for a game..."
        value={query}
        onChange={(e) => setQuery(e.currentTarget.value)}
      />

      {error && <Alert color="red">{error}</Alert>}

      {loading && (
        <SimpleGrid cols={GRID}>
          {Array.from({ length: 8 }, (_, i) => (
            <Skeleton key={i} height={190} radius="md" />
          ))}
        </SimpleGrid>
      )}

      {!loading && !error && games === null && (
        <Text c="dimmed">Search for a game you like to get started.</Text>
      )}
      {!loading && !error && games?.length === 0 && (
        <Text c="dimmed">No games found for "{debounced.trim()}".</Text>
      )}
      {!loading && !error && games?.length > 0 && (
        <SimpleGrid cols={GRID}>
          {games.map((g) => (
        <GameCard
        key={g.app_id}
        game={g}
        actions={<GameActions game={g} user={user} library={library} onSimilar={onSimilar} />}
        />  
        ))}
        </SimpleGrid>
      )}
    </Stack>
  );
}