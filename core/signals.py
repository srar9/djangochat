from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile

import random

AVATAR_COLORS = [
    '#007AFF', '#FF3B30', '#34C759', '#FF9500', '#AF52DE',
    '#5AC8FA', '#FFD60A', '#FF2D55', '#5856D6', '#00C7BE',
]


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        color = random.choice(AVATAR_COLORS)
        UserProfile.objects.create(user=instance, avatar_color=color)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if not hasattr(instance, 'profile'):
        color = random.choice(AVATAR_COLORS)
        UserProfile.objects.create(user=instance, avatar_color=color)
    else:
        instance.profile.save()
