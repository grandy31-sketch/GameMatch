import { useEffect, useState } from 'react';
import { Modal, Select, TextInput, Button, Stack, Divider } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { api } from './api';

const showError = (e) => notifications.show({ color: 'red', message: e.message });

export default function UserModal({ opened, onClose, onSelect }) {
  const [users, setUsers] = useState([]);
  const [username, setUsername] = useState('');

  useEffect(() => {
    if (opened) api.listUsers().then(setUsers).catch(showError);
  }, [opened]);

  async function create() {
    try {
      const user = await api.createUser(username);
      onSelect(user);
      setUsername('');
      onClose();
    } catch (e) {
      showError(e);
    }
  }

  return (
    <Modal opened={opened} onClose={onClose} title="Who are you?" centered>
      <Stack>
        <Select
          label="Existing user"
          placeholder={users.length ? 'Pick a user' : 'No users yet'}
          data={users.map((u) => ({ value: String(u.user_id), label: u.username }))}
          onChange={(value) => {
            const user = users.find((u) => String(u.user_id) === value);
            if (user) {
              onSelect(user);
              onClose();
            }
          }}
        />
        <Divider label="or" />
        <TextInput
          label="New username"
          value={username}
          onChange={(e) => setUsername(e.currentTarget.value)}
        />
        <Button onClick={create} disabled={!username.trim()}>
          Create and continue
        </Button>
      </Stack>
    </Modal>
  );
}