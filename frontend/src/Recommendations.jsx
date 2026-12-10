import { Alert, Button, SimpleGrid, Skeleton, Stack, Text } from '@mantine/core';
import { api } from './api';
import GameActions from './GameActions';
import GameCard, { GRID } from './GameCard';
import { librarySignature } from './libraryState';
import { useFetch } from './useFetch';

export default function Recommendations({ user, library, active, onFindGames, onSimilar }) {
  // Fetch only when this tab is showing and there's something to base it on
  const canFetch = active && !!user && !library.loading && library.games.length > 0;
  const recs = useFetch(
    () => api.recommendations(user.user_id, 12),
    `recs:${user?.user_id}:${librarySignature(library.games)}`,   // refetch when the library changes
    canFetch,
  );

  if (!user) return <Text c="dimmed">Choose a user to get recommendations.</Text>;

  if (!library.loading && library.games.length === 0) {
    return (
      <Stack align="flex-start">
        <Text c="dimmed">Rate a few games you like and recommendations will appear here.</Text>
        <Button onClick={onFindGames}>Find games</Button>
      </Stack>
    );
  }

  if (recs.error) return <Alert color="red">{recs.error}</Alert>;

  if (library.loading || recs.loading || !recs.data) {
    return (
      <SimpleGrid cols={GRID}>
        {Array.from({ length: 8 }, (_, i) => (
          <Skeleton key={i} height={240} radius="md" />
        ))}
      </SimpleGrid>
    );
  }

  return (
    <SimpleGrid cols={GRID}>
      {recs.data.map((g) => (
        <GameCard
          key={g.app_id}
          game={g}
          actions={
            <>
              <Text size="xs" c="dimmed">
                {Math.round(g.similarity * 100)}% match
              </Text>
              <GameActions game={g} user={user} library={library} onSimilar={onSimilar} />
            </>
          }
        />
      ))}
    </SimpleGrid>
  );
}