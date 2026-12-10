import { useEffect, useState } from 'react';
import { AppShell, Button, Container, Group, Tabs, Text, Title } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { api } from './api';
import Discover from './Discover';
import Library from './Library';
import Recommendations from './Recommendations';
import SimilarDrawer from './SimilarDrawer';
import UserModal from './UserModal';
import { useCurrentUser } from './useCurrentUser';
import { useLibrary } from './useLibrary';

export default function App() {
  const { user, save, clear } = useCurrentUser();
  const library = useLibrary(user?.user_id);
  const [tab, setTab] = useState('discover');
  const [userModal, { open: openUserModal, close: closeUserModal }] = useDisclosure(false);

  const [similarGame, setSimilarGame] = useState(null);
  const [drawerOpened, { open: openDrawer, close: closeDrawer }] = useDisclosure(false);
  function showSimilar(game) {
    setSimilarGame(game);
    openDrawer();
  }

  // The saved user may have been deleted since the last visit. Only a 404 means
  // that; a dead server shouldn't log anyone out.
  useEffect(() => {
    if (!user) return;
    api.getUser(user.user_id).catch((e) => {
      if (e.status === 404) clear();
    });
  }, []);

  return (
    <AppShell header={{ height: 60 }} padding="md">
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Title order={3}>GameMatch</Title>
          {user ? (
            <Group>
              <Text>{user.username}</Text>
              <Button variant="default" size="xs" onClick={openUserModal}>
                Switch
              </Button>
            </Group>
          ) : (
            <Button onClick={openUserModal}>Choose user</Button>
          )}
        </Group>
      </AppShell.Header>

      <AppShell.Main>
        <Container size="lg">
          <Tabs value={tab} onChange={setTab}>
            <Tabs.List>
              <Tabs.Tab value="discover">Discover</Tabs.Tab>
              <Tabs.Tab value="recs">For you</Tabs.Tab>
              <Tabs.Tab value="library">My library ({library.games.length})</Tabs.Tab>
            </Tabs.List>

            <Tabs.Panel value="discover" pt="md">
              <Discover user={user} library={library} onSimilar={showSimilar} />
            </Tabs.Panel>
            <Tabs.Panel value="recs" pt="md">
              <Recommendations
                user={user}
                library={library}
                active={tab === 'recs'}
                onFindGames={() => setTab('discover')}
                onSimilar={showSimilar}
              />
            </Tabs.Panel>
            <Tabs.Panel value="library" pt="md">
              <Library user={user} library={library} onFindGames={() => setTab('discover')} />
            </Tabs.Panel>
          </Tabs>
        </Container>
      </AppShell.Main>

      <UserModal opened={userModal} onClose={closeUserModal} onSelect={save} />
      <SimilarDrawer
        game={similarGame}
        opened={drawerOpened}
        onClose={closeDrawer}
        user={user}
        library={library}
        onSimilar={showSimilar}
      />
    </AppShell>
  );
}