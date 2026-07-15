"""
Custom template tags for the chat app.
"""
from django import template

register = template.Library()


@register.simple_tag
def conv_display_name(conv, user):
    """Return display name for a conversation from the perspective of `user`."""
    if not conv:
        return ''
    return conv.display_name(user)


@register.simple_tag
def conv_other_participant(conv, user):
    """Return the other participant in a private chat (or None)."""
    if not conv:
        return None
    return conv.other_participant(user)


@register.simple_tag
def is_online(user):
    """Return True if the user is online."""
    if not user or not hasattr(user, 'profile'):
        return False
    return user.profile.is_online()


@register.simple_tag
def get_initials(user):
    """Return the initials for a user."""
    if not user or not hasattr(user, 'profile'):
        return '?'
    return user.profile.initials()


@register.simple_tag
def get_avatar_color(user):
    """Return the avatar color for a user."""
    if not user or not hasattr(user, 'profile'):
        return '#007AFF'
    return user.profile.avatar_color
