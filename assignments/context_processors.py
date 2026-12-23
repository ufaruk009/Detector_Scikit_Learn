def user_role(request):
    if not request.user.is_authenticated:
        return {'user_role': None}
    if request.user.is_superuser or request.user.is_staff:
        return {'user_role': 'admin'}
    if hasattr(request.user, 'profile'):
        return {'user_role': request.user.profile.role}
    return {'user_role': 'student'}
