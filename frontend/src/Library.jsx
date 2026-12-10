import { Button, Rating, SimpleGrid, Skeleton, Stack, Text } from '@mantine/core';
import GameCard, { GRID } from './GameCard';

export default function Library({ user, library, onFindGames }) {
  if (!user) return <Text c="dimmed">Choose a user to see your library.</Text>;

  if (library.loading) {
    return (
      <SimpleGrid cols={GRID}>
        {Array.from({ length: 4 }, (_, i) => (
          <Skeleton key={i} height={240} radius="md" />
        ))}
      </SimpleGrid>
    );
  }

  if (library.games.length === 0) {
    return (
      <Stack align="flex-start">
        <Text c="dimmed">
          Your library is empty. Add a few games you like to get recommendations.
        </Text>
        <Button onClick={onFindGames}>Find games</Button>
      </Stack>
    );
  }

  return (
    <SimpleGrid cols={GRID}>
      {library.games.map((g) => (
        <GameCard
          key={g.app_id}
          game={g}
          actions={
            <>
              <Rating value={g.weight} onChange={(v) => library.rate(g, v)} />
              <Button variant="subtle" color="red" size="xs" onClick={() => library.remove(g)}>
                Remove
              </Button>
            </>
          }
        />
      ))}
    </SimpleGrid>
  );
}