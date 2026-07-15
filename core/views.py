from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponseNotAllowed
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Q, Count

from .models import Conversation, Message, UserProfile


# ============================================================
# Authentication
# ============================================================

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        errors = []
        if not username:
            errors.append('El nombre de usuario es obligatorio.')
        elif User.objects.filter(username__iexact=username).exists():
            errors.append('Ese nombre de usuario ya existe.')

        if email and User.objects.filter(email__iexact=email).exists():
            errors.append('Ese correo ya está registrado.')

        if password1 != password2:
            errors.append('Las contraseñas no coinciden.')
        if len(password1) < 8:
            errors.append('La contraseña debe tener al menos 8 caracteres.')

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, 'auth/register.html', {
                'username': username, 'email': email,
                'first_name': first_name, 'last_name': last_name,
            })

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=first_name,
            last_name=last_name,
        )
        login(request, user)
        return redirect('home')

    return render(request, 'auth/register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if hasattr(user, 'profile'):
                user.profile.last_seen = timezone.now()
                user.profile.save(update_fields=['last_seen'])
            next_url = request.GET.get('next') or request.POST.get('next') or 'home'
            return redirect(next_url)
        else:
            messages.error(request, 'Usuario o contraseña incorrectos.')

    return render(request, 'auth/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


# ============================================================
# Main chat views
# ============================================================

@login_required
def home(request):
    conversations = Conversation.objects.filter(participants=request.user).annotate(
        msg_count=Count('messages')
    )
    conversations = conversations.order_by('-updated_at')

    # Update last seen
    if hasattr(request.user, 'profile'):
        request.user.profile.last_seen = timezone.now()
        request.user.profile.save(update_fields=['last_seen'])

    context = {
        'conversations': conversations,
        'active_conversation': None,
    }
    return render(request, 'chat/home.html', context)


@login_required
def conversation_view(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)

    if not conversation.participants.filter(id=request.user.id).exists():
        messages.error(request, 'No tienes acceso a esta conversación.')
        return redirect('home')

    # Mark messages as read
    unread = conversation.messages.exclude(read_by=request.user).exclude(sender=request.user)
    for msg in unread:
        msg.read_by.add(request.user)

    # Update last seen
    if hasattr(request.user, 'profile'):
        request.user.profile.last_seen = timezone.now()
        request.user.profile.save(update_fields=['last_seen'])

    conversations = Conversation.objects.filter(participants=request.user).annotate(
        msg_count=Count('messages')
    ).order_by('-updated_at')

    all_messages = conversation.messages.all()

    context = {
        'conversations': conversations,
        'active_conversation': conversation,
        'messages': all_messages,
        'is_group': conversation.conversation_type == Conversation.GROUP,
    }
    return render(request, 'chat/home.html', context)


# ============================================================
# Start new chat
# ============================================================

@login_required
def start_private_chat(request, user_id):
    other_user = get_object_or_404(User, id=user_id)

    if other_user.id == request.user.id:
        messages.error(request, 'No puedes iniciar un chat contigo mismo.')
        return redirect('home')

    # Look for existing private conversation between these two users
    existing = Conversation.objects.filter(
        conversation_type=Conversation.PRIVATE,
        participants=request.user,
    ).filter(participants=other_user).distinct()

    if existing.exists():
        return redirect('conversation', conversation_id=existing.first().id)

    # Create new
    conv = Conversation.objects.create(
        conversation_type=Conversation.PRIVATE,
        created_by=request.user,
    )
    conv.participants.add(request.user, other_user)
    return redirect('conversation', conversation_id=conv.id)


@login_required
def new_chat_view(request):
    query = request.GET.get('q', '').strip()
    users = User.objects.exclude(id=request.user.id)
    if query:
        users = users.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query)
        )
    users = users.order_by('first_name', 'username')[:50]

    # Existing private chats
    existing_chats = Conversation.objects.filter(
        conversation_type=Conversation.PRIVATE,
        participants=request.user,
    )
    existing_partners = set()
    for c in existing_chats:
        other = c.other_participant(request.user)
        if other:
            existing_partners.add(other.id)

    return render(request, 'chat/new_chat.html', {
        'users': users,
        'query': query,
        'existing_partners': existing_partners,
    })


