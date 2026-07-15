from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar_color = models.CharField(max_length=7, default='#007AFF')
    bio = models.TextField(max_length=200, blank=True, default='')
    last_seen = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.user.username

    def is_online(self):
        return (timezone.now() - self.last_seen).total_seconds() < 120

    def initials(self):
        name = self.user.get_full_name() or self.user.username
        parts = name.strip().split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return name[:2].upper()


class Conversation(models.Model):
    PRIVATE = 'private'
    GROUP = 'group'
    TYPE_CHOICES = [
        (PRIVATE, 'Privado'),
        (GROUP, 'Grupo'),
    ]
    conversation_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default=PRIVATE)
    name = models.CharField(max_length=100, blank=True, help_text='Nombre del grupo')
    description = models.TextField(max_length=300, blank=True, default='')
    participants = models.ManyToManyField(User, related_name='conversations')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_conversations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        if self.conversation_type == self.GROUP:
            return self.name or 'Grupo sin nombre'
        participants = self.participants.all()
        return ' & '.join([p.username for p in participants])

    def display_name(self, user):
        if self.conversation_type == self.GROUP:
            return self.name or 'Grupo sin nombre'
        other = self.participants.exclude(id=user.id).first()
        if other:
            full = other.get_full_name()
            return full if full else other.username
        return 'Conversación'

    def other_participant(self, user):
        if self.conversation_type == self.PRIVATE:
            return self.participants.exclude(id=user.id).first()
        return None

    def last_message(self):
        return self.messages.order_by('-timestamp').first()


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    read_by = models.ManyToManyField(User, related_name='read_messages', blank=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f'{self.sender.username}: {self.content[:30]}'
