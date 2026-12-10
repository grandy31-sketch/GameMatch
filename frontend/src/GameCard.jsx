import { useState } from 'react';
import { AspectRatio, Card, Center, Image, Stack, Text } from '@mantine/core';
import { coverUrls } from './steamImages';
export const GRID = { base: 1, xs: 2, md: 3, lg: 4 };

export default function GameCard({ game, actions }) {
  const sources = coverUrls(game.app_id);
  const [attempt, setAttempt] = useState(0);        // which cover URL we're on
  const failed = attempt >= sources.length;

  return (
    <Card withBorder padding="sm" radius="md">
      <Card.Section>
        <AspectRatio ratio={460 / 215}>
          {failed ? (
            <Center bg="dark.6">
              <Text size="xl" fw={700} c="dimmed">
                {game.name.charAt(0)}
              </Text>
            </Center>
          ) : (
            <Image
              src={sources[attempt]}
              alt={game.name}
              loading="lazy"
              onError={() => setAttempt((a) => a + 1)}
            />
          )}
        </AspectRatio>
      </Card.Section>

      <Stack gap="xs" mt="sm">
        <Text fw={500} lineClamp={2}>
          {game.name}
        </Text>
        {actions}
      </Stack>
    </Card>
  );
}