@login_required
def new_group_view(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        participant_ids = request.POST.getlist('participants')

        if not name:
            messages.error(request, 'Debes asignar un nombre al grupo.')
            return redirect('new_group')

        if len(participant_ids) < 1:
            messages.error(request, 'Selecciona al menos un participante.')
            return redirect('new_group')

        conv = Conversation.objects.create(
            conversation_type=Conversation.GROUP,
            name=name,
            description=description,
            created_by=request.user,
        )
        conv.participants.add(request.user)
        for pid in participant_ids:
            try:
                u = User.objects.get(id=pid)
                conv.participants.add(u)
            except User.DoesNotExist:
                pass

        messages.success(request, f'Grupo "{name}" creado correctamente.')
        return redirect('conversation', conversation_id=conv.id)

    users = User.objects.exclude(id=request.user.id).order_by('first_name', 'username')
    return render(request, 'chat/new_group.html', {'users': users})


@login_required
def group_info_view(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)
    if conversation.conversation_type != Conversation.GROUP:
        return redirect('conversation', conversation_id=conversation_id)
    if not conversation.participants.filter(id=request.user.id).exists():
        return redirect('home')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_participant':
            user_id = request.POST.get('user_id')
            try:
                u = User.objects.get(id=user_id)
                conversation.participants.add(u)
                messages.success(request, f'{u.username} añadido al grupo.')
            except User.DoesNotExist:
                pass
        elif action == 'remove_participant':
            user_id = request.POST.get('user_id')
            try:
                u = User.objects.get(id=user_id)
                conversation.participants.remove(u)
                messages.success(request, f'{u.username} eliminado del grupo.')
            except User.DoesNotExist:
                pass
        elif action == 'rename':
            new_name = request.POST.get('name', '').strip()
            new_desc = request.POST.get('description', '').strip()
            if new_name:
                conversation.name = new_name
                conversation.description = new_desc
                conversation.save()
                messages.success(request, 'Grupo actualizado.')
        elif action == 'leave':
            conversation.participants.remove(request.user)
            if conversation.participants.count() == 0:
                conversation.delete()
                return redirect('home')
            return redirect('home')
        return redirect('group_info', conversation_id=conversation_id)

    all_users = User.objects.exclude(id__in=conversation.participants.all()).exclude(id=request.user.id).order_by('username')
    return render(request, 'chat/group_info.html', {
        'conversation': conversation,
        'all_users': all_users,
    })


# ============================================================
# Profile
# ============================================================

@login_required
def profile_view(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        bio = request.POST.get('bio', '').strip()
        avatar_color = request.POST.get('avatar_color', '#007AFF')

        request.user.first_name = first_name
        request.user.last_name = last_name
        if email:
            request.user.email = email
        request.user.save()

        profile = request.user.profile
        profile.bio = bio
        profile.avatar_color = avatar_color
        profile.save()

        messages.success(request, 'Perfil actualizado.')
        return redirect('profile')

    return render(request, 'chat/profile.html')


# ============================================================
# AJAX API endpoints
# ============================================================

@login_required
@require_POST
def mark_read(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)
    if not conversation.participants.filter(id=request.user.id).exists():
        return JsonResponse({'error': 'Forbidden'}, status=403)

    unread = conversation.messages.exclude(read_by=request.user).exclude(sender=request.user)
    for msg in unread:
        msg.read_by.add(request.user)

    return JsonResponse({'ok': True})


@login_required
def update_last_seen(request):
    if hasattr(request.user, 'profile'):
        request.user.profile.last_seen = timezone.now()
        request.user.profile.save(update_fields=['last_seen'])
    return JsonResponse({'ok': True})


@login_required
def search_users(request):
    q = request.GET.get('q', '').strip()
    users = User.objects.exclude(id=request.user.id)
    if q:
        users = users.filter(
            Q(username__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        )
    users = users[:20]
    data = []
    for u in users:
        full = u.get_full_name()
        data.append({
            'id': u.id,
            'username': u.username,
            'full_name': full if full else u.username,
            'initials': u.profile.initials() if hasattr(u, 'profile') else u.username[:2].upper(),
            'color': u.profile.avatar_color if hasattr(u, 'profile') else '#007AFF',
        })
    return JsonResponse({'users': data})


@login_required
def unread_count(request):
    conversations = Conversation.objects.filter(participants=request.user)
    total_unread = 0
    data = []
    for c in conversations:
        count = c.messages.exclude(read_by=request.user).exclude(sender=request.user).count()
        total_unread += count
        data.append({'conversation_id': c.id, 'unread': count})
    return JsonResponse({'total': total_unread, 'conversations': data})
