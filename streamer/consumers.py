# streamer/consumers.py
import json
import time
from channels.generic.websocket import AsyncWebsocketConsumer

# Tracks users and designated host per room
ROOM_DATA = {} # Format: { room_id: { 'host_channel': str, 'users': {} } }

class VideoSyncConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'sync_room_{self.room_id}'
        self.user = self.scope.get('user')
        self.username = self.user.username if self.user and self.user.is_authenticated else f"User_{self.channel_name[-4:]}"

        # Initialize room state if empty
        if self.room_id not in ROOM_DATA:
            ROOM_DATA[self.room_id] = {
                'host_channel': self.channel_name, # First connected user becomes Host
                'users': {}
            }

        # If host disconnected earlier, assign new host
        if not ROOM_DATA[self.room_id]['host_channel']:
            ROOM_DATA[self.room_id]['host_channel'] = self.channel_name

        is_host = (self.channel_name == ROOM_DATA[self.room_id]['host_channel'])

        ROOM_DATA[self.room_id]['users'][self.channel_name] = {
            'username': self.username,
            'status': 'connected',
            'is_host': is_host
        }

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        # Immediately send role assignment directly to THIS connected user
        await self.send(text_data=json.dumps({
            'action': 'assign_role',
            'is_host': is_host
        }))

        # Broadcast updated user list to everyone
        await self.broadcast_user_list()

    async def disconnect(self, close_code):
        if self.room_id in ROOM_DATA:
            if self.channel_name in ROOM_DATA[self.room_id]['users']:
                del ROOM_DATA[self.room_id]['users'][self.channel_name]

            # If host disconnected, promote next user to Host
            if ROOM_DATA[self.room_id]['host_channel'] == self.channel_name:
                remaining_channels = list(ROOM_DATA[self.room_id]['users'].keys())
                if remaining_channels:
                    new_host = remaining_channels[0]
                    ROOM_DATA[self.room_id]['host_channel'] = new_host
                    ROOM_DATA[self.room_id]['users'][new_host]['is_host'] = True
                    
                    # Notify new host channel
                    await self.channel_layer.send(new_host, {
                        'type': 'role_update',
                        'is_host': True
                    })

        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        await self.broadcast_user_list()

    async def role_update(self, event):
        await self.send(text_data=json.dumps({
            'action': 'assign_role',
            'is_host': event['is_host']
        }))

    async def receive(self, text_data):
        data = json.loads(text_data)
        action = data.get('action')

        if action == 'ping':
            await self.send(text_data=json.dumps({
                'action': 'pong',
                'client_timestamp': data.get('client_timestamp'),
                'server_timestamp': time.time() * 1000
            }))
            return

        if action == 'chat_message':
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'broadcast_chat',
                    'username': self.username,
                    'message': data.get('message'),
                    'timestamp_tag': data.get('timestamp_tag')
                }
            )
            return

        if action == 'update_status':
            if self.room_id in ROOM_DATA and self.channel_name in ROOM_DATA[self.room_id]['users']:
                ROOM_DATA[self.room_id]['users'][self.channel_name]['status'] = data.get('status')
                await self.broadcast_user_list()
            return

        # Broadcast sync commands (Only accept sync events coming from the Host)
        if ROOM_DATA.get(self.room_id, {}).get('host_channel') == self.channel_name:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'broadcast_sync',
                    'action': action,
                    'time': data.get('time'),
                    'server_timestamp': time.time() * 1000,
                    'sender': self.channel_name
                }
            )

    async def broadcast_user_list(self):
        users = list(ROOM_DATA.get(self.room_id, {}).get('users', {}).values())
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'presence_update',
                'users': users
            }
        )

    async def presence_update(self, event):
        await self.send(text_data=json.dumps({
            'action': 'presence_update',
            'users': event['users']
        }))

    async def broadcast_chat(self, event):
        await self.send(text_data=json.dumps({
            'action': 'chat_message',
            'username': event['username'],
            'message': event['message'],
            'timestamp_tag': event['timestamp_tag']
        }))

    async def broadcast_sync(self, event):
        await self.send(text_data=json.dumps({
            'action': event['action'],
            'time': event['time'],
            'server_timestamp': event['server_timestamp'],
            'sender': event['sender']
        }))