import { Button, Group, Rating } from '@mantine/core';

export default function GameActions({ game, user, library, onSimilar }) {
  const saved = library.games.find((item) => item.app_id === game.app_id);

  return (
    <Group gap="xs" wrap="nowrap" justify="space-between">
      <Rating
        value={saved?.weight ?? 0}
        disabled={!user}
        onChange={(value) => library.rate(game, value)}
        aria-label={`Rate ${game.name}`}
      />
      <Button
        variant="subtle"
        size="xs"
        onClick={() => onSimilar(game)}
      >
        Similar
      </Button>
    </Group>
  );
}