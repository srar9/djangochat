"""
Seed script: creates demo users, private chats, group chats and sample messages.
Safe to run multiple times.
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'chatapp.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.contrib.auth.models import User
from core.models import Conversation, Message, UserProfile
from django.utils import timezone

DEMO_USERS = [
    {'username': 'ana',   'first_name': 'Ana',   'last_name': 'García',    'password': 'demo1234', 'email': 'ana@example.com',   'color': '#FF2D55'},
    {'username': 'bruno', 'first_name': 'Bruno', 'last_name': 'Martínez',  'password': 'demo1234', 'email': 'bruno@example.com', 'color': '#34C759'},
    {'username': 'carla', 'first_name': 'Carla', 'last_name': 'Rodríguez', 'password': 'demo1234', 'email': 'carla@example.com', 'color': '#AF52DE'},
    {'username': 'diego', 'first_name': 'Diego', 'last_name': 'Fernández', 'password': 'demo1234', 'email': 'diego@example.com', 'color': '#FF9500'},
    {'username': 'elena', 'first_name': 'Elena', 'last_name': 'López',     'password': 'demo1234', 'email': 'elena@example.com', 'color': '#5856D6'},
    {'username': 'admin', 'first_name': 'Admin', 'last_name': 'Demo',      'password': 'admin1234','email': 'admin@example.com', 'color': '#007AFF'},
]


def ensure_user(data):
    user, created = User.objects.get_or_create(
        username=data['username'],
        defaults={
            'first_name': data['first_name'],
            'last_name': data['last_name'],
            'email': data['email'],
        }
    )
    if created:
        user.set_password(data['password'])
        user.save()
        profile = user.profile
        profile.avatar_color = data['color']
        profile.bio = f'Hola, soy {data["first_name"]}.'
        profile.save()
    return user


def ensure_private_chat(u1, u2, messages_data):
    existing = Conversation.objects.filter(
        conversation_type=Conversation.PRIVATE,
        participants=u1,
    ).filter(participants=u2).distinct()
    if existing.exists():
        return existing.first()

    conv = Conversation.objects.create(
        conversation_type=Conversation.PRIVATE,
        created_by=u1,
    )
    conv.participants.add(u1, u2)
    for sender, content, minutes_ago in messages_data:
        msg = Message.objects.create(
            conversation=conv,
            sender=sender,
            content=content,
        )
        # Reassign timestamp
        msg.timestamp = timezone.now() - timezone.timedelta(minutes=minutes_ago)
        msg.save()
        msg.read_by.add(sender)
    return conv


def ensure_group(name, description, creator, members, messages_data):
    exists = Conversation.objects.filter(
        conversation_type=Conversation.GROUP,
        name=name,
    ).first()
    if exists:
        return exists
    conv = Conversation.objects.create(
        conversation_type=Conversation.GROUP,
        name=name,
        description=description,
        created_by=creator,
    )
    conv.participants.add(creator)
    for m in members:
        conv.participants.add(m)
    for sender, content, minutes_ago in messages_data:
        msg = Message.objects.create(
            conversation=conv,
            sender=sender,
            content=content,
        )
        msg.timestamp = timezone.now() - timezone.timedelta(minutes=minutes_ago)
        msg.save()
        msg.read_by.add(sender)
    return conv


def run():
    print('Creating demo users...')
    users = {u['username']: ensure_user(u) for u in DEMO_USERS}
    admin = users['admin']
    ana = users['ana']
    bruno = users['bruno']
    carla = users['carla']
    diego = users['diego']
    elena = users['elena']

    print('Creating private chats...')
    ensure_private_chat(admin, ana, [
        (ana, '¡Hola! ¿Cómo estás?', 120),
        (admin, 'Todo bien, ¿y tú?', 118),
        (ana, 'Genial 😊 ¿Vamos a tomar un café mañana?', 60),
        (admin, 'Claro, ¿a las 10 en el café de siempre?', 58),
        (ana, 'Perfecto, ahí nos vemos.', 55),
    ])

    ensure_private_chat(admin, bruno, [
        (bruno, '¿Viste el partido de ayer?', 90),
        (admin, 'Sí, increíble el último gol.', 88),
        (bruno, 'Penca la defensa del otro equipo', 87),
    ])

    ensure_private_chat(admin, elena, [
        (elena, 'Te envié el documento por correo.', 30),
        (admin, 'Lo reviso y te aviso.', 28),
    ])

    print('Creating group chats...')
    ensure_group(
        name='Equipo de Trabajo',
        description='Canal oficial del equipo de proyecto',
        creator=admin,
        members=[ana, bruno, carla],
        messages_data=[
            (admin, 'Buenos días equipo. Hoy tenemos reunión a las 15:00.', 180),
            (ana, 'Perfecto, ¿en la sala de siempre?', 178),
            (bruno, 'Voy a llegar 5 min tarde, tengo otra reunión que se solapa.', 175),
            (carla, 'Yo llego puntual. Llevo los reportes.', 170),
            (admin, 'Genial, nos vemos ahí.', 165),
        ]
    )

    ensure_group(
        name='Amigos',
        description='Para organizar planes del fin de semana',
        creator=bruno,
        members=[admin, diego, elena],
        messages_data=[
            (bruno, '¿Qué planes para el finde?', 240),
            (diego, 'Yo puedo el sábado', 238),
            (elena, 'Yo también el sábado', 235),
            (admin, 'Sábado entonces. ¿Cine y cena?', 230),
            (bruno, 'Buena idea. Yo elijo la peli 😈', 228),
        ]
    )

    ensure_group(
        name='Familia',
        description='',
        creator=ana,
        members=[admin, diego],
        messages_data=[
            (ana, 'Mamá dice que vengamos a almorzar el domingo.', 600),
            (admin, 'Yo voy, ¿qué lleva cada uno?', 595),
            (diego, 'Yo llevo el postre', 590),
            (ana, 'Perfecto, yo hago la ensalada.', 588),
        ]
    )

    print('Done! Demo data created successfully.')
    print()
    print('Demo accounts (all passwords "demo1234" except admin):')
    for u in DEMO_USERS:
        print(f"  - {u['username']} / {u['password']}")
    print()
    print('Log in with admin / admin1234 to see all chats.')


if __name__ == '__main__':
    run()
