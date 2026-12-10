import { Alert, Drawer, SimpleGrid, Skeleton } from '@mantine/core';
import { api } from './api';
import GameActions from './GameActions';
import GameCard from './GameCard';
import { useFetch } from './useFetch';

const COLS = { base: 1, sm: 2 };

export default function SimilarDrawer({ game, opened, onClose, user, library, onSimilar }) {
  const similar = useFetch(
    () => api.similar(game.app_id, 12),
    `similar:${game?.app_id}`,
    opened && !!game,
  );

  return (
    <Drawer
      opened={opened}
      onClose={onClose}
      position="right"
      size="xl"
      title={game ? `Similar to ${game.name}` : ''}
    >
      {similar.error && <Alert color="red">{similar.error}</Alert>}
      {similar.loading && (
        <SimpleGrid cols={COLS}>
          {Array.from({ length: 4 }, (_, i) => (
            <Skeleton key={i} height={240} radius="md" />
          ))}
        </SimpleGrid>
      )}
      {similar.data && (
        <SimpleGrid cols={COLS}>
          {similar.data.map((g) => (
            <GameCard
              key={g.app_id}
              game={g}
              actions={
                <GameActions game={g} user={user} library={library} onSimilar={onSimilar} />
              }
            />
          ))}
        </SimpleGrid>
      )}
    </Drawer>
  );
}