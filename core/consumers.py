import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Conversation, Message


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.room_group_name = f'chat_{self.conversation_id}'
        self.user = self.scope.get('user')

        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        is_participant = await self.is_participant()
        if not is_participant:
            await self.close()
            return

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

        # Update last_seen
        await self.update_last_seen()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type', 'message')

            if message_type == 'message':
                content = data.get('content', '').strip()
                if not content:
                    return

                message = await self.save_message(content)

                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'chat_message',
                        'message': {
                            'id': message.id,
                            'content': message.content,
                            'sender_id': message.sender_id,
                            'sender_username': message.sender.username,
                            'sender_full_name': message.sender.get_full_name() or message.sender.username,
                            'sender_initials': message.sender.profile.initials(),
                            'sender_color': message.sender.profile.avatar_color,
                            'timestamp': message.timestamp.isoformat(),
                            'is_own': message.sender_id == self.user.id,
                        }
                    }
                )

            elif message_type == 'typing':
                is_typing = data.get('is_typing', False)
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'typing_indicator',
                        'user_id': self.user.id,
                        'username': self.user.username,
                        'is_typing': is_typing,
                    }
                )

        except Exception as e:
            print(f'Error: {e}')

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': event['message'],
        }))

    async def typing_indicator(self, event):
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'typing',
                'username': event['username'],
                'is_typing': event['is_typing'],
            }))

    @database_sync_to_async
    def is_participant(self):
        try:
            conv = Conversation.objects.get(id=self.conversation_id)
            return conv.participants.filter(id=self.user.id).exists()
        except Conversation.DoesNotExist:
            return False

    @database_sync_to_async
    def save_message(self, content):
        conv = Conversation.objects.get(id=self.conversation_id)
        message = Message.objects.create(
            conversation=conv,
            sender=self.user,
            content=content,
        )
        message.read_by.add(self.user)
        # Touch updated_at
        conv.save(update_fields=['updated_at'])
        return message

    @database_sync_to_async
    def update_last_seen(self):
        if hasattr(self.user, 'profile'):
            self.user.profile.last_seen = timezone.now()
            self.user.profile.save(update_fields=['last_seen'])
